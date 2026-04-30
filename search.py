# -*- coding: utf-8 -*-
import json
import requests
from config import DASHSCOPE_API_KEY, DASHSCOPE_BASE_URL, DASHSCOPE_TEXT_MODEL


def _search_query(prompt: str) -> str:
    resp = requests.post(
        f"{DASHSCOPE_BASE_URL}/chat/completions",
        headers={"Authorization": f"Bearer {DASHSCOPE_API_KEY}", "Content-Type": "application/json"},
        json={
            "model": DASHSCOPE_TEXT_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "enable_search": True,
            "max_tokens": 1024,
        },
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()


def get_deposit_rate() -> float:
    print("\n【联网查询】正在查询中国人民银行一年期定期存款利率...")
    try:
        raw = _search_query(
            "请查询中国人民银行最新的一年期定期存款基准利率是多少。"
            "只返回一个数字（百分比形式，如1.5），不要其他文字。"
        )
        for token in raw.replace("%", "").split():
            try:
                val = float(token)
                print(f"  查询结果：{val}%")
                confirm = input(f"  是否采用 {val}%？（直接回车确认，输入新值覆盖）：").strip()
                if confirm:
                    val = float(confirm)
                return val / 100 if val > 1 else val
            except ValueError:
                continue
        print(f"  AI返回内容：{raw}")
    except Exception as e:
        print(f"  联网查询失败：{e}")
    val = input("  请手动输入一年期定期存款利率（%，如1.5）[默认1.5]：").strip()
    if not val:
        val = "1.5"
    v = float(val)
    return v / 100 if v > 1 else v


def get_market_rent(address: str, usage: str, area: float) -> tuple:
    print(f"\n【联网查询】正在查询 {address} 周边同类{usage}物业市场租金...")
    comparables = []
    try:
        raw = _search_query(
            f"请查询 {address} 周边同类{usage}物业的市场月租金水平（元/平方米）。"
            f"估价对象面积约{area}㎡。"
            f"请列出3个可比案例，每个案例包含简短描述和月租金单价。"
            f"以JSON数组格式返回：[{{\"desc\": \"描述\", \"rent\": 数字}}]，只返回JSON。"
        )
        if "```" in raw:
            raw = raw.split("```", 2)[1]
            if raw.startswith("json"):
                raw = raw[4:]
            raw = raw.strip()
        data = json.loads(raw)
        if isinstance(data, list) and data:
            print("  查询到以下可比案例：")
            for i, c in enumerate(data, 1):
                print(f"    {i}. {c['desc']}，租金 {c['rent']} 元/㎡")
                comparables.append({"desc": c["desc"], "rent": float(c["rent"])})
            rents = [c["rent"] for c in comparables]
            avg = sum(rents) / len(rents)
            print(f"  平均租金：{avg:.1f} 元/㎡")
            val = input(f"  请输入最终采用的月租金（元/㎡）[默认{avg:.1f}]：").strip()
            if not val:
                return avg, comparables
            return float(val), comparables
    except Exception as e:
        print(f"  联网查询失败：{e}，请手动输入。")

    print("  请输入可比案例（最多3个，输入空行结束）：")
    for i in range(1, 4):
        desc = input(f"  可比案例{i}描述（空行跳过）：").strip()
        if not desc:
            break
        try:
            rent = float(input(f"  可比案例{i}月租金（元/㎡）：").strip())
            comparables.append({"desc": desc, "rent": rent})
        except ValueError:
            break
    val = input("  请输入最终采用的月租金（元/㎡）：").strip()
    return float(val), comparables


def query_vacancy_rate(city: str, district: str, usage: str) -> float:
    print(f"\n【联网查询】正在查询 {city}{district} {usage}物业空置率...")
    default = 0.03
    try:
        raw = _search_query(
            f"请查询{city}{district}地区{usage}物业的市场空置率（%）。"
            f"只返回一个数字（百分比形式，如3），不要其他文字。"
        )
        for token in raw.replace("%", "").split():
            try:
                val = float(token)
                print(f"  查询结果：{val}%")
                confirm = input(f"  是否采用 {val}%？（直接回车确认，输入新值覆盖）：").strip()
                v = float(confirm) if confirm else val
                return v / 100 if v > 1 else v
            except ValueError:
                continue
        print(f"  AI返回内容：{raw}")
    except Exception as e:
        print(f"  联网查询失败：{e}")
    confirm = input(f"  请输入空置率（%）[默认{default*100:.0f}]：").strip()
    v = float(confirm) if confirm else default * 100
    return v / 100 if v > 1 else v


def query_renewal_rate(structure: str, build_year: int, valuation_year: int, lifespan: int) -> float:
    age = valuation_year - build_year
    formula_rate = round(max(0.0, 1 - age / lifespan), 2)
    print(f"\n【成新率估算】楼龄{age}年，耐用年限{lifespan}年，理论成新率：{formula_rate*100:.0f}%")
    try:
        raw = _search_query(
            f"房地产估价中，{structure}建筑，建成于{build_year}年，至{valuation_year}年楼龄{age}年，"
            f"耐用年限{lifespan}年，综合考虑维护状况，成新率一般取多少？"
            f"只返回一个数字（百分比形式，如75），不要其他文字。"
        )
        for token in raw.replace("%", "").split():
            try:
                val = float(token)
                print(f"  AI参考成新率：{val}%")
                confirm = input(f"  是否采用 {val}%？（直接回车确认，输入新值覆盖）：").strip()
                v = float(confirm) if confirm else val
                return v / 100 if v > 1 else v
            except ValueError:
                continue
    except Exception as e:
        print(f"  联网查询失败：{e}")
    confirm = input(f"  请输入成新率（%）[默认{formula_rate*100:.0f}]：").strip()
    v = float(confirm) if confirm else formula_rate * 100
    return v / 100 if v > 1 else v


def query_discount_rate_components(city: str, usage: str) -> dict:
    defaults = {"investment_risk": 0.015, "management_burden": 0.015,
                "liquidity_discount": 0.01, "investment_preference": -0.005}
    print(f"\n【联网查询】正在查询 {city} {usage}物业报酬率参考值...")
    try:
        raw = _search_query(
            f"房地产估价累加法中，{city}{usage}物业的报酬率各分项参考值是多少？"
            f"请以JSON格式返回：{{\"investment_risk\":数字,\"management_burden\":数字,"
            f"\"liquidity_discount\":数字,\"investment_preference\":数字}}，"
            f"数值为小数形式（如0.015表示1.5%），investment_preference通常为负数，只返回JSON。"
        )
        if "```" in raw:
            raw = raw.split("```", 2)[1]
            if raw.startswith("json"):
                raw = raw[4:]
            raw = raw.strip()
        data = json.loads(raw)
        labels = {"investment_risk": "投资风险补偿率", "management_burden": "管理负担补偿率",
                  "liquidity_discount": "缺乏流动性补偿率", "investment_preference": "投资带来的优惠率"}
        result = {}
        for key, label in labels.items():
            suggested = data.get(key, defaults[key])
            print(f"  {label}：{suggested*100:.2f}%")
            confirm = input(f"  是否采用？（直接回车确认，输入新值覆盖）：").strip()
            if confirm:
                v = float(confirm)
                result[key] = v / 100 if abs(v) > 1 else v
            else:
                result[key] = suggested
        return result
    except Exception as e:
        print(f"  联网查询失败：{e}，使用默认值。")
    labels = {"investment_risk": "投资风险补偿率", "management_burden": "管理负担补偿率",
              "liquidity_discount": "缺乏流动性补偿率", "investment_preference": "投资带来的优惠率"}
    result = {}
    for key, label in labels.items():
        d = defaults[key]
        confirm = input(f"  {label}（%）[默认{d*100:.2f}]：").strip()
        if confirm:
            v = float(confirm)
            result[key] = v / 100 if abs(v) > 1 else v
        else:
            result[key] = d
    return result


def query_rental_trend(city: str, usage: str) -> tuple:
    print(f"\n【联网查询】正在查询 {city} {usage}物业租金趋势...")
    try:
        raw = _search_query(
            f"房地产收益法估价中，{city}{usage}物业近年租金趋势如何？"
            f"请给出：前几年租金保持不变（stable_years，整数），之后年增长率（growth_rate，小数如0.03）。"
            f"以JSON格式返回：{{\"stable_years\":数字,\"growth_rate\":数字}}，只返回JSON。"
        )
        if "```" in raw:
            raw = raw.split("```", 2)[1]
            if raw.startswith("json"):
                raw = raw[4:]
            raw = raw.strip()
        data = json.loads(raw)
        sy = int(data.get("stable_years", 3))
        gr = float(data.get("growth_rate", 0.03))
        print(f"  建议：前{sy}年租金不变，之后年增长率{gr*100:.1f}%")
        confirm = input(f"  是否采用？（直接回车确认，输入'N年,R%'覆盖，如'3,2'）：").strip()
        if confirm:
            parts = confirm.replace("，", ",").split(",")
            sy = int(parts[0])
            gr_raw = float(parts[1])
            gr = gr_raw / 100 if gr_raw > 1 else gr_raw
        return sy, gr
    except Exception as e:
        print(f"  联网查询失败：{e}")
    sy_s = input("  前N年租金不变（N）[默认3]：").strip()
    gr_s = input("  之后年增长率（%）[默认3]：").strip()
    sy = int(sy_s) if sy_s else 3
    gr_raw = float(gr_s) if gr_s else 3.0
    return sy, (gr_raw / 100 if gr_raw > 1 else gr_raw)


def get_replacement_cost(city: str, structure: str) -> float:
    print(f"\n【联网查询】正在查询 {city} {structure}建筑重置价格...")
    try:
        raw = _search_query(
            f"请查询{city}地区{structure}非生产用房的建筑重置价格标准（元/平方米）。"
            f"参考当地造价站发布的建安工程造价指标或房屋重置价格标准。"
            f"只返回一个数字（元/平方米），不要其他文字。"
        )
        for token in raw.replace("元/平方米", "").replace("元/㎡", "").split():
            try:
                val = float(token)
                print(f"  查询结果：{val} 元/㎡")
                confirm = input(f"  是否采用 {val} 元/㎡？（直接回车确认，输入新值覆盖）：").strip()
                if confirm:
                    return float(confirm)
                return val
            except ValueError:
                continue
        print(f"  AI返回内容：{raw}")
    except Exception as e:
        print(f"  联网查询失败：{e}")
    val = input(f"  请手动输入{structure}重置价格（元/㎡）：").strip()
    return float(val)
