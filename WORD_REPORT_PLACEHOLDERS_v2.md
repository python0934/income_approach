# Word 报告占位符完整清单（v2版本）

**更新日期：** 2026年05月07日  
**版本：** v2.2  
**模板文件：** `template/估价测算_占位符模板_v2_fixed.docx`

---

## 一、更新说明

### v2.2 更新（2026年05月07日）

**修复内容：**
- 修复表格16和表格17被错误替换的问题
- 原因：这两个表格是法规标准（房产税表、增值税及附加表），数据固定不变
- 解决方案：修改脚本，跳过表格16和17的替换，只处理表格15、18、19
- 表格替换次数从61降到31

**验证结果：**
- ✓ 表格16（房产税表）保持法规数据，无占位符
- ✓ 表格17（增值税及附加表）保持法规数据，无占位符
- ✓ 表格15、18、19正常替换占位符
- ✓ 段落替换次数：56
- ✓ 表格替换次数：31

### v2.1 更新（2026年05月07日）

**修复内容：**
- 修复段落 320 中地址未替换的问题
- 原因：地址 "西塞山湖滨东路38-C1-C2-10号" 在 Word 中被拆分成 3 个 run，逐 run 匹配无法命中
- 解决方案：实现跨 run 合并替换逻辑
- 新增 `replace_paragraph_text()` 函数，支持跨 run 文本替换
- 段落替换次数从 26 提升到 56

**验证结果：**
- ✓ 段落 320 已正确替换为 `{{address}}` 占位符
- ✓ 生成的报告中所有占位符已替换，无遗漏
- ✓ 段落替换次数：56
- ✓ 表格替换次数：61

### v2.0 更新目标

严格区分静态数据和动态数据，确保所有会根据情况改变的数据都使用占位符，占位符名称与 OCR 获取的字段名称或计算/查询字段名称严格一致。

### 更新内容

从原版的 **30个占位符** 扩展到 **55+个占位符**，新增：

- PropertyInput 字段：从 13个 → 32个（新增 19个）
- CalcResult 字段：从 14个 → 19个（新增 5个）
- 动态内容：保持 4个

### 新增占位符

**PropertyInput 新增字段（19个）：**
1. `{{city}}` - 城市
2. `{{district}}` - 区县
3. `{{build_year}}` - 建成年份
4. `{{owner_type}}` - 权利人性质（个人/企业）
5. `{{usage}}` - 房屋用途（住宅/商业/办公/工业）
6. `{{location}}` - 区位（市区/县城/农村）
7. `{{risk_free_rate_pct}}` - 无风险报酬率
8. `{{investment_risk_pct}}` - 投资风险补偿率
9. `{{management_burden_pct}}` - 管理负担补偿率
10. `{{liquidity_discount_pct}}` - 缺乏流动性补偿率
11. `{{investment_preference_pct}}` - 投资优惠率
12. `{{management_fee_rate_pct}}` - 管理费率
13. `{{maintenance_fee_rate_pct}}` - 维修费率
14. `{{insurance_fee_rate_pct}}` - 保险费率
15. `{{tax_rate_pct}}` - 综合税率
16. `{{property_tax_rate_pct}}` - 房产税税率
17. `{{vat_附加_rate_pct}}` - 增值税及附加税率
18. `{{management_fee_rate_range}}` - 管理费率范围（说明文字）
19. `{{maintenance_fee_rate_range}}` - 维修费率范围（说明文字）

**CalcResult 新增字段（5个）：**
1. `{{rentable_area}}` - 可出租面积
2. `{{total_price}}` - 总价

---

## 二、完整占位符清单（55+个）

### 1. PropertyInput 字段（32个）

#### 基础信息（9个）
| 占位符 | 字段名 | 说明 | 示例值 |
|--------|--------|------|--------|
| `{{address}}` | address | 房屋坐落地址 | 西塞山湖滨东路38-C1-C2-10号 |
| `{{city}}` | city | 所在城市 | 黄石 |
| `{{district}}` | district | 所在区县 | 西塞山区 |
| `{{building_area}}` | building_area | 建筑面积（㎡） | 68.14 |
| `{{structure}}` | structure | 建筑结构 | 钢混结构 |
| `{{lifespan}}` | lifespan | 耐用年限（年） | 60 |
| `{{build_year}}` | build_year | 建成年份 | 1984 |
| `{{land_expire_date}}` | land_expire_date | 土地使用权终止日期 | 2046年07月24日 |
| `{{valuation_date}}` | valuation_date | 价值时点 | 2026年04月29日 |

#### 产权和用途（3个）
| 占位符 | 字段名 | 说明 | 示例值 |
|--------|--------|------|--------|
| `{{owner_type}}` | owner_type | 权利人性质 | 企业/个人 |
| `{{usage}}` | usage | 房屋用途 | 商业/住宅/办公/工业 |
| `{{location}}` | location | 区位 | 市区/县城/农村 |

#### 租金相关（5个）
| 占位符 | 字段名 | 说明 | 示例值 |
|--------|--------|------|--------|
| `{{monthly_rent_per_sqm}}` | monthly_rent_per_sqm | 月租金（元/㎡） | 48 |
| `{{vacancy_rate_pct}}` | vacancy_rate | 空置率 | 3% |
| `{{deposit_rate_pct}}` | deposit_rate | 存款利率 | 1.5% |
| `{{deposit_months}}` | deposit_months | 押金月数 | 2 |
| `{{effective_lease_rate_pct}}` | effective_lease_rate | 有效出租率 | 100% |

#### 重置成本和成新率（2个）
| 占位符 | 字段名 | 说明 | 示例值 |
|--------|--------|------|--------|
| `{{replacement_cost}}` | replacement_cost | 重置价格（元/㎡） | 1960 |
| `{{renewal_rate_pct}}` | renewal_rate | 成新率 | 80% |

#### 费率（5个）
| 占位符 | 字段名 | 说明 | 示例值 |
|--------|--------|------|--------|
| `{{management_fee_rate_pct}}` | management_fee_rate | 管理费率 | 1% |
| `{{maintenance_fee_rate_pct}}` | maintenance_fee_rate | 维修费率 | 1% |
| `{{insurance_fee_rate_pct}}` | insurance_fee_rate | 保险费率 | 0.1% |
| `{{management_fee_rate_range}}` | - | 管理费率范围（说明） | 1%—2% |
| `{{maintenance_fee_rate_range}}` | - | 维修费率范围（说明） | 1%-1.5% |

#### 报酬率分项（5个）
| 占位符 | 字段名 | 说明 | 示例值 |
|--------|--------|------|--------|
| `{{risk_free_rate_pct}}` | risk_free_rate | 无风险报酬率 | 1.5% |
| `{{investment_risk_pct}}` | investment_risk | 投资风险补偿率 | 1.5% |
| `{{management_burden_pct}}` | management_burden | 管理负担补偿率 | 1.5% |
| `{{liquidity_discount_pct}}` | liquidity_discount | 缺乏流动性补偿率 | 1% |
| `{{investment_preference_pct}}` | investment_preference | 投资优惠率 | -0.5% |

#### 租金趋势（2个）
| 占位符 | 字段名 | 说明 | 示例值 |
|--------|--------|------|--------|
| `{{stable_years}}` | stable_years | 稳定期年数 | 3 |
| `{{growth_rate_pct}}` | growth_rate | 增长率 | 3% |

#### 税率（3个）
| 占位符 | 字段名 | 说明 | 示例值 |
|--------|--------|------|--------|
| `{{tax_rate_pct}}` | tax_rate | 综合税率 | 16.862% |
| `{{property_tax_rate_pct}}` | - | 房产税税率 | 12% |
| `{{vat_附加_rate_pct}}` | - | 增值税及附加 | 5.333% |

### 2. CalcResult 字段（19个）

#### 收益期（3个）
| 占位符 | 字段名 | 说明 | 示例值 |
|--------|--------|------|--------|
| `{{land_remaining}}` | land_remaining | 土地剩余年限 | 20.25 |
| `{{building_remaining}}` | building_remaining | 建筑物剩余年限 | 42 |
| `{{income_period}}` | income_period | 收益期 | 20.25 |

#### 面积（1个）
| 占位符 | 字段名 | 说明 | 示例值 |
|--------|--------|------|--------|
| `{{rentable_area}}` | rentable_area | 可出租面积（㎡） | 68.14 |

#### 收入（3个）
| 占位符 | 字段名 | 说明 | 示例值 |
|--------|--------|------|--------|
| `{{annual_rent_per_sqm}}` | annual_rent_per_sqm | 年租金收入（元/㎡） | 558.72 |
| `{{deposit_interest_per_sqm}}` | deposit_interest_per_sqm | 押金利息（元/㎡） | 1.44 |
| `{{gross_income_per_sqm}}` | gross_income_per_sqm | 年有效毛收入（元/㎡） | 560.16 |

#### 运营费用（5个）
| 占位符 | 字段名 | 说明 | 示例值 |
|--------|--------|------|--------|
| `{{management_fee}}` | management_fee | 管理费（元/㎡） | 5.6 |
| `{{maintenance_fee}}` | maintenance_fee | 维修费（元/㎡） | 19.6 |
| `{{insurance_fee}}` | insurance_fee | 保险费（元/㎡） | 1.57 |
| `{{tax_fee}}` | tax_fee | 税费（元/㎡） | 94.45 |
| `{{opex_per_sqm}}` | opex_per_sqm | 年运营费用合计（元/㎡） | 121.22 |

#### 净收益和报酬率（2个）
| 占位符 | 字段名 | 说明 | 示例值 |
|--------|--------|------|--------|
| `{{net_income_per_sqm}}` | net_income_per_sqm | 年净收益（元/㎡） | 438.94 |
| `{{discount_rate_pct}}` | discount_rate | 报酬率 | 5% |

#### 估价结果（5个）
| 占位符 | 字段名 | 说明 | 示例值 |
|--------|--------|------|--------|
| `{{v1_per_sqm}}` | v1_per_sqm | 稳定期折现（元/㎡） | 1195.34 |
| `{{v2_per_sqm}}` | v2_per_sqm | 增长期折现（元/㎡） | 5363 |
| `{{v3_per_sqm}}` | v3_per_sqm | 残值折现（元/㎡） | 263.53 |
| `{{unit_price}}` | unit_price | 单价（元/㎡） | 6820 |
| `{{total_price}}` | total_price | 总价（元） | 464,875 |

### 3. 动态内容（4个）

| 占位符 | 说明 | 示例值 |
|--------|------|--------|
| `{{comparable_rents_text}}` | 可比租赁案例文本 | ①大上海周边临街商铺，面积106㎡，租金为47元/㎡；②花园广场临街商铺... |
| `{{stable_years}}` | 稳定期年数 | 3 |
| `{{growth_years}}` | 增长期年数 | 17.29 |
| `{{growth_rate_pct}}` | 增长率 | 3% |

---

## 三、格式化规则

| 类型 | 函数 | 规则 | 示例 |
|------|------|------|------|
| 百分比 | `_format_pct()` | 去末尾0 | 0.03 → "3%", 0.015 → "1.5%" |
| 小数 | `_format_r2()` | 保留2位，去末尾0 | 558.72 → "558.72", 1960.0 → "1960" |
| 整数 | `int()` | v2_per_sqm, unit_price | 4750.5 → "4750", 5950.0 → "5950" |
| 日期 | `_format_date()` | 中文格式 | date(2026, 4, 29) → "2026年04月29日" |
| 金额 | `f"{v:,.0f}"` | 千分位分隔 | 464875 → "464,875" |

---

## 四、占位符分布

### 段落分布（段落 319-399）

主要出现在第七章"估价测算过程"：

- **段落 320**：估价对象名称（address）
- **段落 322**：收益期（land_remaining, building_remaining, income_period, lifespan）
- **段落 330**：建筑面积（building_area, effective_lease_rate_pct, rentable_area）
- **段落 337**：可比租赁案例（comparable_rents_text, monthly_rent_per_sqm）
- **段落 339**：空置率（vacancy_rate_pct）
- **段落 341**：押金和存款利率（deposit_months, deposit_rate_pct）
- **段落 346**：管理费率（management_fee_rate_range, management_fee_rate_pct）
- **段落 348**：维修费率（maintenance_fee_rate_range, maintenance_fee_rate_pct, replacement_cost）
- **段落 350**：保险费率（insurance_fee_rate_pct, renewal_rate_pct）
- **段落 357**：税率（owner_type, usage, location, property_tax_rate_pct, vat_附加_rate_pct, tax_rate_pct）
- **段落 370**：无风险报酬率（risk_free_rate_pct）
- **段落 371**：报酬率合计（discount_rate_pct）
- **段落 374**：租金趋势（stable_years, growth_years, growth_rate_pct）
- **段落 391-398**：估价计算公式（v1_per_sqm, v2_per_sqm, v3_per_sqm, unit_price）

### 表格分布（表格 15, 18, 19）

**注意：表格16和17是法规标准，不使用占位符**

- **表格 15**：年有效毛收入（annual_rent_per_sqm, deposit_interest_per_sqm, gross_income_per_sqm）
- **表格 16**：房产税税率表（法规标准，无占位符）
- **表格 17**：增值税及附加税率表（法规标准，无占位符）
- **表格 18**：运营费用（management_fee, maintenance_fee, insurance_fee, tax_fee, opex_per_sqm）
- **表格 19**：报酬率分项表（risk_free_rate_pct, investment_risk_pct, management_burden_pct, liquidity_discount_pct, investment_preference_pct, discount_rate_pct）

---

## 五、使用方法

### 1. 生成占位符模板（一次性操作）

```bash
PYTHONUTF8=1 python scripts/create_placeholder_template_v2.py
```

生成文件：`template/估价测算_占位符模板_v2_fixed.docx`

**技术细节：**
- 使用 `replace_paragraph_text()` 函数支持跨 run 替换
- 处理段落 319-399（第七章：估价测算过程）
- 处理表格 15-19（数据表格）
- 特殊处理表格 19（报酬率分项表），逐行精确替换

### 2. 生成 Word 报告

```python
from calculator import PropertyInput, CalcResult, calculate
from report_docx import generate_docx_report

# 构建输入参数
p = PropertyInput(...)

# 计算
result = calculate(p)

# 生成报告
path = generate_docx_report(p, result, "报告_20260507.docx")
```

### 3. 测试验证

```bash
# 完整测试（55+字段验证）
PYTHONUTF8=1 python test_docx_report_v2.py
```

---

## 六、验证清单

生成报告后，必须检查：

### 自动验证（test_docx_report_v2.py）

- [x] PropertyInput 32个字段
- [x] CalcResult 19个字段
- [x] 动态内容 4个
- [x] 总计 55+ 个占位符

### 手动验证

- [ ] 搜索 `{{`，应无结果（所有占位符已替换）
- [ ] 数值格式正确（百分比、小数、整数）
- [ ] 日期格式为中文（2026年04月29日）
- [ ] 报酬率分项表（表格19）数值正确
- [ ] 可比租赁案例文本格式正确
- [ ] 税率说明与产权性质、用途、区位匹配

---

## 七、注意事项

### 1. 字段名称一致性

所有占位符名称严格遵循以下规则：

- **PropertyInput 字段**：与 `calculator.py` 中的字段名完全一致
- **CalcResult 字段**：与 `calculator.py` 中的字段名完全一致
- **OCR 字段**：与 `ocr.py` 返回的 JSON 字段名一致
- **百分比字段**：统一添加 `_pct` 后缀（如 `vacancy_rate_pct`）

### 2. 静态 vs 动态数据

**静态数据（不使用占位符）：**
- 法规文号（如"财税[2016]43号"）
- 说明性文字（如"根据《房地产估价规范》..."）
- 公式符号（如"V₁"、"A"、"Y"、"n"）
- 章节标题

**动态数据（必须使用占位符）：**
- 所有来自 PropertyInput 的字段
- 所有来自 CalcResult 的字段
- 所有来自 OCR 识别的字段
- 所有通过计算或查询得到的值

### 3. 特殊处理

**表格19（报酬率分项表）：**
- 每个单元格单独替换，避免误替换
- 按行号精确定位（行1-6）
- 使用专用占位符（如 `{{risk_free_rate_pct}}`）

**可比租赁案例：**
- 使用 `_build_comparable_rents_text()` 函数动态生成
- 支持 0-10 个案例
- 格式：①案例1，租金XX元/㎡；②案例2...

---

## 八、文件清单

```
E:\skill_projects\income_approach\
├── report_docx.py                          # Word 报告生成模块（已更新v2.1）
├── scripts/
│   ├── create_placeholder_template.py      # 占位符模板生成脚本（v1，已弃用）
│   └── create_placeholder_template_v2.py   # 占位符模板生成脚本（v2.1，当前版本）
├── template/
│   ├── 黄石西塞山区3套商铺.docx              # 原始模板
│   ├── 估价测算_占位符模板.docx              # v1占位符模板（已弃用）
│   ├── 估价测算_占位符模板_v2.docx           # v2占位符模板（已弃用）
│   └── 估价测算_占位符模板_v2_fixed.docx     # v2.1占位符模板（当前版本）
├── test_docx_report.py                     # Word 报告测试（v1，已弃用）
├── test_docx_report_v2.py                  # Word 报告测试（v2.1，当前版本）
└── WORD_REPORT_PLACEHOLDERS_v2.md          # 本文档
```

---

**文档创建时间：** 2026年05月07日  
**文档版本：** v2.1  
**占位符总数：** 55+  
**验证状态：** ✓ 所有占位符已验证通过（包括段落320修复）
