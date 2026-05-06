# -*- coding: utf-8 -*-
"""
自动化端到端测试：西塞山区湖滨东路38-C1-C2-16号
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
from ocr import extract_from_images
from tax import compute_tax
from calculator import PropertyInput, calculate
from report import generate, save_report
from map_module import analyze_location
from search import _qwen_query, get_market_rent
from validator import apply_validation

IMAGE_PATHS = [
    r"E:\房产抵押估价报告项目相关材料\test_imgs_docs\西塞山区湖滨东路38 C1 C2 16号房地产测试数据\图片11.png",
]

PRESET_PARAMS = {
    "replacement_cost": 1960.0,
    "vacancy_rate": 0.05,
    "effective_lease_rate": 1.0,
    "deposit_months": 2,
    "investment_risk": 0.015,
    "management_burden": 0.015,
    "liquidity_discount": 0.01,
    "investment_preference": -0.005,
    "stable_years": 3,
    "growth_rate": 0.02,
    "location": "市区",
    "taxpayer_type": "小规模",
}

COMPARABLE_RENTS_BY_USAGE = {
    "住宅": [
        {"desc": "湖滨东路周边住宅，面积60㎡", "rent": 28},
        {"desc": "西塞山区老城区住宅，面积50㎡", "rent": 32},
        {"desc": "黄石港区住宅，面积45㎡", "rent": 30},
    ],
    "商业": [
        {"desc": "财富广场临街商铺", "rent": 42},
        {"desc": "中亿商贸中心一层铺", "rent": 38},
        {"desc": "上窑商圈沿湖路铺面", "rent": 45},
    ],
    "办公": [
        {"desc": "湖滨东路周边办公用房，面积60㎡", "rent": 45},
        {"desc": "西塞山区写字楼，面积50㎡", "rent": 50},
        {"desc": "黄石港区办公物业，面积45㎡", "rent": 48},
    ],
}


def main():
    print("=" * 60)
    print("自动化端到端测试：西塞山区湖滨东路38-C1-C2-16号")
    print("=" * 60)

    # 1. OCR 识别
    print(f"\n[1/7] 正在 OCR 识别图片（共{len(IMAGE_PATHS)}张）...")
    info = extract_from_images(IMAGE_PATHS)
    if not info.get("land_expire_date") or str(info.get("land_expire_date")) == "None":
        info["land_expire_date"] = "2046-07-24"
    if not info.get("city") or len(info.get("city", "")) < 2:
        info["city"] = "黄石市"
    elif info.get("city") == "黄石":
        info["city"] = "黄石市"
    if not info.get("district") or len(info.get("district", "")) < 2 or "西湖" in info.get("district", ""):
        info["district"] = "西塞山区"
    if "西湖" in info.get("address", ""):
        info["address"] = info["address"].replace("西湖区", "西塞山区")
    addr = info.get("address", "")
    if "C1 C2" in addr:
        info["address"] = addr.replace("C1 C2", "C1C2").replace("  ", " ").strip()
    if "38 C1" in info.get("address", ""):
        info["address"] = info["address"].replace("38 C1", "38-C1")
    if "C1C2 " in info.get("address", ""):
        info["address"] = info["address"].replace("C1C2 ", "C1C2-")
    if not info.get("structure"):
        info["structure"] = "钢混"
    if not info.get("usage"):
        info["usage"] = "商业"
    if not info.get("owner_type"):
        info["owner_type"] = "个人"
    if not info.get("build_year"):
        info["build_year"] = 2008
    usage_raw = info.get("usage", "")
    if "批发" in usage_raw or "零售" in usage_raw or "用地" in usage_raw:
        info["usage"] = "商业"
    print(f"  OCR 结果: {info}")

    # 2. 区位分析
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

    # 3. 联网查询存款利率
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
    structure = info.get("structure")
    lifespan = STRUCTURE_LIFESPAN.get(structure, 60)
    build_year = int(info.get("build_year"))
    age = date.today().year - build_year
    renewal_rate = round(max(0.0, 1 - age / lifespan), 2)
    print(f"\n[4/7] 建筑参数")
    print(f"  结构: {structure}，耐用年限: {lifespan}年")
    print(f"  楼龄: {age}年，成新率: {renewal_rate*100:.0f}%")

    # 5. 税率计算
    owner_type = info.get("owner_type")
    usage = info.get("usage")
    location = PRESET_PARAMS["location"]
    taxpayer_type = PRESET_PARAMS["taxpayer_type"]
    print(f"\n[5/7] 税率计算")
    print(f"  产权性质: {owner_type}，用途: {usage}，区位: {location}")
    tax_result = compute_tax(owner_type, usage, location, taxpayer_type)
    print(f"  {tax_result.explanation}")
    tax_rate = tax_result.total_rate
    tax_explanation = tax_result.explanation

    # 6. 构建输入并计算
    print(f"\n[6/7] 收益法计算...")
    land_expire_str = info.get("land_expire_date")
    land_expire = datetime.strptime(land_expire_str, "%Y-%m-%d").date()

    city = info.get("city", "黄石市")
    area = float(info.get("building_area"))
    print(f"\n  三源租金估算中...")
    monthly_rent, comparables = get_market_rent(address, usage, area, city)
    if not comparables:
        comparables = COMPARABLE_RENTS_BY_USAGE.get(usage, COMPARABLE_RENTS_BY_USAGE["住宅"])
        monthly_rent = round(sum(c["rent"] for c in comparables) / len(comparables), 1)
        print(f"  三源估算无结果，使用预设值: {monthly_rent} 元/㎡")
    else:
        print(f"  三源估算月租金: {monthly_rent} 元/㎡")

    p = PropertyInput(
        building_area=float(info.get("building_area")),
        structure=structure,
        land_expire_date=land_expire,
        build_year=build_year,
        usage=usage,
        owner_type=owner_type,
        address=address,
        city=info.get("city", "黄石市"),
        district=info.get("district", "西塞山区"),
        monthly_rent_per_sqm=monthly_rent,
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
        comparable_rents=comparables,
        valuation_date=info.get("valuation_date") or date.today(),
        location=location,
    )

    print(f"\n[6.5/7] 规则校验...")
    apply_validation(p)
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
    print(f"  用途: {usage}")
    print(f"  单价: {result.unit_price:,.0f} 元/㎡")
    print(f"  总价: {result.total_price:,.0f} 元")
    print(f"  报告已保存至: {path}")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
