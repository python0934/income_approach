# -*- coding: utf-8 -*-
import os
import requests
from config import (
    BAIDU_MAP_AK, BAIDU_GEO_URL, BAIDU_STATIC_URL,
    BAIDU_MAP_ZOOM, BAIDU_MAP_WIDTH, BAIDU_MAP_HEIGHT, BAIDU_MAP_SCALE,
    REPORT_OUTPUT_DIR,
)


def geocode(address: str) -> dict:
    resp = requests.get(
        BAIDU_GEO_URL,
        params={"address": address, "output": "json", "ak": BAIDU_MAP_AK},
        timeout=10,
    )
    data = resp.json()
    if data.get("status") == 0:
        loc = data["result"]["location"]
        return {"lat": loc["lat"], "lng": loc["lng"]}
    return {}


def get_poi_nearby(lat: float, lng: float, radius: int = 1000) -> dict:
    categories = {
        "交通": "公交车站|地铁站|火车站",
        "教育": "小学|中学|大学|幼儿园",
        "医疗": "医院|诊所|卫生院",
        "商业": "购物中心|超市|商场|便利店",
        "金融": "银行|ATM",
        "餐饮": "餐厅|饭店|快餐",
    }
    result = {}
    for cat_name, query in categories.items():
        resp = requests.get(
            "https://api.map.baidu.com/place/v2/search",
            params={
                "query": query,
                "location": f"{lat},{lng}",
                "radius": radius,
                "output": "json",
                "ak": BAIDU_MAP_AK,
                "page_size": 5,
            },
            timeout=10,
        )
        data = resp.json()
        if data.get("status") == 0:
            pois = data.get("results", [])
            result[cat_name] = [
                {"name": p["name"], "distance": p.get("detail_info", {}).get("distance", "未知")}
                for p in pois[:3]
            ]
        else:
            result[cat_name] = []
    return result


def _fmt_poi(items: list) -> str:
    parts = []
    for p in items:
        d = p.get("distance")
        parts.append(f"{p['name']}（{d}米）" if d and d != "未知" else p["name"])
    return "、".join(parts)


def _location_score(poi: dict) -> int:
    total = sum(len(v) for v in poi.values())
    has_metro = any("地铁" in p["name"] for p in poi.get("交通", []))
    if total >= 12 and has_metro:
        return 5
    if total >= 9:
        return 4
    if total >= 6:
        return 3
    if total >= 3:
        return 2
    return 1


def build_location_description(address: str, poi: dict) -> tuple:
    lines = [f"估价对象位于{address}。"]

    traffic = poi.get("交通", [])
    if traffic:
        lines.append(f"交通方面，周边1公里内有{_fmt_poi(traffic)}等交通设施，出行较为便利。")

    edu = poi.get("教育", [])
    if edu:
        lines.append(f"教育资源方面，周边有{_fmt_poi(edu)}等学校，教育配套较为完善。")

    med = poi.get("医疗", [])
    if med:
        lines.append(f"医疗资源方面，周边有{_fmt_poi(med)}等医疗机构，就医较为方便。")

    com = poi.get("商业", [])
    if com:
        lines.append(f"商业配套方面，周边有{_fmt_poi(com)}等商业设施，生活便利度较高。")

    return "".join(lines), _location_score(poi)


def get_static_map(lat: float, lng: float, label: str = "估价对象", save_dir: str = None) -> str:
    params = {
        "ak": BAIDU_MAP_AK,
        "center": f"{lng},{lat}",
        "zoom": BAIDU_MAP_ZOOM,
        "width": BAIDU_MAP_WIDTH,
        "height": BAIDU_MAP_HEIGHT,
        "scale": BAIDU_MAP_SCALE,
        "markers": f"{lng},{lat}",
        "markerStyles": "l,A,0xff0000",
    }
    resp = requests.get(BAIDU_STATIC_URL, params=params, timeout=15)
    if resp.status_code != 200 or not resp.headers.get("Content-Type", "").startswith("image"):
        return ""
    out_dir = save_dir or REPORT_OUTPUT_DIR
    os.makedirs(out_dir, exist_ok=True)
    safe_label = label.replace("/", "_").replace("\\", "_")[:30]
    path = os.path.join(out_dir, f"地图_{safe_label}.png")
    with open(path, "wb") as f:
        f.write(resp.content)
    return path


def analyze_location(address: str, save_dir: str = None) -> dict:
    coord = geocode(address)
    if not coord:
        return {"error": f"无法解析地址: {address}"}

    poi = get_poi_nearby(coord["lat"], coord["lng"])
    description, score = build_location_description(address, poi)
    map_image = get_static_map(coord["lat"], coord["lng"], label=address, save_dir=save_dir)
    return {
        "coord": coord,
        "poi": poi,
        "description": description,
        "location_score": score,
        "map_image": map_image,
    }
