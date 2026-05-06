# -*- coding: utf-8 -*-
"""测试 Word 报告生成（基于占位符模板）"""
import sys
import os

# 确保 UTF-8 编码
if sys.stdout.encoding != 'utf-8':
    import subprocess
    env = os.environ.copy()
    env['PYTHONUTF8'] = '1'
    subprocess.run([sys.executable] + sys.argv, env=env)
    sys.exit(0)

from datetime import date
from calculator import PropertyInput, calculate
from report_docx import generate_docx_report


def test_template_case():
    """测试原始模板案例数据（西塞山湖滨东路38-C1-C2-10号）"""
    print("=" * 60)
    print("测试 Word 报告生成（基于占位符模板）")
    print("=" * 60)

    # 使用原始模板的数据
    p = PropertyInput(
        address='西塞山湖滨东路38-C1-C2-10号',
        city='黄石',
        district='西塞山区',
        usage='商业',
        building_area=68.14,
        structure='钢混结构',
        build_year=1984,
        lifespan=60,
        land_expire_date=date(2046, 7, 24),
        valuation_date=date(2026, 4, 29),
        monthly_rent_per_sqm=48.0,
        vacancy_rate=0.03,
        effective_lease_rate=1.0,
        deposit_months=2,
        deposit_rate=0.015,
        management_fee_rate=0.01,
        maintenance_fee_rate=0.01,
        insurance_fee_rate=0.001,
        risk_free_rate=0.015,
        investment_risk=0.02,
        management_burden=0.005,
        liquidity_discount=0.01,
        investment_preference=0.0,
        stable_years=3,
        growth_rate=0.03,
        renewal_rate=0.80,
        replacement_cost=1960.0,
        owner_type='个人',
        location='市区',
        comparable_rents=[],
        tax_rate=0.16862,
        tax_explanation='房产税12% + 增值税附加5.333%'
    )

    print("\n【输入参数】")
    print(f"  地址: {p.address}")
    print(f"  建筑面积: {p.building_area}㎡")
    print(f"  月租金: {p.monthly_rent_per_sqm}元/㎡")
    print(f"  空置率: {p.vacancy_rate*100}%")
    print(f"  重置价格: {p.replacement_cost}元/㎡")
    print(f"  成新率: {p.renewal_rate*100}%")

    # 计算
    print("\n【计算中...】")
    result = calculate(p)

    print("\n【计算结果】")
    print(f"  年租金收入: {result.annual_rent_per_sqm:.2f}元/㎡")
    print(f"  年有效毛收入: {result.gross_income_per_sqm:.2f}元/㎡")
    print(f"  年运营费用: {result.opex_per_sqm:.2f}元/㎡")
    print(f"  年净收益: {result.net_income_per_sqm:.2f}元/㎡")
    print(f"  报酬率: {result.discount_rate*100:.2f}%")
    print(f"  稳定期折现: {result.v1_per_sqm:.2f}元/㎡")
    print(f"  增长期折现: {result.v2_per_sqm:.0f}元/㎡")
    print(f"  残值折现: {result.v3_per_sqm:.2f}元/㎡")
    print(f"  最终单价: {result.unit_price}元/㎡")

    # 生成 Word 报告
    print("\n【生成 Word 报告】")
    filename = f"测试报告_{p.valuation_date.strftime('%Y%m%d')}.docx"
    path = generate_docx_report(p, result, filename)

    print("\n" + "=" * 60)
    print("✓ 测试完成")
    print("=" * 60)
    print(f"\n请打开文件验证数据正确性: {path}")
    print("\n【数据验证清单】")
    print("  [ ] 月租金: 48元/㎡")
    print("  [ ] 空置率: 3%")
    print("  [ ] 存款利率: 1.5%")
    print("  [ ] 押金月数: 2个月")
    print("  [ ] 建筑面积: 68.14㎡")
    print("  [ ] 有效出租率: 100%")
    print("  [ ] 重置价格: 1960元/㎡")
    print("  [ ] 成新率: 80%")
    print("  [ ] 年租金收入: 558.72元/㎡")
    print("  [ ] 押金利息: 1.44元/㎡")
    print("  [ ] 年有效毛收入: 560.16元/㎡")
    print("  [ ] 年运营费用: 121.22元/㎡")
    print("  [ ] 年净收益: 438.94元/㎡")
    print("  [ ] 报酬率: 5%")
    print("  [ ] 稳定期折现: 1195.34元/㎡")
    print("  [ ] 增长期折现: 5363元/㎡")
    print("  [ ] 残值折现: 263.53元/㎡")
    print("  [ ] 最终单价: 6820元/㎡")


if __name__ == "__main__":
    test_template_case()
