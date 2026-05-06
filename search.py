# -*- coding: utf-8 -*-
import json
import requests
from config import DASHSCOPE_API_KEY, DASHSCOPE_BASE_URL, DASHSCOPE_TEXT_MODEL


def _qwen_query(prompt: str) -> str:
    resp = requests.post(
        f"{DASHSCOPE_BASE_URL}/chat/completions",
        headers={"Authorization": f"Bearer {DASHSCOPE_API_KEY}", "Content-Type": "application/json"},
        json={
            "model": DASHSCOPE_TEXT_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "enable_search": True,
            "max_tokens": 256,
        },
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()


def get_deposit_rate() -> float:
    """联网查询央行一年期定期存款利率，失败时返回默认值1.5%。"""
    print("\n【联网查询】正在查询中国人民银行一年期定期存款利率...")
    try:
        raw = _qwen_query(
            "请查询中国人民银行最新的一年期定期存款基准利率是多少。"
            "只返回一个数字（百分比形式，如1.5），不要其他文字。"
        )
        for token in raw.replace("%", "").split():
            try:
                val = float(token)
                print(f"  查询结果：{val}%")
                return val / 100 if val > 1 else val
            except ValueError:
                continue
        print(f"  AI返回内容无法解析：{raw}，使用默认值1.5%")
    except Exception as e:
        print(f"  联网查询失败：{e}，使用默认值1.5%")
    return 0.015


def get_market_rent(address: str, usage: str, area: float, city: str = "") -> tuple:
    """三源估算周边租金（网站爬取 + 房信通API + AI查询），返回 (月租金, 可比案例列表)。"""
    from rent_estimator import estimate_rent
    result = estimate_rent(address, usage, area, city)
    if result["monthly_rent"]:
        return result["monthly_rent"], result["comparables"]
    print("  所有数据源均无结果，请手动输入。")
    val = input("  请输入月租金（元/㎡）：").strip()
    return float(val), []


def query_vacancy_rate(city: str, district: str, usage: str) -> float:
    """API查询空置率，失败时返回默认值3%。"""
    print(f"\n【空置率】{city}{district} {usage}物业")
    try:
        raw = _qwen_query(
            f"请查询{city}{district}{usage}物业当前市场空置率大约是多少。"
            "只返回一个数字（百分比，如5），不要其他文字。"
        )
        for token in raw.replace("%", "").split():
            try:
                v = float(token)
                print(f"  采用空置率：{v}%")
                return v / 100 if v > 1 else v
            except ValueError:
                continue
        print(f"  API返回无法解析：{raw}，使用默认值3%")
    except Exception as e:
        print(f"  API查询失败：{e}，使用默认值3%")
    return 0.03


def query_renewal_rate(structure: str, build_year: int, valuation_year: int, lifespan: int) -> float:
    """按年限公式推算成新率，直接返回。"""
    age = valuation_year - build_year
    rate = round(max(0.0, 1 - age / lifespan), 2)
    print(f"\n【成新率】楼龄{age}年，耐用年限{lifespan}年，成新率：{rate*100:.0f}%")
    return rate


def query_discount_rate_components(city: str, usage: str) -> dict:
    """返回报酬率各分项默认值。"""
    print(f"\n【报酬率】{city} {usage}物业，采用默认分项值")
    return {
        "investment_risk": 0.015,
        "management_burden": 0.015,
        "liquidity_discount": 0.01,
        "investment_preference": -0.005,
    }


def query_rental_trend(city: str, usage: str) -> tuple:
    """返回租金趋势默认值。"""
    print(f"\n【租金趋势】{city} {usage}物业，采用默认值：前3年不变，之后年增长3%")
    return 3, 0.03


def get_replacement_cost(city: str, structure: str) -> float:
    """API查询建筑重置价格，失败时请求用户输入。"""
    print(f"\n【重置价格】{city} {structure}建筑")
    try:
        raw = _qwen_query(
            f"请查询{city}{structure}建筑当前重置价格大约是多少元/平方米。"
            "只返回一个数字，不要其他文字。"
        )
        for token in raw.replace("元", "").replace("/㎡", "").replace("/平方米", "").split():
            try:
                val = float(token)
                print(f"  采用重置价格：{val} 元/㎡")
                return val
            except ValueError:
                continue
        print(f"  API返回无法解析：{raw}")
    except Exception as e:
        print(f"  API查询失败：{e}")
    val = input("  请输入重置价格（元/㎡）：").strip()
    return float(val)
