# -*- coding: utf-8 -*-
"""03_metrics.py  月度/平台/品类/SKU 四层指标，含汇率三口径与退款两口径对照
作者：苗雨萌（202471017）  题目G
约定：GMV 一律为人民币、下单日汇率；净贡献 = GMV - 商品成本 - 广告 - 退款金额
"""
import os
import pandas as pd
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CLEAN = os.path.join(ROOT, "01_数据", "清洗后数据")
MID = os.path.join(ROOT, "02_分析", "中间结果")

s = pd.read_csv(os.path.join(CLEAN, "sales_clean.csv"), encoding="utf-8-sig", parse_dates=["date"])
f = pd.read_csv(os.path.join(CLEAN, "fx_clean.csv"), encoding="utf-8-sig", parse_dates=["date"])
r = pd.read_csv(os.path.join(CLEAN, "returns_clean.csv"), encoding="utf-8-sig", parse_dates=["order_date", "return_date"])
p = pd.read_csv(os.path.join(CLEAN, "products_clean.csv"), encoding="utf-8-sig")

cost_map = p.set_index("product_id")["cost_cny"]
cat_map = p.set_index("product_id")["category"]
status_map = p.set_index("product_id")["status"]

s["m"] = s["date"].dt.to_period("M").astype(str)
f["m"] = f["date"].dt.to_period("M").astype(str)

# 三种汇率：下单日 / 月末 / 当月均值
me = f.sort_values("date").groupby(["m", "currency"])["rate_to_cny"].last().rename("rate_me").reset_index()
av = f.groupby(["m", "currency"])["rate_to_cny"].mean().rename("rate_avg").reset_index()
s = s.merge(f[["date", "currency", "rate_to_cny"]], on=["date", "currency"], how="left")
s = s.merge(me, on=["m", "currency"], how="left").merge(av, on=["m", "currency"], how="left")

s["gmv"] = s["revenue_local"] * s["rate_to_cny"]
s["gmv_me"] = s["revenue_local"] * s["rate_me"]
s["gmv_avg"] = s["revenue_local"] * s["rate_avg"]
s["ad"] = s["ad_spend_local"] * s["rate_to_cny"]
s["cost"] = s["units"] * s["product_id"].map(cost_map)

# 退款折算到人民币：用原销售行的本地单价 × 原下单日汇率
rr = r.merge(s[["sale_id", "unit_price_local", "currency", "rate_to_cny", "platform", "product_id_std"]],
             on="sale_id", how="left", suffixes=("", "_sale"))
rr["category"] = rr["product_id_std"].map(cat_map)
rr["refund_cny"] = rr["units"] * rr["unit_price_local"] * rr["rate_to_cny"]

# ---------- 1 汇率口径对照 ----------
cmp = pd.DataFrame([
    {"口径": "下单日汇率", "全期GMV_CNY": s["gmv"].sum()},
    {"口径": "月末汇率", "全期GMV_CNY": s["gmv_me"].sum()},
    {"口径": "当月均值汇率", "全期GMV_CNY": s["gmv_avg"].sum()},
])
base = cmp.loc[0, "全期GMV_CNY"]
cmp["与下单日差异%"] = ((cmp["全期GMV_CNY"] / base - 1) * 100).round(2)
top_daily = set(s.groupby("product_id_std")["gmv"].sum().nlargest(10).index)
top_me = set(s.groupby("product_id_std")["gmv_me"].sum().nlargest(10).index)
top_avg = set(s.groupby("product_id_std")["gmv_avg"].sum().nlargest(10).index)
cmp["Top10与下单日重合数"] = [10, len(top_daily & top_me), len(top_daily & top_avg)]
cmp["全期GMV_CNY"] = cmp["全期GMV_CNY"].round(0)
cmp.to_csv(os.path.join(MID, "05_汇率口径对照.csv"), index=False, encoding="utf-8-sig")

# ---------- 2 混币报表扭曲（平台本地金额相加 vs 折算） ----------
plat_local = s.groupby("platform")["revenue_local"].sum()
plat_gmv = s.groupby("platform")["gmv"].sum()
mis = pd.DataFrame({"平台": plat_local.index,
                    "本币金额（报表原样相加）": plat_local.values.round(0),
                    "报表口径份额%": (plat_local / plat_local.sum() * 100).round(1).values,
                    "折算GMV_CNY": plat_gmv.values.round(0),
                    "真实份额%": (plat_gmv / plat_gmv.sum() * 100).round(1).values})
mis["份额偏差（百分点）"] = (mis["真实份额%"] - mis["报表口径份额%"]).round(1)
mis.to_csv(os.path.join(MID, "07_混币报表扭曲.csv"), index=False, encoding="utf-8-sig")

# ---------- 3 月度指标 ----------
m = s.groupby("m").agg(GMV=("gmv", "sum"), 件数=("units", "sum"), 广告=("ad", "sum"), 成本=("cost", "sum"))
m["毛利"] = m["GMV"] - m["成本"]
m["净贡献"] = m["毛利"] - m["广告"]
m["退款_订单月"] = rr.groupby("order_month")["refund_cny"].sum().reindex(m.index).fillna(0)
m["退款_退款月"] = rr.groupby("return_month")["refund_cny"].sum().reindex(m.index).fillna(0)
m["净贡献_扣退款"] = m["净贡献"] - m["退款_订单月"]
m["单价"] = (m["GMV"] / m["件数"]).round(1)
m["毛利率%"] = (m["毛利"] / m["GMV"] * 100).round(2)
m["广告占比%"] = (m["广告"] / m["GMV"] * 100).round(2)
m["净贡献率%"] = (m["净贡献_扣退款"] / m["GMV"] * 100).round(2)
m["退款率%"] = (rr.groupby("order_month")["units"].sum().reindex(m.index).fillna(0) / m["件数"] * 100).round(2)
m.round(2).to_csv(os.path.join(MID, "01_月度指标.csv"), encoding="utf-8-sig")

# ---------- 4 平台 / 品类 / SKU ----------
def agg_table(key_col, index_name):
    g = s.groupby(key_col).agg(GMV=("gmv", "sum"), 件数=("units", "sum"), 广告=("ad", "sum"), 成本=("cost", "sum"))
    g["退款金额"] = rr.groupby(key_col)["refund_cny"].sum().reindex(g.index).fillna(0)
    g["退款件数"] = rr.groupby(key_col)["units"].sum().reindex(g.index).fillna(0)
    g["毛利"] = g["GMV"] - g["成本"]
    g["净贡献"] = g["毛利"] - g["广告"] - g["退款金额"]
    g["毛利率%"] = (g["毛利"] / g["GMV"] * 100).round(2)
    g["广告占比%"] = (g["广告"] / g["GMV"] * 100).round(2)
    g["退款率%"] = (g["退款件数"] / g["件数"] * 100).round(2)
    g["净贡献率%"] = (g["净贡献"] / g["GMV"] * 100).round(2)
    g["单件净贡献"] = (g["净贡献"] / g["件数"]).round(1)
    g["GMV占比%"] = (g["GMV"] / g["GMV"].sum() * 100).round(1)
    g.index.name = index_name
    return g.reset_index()

plt = agg_table("platform", "平台")
plt.to_csv(os.path.join(MID, "02_平台汇总.csv"), index=False, encoding="utf-8-sig")

s["category"] = s["product_id"].map(cat_map)
cat = agg_table("category", "品类")
cat.to_csv(os.path.join(MID, "03_品类汇总.csv"), index=False, encoding="utf-8-sig")

sku = agg_table("product_id_std", "SKU")
sku["品类"] = sku["SKU"].map(cat_map)
sku["状态"] = sku["SKU"].map(status_map)
sku = sku.sort_values("GMV", ascending=False)
sku.round(2).to_csv(os.path.join(MID, "04_SKU汇总.csv"), index=False, encoding="utf-8-sig")

# ---------- 5 退款结构 ----------
rr["金额"] = rr["refund_cny"]
by_reason = rr.groupby("reason_std").agg(件数=("units", "sum"), 金额=("金额", "sum"))
by_reason["件占比%"] = (by_reason["件数"] / by_reason["件数"].sum() * 100).round(1)
by_reason["金额占比%"] = (by_reason["金额"] / by_reason["金额"].sum() * 100).round(1)
by_reason = by_reason.reset_index().rename(columns={"reason_std": "原因"})
by_reason.to_csv(os.path.join(MID, "06_退款原因.csv"), index=False, encoding="utf-8-sig")

# ---------- 6 关键结论数字 ----------
kpi = {
    "全期GMV_万元": round(s["gmv"].sum() / 1e4, 1),
    "全期退款金额_万元": round(rr["refund_cny"].sum() / 1e4, 1),
    "退款金额占GMV%": round(rr["refund_cny"].sum() / s["gmv"].sum() * 100, 2),
    "广告占GMV%": round(s["ad"].sum() / s["gmv"].sum() * 100, 2),
    "毛利率%": round((s["gmv"].sum() - s["cost"].sum()) / s["gmv"].sum() * 100, 2),
    "净贡献率%": round((s["gmv"].sum() - s["cost"].sum() - s["ad"].sum() - rr["refund_cny"].sum()) / s["gmv"].sum() * 100, 2),
    "首月GMV": round(m["GMV"].iloc[0], 0), "末月GMV": round(m["GMV"].iloc[-1], 0),
    "GMV首末变化%": round((m["GMV"].iloc[-1] / m["GMV"].iloc[0] - 1) * 100, 1),
    "件数首末变化%": round((m["件数"].iloc[-1] / m["件数"].iloc[0] - 1) * 100, 1),
    "单价首末变化%": round((m["单价"].iloc[-1] / m["单价"].iloc[0] - 1) * 100, 1),
}
pd.DataFrame([kpi]).T.rename(columns={0: "值"}).to_csv(os.path.join(MID, "00_核心指标.csv"), encoding="utf-8-sig")
print(pd.Series(kpi).to_string())
print("\n平台：\n", plt[["平台", "GMV", "净贡献率%", "广告占比%", "单件净贡献"]].round(1).to_string(index=False))
print("\n混币扭曲：\n", mis.to_string(index=False))
print("\n汇率口径：\n", cmp.to_string(index=False))
