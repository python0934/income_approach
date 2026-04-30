# -*- coding: utf-8 -*-
import base64
import json
import requests
from config import DASHSCOPE_API_KEY, DASHSCOPE_BASE_URL, DASHSCOPE_MODEL

API_URL = f"{DASHSCOPE_BASE_URL}/chat/completions"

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
只返回JSON，不要其他文字。"""


def _encode_image(path: str) -> tuple:
    ext = path.rsplit(".", 1)[-1].lower()
    media_map = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}
    with open(path, "rb") as f:
        data = base64.standard_b64encode(f.read()).decode("utf-8")
    return data, media_map.get(ext, "image/jpeg")


def extract_from_image(image_path: str) -> dict:
    b64, media_type = _encode_image(image_path)
    resp = requests.post(
        API_URL,
        headers={"Authorization": f"Bearer {DASHSCOPE_API_KEY}", "Content-Type": "application/json"},
        json={
            "model": DASHSCOPE_MODEL,
            "messages": [{
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": f"data:{media_type};base64,{b64}"}},
                    {"type": "text", "text": EXTRACT_PROMPT},
                ],
            }],
            "max_tokens": 1024,
        },
        timeout=90,
    )
    resp.raise_for_status()
    raw = resp.json()["choices"][0]["message"]["content"].strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1].rsplit("```", 1)[0]
    return json.loads(raw)


def confirm_and_patch(info: dict) -> dict:
    print("\n【OCR识别结果】请确认以下信息（直接回车保留原值，输入新值则覆盖）：")
    fields = {
        "owner_type": "权利人性质（个人/企业）",
        "owner_name": "权利人名称",
        "address": "房屋坐落地址",
        "city": "所在城市",
        "district": "所在区县",
        "usage": "房屋用途",
        "building_area": "建筑面积（㎡）",
        "structure": "建筑结构",
        "land_expire_date": "土地使用权终止日期（YYYY-MM-DD）",
        "build_year": "建成年份",
    }
    for key, label in fields.items():
        current = info.get(key)
        val = input(f"  {label} [{current}]：").strip()
        if val:
            info[key] = val
    return info
