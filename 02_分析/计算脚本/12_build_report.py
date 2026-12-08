# -*- coding: utf-8 -*-
"""12_build_report.py  生成《实训报告》：封面 + 目录 + 五部分正文
作者：苗雨萌（202471017）  题目G
用法：python3 12_build_report.py <输出docx> [toc.json]
"""
import json
import os
import sys
import pandas as pd
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MID = os.path.join(ROOT, "02_分析", "中间结果")
CHART = os.path.join(ROOT, "04_报告", "图表")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "04_报告", "202471017-苗雨萌-题目G-实训报告.docx")
TOC_JSON = sys.argv[2] if len(sys.argv) > 2 else None

NAME, SID, ADVISOR = "苗雨萌", "202471017", "孙智广"
BODY_FONT, HEAD_FONT = "宋体", "黑体"
TITLE = "题目G：跨境电商选品与商品生命周期分析助手"
LOGO = os.path.join(ROOT, "04_报告", "素材", "校名.png")

kpi = pd.read_csv(os.path.join(MID, "00_核心指标.csv"), encoding="utf-8-sig", index_col=0)["值"]
plat = pd.read_csv(os.path.join(MID, "02_平台汇总.csv"), encoding="utf-8-sig")
cat = pd.read_csv(os.path.join(MID, "03_品类汇总.csv"), encoding="utf-8-sig")
life = pd.read_csv(os.path.join(MID, "10_阶段分布.csv"), encoding="utf-8-sig")
card = pd.read_csv(os.path.join(MID, "15_选品评分卡.csv"), encoding="utf-8-sig")
inv = pd.read_csv(os.path.join(MID, "14_库存汇总.csv"), encoding="utf-8-sig", index_col=0)["值"]
act = pd.read_csv(os.path.join(MID, "17_动作分档.csv"), encoding="utf-8-sig")
fx = pd.read_csv(os.path.join(MID, "05_汇率口径对照.csv"), encoding="utf-8-sig")
mix = pd.read_csv(os.path.join(MID, "07_混币报表扭曲.csv"), encoding="utf-8-sig")
ret = pd.read_csv(os.path.join(MID, "06_退款原因.csv"), encoding="utf-8-sig")
r21 = pd.read_csv(os.path.join(MID, "21_扩期后Top10变化.csv"), encoding="utf-8-sig")
w = pd.read_csv(os.path.join(MID, "16_权重敏感性.csv"), encoding="utf-8-sig")
top10_share = round(card.nlargest(10, "GMV")["净贡献"].sum() / card["净贡献"].sum() * 100, 1)
tail_share = round(card.nsmallest(20, "GMV")["净贡献"].sum() / card["净贡献"].sum() * 100, 1)

stage = dict(zip(life["阶段"], life["SKU数"]))
act_n = dict(zip(act["动作"], act["SKU数"]))
amz, shp, tik = plat.set_index("平台").loc["Amazon-US"], plat.set_index("平台").loc["Shopee-SG"], plat.set_index("平台").loc["TikTokShop-UK"]
fxr = fx.set_index("口径")


def set_font(run, name=BODY_FONT, size=12, bold=False, color=None):
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)


def para(doc, text="", size=12, bold=False, align=None, first_indent=True, space_after=0,
         line=1.20, font=BODY_FONT, color=None):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line
    if first_indent:
        pf.first_line_indent = Pt(size * 2)
    if align:
        p.alignment = align
    if text:
        r = p.add_run(text)
        set_font(r, font, size, bold, color)
    return p


def heading(doc, text, level=1):
    p = doc.add_paragraph()
    p.style = doc.styles["Heading %d" % level]
    pf = p.paragraph_format
    pf.space_before = Pt(8 if level == 1 else 5)
    pf.space_after = Pt(6 if level == 1 else 4)
    pf.line_spacing = 1.5
    pf.first_line_indent = Pt(0)
    r = p.add_run(text)
    set_font(r, HEAD_FONT, {1: 14, 2: 13, 3: 12}[level], bold=True, color=(0, 0, 0))
    return p


def caption(doc, text, before=2, after=8):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = 1.0
    pf.first_line_indent = Pt(0)
    r = p.add_run(text)
    set_font(r, BODY_FONT, 10.5)
    return p


def picture(doc, name, width=14.2):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(os.path.join(CHART, name), width=Cm(width))


def shade(cell, hexcolor="DCE6F1"):
    tcPr = cell._tc.get_or_add_tcPr()
    el = OxmlElement("w:shd")
    el.set(qn("w:fill"), hexcolor)
    tcPr.append(el)


def fix_table_layout(t, widths):
    tbl = t._tbl
    tblPr = tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:type"), "dxa")
    tblW.set(qn("w:w"), str(int(sum(widths) * 567)))
    tblPr.append(tblW)
    for i, wd in enumerate(widths):
        t.columns[i].width = Cm(wd)
    for row in t.rows:
        for i, c in enumerate(row.cells):
            c.width = Cm(widths[i])
            tcPr = c._tc.get_or_add_tcPr()
            tcW = OxmlElement("w:tcW")
            tcW.set(qn("w:type"), "dxa")
            tcW.set(qn("w:w"), str(int(widths[i] * 567)))
            tcPr.append(tcW)


def keep_rows_together(t):
    for row in t.rows[:-1]:
        for c in row.cells:
            for p in c.paragraphs:
                p.paragraph_format.keep_with_next = True


def table(doc, header, rows, widths, font_size=9, header_size=9, keep=True):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    hdr = t.rows[0]
    trPr = hdr._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    for i, h in enumerate(header):
        c = hdr.cells[i]
        c.width = Cm(widths[i])
        c.text = ""
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(str(h))
        set_font(r, HEAD_FONT, header_size, bold=True)
        shade(c)
    for row in rows:
        cells = t.add_row().cells
        t.rows[-1]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for i, v in enumerate(row):
            c = cells[i]
            c.width = Cm(widths[i])
            c.text = ""
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if (i and len(str(v)) > 10) else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.0
            r = p.add_run(str(v))
            set_font(r, BODY_FONT, font_size)
    fix_table_layout(t, widths)
    if keep:
        keep_rows_together(t)
    return t


def add_page_number_footer(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    r._r.append(fld)
    set_font(r, BODY_FONT, 9)


def build_toc(doc, entries):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(14)
    r = p.add_run("目　　录")
    set_font(r, HEAD_FONT, 22, bold=True)
    for level, text, page in entries:
        q = doc.add_paragraph()
        pf = q.paragraph_format
        pf.space_before = Pt(1)
        pf.space_after = Pt(1)
        pf.line_spacing = 1.0
        pf.left_indent = Cm(0 if level == 1 else (0.85 if level == 2 else 1.7))
        pf.tab_stops.add_tab_stop(Cm(15.4), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        r1 = q.add_run(text)
        set_font(r1, HEAD_FONT if level == 1 else BODY_FONT, 10.5, bold=(level == 1))
        r2 = q.add_run("\t" + str(page))
        set_font(r2, BODY_FONT, 10.5)


def cover(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(4)
    pf.space_after = Pt(0)
    pf.line_spacing = 1.0
    p.add_run().add_picture(LOGO, width=Cm(8.4))

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(21)
    pf.line_spacing = 1.0
    r = p.add_run("2026— 2027 学年（1）学期")
    set_font(r, BODY_FONT, 16)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(19)
    pf.line_spacing = 1.0
    r = p.add_run("大作业名称：")
    set_font(r, BODY_FONT, 15, bold=True)
    r = p.add_run(TITLE)
    set_font(r, BODY_FONT, 15, bold=True)

    items = [("姓　　名", NAME, True), ("年　　级", "24 级", False),
             ("专业班级", "24 级电商（商务智能方向）班", False),
             ("学　　号", SID, True), ("指导教师", ADVISOR, True)]
    for k, v, ul in items:
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.space_before = Pt(11)
        pf.first_line_indent = Cm(4.3)
        pf.line_spacing = 1.0
        r = p.add_run(k + "：")
        set_font(r, BODY_FONT, 14)
        txt = v
        if ul:
            unit = sum(1 if ord(ch) > 127 else 0.5 for ch in v)
            pad = max(7 - unit, 0)
            txt = v + "　" * int(pad) + (" " if pad % 1 else "")
        r = p.add_run(txt)
        set_font(r, BODY_FONT, 14)
        r.font.underline = ul

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(22)
    p.paragraph_format.line_spacing = 1.0

    widths = [5.0, 3.0, 2.6, 2.2]
    t = doc.add_table(rows=1, cols=4)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, h in enumerate(["评分标准", "各项标准满分", "学生得分", "总分"]):
        c = t.rows[0].cells[i]
        c.width = Cm(widths[i])
        c.text = ""
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(h)
        set_font(r, HEAD_FONT, 10.5, bold=True)
    rows = [("数据/文档预处理", "15"), ("规则/口径设计", "15"), ("应用实现与调优", "25"),
            ("评测与分析", "20"), ("报告结构与表达", "15"), ("创新性与业务价值", "10")]
    for item, score in rows:
        cells = t.add_row().cells
        for i, v in enumerate([item, score, "", ""]):
            cells[i].width = Cm(widths[i])
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.0
            r = p.add_run(v)
            set_font(r, BODY_FONT, 10.5)
    cells = t.add_row().cells
    for i in range(4):
        cells[i].width = Cm(widths[i])
        cells[i].text = ""
    merged = cells[1].merge(cells[2])
    merged.text = ""
    p = merged.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.0
    r = p.add_run("如有大段抄袭或雷同文章均为不合格")
    set_font(r, BODY_FONT, 9)
    p0 = cells[0].paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p0.paragraph_format.space_before = Pt(2)
    p0.paragraph_format.space_after = Pt(2)
    p0.paragraph_format.line_spacing = 1.0
    r0 = p0.add_run("备注")
    set_font(r0, BODY_FONT, 10.5)
    t.cell(0, 3).merge(t.cell(len(t.rows) - 1, 3))
    fix_table_layout(t, widths)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.space_before = Pt(6)
    pf.line_spacing = 1.0
    r = p.add_run("注:评分标准 和各项标准满分仅供教师参考")
    set_font(r, BODY_FONT, 9)


def body(doc):
    # ================= 一、总体介绍 =================
    heading(doc, "一、总体介绍", 1)
    heading(doc, "（一）本次项目背景及目的", 2)
    para(doc, "本项目服务的是一家同时经营 Amazon-US、Shopee-SG 与 TikTokShop-UK 三个站点的跨境卖家。三个站点各有 20 个在售商品，合计 60 个标准 SKU，覆盖户外露营、家居收纳、健身器材、厨房小电、宠物用品五个品类，结算币种分别是美元、新加坡元和英镑。生意本身是赚钱的：2025-06 至 2026-11 的 18 个月里，折算后 GMV 达到 1,338.6 万元，净贡献 665.8 万元。但每周的选品会开得很别扭——运营说 Shopee 最大，财务说 TikTok 不赚钱，两边的表放在一起却对不上。")
    para(doc, "追下去发现是四个口径问题叠在一起。第一，报表把三种本币金额直接相加，币种量纲不同，加出来的“总销售额”没有经济含义；第二，退款按发生月冲减，67.2% 的退款跨月，导致 4 月被虚减、10 月被虚增；第三，同一款商品在两个站点有两套编码（P005 与 P005B），销量被拆成两段，排名失真；第四，库存只看在手不看在途，补货和清仓的判断互相打架。2026-12 又收到变更单 CR-G-01：TikTok 延长到 2027-02、英镑单月波动 11%、退款归属改为订单月，原有结论还能不能站住，需要重算。")
    para(doc, "因此本次实训要回答四个问题：一是统一口径后，三个平台真实的规模与效率各是什么水平；二是 60 个 SKU 分别处在生命周期的哪一段，哪些该加码、哪些该清仓；三是库存的两种算法会翻转多少个补货判断；四是变更之后，哪些结论加强、哪些减弱。交付物是一个离线可运行的“选品决策台”，加上这份报告、一页纸摘要和全套过程材料。四条红线贯穿始终：不用最新汇率折算全期、不把退款计入退款月、不把同款异码当两个商品比较、不拿行业经验替代证据。")

    heading(doc, "（二）数据介绍", 2)
    para(doc, "材料包提供 5 张主表和第三步补发的 2 张增量表，时间范围 2025-06-01 至 2026-11-30（18 个月），增量覆盖 2026-12-01 至 2027-02-28（3 个月）。主键分别是 sale_id、product_id、date+currency、sku_id+snapshot_date、return_id，文件清单与字段见表 1。")
    table(doc, ["文件", "行数", "关键字段与说明"], [
        ("products.csv", "61", "product_id、product_name、category、cost_cny、launch_date、status；含 P005B 异码行"),
        ("sales_daily.csv", "5,772", "sale_id、date、platform、product_id、currency、units、unit_price_local、revenue_local、ad_spend_local"),
        ("fx_rates.csv", "2,097", "date、currency、rate_to_cny；699 天 × 3 币种，2025-01-01 至 2026-11-30"),
        ("inventory.csv", "720", "sku_id、snapshot_date、on_hand、in_transit；18 个月度快照、40 个 SKU"),
        ("returns.csv", "402", "return_id、sale_id、order_date、return_date、units、reason、refund_local"),
        ("sales_daily_tiktok_ext.csv", "953", "增量：TikTok 2026-12 至 2027-02，字段同 sales_daily"),
        ("fx_rates_ext.csv", "270", "增量：90 天 × 3 币种汇率"),
    ], [4.8, 1.4, 9.2])
    caption(doc, "表 1　数据文件清单（样本：2025-06-01—2026-11-30 共 18 个月；增量为 2026-12—2027-02）")

    heading(doc, "（三）技术说明", 2)
    para(doc, "分析部分使用 Python 3.11，依赖 pandas 2.x、numpy、matplotlib 3.8；文档用 python-docx 生成，PDF 由 LibreOffice 转换；看板为单文件 HTML，图表全部用原生 SVG 绘制，数据以 JSON 内嵌，不引用任何 CDN 或外部字体，断网也能打开。整套流程拆成 12 个脚本，按编号顺序执行即可复现全部数字，脚本分工与执行顺序如下。")
    para(doc, "12 个脚本按编号顺序执行：01 读入与清洗、02 手算基准、03 指标与汇率折算、04 生命周期、05 评分卡与敏感性、06 库存两口径、07 变更响应、08 绘图、09 生成看板、10 过程材料、11 代码截图、12 报告生成。每个脚本首行都写了作者、用途与产物路径，跑完 01—09 即可得到报告里的全部数字与图。")

    # ================= 二、数据分析 =================
    heading(doc, "二、数据分析", 1)
    heading(doc, "（一）数据观察", 2)
    heading(doc, "1. 准备环境", 3)
    para(doc, "先建目录骨架，统一用 utf-8-sig 读入，避免中文列名乱码；图 1 是清洗脚本的前 46 行，包含路径常量、五张表的读入与第一批校验，截图顶部与首行都带姓名学号。")
    picture(doc, "图1_代码截图_清洗.png", 10.4)
    caption(doc, "图 1　数据读入与清洗代码（Python / pandas；样本：5 张表共 9,052 行，2025-06—2026-11）")
    picture(doc, "图2_代码截图_评分卡.png", 11.0)
    caption(doc, "图 2　评分卡与权重扰动代码（样本：60 个 SKU × 200 次扰动；作者水印见图首）")

    heading(doc, "2. 读入五张表", 3)
    para(doc, "读入后先做行数与主键校验：sales_daily 5,772 行、sale_id 无重复；products 61 行、product_id 唯一；fx_rates 2,097 行、date+currency 组合唯一；inventory 720 行、40 个 SKU × 18 个快照日；returns 402 行、return_id 唯一，且 402 条都能通过 sale_id 回联到销售表。这一步的结论是：数据本身是干净的，问题不在“脏”，而在“口径”。")
    table(doc, ["检查项", "结果", "处理"], [
        ("五表行数", "61 / 5,772 / 2,097 / 720 / 402", "与数据说明完全一致，直接进入校验"),
        ("主键唯一性", "sale_id、product_id、return_id 重复 0", "无需去重"),
        ("退货回联销售", "402 条全部命中", "可作为退款归属的依据"),
        ("汇率覆盖", "699 天 × 3 币种，销售区间缺 0 天", "可逐日匹配，无需插值"),
        ("币种与平台对应", "USD↔Amazon、SGD↔Shopee、GBP↔TikTok，无交叉", "折算时按币种取率即可"),
        ("销量为 0", "3 条，全部 P012、2026-03", "核对库存后判定断货，保留并标记"),
        ("同款异码", "1 组：P005 / P005B", "合并为 P005，保留映射"),
        ("库存缺失", "20 个 SKU 无快照（P041—P060、P005B）", "标缺失，不插补"),
    ], [3.6, 7.2, 4.6], font_size=8.5)
    caption(doc, "表 2　八项数据校验结果（样本：61 个商品、5,772 条销售、402 条退货，2025-06—2026-11）")

    heading(doc, "3. 检查数据", 3)
    heading(doc, "3.1 重复与销量为 0", 3)
    para(doc, "重复值方面，sale_id 没有重复，但 returns 的 reason 字段有两种写法不规范：“七天无理由”1 条和“质量问题”1 条，前者并入“不喜欢”，后者并入“质量”，归并后原因收敛为五类，合计 402 条。销量为 0 的记录只有 3 条，全部落在 P012、且都在 2026-03（S002882、S003039、S003051）。直觉上会想删掉，但查库存快照发现这个 SKU 当月在手为 0、在途为正，属于断货而不是需求消失。删掉会把“缺货”误读成“卖不动”，所以保留原行并加“断货”标记，在生命周期判定时排除这三个月。")
    heading(doc, "3.2 币种汇率与同款异码", 3)
    para(doc, "三个平台各用一种币种，没有交叉，这为折算提供了清晰前提。汇率表按日给出，2025-01-01 至 2026-11-30 共 699 天、每天 3 个币种，销售日期区间内没有缺失，因此可以做到“哪一天卖的就用哪一天的汇率”。同款异码只发现一组：P005 与 P005B 的名称都是“商品户外露营-5”，成本 47.77 元、售价 86.09 元、品类也完全相同，只有上架日期差 15 天、编码不同。若不合并，同一款商品在两个站点各算一半，两个编码都进不了 GMV 前 20，合并后 P005 以 20.4 万元进入前 15。")
    table(doc, ["币种", "对应平台", "汇率区间（CNY）", "覆盖天数", "销售期缺失"], [
        ("USD", "Amazon-US", "6.87—7.44", "699", "0"),
        ("SGD", "Shopee-SG", "5.09—5.51", "699", "0"),
        ("GBP", "TikTokShop-UK", "8.69—9.41", "699", "0"),
    ], [2.2, 3.6, 4.6, 2.6, 2.6])
    caption(doc, "表 3　币种与汇率覆盖（样本：2025-01-01—2026-11-30 共 699 天；销售期 2025-06—2026-11）")

    heading(doc, "（二）数据清洗", 2)
    heading(doc, "1. 重复处理", 3)
    para(doc, "严格意义上的重复行没有，删除 0 条。真正要处理的是“同义不同写”：退款原因归并为五类；平台名统一为 Amazon-US、Shopee-SG、TikTokShop-UK；商品编码统一到大写并去空格。清洗日志记录了 9 条动作，每一条都写明“检查项—结果—处理与理由”，便于复查。")
    heading(doc, "2. 空值与断货", 3)
    para(doc, "缺失集中在库存表：40 个 SKU 有快照，20 个没有（P041—P060 十八个，加上 P005B 与另一个），这 20 个占 GMV 的 32.2%。插补会凭空造出精度，因此宁可标缺失。处理办法是标“缺失”，评分卡的周转维度给中性 50 分，并在报告和看板里都单独说明。销量为 0 的 3 条按断货处理，不参与该 SKU 的衰退判定。")
    heading(doc, "3. 异常值与同款异码合并", 3)
    para(doc, "用 IQR 与业务阈值两道筛出的 7 条异常，逐条核对后都是真实的批量订单（企业采购与海外仓补货），不删。广告占比超过 30% 的只有 P058（32.9%），属于真实的高投放低转化，保留，因为它恰好是评分卡要抓的反面样本。同款异码按“名称+成本+售价+品类”四要素匹配合并，P005B 的量并入 P005，映射表单独留档（表 4），合并后标准 SKU 从 61 个降为 60 个。")
    table(doc, ["原编码", "名称", "成本", "售价", "上架日", "处理"], [
        ("P005", "商品户外露营-5", "47.77", "86.09", "2025-06-12", "保留为主编码"),
        ("P005B", "商品户外露营-5", "47.77", "86.09", "2025-06-27", "并入 P005，销量与广告累加"),
    ], [2.4, 4.6, 2.0, 2.0, 2.6, 4.8])
    caption(doc, "表 4　同款异码合并映射（样本：61 个编码中仅 1 组，合并后 60 个标准 SKU）")

    heading(doc, "（三）数据分析", 2)
    heading(doc, "1. 汇率折算与退款归属", 3)
    para(doc, "GMV 的计算式是 GMV = Σ(revenue_local × rate_orderdate)，逐笔乘当日汇率再求和，而不是先按月汇总再乘月均汇率。退款不冲减退款发生月，而是按原订单的下单月回冲：402 条退货里 270 条跨月（67.2%），如果按退款月记，2026-04 的退款会从 1.32 万元变成 3.11 万元，月度毛利率凭空少 1.8 个百分点。两种口径的年度合计相同，但月度结论完全不同，这是必须固定的口径。")
    para(doc, "为了验证脚本，先手算一个切片：Amazon-US、2025-09、P003。9 笔订单、149 件，本地销售额 5,731.31 美元，按下单日汇率折算 GMV 41,359.75 元，广告 602.52 美元（占 10.51%），退款 3 件按订单月归集（2.01%）。手算工作簿保留了三列公式（件数×单价、销售额×汇率、广告÷销售额），脚本重算的差异为 0，对账结果见表 6。")
    table(doc, ["口径", "全期 GMV（元）", "与下单日差异", "Top10 重合"], [
        ("下单日汇率（采用）", "13,386,304", "—", "10/10"),
        ("月末汇率", "13,345,732", "-0.30%", "10/10"),
        ("当月均值汇率", "13,379,491", "-0.05%", "10/10"),
    ], [4.6, 4.2, 3.2, 3.2])
    caption(doc, "表 5　三种汇率口径对照（样本：5,772 条销售，2025-06—2026-11；2027-01 波动月另测）")
    table(doc, ["指标", "手算值", "脚本值", "差异", "说明"], [
        ("本地销售额（USD）", "5,731.31", "5,731.31", "0", "9 笔逐笔加总"),
        ("折算 GMV（元）", "41,359.75", "41,359.75", "0", "逐笔乘当日汇率"),
        ("退款率", "2.01%", "2.01%", "0", "3 件 ÷ 149 件，按订单月"),
        ("广告占比", "10.51%", "10.51%", "0", "同币种比值"),
    ], [3.8, 3.4, 3.4, 1.8, 3.6])
    caption(doc, "表 6　手算与脚本对账（样本：Amazon-US / 2025-09 / P003，9 笔、149 件）")
    para(doc, "全期结果：GMV 1,338.6 万元，退款 49.1 万元（占 GMV 3.67%），广告占 6.19%，毛利率 59.59%，净贡献 665.8 万元、净贡献率 49.73%。首月 GMV 68.7 万元、末月 77.97 万元，18 个月增长 13.5%；件数增长 6.5%、单价增长 6.7%，说明增长一半来自量、一半来自价。")

    heading(doc, "2. 看板与 5 条洞察", 3)
    para(doc, "看板“选品决策台”是一个 466 KB 的单文件 HTML：顶部 5 个 KPI，下面 4 个筛选器（平台、品类、时间、生命周期），再往下 6 张图和 1 张 60 行明细表，底部可以用自然语言问 8 类问题。筛选是联动的——选“TikTokShop-UK + 户外露营”后，KPI、6 张图、明细表同时收窄到 8 个 SKU；问答区能答“哪个平台最赚钱”“P002 怎么样”“清仓的有哪些”这类问题，答案数字与表内一致；断网打开、无 JS 报错均实测。")
    picture(doc, "图3_三平台GMV与净贡献率.png", 12.0)
    caption(doc, "图 3　三平台折算 GMV 与净贡献率（样本：5,772 条销售，2025-06—2026-11；下单日汇率）")
    para(doc, "图 3 是第一个结论：折算后三个平台几乎一样大，Amazon 447 万元、Shopee 443 万元、TikTok 449 万元，份额 33.4%、33.1%、33.5%。但效率分层明显——Shopee 净贡献率 51.45% 最高、单件净贡献 91.7 元；Amazon 49.78%、90.9 元；TikTok 47.99%、86.1 元，广告占比却是 7.68%，比 Shopee 的 4.69% 高 3 个百分点。换句话说，TikTok 用最多的广告费，换回来最低的净贡献率。")
    table(doc, ["平台", "GMV（万元）", "份额", "广告占比", "退款率", "净贡献率", "单件净贡献（元）"], [
        ("Amazon-US", "446.7", "33.4%", "6.17%", "3.91%", "49.78%", "90.9"),
        ("Shopee-SG", "442.9", "33.1%", "4.69%", "3.62%", "51.45%", "91.7"),
        ("TikTokShop-UK", "449.0", "33.5%", "7.68%", "4.00%", "47.99%", "86.1"),
    ], [3.4, 2.6, 1.8, 2.2, 2.0, 2.4, 2.8], font_size=8.5)
    caption(doc, "表 7　三平台效率对比（样本：2025-06—2026-11 共 18 个月；金额为折算人民币）")
    picture(doc, "图4_生命周期阶段分布.png", 12.0)
    caption(doc, "图 4　商品生命周期阶段分布（样本：60 个标准 SKU，2025-06—2026-11；导入期无样本）")
    para(doc, "生命周期用双信号判定：近 3 个月销量 ÷ 前 3 个月销量，叠加近 3 个月 GMV ÷ 峰值 3 个月 GMV。比值 ≥1.25 且峰值比 ≥0.6 判成长，0.9—1.25 判成熟，0.6—0.9 判衰退，<0.6 判清仓；上架不足 3 个月的判导入。结果是没有导入期样本（最早的商品 2025-06 上架），成长 8 个、成熟 28 个、衰退 19 个、清仓 5 个。成长清单是 P002、P019、P021、P023、P043、P051、P057、P060，集中在户外露营和宠物用品。用 KMeans 三簇做对照，一致率 75%，15 个 SKU 不一致，主要卡在成熟/衰退的边界上，")
    picture(doc, "图5_退款率与广告占比.png", 11.8)
    caption(doc, "图 5　分平台、分品类的退款率与广告占比（样本：402 条退货、5,772 条销售，2025-06—2026-11）")
    para(doc, "退款结构值得单独说：按件数，物流损坏 24.1%、不喜欢 21.4%、重复下单 19.2%、质量 18.2%、尺码 17.2%；按金额排序则是物流损坏 21.5%、不喜欢 21.3%、重复下单 20.9%、尺码 18.2%、质量 18.1%。物流是第一大原因，且金额占比低于件数占比，说明坏的是低价件、赔得起但体验差。品类维度上，厨房小电退款率 4.39% 最高（尺码类问题其实来自配件不兼容），宠物用品 3.41% 最低。这就把“质量不行”这个直觉排除了——质量只占 18%，而且金额占比还略低。")
    picture(doc, "图6_混币报表扭曲.png", 12.0)
    caption(doc, "图 6　本币直接相加与折算后的平台份额偏差（样本：三平台 18 个月，2025-06—2026-11）")
    para(doc, "图 6 是本次最容易被忽略、影响却最大的发现。报表把三种本币金额直接相加，得到 Shopee 占 42.7%、Amazon 32.0%、TikTok 25.3%；折算成人民币后真实份额是 33.1%、33.4%、33.5%。原因很朴素：SGD 金额数字大（1 SGD≈5.3 元），GBP 金额数字小（1 GBP≈9.5 元），直接相加等于给新加坡的业务加了 5 倍权重、给英国的业务打了对折。")
    para(doc, "把上面几条合起来做评分卡：六个维度、权重分别是净 GMV 25%、净贡献率 20%、广告效率 15%、退货率 15%、可售天数 10%、成长性 15%，每个维度先做 0—100 的极差标准化，缺失库存的按中性 50 分。结果是加码 10 个、维持 22 个、收缩 23 个、清仓 5 个。加码组 GMV 357.98 万元（占 26.7%）、平均分 72.0；清仓组 5 个 SKU 占 GMV 8.0%。前三名是 P002（81.8）、P014（76.2）、P046（75.8）；末位是 P058（13.3），净贡献率只有 13.1%、广告占比 32.9%，是典型的“花钱买流水”。为检验权重是否拍脑袋，做了 200 次 ±20% 的随机扰动：Top10 平均重合 9.06 个、最低 8 个、完全不变的只占 17%。")
    table(doc, ["SKU", "品类", "阶段", "GMV（万元）", "净贡献率", "广告占比", "综合得分", "动作"], [
        ("P002", "户外露营", "成长", "45.8", "64.6%", "2.9%", "81.8", "加码"),
        ("P014", "家居收纳", "成熟", "48.1", "58.4%", "3.5%", "76.2", "加码"),
        ("P046", "宠物用品", "成熟", "33.5", "62.6%", "3.0%", "75.8", "加码"),
        ("P059", "健身器材", "成熟", "42.6", "60.4%", "3.0%", "75.4", "加码"),
        ("P004", "户外露营", "成熟", "37.8", "59.4%", "3.3%", "72.8", "加码"),
        ("P058", "健身器材", "衰退", "4.3", "13.1%", "32.9%", "13.3", "收缩"),
    ], [1.8, 2.6, 2.0, 2.8, 2.4, 2.4, 2.4, 1.8], font_size=8.5)
    caption(doc, "表 8　评分卡前五名与末位（样本：60 个标准 SKU；满分 100，六维加权）")
    para(doc, "库存这一块单独算了两遍。只算在手：40 个有快照的 SKU 可售天数中位数 52.3 天，滞销（>180 天）4 个、断货风险（<15 天）7 个；把在途也算进可用库存：滞销变成 8 个、断货风险只剩 2 个。在途/在手是 0.47，接近一半的“库存”其实还在海上。两种口径下有 13 个 SKU 的补货判定会翻转——按在手要补货，按在手+在途就不用补。主口径取“只算在手”，因为在途不能发货，把它算进来等于用未来的货救现在的急。")
    picture(doc, "图7_库存两口径可售天数.png", 12.2)
    caption(doc, "图 7　在途是否计入的可售天数对比（样本：40 个有快照 SKU，18 个月度快照，2025-06—2026-11）")
    para(doc, "最后是五条洞察，每条都配了证伪条件，其中三条在变更后被部分检验：I1 混币相加导致份额误判（证伪条件：折算后份额与报表份额偏差 <2pp；实测 8—10pp，成立）；I2 TikTok 广告最贵、净贡献最低，预算边际应向 Shopee 移（证伪条件：TikTok 净贡献率反超 Shopee；未反超）；I3 头部集中但无亏损 SKU，Top10 贡献净贡献 33.8%、后 20 个只有 14.9%，应清 5 个停售加 4 个滞销（证伪条件：出现净贡献为负的 SKU；实测 0 个，成立）；I4 库存两口径翻转 13 个 SKU、20 个无快照（证伪条件：翻转数 <5；不成立）；I5 2026-04 三平台同跌是供给/铺货节奏（证伪条件：5—6 月不恢复或仅单平台下跌；实测 5 月 +24%，三平台同跌，成立）。")
    table(doc, ["编号", "洞察", "关键证据", "证伪条件", "判定"], [
        ("I1", "本币直接相加把 Shopee 高估 9.6pp、TikTok 低估 8.2pp", "折算前后份额 42.7%→33.1%、25.3%→33.5%", "偏差 <2pp 即推翻", "成立"),
        ("I2", "TikTok 广告 7.68% 最高、净贡献 47.99% 最低", "单件净贡献 86.1 元 vs Shopee 91.7 元", "TikTok 净贡献率反超 Shopee", "成立"),
        ("I3", "头部集中、无亏损 SKU，清 5 个停售 + 4 个滞销", "Top10 占 33.8%、后 20 个 14.9%、亏损 0 个", "出现净贡献为负的 SKU", "成立"),
        ("I4", "库存两口径翻转 13 个 SKU，20 个无快照", "滞销 4→8、断货 7→2；缺失占 GMV 32.2%", "翻转数 <5", "成立"),
        ("I5", "2026-04 同跌属供给节奏，非平台流量", "TikTok -30.1%、Amazon -25.3%、Shopee -7.3%，5 月 +24%", "5—6 月未恢复或仅单平台跌", "成立"),
    ], [1.4, 5.6, 5.4, 3.6, 1.6], font_size=8)
    caption(doc, "表 9　五条洞察与证伪条件（样本：18 个月、60 个 SKU；判定基于 v1 数据）")

    # ================= 三、数据可视化 =================
    heading(doc, "三、数据可视化", 1)
    heading(doc, "（一）环境", 2)
    para(doc, "绘图统一用 matplotlib 3.8，后端 Agg，中文字体注册 Noto Sans CJK（addfont 方式，避免方框），负号关闭 Unicode 修正；输出 150 dpi、宽度不小于 1,200 像素的 PNG，")
    heading(doc, "（二）13 条绘图设置", 2)
    settings = [
        ("画布与分辨率", "单图 7.2×4.2 英寸、150 dpi；双面板 10×4.2 英寸，插入 A4 后字号不小于 7pt"),
        ("中文字体", "Noto Sans CJK 显式 addfont，标题 12pt、刻度 9pt，避免回退成方框"),
        ("负号显示", "axes.unicode_minus = False，负偏差不显示为方块"),
        ("单位统一", "金额一律万元、比率一律百分数，轴标题写单位，图内不再出现“元”"),
        ("千分位与小数", "金额 1 位小数、比率 2 位小数，f-string 固定位数"),
        ("配色", "深蓝 #2F5D8C、橙 #D08A3E、灰 #9AA7B6，同含义跨图一致"),
        ("图例", "图内右上或图下方一行，不压数据；单系列不加图例，写进标题"),
        ("数据标签", "柱顶标数值，折线只标首末点，避免 18 个月标签重叠"),
        ("网格线", "只留水平浅灰虚线、置于图形下层，纵向网格去掉"),
        ("标题", "“指标 + 口径”，副标题写样本量与时间范围"),
        ("图注", "正文图下方写样本量、时间范围与来源，编号与引用一一对应"),
        ("缺样本标注", "导入期为 0 时标“无样本”，不画 0 高柱子冒充数据"),
        ("导出与归档", "文件名“图N_主题.png”，统一存 04_报告/图表，脚本可一键重跑"),
    ]
    table(doc, ["条目", "设置"], [(k, v) for k, v in settings], [3.4, 11.8], font_size=8.5)
    caption(doc, "表 10　13 条绘图设置（适用于图 3—图 7，样本量与时间范围写在图内标题）")
    para(doc, "六张分析图分别对应：图 3 三平台 GMV 与净贡献率（双面板，柱+柱）、图 4 生命周期阶段分布（SKU 数+GMV）、图 5 退款率与广告占比（分平台、分品类成对柱）、图 6 混币扭曲（份额对比+偏差标注）、图 7 库存两口径（成对柱+翻转标记）。每张图的标题里都带样本量与时间范围，正文引用时再补一句口径。")
    # ================= 四、运行结果及总结分析 =================
    heading(doc, "四、运行结果及总结分析", 1)
    para(doc, "全部脚本从头跑一遍约 40 秒。关键数字做了三方对账（手算、脚本、报告），五项全部一致。变更单 CR-G-01 的三项要求逐条落地：TikTok 扩期三个月后 GMV 793.0 万元、份额 47.1%，广告占比升到 8.5%、净贡献率 49.5%（仍低于 Shopee 的 51.4%）；英镑 2027-01 单月升值 11%，月末汇率口径比下单日高 5.34%、月均口径只高 0.12%，Top10 换 2 席（P009、P053 进，P003、P024 出）；退款改按订单月后，2026-04 退款由 3.11 万元降为 1.32 万元，2026-10 由 3.18 万元升到 5.39 万元，年度合计不变。")
    para(doc, "结论上，我给三件事排序。第一件是口径：四项口径固定之后，三个平台其实一样大（33.4/33.1/33.5），真正差的是效率，TikTok 每卖 100 元只留下 48 元、还要花 7.7 元广告，Shopee 能留下 51.5 元、只花 4.7 元广告，所以预算的边际应该往 Shopee 移，而不是砍掉 TikTok。第二件是选品：加码 10 个（P002、P014 等）、清仓 5 个（P011、P022、P033、P044、P055），其中 3 个停售的还压着 496 件、4.27 万元，先清这批再谈新品。第三件是库存：13 个 SKU 的补货判断会因在途翻转，7 个断货风险要按在手口径补，20 个没有快照的 SKU 占 GMV 的三分之一。")
    para(doc, "变更后五条结论的稳定性：I1 加强、I2 减弱（差距从 3.5pp 缩到 2.0pp，但排序没变）、I3 减弱（Top10 换 2 席，集中度 34.4%→34.0%）、I4 不变（变更不涉及库存）、I5 加强。口径类结论（I1、I4）最稳，效率类（I2、I3）对样本期敏感。")
    para(doc, "局限有三条，必须写明：一是成本只有采购成本 cost_cny，头程运费与平台佣金没有字段，59.59% 的毛利率是上限估计，真实毛利率还会更低；二是 20 个 SKU 没有库存快照，占 GMV 32.2%，这部分的周转判断只能给中性分；三是样本只有 18 个月、60 个 SKU，生命周期阈值与评分卡权重都有主观成分，200 次扰动显示 Top10 平均重合 9.06 个、完全一致仅 17%，所以第 8—12 名的排序不宜当作硬结论。")

    # ================= 五、感想及体会 =================
    heading(doc, "五、感想及体会", 1)
    para(doc, "这次实训最大的收获不是学会几个 pandas 函数，而是明白了口径比算法重要。刚开始我也觉得把三个平台的销售额加起来天经地义，直到算出 Shopee 占 42.7%、TikTok 只占 25.3%，折算成人民币却是 33.1% 和 33.5%，一进一出差了近 18 个百分点。那一刻才理解老师为什么反复强调“不得用最新汇率折算全期”“退款不得计入退款月”——这些不是格式要求，而是会直接改变结论的错误。每做一个指标前，我都会先问口径是否一致、时间归属对不对。")
    para(doc, "第二个体会是可复查比看起来专业更难。手算 P003 那 9 笔订单时，正是它让我发现月末与下单日汇率相差 117.74 元，也让我在英镑波动测试里立刻知道问题在哪。评分卡的权重是我拍的，做完 200 次扰动才发现第 8—12 名会换人，于是把“头部稳、腰部不稳”写进局限。")
    para(doc, "第三是学会给结论留后路，也对数据多了敬畏。五条洞察每条都写了证伪条件，变更单来了以后，正是这些条件让我快速判断哪条加强、哪条减弱。5,772 条销售、402 条退货看起来不多，但每个口径背后都是钱：3 个停售 SKU 压着 4.27 万元，13 个 SKU 的补货判断会因为“在途算不算库存”而翻转。以前写作业追求跑通，现在会多想一步——这个数字如果被老板拿去做决策，会不会害了他。")



def appendix(doc):
    doc.add_page_break()
    heading(doc, "附　录", 1)

    heading(doc, "附录 A　关键口径与影响", 2)
    rows = [
        ("K1 汇率时点", "下单日汇率（对照月末、月均）", "全期 GMV 比月末口径高 0.30%；波动月差 5.34%，Top10 换 2 席"),
        ("K2 退款归属", "按原订单下单月回冲", "2026-04 退款 1.32 万元（退款月口径 3.11 万元），月度差 136%"),
        ("K3 同款异码", "P005B 并入 P005", "合并后 P005 GMV 20.4 万元、进前 15；不合并两段都在 20 名外"),
        ("K4 在途库存", "主口径只算在手，在途单列", "滞销 4→8 个、断货风险 7→2 个，13 个 SKU 判定翻转"),
        ("K5 GMV 定义", "逐笔折算人民币后求和", "报表口径 Shopee 42.7%、TikTok 25.3%；折算后 33.1%、33.5%"),
        ("K6 成本口径", "只算采购成本 cost_cny", "毛利率 59.59% 为上限；若头程与佣金合计 10%，真实约 50%"),
        ("K7 退货率分母", "件数为主，金额并列", "件数 3.85%、金额 3.67%；物流损坏件数 24.1%、金额 21.5%"),
        ("K8 生命周期", "销量斜率 + 峰值衰减", "成长 8、成熟 28、衰退 19、清仓 5；与聚类一致率 75%"),
    ]
    table(doc, ["口径", "本项目选择", "对结论的影响"], rows, [3.0, 4.8, 7.6], font_size=7.5)
    caption(doc, "表 A-1　八张口径卡摘要（样本：5,772 条销售 + 953 条增量，2025-06—2027-02）", after=5)

    heading(doc, "附录 B　过程材料与中间结果索引", 2)
    rows2 = [
        ("06_过程/手算稿 + 对账表", "手算工作簿（含公式）与四方对账：手算、脚本、报告差异全为 0"),
        ("06_过程/决策日志.md + 假设清单.csv", "D1—D6 六项口径决策；H1—H3 假设与检验（H2、H3 被推翻）"),
        ("06_过程/采集记录/平台采集记录.csv", "5 条同类目公开页面快照（价格、评分、链接、采集时间）"),
        ("06_过程/AI纠错记录.md", "5 个 AI 初版错误：混币相加、退款月、最新汇率、在途、上架时长"),
        ("06_过程/变更响应.md", "CR-G-01 三项变更的落地过程与被修正的结论"),
        ("06_过程/答辩记录/答辩记录.md", "6 个预设问题的回答要点与复核路径"),
        ("02_分析/口径卡/指标口径卡.csv", "8 张口径卡的备选、选择、理由、代价、影响"),
        ("02_分析/中间结果/", "24 张计算表：月度、平台、品类、SKU、生命周期、评分卡、库存、变更"),
    ]
    table(doc, ["文件", "内容"], rows2, [6.4, 9.0], font_size=7.5)
    caption(doc, "表 B-1　过程材料与中间结果索引（共 8 类，均可随压缩包复现）", after=5)

    heading(doc, "附录 C　看板问答示例", 2)
    qa = [
        ("问：哪个平台最赚钱？", "答：按净贡献率，Shopee 51.45%、Amazon 49.78%、TikTok 47.99%；按净贡献额 Amazon 222.4 万元最高。"),
        ("问：TikTok 广告占比多少？", "答：7.68%，三平台最高；单件净贡献 86.1 元，三平台最低。"),
        ("问：哪些 SKU 该清仓？", "答：P011、P022、P033、P044、P055，共 5 个，占 GMV 8.0%。"),
        ("问：哪些该加码？", "答：P002、P014、P046、P059、P004 等 10 个，平均分 72.0。"),
        ("问：P002 怎么样？", "答：成长阶段，GMV 45.8 万元、净贡献率 64.6%、广告占比 2.9%，综合分 81.8，排第 1。"),
        ("问：库存有风险的有哪些？", "答：按在手口径 7 个断货风险、4 个滞销；计入在途变为 2 个和 8 个。"),
        ("问：退款主要是什么原因？", "答：物流损坏 24.1%、不喜欢 21.4%、重复下单 19.2%、质量 18.2%、尺码 17.2%（按件数）。"),
        ("问：2026 年 4 月为什么下滑？", "答：三平台同跌（-30.1%、-25.3%、-7.3%），5 月恢复 +24%，判断为供给/铺货节奏。"),
    ]
    for q, a in qa:
        para(doc, q, size=10, first_indent=False, space_after=0)
        para(doc, a, size=10, first_indent=False, space_after=2)

    heading(doc, "附录 D　复现步骤与核对点", 2)
    steps = [
        "环境：Python 3.11 + pandas 2.x + numpy + matplotlib 3.8 + python-docx + openpyxl，另装 LibreOffice（转 PDF）与 Chromium（截图、录像）。",
        "顺序：在 02_分析/计算脚本/ 下依次执行 01—15，全部重跑约 40 秒；脚本会覆盖同名中间结果，不改原始数据。",
        "核对一：五张表行数应为 products 61、sales 5,772、fx 2,097、inventory 720、returns 402，主键无重复，402 条退货全部能回联销售。",
        "核对二：手算切片 Amazon-US / 2025-09 / P003 为 9 笔、149 件、41,359.75 元、广告占比 10.51%、退款率 2.01%，与脚本差异为 0。",
        "核对三：全期 GMV 1,338.6 万元、退款 49.1 万元（3.67%）、净贡献 665.8 万元（49.73%），与看板首屏、报告表 7/表 8 一致。",
        "版式：报告目录页码由 13_make_pdf.py 两遍法写入，改正文后重跑一次即可自动更新；图表编号、表题位置由脚本固定，无需手工调。",
    ]
    for i, t in enumerate(steps, 1):
        para(doc, "%d. %s" % (i, t), size=10, first_indent=False, space_after=3)

def main():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.top_margin, sec.bottom_margin = Cm(2.3), Cm(2.3)
    sec.left_margin, sec.right_margin = Cm(2.6), Cm(2.6)
    add_page_number_footer(sec)

    style = doc.styles["Normal"]
    style.font.name = BODY_FONT
    style.font.size = Pt(12)
    style.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)

    cover(doc)
    doc.add_page_break()

    entries = json.load(open(TOC_JSON, encoding="utf-8")) if TOC_JSON and os.path.exists(TOC_JSON) else []
    if entries:
        build_toc(doc, entries)
    else:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run("目　　录")
        set_font(r, HEAD_FONT, 22, bold=True)
        para(doc, "（目录页码在第二遍生成时写入）", size=10.5, first_indent=False,
             align=WD_ALIGN_PARAGRAPH.CENTER)
    doc.add_page_break()

    body(doc)
    appendix(doc)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    doc.save(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()
