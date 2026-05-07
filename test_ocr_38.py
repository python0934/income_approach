# -*- coding: utf-8 -*-
"""
端到端测试：西塞山区湖滨东路38号 C1-C2-10号（OCR识别结果 + 模拟参数）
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
from tax import compute_tax
from ocr import extract_from_images

# 从图片 OCR 识别
image_paths = [
    r"E:\房产抵押估价报告项目相关材料\test_imgs_docs\西塞山区湖滨东路38 C1 C2 10号房地产测试数据\西塞山区湖滨东路38 C1 C2 10号房地产正页.png",
    r"E:\房产抵押估价报告项目相关材料\test_imgs_docs\西塞山区湖滨东路38 C1 C2 10号房地产测试数据\图片10.png",
]
print("正在识别图片...")
ocr_result = extract_from_images(image_paths)
print(f"OCR识别完成: {ocr_result}")

# 整理 OCR 数据
ocr_data = {
    "building_area": ocr_result.get("building_area"),
    "structure": ocr_result.get("structure", "钢混") + ("结构" if not ocr_result.get("structure", "").endswith("结构") else ""),
    "build_year": ocr_result.get("build_year"),
    "usage": ocr_result.get("usage"),
    "owner_type": ocr_result.get("owner_type"),
    "address": ocr_result.get("address"),
    "city": ocr_result.get("city", "") + ("市" if ocr_result.get("city") and not ocr_result.get("city").endswith("市") else ""),
    "district": ocr_result.get("district"),
    "land_expire_date": date(2046, 7, 24),  # OCR未识别到，使用同片区参考值
    "valuation_date": ocr_result.get("valuation_date") or date.today(),  # 从图片文件时间获取
}

# 计算税率
tax_result = compute_tax(
    owner_type=ocr_data["owner_type"],
    usage=ocr_data["usage"],
    location="市区",
    taxpayer_type="小规模",
)
print(f"税率计算结果: {tax_result.total_rate*100:.3f}%")
print(tax_result.explanation)

# 构建 PropertyInput
p = PropertyInput(
    building_area=ocr_data["building_area"],
    structure=ocr_data["structure"],
    land_expire_date=ocr_data["land_expire_date"],
    build_year=ocr_data["build_year"],
    usage=ocr_data["usage"],
    owner_type=ocr_data["owner_type"],
    address=ocr_data["address"],
    city=ocr_data["city"],
    district=ocr_data["district"],
    # 市场参数（模拟值，实际应通过三源估算获取）
    monthly_rent_per_sqm=45.0,
    replacement_cost=4800.0,
    deposit_rate=0.015,
    # 用户输入参数
    effective_lease_rate=0.95,  # 商业物业有效出租率95%
    vacancy_rate=0.05,          # 商业物业空置率5%
    deposit_months=3,           # 商业物业押金3个月
    renewal_rate=0.70,          # 成新率70%
    lifespan=60,                # 钢混结构耐用年限60年
    # 报酬率分项（累加法）
    risk_free_rate=0.015,       # 一年期定期存款利率
    investment_risk=0.025,      # 商业物业投资风险较高
    management_burden=0.015,    # 管理负担补偿
    liquidity_discount=0.015,   # 缺乏流动性补偿
    investment_preference=0.0,  # 投资优惠率
    # 租金趋势
    stable_years=3,             # 前3年租金不变
    growth_rate=0.02,           # 之后年增长率2%
    # 税率
    tax_rate=tax_result.total_rate,
    tax_explanation=tax_result.explanation,
    # 费率（商业物业模板）
    management_fee_rate=0.015,  # 商业物业管理费率1.5%
    maintenance_fee_rate=0.01,  # 维修费率1%
    insurance_fee_rate=0.001,   # 保险费率0.1%
    # 可比案例
    comparable_rents=[
        {"desc": "湖滨东路临街商铺，面积50㎡", "rent": 42},
        {"desc": "黄石港商业街商铺，面积60㎡", "rent": 48},
        {"desc": "西塞山区沿街门面，面积70㎡", "rent": 45},
    ],
    valuation_date=ocr_data["valuation_date"],
    location="市区",
)

# 计算
r = calculate(p)

# 输出关键结果
print(f"\n{'='*50}")
print(f"估价对象: {p.address}")
print(f"建筑面积: {p.building_area}㎡")
print(f"用途: {p.usage} | 结构: {p.structure}")
print(f"{'='*50}")
print(f"收益期: {r.income_period}年 (土地剩余{r.land_remaining}年, 建筑物剩余{r.building_remaining}年)")
print(f"有效出租面积: {r.rentable_area}㎡")
print(f"年有效毛收入: {r.gross_income_per_sqm}元/㎡")
print(f"年运营费用: {r.opex_per_sqm}元/㎡")
print(f"年净收益: {r.net_income_per_sqm}元/㎡")
print(f"报酬率: {r.discount_rate*100:.2f}%")
print(f"V1(稳定期): {r.v1_per_sqm}元/㎡")
print(f"V2(增长期): {r.v2_per_sqm}元/㎡")
print(f"V3(残值): {r.v3_per_sqm}元/㎡")
print(f"单价: {r.unit_price}元/㎡")
print(f"总价: {r.total_price}元")
print(f"{'='*50}")

# 生成报告
report = generate(p, r)
path = save_report(report, "收益法测算_西塞山区湖滨东路38号_20260506.md")
print(f"\n报告已保存至: {path}")
