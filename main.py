# -*- coding: utf-8 -*-
"""
主流程入口：批量处理多个估价对象图片，输出收益法测算报告
"""
import os
import sys

if sys.platform == "win32" and os.environ.get("PYTHONUTF8") != "1":
    import subprocess
    os.environ["PYTHONUTF8"] = "1"
    sys.exit(subprocess.call([sys.executable] + sys.argv))
from datetime import date, datetime

from config import STRUCTURE_LIFESPAN
from ocr import extract_from_image, confirm_and_patch
from search import (get_deposit_rate, get_market_rent, get_replacement_cost,
                    query_vacancy_rate, query_renewal_rate,
                    query_discount_rate_components, query_rental_trend)
from tax import compute_tax
from calculator import PropertyInput, calculate
from report import generate, save_report
from map_module import analyze_location


def _input_float(prompt: str, default: float = None) -> float:
    hint = f"（默认{default}）" if default is not None else ""
    while True:
        val = input(f"  {prompt}{hint}：").strip()
        if val == "" and default is not None:
            return default
        try:
            return float(val)
        except ValueError:
            print("  请输入数字。")


def _input_int(prompt: str, default: int = None) -> int:
    hint = f"（默认{default}）" if default is not None else ""
    while True:
        val = input(f"  {prompt}{hint}：").strip()
        if val == "" and default is not None:
            return default
        try:
            return int(val)
        except ValueError:
            print("  请输入整数。")


def collect_image_paths() -> list[str]:
    print("请依次输入房产证图片路径，输入空行结束：")
    paths = []
    while True:
        p = input(f"  图片{len(paths)+1}路径：").strip().strip('"')
        if not p:
            if paths:
                break
            print("  至少输入一张图片。")
            continue
        if not os.path.exists(p):
            print(f"  文件不存在：{p}")
            continue
        paths.append(p)
    return paths


def infer_auto_params(info: dict) -> dict:
    """从 OCR 数据自动推断无需用户交互的参数。"""
    district = info.get("district", "")
    usage = info.get("usage", "")
    owner_type = info.get("owner_type", "")
    is_residential = "住宅" in usage

    location = "县城" if "县" in district else "市区"
    taxpayer_type = "一般" if owner_type == "企业" else "小规模"
    effective_lease_rate = 1.0 if is_residential else 0.95
    deposit_months = 2 if is_residential else 3

    print("\n【自动推断参数】（直接回车全部确认，输入'n'逐项修改）")
    print(f"  区位：{location}  纳税人类型：{taxpayer_type}")
    print(f"  有效出租率：{effective_lease_rate*100:.0f}%  押金月数：{deposit_months}个月")
    choice = input("  确认以上参数？[回车确认 / n逐项修改]：").strip().lower()
    if choice == "n":
        loc_in = input(f"  区位（市区/县城/农村）[{location}]：").strip()
        if loc_in:
            location = loc_in
        tp_in = input(f"  纳税人类型（一般/小规模）[{taxpayer_type}]：").strip()
        if tp_in:
            taxpayer_type = tp_in
        elr_in = input(f"  有效出租率（0-1）[{effective_lease_rate}]：").strip()
        if elr_in:
            effective_lease_rate = float(elr_in)
        dm_in = input(f"  押金月数[{deposit_months}]：").strip()
        if dm_in:
            deposit_months = int(dm_in)

    info["location"] = location
    info["taxpayer_type"] = taxpayer_type
    info["effective_lease_rate"] = effective_lease_rate
    info["deposit_months"] = deposit_months
    return info


def collect_smart_inputs(info: dict, deposit_rate: float, structure: str, lifespan: int) -> dict:
    """AI 联网查询 + 用户确认模式采集参数。"""
    city = info.get("city", "")
    district = info.get("district", "")
    usage = info.get("usage", "")
    build_year = int(info.get("build_year", date.today().year))

    info["vacancy_rate"] = query_vacancy_rate(city, district, usage)
    info["renewal_rate"] = query_renewal_rate(structure, build_year, date.today().year, lifespan)

    print(f"\n  无风险报酬率（一年期存款利率）：{deposit_rate*100:.2f}%（自动取用）")
    info["risk_free_rate"] = deposit_rate
    components = query_discount_rate_components(city, usage)
    info.update(components)

    stable_years, growth_rate = query_rental_trend(city, usage)
    info["stable_years"] = stable_years
    info["growth_rate"] = growth_rate

    return info


def process_one(image_path: str, idx: int) -> None:
    print(f"\n{'='*60}")
    print(f"处理估价对象 #{idx}：{image_path}")
    print('='*60)

    # 1. OCR
    print("\n正在识别房产证图片...")
    info = extract_from_image(image_path)
    info = confirm_and_patch(info)

    # 2. 区位分析（百度地图）
    print("\n正在获取区位信息...")
    loc_result = analyze_location(info.get("address", ""))
    location_desc = ""
    location_map = ""
    if "error" not in loc_result:
        location_desc = loc_result.get("description", "")
        location_map = loc_result.get("map_image", "")
        score = loc_result.get("location_score", 3)
        print(f"  区位分析完成（评分{score}/5）")
        if location_map:
            print(f"  静态地图已保存: {location_map}")
    else:
        print(f"  区位信息获取失败: {loc_result['error']}，将跳过")

    # 3. 建筑物耐用年限（查规范）
    structure = info.get("structure", "")
    lifespan = STRUCTURE_LIFESPAN.get(structure)
    if lifespan is None:
        print(f'\n  未能自动识别结构类型"{structure}"对应的耐用年限。')
        lifespan = _input_int("请手动输入建筑物耐用年限（年）")

    # 4. 联网查询
    deposit_rate = get_deposit_rate()
    monthly_rent, comparables = get_market_rent(info["address"], info["usage"], float(info["building_area"]))
    replacement_cost = get_replacement_cost(info["city"], structure)

    # 5. 自动推断参数
    info = infer_auto_params(info)

    # 6. 税率自动计算
    tax_result = compute_tax(info["owner_type"], info["usage"], info["location"], info["taxpayer_type"])
    print(f"\n【税率判断结果】\n{tax_result.explanation}")
    confirm = input("\n  是否采用以上税率？（直接回车确认，输入新税率则覆盖）：").strip()
    if confirm:
        tax_rate = float(confirm)
        tax_explanation = f"  · 用户手动指定合计税率：{tax_rate*100:.3f}%"
    else:
        tax_rate = tax_result.total_rate
        tax_explanation = tax_result.explanation

    # 7. AI 智能采集剩余参数
    info = collect_smart_inputs(info, deposit_rate, structure, lifespan)

    # 8. 构建输入对象
    land_expire = datetime.strptime(info["land_expire_date"], "%Y-%m-%d").date()
    p = PropertyInput(
        building_area=float(info["building_area"]),
        structure=structure,
        land_expire_date=land_expire,
        build_year=int(info["build_year"]),
        usage=info["usage"],
        owner_type=info["owner_type"],
        address=info["address"],
        city=info["city"],
        district=info.get("district", ""),
        monthly_rent_per_sqm=monthly_rent,
        replacement_cost=replacement_cost,
        deposit_rate=deposit_rate,
        effective_lease_rate=info["effective_lease_rate"],
        vacancy_rate=info["vacancy_rate"],
        deposit_months=info["deposit_months"],
        renewal_rate=info["renewal_rate"],
        lifespan=lifespan,
        risk_free_rate=info["risk_free_rate"],
        investment_risk=info["investment_risk"],
        management_burden=info["management_burden"],
        liquidity_discount=info["liquidity_discount"],
        investment_preference=info["investment_preference"],
        stable_years=info["stable_years"],
        growth_rate=info["growth_rate"],
        tax_rate=tax_rate,
        tax_explanation=tax_explanation,
        comparable_rents=comparables,
        valuation_date=date.today(),
        location=info["location"],
    )

    # 9. 计算
    result = calculate(p)

    # 10. 生成报告
    report_text = generate(p, result, location_description=location_desc)
    safe_addr = info["address"].replace("/", "_").replace("\\", "_")[:30]
    filename = f"收益法测算_{safe_addr}_{date.today().strftime('%Y%m%d')}.md"
    path = save_report(report_text, filename)

    print(f"\n【测算完成】")
    print(f"  单价：{result.unit_price:,.0f} 元/㎡")
    print(f"  总价：{result.total_price:,.0f} 元")
    print(f"  报告已保存至：{path}")


def main():
    print("=== 收益法自动估价系统 ===\n")
    paths = collect_image_paths()
    for i, path in enumerate(paths, 1):
        try:
            process_one(path, i)
        except Exception as e:
            print(f"\n  处理失败：{e}", file=sys.stderr)
            continue
    print("\n全部处理完成。")


if __name__ == "__main__":
    main()
