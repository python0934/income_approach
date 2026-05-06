# -*- coding: utf-8 -*-
import os
from datetime import date
from calculator import PropertyInput, CalcResult
from config import REPORT_OUTPUT_DIR

_NUMS = "①②③④⑤⑥⑦⑧⑨⑩"


def _pct(v: float) -> str:
    return f"{v*100:.2f}%"


def _pct_raw(v: float) -> str:
    """去掉末尾多余的0，如1.50%→1.5%"""
    s = f"{v*100:.3f}".rstrip("0").rstrip(".")
    return s + "%"


def _r2(v: float) -> str:
    """四舍五入到2位小数，去掉末尾多余的0"""
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return s


def _section_income(p: PropertyInput, r: CalcResult) -> list:
    lines = [
        f"## 2. 预测未来年净收益",
        f"",
        f"出租型房地产，应根据租赁合同和租赁市场资料计算净收益，且净收益应为有效毛收入减去由出租人负担的运营费用。",
        f"",
        f"有效毛收入应为潜在毛租金收入减去空置和收租损失，再加租赁保证金或押金的利息等各种其他收入，或为租金收入加其他收入。",
        f"",
        f"运营费用应包括房地产税、房屋保险费、物业服务费、管理费用、维修费、水电费等维持房地产正常使用或营业的必要支出。",
        f"",
        f"### （1）租约限制",
        f"",
        f"根据估价委托人提供的资料及介绍，结合估价人员实地查勘，至价值时点估价对象存在租约限制，但是租约期短，故本次评估不考虑租约限制。",
        f"",
        f"### （2）确定可出租面积",
        f"",
        f"根据估价委托人提供的产权资料，估价对象产权证登记建筑面积为{p.building_area}平方米，"
        f"注册房地产估价师经过实地查勘，其有效出租率为{_pct(p.effective_lease_rate)}，"
        f"确定有效出租面积为{r.rentable_area}平方米。",
        f"",
        f"### （3）确定估价对象房地产年净收益A",
        f"",
        f"房地产年净收益＝年有效毛收入－年运营费用",
        f"",
        f"#### ① 求取估价对象每平方建筑面积的年有效毛收入",
        f"",
        f"年有效毛收入＝年潜在毛租金收入×（1-空置率）×（1-租金损失率）+押金、保证金利息收入",
        f"",
        f"年潜在毛租金收入=月租金收入×1×12",
        f"",
        f"**a 估算月租金收入**",
        f"",
        f"根据我公司估价人员的市场调查及收集的相关资料与信息，了解估价对象周边同类{p.usage}物业近期月平均租金分别为",
    ]

    nums = "①②③④⑤⑥⑦⑧⑨⑩"
    if p.comparable_rents:
        parts = []
        for i, c in enumerate(p.comparable_rents):
            parts.append(f"{nums[i]}{c['desc']}，租金为{_r2(c['rent'])}元/㎡；")
        lines.append("".join(parts))
    lines += [
        f"结合估价对象自身的使用状况及估价经验，我们认为估价对象所处地段类似房地产的月平均正常客观租金取值{_r2(p.monthly_rent_per_sqm)}元/㎡较合理。",
        f"",
        f"**b 确定空置率和租金损失**",
        f"",
        f"根据估价对象区域内{p.usage}用房出租情况，结合估价对象具体情况，考虑估价对象寻租期、装修时间等因素，综合确定空置率为{_pct_raw(p.vacancy_rate)}。",
        f"",
        f"**c 押金、保证金利息收入**",
        f"",
        f"根据市场调查，市场上同类房地产的出租押金一般为1-3个月租金，注册房地产估价师通过经验判断，"
        f"本次估价中押金取{p.deposit_months}个月租金；同时，估价对象于价值时点的存款利率为{_pct_raw(p.deposit_rate)}。",
        f"",
        f"**d 估价对象年有效毛收入**",
        f"",
        f"| 项目 | 取费标准（元/平方米） |",
        f"|------|----------------------|",
        f"| 租金收入 | 月租金收入×12×（1-空置率）×（1-租金损失率）<br>={_r2(p.monthly_rent_per_sqm)}×12×1×(1-{_pct_raw(p.vacancy_rate)})={r.annual_rent_per_sqm}元/平方米 |",
        f"| 押金、保证金利息收入 | 月租金收入×存款利率={_r2(p.monthly_rent_per_sqm)}×{_pct_raw(p.deposit_rate)}×{p.deposit_months}={r.deposit_interest_per_sqm}元/平方米 |",
        f"| 年有效毛收入 | 租金收入+押金、保证金利息收入={r.annual_rent_per_sqm}+{r.deposit_interest_per_sqm}={r.gross_income_per_sqm}元/平方米 |",
        f"",
    ]
    return lines


def _section_opex(p: PropertyInput, r: CalcResult) -> list:
    is_residential = "住宅" in p.usage
    owner_label = "个人" if p.owner_type == "个人" else "企事业单位、社会团体以及其他组织"

    # 动态确定适用税率说明
    if p.owner_type == "个人" and is_residential:
        prop_tax_rate = "4%"
    else:
        prop_tax_rate = "12%"

    location = getattr(p, "location", "市区")
    urban_map = {"市区": "7%", "县城": "5%", "农村": "1%"}
    urban_rate_str = urban_map.get(location, "7%")

    if p.owner_type == "个人" and is_residential:
        vat_str = "免税（月租金30000元以下）或1.5%÷1.05"
        other_tax_str = "0%或市区1.600%"
    elif p.owner_type == "个人":
        vat_str = "免税（月租金30000元以下）或5%÷1.05"
        other_tax_str = f"0.1%或{location}5.433%（月租金30000元以上）"
    else:
        vat_str = "9%÷1.05"
        other_tax_str = f"{location}5.433%"

    lines = [
        f"#### ② 确定年运营费用",
        f"",
        f"房地产年运营费用是指利用房地产进行经营活动时正常合理的必要年支出。出租型房地产年运营费用包括年管理费、房屋年维修费、房屋年保险费、房屋出租年应交税金，具体标准如下：",
        f"",
        f"**a 年管理费**",
        f"",
        f"管理费是指对出租房屋进行必要管理所需的费用。包括两部分：一是出租经营过程中消耗品价值的货币支出；二是管理人员工资的支出。管理费一般按房地产年总收益的1%—2%确定，本次评估设定增加建筑物的维修费以延长建筑物剩余使用年限至土地剩余年限，故管理费确定为1%。",
        f"",
        f"**b 房屋年维修费**",
        f"",
        f"经营维修费是指维持出租房屋正常使用所需投入的费用。经营维修费一般按房屋重置价格的1%-1.5%计算，本次评估设定增加建筑物的维修费以延长建筑物剩余使用年限至土地剩余年限，故经营维修费确定为1%。估价对象房屋建筑结构为{p.structure}，参考当地房屋重置价格标准，综合确定其房屋重置价格为{_r2(p.replacement_cost)}元/平方米。",
        f"",
        f"**c 房屋年保险费**",
        f"",
        f"保险费是房屋所有者投保的费用，主要是房屋火灾和意外损失保险。保险费一般按房屋现值的0.1%计算；注册房地产估价师根据耐用年限成新率、现场观察评分、其他因素评分三个因素采用加权平均综合确定估价对象建筑物的成新率为{_pct_raw(p.renewal_rate)}；故房屋年保险费={_r2(p.replacement_cost)}×{_pct_raw(p.renewal_rate)}×0.1%={r.insurance_fee}元/平方米。",
        f"",
        f"**d 年应交税金**",
        f"",
        f"**房产税：**",
        f"",
        f"根据《中华人民共和国房产税暂行条例》（国发[1986]90号）、《财政部 税务总局 住房城乡建设部关于完善住房租赁有关税收政策的公告》（2021年第24号）、《关于廉租住房经济适用住房和住房租赁有关税收政策的通知》（财税〔2008〕24号）的有关规定，房产税计征标准详见下表：",
        f"",
        f"| 序号 | 出租方性质 | 房屋用途 | 税率标准 |",
        f"|------|-----------|---------|---------|",
        f"| 1 | 个人 | 住宅 | 4% |",
        f"| 2 | 个人 | 非住宅 | 12% |",
        f"| 3 | 企事业单位、社会团体以及其他组织 | 住宅 | 4% |",
        f"| 4 | 企事业单位、社会团体以及其他组织 | 非住宅 | 12% |",
        f"",
        f"**其他税费：**",
        f"",
        f"包括增值税、城市维护建设税、教育费附加、地方教育附加、印花税等。根据《财政部 税务总局 住房城乡建设部关于完善住房租赁有关税收政策的公告》（2021年第24号）、《纳税人提供不动产经营租赁服务增值税征收管理暂行办法》(国家税务总局公告2016年第16号)、《关于营改增后契税、房产税、土地增值税、个人所得税计税依据问题的通知》（财税（2016）43号）等文件，估价对象租赁其他税费如下表所示：",
        f"",
        f"| 出租方性质 | 房屋用途 | 月租金收入 | 增值税 | 城市维护建设税 | 教育费附加 | 地方教育附加 | 印花税 | 税率标准 |",
        f"|-----------|---------|-----------|-------|--------------|-----------|------------|-------|---------|",
        f"| 个人 | 住宅 | 30000元以下（含） | 免税 | 免税 | 免税 | 免税 | 免税 | 0% |",
        f"| 个人 | 住宅 | 30000元以上 | 1.5%÷1.05 | 市区7%/县城5%/其他1% | 3% | 2% | 免税 | 市区1.600% |",
        f"| 个人 | 非住宅 | 30000元以下（含） | 免税 | 免税 | 免税 | 免税 | 0.1% | 0.1% |",
        f"| 个人 | 非住宅 | 30000元以上 | 5%÷1.05 | 市区7%/县城5%/其他1% | 3% | 2% | 0.1% | 市区5.433% |",
        f"| 企事业单位、社会团体、其他组织 | 住宅、非住宅 | —— | 9%÷1.05 | 市区7%/县城5%/其他1% | 3% | 2% | 0.1% | 市区5.433% |",
        f"",
        f"**税费合计：**",
        f"",
        f"估价对象产权性质为{p.owner_type}，出租房屋用途为{'住宅' if is_residential else '非住宅'}，且位于{location}，"
        f"房产税适用的税率为{prop_tax_rate}，增值税及其附加、印花税适用的税率为{_pct_raw(r.tax_fee / r.gross_income_per_sqm - (0.12 / 1.05 if p.owner_type != '个人' or not is_residential else 0.04))}。"
        f"另根据《关于营改增后契税、房产税、土地增值税、个人所得税计税依据问题的通知》（财税（2016）43号）的规定：房产出租的，计征房产税的租金收入不含增值税。则估价对象的租赁相关税费的税率合计为{_pct_raw(p.tax_rate)}。",
        f"",
        f"**e 其他可能的运营费用**",
        f"",
        f"包括物业服务费、水费、电费、燃气费、供暖费、电话费、有线电视收视费、停车费、网费、租赁中介费等。根据租赁市场惯例，并结合估价委托人提供的相关资料及介绍，上述费用由承租方负担，不得计入运营费用。故本次估价中其他可能的运营费用为0。",
        f"",
        f"按照上述标准测算，年运营费用如下：",
        f"",
        f"| 运营费用项目 | 本次评估取费（元/平方米） |",
        f"|--------------|--------------------------|",
        f"| 年管理费 | 年有效毛租金收入×1%={r.gross_income_per_sqm}×1%={r.management_fee} |",
        f"| 年维修费 | 房屋造价指标×1%={_r2(p.replacement_cost)}×1%={r.maintenance_fee} |",
        f"| 年保险费 | 房屋造价指标×成新率×0.1%={_r2(p.replacement_cost)}×{_pct_raw(p.renewal_rate)}×0.1%={r.insurance_fee} |",
        f"| 年应交税金 | 年有效毛收入×{_pct_raw(p.tax_rate)}={r.gross_income_per_sqm}×{_pct_raw(p.tax_rate)}={r.tax_fee} |",
        f"| 其他可能的运营费用 | 0 |",
        f"| 合计 | {r.management_fee}+{r.maintenance_fee}+{r.insurance_fee}+{r.tax_fee}+0={r.opex_per_sqm} |",
        f"",
        f"#### ③ 房地产年净收益A",
        f"",
        f"房地产年净收益=年有效毛收入－年运营费用",
        f"",
        f"={r.gross_income_per_sqm}-{r.opex_per_sqm}={r.net_income_per_sqm}（元/平方米）",
        f"",
    ]
    return lines


def _section_discount_rate(p: PropertyInput, r: CalcResult) -> list:
    lines = [
        f"### （4）确定报酬率R",
        f"",
        f"报酬率即折现率，为投资回报与所投入资本的比率。根据《房地产估价规范》的第4.3.14条的规定：求取报酬率的三种基本方法为市场提取法、累加法、投资收益率排序插入法。",
        f"",
        f"本次评估采用累加法确定报酬率。即，报酬率=无风险报酬率+风险报酬率。累加法（built-up method）是以安全利率加风险调整值作为报酬率，即将报酬率视为包含无风险报酬率和风险报酬率两大部分，然后分别求出每一部分，再将它们相加得到报酬率的方法。无风险报酬率也称为安全利率，是指没有风险或极小风险的投资报酬率，是资金的机会成本。风险报酬率是指承担额外的风险所要求的补偿，即超过无风险报酬率以上部分的报酬率，具体是对估价对象房地产自身及所在地区域、行业、市场等所存在的风险的补偿。",
        f"",
        f"累加法的一个细化公式为：",
        f"",
        f"报酬率=无风险报酬率＋投资风险补偿率＋管理负担补偿率＋缺乏流动性补偿率－投资带来的优惠率",
        f"",
        f"其中：①投资风险补偿率，是指当投资者投资于收益不确定、具有一定风险性的房地产时，他必然会要求对所承担的额外风险有所补偿，否则就不会投资。②管理负担补偿率，是指一项投资所要求的操劳越多，其吸引力就会越小，从而投资者必然会要求对所承担的额外管理有所补偿。房地产要求的管理工作一般超过存款、证券。③缺乏流动性补偿率，是指投资者对所投入的资金由于缺乏流动性所要求的补偿。房地产与股票、债券、黄金相比，买卖要困难，变现能力弱。④投资带来的优惠率，是指由于投资房地产可能获得某些额外的好处，如易于获得融资（如可以抵押贷款），从而投资者会降低所要求的报酬率。",
        f"",
        f"本次无风险报酬率采用价值时点中国人民银行公布的一年期定期存款利率{_pct_raw(p.risk_free_rate)}；风险报酬率通过房地产行业相关指数测算，综合考虑社会经济因素、投资风险、流动性、通货膨胀、管理的难易程度、资产安全性等因素，结合估价对象具体情况，综合分析确定估价对象的报酬率，具体如下：",
        f"",
        f"| 项目 | 数值 |",
        f"|------|------|",
        f"| 无风险报酬率 | {_pct_raw(p.risk_free_rate)} |",
        f"| 投资风险补偿率 | {_pct_raw(p.investment_risk)} |",
        f"| 管理负担补偿率 | {_pct_raw(p.management_burden)} |",
        f"| 缺乏流动性补偿率 | {_pct_raw(p.liquidity_discount)} |",
        f"| 投资带来的优惠率 | {_pct_raw(p.investment_preference)} |",
        f"| 报酬率 | {_pct_raw(r.discount_rate)} |",
        f"",
        f"通过上述测算，结合估价对象具体情况，综合分析确定估价对象的房地产报酬率为{_pct_raw(r.discount_rate)}。",
        f"",
    ]
    return lines


def _section_value(p: PropertyInput, r: CalcResult) -> list:
    n1 = p.stable_years
    n2 = r.income_period - n1
    Y = r.discount_rate
    g = p.growth_rate
    age = p.valuation_date.year - p.build_year

    lines = [
        f"### （5）测算持有期内的收益价值",
        f"",
        f"**1）租金趋势分析**",
        f"",
        f"估价人员调查了估价对象房地产所在区域同类物业近年来的租金水平变化趋势，考虑目前房地产市场经济较不活跃，故本次评估以估价对象前{n1}年净收益保持不变，之后{n2:.2f}年按{_pct_raw(g)}增长率为评估前提。",
        f"",
        f"**2）计算收益价值**",
        f"",
        f"租金保持不变的收益法计算公式：",
        f"",
        f"V = A/Y × [1 - 1/(1+Y)ⁿ]",
        f"",
        f"式中：V—年租金保持不变剩余年限收益价格（元、元/平方米）",
        f"",
        f"      A—房地产未来每年的净收益（元）",
        f"",
        f"      Y—报酬率（%）",
        f"",
        f"      n—房地产自租金递增结束起剩余可获收益年限（{n1}年）",
        f"",
        f"租金按等比例数递增的计算公式：",
        f"",
        f"V = A/(Y-g) × {{1 - [(1+g)/(1+Y)]ⁿ}} / (1+Y)ⁿ¹",
        f"",
        f"式中：V＝租金增长期内收益价格（元、元/平方米）",
        f"",
        f"      A—房地产未来每年的净收益（元）",
        f"",
        f"      Y—报酬率（%）",
        f"",
        f"      g—净收益递增率（%）",
        f"",
        f"      n—房地产自价值时点起持续增长的可收益年限（{n2:.2f}年）",
        f"",
        f"则估价对象的收益价格测算如下：",
        f"",
        f"①自价值时点起前{n1}年净收益保持不变的价格折算到价值时点的单价为：",
        f"",
        f"{r.net_income_per_sqm}/{_pct_raw(Y)}×〔1-1/（1+{_pct_raw(Y)}）^{n1}〕≈{r.v1_per_sqm}（元/平方米）",
        f"",
        f"②自价值时点起后{n1}年至收益期结束净收益按{_pct_raw(g)}的比例递增的价格折算到价值时点的单价为：",
        f"",
        f"{r.net_income_per_sqm}/（{_pct_raw(Y)}-{_pct_raw(g)}）×{{1-[(1+{_pct_raw(g)})/(1+{_pct_raw(Y)})]^{n2:.2f}}}/（1+{_pct_raw(Y)}）^{n1}≈{r.v2_per_sqm}（元/平方米）",
        f"",
        f"③建筑物在收益期结束时的价值折现到价值时点的单价为：",
        f"",
        f"{_r2(p.replacement_cost)}×[1-（{age}+{r.income_period}）/{p.lifespan}]/（1+{_pct_raw(Y)}）^{r.income_period}≈{r.v3_per_sqm}（元/平方米）",
        f"",
        f"④测算收益价值结果",
        f"",
        f"估价对象收益价值为按收益期计算的价值，加上建筑物在收益期结束时的价值折现到价值时点的价值。则其收益价值结果为：",
        f"",
        f"{r.v1_per_sqm}+{r.v2_per_sqm}+{r.v3_per_sqm}≈{r.unit_price}（元/平方米）（取整至十位）",
        f"",
        f"同理可得其余估价对象的评估单价。",
        f"",
    ]
    return lines


def generate(p: PropertyInput, r: CalcResult, location_description: str = "") -> str:
    vd = p.valuation_date.strftime("%Y年%m月%d日")
    land_exp = p.land_expire_date.strftime("%Y年%m月%d日")

    lines = [
        f"# 收益法估价测算过程",
        f"",
        f"**估价对象：** {p.address}",
        f"**价值时点：** {vd}",
        f"",
        f"根据《房地产估价规范》（GB/T 50291），本次以{p.address}为例，收益法测算按以下步骤进行：",
        f"",
    ]

    lines += [
        f"## 1. 估计未来收益期",
        f"",
        (f"根据估价委托人提供的权属证书资料，估价对象土地使用权终止日期为{land_exp}，至价值时点剩余期限为{r.land_remaining}年；"
         f"根据估价人员现场勘察，估价对象结构为{p.structure}非生产用房，建筑物的耐用年限为{p.lifespan}年，至价值时点估价对象建筑物的尚可使用年限为{r.building_remaining}年。"
         "根据《房地产估价规范》4.3.6的规定：“建设用地使用权剩余期限和建筑物剩余经济寿命不同时结束的，应选取其中较短者为收益期”。"
         f"故估价对象的收益期确定为{r.income_period}年。"),
        f"",
    ]

    lines += _section_income(p, r)
    lines += _section_opex(p, r)
    lines += _section_discount_rate(p, r)
    lines += _section_value(p, r)

    if p.warnings:
        lines += [
            f"## 参数说明",
            f"",
            f"本次估价中，以下参数使用了默认值或缺乏充分市场数据支持，可能对估价结果产生一定影响：",
            f"",
        ]
        for w in p.warnings:
            lines.append(f"- **{w['param']}**：{w['message']}")
        lines += [
            f"",
            f"建议委托方在条件允许时补充相关市场调研数据，以提高估价结果的准确性。",
            f"",
        ]

    return "\n".join(lines)


def save_report(content: str, filename: str) -> str:
    os.makedirs(REPORT_OUTPUT_DIR, exist_ok=True)
    path = os.path.join(REPORT_OUTPUT_DIR, filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    return path


def save_report_docx(content: str, filename: str) -> str:
    """基于模板样式将 Markdown 报告内容保存为 Word (.docx) 文件。"""
    from docx import Document
    from docx.shared import Pt, Cm, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    from config import REPORT_TEMPLATE_DOCX
    import re

    # 基于模板新建文档（继承模板样式）
    doc = Document(REPORT_TEMPLATE_DOCX)
    # 清空模板内容，保留样式
    for element in list(doc.element.body):
        tag = element.tag.split('}')[-1] if '}' in element.tag else element.tag
        if tag in ('p', 'tbl', 'sectPr'):
            if tag != 'sectPr':
                doc.element.body.remove(element)

    def _set_para_fmt(para, first_line_indent_cm=0.74, line_spacing_pt=25):
        pf = para.paragraph_format
        from docx.shared import Cm, Pt
        from docx.enum.text import WD_LINE_SPACING
        pf.first_line_indent = Cm(first_line_indent_cm)
        pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        pf.line_spacing = Pt(line_spacing_pt)
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)

    def _set_run_font(run, name="宋体", size_pt=10.5, bold=None):
        run.font.name = name
        run.font.size = Pt(size_pt)
        run.font.bold = bold
        # 设置东亚字体
        rPr = run._r.get_or_add_rPr()
        rFonts = rPr.find(qn('w:rFonts'))
        if rFonts is None:
            rFonts = OxmlElement('w:rFonts')
            rPr.insert(0, rFonts)
        rFonts.set(qn('w:eastAsia'), name)

    def _add_normal_para(text: str, bold_parts: bool = False):
        """添加 Normal 样式段落，支持 **bold** 内联标记。"""
        para = doc.add_paragraph(style='Normal')
        _set_para_fmt(para)
        parts = re.split(r'\*\*(.+?)\*\*', text)
        for idx, part in enumerate(parts):
            if not part:
                continue
            run = para.add_run(part)
            is_bold = (idx % 2 == 1)
            _set_run_font(run, bold=is_bold if is_bold else None)
        return para

    def _parse_table_rows(lines: list, start: int):
        rows, i = [], start
        while i < len(lines):
            line = lines[i].strip()
            if not line.startswith("|"):
                break
            if re.match(r'^\|[-| :]+\|$', line):
                i += 1
                continue
            cells = [c.strip() for c in line.strip("|").split("|")]
            rows.append(cells)
            i += 1
        return rows, i

    def _add_table(rows_data: list):
        if not rows_data:
            return
        table = doc.add_table(rows=len(rows_data), cols=len(rows_data[0]))
        table.style = 'Table Grid'
        for r_idx, row in enumerate(rows_data):
            for c_idx, cell_text in enumerate(row):
                cell = table.cell(r_idx, c_idx)
                cell.text = ''
                para = cell.paragraphs[0]
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                text = re.sub(r'<br\s*/?>', '\n', cell_text)
                run = para.add_run(text)
                _set_run_font(run, size_pt=9, bold=True if r_idx == 0 else None)

    # 添加章节标题（Heading 2 样式）
    heading = doc.add_paragraph(style='Heading 2')
    run = heading.add_run('七、估价测算过程')
    run.font.name = '宋体'
    run.font.size = Pt(10.5)
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts')
        rPr.insert(0, rFonts)
    rFonts.set(qn('w:eastAsia'), '宋体')

    # 解析并渲染 Markdown 内容
    lines = content.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # 跳过顶级标题（已用 Heading 2 替代）
        if stripped.startswith("# "):
            i += 1
            continue

        # ## 以下标题全部用 Normal 样式加粗渲染（与模板一致）
        if stripped.startswith("## ") or stripped.startswith("### ") or stripped.startswith("#### "):
            text = re.sub(r'^#{2,6}\s+', '', stripped)
            _add_normal_para(f"**{text}**")
            i += 1
            continue

        # 表格
        if stripped.startswith("|"):
            rows_data, i = _parse_table_rows(lines, i)
            _add_table(rows_data)
            continue

        # 普通段落
        _add_normal_para(stripped)
        i += 1

    os.makedirs(REPORT_OUTPUT_DIR, exist_ok=True)
    path = os.path.join(REPORT_OUTPUT_DIR, filename)
    doc.save(path)
    return path
