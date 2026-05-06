# -*- coding: utf-8 -*-
import os
import json
from dataclasses import dataclass, field
from typing import Any

import yaml

_CONFIG_DIR = os.path.join(os.path.dirname(__file__), "config")
_defaults_cache = None
_warnings: list = []


@dataclass
class ParamValue:
    value: Any
    source: str
    warning: str = ""


def load_defaults() -> dict:
    global _defaults_cache
    if _defaults_cache is not None:
        return _defaults_cache
    path = os.path.join(_CONFIG_DIR, "defaults.yaml")
    with open(path, "r", encoding="utf-8") as f:
        _defaults_cache = yaml.safe_load(f)
    return _defaults_cache


def load_tax_config() -> dict:
    path = os.path.join(_CONFIG_DIR, "tax_config.yaml")
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_city_tier() -> dict:
    path = os.path.join(_CONFIG_DIR, "city_tier.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_rent_ratio() -> dict:
    path = os.path.join(_CONFIG_DIR, "rent_ratio.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_city_tier(city: str) -> str:
    data = load_city_tier()
    for tier in ["一线", "新一线", "二线"]:
        cities = data.get(tier, [])
        if isinstance(cities, list) and city in cities:
            return tier
    return "三线及以下"


def get_template(usage: str) -> dict:
    defaults = load_defaults()
    templates = defaults.get("templates", {})
    for key in templates:
        if key in usage:
            return templates[key]
    return templates.get("住宅", {})


def get_discount_rate_reference() -> dict:
    defaults = load_defaults()
    return defaults.get("discount_rate_reference", {})


def get_reference_params(city: str, usage: str) -> dict:
    """获取城市+用途的参考参数组合，失败时返回空字典。"""
    try:
        path = os.path.join(_CONFIG_DIR, "reference_params.yaml")
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        tier = get_city_tier(city.replace("市", ""))
        usage_key = "住宅" if "住宅" in usage else ("办公" if "办公" in usage else "商业")
        return data.get(tier, {}).get(usage_key, {})
    except Exception:
        return {}


def record_fallback(param_name: str, value: Any, reason: str):
    _warnings.append({
        "param": param_name,
        "value": value,
        "message": f"参数「{param_name}」使用了默认值 {value}，原因：{reason}，结果可能存在偏差"
    })


def flush_warnings() -> list:
    result = list(_warnings)
    _warnings.clear()
    return result
