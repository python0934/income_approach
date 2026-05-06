# -*- coding: utf-8 -*-
import os
import re
import base64
import io
import json
from openai import OpenAI
from PIL import Image
from config import DASHSCOPE_API_KEY, DASHSCOPE_BASE_URL, DASHSCOPE_MODEL

_client = OpenAI(api_key=DASHSCOPE_API_KEY, base_url=DASHSCOPE_BASE_URL)

EXTRACT_PROMPT = """请从这张房产证图片中提取以下字段，以JSON格式返回，字段不存在时值为null：
{
  "owner_type": "权利人性质，个人/企业",
  "owner_name": "权利人姓名或企业名称",
  "address": "房屋坐落地址",
  "city": "所在城市",
  "district": "所在区县",
  "usage": "房屋用途，如住宅/商业/办公等",
  "building_area": "建筑面积（数字，单位㎡）",
  "structure": "建筑结构，如钢混结构/砖混结构等",
  "land_expire_date": "土地使用权终止日期，格式YYYY-MM-DD",
  "build_year": "建成年份（四位数字，如2008）"
}
重要要求：
1. 所有字段必须严格按照图片中的文字原样抄写，不得推断、补全或修改任何内容
2. 地址、城市、区县等字段必须与图片完全一致，禁止根据常识猜测
3. 只返回JSON，不要其他文字"""


def _load_image(path: str, upscale: bool = True) -> tuple:
    """读取图片，短边不足1500px时放大，超10MB时压缩，返回 (base64字符串, mime_type)。"""
    img = Image.open(path)
    if img.mode == "RGBA":
        img = img.convert("RGB")

    if upscale:
        min_side = min(img.size)
        if min_side < 1500:
            scale = 1500 / min_side
            new_size = (int(img.width * scale), int(img.height * scale))
            img = img.resize(new_size, Image.LANCZOS)

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90, optimize=True)
    data = buf.getvalue()

    quality = 90
    while len(data) > 10 * 1024 * 1024 and quality > 10:
        quality -= 5
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=quality, optimize=True)
        data = buf.getvalue()

    return base64.standard_b64encode(data).decode("utf-8"), "image/jpeg"


def extract_from_image(image_path: str) -> dict:
    b64, mime_type = _load_image(image_path)
    response = _client.chat.completions.create(
        model=DASHSCOPE_MODEL,
        messages=[{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{b64}"}},
            {"type": "text", "text": EXTRACT_PROMPT},
        ]}],
        temperature=0.1,
        max_tokens=1024,
    )
    raw = response.choices[0].message.content.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1].rsplit("```", 1)[0]
    return json.loads(raw)


def _normalize_date(val: str) -> str:
    """将中文日期（2046年7月24日）转为 YYYY-MM-DD，已是标准格式则原样返回。"""
    m = re.match(r"(\d{4})年(\d{1,2})月(\d{1,2})日?", str(val))
    if m:
        return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    return val


def _get_image_date(path: str):
    """从图片 EXIF 读取拍摄日期，失败返回 None。"""
    try:
        img = Image.open(path)
        exif = img._getexif()
        if exif:
            # 36867: DateTimeOriginal, 36868: DateTimeDigitized, 306: DateTime
            for tag in (36867, 36868, 306):
                val = exif.get(tag)
                if val:
                    from datetime import datetime
                    return datetime.strptime(val[:10], "%Y:%m:%d").date()
    except Exception:
        pass
    return None


def extract_from_images(image_paths: list) -> dict:
    """识别多张图片并合并，非空值优先，后页覆盖前页的 None。"""
    merged = {}
    if image_paths:
        img_date = _get_image_date(image_paths[0])
        if img_date:
            merged["valuation_date"] = img_date
    for path in image_paths:
        print(f"  识别: {os.path.basename(path)}")
        try:
            info = extract_from_image(path)
            print(f"    识别结果: {info}")
            for k, v in info.items():
                if v is not None and str(v) != "None":
                    merged[k] = v
                elif k not in merged:
                    merged[k] = v
        except Exception as e:
            print(f"  识别失败: {e}，跳过")
    if merged.get("land_expire_date"):
        merged["land_expire_date"] = _normalize_date(merged["land_expire_date"])
    return merged


REQUIRED_FIELDS = {
    "land_expire_date": "土地使用权终止日期（YYYY-MM-DD）",
    "building_area": "建筑面积（㎡）",
    "address": "房屋坐落地址",
    "usage": "房屋用途（住宅/商业/办公等）",
    "build_year": "建成年份（四位数字，如2008）",
}

CONFIRM_FIELDS = {
    "usage": "房屋用途",
    "owner_type": "权利人性质（个人/企业）",
    "structure": "建筑结构",
}


def fill_required_fields(info: dict) -> dict:
    """关键字段需用户确认，必填字段缺失时询问。"""
    for key, label in CONFIRM_FIELDS.items():
        current = info.get(key)
        if current and str(current) != "None":
            val = input(f"  {label} [OCR识别: {current}]（回车确认，或输入正确值）：").strip()
            if val:
                info[key] = val
        else:
            while True:
                val = input(f"  {label}（未识别到，请输入）：").strip()
                if val:
                    info[key] = val
                    break
    for key, label in REQUIRED_FIELDS.items():
        if key in CONFIRM_FIELDS:
            continue
        while not info.get(key) or str(info.get(key)) == "None":
            val = input(f"  {label}（必填）：").strip()
            if val:
                info[key] = val
    return info
