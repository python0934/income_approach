# -*- coding: utf-8 -*-
"""
市场租金多轮AI估算模块
数据源：多轮AI联网查询(交叉验证) + 房信通API(仅参考)
Round 1: 具体可比案例 → Round 2: 片区市场均价 → Round 3: 综合判断(条件触发)
"""

import re
import json
import statistics
import urllib.request
import urllib.parse

from config import (
    DASHSCOPE_API_KEY, DASHSCOPE_BASE_URL, DASHSCOPE_TEXT_MODEL,
    FXT_API_URL, FXT_HEADERS, FXT_PARAMS,
    RENT_TO_PRICE_RATIO, CITY_TIER,
)
from data_validator import validate_rent, validate_cross_source

# 各城市等级×用途的典型租金范围（元/㎡/月），用于约束AI查询
_RENT_RANGE_BY_TIER = {
    "一线": {"住宅": (60, 200), "商业": (100, 400), "办公": (80, 300)},
    "新一线": {"住宅": (30, 100), "商业": (60, 200), "办公": (50, 150)},
    "二线": {"住宅": (20, 70), "商业": (40, 150), "办公": (30, 100)},
    "三线及以下": {"住宅": (10, 40), "商业": (20, 80), "办公": (15, 60)},
}

CITY_CODES = {
    "北京": "bj", "上海": "sh", "深圳": "sz", "广州": "gz",
    "成都": "cd", "杭州": "hz", "武汉": "wh", "重庆": "cq",
    "西安": "xa", "南京": "nj", "天津": "tj", "苏州": "su",
    "长沙": "cs", "郑州": "zz", "昆明": "km", "合肥": "hf",
    "济南": "jn", "青岛": "qd", "大连": "dl", "沈阳": "sy",
    "哈尔滨": "hrb", "长春": "cc", "福州": "fz", "厦门": "xm",
    "南宁": "nn", "贵阳": "gy", "兰州": "lz", "太原": "ty",
    "石家庄": "sjz", "南昌": "nc", "海口": "hk", "黄石": "huangshi",
}


def _detect_city(address, city=""):
    if city:
        name = city.replace("市", "")
        for cn in CITY_CODES:
            if cn in name:
                return CITY_CODES[cn], cn
    for cn, code in CITY_CODES.items():
        if cn in address:
            return code, cn
    return "", ""


def _get_city_tier(city_name: str) -> str:
    """获取城市等级，未找到则返回'三线及以下'。"""
    if not city_name:
        return "三线及以下"
    name = city_name.replace("市", "")
    return CITY_TIER.get(name, "三线及以下")


def _extract_community_name(address):
    patterns = [
        r'([一-龥]{2,15}(?:小区|花园|家园|苑|城|府|湾|庭|居|庄|园|阁|轩|台|里|坊|邸|宅|院|寓|都|汇|公馆|华庭|雅苑|嘉园|广场|大厦))',
        r'(?:号|路|街|巷|弄)\s*([一-龥]{2,10})\d+(?:号楼|栋|幢|号)',
    ]
    for pat in patterns:
        m = re.search(pat, address)
        if m:
            name = m.group(1).strip()
            name = re.sub(r'^.*(?:区|街道|镇|乡|路|街)', '', name)
            if len(name) >= 2:
                return name
    return ""


# === 多轮AI联网查询 ===

def _qwen_query(prompt: str) -> str:
    """调用通义千问联网查询。"""
    import requests
    resp = requests.post(
        f"{DASHSCOPE_BASE_URL}/chat/completions",
        headers={"Authorization": f"Bearer {DASHSCOPE_API_KEY}", "Content-Type": "application/json"},
        json={
            "model": DASHSCOPE_TEXT_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "enable_search": True,
            "max_tokens": 512,
        },
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()


def _extract_number(text: str) -> float:
    """从文本中提取数字。如果是范围（如180-220），取中位数。"""
    # 先检查是否是范围格式（如 180-220, 180–220, 180~220）
    range_match = re.search(r'(\d+\.?\d*)\s*[-–~]\s*(\d+\.?\d*)', text)
    if range_match:
        low = float(range_match.group(1))
        high = float(range_match.group(2))
        return round((low + high) / 2, 1)

    # 单个数字提取
    val_str = re.sub(r'[^\d.]', '', text)
    if not val_str:
        nums = re.findall(r'(\d+\.?\d*)', text)
        if nums:
            val_str = nums[0]  # 改为取第一个数字（之前是最后一个）
    try:
        return float(val_str)
    except ValueError:
        return 0.0


def _ai_round1_comparables(address: str, city_name: str, usage: str, area: float, community: str) -> tuple:
    """Round 1: 查询具体可比案例。返回 (中位租金, 案例列表)"""
    from datetime import date
    today = date.today()
    usage_detail = {"商业": "商铺/底商/临街店面/社区商业", "办公": "写字楼/商务中心", "住宅": "住宅/公寓"}.get(usage, usage)

    # 提取区县信息
    district = ""
    if "区" in address:
        m = re.search(r'([^省市]+区)', address)
        if m:
            district = m.group(1)

    # 提取街道信息
    street = ""
    if "街道" in address:
        m = re.search(r'([^区]+街道)', address)
        if m:
            street = m.group(1)

    # 构建地理限制描述
    geo_constraint = f"{city_name}{district}"
    if street:
        geo_constraint += street

    location_hint = f"{community}周边" if community else address

    area_hint = ""
    if area < 50:
        area_hint = "小面积"
    elif area < 150:
        area_hint = "中等面积"
    else:
        area_hint = "大面积"

    # 城市等级和租金范围约束
    tier = _get_city_tier(city_name)
    rent_range = _RENT_RANGE_BY_TIER.get(tier, _RENT_RANGE_BY_TIER["三线及以下"])
    usage_range = rent_range.get(usage, rent_range.get("商业", (20, 80)))
    tier_hint = f"\n重要背景：{city_name}属于{tier}城市，该等级城市{usage}物业月租金通常在{usage_range[0]}-{usage_range[1]}元/㎡/月范围内，请据此校准你的估算。\n"

    prompt = (
        f"请查询{geo_constraint}{location_hint}的{usage}物业（{usage_detail}）近期租赁价格。\n"
        f"估价对象完整地址：{address}\n"
        f"估价对象面积约{area}㎡（{area_hint}），用途为{usage}。\n"
        f"{tier_hint}\n"
        f"要求：\n"
        f"1. 地理范围：优先{geo_constraint}范围内，如该范围内案例不足，可扩展至{city_name}其他区域\n"
        f"2. 用途必须为{usage}（{usage_detail}），不要商业公寓/SOHO/住宅等其他用途\n"
        f"3. 优先选择同片区、面积相近的案例\n"
        f"4. 可以是挂牌价或成交价，如果是挂牌价请在描述中注明\n"
        f"5. 时效性：优先近6个月，最远不超过3年\n"
        f"6. 租金单位统一为元/㎡/月\n"
        f"7. 每个案例必须注明所在区县，格式：物业名称（XX区）\n\n"
        f"请列出3-5个案例，每行格式：\n"
        f"物业名称（XX区）|面积(㎡)|月租金单价(元/㎡)|数据时间(YYYY-MM)\n"
        f"最后一行：建议|0|单个数字（如50）|0\n\n"
        f"注意：建议租金必须是单个数字，不要范围（如40-60）。\n"
        f"不要其他文字。"
    )

    print(f"  [Round 1] 查询可比案例: {city_name}{location_hint} {usage}")
    try:
        raw = _qwen_query(prompt)
        print(f"    AI返回:\n{raw}")
        return _parse_round1(raw)
    except Exception as e:
        print(f"    Round 1 失败: {e}")
        return None, []


def _parse_round1(raw: str) -> tuple:
    """解析Round1响应，返回 (建议租金, 案例列表)"""
    comparables = []
    suggested = None
    skip_keywords = ["排除", "非同一城市", "非同城", "不适用", "暂无", "无法", "未找到"]

    for line in raw.strip().splitlines():
        if "|" not in line:
            continue
        parts = line.split("|")
        if len(parts) < 3:
            continue

        desc = parts[0].strip()
        if any(kw in desc for kw in skip_keywords):
            continue

        if "建议" in desc and len(parts) >= 3:
            suggested = _extract_number(parts[2])
            # 过滤异常值（如解析错误导致的超大数字）
            if suggested > 1000:
                suggested = None
        elif len(parts) >= 3:
            rent = _extract_number(parts[2])
            if 3 < rent < 500:
                clean_desc = re.sub(r'[（(].{15,}[）)]', '', desc)
                clean_desc = clean_desc.strip("，。、 ")[:25]
                comparables.append({"desc": clean_desc, "rent": rent})

    if not suggested and comparables:
        suggested = round(statistics.median([c["rent"] for c in comparables]), 1)

    return suggested, comparables


def _ai_round2_market_avg(city_name: str, district: str, usage: str, area: float = 0) -> dict:
    """Round 2: 查询片区市场均价。返回 {avg, low, high, source, time}"""
    from datetime import date
    today = date.today()

    usage_subtype = {
        "商业": "社区底商/临街商铺（非核心商圈购物中心、非甲级商场）",
        "办公": "普通写字楼/商务办公（非甲级写字楼）",
        "住宅": "普通住宅/公寓",
    }.get(usage, usage)

    area_context = ""
    if area > 0:
        area_context = f"面积约{area}㎡的"

    # 城市等级和租金范围约束
    tier = _get_city_tier(city_name)
    rent_range = _RENT_RANGE_BY_TIER.get(tier, _RENT_RANGE_BY_TIER["三线及以下"])
    usage_range = rent_range.get(usage, rent_range.get("商业", (20, 80)))
    tier_hint = f"\n重要背景：{city_name}属于{tier}城市，该等级城市{usage}物业月租金通常在{usage_range[0]}-{usage_range[1]}元/㎡/月范围内。如果你查到的数据明显超出此范围，请核实数据来源是否准确。\n"

    prompt = (
        f"请查询{city_name}{district}{area_context}{usage}物业（{usage_subtype}）"
        f"在当前（{today.year}年{today.month}月）的市场租金水平。\n"
        f"{tier_hint}\n"
        f"重要说明：\n"
        f"1. 只查{city_name}{district}范围内的{usage}物业数据\n"
        f"2. 我需要的是普通{usage}物业的租金，不是高端/甲级物业的租金\n"
        f"3. 数据来源优先级：租赁平台实际挂牌均价（贝壳/链家/58同城）> 政府租金指导价 > 机构研报\n"
        f"4. 时效性：优先近6个月数据，最远不超过1年\n"
        f"5. 如果该区域有明显的租金分化（如核心地段vs普通地段），请取中间水平\n\n"
        f"请返回以下格式（每行一项）：\n"
        f"均价|数字（元/㎡/月）\n"
        f"下限|数字\n"
        f"上限|数字\n"
        f"数据来源|来源描述（20字内）\n"
        f"数据时间|YYYY-MM\n\n"
        f"不要其他文字。"
    )

    print(f"  [Round 2] 查询片区均价: {city_name}{district} {usage}")
    try:
        raw = _qwen_query(prompt)
        print(f"    AI返回:\n{raw}")
        return _parse_round2(raw)
    except Exception as e:
        print(f"    Round 2 失败: {e}")
        return {}


def _parse_round2(raw: str) -> dict:
    """解析Round2响应，返回 {avg, low, high, source, time}"""
    result = {}
    for line in raw.strip().splitlines():
        if "|" not in line:
            continue
        key, val = line.split("|", 1)
        key = key.strip()
        if key == "均价":
            result["avg"] = _extract_number(val)
        elif key == "下限":
            result["low"] = _extract_number(val)
        elif key == "上限":
            result["high"] = _extract_number(val)
        elif key == "数据来源":
            result["source"] = val.strip()[:30]
        elif key == "数据时间":
            result["time"] = val.strip()
    return result


def _ai_round3_synthesis(address: str, city_name: str, usage: str, area: float,
                         r1_rent: float, r1_comparables: list,
                         r2_data: dict, fxt_rent: float) -> tuple:
    """Round 3: 综合判断（条件触发）。返回 (建议租金, 置信度)"""
    r1_formatted = "\n".join([f"{c['desc']}：{c['rent']}元/㎡/月" for c in r1_comparables[:5]])
    if not r1_formatted:
        r1_formatted = f"中位租金：{r1_rent}元/㎡/月"

    r2_formatted = ""
    if r2_data.get("avg"):
        r2_formatted = f"均价：{r2_data['avg']}元/㎡/月"
        if r2_data.get("low") and r2_data.get("high"):
            r2_formatted += f"\n范围：{r2_data['low']}-{r2_data['high']}元/㎡/月"
        if r2_data.get("source"):
            r2_formatted += f"\n来源：{r2_data['source']}"

    prompt = (
        f"我在评估{city_name}{address}的{usage}物业月租金，面积{area}㎡。\n"
        f"已获取以下数据，请帮我综合判断：\n\n"
        f"【具体案例数据】（来源：周边成交案例查询）\n{r1_formatted}\n\n"
        f"【片区市场均价】（来源：市场统计数据）\n{r2_formatted or '无数据'}\n\n"
        f"【售价推算参考】（来源：房信通API售价×租售比）\n"
        f"推算租金：{fxt_rent}元/㎡/月（仅供参考，租售比为经验值可能不准）\n\n"
        f"请分析：\n"
        f"1. 上述数据是否存在明显异常或用途不匹配的情况？如有请指出\n"
        f"2. 综合以上信息，该物业合理的月租金单价应为多少元/㎡/月？\n"
        f"3. 你对这个估算的置信度如何？（高/中/低）\n\n"
        f"返回格式：\n"
        f"分析|简要分析（30字内）\n"
        f"建议租金|数字\n"
        f"置信度|高/中/低"
    )

    print(f"  [Round 3] 综合判断（R1/R2偏差较大，触发交叉验证）")
    try:
        raw = _qwen_query(prompt)
        print(f"    AI返回:\n{raw}")
        return _parse_round3(raw)
    except Exception as e:
        print(f"    Round 3 失败: {e}")
        return None, "low"


def _parse_round3(raw: str) -> tuple:
    """解析Round3响应，返回 (建议租金, 置信度)"""
    rent, confidence = None, "low"
    for line in raw.strip().splitlines():
        if "建议租金" in line and "|" in line:
            rent = _extract_number(line.split("|")[1])
        elif "置信度" in line and "|" in line:
            conf_text = line.split("|")[1].strip()
            if "高" in conf_text:
                confidence = "high"
            elif "中" in conf_text:
                confidence = "medium"
            else:
                confidence = "low"
    return rent, confidence


# === Source 2: 房信通 API (售价 → 租金) ===

def _call_fxt_api(address):
    try:
        params = {**FXT_PARAMS, "address": address}
        query = urllib.parse.urlencode(params)
        url = f"{FXT_API_URL}?{query}"
        req = urllib.request.Request(url)
        for k, v in FXT_HEADERS.items():
            req.add_header(k, v)
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        code = str(data.get("code", ""))
        if code not in ("200", "0"):
            print(f"  房信通返回code={code}")
            return None
        rows = data.get("data") or []
        if not rows:
            return None
        first = rows[0]
        price = None
        for key in ("unitprice", "avgPrice"):
            val = first.get(key)
            if val and str(val).strip():
                try:
                    price = int(float(str(val)))
                    break
                except (ValueError, TypeError):
                    pass
        if not price or price < 500 or price > 200000:
            return None
        return {
            "unit_price": price,
            "project_name": first.get("projectName", ""),
            "city_name": first.get("cityName", ""),
        }
    except Exception as e:
        print(f"  房信通API调用失败: {e}")
        return None


def _fxt_price_to_rent(unit_price, city, usage):
    if not city:
        return None
    city_name = city.replace("市", "")
    tier = CITY_TIER.get(city_name, "三线及以下")
    ratios = RENT_TO_PRICE_RATIO.get(tier, RENT_TO_PRICE_RATIO.get("三线及以下", {}))
    usage_key = "住宅" if "住宅" in usage else ("办公" if "办公" in usage else "商业")
    ratio = ratios.get(usage_key, ratios["住宅"])
    monthly_rent = round(unit_price * ratio, 1)
    print(f"  房信通售价{unit_price}元/㎡ × 租售比({tier}{usage_key} {ratio:.5f}) = {monthly_rent}元/㎡/月")
    return monthly_rent




# === 主入口 ===

def estimate_rent(address, usage, area, city=""):
    """
    多轮AI联网查询估算月租金。
    Returns: {
        "monthly_rent": float or None,
        "comparables": [{"desc": str, "rent": float}],
        "web_rent": float or None,
        "fxt_rent": float or None,
        "ai_rent": float or None,
        "method": str,
        "confidence": str,
    }
    """
    area = float(area)
    city_code, city_name = _detect_city(address, city)
    community = _extract_community_name(address)
    print(f"\n【多轮AI租金估算】{address}")
    print(f"  用途={usage}, 面积={area}㎡, 城市={city_name or city}, 小区={community or '(未识别)'}")

    # === Round 1: 具体可比案例 ===
    r1_rent, r1_comparables = _ai_round1_comparables(address, city_name or city, usage, area, community)

    # 城市等级范围过滤：剔除明显超出合理范围的案例
    tier = _get_city_tier(city_name or city)
    rent_range = _RENT_RANGE_BY_TIER.get(tier, _RENT_RANGE_BY_TIER["三线及以下"])
    usage_range = rent_range.get(usage, rent_range.get("商业", (20, 80)))
    range_lower, range_upper = usage_range[0] * 0.5, usage_range[1] * 2.0
    if r1_comparables:
        filtered = [c for c in r1_comparables if range_lower <= c["rent"] <= range_upper]
        if filtered and len(filtered) < len(r1_comparables):
            removed = len(r1_comparables) - len(filtered)
            print(f"  范围过滤: 剔除{removed}个超出{tier}城市合理范围({range_lower:.0f}-{range_upper:.0f})的案例")
            r1_comparables = filtered
            if r1_comparables:
                r1_rent = round(statistics.median([c["rent"] for c in r1_comparables]), 1)

    # Round 1 数据验证
    if r1_rent:
        valid, msg = validate_rent(r1_rent, city_name or city, usage)
        if not valid:
            print(f"  ⚠️ Round 1 数据异常: {msg}")
            r1_rent = None

    print(f"  Round 1 结果: 建议租金={r1_rent}, 案例数={len(r1_comparables)}")

    # === Round 2: 片区市场均价 ===
    district = ""
    if "区" in address:
        m = re.search(r'([^省市]+区)', address)
        if m:
            district = m.group(1)
    r2_data = _ai_round2_market_avg(city_name or city, district or "全市", usage, area)
    r2_rent = r2_data.get("avg")
    # Round 2 数据验证
    if r2_rent:
        valid, msg = validate_rent(r2_rent, city_name or city, usage)
        if not valid:
            print(f"  ⚠️ Round 2 数据异常: {msg}")
            r2_rent = None
    print(f"  Round 2 结果: 均价={r2_rent}, 范围={r2_data.get('low')}-{r2_data.get('high')}")

    # === FXT 参考（不参与主计算，仅异常检测） ===
    fxt_rent = None
    fxt_address = address
    m = re.match(r'(.+?路\d+)[-号]', address)
    if m:
        fxt_address = m.group(1) + "号"
    if city and city not in fxt_address:
        city_with_suffix = city if city.endswith("市") else city + "市"
        fxt_address = city_with_suffix + fxt_address
    fxt_data = _call_fxt_api(fxt_address)
    if fxt_data:
        fxt_rent = _fxt_price_to_rent(fxt_data["unit_price"], city_name or city or "三线", usage)
    else:
        print("  房信通: 无数据")

    # === 跨数据源一致性验证 ===
    cross_check = validate_cross_source({
        "Round1": r1_rent,
        "Round2": r2_rent,
        "FXT": fxt_rent
    })
    if not cross_check["valid"]:
        print(f"  ⚠️ {cross_check['warning']}")

    # === 聚合逻辑 ===
    monthly_rent = None
    method = "none"
    confidence = "low"
    output_comparables = r1_comparables[:3] if r1_comparables else []

    if r1_rent and r2_rent:
        # 两轮都有结果，计算偏差
        deviation = abs(r1_rent - r2_rent) / max(r1_rent, r2_rent)
        print(f"  R1/R2偏差: {deviation*100:.1f}%")

        if deviation < 0.30:
            monthly_rent = round(r1_rent * 0.6 + r2_rent * 0.4, 1)
            method = "multi_round_consensus"
            confidence = "high"
            print(f"  偏差<30%，直接加权: R1×0.6 + R2×0.4 = {monthly_rent}")
        elif deviation < 0.50:
            # 触发 Round 3
            r3_rent, r3_conf = _ai_round3_synthesis(
                address, city_name or city, usage, area,
                r1_rent, r1_comparables, r2_data, fxt_rent or 0
            )
            if r3_rent and 3 < r3_rent < 500:
                monthly_rent = round(r3_rent, 1)
                method = "multi_round_r3"
                confidence = r3_conf if r3_conf in ("high", "medium", "low") else "medium"
            else:
                monthly_rent = round(r1_rent * 0.6 + r2_rent * 0.4, 1)
                method = "multi_round_weighted"
                confidence = "medium"
        else:
            # 偏差>50%，触发 Round 3
            r3_rent, r3_conf = _ai_round3_synthesis(
                address, city_name or city, usage, area,
                r1_rent, r1_comparables, r2_data, fxt_rent or 0
            )
            if r3_rent and 3 < r3_rent < 500:
                monthly_rent = round(r3_rent, 1)
                method = "multi_round_r3"
                confidence = r3_conf if r3_conf in ("high", "medium", "low") else "low"
            else:
                monthly_rent = round(r1_rent * 0.6 + r2_rent * 0.4, 1)
                method = "multi_round_weighted"
                confidence = "low"

    elif r1_rent:
        monthly_rent = round(r1_rent, 1)
        method = "round1_only"
        confidence = "medium"
    elif r2_rent:
        monthly_rent = round(r2_rent, 1)
        method = "round2_only"
        confidence = "medium"
        if not output_comparables and r2_data.get("source"):
            output_comparables = [{"desc": f"{city_name or city}{usage}片区均价", "rent": r2_rent}]
    elif fxt_rent:
        monthly_rent = round(fxt_rent, 1)
        method = "fxt_only"
        confidence = "low"
        output_comparables = [{"desc": f"房信通售价推算({city_name or city})", "rent": fxt_rent}]

    # FXT 异常检测（仅输出警告，不影响结果）
    if monthly_rent and fxt_rent:
        ratio = monthly_rent / fxt_rent if fxt_rent > 0 else 0
        if ratio > 3.0 or ratio < 0.33:
            print(f"  ⚠️ FXT偏差警告: 最终租金{monthly_rent} vs FXT推算{fxt_rent}，偏差{ratio:.1f}倍")

    # 城市等级范围校验
    effective_city = city_name or city
    if monthly_rent and effective_city:
        tier = _get_city_tier(effective_city)
        rent_range = _RENT_RANGE_BY_TIER.get(tier, _RENT_RANGE_BY_TIER["三线及以下"])
        usage_range = rent_range.get(usage, rent_range.get("商业", (20, 80)))
        range_upper = usage_range[1]
        if monthly_rent > range_upper * 1.5:
            print(f"  ⚠️ 范围校验警告: 最终租金{monthly_rent}元/㎡ 超出{tier}城市{usage}物业典型上限{range_upper}元/㎡的1.5倍")
            print(f"    可能原因：AI数据不准确，建议人工确认")
            confidence = "low"

    print(f"  三轮结果: R1={r1_rent}, R2={r2_rent}, FXT={fxt_rent}")
    print(f"  最终月租金: {monthly_rent} 元/㎡/月 ({method}, 置信度={confidence})")

    return {
        "monthly_rent": monthly_rent,
        "comparables": output_comparables,
        "web_rent": r2_rent,
        "fxt_rent": fxt_rent,
        "ai_rent": r1_rent,
        "method": method,
        "confidence": confidence,
    }
