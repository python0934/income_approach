# -*- coding: utf-8 -*-
"""
自动化端到端测试：真实 OCR 识别图片 → 预设参数 → 计算 → 生成报告
跳过所有手动输入，使用预设的合理参数值。
"""
import os
import sys

if sys.platform == "win32" and os.environ.get("PYTHONUTF8") != "1":
    import subprocess
    os.environ["PYTHONUTF8"] = "1"
    sys.exit(subprocess.call([sys.executable] + sys.argv))

sys.path.insert(0, os.path.dirname(__file__))

from datetime import date, datetime
from config import STRUCTURE_LIFESPAN
from ocr import extract_from_image
from tax import compute_tax
from calculator import PropertyInput, calculate
from report import generate, save_report
from map_module import analyze_location
from search import _qwen_query

IMAGE_PATH = r"E:\房产抵押估价报告项目相关材料\test_imgs_docs\西塞山区湖滨东路38 C1 C2 15号_正页.png"

PRESET_PARAMS = {
    "monthly_rent_per_sqm": 48.0,
    "replacement_cost": 1960.0,
    "vacancy_rate": 0.03,
    "effective_lease_rate": 1.0,
    "deposit_months": 2,
    "investment_risk": 0.015,
    "management_burden": 0.015,
    "liquidity_discount": 0.01,
    "investment_preference": -0.005,
    "stable_years": 3,
    "growth_rate": 0.03,
    "location": "市区",
    "taxpayer_type": "一般",
    "comparable_rents": [
        {"desc": "大上海周边临街商铺，面积106㎡", "rent": 47},
        {"desc": "花园广场临街商铺，面积40㎡", "rent": 50},
        {"desc": "黄石三中附近临街商铺，面积40㎡", "rent": 55},
    ],
}


def main():
    print("=" * 60)
    print("自动化端到端测试（真实 OCR + 预设参数）")
    print("=" * 60)

    # 1. OCR 识别
    print(f"\n[1/7] 正在 OCR 识别图片...\n  {IMAGE_PATH}")
    info = extract_from_image(IMAGE_PATH)
    print("\n  OCR 识别结果：")
    for k, v in info.items():
        print(f"    {k}: {v}")

    # 1.5 OCR 结果修正（图片识别可能不完整，用已知信息补全）
    ocr_fixes = {
        "address": "西塞山区湖滨东路38-C1-C2-15号",
        "city": "黄石市",
        "district": "西塞山区",
        "usage": "商业",
        "structure": "钢混结构",
        "build_year": "2008",
        "owner_type": "个人",
    }
    for k, default in ocr_fixes.items():
        if not info.get(k) or info[k] == "None":
            print(f"  [修正] {k}: {info.get(k)} → {default}")
            info[k] = default

    # 2. 区位分析（百度地图）
    address = info.get("address", "")
    print(f"\n[2/7] 正在获取区位信息... ({address})")
    location_desc = ""
    try:
        loc_result = analyze_location(address)
        if "error" not in loc_result:
            location_desc = loc_result.get("description", "")
            score = loc_result.get("location_score", 3)
            map_img = loc_result.get("map_image", "")
            print(f"  区位分析完成（评分 {score}/5）")
            if map_img:
                print(f"  静态地图已保存: {map_img}")
        else:
            print(f"  区位信息获取失败: {loc_result['error']}，跳过")
    except Exception as e:
        print(f"  区位分析异常: {e}，跳过")

    # 3. 联网查询存款利率（自动模式，无需手动确认）
    print("\n[3/7] 联网查询一年期定期存款利率...")
    deposit_rate = 0.015
    try:
        raw = _qwen_query(
            "请查询中国人民银行最新的一年期定期存款基准利率是多少。"
            "只返回一个数字（百分比形式，如1.5），不要其他文字。"
        )
        for token in raw.replace("%", "").split():
            try:
                val = float(token)
                deposit_rate = val / 100 if val > 1 else val
                print(f"  AI 查询结果: {val}%")
                break
            except ValueError:
                continue
        else:
            print(f"  AI 返回内容无法解析: {raw}，使用默认值 1.5%")
    except Exception as e:
        print(f"  联网查询失败: {e}，使用默认值 1.5%")
    print(f"  采用存款利率: {deposit_rate*100:.2f}%")

    # 4. 建筑结构与耐用年限
    structure = info.get("structure", "钢混结构")
    lifespan = STRUCTURE_LIFESPAN.get(structure, 60)
    build_year = int(info.get("build_year", 2008))
    age = date.today().year - build_year
    renewal_rate = round(max(0.0, 1 - age / lifespan), 2)
    print(f"\n[4/7] 建筑参数")
    print(f"  结构: {structure}，耐用年限: {lifespan}年")
    print(f"  楼龄: {age}年，成新率: {renewal_rate*100:.0f}%")

    # 5. 税率计算
    owner_type = info.get("owner_type", "企业")
    usage = info.get("usage", "商业")
    location = PRESET_PARAMS["location"]
    taxpayer_type = PRESET_PARAMS["taxpayer_type"]
    print(f"\n[5/7] 税率计算")
    tax_result = compute_tax(owner_type, usage, location, taxpayer_type)
    print(f"  {tax_result.explanation}")
    tax_rate = tax_result.total_rate
    tax_explanation = tax_result.explanation

    # 6. 构建输入并计算
    print(f"\n[6/7] 收益法计算...")
    land_expire_str = info.get("land_expire_date", "2046-07-24")
    land_expire = datetime.strptime(land_expire_str, "%Y-%m-%d").date()

    p = PropertyInput(
        building_area=float(info.get("building_area", 68.14)),
        structure=structure,
        land_expire_date=land_expire,
        build_year=build_year,
        usage=usage,
        owner_type=owner_type,
        address=address,
        city=info.get("city", "黄石市"),
        district=info.get("district", "西塞山区"),
        monthly_rent_per_sqm=PRESET_PARAMS["monthly_rent_per_sqm"],
        replacement_cost=PRESET_PARAMS["replacement_cost"],
        deposit_rate=deposit_rate,
        effective_lease_rate=PRESET_PARAMS["effective_lease_rate"],
        vacancy_rate=PRESET_PARAMS["vacancy_rate"],
        deposit_months=PRESET_PARAMS["deposit_months"],
        renewal_rate=renewal_rate,
        lifespan=lifespan,
        risk_free_rate=deposit_rate,
        investment_risk=PRESET_PARAMS["investment_risk"],
        management_burden=PRESET_PARAMS["management_burden"],
        liquidity_discount=PRESET_PARAMS["liquidity_discount"],
        investment_preference=PRESET_PARAMS["investment_preference"],
        stable_years=PRESET_PARAMS["stable_years"],
        growth_rate=PRESET_PARAMS["growth_rate"],
        tax_rate=tax_rate,
        tax_explanation=tax_explanation,
        comparable_rents=PRESET_PARAMS["comparable_rents"],
        valuation_date=date.today(),
        location=location,
    )

    result = calculate(p)
    print(f"  单价: {result.unit_price:,.0f} 元/㎡")
    print(f"  总价: {result.total_price:,.0f} 元")

    # 7. 生成报告
    print(f"\n[7/7] 生成报告...")
    report_text = generate(p, result, location_description=location_desc)
    safe_addr = address.replace("/", "_").replace("\\", "_")[:30]
    filename = f"收益法测算_{safe_addr}_{date.today().strftime('%Y%m%d')}.md"
    path = save_report(report_text, filename)

    print(f"\n{'=' * 60}")
    print(f"测试完成！")
    print(f"  估价对象: {address}")
    print(f"  建筑面积: {p.building_area} ㎡")
    print(f"  单价: {result.unit_price:,.0f} 元/㎡")
    print(f"  总价: {result.total_price:,.0f} 元")
    print(f"  报告已保存至: {path}")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
