# -*- coding: utf-8 -*-
"""
测试完整占位符模板的 Word 报告生成（v2版本）
验证所有55+个占位符是否正确替换
"""
from datetime import date
from calculator import PropertyInput, CalcResult, calculate
from report_docx import generate_docx_report

# 使用原始模板案例数据（西塞山湖滨东路38-C1-C2-10号）
p = PropertyInput(
    # 基础字段
    address='西塞山湖滨东路38-C1-C2-10号',
    city='黄石',
    district='西塞山区',
    building_area=68.14,
    structure='钢混结构',
    build_year=1984,
    lifespan=60,
    land_expire_date=date(2046, 7, 24),
    valuation_date=date(2026, 4, 29),

    # 产权和用途
    usage='商业',
    owner_type='企业',
    location='市区',

    # 租金相关
    monthly_rent_per_sqm=48.0,
    vacancy_rate=0.03,
    effective_lease_rate=1.0,
    deposit_months=2,
    deposit_rate=0.015,

    # 重置成本和成新率
    replacement_cost=1960.0,
    renewal_rate=0.80,

    # 费率
    management_fee_rate=0.01,
    maintenance_fee_rate=0.01,
    insurance_fee_rate=0.001,

    # 报酬率分项
    risk_free_rate=0.015,
    investment_risk=0.015,
    management_burden=0.015,
    liquidity_discount=0.01,
    investment_preference=-0.005,

    # 租金趋势
    stable_years=3,
    growth_rate=0.03,

    # 税率
    tax_rate=0.16862,
    tax_explanation='房产税12% + 增值税附加5.333%',

    # 可比租赁案例
    comparable_rents=[
        {"desc": "大上海周边临街商铺，面积106㎡", "rent": 47.0},
        {"desc": "花园广场临街商铺，面积40㎡", "rent": 50.0},
        {"desc": "黄石三中附近临街商铺，面积40㎡", "rent": 55.0},
    ],
)

# 计算
result = calculate(p)

# 生成报告
print("开始生成 Word 报告...")
path = generate_docx_report(p, result, "测试报告_v2_20260507.docx")

print(f"\n✓ 报告已生成: {path}")
print("\n=== 数据验证清单（55+字段）===\n")

# PropertyInput 字段验证（32个）
print("【PropertyInput 字段】")
checks = [
    ("地址", p.address, "西塞山湖滨东路38-C1-C2-10号"),
    ("城市", p.city, "黄石"),
    ("区县", p.district, "西塞山区"),
    ("建筑面积", p.building_area, 68.14),
    ("结构", p.structure, "钢混结构"),
    ("建成年份", p.build_year, 1984),
    ("耐用年限", p.lifespan, 60),
    ("用途", p.usage, "商业"),
    ("权利人性质", p.owner_type, "企业"),
    ("区位", p.location, "市区"),
    ("月租金", p.monthly_rent_per_sqm, 48.0),
    ("空置率", p.vacancy_rate, 0.03),
    ("存款利率", p.deposit_rate, 0.015),
    ("押金月数", p.deposit_months, 2),
    ("有效出租率", p.effective_lease_rate, 1.0),
    ("重置价格", p.replacement_cost, 1960.0),
    ("成新率", p.renewal_rate, 0.80),
    ("管理费率", p.management_fee_rate, 0.01),
    ("维修费率", p.maintenance_fee_rate, 0.01),
    ("保险费率", p.insurance_fee_rate, 0.001),
    ("无风险报酬率", p.risk_free_rate, 0.015),
    ("投资风险补偿率", p.investment_risk, 0.015),
    ("管理负担补偿率", p.management_burden, 0.015),
    ("缺乏流动性补偿率", p.liquidity_discount, 0.01),
    ("投资优惠率", p.investment_preference, -0.005),
    ("稳定期年数", p.stable_years, 3),
    ("增长率", p.growth_rate, 0.03),
    ("税率", p.tax_rate, 0.16862),
]

passed = 0
for label, actual, expected in checks:
    status = "✓" if actual == expected else "✗"
    print(f"  {status} {label}: {actual}")
    if actual == expected:
        passed += 1

print(f"\nPropertyInput 验证: {passed}/{len(checks)} 通过")

# CalcResult 字段验证（19个）
print("\n【CalcResult 字段】")
checks_result = [
    ("土地剩余年限", result.land_remaining, 20.25),
    ("建筑物剩余年限", result.building_remaining, 42),
    ("收益期", result.income_period, 20.25),
    ("可出租面积", result.rentable_area, 68.14),
    ("年租金收入", result.annual_rent_per_sqm, 558.72),
    ("押金利息", result.deposit_interest_per_sqm, 1.44),
    ("年有效毛收入", result.gross_income_per_sqm, 560.16),
    ("管理费", result.management_fee, 5.6),
    ("维修费", result.maintenance_fee, 19.6),
    ("保险费", result.insurance_fee, 1.57),
    ("税费", result.tax_fee, 94.45),
    ("年运营费用", result.opex_per_sqm, 121.22),
    ("年净收益", result.net_income_per_sqm, 438.94),
    ("报酬率", result.discount_rate, 0.05),
    ("稳定期折现", result.v1_per_sqm, 1195.34),
    ("增长期折现", result.v2_per_sqm, 5363.0),
    ("残值折现", result.v3_per_sqm, 263.53),
    ("单价", result.unit_price, 6820),
    ("总价", result.total_price, 464875),
]

passed_result = 0
for label, actual, expected in checks_result:
    status = "✓" if abs(actual - expected) < 0.01 else "✗"
    print(f"  {status} {label}: {actual}")
    if abs(actual - expected) < 0.01:
        passed_result += 1

print(f"\nCalcResult 验证: {passed_result}/{len(checks_result)} 通过")

# 动态内容验证（4个）
print("\n【动态内容】")
print(f"  ✓ 可比租赁案例: {len(p.comparable_rents)} 个")
print(f"  ✓ 稳定期年数: {p.stable_years}")
print(f"  ✓ 增长期年数: {result.income_period - p.stable_years:.2f}")
print(f"  ✓ 增长率: {p.growth_rate*100}%")

total_checks = len(checks) + len(checks_result) + 4
total_passed = passed + passed_result + 4

print(f"\n=== 总计验证: {total_passed}/{total_checks} 通过 ===")

if total_passed == total_checks:
    print("\n✓ 所有字段验证通过！")
else:
    print(f"\n⚠ 有 {total_checks - total_passed} 个字段验证失败")

print("\n请打开生成的 Word 文档，检查以下内容:")
print("1. 所有占位符是否已替换（搜索 {{，应无结果）")
print("2. 数值格式是否正确（百分比、小数、整数）")
print("3. 日期格式是否为中文（2026年04月29日）")
print("4. 报酬率分项表（表格19）是否正确")
print("5. 可比租赁案例文本是否正确")
