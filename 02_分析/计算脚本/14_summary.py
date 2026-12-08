# -*- coding: utf-8 -*-
"""14_summary.py  一页纸摘要（A4 单页）
作者：苗雨萌（202471017）  题目G
"""
import os
import subprocess
import sys
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "04_报告", "202471017-苗雨萌-题目G-一页纸摘要.docx")
BODY, HEAD = "宋体", "黑体"


def sf(run, name=BODY, size=10.5, bold=False, color=None):
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)


def p(doc, text, size=10.5, bold=False, indent=0, before=0, after=3, line=1.28, align=None, color=None):
    q = doc.add_paragraph()
    pf = q.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    pf.first_line_indent = Pt(size * 2) if indent else Pt(0)
    pf.left_indent = Cm(indent)
    if align:
        q.alignment = align
    r = q.add_run(text)
    sf(r, HEAD if bold else BODY, size, bold, color)
    return q


doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
sec.top_margin, sec.bottom_margin = Cm(1.7), Cm(1.6)
sec.left_margin, sec.right_margin = Cm(2.0), Cm(2.0)
style = doc.styles["Normal"]
style.font.name = BODY
style.font.size = Pt(10.5)
style.element.rPr.rFonts.set(qn("w:eastAsia"), BODY)

p(doc, "跨境电商选品与商品生命周期分析助手", 17, True, after=2, align=WD_ALIGN_PARAGRAPH.CENTER)
p(doc, "——一页纸摘要", 11, False, after=4, align=WD_ALIGN_PARAGRAPH.CENTER, color=(0x44, 0x44, 0x44))
p(doc, "苗雨萌　202471017　24 级电商（商务智能方向）班　指导教师：孙智广　题目G",
  9.5, False, after=6, align=WD_ALIGN_PARAGRAPH.CENTER, color=(0x55, 0x55, 0x55))

p(doc, "一、要解决的问题", 11, True, before=3, after=2)
p(doc, "三个站点（Amazon-US、Shopee-SG、TikTokShop-UK）各用一种币种结算，运营报表把本币金额直接相加，"
       "平台谁大谁小说不清；退款按发生月冲减，67.2% 的跨月退款把 4 月毛利压低、10 月抬高；同一款商品两套编码，"
       "销量被拆成两段；库存只看在手不看在途，补货与清仓互相打架。2026-12 又来了变更单：TikTok 延长三个月、"
       "英镑单月波动 11%、退款归属改为订单月。目标是给出一套口径可复现、结论可证伪的选品判断。", indent=0)

p(doc, "二、做法", 11, True, before=5, after=2)
p(doc, "5 张主表 + 2 张增量表，5,772 条销售、402 条退货、720 行库存快照。先固定四个口径：逐笔按下单日汇率折算、"
       "退款按订单月归集、P005B 并入 P005、库存主口径只算在手。再用销量斜率 + 峰值衰减划分生命周期（KMeans 对照），"
       "六维加权评分卡（净 GMV 25%、净贡献率 20%、广告效率 15%、退货率 15%、可售天数 10%、成长性 15%）给出加码/维持/收缩/清仓，"
       "并用 200 次 ±20% 权重扰动检验稳健性。全部结果汇总为一个离线单文件看板（4 类筛选联动、6 图 1 表、8 类问答）。", indent=0)

p(doc, "三、关键发现", 11, True, before=5, after=2)
findings = [
    ("口径决定结论。", "折算后三平台几乎一样大：GMV 447/443/449 万元，份额 33.4%/33.1%/33.5%；"
                 "而本币直接相加得到 32.0%/42.7%/25.3%，Shopee 被高估 9.6pp、TikTok 被低估 8.2pp。"),
    ("效率分层明显。", "Shopee 净贡献率 51.45%、广告占比 4.69%；TikTok 净贡献率 47.99%、广告占比 7.68%，"
                 "单件净贡献 86.1 元 vs 91.7 元——广告最贵、留下最少。"),
    ("生命周期与动作。", "成长 8、成熟 28、衰退 19、清仓 5；评分卡加码 10 个（P002 81.8、P014 76.2、P046 75.8），"
                  "清仓 5 个占 GMV 8.0%；Top10 贡献净贡献 33.8%，无亏损 SKU。"),
    ("库存两口径会翻转判断。", "在途/在手 0.47；只算在手时滞销 4 个、断货风险 7 个，计入在途变成 8 个和 2 个，"
                    "13 个 SKU 判定翻转；20 个 SKU 无快照（占 GMV 32.2%）。"),
    ("变更后结论稳定。", "TikTok 扩期后份额升至 47.1%、净贡献率 49.5%（仍低于 Shopee）；I1、I5 加强，I2、I3 减弱，I4 不变。"),
]
for i, (h, t) in enumerate(findings, 1):
    q = doc.add_paragraph()
    q.paragraph_format.space_before = Pt(0)
    q.paragraph_format.space_after = Pt(2)
    q.paragraph_format.line_spacing = 1.26
    q.paragraph_format.left_indent = Cm(0.5)
    q.paragraph_format.first_line_indent = Cm(-0.5)
    r = q.add_run("%d. %s" % (i, h))
    sf(r, HEAD, 10.5, True)
    r = q.add_run(t)
    sf(r, BODY, 10.5)

p(doc, "四、建议", 11, True, before=5, after=2)
p(doc, "预算边际从 TikTok 移向 Shopee（不是砍掉 TikTok，它的问题是效率不是规模）；加码 P002、P014、P046 等 10 个，"
       "清仓 P011、P022、P033、P044、P055，其中 3 个停售仍压 496 件、4.27 万元；按在手口径给 7 个断货风险 SKU 补货，"
       "先补库存快照再谈新品。", indent=0)

p(doc, "五、局限", 11, True, before=5, after=2)
p(doc, "成本只有采购成本，毛利率 59.59% 是上限；20 个 SKU（32.2% GMV）无库存快照，周转只能给中性分；"
       "样本 18 个月、60 个 SKU，200 次扰动下 Top10 平均重合 9.06 个、完全一致仅 17%，第 8—12 名不宜当硬结论。", indent=0)

p(doc, "关键词：跨境电商　选品决策　生命周期　汇率折算　退款归属　库存口径", 9.5, False, before=6,
  align=WD_ALIGN_PARAGRAPH.CENTER, color=(0x55, 0x55, 0x55))

doc.save(OUT)
subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", os.path.dirname(OUT), OUT],
               check=True, capture_output=True)
pdf = OUT[:-5] + ".pdf"
n = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout
print("saved", OUT)
print([l for l in n.splitlines() if l.startswith("Pages")])
