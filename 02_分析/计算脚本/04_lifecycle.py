# -*- coding: utf-8 -*-
"""04_lifecycle.py  商品生命周期划分：规则法 + KMeans 交叉检验
作者：苗雨萌（202471017）  题目G
规则：
  · 清仓：products.status = 停售（不再补货，剩余库存清完为止）
  · 导入：上架日期晚于「数据末月 - 12 个月」（本数据集无此样本）
  · 成长：近 3 月销量 / 前 3 月销量 ≥ 1.25，且近 3 月 GMV 不低于峰值 3 月的 80%
  · 衰退：近 3 月销量 / 前 3 月销量 ≤ 0.75，或近 3 月 GMV 低于峰值 3 月的 50%
  · 成熟：其余（销量平稳、仍在峰值附近）
"""
import os
import pandas as pd
import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CLEAN = os.path.join(ROOT, "01_数据", "清洗后数据")
MID = os.path.join(ROOT, "02_分析", "中间结果")

s = pd.read_csv(os.path.join(CLEAN, "sales_clean.csv"), encoding="utf-8-sig", parse_dates=["date"])
f = pd.read_csv(os.path.join(CLEAN, "fx_clean.csv"), encoding="utf-8-sig", parse_dates=["date"])
p = pd.read_csv(os.path.join(CLEAN, "products_clean.csv"), encoding="utf-8-sig", parse_dates=["launch_date"])
s = s.merge(f[["date", "currency", "rate_to_cny"]], on=["date", "currency"], how="left")
s["gmv"] = s["revenue_local"] * s["rate_to_cny"]
s["m"] = s["date"].dt.to_period("M").astype(str)

units_m = s.pivot_table(index="m", columns="product_id_std", values="units", aggfunc="sum").fillna(0)
gmv_m = s.pivot_table(index="m", columns="product_id_std", values="gmv", aggfunc="sum").fillna(0)
units_m.to_csv(os.path.join(MID, "08_月度件数矩阵.csv"), encoding="utf-8-sig")

last3_u = units_m.iloc[-3:].mean()
prev3_u = units_m.iloc[-6:-3].mean()
ratio = (last3_u / prev3_u.replace(0, np.nan)).round(2)
peak3 = gmv_m.rolling(3).sum().max()
last3_g = gmv_m.iloc[-3:].sum()
decay = (last3_g / peak3.replace(0, np.nan)).round(2)
first_month = units_m.apply(lambda c: c[c > 0].index.min() if (c > 0).any() else None)
peak_month = gmv_m.idxmax()
status = p.set_index("product_id")["status"]

cutoff = (pd.Timestamp(s["date"].max()).to_period("M") - 12).strftime("%Y-%m")

rows = []
for sku in units_m.columns:
    if status.get(sku) == "停售":
        stage = "清仓"
    elif first_month[sku] is not None and first_month[sku] > cutoff:
        stage = "导入"
    elif pd.notna(ratio[sku]) and ratio[sku] >= 1.25 and decay[sku] >= 0.8:
        stage = "成长"
    elif (pd.notna(ratio[sku]) and ratio[sku] <= 0.75) or (pd.notna(decay[sku]) and decay[sku] <= 0.5):
        stage = "衰退"
    else:
        stage = "成熟"
    rows.append({"SKU": sku, "状态": status.get(sku), "首销月": first_month[sku], "峰值月": peak_month[sku],
                 "近3月/前3月销量比": ratio[sku], "近3月GMV/峰值3月GMV": decay[sku], "阶段": stage})

life = pd.DataFrame(rows)

# ---------- KMeans 交叉检验（不参与规则制定，只检验划分是否自洽） ----------
feat = life[["近3月/前3月销量比", "近3月GMV/峰值3月GMV"]].fillna(life[["近3月/前3月销量比", "近3月GMV/峰值3月GMV"]].median())
X = StandardScaler().fit_transform(feat.values)
km = KMeans(n_clusters=3, n_init=10, random_state=202471017).fit(X)
life["聚类"] = km.labels_
# 把聚类标签映射到阶段：按簇中心衰减程度排序
centers = pd.DataFrame(km.cluster_centers_, columns=["销量比", "衰减"]).assign(label=range(3)).sort_values("衰减")
mapping = {row.label: name for row, name in zip(centers.itertuples(), ["衰退", "成熟", "成长"])}
life["聚类阶段"] = life["聚类"].map(mapping)
match = (life["阶段"] == life["聚类阶段"]).mean()

life = life.merge(p[["product_id", "category", "product_name"]].rename(columns={"product_id": "SKU"}),
                  on="SKU", how="left")
life = life.sort_values(["阶段", "SKU"])
life.round(2).to_csv(os.path.join(MID, "09_生命周期阶段.csv"), index=False, encoding="utf-8-sig")

dist = life["阶段"].value_counts().reindex(["导入", "成长", "成熟", "衰退", "清仓"]).fillna(0).astype(int)
dist.rename("SKU数").to_frame().to_csv(os.path.join(MID, "10_阶段分布.csv"), encoding="utf-8-sig")
print(dist.to_string())
print(f"\n规则法与 KMeans 一致率：{match*100:.1f}%（有 {int((life['阶段']!=life['聚类阶段']).sum())} 个 SKU 不一致，见结果表）")
print("\n衰退清单：", life[life["阶段"] == "衰退"]["SKU"].tolist())
print("成长清单：", life[life["阶段"] == "成长"]["SKU"].tolist())
