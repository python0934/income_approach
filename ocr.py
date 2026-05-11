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
  "building_area": "建筑面积（数字，单位㎡，注意：必须取"建筑面积"字段，不是"套内建筑面积"）",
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
    """从图片 EXIF 或文件创建日期获取价值时点，失败返回 None。

    优先级：EXIF DateTimeOriginal > EXIF DateTime > 文件 ctime
    """
    from datetime import datetime
    from PIL.ExifTags import Base

    # 优先读取 EXIF
    try:
        img = Image.open(path)
        exif = img.getexif()
        if exif:
            # DateTimeOriginal (36867) 是拍摄时间
            for tag_id in [36867, 306]:  # DateTimeOriginal, DateTime
                if tag_id in exif:
                    dt_str = exif[tag_id]
                    if isinstance(dt_str, str):
                        # EXIF 日期格式：'2026:04:30 14:23:45'
                        dt = datetime.strptime(dt_str, "%Y:%m:%d %H:%M:%S")
                        return dt.date()
    except Exception:
        pass

    # Fallback 到文件创建时间
    try:
        ctime = os.path.getctime(path)
        return datetime.fromtimestamp(ctime).date()
    except Exception:
        pass
    return None


def extract_from_images(image_paths: list) -> dict:
    """识别多张图片并合并，先到的非空值优先（正页数据权威性高于附页）。"""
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
                existing = merged.get(k)
                if existing is not None and str(existing) != "None":
                    continue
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

_STRUCTURE_ALIASES = {
    "钢混": "钢混结构",
    "钢筋混凝土": "钢混结构",
    "钢筋混凝土结构": "钢混结构",
    "钢": "钢结构",
    "混合": "混合结构",
    "砖混": "砖混结构",
    "砖木": "砖木结构",
    "简易": "简易结构",
}

_USAGE_MAPPING = {
    # 土地用途 → 房屋用途
    "居住用地/商业": "商业",
    "商业/居住用地": "商业",
    "商住": "商业",
    "商住混合": "商业",
    "商业服务业设施用地": "商业",
    "商服": "商业",
    "商业金融": "商业",
    "批发零售": "商业",
    "住宅用地": "住宅",
    "居住用地": "住宅",
    "城镇住宅用地": "住宅",
    "办公用地": "办公",
    "商务办公": "办公",
    "工业用地": "工业",
}


def _normalize_structure(raw: str) -> str:
    """将 OCR 识别的结构简写规范化为 STRUCTURE_LIFESPAN 的标准 key。"""
    from config import STRUCTURE_LIFESPAN
    s = raw.strip()
    if s in STRUCTURE_LIFESPAN:
        return s
    if s in _STRUCTURE_ALIASES:
        return _STRUCTURE_ALIASES[s]
    if not s.endswith("结构"):
        candidate = s + "结构"
        if candidate in STRUCTURE_LIFESPAN:
            return candidate
    return s


def _normalize_usage(raw: str) -> str:
    """将土地用途转换为标准房屋用途（住宅/商业/办公/工业）。"""
    s = raw.strip()

    # 直接匹配标准用途
    if s in ["住宅", "商业", "办公", "工业"]:
        return s

    # 查映射表
    if s in _USAGE_MAPPING:
        return _USAGE_MAPPING[s]

    # 模糊匹配
    if "住宅" in s or "居住" in s:
        return "住宅"
    if "商业" in s or "商服" in s or "商铺" in s or "底商" in s:
        return "商业"
    if "办公" in s or "写字楼" in s:
        return "办公"
    if "工业" in s or "厂房" in s:
        return "工业"

    return s


def fill_required_fields(info: dict, skip_confirmations: bool = False) -> dict:
    """关键字段需用户确认，必填字段缺失时必须输入。

    Args:
        info: OCR 识别结果
        skip_confirmations: True 时已识别值直接使用，缺失值仍需手动输入
    """
    for key, label in CONFIRM_FIELDS.items():
        current = info.get(key)
        if current and str(current) != "None":
            if skip_confirmations:
                continue  # 直接使用 OCR 值
            val = input(f"  {label} [OCR识别: {current}]（回车确认，或输入正确值）：").strip()
            if val:
                info[key] = val
        else:
            while True:
                val = input(f"  {label}（未识别到，请输入）：").strip()
                if val:
                    info[key] = val
                    break

    # 规范化结构和用途（无论是否跳过确认都执行）
    if info.get("structure"):
        info["structure"] = _normalize_structure(info["structure"])
    if info.get("usage"):
        original_usage = info["usage"]
        normalized_usage = _normalize_usage(info["usage"])
        if original_usage != normalized_usage:
            print(f"  → 用途已规范化: {original_usage} → {normalized_usage}")
        info["usage"] = normalized_usage

    for key, label in REQUIRED_FIELDS.items():
        if key in CONFIRM_FIELDS:
            continue
        current = info.get(key)
        if current and str(current) != "None":
            if skip_confirmations:
                continue  # 直接使用 OCR 值
            val = input(f"  {label} [OCR识别: {current}]（回车确认，或输入正确值）：").strip()
            if val:
                info[key] = val
        else:
            while True:
                val = input(f"  {label}（未识别到，请输入）：").strip()
                if val:
                    info[key] = val
                    break
    return info
