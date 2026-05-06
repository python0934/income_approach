# -*- coding: utf-8 -*-
"""
市场租金三源估算模块
数据源：网站爬取(贝壳/链家/Bing) + 房信通API(售价×租售比) + AI联网查询
最终取算术平均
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

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9",
}


def _fetch_url(url, timeout=15):
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read().decode("utf-8", errors="ignore")
    except Exception as e:
        print(f"  请求失败 {url[:80]}: {e}")
        return ""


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


def _extract_community_name(address):
    patterns = [
        r'([一-龥]{2,15}(?:小区|花园|家园|苑|城|府|湾|庭|居|庄|园|阁|轩|台|里|坊|邸|宅|院|寓|都|汇|公馆|华庭|雅苑|嘉园))',
        r'(?:号|路|街|巷|弄)\s*([一-龥]{2,10})\d+(?:号楼|栋|幢|号)',
    ]
    for pat in patterns:
        m = re.search(pat, address)
        if m:
            return m.group(1).strip()
    return ""


# === Source 1: 网站爬取 ===

def _scrape_beike_rent(city_code, community_name):
    encoded = urllib.parse.quote(community_name)
    url = f"https://{city_code}.ke.com/zufang/rs{encoded}/"
    print(f"  爬取贝壳租房: {url}")
    html = _fetch_url(url)
    if not html or len(html) < 500 or "登录" in html[:500] or "验证" in html[:500]:
        return []
    return _parse_rent_html(html, "beike")


def _scrape_lianjia_rent(city_code, community_name):
    encoded = urllib.parse.quote(community_name)
    url = f"https://{city_code}.lianjia.com/zufang/rs{encoded}/"
    print(f"  爬取链家租房: {url}")
    html = _fetch_url(url)
    if not html or len(html) < 500 or "登录" in html[:500] or "验证" in html[:500]:
        return []
    return _parse_rent_html(html, "lianjia")


def _parse_rent_html(html, source):
    results = []
    # 模式1: XX元/月 + 面积
    rents_total = re.findall(r'(\d{3,5})\s*元/月', html)
    areas = re.findall(r'(\d+\.?\d*)\s*(?:㎡|平米|平方米)', html)
    for i, total in enumerate(rents_total):
        total_rent = int(total)
        if total_rent < 200 or total_rent > 50000:
            continue
        item = {"total_rent": total_rent, "source": source}
        if i < len(areas):
            area = float(areas[i])
            if area > 5:
                item["area"] = area
                item["rent_per_sqm"] = round(total_rent / area, 1)
        results.append(item)
    # 模式2: 直接 XX元/㎡/月
    per_sqm = re.findall(r'(\d+\.?\d*)\s*元/(?:㎡|平[方米]*)/月', html)
    for val in per_sqm:
        rent = float(val)
        if 5 < rent < 500:
            results.append({"rent_per_sqm": rent, "source": source})
    return results


def _bing_search_rent(community_name, city_name, usage):
    query = f"{city_name} {community_name} {usage} 租金 元/㎡/月"
    encoded = urllib.parse.quote(query)
    url = f"https://www.bing.com/search?q={encoded}"
    print(f"  Bing搜索租金: {query}")
    html = _fetch_url(url, timeout=10)
    if not html:
        return []
    results = []
    # 元/㎡/月 或 元/平/月
    per_sqm = re.findall(r'(\d+\.?\d*)\s*元/(?:㎡|平[方米]*)/月', html)
    for val in per_sqm:
        rent = float(val)
        if 5 < rent < 500:
            results.append({"rent_per_sqm": rent, "source": "bing"})
    # 总价/面积推算
    total_and_area = re.findall(r'(\d{3,5})\s*元/月[^。，]*?(\d{2,4})\s*(?:㎡|平)', html)
    for total, area in total_and_area:
        t, a = int(total), float(area)
        if 200 < t < 50000 and a > 10:
            results.append({"rent_per_sqm": round(t / a, 1), "source": "bing", "area": a})
    # 兜底：XX元/月 附近有面积
    if not results:
        rents = re.findall(r'(\d{3,5})\s*元/月', html)
        areas = re.findall(r'(\d{2,4})\s*(?:㎡|平米)', html)
        for i, r in enumerate(rents[:5]):
            total = int(r)
            if i < len(areas):
                a = float(areas[i])
                if 200 < total < 50000 and a > 10:
                    results.append({"rent_per_sqm": round(total / a, 1), "source": "bing", "area": a})
    return results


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
    city_name = city.replace("市", "")
    tier = CITY_TIER.get(city_name, "三线")
    ratios = RENT_TO_PRICE_RATIO.get(tier, RENT_TO_PRICE_RATIO["三线"])
    usage_key = "住宅" if "住宅" in usage else ("办公" if "办公" in usage else "商业")
    ratio = ratios.get(usage_key, ratios["住宅"])
    monthly_rent = round(unit_price * ratio, 1)
    print(f"  房信通售价{unit_price}元/㎡ × 租售比({tier}{usage_key} {ratio:.5f}) = {monthly_rent}元/㎡/月")
    return monthly_rent


# === Source 3: AI 联网查询 ===

def _ai_estimate_rent(address, usage, area, web_comparables=None, city_name="", fxt_rent=None):
    prompt = (
        f"我需要查询{city_name or ''}{address}周边同类{usage}物业的月租金单价。\n"
        f"估价对象面积约{area}㎡。\n"
        f"严格要求：\n"
        f"1. 只选择{city_name or '本市'}本地的物业，严禁引用其他城市数据\n"
        f"2. 租金单位为元/㎡/月\n"
        f"3. {city_name or '本市'}是三四线城市，商铺租金通常在20-80元/㎡/月范围\n"
        f"4. 请返回市场实际成交租金（非挂牌报价），挂牌价通常比成交价高20-30%\n"
        f"请列出3个可比案例，每行格式：简短描述（不超过15字）|租金数字\n"
        f"最后一行：建议|数字\n"
        f"不要其他文字。"
    )
    try:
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
        raw = resp.json()["choices"][0]["message"]["content"].strip()
        print(f"  AI租金查询:\n{raw}")
        return _parse_ai_rent_response(raw)
    except Exception as e:
        print(f"  AI查询失败: {e}")
        return None, []


def _parse_ai_rent_response(raw):
    comparables = []
    suggested = None
    skip_keywords = ["排除", "非同一城市", "非同城", "不适用"]
    for line in raw.strip().splitlines():
        if "|" not in line:
            continue
        parts = line.rsplit("|", 1)
        if len(parts) < 2:
            continue
        desc = parts[0].strip()
        if any(kw in desc for kw in skip_keywords):
            continue
        val_str = re.sub(r'[^\d.]', '', parts[1].strip())
        if not val_str:
            nums = re.findall(r'(\d+\.?\d*)', parts[1])
            if nums:
                val_str = nums[-1]
        try:
            val = float(val_str)
        except ValueError:
            continue
        if "建议" in desc:
            suggested = val
        elif 3 < val < 500:
            clean_desc = re.sub(r'[（(].{15,}[）)]', '', desc)
            clean_desc = re.sub(r'[_丨|].*$', '', clean_desc)
            clean_desc = clean_desc.strip("，。、 ")[:25]
            comparables.append({"desc": clean_desc, "rent": val})
    if not suggested and comparables:
        suggested = round(sum(c["rent"] for c in comparables) / len(comparables), 1)
    return suggested, comparables


# === 过滤与聚合 ===

def _filter_rent_comparables(comparables, target_area):
    if not comparables or not target_area:
        return comparables
    filtered = []
    for item in comparables:
        if "area" in item:
            if abs(item["area"] - target_area) / target_area > 0.2:
                continue
        filtered.append(item)
    return filtered if filtered else comparables


def _calc_web_rent(comparables):
    rents = [c["rent_per_sqm"] for c in comparables if "rent_per_sqm" in c and c["rent_per_sqm"] > 0]
    if not rents:
        return None
    return round(statistics.median(rents), 1)


# === 主入口 ===

def estimate_rent(address, usage, area, city=""):
    """
    三源估算月租金。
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
    print(f"\n【三源租金估算】{address}")
    print(f"  用途={usage}, 面积={area}㎡, 城市={city_name or city}, 小区={community or '(未识别)'}")

    # === Source 1: 网站爬取 ===
    web_comparables = []
    if city_code and community:
        web_comparables = _scrape_beike_rent(city_code, community)
        if not web_comparables:
            web_comparables = _scrape_lianjia_rent(city_code, community)
    if not web_comparables:
        search_name = community or address.split("号")[0] if "号" in address else address[-15:]
        web_comparables = _bing_search_rent(search_name, city_name or city, usage)

    filtered_web = _filter_rent_comparables(web_comparables, area)
    web_rent = _calc_web_rent(filtered_web)
    print(f"  网站数据: {len(web_comparables)}条原始, {len(filtered_web)}条过滤后, 中位租金={web_rent}")

    # === Source 2: 房信通 API ===
    fxt_rent = None
    # 简化地址：去掉房号细节，房信通只需到门牌号级别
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

    # === Source 3: AI 联网查询 ===
    ai_rent, ai_comparables = _ai_estimate_rent(address, usage, area, filtered_web, city_name or city, fxt_rent)
    print(f"  AI建议租金: {ai_rent}")

    # === 三源聚合（FXT 为锚点，AI 偏差过大时降权） ===
    sources = []
    if web_rent:
        sources.append(("web", web_rent))
    if fxt_rent:
        sources.append(("fxt", fxt_rent))
    if ai_rent:
        sources.append(("ai", ai_rent))

    if len(sources) >= 2 and fxt_rent and ai_rent:
        ratio = ai_rent / fxt_rent if fxt_rent > 0 else 999
        if ratio > 1.8 or ratio < 0.55:
            print(f"  [FXT剔除] ai={ai_rent}与fxt={fxt_rent}偏差{ratio:.1f}倍（>2倍），FXT数据不可靠，仅采用AI结果")
            sources = [s for s in sources if s[0] != "fxt"]
    elif len(sources) >= 2 and not fxt_rent:
        values = [v for _, v in sources]
        median_val = sorted(values)[len(values) // 2]
        filtered_sources = []
        for name, val in sources:
            r = val / median_val if median_val > 0 else 0
            if 0.33 < r < 3.0:
                filtered_sources.append((name, val))
            else:
                print(f"  [异常值剔除] {name}={val}，偏离中位数{median_val}过大，已排除")
        if filtered_sources:
            sources = filtered_sources

    monthly_rent = None
    method = "none"
    confidence = "low"

    if sources:
        monthly_rent = round(sum(v for _, v in sources) / len(sources), 1)
        source_names = [s[0] for s in sources]
        if len(sources) == 3:
            method = "triple"
        elif len(sources) == 2:
            method = "+".join(source_names)
        else:
            method = source_names[0] + "_only"
        prices = [v for _, v in sources]
        if len(prices) >= 2:
            max_p, min_p = max(prices), min(prices)
            diff_rate = (max_p - min_p) / max_p if max_p > 0 else 0
            if len(prices) == 3 and diff_rate < 0.15:
                confidence = "high"
            elif diff_rate < 0.2:
                confidence = "medium"
            else:
                confidence = "low"
        elif sources[0][0] == "fxt":
            confidence = "medium"

    # 构建兼容 PropertyInput 的 comparables（只用 AI 真实案例，FXT 仅参与均价计算不展示）
    output_comparables = []
    if ai_comparables:
        output_comparables = ai_comparables[:3]
    if not output_comparables and web_rent:
        output_comparables = [{"desc": f"网络数据({city_name or city}{usage})", "rent": web_rent}]

    print(f"  三源结果: web={web_rent}, fxt={fxt_rent}, ai={ai_rent}")
    print(f"  最终月租金: {monthly_rent} 元/㎡/月 ({method}, 置信度={confidence})")

    return {
        "monthly_rent": monthly_rent,
        "comparables": output_comparables,
        "web_rent": web_rent,
        "fxt_rent": fxt_rent,
        "ai_rent": ai_rent,
        "method": method,
        "confidence": confidence,
    }
