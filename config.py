# -*- coding: utf-8 -*-
import os
import json
from dotenv import load_dotenv

load_dotenv()

DASHSCOPE_API_KEY = os.environ["DASHSCOPE_API_KEY"]
DASHSCOPE_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
DASHSCOPE_MODEL = "qwen-vl-max"
DASHSCOPE_TEXT_MODEL = "qwen-plus"

# 百度地图
BAIDU_MAP_AK = os.environ["BAIDU_MAP_AK"]
BAIDU_GEO_URL = "https://api.map.baidu.com/geocoding/v3/"
BAIDU_STATIC_URL = "https://api.map.baidu.com/staticimage/v2"
BAIDU_MAP_ZOOM = 18
BAIDU_MAP_WIDTH = 500
BAIDU_MAP_HEIGHT = 375
BAIDU_MAP_SCALE = 2

# 报告输出目录（优先从环境变量读取，未设置时使用项目内 output/ 目录）
REPORT_OUTPUT_DIR = os.environ.get("INCOME_REPORT_DIR", os.path.join(os.path.dirname(__file__), "output"))

# Word 报告模板路径
REPORT_TEMPLATE_DOCX = os.path.join(os.path.dirname(__file__), "template", "估价测算_占位符模板_v2_fixed.docx")

# 建筑结构耐用年限（依据《房地产估价规范》）
STRUCTURE_LIFESPAN = {
    "钢混结构": 60,
    "钢结构": 60,
    "混合结构": 50,
    "砖混结构": 50,
    "砖木结构": 40,
    "简易结构": 20,
}

# 房信通 API
FXT_API_URL = "http://fxtfdcapi.fxtcn.com/projects/autoSplitEvaluateByAddress"
FXT_ACCOUNT_ID = os.environ["FXT_ACCOUNT_ID"]
FXT_PRODUCT_ID = os.environ["FXT_PRODUCT_ID"]
FXT_HEADERS = {
    "account-id": FXT_ACCOUNT_ID,
    "product-id": FXT_PRODUCT_ID,
    "api-type": "4",
}
FXT_PARAMS = {
    "productVersion": "v1",
    "evaluateType": "1",
    "priceFlag": "3",
}


def _load_city_tier() -> dict:
    """从 config/city_tier.json 加载城市分级表，失败时使用内联 fallback"""
    try:
        path = os.path.join(os.path.dirname(__file__), "config", "city_tier.json")
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        result = {}
        for tier in ["一线", "新一线", "二线"]:
            cities = data.get(tier, [])
            if isinstance(cities, list):
                for city in cities:
                    result[city] = tier
        return result
    except Exception:
        return {
            "北京": "一线", "上海": "一线", "深圳": "一线", "广州": "一线",
            "成都": "二线", "杭州": "二线", "武汉": "二线", "重庆": "二线",
            "西安": "二线", "南京": "二线", "天津": "二线", "苏州": "二线",
            "长沙": "二线", "郑州": "二线", "昆明": "二线", "合肥": "二线",
            "济南": "二线", "青岛": "二线", "大连": "二线", "沈阳": "二线",
            "厦门": "二线", "福州": "二线", "南宁": "二线", "贵阳": "二线",
        }


def _load_rent_ratio() -> dict:
    """从 config/rent_ratio.json 加载租售比表，失败时使用内联 fallback"""
    try:
        path = os.path.join(os.path.dirname(__file__), "config", "rent_ratio.json")
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return {k: v for k, v in data.items() if not k.startswith("_")}
    except Exception:
        return {
            "一线": {"住宅": 1/600, "商业": 1/240, "办公": 1/280},
            "二线": {"住宅": 1/450, "商业": 1/220, "办公": 1/260},
            "三线及以下": {"住宅": 1/400, "商业": 1/200, "办公": 1/240},
        }


CITY_TIER = _load_city_tier()
RENT_TO_PRICE_RATIO = _load_rent_ratio()
