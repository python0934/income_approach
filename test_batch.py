# -*- coding: utf-8 -*-
"""
批量测试脚本：自动处理多张房产证图片，所有交互步骤使用默认值。
用法：PYTHONUTF8=1 python test_batch.py
"""
import os
import sys

if sys.platform == "win32" and os.environ.get("PYTHONUTF8") != "1":
    import subprocess
    os.environ["PYTHONUTF8"] = "1"
    sys.exit(subprocess.call([sys.executable] + sys.argv))

import glob
from datetime import date, datetime
from unittest.mock import patch

from config import STRUCTURE_LIFESPAN
from ocr import extract_from_image
from search import (get_deposit_rate, get_market_rent, get_replacement_cost,
                    query_vacancy_rate, query_renewal_rate,
                    query_discount_rate_components, query_rental_trend)
from tax import compute_tax
from calculator import PropertyInput, calculate
from report import generate, save_report
from map_module import analyze_location

IMAGE_DIR = r"E:\relevant_project_doc\房地产images"


def _auto_input(prompt, default=""):
    """替换 input()，直接返回空字符串（接受默认值）。月租金手动输入时返回兜底值。"""
    print(f"  [自动] {prompt.strip()} → 回车（默认）")
    # get_market_rent 手动分支要求必须输入月租金，空字符串会崩溃
    if "月租金" in prompt and "默认" not in prompt:
        return "50"
    return ""


def process_one_auto(image_path: str, idx: int) -> None:
    print(f"\n{'='*60}")
    print(f"处理估价对象 #{idx}：{os.path.basename(image_path)}")
    print('='*60)

    # 1. OCR（真实调用）
    print("\n正在识别房产证图片...")
    info = extract_from_image(image_path)
    print(f"  OCR结果：{info}")

    # 自动确认 OCR 字段（跳过 confirm_and_patch 交互）
    for key in ["owner_type", "address", "city", "usage", "building_area",
                "land_expire_date", "build_year"]:
        if not info.get(key):
            print(f"  警告：必填字段 {key} 为空，跳过此图片。")
            return
    # 容错：缺失字段补默认值
    if not info.get("district"):
        info["district"] = ""
    if not info.get("structure"):
        info["structure"] = "钢混结构"
        print("  structure 未识别，默认使用：钢混结构")

    # 2. 区位分析
    print("\n正在获取区位信息...")
    loc_result = analyze_location(info.get("address", ""))
    location_desc = ""
    location_map = ""
    if "error" not in loc_result:
        location_desc = loc_result.get("description", "")
        location_map = loc_result.get("map_image", "")
        score = loc_result.get("location_score", 3)
        print(f"  区位分析完成（评分{score}/5）")
    else:
        print(f"  区位信息获取失败: {loc_result['error']}，跳过")

    # 3. 耐用年限
    structure = info.get("structure", "")
    lifespan = STRUCTURE_LIFESPAN.get(structure, 50)
    print(f"\n  建筑结构：{structure}，耐用年限：{lifespan}年")

    # 4-7. 联网查询（用 _auto_input 替换所有 input）
    with patch("builtins.input", side_effect=_auto_input):
        deposit_rate = get_deposit_rate()
        monthly_rent, comparables = get_market_rent(
            info["address"], info["usage"], float(info["building_area"])
        )
        replacement_cost = get_replacement_cost(info["city"], structure)

        # 自动推断参数
        district = info.get("district", "")
        usage = info.get("usage", "")
        is_residential = "住宅" in usage
        location = "县城" if "县" in district else "市区"
        taxpayer_type = "一般" if info.get("owner_type") == "企业" else "小规模"
        effective_lease_rate = 1.0 if is_residential else 0.95
        deposit_months = 2 if is_residential else 3
        info["location"] = location
        info["taxpayer_type"] = taxpayer_type
        info["effective_lease_rate"] = effective_lease_rate
        info["deposit_months"] = deposit_months

        # 税率
        tax_result = compute_tax(info["owner_type"], usage, location, taxpayer_type)
        tax_rate = tax_result.total_rate
        print(f"\n【税率】{tax_result.explanation}")

        # 其余参数
        info["vacancy_rate"] = query_vacancy_rate(info["city"], district, usage)
        info["renewal_rate"] = query_renewal_rate(
            structure, int(info["build_year"]), date.today().year, lifespan
        )
        info["risk_free_rate"] = deposit_rate
        components = query_discount_rate_components(info["city"], usage)
        info.update(components)
        stable_years, growth_rate = query_rental_trend(info["city"], usage)

    # 8. 构建输入对象
    land_expire = datetime.strptime(info["land_expire_date"], "%Y-%m-%d").date()
    p = PropertyInput(
        building_area=float(info["building_area"]),
        structure=structure,
        land_expire_date=land_expire,
        build_year=int(info["build_year"]),
        usage=usage,
        owner_type=info["owner_type"],
        address=info["address"],
        city=info["city"],
        district=district,
        monthly_rent_per_sqm=monthly_rent,
        replacement_cost=replacement_cost,
        deposit_rate=deposit_rate,
        effective_lease_rate=effective_lease_rate,
        vacancy_rate=info["vacancy_rate"],
        deposit_months=deposit_months,
        renewal_rate=info["renewal_rate"],
        lifespan=lifespan,
        risk_free_rate=deposit_rate,
        investment_risk=info["investment_risk"],
        management_burden=info["management_burden"],
        liquidity_discount=info["liquidity_discount"],
        investment_preference=info["investment_preference"],
        stable_years=stable_years,
        growth_rate=growth_rate,
        tax_rate=tax_rate,
        tax_explanation=tax_result.explanation,
        comparable_rents=comparables,
        valuation_date=date.today(),
        location=location,
    )

    # 9. 计算
    result = calculate(p)

    # 10. 生成报告
    report_text = generate(p, result, location_description=location_desc)
    safe_addr = info["address"].replace("/", "_").replace("\\", "_")[:30]
    filename = f"收益法测算_{safe_addr}_{date.today().strftime('%Y%m%d')}.md"
    path = save_report(report_text, filename)

    print(f"\n【测算完成】")
    print(f"  地址：{info['address']}")
    print(f"  单价：{result.unit_price:,.0f} 元/㎡")
    print(f"  总价：{result.total_price:,.0f} 元")
    print(f"  报告：{path}")


def main():
    images = sorted(glob.glob(os.path.join(IMAGE_DIR, "*.png")) +
                    glob.glob(os.path.join(IMAGE_DIR, "*.jpg")) +
                    glob.glob(os.path.join(IMAGE_DIR, "*.jpeg")))
    if not images:
        print(f"未找到图片：{IMAGE_DIR}")
        return

    print(f"=== 批量收益法估价测试 ===")
    print(f"共找到 {len(images)} 张图片\n")

    results = []
    for i, img in enumerate(images, 1):
        try:
            process_one_auto(img, i)
            results.append((img, "成功"))
        except Exception as e:
            print(f"\n  处理失败：{e}", file=sys.stderr)
            results.append((img, f"失败：{e}"))

    print(f"\n{'='*60}")
    print("批量处理汇总：")
    for img, status in results:
        print(f"  {os.path.basename(img)}: {status}")


if __name__ == "__main__":
    main()
