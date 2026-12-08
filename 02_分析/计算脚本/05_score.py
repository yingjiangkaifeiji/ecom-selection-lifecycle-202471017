# -*- coding: utf-8 -*-
"""05_score.py  选品评分卡（6 维）+ 权重敏感性
作者：苗雨萌（202471017）  题目G
维度与权重：净GMV 25%、净贡献率 20%、广告效率 15%、退货率（逆向）15%、可售天数（适度）10%、成长性 15%
可售天数缺失的 20 个 SKU 不估算，按中性 50 分计并在结果中标注「库存数据缺失」
敏感性：对 6 个权重做 200 次 ±20% 随机扰动，看 Top10 名单稳定率
"""
import os
import pandas as pd
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MID = os.path.join(ROOT, "02_分析", "中间结果")
WEIGHTS = {"净GMV": 0.25, "净贡献率": 0.20, "广告效率": 0.15, "退货率": 0.15, "可售天数": 0.10, "成长性": 0.15}

sku = pd.read_csv(os.path.join(MID, "04_SKU汇总.csv"), encoding="utf-8-sig")
life = pd.read_csv(os.path.join(MID, "09_生命周期阶段.csv"), encoding="utf-8-sig")
inv = pd.read_csv(os.path.join(MID, "11_库存可售天数.csv"), encoding="utf-8-sig")

df = sku.merge(life[["SKU", "阶段", "近3月/前3月销量比"]], on="SKU", how="left")
df = df.merge(inv[["SKU", "可售天数_不计在途", "判定_不计在途", "库存金额"]], on="SKU", how="left")

# 广告效率：每 1 元广告带来的净贡献（剔除退款影响，避免与净贡献率重复惩罚）
df["广告效率"] = df["净贡献"] / df["广告"].replace(0, np.nan)


def mm(series, reverse=False):
    v = series.astype(float)
    lo, hi = v.min(), v.max()
    if hi == lo:
        return pd.Series(50.0, index=v.index)
    z = (v - lo) / (hi - lo) * 100
    return 100 - z if reverse else z


def shelf_score(d):
    """可售天数打分：15—90 天为健康区间；过短有断货风险，过长有滞销风险"""
    if pd.isna(d):
        return 50.0
    if d < 15:
        return max(0, d / 15 * 60)
    if d <= 90:
        return 100.0
    if d <= 180:
        return 100 - (d - 90) / 90 * 40
    return max(0, 60 - (d - 180) / 180 * 60)


df["S_净GMV"] = mm(df["GMV"]).round(1)
df["S_净贡献率"] = mm(df["净贡献率%"]).round(1)
df["S_广告效率"] = mm(df["广告效率"]).round(1)
df["S_退货率"] = mm(df["退款率%"], reverse=True).round(1)
df["S_可售天数"] = df["可售天数_不计在途"].apply(shelf_score).round(1)
df["S_成长性"] = mm(df["近3月/前3月销量比"]).round(1)

df["库存数据"] = np.where(df["可售天数_不计在途"].isna(), "缺失（不估算，按中性 50 分）", "有快照")
df["综合得分"] = sum(df["S_" + k] * w for k, w in WEIGHTS.items()).round(1)

df = df.sort_values("综合得分", ascending=False)


def decide(row):
    if row["状态"] == "停售":
        return "清仓"
    if row["综合得分"] >= 65 and row["阶段"] in ("成长", "成熟"):
        return "加码"
    if row["综合得分"] < 45 or row["净贡献率%"] < 30:
        return "收缩"
    return "维持"


df["动作"] = df.apply(decide, axis=1)
cols = ["SKU", "品类", "状态", "阶段", "GMV", "净贡献", "净贡献率%", "广告占比%", "退款率%", "广告效率",
        "可售天数_不计在途", "判定_不计在途", "库存数据", "S_净GMV", "S_净贡献率", "S_广告效率", "S_退货率",
        "S_可售天数", "S_成长性", "综合得分", "动作"]
df[cols].round(1).to_csv(os.path.join(MID, "15_选品评分卡.csv"), index=False, encoding="utf-8-sig")

# ---------- 权重敏感性 ----------
rng = np.random.default_rng(202471017)
base_top = set(df.nlargest(10, "综合得分")["SKU"])
rows = []
for i in range(200):
    w = {k: v * rng.uniform(0.8, 1.2) for k, v in WEIGHTS.items()}
    tot = sum(w.values())
    w = {k: v / tot for k, v in w.items()}
    score = sum(df["S_" + k] * v for k, v in w.items())
    top = set(df.assign(s=score).nlargest(10, "s")["SKU"])
    rows.append({"扰动次序": i + 1, "Top10重合数": len(base_top & top)})
sens = pd.DataFrame(rows)
sens.to_csv(os.path.join(MID, "16_权重敏感性.csv"), index=False, encoding="utf-8-sig")

# ---------- 分档汇总 ----------
act = df.groupby("动作").agg(SKU数=("SKU", "count"), GMV=("GMV", "sum"), 净贡献=("净贡献", "sum"))
act["GMV占比%"] = (act["GMV"] / act["GMV"].sum() * 100).round(1)
act["平均得分"] = df.groupby("动作")["综合得分"].mean().round(1)
act.round(0).to_csv(os.path.join(MID, "17_动作分档.csv"), encoding="utf-8-sig")

print("动作分布：\n", act.round(1).to_string())
print(f"\nTop10 在 200 次权重扰动下的平均重合数：{sens['Top10重合数'].mean():.1f}/10，"
      f"最低 {sens['Top10重合数'].min()}/10；完全不变的比例 {(sens['Top10重合数']==10).mean()*100:.0f}%")
print("\nTop10：\n", df.head(10)[["SKU", "阶段", "综合得分", "净贡献率%", "动作"]].round(1).to_string(index=False))
print("\n低分（<45）：\n", df.tail(8)[["SKU", "阶段", "综合得分", "净贡献率%", "广告占比%", "动作"]].round(1).to_string(index=False))
