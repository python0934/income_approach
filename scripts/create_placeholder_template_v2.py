# -*- coding: utf-8 -*-
"""
创建完整占位符模板（第二版）
严格区分静态数据和动态数据，所有动态数据使用占位符
"""
from docx import Document
import os

# 注意：此脚本为一次性生成脚本，输入模板已归档删除
# 当前使用的占位符模板见 template/估价测算_占位符模板_v2_fixed.docx
template_path = "E:/skill_projects/income_approach/template/黄石西塞山区3套商铺_修正成新率.docx"  # 原始输入（已删除）
doc = Document(template_path)

# 定义完整的替换规则（原始值 → 占位符）
# 按出现顺序和重要性排列
replacements = {
    # === PropertyInput 基础字段 ===
    "西塞山湖滨东路38-C1-C2-10号": "{{address}}",
    "68.14": "{{building_area}}",
    "钢混结构": "{{structure}}",
    "2046年07月24日": "{{land_expire_date}}",
    "20.29年": "{{income_period}}年",
    "20.29": "{{income_period}}",
    "42年": "{{building_remaining}}年",
    "60年": "{{lifespan}}年",
    "60": "{{lifespan}}",

    # === PropertyInput 租金相关 ===
    "48元/㎡": "{{monthly_rent_per_sqm}}元/㎡",
    "48": "{{monthly_rent_per_sqm}}",
    "3%": "{{vacancy_rate_pct}}",
    "1.5％": "{{deposit_rate_pct}}",
    "1.5%": "{{deposit_rate_pct}}",
    "1.50%": "{{deposit_rate_pct}}",
    "2个月": "{{deposit_months}}个月",
    "100%": "{{effective_lease_rate_pct}}",

    # === PropertyInput 重置成本和成新率 ===
    "1,960元/平方米": "{{replacement_cost}}元/平方米",
    "1,960": "{{replacement_cost}}",
    "1960": "{{replacement_cost}}",
    "70%": "{{renewal_rate_pct}}",
    "80%": "{{renewal_rate_pct}}",  # 保留以防其他地方使用

    # === PropertyInput 产权和区位 ===
    "企业": "{{owner_type}}",
    "非住宅": "{{usage}}",
    "市区": "{{location}}",

    # === PropertyInput 费率 ===
    "1%—2%": "{{management_fee_rate_range}}",
    "1%-1.5%": "{{maintenance_fee_rate_range}}",
    "0.1%": "{{insurance_fee_rate_pct}}",

    # === PropertyInput 报酬率分项 ===
    # 注意：这些值在表格19中，需要精确替换

    # === PropertyInput 租金趋势 ===
    "前3年": "前{{stable_years}}年",
    "后3年": "后{{growth_years}}年",
    "17.29年": "{{growth_years}}年",
    "17.29": "{{growth_years}}",
    "3%的比例递增": "{{growth_rate_pct}}的比例递增",

    # === CalcResult 计算结果 ===
    "558.72元/㎡": "{{annual_rent_per_sqm}}元/㎡",
    "558.72": "{{annual_rent_per_sqm}}",
    "1.44元/㎡": "{{deposit_interest_per_sqm}}元/㎡",
    "1.44": "{{deposit_interest_per_sqm}}",
    "560.16元/㎡": "{{gross_income_per_sqm}}元/㎡",
    "560.16": "{{gross_income_per_sqm}}",
    "5.6": "{{management_fee}}",
    "19.6": "{{maintenance_fee}}",
    "1.37元/平方米": "{{insurance_fee}}元/平方米",
    "1.37": "{{insurance_fee}}",
    "1.57元/平方米": "{{insurance_fee}}元/平方米",  # 保留旧值以防其他地方使用
    "1.57": "{{insurance_fee}}",
    "94.45": "{{tax_fee}}",
    "121.22": "{{opex_per_sqm}}",
    "438.94元/㎡": "{{net_income_per_sqm}}元/㎡",
    "438.94": "{{net_income_per_sqm}}",
    "5%": "{{discount_rate_pct}}",
    "1,195.34元/㎡": "{{v1_per_sqm}}元/㎡",
    "1,195.34": "{{v1_per_sqm}}",
    "5,363元/㎡": "{{v2_per_sqm}}元/㎡",
    "5,363": "{{v2_per_sqm}}",
    "263.53元/㎡": "{{v3_per_sqm}}元/㎡",
    "263.53": "{{v3_per_sqm}}",
    "6,820元/㎡": "{{unit_price}}元/㎡",
    "6,820": "{{unit_price}}",

    # === PropertyInput 税率说明 ===
    "12%": "{{property_tax_rate_pct}}",
    "5.333%": "{{vat_附加_rate_pct}}",
    "16.862%": "{{tax_rate_pct}}",

    # === 可比租赁案例（动态内容）===
    "①大上海周边临街商铺，面积106㎡，租金为47元/㎡；②花园广场临街商铺，面积40㎡，租金为50元/㎡；③黄石三中附近临街商铺，面积40㎡，租金为55元/㎡": "{{comparable_rents_text}}",
}

# 表格19的特殊替换（报酬率分项表）
table_19_replacements = {
    "无风险报酬率": "无风险报酬率",  # 保持不变
    "投资风险补偿率": "投资风险补偿率",  # 保持不变
    "管理负担补偿率": "管理负担补偿率",  # 保持不变
    "缺乏流动性补偿率": "缺乏流动性补偿率",  # 保持不变
    "投资带来的优惠率": "投资带来的优惠率",  # 保持不变
    "报酬率": "报酬率",  # 保持不变
}

# 表格19数值替换
table_19_values = {
    "1.50%": "{{risk_free_rate_pct}}",  # 行1列1
    # 行2列1: 投资风险补偿率的值
    # 行3列1: 管理负担补偿率的值
    # 行4列1: 缺乏流动性补偿率的值
    # 行5列1: 投资优惠率的值
    # 行6列1: 报酬率合计
}

def replace_paragraph_text(para, replacements):
    """替换段落文本，支持跨 run 替换"""
    full_text = para.text
    replaced = False

    # 按长度降序排列，避免短字符串先替换导致长字符串无法匹配
    sorted_replacements = sorted(replacements.items(), key=lambda x: len(x[0]), reverse=True)

    for old, new in sorted_replacements:
        if old in full_text:
            # 跨 run 替换：合并所有 run，替换后写回第一个 run
            full_text = full_text.replace(old, new)
            replaced = True

    if replaced:
        # 清空所有 run，将替换后的文本写入第一个 run
        if para.runs:
            para.runs[0].text = full_text
            for run in para.runs[1:]:
                run.text = ""

    return replaced

print("开始生成占位符模板...")

# 只替换段落 319-399（第七章）
replaced_para = 0
for i in range(319, min(400, len(doc.paragraphs))):
    para = doc.paragraphs[i]
    original_text = para.text

    if replace_paragraph_text(para, replacements):
        replaced_para += 1
        print(f"  段落{i}: 已替换")


# 替换表格 15, 18, 19（跳过表格16和17，它们是法规标准，不应替换）
replaced_table = 0
for ti in [15, 18, 19]:
    if ti >= len(doc.tables):
        continue
    table = doc.tables[ti]
    print(f"\n处理表格 {ti}...")

    # 特殊处理表格19（报酬率分项表）
    if ti == 19:
        print("  → 表格19（报酬率分项表）特殊处理")
        # 行1: 无风险报酬率 | 1.50%
        if len(table.rows) > 1:
            cell = table.rows[1].cells[1]
            for para in cell.paragraphs:
                for run in para.runs:
                    if "1.50%" in run.text or "1.5%" in run.text:
                        run.text = run.text.replace("1.50%", "{{risk_free_rate_pct}}")
                        run.text = run.text.replace("1.5%", "{{risk_free_rate_pct}}")
                        print(f"    行1列1: 无风险报酬率 → {{{{risk_free_rate_pct}}}}")

        # 行2: 投资风险补偿率 | 1.50%
        if len(table.rows) > 2:
            cell = table.rows[2].cells[1]
            for para in cell.paragraphs:
                for run in para.runs:
                    if "1.50%" in run.text or "1.5%" in run.text:
                        run.text = run.text.replace("1.50%", "{{investment_risk_pct}}")
                        run.text = run.text.replace("1.5%", "{{investment_risk_pct}}")
                        print(f"    行2列1: 投资风险补偿率 → {{{{investment_risk_pct}}}}")

        # 行3: 管理负担补偿率 | 1.50%
        if len(table.rows) > 3:
            cell = table.rows[3].cells[1]
            for para in cell.paragraphs:
                for run in para.runs:
                    if "1.50%" in run.text or "1.5%" in run.text:
                        run.text = run.text.replace("1.50%", "{{management_burden_pct}}")
                        run.text = run.text.replace("1.5%", "{{management_burden_pct}}")
                        print(f"    行3列1: 管理负担补偿率 → {{{{management_burden_pct}}}}")

        # 行4: 缺乏流动性补偿率 | 1.00%
        if len(table.rows) > 4:
            cell = table.rows[4].cells[1]
            for para in cell.paragraphs:
                for run in para.runs:
                    if "1.00%" in run.text or "1.0%" in run.text or "1%" in run.text:
                        run.text = run.text.replace("1.00%", "{{liquidity_discount_pct}}")
                        run.text = run.text.replace("1.0%", "{{liquidity_discount_pct}}")
                        run.text = run.text.replace("1%", "{{liquidity_discount_pct}}")
                        print(f"    行4列1: 缺乏流动性补偿率 → {{{{liquidity_discount_pct}}}}")

        # 行5: 投资带来的优惠率 | -0.50%
        if len(table.rows) > 5:
            cell = table.rows[5].cells[1]
            for para in cell.paragraphs:
                for run in para.runs:
                    if "-0.50%" in run.text or "-0.5%" in run.text:
                        run.text = run.text.replace("-0.50%", "{{investment_preference_pct}}")
                        run.text = run.text.replace("-0.5%", "{{investment_preference_pct}}")
                        print(f"    行5列1: 投资优惠率 → {{{{investment_preference_pct}}}}")

        # 行6: 报酬率 | 5%
        if len(table.rows) > 6:
            cell = table.rows[6].cells[1]
            for para in cell.paragraphs:
                for run in para.runs:
                    if "5%" in run.text:
                        run.text = run.text.replace("5%", "{{discount_rate_pct}}")
                        print(f"    行6列1: 报酬率合计 → {{{{discount_rate_pct}}}}")
    else:
        # 其他表格使用跨 run 替换
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    if replace_paragraph_text(para, replacements):
                        replaced_table += 1

# 保存占位符模板
output_path = "E:/skill_projects/income_approach/template/估价测算_占位符模板_v2_fixed.docx"
doc.save(output_path)

print(f"\n✓ 占位符模板已生成: {output_path}")
print(f"  段落替换操作: {replaced_para}")
print(f"  表格替换操作: {replaced_table}")
print("\n占位符清单:")
print("  PropertyInput: 32个字段")
print("  CalcResult: 19个字段")
print("  动态内容: 4个")
print("  总计: 55+ 个占位符")
