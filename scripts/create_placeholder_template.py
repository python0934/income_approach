# -*- coding: utf-8 -*-
"""
一次性脚本：从原始模板生成占位符模板
将第28-34页（七、估价测算过程）的数据字段替换为占位符
"""
from docx import Document
import os

# 读取原始模板
template_path = "E:/skill_projects/income_approach/template/黄石西塞山区3套商铺.docx"
doc = Document(template_path)

# 定义替换规则（原始值 → 占位符）
# 注意：替换顺序很重要，先替换长字符串，避免部分匹配
replacements = [
    ("西塞山湖滨东路38-C1-C2-10号", "{{address}}"),
    ("2046年07月24日", "{{land_expire_date}}"),
    ("20.29年", "{{income_period}}年"),
    ("20.25年", "{{land_remaining}}年"),
    ("17.29年", "{{growth_years}}年"),
    ("1,195.34", "{{v1_per_sqm}}"),
    ("5,363", "{{v2_per_sqm}}"),
    ("263.53", "{{v3_per_sqm}}"),
    ("6,820", "{{unit_price}}"),
    ("558.72", "{{annual_rent_per_sqm}}"),
    ("560.16", "{{gross_income_per_sqm}}"),
    ("121.22", "{{opex_per_sqm}}"),
    ("438.94", "{{net_income_per_sqm}}"),
    ("1,960", "{{replacement_cost}}"),
    ("1960", "{{replacement_cost}}"),
    ("94.45", "{{tax_fee}}"),
    ("19.6", "{{maintenance_fee}}"),
    ("68.14", "{{building_area}}"),
    ("42年", "{{building_remaining}}年"),
    ("60年", "{{lifespan}}年"),
    ("5.6", "{{management_fee}}"),
    ("1.57", "{{insurance_fee}}"),
    ("1.44", "{{deposit_interest_per_sqm}}"),
    ("2个月", "{{deposit_months}}个月"),
    ("钢混结构", "{{structure}}"),
    ("100%", "{{effective_lease_rate_pct}}"),
    ("80%", "{{renewal_rate_pct}}"),
    ("48", "{{monthly_rent_per_sqm}}"),
    ("3%", "{{vacancy_rate_pct}}"),  # 注意：可能与增长率冲突
    ("1.5%", "{{deposit_rate_pct}}"),
    ("5%", "{{discount_rate_pct}}"),
]

print(f"读取模板: {template_path}")
print(f"总段落数: {len(doc.paragraphs)}")
print(f"总表格数: {len(doc.tables)}")

# 只替换段落 319-399（第七章）
replaced_count = 0
for i in range(319, min(400, len(doc.paragraphs))):
    para = doc.paragraphs[i]
    original_text = para.text
    for old, new in replacements:
        if old in para.text:
            # 逐个 run 替换，保持格式
            for run in para.runs:
                if old in run.text:
                    run.text = run.text.replace(old, new)
                    replaced_count += 1

print(f"段落替换完成，共替换 {replaced_count} 处")

# 替换表格 15-19
table_replaced = 0
for ti in range(15, min(20, len(doc.tables))):
    table = doc.tables[ti]
    for row in table.rows:
        for cell in row.cells:
            for para in cell.paragraphs:
                for old, new in replacements:
                    if old in para.text:
                        for run in para.runs:
                            if old in run.text:
                                run.text = run.text.replace(old, new)
                                table_replaced += 1

print(f"表格替换完成，共替换 {table_replaced} 处")

# 保存占位符模板
output_path = "E:/skill_projects/income_approach/template/估价测算_占位符模板.docx"
doc.save(output_path)
print(f"\n✓ 占位符模板已生成: {output_path}")
print(f"  总替换次数: {replaced_count + table_replaced}")
