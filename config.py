# -*- coding: utf-8 -*-
import os

SILICONFLOW_API_KEY = os.environ["SILICONFLOW_API_KEY"]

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

REPORT_OUTPUT_DIR = r"E:\relevant_project_doc"

# 建筑结构耐用年限（依据《房地产估价规范》）
STRUCTURE_LIFESPAN = {
    "钢混结构": 60,
    "钢结构": 60,
    "混合结构": 50,
    "砖混结构": 50,
    "砖木结构": 40,
    "简易结构": 20,
}
