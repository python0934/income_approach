# -*- coding: utf-8 -*-
"""
完整端到端测试：用案例数据（含可比案例）生成完整报告
"""
import os
import sys

if sys.platform == "win32" and os.environ.get("PYTHONUTF8") != "1":
    import subprocess
    os.environ["PYTHONUTF8"] = "1"
    sys.exit(subprocess.call([sys.executable] + sys.argv))

sys.path.insert(0, os.path.dirname(__file__))

from datetime import date
from calculator import PropertyInput, calculate
from report import generate, save_report

p = PropertyInput(
    building_area=68.14,
    structure="钢混结构",
    land_expire_date=date(2046, 7, 24),
    build_year=2008,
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
    stable_years=3,
    growth_rate=0.03,
    tax_rate=0.16862,
    tax_explanation="  · 房产税12% + 增值税及附加+印花税5.333% = 合计16.862%（财税[2016]43号调整后）",
    comparable_rents=[
        {"desc": "大上海周边临街商铺，面积106㎡", "rent": 47},
        {"desc": "花园广场临街商铺，面积40㎡", "rent": 50},
        {"desc": "黄石三中附近临街商铺，面积40㎡", "rent": 55},
    ],
    valuation_date=date(2026, 4, 14),
    location="市区",
)

r = calculate(p)
report = generate(p, r)
path = save_report(report, "测试_收益法测算_西塞山湖滨东路.md")

print("报告已保存至：", path)
print()
print(report)
