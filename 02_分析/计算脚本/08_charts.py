# -*- coding: utf-8 -*-
"""08_charts.py  分析图（图3—图8）：平台、生命周期、退款与广告、混币扭曲、库存口径、变更后份额
作者：苗雨萌（202471017）  题目G
规格：PNG、150 dpi、宽 ≥1200 px、白底、蓝/橙/灰三色、图内中文标题含口径与时间范围
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import pandas as pd
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MID = os.path.join(ROOT, "02_分析", "中间结果")
OUT = os.path.join(MID, "charts")
os.makedirs(OUT, exist_ok=True)

fm.fontManager.addfont("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
plt.rcParams["font.sans-serif"] = ["Noto Sans CJK JP", "Noto Sans CJK SC"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 10.5
plt.rcParams["axes.edgecolor"] = "#888888"
BLUE, ORANGE, GREY, RED = "#2F5D8C", "#D08A3E", "#9AA5B1", "#B23B3B"


def save(fig, name):
    path = os.path.join(OUT, name)
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved", name, f"{os.path.getsize(path)/1024:.0f} KB")


plat = pd.read_csv(os.path.join(MID, "02_平台汇总.csv"), encoding="utf-8-sig")
life = pd.read_csv(os.path.join(MID, "09_生命周期阶段.csv"), encoding="utf-8-sig")
sku = pd.read_csv(os.path.join(MID, "04_SKU汇总.csv"), encoding="utf-8-sig")
mis = pd.read_csv(os.path.join(MID, "07_混币报表扭曲.csv"), encoding="utf-8-sig")
inv = pd.read_csv(os.path.join(MID, "11_库存可售天数.csv"), encoding="utf-8-sig")
chg = pd.read_csv(os.path.join(MID, "18_变更后平台对比.csv"), encoding="utf-8-sig", index_col=0)
mon = pd.read_csv(os.path.join(MID, "01_月度指标.csv"), encoding="utf-8-sig")

# ---------- 图3 三平台 GMV 与净贡献率 ----------
fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.9), gridspec_kw={"width_ratios": [1, 1.15]})
ax = axes[0]
x = np.arange(len(plat))
ax.bar(x, plat["GMV"] / 1e4, width=0.5, color=BLUE)
for i, v in enumerate(plat["GMV"] / 1e4):
    ax.text(i, v + 8, f"{v:.0f}", ha="center", fontsize=10)
ax.set_xticks(x, [p.replace("-", "\n") for p in plat["平台"]], fontsize=8.5)
ax.set_ylabel("GMV（万元，下单日汇率）")
ax.set_ylim(0, 520)
ax.set_title("(a) 折算 GMV", fontsize=10)
ax.grid(axis="y", ls=":", alpha=0.5); ax.set_axisbelow(True)

ax = axes[1]
ax.bar(x - 0.19, plat["净贡献率%"], 0.38, color=ORANGE, label="净贡献率（%）")
ax.bar(x + 0.19, plat["广告占比%"], 0.38, color=GREY, label="广告占比（%）")
for i in range(len(plat)):
    ax.text(i - 0.19, plat["净贡献率%"].iloc[i] + 0.5, f"{plat['净贡献率%'].iloc[i]:.1f}", ha="center", fontsize=9)
    ax.text(i + 0.19, plat["广告占比%"].iloc[i] + 0.5, f"{plat['广告占比%'].iloc[i]:.1f}", ha="center", fontsize=9)
ax.set_xticks(x, [p.replace("-", "\n") for p in plat["平台"]], fontsize=8.5)
ax.set_ylabel("百分比（%）"); ax.set_ylim(0, 60)
ax.set_title("(b) 净贡献率与广告占比", fontsize=10)
ax.legend(frameon=False, fontsize=8.5, loc="upper right")
ax.grid(axis="y", ls=":", alpha=0.5); ax.set_axisbelow(True)
fig.suptitle("图3 三平台折算 GMV 与效率对比（2025-06—2026-11，60 个 SKU）", y=1.03, fontsize=11)
save(fig, "图3_三平台GMV与净贡献率.png")

# ---------- 图4 生命周期阶段分布 ----------
order = ["导入", "成长", "成熟", "衰退", "清仓"]
cnt = life["阶段"].value_counts().reindex(order).fillna(0).astype(int)
gmv = life.merge(sku[["SKU", "GMV"]], on="SKU", how="left").groupby("阶段")["GMV"].sum().reindex(order).fillna(0) / 1e4
fig, ax = plt.subplots(figsize=(8.6, 4.0))
x = np.arange(len(order))
b1 = ax.bar(x - 0.19, cnt.values, width=0.38, color=BLUE, label="SKU 数（个）")
ax.set_ylabel("SKU 数（个）")
for i, v in enumerate(cnt.values):
    ax.text(i - 0.19, v + 0.5, str(int(v)), ha="center", fontsize=10)
ax2 = ax.twinx()
b2 = ax2.bar(x + 0.19, gmv.values, width=0.38, color=GREY, label="GMV（万元）")
ax2.set_ylabel("GMV（万元）")
for i, v in enumerate(gmv.values):
    ax2.text(i + 0.19, v + 8, f"{v:.0f}", ha="center", fontsize=9, color="#555555")
ax.set_xticks(x, order)
ax.axvspan(-0.5, 0.5, color="#F3F5F8", zorder=0)
ax.text(0, 1.2, "无样本", ha="center", fontsize=9, color="#777777")
ax.set_title("图4 商品生命周期阶段分布（规则法，60 个 SKU，2025-06—2026-11）", pad=10)
ax.legend([b1, b2], ["SKU 数（个）", "GMV（万元）"], loc="upper right", frameon=False, fontsize=9)
ax.grid(axis="y", ls=":", alpha=0.5); ax.set_axisbelow(True)
save(fig, "图4_生命周期阶段分布.png")

# ---------- 图5 退款率与广告占比 ----------
fig, axes = plt.subplots(1, 2, figsize=(9.4, 3.9), gridspec_kw={"width_ratios": [1, 1]})
ax = axes[0]
x = np.arange(len(plat))
ax.bar(x - 0.19, plat["退款率%"], 0.38, color=GREY, label="退款率（%）")
ax.bar(x + 0.19, plat["广告占比%"], 0.38, color=ORANGE, label="广告占比（%）")
for i in range(len(plat)):
    ax.text(i - 0.19, plat["退款率%"].iloc[i] + 0.1, f"{plat['退款率%'].iloc[i]:.1f}", ha="center", fontsize=9)
    ax.text(i + 0.19, plat["广告占比%"].iloc[i] + 0.1, f"{plat['广告占比%'].iloc[i]:.1f}", ha="center", fontsize=9)
ax.set_xticks(x, [p.replace("-", "\n") for p in plat["平台"]], fontsize=8.5)
ax.set_ylabel("百分比（%）")
ax.set_title("(a) 分平台：退款率 vs 广告占比", fontsize=10)
ax.legend(frameon=False, fontsize=8.5); ax.grid(axis="y", ls=":", alpha=0.5); ax.set_axisbelow(True)

ax = axes[1]
cat = sku.groupby("品类").agg(GMV=("GMV", "sum"), 退款件=("退款件数", "sum"), 件=("件数", "sum"), 广告=("广告", "sum"))
cat["退款率%"] = (cat["退款件"] / cat["件"] * 100).round(2)
cat["广告占比%"] = (cat["广告"] / cat["GMV"] * 100).round(2)
x = np.arange(len(cat))
ax.bar(x - 0.19, cat["退款率%"], 0.38, color=GREY)
ax.bar(x + 0.19, cat["广告占比%"], 0.38, color=ORANGE)
for i in range(len(cat)):
    ax.text(i - 0.19, cat["退款率%"].iloc[i] + 0.1, f"{cat['退款率%'].iloc[i]:.1f}", ha="center", fontsize=8.5)
    ax.text(i + 0.19, cat["广告占比%"].iloc[i] + 0.1, f"{cat['广告占比%'].iloc[i]:.1f}", ha="center", fontsize=8.5)
ax.set_xticks(x, [c[:4] for c in cat.index], fontsize=8.5)
ax.set_title("(b) 分品类：退款率 vs 广告占比", fontsize=10)
ax.grid(axis="y", ls=":", alpha=0.5); ax.set_axisbelow(True)
fig.suptitle("图5 退款率与广告占比对比（2025-06—2026-11，退款按订单月归集）", y=1.02, fontsize=11)
save(fig, "图5_退款率与广告占比.png")

# ---------- 图6 混币报表扭曲 ----------
fig, ax = plt.subplots(figsize=(8.4, 3.8))
x = np.arange(len(mis))
ax.bar(x - 0.19, mis["报表口径份额%"], 0.38, color=GREY, label="报表口径：本币金额直接相加")
ax.bar(x + 0.19, mis["真实份额%"], 0.38, color=BLUE, label="折算后：人民币 GMV 份额")
for i in range(len(mis)):
    ax.text(i - 0.19, mis["报表口径份额%"].iloc[i] + 0.7, f"{mis['报表口径份额%'].iloc[i]:.1f}%", ha="center", fontsize=9.5)
    ax.text(i + 0.19, mis["真实份额%"].iloc[i] + 0.7, f"{mis['真实份额%'].iloc[i]:.1f}%", ha="center", fontsize=9.5)
    ax.annotate(f"{mis['份额偏差（百分点）'].iloc[i]:+.1f}pp", xy=(i, max(mis["报表口径份额%"].iloc[i], mis["真实份额%"].iloc[i]) + 4),
                ha="center", fontsize=9, color=RED)
ax.set_xticks(x, mis["平台"])
ax.set_ylabel("份额（%）"); ax.set_ylim(0, 55)
ax.set_title("图6 混币相加造成的平台份额误判（2025-06—2026-11）", pad=10)
ax.legend(frameon=False, fontsize=9); ax.grid(axis="y", ls=":", alpha=0.5); ax.set_axisbelow(True)
save(fig, "图6_混币报表扭曲.png")

# ---------- 图7 库存两口径 ----------
top = inv.sort_values("可售天数_不计在途", ascending=False).head(14).iloc[::-1]
fig, ax = plt.subplots(figsize=(8.6, 5.0))
y = np.arange(len(top))
ax.barh(y - 0.19, top["可售天数_不计在途"], height=0.38, color=BLUE, label="不计在途")
ax.barh(y + 0.19, top["可售天数_计入在途"], height=0.38, color=ORANGE, label="计入在途")
ax.axvline(90, color=GREY, ls="--", lw=1)
ax.axvline(180, color=RED, ls="--", lw=1)
ax.text(92, -0.9, "90 天", fontsize=8, color="#666"); ax.text(182, -0.9, "180 天", fontsize=8, color=RED)
ax.set_yticks(y, top["SKU"])
ax.set_xlabel("可售天数（天）")
ax.set_title("图7 库存可售天数两种口径（最近快照 2026-11-22，Top14 滞销候选）", pad=10)
ax.legend(frameon=False, fontsize=9, loc="lower right")
ax.grid(axis="x", ls=":", alpha=0.5); ax.set_axisbelow(True)
save(fig, "图7_库存两口径可售天数.png")

# ---------- 图8 变更后平台份额 ----------
fig, ax = plt.subplots(figsize=(8.2, 3.7))
x = np.arange(len(chg))
ax.bar(x - 0.19, chg["v1_GMV份额%"], 0.38, color=GREY, label="v1：2025-06—2026-11")
ax.bar(x + 0.19, chg["v2_GMV份额%"], 0.38, color=BLUE, label="v2：TikTok 延长至 2027-02")
for i in range(len(chg)):
    ax.text(i - 0.19, chg["v1_GMV份额%"].iloc[i] + 0.8, f"{chg['v1_GMV份额%'].iloc[i]:.1f}%", ha="center", fontsize=9.5)
    ax.text(i + 0.19, chg["v2_GMV份额%"].iloc[i] + 0.8, f"{chg['v2_GMV份额%'].iloc[i]:.1f}%", ha="center", fontsize=9.5)
ax.set_xticks(x, chg.index)
ax.set_ylabel("GMV 份额（%）"); ax.set_ylim(0, 55)
ax.set_title("图8 扩期前后平台 GMV 份额（变更单 CR-G-01）", pad=10)
ax.legend(frameon=False, fontsize=9); ax.grid(axis="y", ls=":", alpha=0.5); ax.set_axisbelow(True)
save(fig, "图8_变更前后平台份额.png")

# ---------- 附：月度趋势（备用，报告未引用则不入包） ----------
fig, ax = plt.subplots(figsize=(8.8, 3.6))
ax.plot(mon["m"], mon["GMV"] / 1e4, "-o", color=BLUE, ms=3.5, lw=1.8, label="折算 GMV（万元）")
ax.set_ylabel("GMV（万元）")
ax.set_title("图A 月度折算 GMV（2025-06—2026-11，下单日汇率）", pad=8)
ax.set_xticks(mon["m"][::2]); ax.tick_params(axis="x", labelsize=8, rotation=45)
ax.grid(axis="y", ls=":", alpha=0.5); ax.set_axisbelow(True)
save(fig, "图A_月度GMV.png")
