# -*- coding: utf-8 -*-
"""
用案例数据验证计算逻辑：西塞山湖滨东路38-C1-C2-10号
"""
import sys
sys.path.insert(0, "E:/skill_projects/income_approach")

from datetime import date
from calculator import PropertyInput, calculate
from report import generate

# 案例数据
p = PropertyInput(
    building_area=68.14,
    structure="钢混结构",
    land_expire_date=date(2046, 7, 24),
    build_year=2008,  # 耐用60年，至价值时点尚可42年 → 建成于约2008年（60-42=18年前，2026-18=2008）
    usage="商业",
    owner_type="企业",
    address="西塞山湖滨东路38-C1-C2-10号",
    city="黄石市",
    district="西塞山区",

    monthly_rent_per_sqm=48.0,
    replacement_cost=1960.0,
    deposit_rate=0.015,

    effective_lease_rate=1.0,
    vacancy_rate=0.03,
    deposit_months=2,
    renewal_rate=0.80,
    lifespan=60,

    risk_free_rate=0.015,
    investment_risk=0.015,
    management_burden=0.015,
    liquidity_discount=0.01,
    investment_preference=-0.005,

    stable_years=3.0,
    growth_rate=0.03,

    tax_rate=0.16862,
    tax_explanation="  · 房产税12% + 增值税及附加+印花税5.333% = 合计16.862%（财税[2016]43号调整后）",

    valuation_date=date(2026, 4, 29),
)

r = calculate(p)

print("=" * 60)
print("测试：案例数据验证")
print("=" * 60)

checks = [
    ("收益期（年）", r.income_period, 20.29, 0.5),
    ("年租金收入（元/㎡）", r.annual_rent_per_sqm, 558.72, 0.1),
    ("押金利息（元/㎡）", r.deposit_interest_per_sqm, 1.44, 0.01),
    ("年有效毛收入（元/㎡）", r.gross_income_per_sqm, 560.16, 0.1),
    ("年管理费（元/㎡）", r.management_fee, 5.6, 0.1),
    ("年维修费（元/㎡）", r.maintenance_fee, 19.6, 0.1),
    ("年保险费（元/㎡）", r.insurance_fee, 1.57, 0.1),
    ("年应交税金（元/㎡）", r.tax_fee, 94.45, 0.5),
    ("年运营费用合计（元/㎡）", r.opex_per_sqm, 121.22, 1.0),
    ("年净收益（元/㎡）", r.net_income_per_sqm, 438.94, 1.0),
    ("报酬率", r.discount_rate, 0.05, 0.001),
    ("V1前段折现（元/㎡）", r.v1_per_sqm, 1195.34, 5.0),
    ("V2后段折现（元/㎡）", r.v2_per_sqm, 5363.0, 50.0),
    ("V3残值折现（元/㎡）", r.v3_per_sqm, 263.53, 10.0),
    ("单价（元/㎡）", r.unit_price, 6820.0, 50.0),
]

all_pass = True
for name, actual, expected, tolerance in checks:
    diff = abs(actual - expected)
    status = "PASS" if diff <= tolerance else "FAIL"
    if status == "FAIL":
        all_pass = False
    print(f"  [{status}] {name}: 计算值={actual}, 案例值={expected}, 差异={diff:.4f}, 容差={tolerance}")

print()
if all_pass:
    print("全部通过！")
else:
    print("存在不通过项，请检查。")

# 生成报告预览
print("\n" + "=" * 60)
print("报告预览（前80行）")
print("=" * 60)
report = generate(p, r)
for i, line in enumerate(report.split("\n")[:80], 1):
    print(f"  {i:3d} | {line}")
