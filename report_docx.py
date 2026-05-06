# -*- coding: utf-8 -*-
"""基于占位符模板生成 Word 报告"""
from docx import Document
from calculator import PropertyInput, CalcResult
from config import REPORT_TEMPLATE_DOCX, REPORT_OUTPUT_DIR
import os


def _format_pct(v: float) -> str:
    """格式化百分比，去末尾0（如 0.03 → "3%"）"""
    s = f"{v*100:.3f}".rstrip("0").rstrip(".")
    return s + "%"


def _format_r2(v: float) -> str:
    """保留2位小数，去末尾0"""
    return f"{v:.2f}".rstrip("0").rstrip(".")


def _format_date(d) -> str:
    """格式化日期为中文（2026-04-29 → 2026年04月29日）"""
    return d.strftime("%Y年%m月%d日")


def _build_comparable_rents_text(comparables: list) -> str:
    """生成可比租赁案例文本"""
    if not comparables:
        return ""
    nums = "①②③④⑤⑥⑦⑧⑨⑩"
    parts = []
    for i, c in enumerate(comparables):
        parts.append(f"{nums[i]}{c['desc']}，租金为{_format_r2(c['rent'])}元/㎡；")
    return "".join(parts)


def generate_docx_report(p: PropertyInput, r: CalcResult, filename: str) -> str:
    """基于占位符模板生成 Word 报告。

    Args:
        p: PropertyInput 数据
        r: CalcResult 计算结果
        filename: 输出文件名（如 "报告_20260506.docx"）

    Returns:
        生成的文件路径
    """
    # 读取占位符模板
    template_path = os.path.join(
        os.path.dirname(REPORT_TEMPLATE_DOCX),
        "估价测算_占位符模板.docx"
    )

    if not os.path.exists(template_path):
        raise FileNotFoundError(
            f"占位符模板不存在: {template_path}\n"
            f"请先运行: PYTHONUTF8=1 python scripts/create_placeholder_template.py"
        )

    doc = Document(template_path)

    # 构建替换字典
    replacements = {
        # PropertyInput 字段
        "{{address}}": p.address,
        "{{building_area}}": _format_r2(p.building_area),
        "{{monthly_rent_per_sqm}}": _format_r2(p.monthly_rent_per_sqm),
        "{{vacancy_rate_pct}}": _format_pct(p.vacancy_rate),
        "{{deposit_rate_pct}}": _format_pct(p.deposit_rate),
        "{{deposit_months}}": str(p.deposit_months),
        "{{effective_lease_rate_pct}}": _format_pct(p.effective_lease_rate),
        "{{replacement_cost}}": _format_r2(p.replacement_cost),
        "{{renewal_rate_pct}}": _format_pct(p.renewal_rate),
        "{{structure}}": p.structure,
        "{{lifespan}}": str(p.lifespan),
        "{{land_expire_date}}": _format_date(p.land_expire_date),
        "{{valuation_date}}": _format_date(p.valuation_date),

        # CalcResult 字段
        "{{annual_rent_per_sqm}}": _format_r2(r.annual_rent_per_sqm),
        "{{deposit_interest_per_sqm}}": _format_r2(r.deposit_interest_per_sqm),
        "{{gross_income_per_sqm}}": _format_r2(r.gross_income_per_sqm),
        "{{management_fee}}": _format_r2(r.management_fee),
        "{{maintenance_fee}}": _format_r2(r.maintenance_fee),
        "{{insurance_fee}}": _format_r2(r.insurance_fee),
        "{{tax_fee}}": _format_r2(r.tax_fee),
        "{{opex_per_sqm}}": _format_r2(r.opex_per_sqm),
        "{{net_income_per_sqm}}": _format_r2(r.net_income_per_sqm),
        "{{discount_rate_pct}}": _format_pct(r.discount_rate),
        "{{v1_per_sqm}}": _format_r2(r.v1_per_sqm),
        "{{v2_per_sqm}}": str(int(r.v2_per_sqm)),
        "{{v3_per_sqm}}": _format_r2(r.v3_per_sqm),
        "{{unit_price}}": str(r.unit_price),
        "{{income_period}}": _format_r2(r.income_period),
        "{{land_remaining}}": _format_r2(r.land_remaining),
        "{{building_remaining}}": str(r.building_remaining),

        # 动态内容
        "{{comparable_rents_text}}": _build_comparable_rents_text(p.comparable_rents),
        "{{stable_years}}": str(p.stable_years),
        "{{growth_years}}": _format_r2(r.income_period - p.stable_years),
        "{{growth_rate_pct}}": _format_pct(p.growth_rate),
    }

    # 遍历所有段落，替换占位符
    replaced_para_count = 0
    for para in doc.paragraphs:
        for key, value in replacements.items():
            if key in para.text:
                # 逐个 run 替换，保持格式
                for run in para.runs:
                    if key in run.text:
                        run.text = run.text.replace(key, value)
                        replaced_para_count += 1

    # 遍历所有表格，替换占位符
    replaced_table_count = 0
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    for key, value in replacements.items():
                        if key in para.text:
                            for run in para.runs:
                                if key in run.text:
                                    run.text = run.text.replace(key, value)
                                    replaced_table_count += 1

    # 保存
    os.makedirs(REPORT_OUTPUT_DIR, exist_ok=True)
    path = os.path.join(REPORT_OUTPUT_DIR, filename)
    doc.save(path)

    print(f"\n✓ Word 报告已生成: {path}")
    print(f"  段落替换次数: {replaced_para_count}")
    print(f"  表格替换次数: {replaced_table_count}")

    return path
