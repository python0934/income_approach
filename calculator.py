# -*- coding: utf-8 -*-
"""
收益法计算模块

公式依据：《房地产估价规范》GB/T 50291
"""
from dataclasses import dataclass, field
from datetime import date


@dataclass
class PropertyInput:
    building_area: float
    structure: str
    land_expire_date: date
    build_year: int
    usage: str
    owner_type: str
    address: str
    city: str
    district: str

    monthly_rent_per_sqm: float
    replacement_cost: float
    deposit_rate: float

    effective_lease_rate: float
    vacancy_rate: float
    deposit_months: int
    renewal_rate: float
    lifespan: int

    risk_free_rate: float
    investment_risk: float
    management_burden: float
    liquidity_discount: float
    investment_preference: float

    stable_years: int               # 前N年租金不变（整数）
    growth_rate: float

    tax_rate: float
    tax_explanation: str

    management_fee_rate: float = None
    maintenance_fee_rate: float = None
    insurance_fee_rate: float = None

    comparable_rents: list = field(default_factory=list)  # [{"desc": str, "rent": float}]
    valuation_date: date = field(default_factory=date.today)
    location: str = "市区"  # 房产所在区位：市区/县城/农村
    warnings: list = field(default_factory=list)  # [{"param": str, "value": ..., "message": str}]


@dataclass
class CalcResult:
    land_remaining: float
    building_remaining: float
    income_period: float
    rentable_area: float
    annual_rent_per_sqm: float
    deposit_interest_per_sqm: float
    gross_income_per_sqm: float
    management_fee: float
    maintenance_fee: float
    insurance_fee: float
    tax_fee: float
    opex_per_sqm: float
    net_income_per_sqm: float
    discount_rate: float
    v1_per_sqm: float
    v2_per_sqm: float
    v3_per_sqm: float
    unit_price: float
    total_price: float


def _years_remaining(expire_date: date, valuation_date: date) -> float:
    delta = expire_date - valuation_date
    return round(delta.days / 365, 2)


def calculate(p: PropertyInput) -> CalcResult:
    land_remaining = _years_remaining(p.land_expire_date, p.valuation_date)
    age = p.valuation_date.year - p.build_year
    building_remaining = p.lifespan - age
    income_period = round(min(land_remaining, float(building_remaining)), 2)

    rentable_area = round(p.building_area * p.effective_lease_rate, 2)

    annual_rent = round(p.monthly_rent_per_sqm * 12 * (1 - p.vacancy_rate), 2)
    deposit_interest = round(p.monthly_rent_per_sqm * p.deposit_rate * p.deposit_months, 2)
    gross_income = round(annual_rent + deposit_interest, 2)

    mgmt_rate = p.management_fee_rate if p.management_fee_rate is not None else 0.01
    maint_rate = p.maintenance_fee_rate if p.maintenance_fee_rate is not None else 0.01
    insur_rate = p.insurance_fee_rate if p.insurance_fee_rate is not None else 0.001

    management_fee = round(gross_income * mgmt_rate, 2)
    maintenance_fee = round(p.replacement_cost * maint_rate, 2)
    insurance_fee = round(p.replacement_cost * p.renewal_rate * insur_rate, 2)
    tax_fee = round(gross_income * p.tax_rate, 2)
    opex = round(management_fee + maintenance_fee + insurance_fee + tax_fee, 2)

    net_income = round(gross_income - opex, 2)

    Y = round(
        p.risk_free_rate + p.investment_risk + p.management_burden
        + p.liquidity_discount + p.investment_preference,
        4,
    )

    n1 = p.stable_years
    n2 = income_period - n1
    g = p.growth_rate
    assert Y > g, f"折现率Y({Y})必须大于增长率g({g})"
    assert n2 >= 0, f"稳定期({n1})不得超过收益期({income_period:.1f})"

    v1 = round(net_income / Y * (1 - 1 / (1 + Y) ** n1), 2)
    v2 = round(net_income / (Y - g) * (1 - ((1 + g) / (1 + Y)) ** n2) / (1 + Y) ** n1, 2)

    used_years = age + income_period
    residual_rate = max(0.0, 1 - used_years / p.lifespan)
    v3 = round(p.replacement_cost * residual_rate / (1 + Y) ** income_period, 2)

    unit_price = round((v1 + v2 + v3) / 10) * 10
    total_price = round(unit_price * p.building_area)

    return CalcResult(
        land_remaining=land_remaining,
        building_remaining=building_remaining,
        income_period=income_period,
        rentable_area=rentable_area,
        annual_rent_per_sqm=round(annual_rent, 2),
        deposit_interest_per_sqm=round(deposit_interest, 2),
        gross_income_per_sqm=gross_income,
        management_fee=management_fee,
        maintenance_fee=maintenance_fee,
        insurance_fee=insurance_fee,
        tax_fee=tax_fee,
        opex_per_sqm=opex,
        net_income_per_sqm=net_income,
        discount_rate=Y,
        v1_per_sqm=v1,
        v2_per_sqm=v2,
        v3_per_sqm=v3,
        unit_price=unit_price,
        total_price=total_price,
    )
