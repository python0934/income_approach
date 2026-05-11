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
from ocr import extract_from_images, fill_required_fields
from search import (get_deposit_rate, get_market_rent, get_replacement_cost,
                    query_vacancy_rate, query_renewal_rate,
                    query_discount_rate_components, query_rental_trend)
from tax import compute_tax
from calculator import PropertyInput, calculate
from report import generate, save_report
from report_docx import generate_docx_report
from map_module import analyze_location
from validator import apply_validation
from params import get_template, flush_warnings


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
    print("请依次输入同一份房产证的图片路径，输入空行结束：")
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
    """从 OCR 数据自动推断参数，无需用户交互。"""
    district = info.get("district", "")
    usage = info.get("usage", "")
    owner_type = info.get("owner_type", "")
    is_residential = "住宅" in usage

    info["location"] = "县城" if "县" in district else "市区"
    info["taxpayer_type"] = "一般" if owner_type == "企业" else "小规模"
    info["deposit_months"] = 2 if is_residential else 3

    print(f"\n【自动推断】区位：{info['location']}  纳税人：{info['taxpayer_type']}  "
          f"押金：{info['deposit_months']}个月")

    print("\n【有效出租率】请根据同类物业实际出租情况输入：")
    while True:
        hint = "住宅建议100%，商业/办公建议90%~95%"
        val = input(f"  有效出租率(%)（{hint}）：").strip()
        try:
            v = float(val)
            info["effective_lease_rate"] = v / 100 if v > 1 else v
            break
        except ValueError:
            print("  请输入数字。")
    print(f"  采用有效出租率：{info['effective_lease_rate']*100:.0f}%")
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

    Y_preview = (deposit_rate + info.get("investment_risk", 0)
                 + info.get("management_burden", 0)
                 + info.get("liquidity_discount", 0)
                 + info.get("investment_preference", 0))
    stable_years, growth_rate = query_rental_trend(city, usage, discount_rate=Y_preview)
    info["stable_years"] = stable_years
    info["growth_rate"] = growth_rate

    return info


def process_one(image_paths: list[str], idx: int) -> None:
    print(f"\n{'='*60}")
    print(f"处理估价对象 #{idx}（共{len(image_paths)}张图片）")
    print('='*60)

    # 1. OCR（多张图片合并）
    print("\n正在识别房产证图片...")
    info = extract_from_images(image_paths)
    info = fill_required_fields(info, skip_confirmations=True)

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
    monthly_rent, comparables = get_market_rent(info.get("address", ""), info.get("usage", ""), float(info.get("building_area", 0)), info.get("city") or "")
    replacement_cost = get_replacement_cost(info.get("city") or "", structure)

    # 5. 自动推断参数
    info = infer_auto_params(info)

    # 6. 税率自动计算
    tax_result = compute_tax(info["owner_type"], info["usage"], info["location"], info["taxpayer_type"])
    print(f"\n【税率判断结果】\n{tax_result.explanation}")
    tax_rate = tax_result.total_rate
    tax_explanation = tax_result.explanation

    # 7. AI 智能采集剩余参数
    info = collect_smart_inputs(info, deposit_rate, structure, lifespan)

    # 8. 获取费率模板（允许用户覆盖）
    template = get_template(info["usage"])
    mgmt_rate = template.get("management_fee_rate")
    maint_rate = template.get("maintenance_fee_rate")
    insur_rate = template.get("insurance_fee_rate")
    print(f"\n【费率模板】{info['usage']}物业")
    print(f"  管理费率：{mgmt_rate*100:.1f}%  维修费率：{maint_rate*100:.1f}%  保险费率：{insur_rate*100:.2f}%")
    override = input("  是否使用以上默认费率？[回车使用 / 输入n手动输入]：").strip().lower()
    if override == "n":
        mgmt_rate = _input_float("  管理费率(%)", mgmt_rate * 100) / 100
        maint_rate = _input_float("  维修费率(%)", maint_rate * 100) / 100
        insur_rate = _input_float("  保险费率(%)", insur_rate * 100) / 100

    # 9. 构建输入对象（确保 growth_rate < Y）
    Y_computed = (info["risk_free_rate"] + info["investment_risk"]
                  + info["management_burden"] + info["liquidity_discount"]
                  + info["investment_preference"])
    if info["growth_rate"] >= Y_computed:
        adjusted = round(Y_computed - 0.005, 4)
        print(f"  [自动修正] growth_rate({info['growth_rate']}) >= Y({Y_computed:.4f})，已调整为 {adjusted}")
        info["growth_rate"] = adjusted

    land_expire_str = info.get("land_expire_date")
    if not land_expire_str:
        while True:
            land_expire_str = input("  土地使用权终止日期（YYYY-MM-DD，必填）：").strip()
            if land_expire_str:
                info["land_expire_date"] = land_expire_str
                break
    land_expire = datetime.strptime(str(land_expire_str), "%Y-%m-%d").date()
    p = PropertyInput(
        building_area=float(info.get("building_area") or 0),
        structure=structure,
        land_expire_date=land_expire,
        build_year=int(info.get("build_year") or 0),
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
        valuation_date=info.get("valuation_date") or date.today(),
        location=info["location"],
        management_fee_rate=mgmt_rate,
        maintenance_fee_rate=maint_rate,
        insurance_fee_rate=insur_rate,
        warnings=flush_warnings(),
    )

    # 10. 计算
    print("\n【Step 10】规则校验...")
    apply_validation(p)
    result = calculate(p)

    # 结果合理性校验
    from result_validator import validate_result, validate_y_g_sensitivity
    rv = validate_result(result.unit_price, monthly_rent, info["city"], info["usage"])
    yg = validate_y_g_sensitivity(result.discount_rate, info["growth_rate"])
    for w in rv["warnings"] + yg["warnings"]:
        print(f"  {w}")
    if rv["warnings"] or yg["warnings"]:
        print(f"  反推隐含租金：{rv['implied_rent']}元/㎡，实际输入：{monthly_rent}元/㎡，偏差：{rv['deviation_pct']}%")

    # 11. 输出警告
    if p.warnings:
        print("\n【参数警告】以下参数使用了默认值，结果可能存在偏差：")
        for w in p.warnings:
            print(f"  - {w['message']}")

    # 12. 生成报告（Word 格式）
    safe_addr = info["address"].replace("/", "_").replace("\\", "_")[:30]
    filename = f"收益法测算_{safe_addr}_{date.today().strftime('%Y%m%d')}.docx"
    path = generate_docx_report(p, result, filename)

    print(f"\n【测算完成】")
    print(f"  单价：{result.unit_price:,.0f} 元/㎡")
    print(f"  总价：{result.total_price:,.0f} 元")
    print(f"  报告已保存至：{path}")


def main():
    print("=== 收益法自动估价系统 ===\n")
    idx = 1
    while True:
        print(f"\n--- 估价对象 #{idx} ---")
        paths = collect_image_paths()
        try:
            process_one(paths, idx)
        except Exception as e:
            print(f"\n  处理失败：{e}", file=sys.stderr)
        idx += 1
        again = input("\n继续处理下一个估价对象？[回车继续 / n退出]：").strip().lower()
        if again == "n":
            break
    print("\n全部处理完成。")


if __name__ == "__main__":
    main()
