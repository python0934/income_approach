# -*- coding: utf-8 -*-
"""
测试：深圳福田区安峦公馆C座103 — 完整收益法测算报告生成
使用一线城市商业物业参考参数
"""
import os
import sys

if sys.platform == "win32" and os.environ.get("PYTHONUTF8") != "1":
    import subprocess
    os.environ["PYTHONUTF8"] = "1"
    sys.exit(subprocess.call([sys.executable] + sys.argv))

from datetime import date
from ocr import extract_from_images, _get_image_date
from tax import compute_tax
from calculator import PropertyInput, calculate
from report import generate, save_report
from result_validator import validate_result, validate_y_g_sensitivity
from validator import apply_validation

IMAGE_PATH = r"C:\Users\朱清琳\xwechat_files\wxid_3b5v4ne3gnvs22_3588\msg\file\2026-05\安峦公馆C座103.jpg"

print("=" * 60)
print("深圳福田区安峦公馆C座103 — 收益法测算报告")
print("=" * 60)

# ── 1. OCR 识别 ──────────────────────────────────────────
print("\n【Step 1】OCR识别...")
info = extract_from_images([IMAGE_PATH])
print(f"  识别结果: {info}")

# 补充OCR未识别到的字段
if not info.get("structure") or info["structure"] == "None":
    info["structure"] = "钢混结构"
    print("  [补充] 建筑结构: 钢混结构（2018年高层住宅/商业综合体）")

if not info.get("city") or info["city"] == "None":
    info["city"] = "深圳市"

# 用途确认：图片标注"居住用地/商业"，取商业
usage = info.get("usage", "商业")
if "商业" in usage:
    usage = "商业"
elif "住宅" in usage or "居住" in usage:
    usage = "住宅"
info["usage"] = usage
print(f"  [确认] 用途: {usage}")

# 权利人性质
owner_type = info.get("owner_type", "个人")
if owner_type == "None":
    owner_type = "个人"
info["owner_type"] = owner_type

# ── 2. 价值时点 ──────────────────────────────────────────
print("\n【Step 2】确定价值时点...")
img_date = _get_image_date(IMAGE_PATH)
valuation_date = img_date if img_date else date.today()
print(f"  价值时点: {valuation_date}（图片日期）")

# ── 3. 基础参数 ──────────────────────────────────────────
print("\n【Step 3】确定基础参数...")
building_area = float(info.get("building_area", 96.37))
structure = info["structure"]
land_expire_date = date(2082, 11, 29)
build_year = 2018
city = info.get("city", "深圳市")
district = info.get("district", "福田区")
address = info.get("address", "福田区香蜜湖街道安峦公馆C座103")

# 建筑物耐用年限（钢混结构）
from config import STRUCTURE_LIFESPAN
lifespan = STRUCTURE_LIFESPAN.get(structure, 60)
print(f"  建筑面积: {building_area}㎡")
print(f"  建筑结构: {structure}，耐用年限: {lifespan}年")
print(f"  土地终止: {land_expire_date}")
print(f"  建成年份: {build_year}")

# ── 4. 市场参数（一线城市商业物业） ──────────────────────
print("\n【Step 4】市场参数（深圳福田区商业物业）...")

# 月租金：深圳福田区香蜜湖片区商业物业，参考周边市场
# 安峦公馆C座底商，96㎡，福田核心区位
monthly_rent = 180.0  # 元/㎡·月（福田香蜜湖片区商业底商）
comparables = [
    {"desc": "安峦公馆周边底商，面积80㎡，月租约185元/㎡", "rent": 185},
    {"desc": "香蜜湖街道临街商铺，面积100㎡，月租约175元/㎡", "rent": 175},
    {"desc": "福田区同类商业物业，面积90㎡，月租约180元/㎡", "rent": 180},
]
print(f"  月租金: {monthly_rent} 元/㎡（参考周边3个可比案例）")

# 重置价格（深圳钢混结构）
replacement_cost = 4500.0  # 元/㎡（深圳一线城市建安成本较高）
print(f"  重置价格: {replacement_cost} 元/㎡")

# 存款利率
deposit_rate = 0.015
print(f"  一年期存款利率: {deposit_rate*100:.2f}%")

# ── 5. 运营参数 ──────────────────────────────────────────
print("\n【Step 5】运营参数...")
effective_lease_rate = 0.95  # 商业物业有效出租率
vacancy_rate = 0.05  # 一线城市商业空置率
deposit_months = 3  # 商业物业押金3个月
age = valuation_date.year - build_year
renewal_rate = round(max(0.0, 1 - age / lifespan), 2)

print(f"  有效出租率: {effective_lease_rate*100:.0f}%")
print(f"  空置率: {vacancy_rate*100:.0f}%")
print(f"  押金月数: {deposit_months}个月")
print(f"  成新率: {renewal_rate*100:.0f}%（楼龄{age}年）")

# ── 6. 报酬率（一线城市商业物业参考值） ──────────────────
print("\n【Step 6】报酬率（累加法）...")
risk_free_rate = deposit_rate  # 1.5%
investment_risk = 0.015  # 投资风险补偿率
management_burden = 0.015  # 管理负担补偿率
liquidity_discount = 0.01  # 缺乏流动性补偿率
investment_preference = 0.0  # 投资优惠率

Y = risk_free_rate + investment_risk + management_burden + liquidity_discount + investment_preference
print(f"  无风险报酬率: {risk_free_rate*100:.2f}%")
print(f"  投资风险补偿: {investment_risk*100:.2f}%")
print(f"  管理负担补偿: {management_burden*100:.2f}%")
print(f"  缺乏流动性: {liquidity_discount*100:.2f}%")
print(f"  投资优惠: {investment_preference*100:.2f}%")
print(f"  报酬率 Y = {Y*100:.2f}%")

# ── 7. 租金趋势 ──────────────────────────────────────────
print("\n【Step 7】租金趋势...")
stable_years = 3  # 前3年租金不变
growth_rate = 0.025  # 之后年增长2.5%

y_minus_g = Y - growth_rate
multiplier = 1 / y_minus_g if y_minus_g > 0 else float('inf')
print(f"  前{stable_years}年租金不变，之后年增长{growth_rate*100:.1f}%")
print(f"  Y-g = {y_minus_g*100:.2f}%，增长期乘数 = {multiplier:.1f}倍")

# ── 8. 税率计算 ──────────────────────────────────────────
print("\n【Step 8】税率计算...")
location = "市区"
taxpayer_type = "小规模"
tax_result = compute_tax(owner_type, usage, location, taxpayer_type)
tax_rate = tax_result.total_rate
tax_explanation = tax_result.explanation
print(f"  合计有效税率: {tax_rate*100:.3f}%")
print(f"{tax_explanation}")

# ── 9. 费率 ──────────────────────────────────────────────
print("\n【Step 9】费率模板...")
from params import get_template
template = get_template(usage)
mgmt_rate = template.get("management_fee_rate", 0.03)
maint_rate = template.get("maintenance_fee_rate", 0.01)
insur_rate = template.get("insurance_fee_rate", 0.001)
print(f"  管理费率: {mgmt_rate*100:.1f}%")
print(f"  维修费率: {maint_rate*100:.1f}%")
print(f"  保险费率: {insur_rate*100:.2f}%")

# ── 10. 构建输入 & 计算 ──────────────────────────────────
print("\n【Step 10】构建输入并计算...")

p = PropertyInput(
    building_area=building_area,
    structure=structure,
    land_expire_date=land_expire_date,
    build_year=build_year,
    usage=usage,
    owner_type=owner_type,
    address=address,
    city=city,
    district=district,
    monthly_rent_per_sqm=monthly_rent,
    replacement_cost=replacement_cost,
    deposit_rate=deposit_rate,
    effective_lease_rate=effective_lease_rate,
    vacancy_rate=vacancy_rate,
    deposit_months=deposit_months,
    renewal_rate=renewal_rate,
    lifespan=lifespan,
    risk_free_rate=risk_free_rate,
    investment_risk=investment_risk,
    management_burden=management_burden,
    liquidity_discount=liquidity_discount,
    investment_preference=investment_preference,
    stable_years=stable_years,
    growth_rate=growth_rate,
    tax_rate=tax_rate,
    tax_explanation=tax_explanation,
    comparable_rents=comparables,
    valuation_date=valuation_date,
    location=location,
    management_fee_rate=mgmt_rate,
    maintenance_fee_rate=maint_rate,
    insurance_fee_rate=insur_rate,
    warnings=[],
)

# 规则校验
apply_validation(p)

# 计算
result = calculate(p)

print(f"\n  收益期: {result.income_period:.2f}年")
print(f"  报酬率: {result.discount_rate*100:.2f}%")
print(f"  单价: {result.unit_price:,.0f} 元/㎡")
print(f"  总价: {result.total_price:,.0f} 元")

# ── 11. 结果校验 ──────────────────────────────────────────
print("\n【Step 11】结果合理性校验...")
rv = validate_result(result.unit_price, monthly_rent, city, usage)
yg = validate_y_g_sensitivity(result.discount_rate, growth_rate)

if rv["warnings"] or yg["warnings"]:
    for w in rv["warnings"] + yg["warnings"]:
        print(f"  {w}")
    print(f"  反推隐含租金: {rv['implied_rent']}元/㎡，实际输入: {monthly_rent}元/㎡，偏差: {rv['deviation_pct']}%")
else:
    print("  ✓ 结果在合理范围内")
    print(f"  实际租售比: {rv['rent_to_price_ratio']*100:.3f}%，参考值: {rv['reference_ratio']*100:.3f}%")

# ── 12. 生成报告 ──────────────────────────────────────────
print("\n【Step 12】生成报告...")
report_text = generate(p, result, location_description="福田区香蜜湖街道，毗邻深圳市中心区，周边配套成熟，交通便利")
filename = f"收益法测算_安峦公馆C座103_{valuation_date.strftime('%Y%m%d')}.md"
path = save_report(report_text, filename)

print(f"\n{'='*60}")
print(f"【测算完成】")
print(f"  物业: {address}")
print(f"  面积: {building_area}㎡")
print(f"  单价: {result.unit_price:,.0f} 元/㎡")
print(f"  总价: {result.total_price:,.0f} 元（约{result.total_price/10000:,.1f}万元）")
print(f"  报告: {path}")
print(f"{'='*60}")
