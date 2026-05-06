# -*- coding: utf-8 -*-
from dataclasses import dataclass
from calculator import PropertyInput

REPLACEMENT_COST_RANGE = {
    "钢混结构": (1500, 5000),
    "钢结构":   (2000, 6000),
    "混合结构": (1200, 3500),
    "砖混结构": (1000, 3000),
    "砖木结构": (600,  2000),
    "简易结构": (300,  1200),
}

# 按城市等级×结构类型的重置价格范围（元/㎡）
REPLACEMENT_COST_BY_TIER = {
    "一线": {
        "钢混结构": (3000, 5000),
        "钢结构":   (3500, 6000),
        "混合结构": (2500, 4000),
        "砖混结构": (2000, 3500),
        "砖木结构": (1200, 2500),
        "简易结构": (600,  1500),
    },
    "新一线": {
        "钢混结构": (2500, 4500),
        "钢结构":   (3000, 5500),
        "混合结构": (2000, 3500),
        "砖混结构": (1500, 3000),
        "砖木结构": (1000, 2200),
        "简易结构": (500,  1300),
    },
    "二线": {
        "钢混结构": (2000, 4000),
        "钢结构":   (2500, 5000),
        "混合结构": (1500, 3000),
        "砖混结构": (1200, 2500),
        "砖木结构": (800,  2000),
        "简易结构": (400,  1200),
    },
    "三线及以下": {
        "钢混结构": (1500, 3000),
        "钢结构":   (2000, 4000),
        "混合结构": (1200, 2500),
        "砖混结构": (1000, 2000),
        "砖木结构": (600,  1500),
        "简易结构": (300,  1000),
    },
}


@dataclass
class ValidationIssue:
    level: str   # "error" | "warning"
    field: str
    message: str


@dataclass
class ValidationResult:
    passed: bool
    issues: list


def validate(p: PropertyInput) -> ValidationResult:
    issues = []

    def err(field, msg):
        issues.append(ValidationIssue("error", field, msg))

    def warn(field, msg):
        issues.append(ValidationIssue("warning", field, msg))

    # 内部计算 income_period 和 Y（与 calculator.py 保持一致）
    land_remaining = (p.land_expire_date - p.valuation_date).days / 365
    age = p.valuation_date.year - p.build_year
    building_remaining = p.lifespan - age
    income_period = min(land_remaining, float(building_remaining))
    Y = round(
        p.risk_free_rate + p.investment_risk + p.management_burden
        + p.liquidity_discount + p.investment_preference,
        4,
    )

    # ── 硬错误 ──────────────────────────────────────────────
    if Y <= 0:
        err("discount_rate", f"折现率Y({Y:.4f})必须大于0")
    if Y <= p.growth_rate:
        err("growth_rate",
            f"折现率Y({Y:.4f})必须大于增长率g({p.growth_rate:.4f})，否则v2公式分母为零或负数")
    if p.stable_years > income_period:
        err("stable_years",
            f"稳定期年数({p.stable_years})超过收益期({income_period:.2f}年)，n2为负")
    if not (0 <= p.vacancy_rate <= 1):
        err("vacancy_rate", f"空置率({p.vacancy_rate})超出[0,1]范围")
    if not (0 <= p.effective_lease_rate <= 1):
        err("effective_lease_rate", f"有效出租率({p.effective_lease_rate})超出[0,1]范围")

    # ── 软警告 ──────────────────────────────────────────────
    if p.comparable_rents:
        avg = sum(c["rent"] for c in p.comparable_rents) / len(p.comparable_rents)
        if avg > 0:
            pct = abs(p.monthly_rent_per_sqm - avg) / avg * 100
            if pct > 20:
                warn("monthly_rent_per_sqm",
                     f"月租金({p.monthly_rent_per_sqm})与可比案例均值({avg:.1f})偏差{pct:.1f}%，超过20%阈值")

    if p.lifespan > 0:
        inferred = round(max(0.0, 1 - age / p.lifespan), 2)
        pct = abs(p.renewal_rate - inferred) / max(inferred, 0.01) * 100
        if pct > 10:
            warn("renewal_rate",
                 f"成新率({p.renewal_rate:.2f})与楼龄推算值({inferred:.2f})偏差{pct:.1f}%，超过10%阈值")

    if not (1 <= p.deposit_months <= 6):
        warn("deposit_months", f"押金月数({p.deposit_months})超出合理范围[1,6]")

    cost_range = REPLACEMENT_COST_RANGE.get(p.structure)
    if cost_range:
        lo, hi = cost_range
        if not (lo <= p.replacement_cost <= hi):
            warn("replacement_cost",
                 f"重置价格({p.replacement_cost})超出{p.structure}合理范围[{lo},{hi}]元/㎡")

    passed = not any(i.level == "error" for i in issues)
    return ValidationResult(passed=passed, issues=issues)


def apply_validation(p: PropertyInput) -> None:
    """校验并打印结果；硬错误时抛出 ValueError。"""
    result = validate(p)
    for issue in result.issues:
        tag = "[警告]" if issue.level == "warning" else "[错误]"
        print(f"  {tag} {issue.message}")
    if not result.passed:
        errors = [i.message for i in result.issues if i.level == "error"]
        raise ValueError("参数校验失败，终止计算：\n" + "\n".join(f"  · {e}" for e in errors))
    print("  校验通过。")
