# -*- coding: utf-8 -*-
"""
数据验证器 - 集中管理所有数据验证规则
提高数据获取的准确性和稳定性
"""

import statistics
from config import CITY_TIER


# 各城市等级×用途的租金合理范围（元/㎡/月）
RENT_RANGE_BY_TIER = {
    "一线": {"住宅": (60, 200), "商业": (100, 400), "办公": (80, 300)},
    "新一线": {"住宅": (30, 100), "商业": (60, 200), "办公": (50, 150)},
    "二线": {"住宅": (20, 70), "商业": (40, 150), "办公": (30, 100)},
    "三线及以下": {"住宅": (10, 40), "商业": (20, 80), "办公": (15, 60)},
}

# 重置价格合理范围（元/㎡）
REPLACEMENT_COST_RANGE = {
    "钢混结构": (1500, 4000),
    "钢结构": (1800, 4500),
    "混合结构": (1200, 3000),
    "砖混结构": (1000, 2500),
    "砖木结构": (800, 2000),
    "简易结构": (500, 1200),
}


def validate_rent(rent: float, city: str, usage: str) -> tuple:
    """
    验证租金是否在合理范围内

    Args:
        rent: 租金（元/㎡/月）
        city: 城市名称
        usage: 用途（住宅/商业/办公）

    Returns:
        (是否有效, 警告信息)
    """
    if not rent or rent <= 0:
        return False, "租金必须大于0"

    # 获取城市等级
    city_name = city.replace("市", "") if city else ""
    tier = CITY_TIER.get(city_name, "三线及以下")

    # 获取合理范围
    tier_ranges = RENT_RANGE_BY_TIER.get(tier, RENT_RANGE_BY_TIER["三线及以下"])
    lo, hi = tier_ranges.get(usage, tier_ranges.get("商业", (20, 80)))

    # 允许1.5倍的容差
    if rent < lo * 0.5:
        return False, f"租金{rent}元/㎡过低，{tier}城市{usage}物业通常在{lo}-{hi}元/㎡"
    elif rent > hi * 1.5:
        return False, f"租金{rent}元/㎡过高，{tier}城市{usage}物业通常在{lo}-{hi}元/㎡"

    return True, ""


def validate_replacement_cost(cost: float, structure: str) -> tuple:
    """
    验证重置价格是否在合理范围内

    Args:
        cost: 重置价格（元/㎡）
        structure: 建筑结构

    Returns:
        (是否有效, 警告信息)
    """
    if not cost or cost <= 0:
        return False, "重置价格必须大于0"

    cost_range = REPLACEMENT_COST_RANGE.get(structure)
    if not cost_range:
        return True, ""  # 未知结构类型，不验证

    lo, hi = cost_range
    if cost < lo * 0.5:
        return False, f"重置价格{cost}元/㎡过低，{structure}通常在{lo}-{hi}元/㎡"
    elif cost > hi * 2.0:
        return False, f"重置价格{cost}元/㎡过高（可能混淆了售价和造价），{structure}通常在{lo}-{hi}元/㎡"

    return True, ""


def validate_cross_source(sources: dict) -> dict:
    """
    跨数据源一致性校验

    Args:
        sources: {"source_name": value, ...}

    Returns:
        {"valid": bool, "warning": str, "median": float}
    """
    values = [v for v in sources.values() if v and v > 0]

    if len(values) < 2:
        return {"valid": True, "warning": "", "median": values[0] if values else 0}

    median = statistics.median(values)
    outliers = []

    for name, val in sources.items():
        if val and val > 0:
            deviation = abs(val - median) / median
            if deviation > 0.5:  # 偏差>50%视为异常
                outliers.append(f"{name}={val}")

    if outliers:
        return {
            "valid": False,
            "warning": f"数据源偏差过大（中位数{median:.1f}）：{', '.join(outliers)}",
            "median": median
        }

    return {"valid": True, "warning": "", "median": median}
