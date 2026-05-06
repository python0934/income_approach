# -*- coding: utf-8 -*-
"""
测试：深圳福田区安峦公馆C座103 房产证OCR识别
"""
import os
import sys

if sys.platform == "win32" and os.environ.get("PYTHONUTF8") != "1":
    import subprocess
    os.environ["PYTHONUTF8"] = "1"
    sys.exit(subprocess.call([sys.executable] + sys.argv))

from datetime import date
from ocr import extract_from_image, _get_image_date, _normalize_date

IMAGE_PATH = r"C:\Users\朱清琳\xwechat_files\wxid_3b5v4ne3gnvs22_3588\msg\file\2026-05\安峦公馆C座103.jpg"

print("=" * 60)
print("测试：深圳福田区安峦公馆C座103 房产证OCR")
print("=" * 60)

# 1. 获取图片日期（价值时点）
print("\n【1】获取图片日期（价值时点）...")
img_date = _get_image_date(IMAGE_PATH)
print(f"  图片日期: {img_date}")

# 2. OCR识别
print("\n【2】OCR识别房产证内容...")
result = extract_from_image(IMAGE_PATH)
print(f"\n  识别结果:")
for k, v in result.items():
    print(f"    {k}: {v}")

# 3. 校验关键字段
print("\n【3】校验关键字段...")
expected = {
    "owner_name": "庄泽楠",
    "city": "深圳",
    "district": "福田区",
    "usage": "商业",  # 居住用地/商业，用途应为商业
    "building_area": "96.37",
    "land_expire_date": "2082-11-29",
    "build_year": "2018",
}

passed = 0
failed = 0
for field, expect in expected.items():
    actual = str(result.get(field, "")).strip()
    # 灵活匹配：期望值包含在实际值中即可
    if expect in actual or actual in expect:
        print(f"  ✓ {field}: {actual}")
        passed += 1
    else:
        print(f"  ✗ {field}: 期望含「{expect}」, 实际「{actual}」")
        failed += 1

# 4. 特殊字段检查
print("\n【4】特殊字段检查...")
# 地址应包含"福田区香蜜湖街道安峦公馆C座103"
addr = result.get("address", "")
if "安峦公馆" in addr or "安峦" in addr or "安㟢" in addr:
    print(f"  ✓ 地址含安峦公馆: {addr}")
    passed += 1
else:
    print(f"  ✗ 地址未识别到安峦公馆: {addr}")
    failed += 1

# 权利人性质应为个人
owner_type = result.get("owner_type", "")
if "个人" in owner_type:
    print(f"  ✓ 权利人性质: {owner_type}")
    passed += 1
else:
    print(f"  ✗ 权利人性质: 期望「个人」, 实际「{owner_type}」")
    failed += 1

# 土地终止日期规范化
raw_date = result.get("land_expire_date", "")
normalized = _normalize_date(raw_date) if raw_date else ""
print(f"  土地终止日期原始: {raw_date} → 规范化: {normalized}")

print(f"\n{'='*60}")
print(f"测试结果: {passed} 通过, {failed} 失败")
print(f"{'='*60}")
