# -*- coding: utf-8 -*-
import json
import requests
from config import DASHSCOPE_API_KEY, DASHSCOPE_BASE_URL, DASHSCOPE_TEXT_MODEL
from params import record_fallback, get_discount_rate_reference
from data_validator import validate_replacement_cost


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
    """联网查询央行一年期定期存款利率，失败时返回默认值1.5%并记录警告。"""
    print("\n【联网查询】正在查询中国人民银行一年期定期存款利率...")
    try:
        from datetime import date
        today = date.today()
        raw = _qwen_query(
            f"请查询中国人民银行截至{today.year}年{today.month}月最新的一年期定期存款基准利率是多少。"
            f"要求：优先取近3个月内的数据，如没有则取近6个月，再没有取近1年，最远不超过近3年。如有调整以最新为准。"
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
    record_fallback("deposit_rate", 0.015, "联网查询失败，缺乏有效市场数据")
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
    """API查询空置率，失败时询问用户输入。"""
    print(f"\n【空置率】{city}{district} {usage}物业")
    try:
        from datetime import date
        today = date.today()
        raw = _qwen_query(
            f"请查询{city}{district}{usage}物业在{today.year}年{today.month}月的市场空置率。"
            f"严格要求：1.用途优先级：优先查{usage}物业数据，如没有则查同类物业（如商业含商铺/底商/临街店面），再没有则查该区域综合物业；"
            f"2.时效性优先级：优先取近3个月内的数据，如没有则取近6个月，再没有取近1年，最远不超过近3年。"
            "只返回一个数字（百分比，如5），不要其他文字。"
        )
        for token in raw.replace("%", "").split():
            try:
                v = float(token)
                print(f"  采用空置率：{v}%")
                return v / 100 if v > 1 else v
            except ValueError:
                continue
        print(f"  API返回无法解析：{raw}")
    except Exception as e:
        print(f"  API查询失败：{e}")
    print("  联网查询未获取到有效空置率数据，请手动输入。")
    while True:
        val = input(f"  请输入空置率(%，如5表示5%，回车使用默认值3%）：").strip()
        if not val:
            print("  采用默认空置率：3%")
            record_fallback("vacancy_rate", 0.03, "联网查询失败，用户确认使用默认值")
            return 0.03
        try:
            v = float(val)
            rate = v / 100 if v > 1 else v
            print(f"  采用空置率：{v if v > 1 else v*100}%")
            return rate
        except ValueError:
            print("  请输入数字（如5表示5%）。")


def query_renewal_rate(structure: str, build_year: int, valuation_year: int, lifespan: int) -> float:
    """按年限公式推算成新率，直接返回。"""
    age = valuation_year - build_year
    rate = round(max(0.0, 1 - age / lifespan), 2)
    print(f"\n【成新率】楼龄{age}年，耐用年限{lifespan}年，成新率：{rate*100:.0f}%")
    return rate


def query_discount_rate_components(city: str, usage: str) -> dict:
    """强制用户输入报酬率各分项值（无默认值），显示参考参数组合。"""
    from params import get_reference_params
    ref = get_discount_rate_reference()
    ref_params = get_reference_params(city, usage)

    print(f"\n【报酬率分项】{city} {usage}物业")

    # 显示参考参数组合
    if ref_params:
        ref_comps = ref_params.get("discount_rate_components", {})
        ref_total = ref_params.get("discount_rate_total", 0)
        print(f"  参考参数组合（{city}同类物业历史数据）：")
        print(f"    投资风险补偿率: {ref_comps.get('investment_risk', 0)*100:.1f}%")
        print(f"    管理负担补偿率: {ref_comps.get('management_burden', 0)*100:.1f}%")
        print(f"    缺乏流动性补偿率: {ref_comps.get('liquidity_discount', 0)*100:.1f}%")
        print(f"    投资优惠率: {ref_comps.get('investment_preference', 0)*100:.1f}%")
        print(f"    参考报酬率合计: {ref_total*100:.1f}%")
        print(f"    参考Y-g: {ref_params.get('typical_y_minus_g', 0)*100:.1f}%")
        print()

    print("  请根据市场调研数据输入报酬率各分项（累加法）：")

    def _ask(name: str, label: str) -> float:
        r = ref.get(name, {})
        rng = r.get("typical_range", [])
        hint = f"（参考范围：{rng[0]*100:.1f}%~{rng[1]*100:.1f}%）" if rng else ""
        while True:
            val = input(f"    {label}{hint}：").strip()
            try:
                v = float(val)
                return v / 100
            except ValueError:
                print("    请输入数字（如 1.5 表示1.5%）。")

    investment_risk = _ask("investment_risk", "投资风险补偿率(%)")
    management_burden = _ask("management_burden", "管理负担补偿率(%)")
    liquidity_discount = _ask("liquidity_discount", "缺乏流动性补偿率(%)")
    investment_preference = _ask("investment_preference", "投资带来的优惠率(%)，通常为负值或0")

    total = investment_risk + management_burden + liquidity_discount + investment_preference
    print(f"  风险报酬率合计: {total*100:.2f}%（不含无风险利率）")

    return {
        "investment_risk": investment_risk,
        "management_burden": management_burden,
        "liquidity_discount": liquidity_discount,
        "investment_preference": investment_preference,
    }


def query_rental_trend(city: str, usage: str, discount_rate: float = None) -> tuple:
    """强制用户输入租金趋势参数（无默认值），并提示 Y-g 敏感度。"""
    print(f"\n【租金趋势】{city} {usage}物业")
    print("  请根据当地市场调研数据输入租金趋势参数：")
    while True:
        val = input("    前N年租金不变的年数（整数）：").strip()
        try:
            stable_years = int(val)
            if stable_years >= 0:
                break
            print("    请输入非负整数。")
        except ValueError:
            print("    请输入整数。")
    while True:
        val = input("    之后的年租金增长率(%)（如3表示3%）：").strip()
        try:
            g = float(val)
            growth_rate = g / 100

            # 敏感度提示
            if discount_rate is not None:
                y_minus_g = discount_rate - growth_rate
                if y_minus_g <= 0:
                    print(f"    ❌ 错误：增长率{growth_rate*100:.1f}% ≥ 报酬率{discount_rate*100:.1f}%，DCF公式不收敛，请重新输入")
                    continue
                elif y_minus_g < 0.02:
                    multiplier = 1 / y_minus_g
                    print(f"    ⚠️ 警告：Y-g = {y_minus_g*100:.2f}%（<2%），增长期乘数{multiplier:.0f}倍，结果将极度敏感")
                    confirm = input("    确认使用此增长率？(y/n)：").strip().lower()
                    if confirm != 'y':
                        continue
                elif y_minus_g < 0.03:
                    multiplier = 1 / y_minus_g
                    print(f"    ⚠️ 提示：Y-g = {y_minus_g*100:.2f}%，增长期乘数{multiplier:.1f}倍，结果对参数变化敏感")
                else:
                    multiplier = 1 / y_minus_g
                    print(f"    ℹ️ Y-g = {y_minus_g*100:.2f}%，增长期乘数{multiplier:.1f}倍")
            break
        except ValueError:
            print("    请输入数字。")
    print(f"  采用：前{stable_years}年不变，之后年增长{growth_rate*100:.1f}%")
    return stable_years, growth_rate


def _parse_cost_number(raw: str) -> float:
    """从AI返回文本中提取重置价格数字。"""
    import re
    cleaned = raw.replace("元", "").replace("/㎡", "").replace("/平方米", "").replace(",", "").replace("，", "")
    range_match = re.search(r'(\d+\.?\d*)\s*[-–~]\s*(\d+\.?\d*)', cleaned)
    if range_match:
        low = float(range_match.group(1))
        high = float(range_match.group(2))
        return round((low + high) / 2, 0)
    for token in cleaned.split():
        try:
            return float(token)
        except ValueError:
            continue
    nums = re.findall(r'(\d+\.?\d*)', cleaned)
    if nums:
        return float(nums[0])
    return 0.0


def _query_replacement_r1(city: str, structure: str, tier: str, cost_range: tuple) -> float:
    """Round 1: 建安成本直接查询。返回数值，失败返回None。"""
    from datetime import date
    today = date.today()
    lo, hi = cost_range if cost_range else (0, 0)
    range_hint = f"该等级城市{structure}建筑的建安成本通常在{lo}-{hi}元/㎡范围内。" if cost_range else ""

    prompt = (
        f"请查询{city}{structure}建筑在{today.year}年{today.month}月的重置价格（建安成本）。\n"
        f"重要背景：{city}属于{tier}城市，{range_hint}\n"
        f"严格要求：\n"
        f"1. 查询的是建安成本（建筑安装工程造价），不是房屋售价\n"
        f"2. 时效性：优先近6个月数据，最远不超过3年\n"
        f"3. 如果查到的数据明显超出{lo}-{hi}范围，请核实是否混淆了售价和造价\n"
        f"只返回一个数字（元/㎡），不要其他文字。"
    )

    print(f"  [Round 1] 查询建安成本: {city} {structure}")
    try:
        raw = _qwen_query(prompt)
        val = _parse_cost_number(raw)
        if val > 0:
            print(f"    R1结果: {val} 元/㎡")
            return val
        print(f"    R1返回无法解析: {raw}")
    except Exception as e:
        print(f"    R1查询失败: {e}")
    return None


def _query_replacement_r2(city: str, structure: str, tier: str, cost_range: tuple) -> float:
    """Round 2: 工程造价指标验证。返回数值，失败返回None。"""
    from datetime import date
    today = date.today()
    lo, hi = cost_range if cost_range else (0, 0)
    range_hint = f"该等级城市{structure}建筑造价通常在{lo}-{hi}元/㎡。" if cost_range else ""

    prompt = (
        f"请查询{city}地区{structure}建筑的单方工程造价指标（{today.year}年）。\n"
        f"数据来源优先级：住建局发布的工程造价信息 > 统计局建筑业数据 > 工程结算案例\n"
        f"重要背景：{city}属于{tier}城市，{range_hint}\n"
        f"严格要求：\n"
        f"1. 查询的是建筑工程造价（含土建+安装+装饰），不是土地价格或房屋售价\n"
        f"2. 时效性：优先近1年数据，最远不超过3年\n"
        f"3. 如有多个数据，取中间值\n"
        f"只返回一个数字（元/㎡），不要其他文字。"
    )

    print(f"  [Round 2] 查询工程造价指标: {city} {structure}")
    try:
        raw = _qwen_query(prompt)
        val = _parse_cost_number(raw)
        if val > 0:
            print(f"    R2结果: {val} 元/㎡")
            return val
        print(f"    R2返回无法解析: {raw}")
    except Exception as e:
        print(f"    R2查询失败: {e}")
    return None


def get_replacement_cost(city: str, structure: str) -> float:
    """多轮AI查询建筑重置价格（交叉验证），失败时请求用户输入。"""
    from validator import REPLACEMENT_COST_RANGE, REPLACEMENT_COST_BY_TIER
    from config import CITY_TIER

    city = city or ""
    print(f"\n【重置价格】{city or '未知城市'} {structure}建筑（多轮交叉验证）")

    # 获取城市等级
    city_name = city.replace("市", "") if city else ""
    tier = CITY_TIER.get(city_name, "三线及以下") if city_name else "三线及以下"

    # 优先使用城市等级范围，fallback到通用范围
    cost_range = None
    if tier in REPLACEMENT_COST_BY_TIER:
        tier_ranges = REPLACEMENT_COST_BY_TIER[tier]
        cost_range = tier_ranges.get(structure)
    if not cost_range:
        cost_range = REPLACEMENT_COST_RANGE.get(structure)

    range_hint = ""
    if cost_range:
        lo, hi = cost_range
        range_hint = f"（{tier}城市{structure}参考范围：{lo}-{hi}元/㎡）"

    # === 两轮查询 ===
    r1 = _query_replacement_r1(city, structure, tier, cost_range)
    r2 = _query_replacement_r2(city, structure, tier, cost_range)

    # === 数据验证 ===
    if r1:
        valid, msg = validate_replacement_cost(r1, structure)
        if not valid:
            print(f"  ⚠️ R1数据异常: {msg}")
            r1 = None
    if r2:
        valid, msg = validate_replacement_cost(r2, structure)
        if not valid:
            print(f"  ⚠️ R2数据异常: {msg}")
            r2 = None

    # === 聚合逻辑 ===
    if r1 and r2:
        deviation = abs(r1 - r2) / max(r1, r2)
        print(f"  R1/R2偏差: {deviation*100:.1f}% (R1={r1}, R2={r2})")

        if deviation < 0.20:
            final = round((r1 + r2) / 2, 0)
            in_range = True
            if cost_range:
                lo, hi = cost_range
                in_range = lo <= final <= hi
            if in_range:
                print(f"  偏差<20%，取均值自动采用: {final} 元/㎡")
                return final
            else:
                print(f"  均值{final}元/㎡超出{range_hint}")
                confirm = input(f"  是否采用此值？(y=采用 / n=手动输入)：").strip().lower()
                if confirm == 'y':
                    return final

        elif deviation < 0.40:
            print(f"  偏差20-40%，请选择：")
            print(f"    1. R1（建安成本查询）: {r1} 元/㎡")
            print(f"    2. R2（工程造价指标）: {r2} 元/㎡")
            print(f"    3. 取均值: {round((r1 + r2) / 2, 0)} 元/㎡")
            print(f"    4. 手动输入")
            while True:
                choice = input(f"  请选择(1/2/3/4){range_hint}：").strip()
                if choice == '1':
                    return r1
                elif choice == '2':
                    return r2
                elif choice == '3':
                    return round((r1 + r2) / 2, 0)
                elif choice == '4':
                    break
                else:
                    print("  请输入1-4。")

        else:
            print(f"  偏差>40%，两轮结果分歧过大，请手动输入。")
            print(f"    R1（建安成本查询）: {r1} 元/㎡")
            print(f"    R2（工程造价指标）: {r2} 元/㎡")

    elif r1:
        print(f"  仅R1成功: {r1} 元/㎡")
        in_range = True
        if cost_range:
            lo, hi = cost_range
            in_range = lo <= r1 <= hi
        if in_range:
            confirm = input(f"  是否采用此值？(y=采用 / n=手动输入)：").strip().lower()
            if confirm == 'y':
                return r1
        else:
            print(f"  ⚠️ 超出{range_hint}，建议手动输入。")
            confirm = input(f"  是否仍然采用{r1}？(y/n)：").strip().lower()
            if confirm == 'y':
                return r1

    elif r2:
        print(f"  仅R2成功: {r2} 元/㎡")
        in_range = True
        if cost_range:
            lo, hi = cost_range
            in_range = lo <= r2 <= hi
        if in_range:
            confirm = input(f"  是否采用此值？(y=采用 / n=手动输入)：").strip().lower()
            if confirm == 'y':
                return r2
        else:
            print(f"  ⚠️ 超出{range_hint}，建议手动输入。")
            confirm = input(f"  是否仍然采用{r2}？(y/n)：").strip().lower()
            if confirm == 'y':
                return r2

    else:
        print("  两轮AI查询均失败，请手动输入。")

    # 手动输入
    while True:
        val = input(f"  请输入重置价格（元/㎡）{range_hint}：").strip()
        try:
            cost = float(val)
            if cost_range:
                lo, hi = cost_range
                if not (lo <= cost <= hi):
                    print(f"  ⚠️ 提示：输入值{cost}元/㎡超出{range_hint}")
                    confirm = input(f"  确认使用此值？(y/n)：").strip().lower()
                    if confirm != 'y':
                        continue
            return cost
        except ValueError:
            print("  请输入数字。")
