# -*- coding: utf-8 -*-
"""
税率判断模块

依据：
- 房产税：《房产税暂行条例》，出租房产按租金收入12%征收
- 个人出租住宅：财税[2008]24号，税率4%
- 增值税：财税[2016]36号，小规模纳税人5%简易计税；一般纳税人9%
- 增值税附加（城建税7%/5%/1% + 教育费附加3% + 地方教育附加2%）
- 印花税：税率0.1%（租赁合同）
- 财税[2016]43号：计征房产税的租金收入不含增值税
"""

from dataclasses import dataclass


@dataclass
class TaxResult:
    property_tax_rate: float        # 房产税率
    vat_rate: float                 # 增值税率（含附加）
    stamp_duty_rate: float          # 印花税率
    total_rate: float               # 合计有效税率（作用于含税租金）
    explanation: str                # 适用依据说明


def compute_tax(
    owner_type: str,   # "个人" 或 "企业"
    usage: str,        # "住宅" 或其他（商业/办公/工业等）
    location: str,     # "市区" / "县城" / "农村"
    taxpayer_type: str = "小规模",  # "小规模" 或 "一般"
) -> TaxResult:

    notes = []

    # ── 房产税 ──────────────────────────────────────────
    is_residential = "住宅" in usage
    if owner_type == "个人" and is_residential:
        property_tax_rate = 0.04
        notes.append("房产税：个人出租住宅适用4%（财税[2008]24号）")
    else:
        property_tax_rate = 0.12
        notes.append("房产税：出租非住宅或企业产权适用12%（《房产税暂行条例》）")

    # ── 增值税 ──────────────────────────────────────────
    if owner_type == "个人" and is_residential:
        vat_base = 0.05
        notes.append("增值税：个人出租住宅5%简易计税（财税[2016]36号）")
    elif taxpayer_type == "一般":
        vat_base = 0.09
        notes.append("增值税：一般纳税人出租不动产9%（财税[2016]36号）")
    else:
        vat_base = 0.05
        notes.append("增值税：小规模纳税人5%简易计税（财税[2016]36号）")

    # 城建税附加率（城建税+教育费附加+地方教育附加）
    urban_map = {"市区": 0.07, "县城": 0.05, "农村": 0.01}
    urban_rate = urban_map.get(location, 0.07)
    surcharge = vat_base * (urban_rate + 0.03 + 0.02)
    vat_total = vat_base + surcharge
    notes.append(
        f"增值税附加：城建税{urban_rate*100:.0f}%+教育费附加3%+地方教育附加2%，"
        f"附加合计{surcharge*100:.3f}%"
    )

    # ── 印花税 ──────────────────────────────────────────
    stamp_duty_rate = 0.001
    notes.append("印花税：租赁合同0.1%（《印花税法》）")

    # ── 财税[2016]43号调整 ──────────────────────────────
    # 房产税计税基数为不含增值税租金，需换算到含税租金口径
    # 设含税租金为R，不含税 = R/(1+vat_base)
    # 房产税 = R/(1+vat_base) × property_tax_rate
    # 增值税及附加 = R × vat_total/(1+vat_base)  （价内税换算）
    # 印花税 = R × stamp_duty_rate
    # 合计有效税率（相对于含税租金R）：
    effective_property_tax = property_tax_rate / (1 + vat_base)
    effective_vat = vat_total / (1 + vat_base)
    total_rate = effective_property_tax + effective_vat + stamp_duty_rate
    notes.append(
        "依财税[2016]43号，房产税计税租金不含增值税，已换算为含税租金口径"
    )

    explanation = "\n".join(f"  · {n}" for n in notes)
    explanation += f"\n  · 合计有效税率（含税租金口径）：{total_rate*100:.3f}%"

    return TaxResult(
        property_tax_rate=property_tax_rate,
        vat_rate=vat_total,
        stamp_duty_rate=stamp_duty_rate,
        total_rate=round(total_rate, 5),
        explanation=explanation,
    )


def ask_taxpayer_type() -> str:
    print("\n  纳税人类型：1) 小规模纳税人（默认）  2) 一般纳税人")
    choice = input("  请选择（直接回车选1）：").strip()
    return "一般" if choice == "2" else "小规模"


def ask_location() -> str:
    print("\n  房产所在区位：1) 市区（默认）  2) 县城  3) 农村")
    choice = input("  请选择（直接回车选1）：").strip()
    return {"2": "县城", "3": "农村"}.get(choice, "市区")
