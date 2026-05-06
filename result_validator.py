# -*- coding: utf-8 -*-
"""
估价结果合理性校验模块
通过售价×租售比反推租金，与输入租金对比，判断结果是否偏离市场
"""

from config import CITY_TIER, RENT_TO_PRICE_RATIO


def validate_result(
    unit_price: float,
    monthly_rent: float,
    city: str,
    usage: str,
) -> dict:
    """
    校验估价结果合理性。

    Args:
        unit_price: 估价单价（元/㎡）
        monthly_rent: 输入的月租金（元/㎡）
        city: 城市名称
        usage: 物业用途

    Returns:
        {
            "is_valid": bool,
            "warnings": [str],
            "implied_rent": float,  # 单价反推的隐含租金
            "deviation_pct": float,  # 偏差百分比
            "rent_to_price_ratio": float,  # 实际租售比
            "reference_ratio": float,  # 参考租售比
        }
    """
    warnings = []

    # 获取城市等级和参考租售比
    city_name = city.replace("市", "")
    tier = CITY_TIER.get(city_name, "三线及以下")
    ratios = RENT_TO_PRICE_RATIO.get(tier, RENT_TO_PRICE_RATIO.get("三线及以下", {}))
    usage_key = "住宅" if "住宅" in usage else ("办公" if "办公" in usage else "商业")
    reference_ratio = ratios.get(usage_key, ratios.get("住宅", 0.0025))

    # 用估价单价反推隐含租金
    implied_rent = round(unit_price * reference_ratio, 1)

    # 计算实际租售比
    actual_ratio = monthly_rent / unit_price if unit_price > 0 else 0

    # 计算偏差
    deviation_pct = abs(implied_rent - monthly_rent) / monthly_rent * 100 if monthly_rent > 0 else 0

    # 商业/办公物业租售比波动大，阈值放宽
    is_commercial = usage_key in ("商业", "办公")
    warn_threshold = 40 if is_commercial else 30
    error_threshold = 60 if is_commercial else 45

    # 判断合理性
    is_valid = True

    if deviation_pct > error_threshold:
        is_valid = False
        warnings.append(
            f"⚠️ 严重偏差：估价单价{unit_price}元/㎡反推租金{implied_rent}元/㎡，"
            f"与输入租金{monthly_rent}元/㎡偏差{deviation_pct:.1f}%（>{error_threshold}%），"
            f"结果可能严重偏离市场"
        )
    elif deviation_pct > warn_threshold:
        warnings.append(
            f"⚠️ 中度偏差：估价单价反推租金{implied_rent}元/㎡，"
            f"与输入租金{monthly_rent}元/㎡偏差{deviation_pct:.1f}%（>{warn_threshold}%），"
            f"建议复核参数组合"
        )
    elif deviation_pct > 20:
        warnings.append(
            f"ℹ️ 轻度偏差：估价单价反推租金{implied_rent}元/㎡，"
            f"与输入租金{monthly_rent}元/㎡偏差{deviation_pct:.1f}%"
        )

    # 租售比异常检测（商业物业允许更大波动）
    ratio_tolerance = 80 if is_commercial else 50
    ratio_deviation = abs(actual_ratio - reference_ratio) / reference_ratio * 100 if reference_ratio > 0 else 0
    if ratio_deviation > ratio_tolerance:
        warnings.append(
            f"⚠️ 租售比异常：实际{actual_ratio*100:.3f}%，"
            f"参考值{reference_ratio*100:.3f}%（{tier}{usage_key}），"
            f"偏差{ratio_deviation:.1f}%"
        )

    return {
        "is_valid": is_valid,
        "warnings": warnings,
        "implied_rent": implied_rent,
        "deviation_pct": round(deviation_pct, 1),
        "rent_to_price_ratio": round(actual_ratio, 5),
        "reference_ratio": reference_ratio,
        "tier": tier,
    }


def validate_y_g_sensitivity(discount_rate: float, growth_rate: float) -> dict:
    """
    校验 Y-g 敏感度风险。

    当 Y 和 g 接近时（Y-g < 3%），微小变化会导致结果剧烈波动。
    """
    warnings = []
    y_minus_g = discount_rate - growth_rate
    multiplier = 1 / y_minus_g if y_minus_g > 0 else float('inf')

    risk_level = "low"

    if y_minus_g <= 0:
        warnings.append(
            f"❌ 致命错误：报酬率{discount_rate*100:.1f}% ≤ 增长率{growth_rate*100:.1f}%，"
            f"DCF公式不收敛，无法计算"
        )
        risk_level = "fatal"
    elif y_minus_g < 0.02:
        warnings.append(
            f"⚠️ 极高敏感度：Y-g = {y_minus_g*100:.2f}%（<2%），"
            f"增长期乘数{multiplier:.0f}倍，参数微小变化会导致结果剧烈波动，"
            f"建议调整报酬率或增长率使 Y-g ≥ 3%"
        )
        risk_level = "critical"
    elif y_minus_g < 0.03:
        warnings.append(
            f"⚠️ 高敏感度：Y-g = {y_minus_g*100:.2f}%（<3%），"
            f"增长期乘数{multiplier:.1f}倍，结果对参数变化敏感"
        )
        risk_level = "high"
    elif y_minus_g < 0.05:
        warnings.append(
            f"ℹ️ 中度敏感度：Y-g = {y_minus_g*100:.2f}%，"
            f"增长期乘数{multiplier:.1f}倍"
        )
        risk_level = "medium"

    return {
        "y_minus_g": round(y_minus_g, 4),
        "multiplier": round(multiplier, 1) if multiplier != float('inf') else None,
        "risk_level": risk_level,
        "warnings": warnings,
    }
