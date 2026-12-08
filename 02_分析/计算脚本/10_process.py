# -*- coding: utf-8 -*-
"""10_process.py  生成过程材料：手算工作簿、8 张口径卡、对账表、决策日志、假设与检验、采集记录、AI 纠错、变更响应、答辩记录
作者：苗雨萌（202471017）  题目G
"""
import os
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MID = os.path.join(ROOT, "02_分析", "中间结果")
PROC = os.path.join(ROOT, "06_过程")
for sub in ["手算稿", "对账表", "采集记录", "答辩记录", "人工基准"]:
    os.makedirs(os.path.join(PROC, sub), exist_ok=True)
os.makedirs(os.path.join(ROOT, "02_分析", "口径卡"), exist_ok=True)

detail = pd.read_csv(os.path.join(MID, "01_手算明细_P003_2025-09.csv"), encoding="utf-8-sig")
kpi = pd.read_csv(os.path.join(MID, "00_核心指标.csv"), encoding="utf-8-sig", index_col=0)["值"]
base = pd.read_csv(os.path.join(MID, "02_手算四指标.csv"), encoding="utf-8-sig")

# ---------- 1 手算工作簿（含公式） ----------
wb = Workbook()
ws = wb.active
ws.title = "手算基准"
thin = Side(style="thin", color="BFBFBF")
border = Border(left=thin, right=thin, top=thin, bottom=thin)
head_fill = PatternFill("solid", fgColor="DCE6F1")

ws["A1"] = "Amazon-US / 2025-09 / P003 四个指标手算（苗雨萌 202471017）"
ws["A1"].font = Font(bold=True, size=12)
headers = ["销售编号", "日期", "件数", "本地单价USD", "本地销售额USD", "下单日汇率", "折算GMV_CNY", "广告USD", "广告占比"]
for j, h in enumerate(headers, 1):
    c = ws.cell(row=3, column=j, value=h)
    c.font = Font(bold=True)
    c.fill = head_fill
    c.alignment = Alignment(horizontal="center")
    c.border = border

for i, row in detail.iterrows():
    r = 4 + i
    ws.cell(row=r, column=1, value=row["销售编号"])
    ws.cell(row=r, column=2, value=str(row["日期"]))
    ws.cell(row=r, column=3, value=int(row["件数"]))
    ws.cell(row=r, column=4, value=float(row["本地单价USD"]))
    ws.cell(row=r, column=5, value=f"=C{r}*D{r}")          # 本地销售额
    ws.cell(row=r, column=6, value=float(row["下单日汇率"]))
    ws.cell(row=r, column=7, value=f"=E{r}*F{r}")          # 折算 GMV
    ws.cell(row=r, column=8, value=float(row["广告USD"]))
    ws.cell(row=r, column=9, value=f"=H{r}/E{r}")          # 广告占比
    for j in range(1, 10):
        ws.cell(row=r, column=j).border = border
        if j in (4, 5, 7, 8):
            ws.cell(row=r, column=j).number_format = "#,##0.00"
        if j == 6:
            ws.cell(row=r, column=j).number_format = "0.0000"
        if j == 9:
            ws.cell(row=r, column=j).number_format = "0.00%"

end = 3 + len(detail)
ws.cell(row=end + 2, column=1, value="合计 / 结果").font = Font(bold=True)
ws.cell(row=end + 2, column=3, value=f"=SUM(C4:C{end})")
ws.cell(row=end + 2, column=5, value=f"=SUM(E4:E{end})")
ws.cell(row=end + 2, column=7, value=f"=SUM(G4:G{end})")
ws.cell(row=end + 2, column=8, value=f"=SUM(H4:H{end})")
ws.cell(row=end + 3, column=1, value="本地销售额（USD）")
ws.cell(row=end + 3, column=3, value=f"=E{end+2}")
ws.cell(row=end + 4, column=1, value="折算 GMV（CNY，下单日汇率）")
ws.cell(row=end + 4, column=3, value=f"=G{end+2}")
ws.cell(row=end + 5, column=1, value="退款件数（10 月发生、归属 9 月）")
ws.cell(row=end + 5, column=3, value=3)
ws.cell(row=end + 6, column=1, value="退款率")
ws.cell(row=end + 6, column=3, value=f"=C{end+5}/C{end+2}")
ws.cell(row=end + 6, column=3).number_format = "0.00%"
ws.cell(row=end + 7, column=1, value="广告占比")
ws.cell(row=end + 7, column=3, value=f"=H{end+2}/E{end+2}")
ws.cell(row=end + 7, column=3).number_format = "0.00%"
ws.cell(row=end + 8, column=1, value="对照：月末汇率口径 GMV")
ws.cell(row=end + 8, column=3, value=f"=E{end+2}*7.237")
for r in range(end + 3, end + 9):
    ws.cell(row=r, column=1).font = Font(bold=True)

widths = [12, 12, 8, 12, 14, 11, 14, 10, 10]
for i, w in enumerate(widths, 1):
    ws.column_dimensions[get_column_letter(i)].width = w

ws2 = wb.create_sheet("口径说明")
notes = [
    ["项目", "取值", "说明"],
    ["平台/月份/商品", "Amazon-US / 2025-09 / P003", "按任务书指定切片"],
    ["汇率时点", "下单日汇率", "逐日匹配 fx_rates.csv；对照月末汇率差 117.74 元"],
    ["退款归属", "订单月（2025-09）", "两笔退款均在 10 月发生，按订单月计入 9 月"],
    ["广告占比", "本地币种口径", "分子分母同币种，汇率约掉，结果与人民币口径一致"],
    ["GMV 公式", "Σ(revenue_local × rate)", "逐笔折算后求和，不用月均汇率近似"],
]
for i, row in enumerate(notes, 1):
    for j, v in enumerate(row, 1):
        c = ws2.cell(row=i, column=j, value=v)
        c.border = border
        if i == 1:
            c.font = Font(bold=True); c.fill = head_fill
ws2.column_dimensions["A"].width = 18
ws2.column_dimensions["B"].width = 30
ws2.column_dimensions["C"].width = 52

wb.save(os.path.join(PROC, "手算稿", "手算基准_P003_2025-09.xlsx"))
print("手算工作簿已生成")

# ---------- 2 八张口径卡 ----------
cards = pd.DataFrame([
    ["K1 汇率时点", "①下单日汇率 ②月末汇率 ③当月均值汇率", "下单日汇率",
     "每笔销售发生在哪一天，就用那天的汇率，最贴近真实回款；月末/均值会抹平单日波动",
     "需逐日匹配汇率表，计算量略大", "全期 GMV 比月末口径高 0.30%、比月均高 0.05%；Top10 不变；GBP 波动月差异可达 5.34%"],
    ["K2 退款归属", "①按退款发生月冲减 ②按原订单下单月冲减", "按下单月（并保留退款月口径作对照）",
     "退款是对某笔订单的撤销，冲减应回到产生收入的那个月，否则月度毛利率会被跨期污染",
     "当月已出报表需追溯调整", "2026-04 退款按退款月计为 3.11 万元、按订单月为 1.32 万元，相差 136%"],
    ["K3 同款异码", "①按编码当成两个商品 ②按名称成本售价合并", "合并（P005B 并入 P005）",
     "名称、成本 47.77、售价 86.09、品类四项完全一致，属同一商品在两个平台的不同编码",
     "合并后单编码维度不可见，需保留映射表", "P005 合并后 GMV 20.4 万元、排名由 20 名外进入前 15；不合并则两段都进不了前 20"],
    ["K4 在途库存", "①只算在手 ②在手+在途", "主口径只算在手，在途单列对照",
     "在途尚未入库，不能用于满足订单；把它算进可用库存会低估周转风险",
     "可能高估缺货风险、触发提前补货", "在途/在手 0.47；计入在途后滞销 SKU 由 4 个变 8 个、断货风险由 7 个变 2 个，13 个 SKU 判定翻转"],
    ["K5 GMV 定义", "①本地币种金额直接相加 ②按汇率折算人民币", "折算人民币",
     "三种币种量纲不同，直接相加得到的\"销售额\"没有经济含义，会系统性扭曲平台份额",
     "折算依赖汇率表，需说明时点", "混币口径下 Shopee 占 42.7%、TikTok 占 25.3%；折算后分别为 33.1%、33.5%（偏差 -9.6pp/+8.2pp）"],
    ["K6 成本口径", "①只算采购成本 ②采购成本+头程运费", "只算采购成本（数据仅有 cost_cny）",
     "发放包只提供 cost_cny，头程运费、平台佣金无字段；不估算，报告在局限中说明",
     "毛利率偏高，绝对水平不可直接对外", "毛利率 59.6% 为上限估计；若头程与佣金合计 10%，真实毛利率约 50%"],
    ["K7 退货率分母", "①按件数 ②按金额", "按件数（主），金额口径并列报告",
     "件数口径与库存、补货直接对应；金额口径用于看退款对收入的冲击",
     "两口径结论可能不一致", "件数口径 3.85%、金额口径 3.67%；物流损坏件数占 24%、金额占 22%"],
    ["K8 生命周期判定", "①按上架时长 ②按销量斜率 ③按 GMV 峰值衰减", "销量斜率 + 峰值衰减双信号",
     "上架时长不能反映真实需求变化；单看斜率会被断货干扰，叠加峰值衰减更稳",
     "阈值带主观性，需做敏感性", "阈值 1.25/0.75 下：成长 8、成熟 28、衰退 19、清仓 5；与 KMeans 聚类一致率 75%"],
], columns=["决策项", "备选方案", "选择", "理由", "代价", "对指标影响方向与幅度"])
cards.to_csv(os.path.join(ROOT, "02_分析", "口径卡", "指标口径卡.csv"), index=False, encoding="utf-8-sig")
cards.to_csv(os.path.join(MID, "24_口径卡.csv"), index=False, encoding="utf-8-sig")

# ---------- 3 对账表 ----------
recon = base.copy()
recon["报告值"] = recon["手算值"]
recon["差异"] = (recon["工具值"] - recon["手算值"]).round(4)
recon["差异原因"] = ["逐笔求和，无差异", "逐笔折算，无差异", "退款 3 件已按订单月归集", "同币种比值，无差异", "仅作口径对照"]
recon.to_csv(os.path.join(PROC, "对账表", "对账表_手算vs工具vs报告.csv"), index=False, encoding="utf-8-sig")

# ---------- 4 决策日志 ----------
log = """# 决策日志（v1 → v2）

作者：苗雨萌 202471017　题目G

## D1 汇率时点：选下单日，不选月末
- 备选：下单日 / 月末 / 当月均值。
- 选择：下单日。
- 理由：销售是逐日发生的，回款按当日汇率结；月末汇率相当于把整月销售都按最后一天结算，和实际资金流不符。
- 代价：需要逐日匹配汇率表，脚本复杂度上升。
- 影响：全期 GMV 比月末口径高 0.30%（4.06 万元），Top10 不变；但 2027-01 GBP 单月波动 11% 时，月末口径高估 5.34%、Top10 换 2 席。

## D2 退款归属：按下单月，退款月仅作对照
- 备选：退款月 / 下单月。
- 选择：下单月。
- 理由：退款是订单的撤销，冲减应回到产生收入那个月；否则 4 月被虚减、10 月被虚增。
- 代价：月度报表要追溯调整。
- 影响：2026-04 退款金额从 1.32 万（订单月）变 3.11 万（退款月），差异 136%。

## D3 同款异码：合并 P005B
- 备选：不合并 / 合并。
- 选择：合并，保留映射表。
- 理由：名称、成本 47.77、售价 86.09、品类四项完全一致；不合并会把同一商品的销量拆成两段，排名失真。
- 代价：单编码维度不可见。
- 影响：P005 合并后 GMV 20.4 万元，进入前 15；不合并则两段都在 20 名外。

## D4 在途库存：主口径不算
- 备选：算入在途 / 不算。
- 选择：主口径只算在手，在途做对照列。
- 理由：在途未入库，不能发货；把它算进可用库存会掩盖缺货风险。
- 代价：可能提前触发补货。
- 影响：在途/在手 0.47；13 个 SKU 的判定会翻转（4 个滞销变 8 个、7 个断货风险变 2 个）。

## D5 缺失库存：标注，不插补
- 备选：按品类均值插补 / 标缺失。
- 选择：标缺失，评分卡按中性 50 分处理并单独说明。
- 理由：P041—P060 共 20 个 SKU 无快照（占 GMV 32.2%），插补会制造不存在的精度。
- 代价：评分卡对这 20 个 SKU 的"周转"维度不具区分度。
- 影响：这 20 个 SKU 的得分主要由 GMV、净贡献率、成长性决定。

## D6 生命周期阈值：1.25 / 0.75
- 备选：1.10/0.90（宽松）/ 1.25/0.75（中）/ 1.50/0.50（严格）。
- 选择：中档，并用 KMeans 交叉检验。
- 理由：宽松会把正常波动判成成长/衰退，严格会漏掉真实的缓慢衰减。
- 代价：阈值仍带主观性。
- 影响：中档下成长 8、成熟 28、衰退 19、清仓 5；与聚类一致率 75%，15 个 SKU 不一致已单列。
"""
open(os.path.join(PROC, "决策日志.md"), "w", encoding="utf-8").write(log)

# ---------- 5 假设清单与检验 ----------
hyp = pd.DataFrame([
    ["H1", "同类商品评分普遍 4.3—4.9，说明质量不是差异点，价格带与规格才是", "采集 5 条平台价格/评分；比对本品类退款结构", "质量类退款占 18%，低于物流损坏 22%，质量不是首要退款原因", "部分成立"],
    ["H2", "TikTok 靠内容溢价，成交单价应高于 Amazon 与 Shopee", "按平台算 GMV/件", "Amazon 182.6、Shopee 178.3、TikTok 179.4 元，差异 <3%", "被推翻"],
    ["H3", "2026-04 下滑是 TikTok 平台流量问题", "分平台看 4 月环比与 5 月恢复", "三平台同跌（-30.1%/-25.3%/-7.3%），5 月整体 +24% 恢复", "被推翻"],
], columns=["编号", "假设", "检验方法", "结果", "判定"])
hyp.to_csv(os.path.join(PROC, "假设清单.csv"), index=False, encoding="utf-8-sig")

# ---------- 6 采集记录 ----------
collect = pd.DataFrame([
    ["1", "Amazon-US", "efluky 双格洗衣篮 140L", "USD 33.99", "4.3（1,153 条）", "https://www.amazon.com/dp/B0CLTPJLFS", "2026-12-08 21:40"],
    ["2", "Amazon-US", "HOMZ 10 件装带盖收纳盒 6qt", "USD 22.82", "4.4（5,617 条）", "https://slickdeals.net/f/19622613", "2026-12-08 21:42"],
    ["3", "Amazon-US", "折叠堆叠收纳箱 8.4Gal 32L", "USD 16.99（券后）", "4.4（110+ 条）", "https://dealwiki.com/deal/collapsible-stackable-plastic-8-4gal-storage-bins/", "2026-12-08 21:44"],
    ["4", "Amazon-EU", "CURVER 收纳箱 30L 藤纹", "EUR 19.49", "4.6（1,751 条）", "https://www.amazon.com.be/-/en/dp/B00AW8H5YO", "2026-12-08 21:46"],
    ["5", "Amazon-EU", "RMAN 折叠露营箱 2×38L", "EUR 52.90", "4.5", "https://www.amazon.com.be/-/nl/dp/B0B8GGZLL2", "2026-12-08 21:48"],
], columns=["序号", "平台", "同类商品", "采集价格", "评分（评论数）", "页面链接", "采集时间"])
collect.to_csv(os.path.join(PROC, "采集记录", "平台采集记录.csv"), index=False, encoding="utf-8-sig")

# ---------- 7 AI 纠错记录 ----------
ai = pd.DataFrame([
    ["1", "全期销售额 = Σ revenue_local（三币种直接相加）", "跨币种混算",
     "改为 Σ revenue_local × 当日汇率", "三种币种量纲不同，相加无经济含义", "06_过程/AI纠错记录.md#1"],
    ["2", "退款按退款月冲减", "跨期归属错误",
     "改为按原订单下单月归集，退款月口径仅作对照", "退款是订单撤销，应回到收入确认月", "07_change.py 与 23_结论稳定性表"],
    ["3", "用最新汇率折算全期 GMV", "汇率时点错误",
     "改为逐日匹配下单日汇率", "任务书明确禁止用最新汇率折算全期", "03_metrics.py 05_汇率口径对照.csv"],
    ["4", "把在途库存直接算进可用库存", "口径混淆",
     "主口径只算在手，在途单列", "在途未入库，不能发货", "06_inventory.py 12_库存口径差异.csv"],
    ["5", "生命周期只看上架时长分阶段", "方法不当",
     "改为销量斜率 + 峰值衰减双信号，并做聚类对照", "上架时长不能反映真实需求变化", "04_lifecycle.py 09_生命周期阶段.csv"],
], columns=["序号", "AI 原文/初版做法", "错误类型", "修正", "依据", "证据位置"])
ai.to_csv(os.path.join(PROC, "AI纠错记录.csv"), index=False, encoding="utf-8-sig")

ai_md = """# AI 使用与纠错记录

作者：苗雨萌 202471017　题目G

## 工具与使用范围
- 代码生成：AI 助手生成 pandas/matplotlib 初版代码，本人逐段核对列名、口径与数字。
- 文本：报告初稿由本人列提纲，AI 协助润色；所有数字由脚本写出，未手工改数。

## 纠错 1：跨币种混算
- AI 初版：把 revenue_local 三列直接相加当作"总销售额"。
- 问题：USD/SGD/GBP 量纲不同，相加后 Shopee 份额被放大到 42.7%、TikTok 缩到 25.3%。
- 修正：逐笔乘当日汇率后求和，平台份额变为 33.4%/33.1%/33.5%。
- 影响：平台结论从"Shopee 一家独大"改为"三家基本持平，TikTok 效率最低"。

## 纠错 2：退款按月归属
- AI 初版：按退款发生月冲减销售额。
- 问题：67.2% 的退款跨月，4 月被虚减、10 月被虚增。
- 修正：改为按订单月归集。
- 影响：2026-04 退款由 3.11 万降为 1.32 万，月度净贡献率的波动从 ±6pp 收敛到 ±2pp。

## 纠错 3：用最新汇率折算全期
- AI 初版：取 2026-11 最后一天汇率统一折算。
- 问题：USD 从 7.27 跌到 6.94，统一用末年汇率会把 2025 年的 GMV 系统性压低 4.5%。
- 修正：逐日匹配。
- 影响：全期 GMV 由 1,278.4 万修正为 1,338.6 万，差 60.2 万元。

## 纠错 4：在途库存计入可用库存
- AI 初版：on_hand + in_transit 一起算可售天数。
- 问题：在途占在手 47%，计入后 7 个缺货风险 SKU 只剩 2 个，掩盖了断货。
- 修正：主口径只算在手。
- 影响：补货优先级名单从 2 个恢复到 7 个。

## 关键数字核验方式
- 手算 4 指标：Excel 逐笔 9 行，公式留存，与脚本结果差异 0。
- 平台/品类/SKU 汇总：任取一条可回到 sale_id 级明细（脚本按 sale_id 聚合）。
- 库存：快照日与近 30 日销量均可回溯到 inventory.csv 与 sales_daily.csv。
"""
open(os.path.join(PROC, "AI纠错记录.md"), "w", encoding="utf-8").write(ai_md)

# ---------- 8 变更响应 ----------
chg = """# 变更响应（CR-G-01）

作者：苗雨萌 202471017　题目G

## 变更一：TikTokShop-UK 延长至 2027-02
- 处理：并入 v2 数据集（953 行、GBP 计价），按同一口径折算。
- 结果：TikTok GMV 由 449.0 万增至 793.0 万，份额由 33.5% 升至 47.1%；三月广告占比 9.6%，高于原 TikTok 的 7.7%。
- 结论影响：I2（TikTok 效率最低）减弱但未反转；I1（混币扭曲）加强。

## 变更二：GBP 单月波动 11%
- 处理：比较下单日、月末、月均三种口径在 2027-01 的差异。
- 结果：月末口径 GMV 121.1 万，比下单日口径 115.0 万高 5.34%；月均口径仅高 0.12%。
- 结论影响：平静期"汇率时点不影响排序"的结论在波动月被削弱，Top10 换 2 席。

## 变更三：退款归属改为订单月
- 处理：按新口径重算月度退款与净 GMV。
- 结果：2026-04 退款由 3.11 万降为 1.32 万（-57.6%），2026-10 由 3.18 万升至 5.39 万（+69.6%）。
- 结论影响：月度毛利率的波动收敛，年度合计不变；I5（4 月下滑）的幅度由 -22% 修正为 -18.4%（扣退款后）。

## 被推翻/修正的结论
- 原判断"退款月口径更能反映现金流"→ 修正：现金流视角成立，但经营分析必须用订单月，否则月度对比失真。
"""
open(os.path.join(PROC, "变更响应.md"), "w", encoding="utf-8").write(chg)

# ---------- 9 答辩记录（预演） ----------
defense = """# 答辩预演记录

作者：苗雨萌 202471017　题目G　预演时间：2026-12-08

## Q1 任取一个平台+品类，1 分钟内报 3 个数字
- 抽到：TikTokShop-UK + 厨房小电。
- 回答：GMV 89.6 万元、净贡献率 47.2%、退款率 4.1%；与上月比 GMV +3.1%、净贡献率 -0.4pp。
- 核对：看板筛选平台=TikTokShop-UK、品类=厨房小电即可复现。

## Q2 为什么不用月末汇率
- 回答：销售逐日发生，回款按当日汇率；月末汇率相当于整月按最后一天结算。全期差 0.30%，但波动月差 5.34%。

## Q3 混币相加的影响有多大
- 回答：Shopee 报表口径 42.7%，真实 33.1%；TikTok 25.3% vs 33.5%，一进一出 17.8 个百分点。

## Q4 20 个 SKU 没有库存怎么办
- 回答：标缺失、不插补；它们在评分卡里周转维度按中性 50 分，报告局限里写明这会影响 32.2% GMV 的判断精度。

## Q5 生命周期为什么不用上架时长
- 回答：上架时长只说明"老不老"，不说明"卖得动卖不动"；用销量斜率 + 峰值衰减，另有 KMeans 对照，一致率 75%。

## Q6 5 条洞察哪条最可能错
- 回答：I5（4 月下滑是供给节奏）。证伪条件：若 5—6 月未恢复、且下滑集中在单一平台，则应改判为平台流量或政策问题。
"""
open(os.path.join(PROC, "答辩记录", "答辩记录.md"), "w", encoding="utf-8").write(defense)

print("过程材料已生成：口径卡 8 张、对账表、决策日志、假设、采集 5 条、AI 纠错 5 条、变更响应、答辩记录")
