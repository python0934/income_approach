# -*- coding: utf-8 -*-
"""基于占位符模板生成 Word 报告"""
from docx import Document
from calculator import PropertyInput, CalcResult
from config import REPORT_TEMPLATE_DOCX, REPORT_OUTPUT_DIR
import os
import re

WML_NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'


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


def _trim_to_income_section(doc):
    """删除收益法测算过程章节以外的所有内容，保留章节背景图。"""
    from lxml import etree

    body = doc.element.body

    # 1. 查找章节边界（跳过目录区，从正文区查找）
    start_idx = None
    end_idx = None

    for i, para in enumerate(doc.paragraphs):
        text = para.text.strip()
        is_toc_entry = bool(re.search(r'\t\d+$', text))

        if start_idx is None and ('估价测算过程' in text or '收益法测算' in text) and not is_toc_entry:
            start_idx = i
        elif start_idx is not None:
            if not is_toc_entry and (re.match(r'^[八八九][、.．)\s]', text) or text.startswith('第八')):
                end_idx = i
                break

    if start_idx is None:
        print("  ⚠ 未找到估价测算过程章节，保留全部内容")
        return

    if end_idx is None:
        end_idx = len(doc.paragraphs)

    print(f"  截取章节范围: 段落{start_idx}-{end_idx-1}")

    # 2. 找到定义章节所在 Section 的 sectPr。
    #    Word 中每个 section 的属性存储在最后一个段落的 w:pPr/w:sectPr 中，
    #    或（最后一个 section）存储在 body 末尾的 w:sectPr 中。
    #    我们需要找到 end_idx 之后（或 body 末尾）最近的一个 sectPr。
    target_sectpr = None
    para_idx = 0
    # 先尝试：找 end_idx 之后第一个内含 sectPr 的段落
    for child in body:
        if child.tag == f'{{{WML_NS}}}p':
            if para_idx >= end_idx:
                pPr = child.find(f'{{{WML_NS}}}pPr')
                if pPr is not None:
                    sp = pPr.find(f'{{{WML_NS}}}sectPr')
                    if sp is not None:
                        target_sectpr = sp
                        break
            para_idx += 1

    # 如果没找到（即章节在最后一个 section），用 body 末尾的 sectPr
    if target_sectpr is None:
        target_sectpr = body.find(f'{{{WML_NS}}}sectPr')

    # 3. 遍历 body 子元素，删除范围外的元素
    para_idx = 0
    in_section = False
    to_remove = []

    for child in list(body):
        tag = child.tag
        if tag == f'{{{WML_NS}}}p':
            if para_idx == start_idx:
                in_section = True
            elif para_idx == end_idx:
                in_section = False
            para_idx += 1

        if not in_section:
            to_remove.append(child)

    for elem in to_remove:
        body.remove(elem)

    # 4. 替换最终的 sectPr，使用章节所在 Section 的页面属性
    final_sectpr = body.find(f'{{{WML_NS}}}sectPr')
    if final_sectpr is not None:
        body.remove(final_sectpr)

    if target_sectpr is not None:
        body.append(etree.fromstring(etree.tostring(target_sectpr)))
    else:
        # fallback：创建一个基本的 sectPr
        body.append(etree.fromstring(f'<w:sectPr xmlns:w="{WML_NS}"/>'))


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
    template_path = REPORT_TEMPLATE_DOCX

    if not os.path.exists(template_path):
        raise FileNotFoundError(
            f"占位符模板不存在: {template_path}\n"
            f"请先运行: PYTHONUTF8=1 python scripts/create_placeholder_template.py"
        )

    doc = Document(template_path)

    # 只保留收益法测算过程章节
    _trim_to_income_section(doc)

    # 构建替换字典（完整版：55+ 个占位符）
    replacements = {
        # === PropertyInput 基础字段 ===
        "{{address}}": p.address,
        "{{city}}": p.city,
        "{{district}}": p.district,
        "{{building_area}}": _format_r2(p.building_area),
        "{{structure}}": p.structure,
        "{{lifespan}}": str(p.lifespan),
        "{{build_year}}": str(p.build_year),
        "{{land_expire_date}}": _format_date(p.land_expire_date),
        "{{valuation_date}}": _format_date(p.valuation_date),

        # === PropertyInput 产权和用途 ===
        "{{owner_type}}": p.owner_type,
        "{{usage}}": p.usage,
        "{{location}}": p.location,

        # === PropertyInput 租金相关 ===
        "{{monthly_rent_per_sqm}}": _format_r2(p.monthly_rent_per_sqm),
        "{{vacancy_rate_pct}}": _format_pct(p.vacancy_rate),
        "{{deposit_rate_pct}}": _format_pct(p.deposit_rate),
        "{{deposit_months}}": str(p.deposit_months),
        "{{effective_lease_rate_pct}}": _format_pct(p.effective_lease_rate),

        # === PropertyInput 重置成本和成新率 ===
        "{{replacement_cost}}": _format_r2(p.replacement_cost),
        "{{renewal_rate_pct}}": _format_pct(p.renewal_rate),

        # === PropertyInput 费率 ===
        "{{management_fee_rate_pct}}": _format_pct(p.management_fee_rate) if p.management_fee_rate else "1%",
        "{{maintenance_fee_rate_pct}}": _format_pct(p.maintenance_fee_rate) if p.maintenance_fee_rate else "1%",
        "{{insurance_fee_rate_pct}}": _format_pct(p.insurance_fee_rate) if p.insurance_fee_rate else "0.1%",
        "{{management_fee_rate_range}}": "1%—2%",  # 静态说明文字
        "{{maintenance_fee_rate_range}}": "1%-1.5%",  # 静态说明文字

        # === PropertyInput 报酬率分项 ===
        "{{risk_free_rate_pct}}": _format_pct(p.risk_free_rate),
        "{{investment_risk_pct}}": _format_pct(p.investment_risk),
        "{{management_burden_pct}}": _format_pct(p.management_burden),
        "{{liquidity_discount_pct}}": _format_pct(p.liquidity_discount),
        "{{investment_preference_pct}}": _format_pct(p.investment_preference),

        # === PropertyInput 租金趋势 ===
        "{{stable_years}}": str(p.stable_years),
        "{{growth_rate_pct}}": _format_pct(p.growth_rate),

        # === PropertyInput 税率 ===
        "{{tax_rate_pct}}": _format_pct(p.tax_rate),
        "{{property_tax_rate_pct}}": "4%" if (p.owner_type == "个人" and "住宅" in p.usage) else "12%",
        "{{vat_附加_rate_pct}}": "5.333%",  # 增值税及附加（简化，实际应根据纳税人类型计算）

        # === CalcResult 字段 ===
        "{{land_remaining}}": _format_r2(r.land_remaining),
        "{{building_remaining}}": str(r.building_remaining),
        "{{income_period}}": _format_r2(r.income_period),
        "{{rentable_area}}": _format_r2(r.rentable_area),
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
        "{{total_price}}": f"{r.total_price:,.0f}",

        # === 动态内容 ===
        "{{comparable_rents_text}}": _build_comparable_rents_text(p.comparable_rents),
        "{{growth_years}}": _format_r2(r.income_period - p.stable_years),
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

    # 如果文件被锁定，尝试生成新文件名
    try:
        doc.save(path)
    except PermissionError:
        # 添加时间戳避免冲突
        from datetime import datetime
        timestamp = datetime.now().strftime("%H%M%S")
        base, ext = os.path.splitext(filename)
        new_filename = f"{base}_{timestamp}{ext}"
        path = os.path.join(REPORT_OUTPUT_DIR, new_filename)
        doc.save(path)
        print(f"\n⚠ 原文件被占用，已生成新文件")

    print(f"\n✓ Word 报告已生成: {path}")
    print(f"  段落替换次数: {replaced_para_count}")
    print(f"  表格替换次数: {replaced_table_count}")

    return path
