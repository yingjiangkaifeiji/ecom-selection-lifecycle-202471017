# -*- coding: utf-8 -*-
"""07_change.py  变更单 CR-G-01 响应：TikTok 扩期、GBP 单月波动、退款归属调整
作者：苗雨萌（202471017）  题目G
产物：11—14 号中间结果 + 结论稳定性表
"""
import os
import pandas as pd
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CLEAN = os.path.join(ROOT, "01_数据", "清洗后数据")
RAW = os.path.join(ROOT, "01_数据", "原始数据")
MID = os.path.join(ROOT, "02_分析", "中间结果")

s = pd.read_csv(os.path.join(CLEAN, "sales_clean.csv"), encoding="utf-8-sig", parse_dates=["date"])
f = pd.read_csv(os.path.join(CLEAN, "fx_clean.csv"), encoding="utf-8-sig", parse_dates=["date"])
p = pd.read_csv(os.path.join(CLEAN, "products_clean.csv"), encoding="utf-8-sig")
r = pd.read_csv(os.path.join(CLEAN, "returns_clean.csv"), encoding="utf-8-sig", parse_dates=["order_date", "return_date"])
ext = pd.read_csv(os.path.join(RAW, "sales_daily_tiktok_ext.csv"), encoding="utf-8-sig", parse_dates=["date"])
fx2 = pd.read_csv(os.path.join(RAW, "fx_rates_ext.csv"), encoding="utf-8-sig", parse_dates=["date"])

cost_map = p.set_index("product_id")["cost_cny"]
s = s.merge(f[["date", "currency", "rate_to_cny"]], on=["date", "currency"], how="left")
s["gmv"] = s["revenue_local"] * s["rate_to_cny"]
s["ad"] = s["ad_spend_local"] * s["rate_to_cny"]
s["cost"] = s["units"] * s["product_id"].map(cost_map)
s["m"] = s["date"].dt.to_period("M").astype(str)

ext = ext.merge(fx2[["date", "currency", "rate_to_cny"]], on=["date", "currency"], how="left")
ext["gmv"] = ext["revenue_local"] * ext["rate_to_cny"]
ext["ad"] = ext["ad_spend_local"] * ext["rate_to_cny"]
ext["cost"] = ext["units"] * ext["product_id"].map(cost_map)
ext["m"] = ext["date"].dt.to_period("M").astype(str)

rr = r.merge(s[["sale_id", "unit_price_local", "rate_to_cny"]], on="sale_id", how="left", suffixes=("", "_sale"))
rr["refund"] = rr["units"] * rr["unit_price_local"] * rr["rate_to_cny"]
refund_plat = rr.groupby("platform")["refund"].sum()

v1_plat = s.groupby("platform").agg(GMV=("gmv", "sum"), 广告=("ad", "sum"), 成本=("cost", "sum"), 件=("units", "sum"))
v1_plat["退款"] = refund_plat.reindex(v1_plat.index).fillna(0)
v1_plat["净贡献"] = v1_plat["GMV"] - v1_plat["广告"] - v1_plat["成本"] - v1_plat["退款"]
v1_plat["净贡献率%"] = (v1_plat["净贡献"] / v1_plat["GMV"] * 100).round(2)
v1_plat["GMV份额%"] = (v1_plat["GMV"] / v1_plat["GMV"].sum() * 100).round(1)
v1_plat["广告占比%"] = (v1_plat["广告"] / v1_plat["GMV"] * 100).round(2)

ext_sum = pd.Series({"GMV": ext["gmv"].sum(), "广告": ext["ad"].sum(), "成本": ext["cost"].sum(),
                     "件": ext["units"].sum(), "退款": 0.0})
ext_sum["净贡献"] = ext_sum["GMV"] - ext_sum["广告"] - ext_sum["成本"]  # 扩期未发退货数据，按 0 计，净贡献率略高估

v2 = v1_plat.copy()
for k in ["GMV", "广告", "成本", "件", "退款", "净贡献"]:
    v2.loc["TikTokShop-UK", k] += ext_sum[k]
v2["净贡献率%"] = (v2["净贡献"] / v2["GMV"] * 100).round(2)
v2["GMV份额%"] = (v2["GMV"] / v2["GMV"].sum() * 100).round(1)
v2["广告占比%"] = (v2["广告"] / v2["GMV"] * 100).round(2)

cmp = pd.concat([v1_plat.add_prefix("v1_"), v2.add_prefix("v2_")], axis=1)
cmp.round(1).to_csv(os.path.join(MID, "18_变更后平台对比.csv"), encoding="utf-8-sig")

ext_month = ext.groupby("m").agg(GMV=("gmv", "sum"), 件=("units", "sum"), 广告=("ad", "sum"), 成本=("cost", "sum"))
ext_month["净贡献"] = ext_month["GMV"] - ext_month["广告"] - ext_month["成本"]
ext_month["净贡献率%"] = (ext_month["净贡献"] / ext_month["GMV"] * 100).round(1)
ext_month["广告占比%"] = (ext_month["广告"] / ext_month["GMV"] * 100).round(1)
ext_month.round(0).to_csv(os.path.join(MID, "19_TikTok扩期三月.csv"), encoding="utf-8-sig")

# ---------- 变更二：GBP 单月波动 ----------
gbp = fx2[fx2["currency"] == "GBP"].set_index("date")["rate_to_cny"]
jan = gbp["2027-01-01":"2027-01-31"]
jan_sales = ext[ext["m"] == "2027-01"]
r_daily = jan_sales["gmv"].sum()
r_me = (jan_sales["revenue_local"] * jan.iloc[-1]).sum()
r_avg = (jan_sales["revenue_local"] * jan.mean()).sum()
fx_effect = pd.DataFrame([
    {"口径": "下单日汇率", "2027-01_TikTok_GMV_CNY": round(r_daily, 0)},
    {"口径": "月末汇率", "2027-01_TikTok_GMV_CNY": round(r_me, 0)},
    {"口径": "当月均值汇率", "2027-01_TikTok_GMV_CNY": round(r_avg, 0)},
])
base = fx_effect.loc[0, "2027-01_TikTok_GMV_CNY"]
fx_effect["与下单日差异%"] = ((fx_effect["2027-01_TikTok_GMV_CNY"] / base - 1) * 100).round(2)
fx_effect.to_csv(os.path.join(MID, "20_GBP波动影响.csv"), index=False, encoding="utf-8-sig")

# 排序影响（扩期后全量）
allsku = pd.concat([s[["product_id_std", "gmv"]], ext.rename(columns={"product_id": "product_id_std"})[["product_id_std", "gmv"]]])
top_v1 = s.groupby("product_id_std")["gmv"].sum().nlargest(10)
top_v2 = allsku.groupby("product_id_std")["gmv"].sum().nlargest(10)
rank = pd.DataFrame({"v1排名": top_v1.rank(ascending=False).astype(int), "v1_GMV": top_v1.round(0)})
rank2 = pd.DataFrame({"v2排名": top_v2.rank(ascending=False).astype(int), "v2_GMV": top_v2.round(0)})
merge_rank = rank.join(rank2, how="outer").sort_values("v2排名")
merge_rank.to_csv(os.path.join(MID, "21_扩期后Top10变化.csv"), encoding="utf-8-sig")

# ---------- 变更三：退款归属口径 ----------
rr = r.merge(s[["sale_id", "unit_price_local", "rate_to_cny"]], on="sale_id", how="left", suffixes=("", "_sale"))
rr["refund"] = rr["units"] * rr["unit_price_local"] * rr["rate_to_cny"]
by_order = rr.groupby("order_month")["refund"].sum()
by_return = rr.groupby("return_month")["refund"].sum()
months = sorted(set(by_order.index) | set(by_return.index))
tab = pd.DataFrame({"月": months,
                    "退款_按订单月": [by_order.get(m, 0) for m in months],
                    "退款_按退款月": [by_return.get(m, 0) for m in months]})
tab["差异"] = (tab["退款_按退款月"] - tab["退款_按订单月"]).round(0)
tab["差异率%"] = ((tab["退款_按退款月"] / tab["退款_按订单月"].replace(0, np.nan) - 1) * 100).round(1)
tab.to_csv(os.path.join(MID, "22_退款归属口径差异.csv"), index=False, encoding="utf-8-sig")


# Top10 净贡献集中度（v1 含退款；v2 扩期部分无退货数据按 0 计）
sku_v1 = s.groupby("product_id_std").agg(GMV=("gmv", "sum"), 广告=("ad", "sum"), 成本=("cost", "sum"))
sku_v1["退款"] = rr.groupby("product_id_std")["refund"].sum().reindex(sku_v1.index).fillna(0)
sku_v1["净贡献"] = sku_v1["GMV"] - sku_v1["广告"] - sku_v1["成本"] - sku_v1["退款"]
sku_v2 = sku_v1.copy()
e_sku = ext.groupby("product_id").agg(GMV=("gmv", "sum"), 广告=("ad", "sum"), 成本=("cost", "sum"))
for k in ["GMV", "广告", "成本"]:
    sku_v2[k] = sku_v2[k].add(e_sku[k], fill_value=0)
sku_v2["净贡献"] = sku_v2["GMV"] - sku_v2["广告"] - sku_v2["成本"] - sku_v2["退款"]
top_v1_share = sku_v1["净贡献"].nlargest(10).sum() / sku_v1["净贡献"].sum() * 100
top_v2_share = sku_v2["净贡献"].nlargest(10).sum() / sku_v2["净贡献"].sum() * 100

# ---------- 结论稳定性表 ----------
stability = pd.DataFrame([
    ["I1", "报表把三种本币金额直接相加，平台份额被扭曲：Shopee 42.7%、TikTok 25.3%",
     "扩期后 TikTok 折算 GMV 份额 47.1%，报表口径仍把它算小；扭曲方向不变、幅度扩大",
     "加强", "TikTok 新增 3 个月 GBP 销售 344 万元，汇率 9 倍放大，本币口径低估更明显"],
    ["I2", f"TikTok 广告占比 {v1_plat.loc['TikTokShop-UK','广告占比%']:.1f}% 最高、净贡献率 {v1_plat.loc['TikTokShop-UK','净贡献率%']:.1f}% 最低，单件净贡献 {v1_plat.loc['TikTokShop-UK','净贡献']/v1_plat.loc['TikTokShop-UK','件']:.0f} 元",
     f"扩期后 TikTok 广告占比 {v2.loc['TikTokShop-UK','广告占比%']:.1f}%、净贡献率 {v2.loc['TikTokShop-UK','净贡献率%']:.1f}%，仍低于 Shopee {v2.loc['Shopee-SG','净贡献率%']:.1f}%",
     "减弱", f"铺货期规模上来后效率回升 {v2.loc['TikTokShop-UK','净贡献率%']-v1_plat.loc['TikTokShop-UK','净贡献率%']:.1f} 个百分点，排序未变，差距由 {v1_plat.loc['Shopee-SG','净贡献率%']-v1_plat.loc['TikTokShop-UK','净贡献率%']:.1f} 缩到 {v2.loc['Shopee-SG','净贡献率%']-v2.loc['TikTokShop-UK','净贡献率%']:.1f} 个百分点"],
    ["I3", f"Top10 SKU 贡献净贡献 {top_v1_share:.1f}%，长尾 20 个贡献 {sku_v1['净贡献'].nsmallest(20).sum()/sku_v1['净贡献'].sum()*100:.1f}%，无亏损 SKU",
     f"扩期后 Top10 换 2 席（{'、'.join(sorted(set(sku_v2['净贡献'].nlargest(10).index)-set(sku_v1['净贡献'].nlargest(10).index)))} 进、{'、'.join(sorted(set(sku_v1['净贡献'].nlargest(10).index)-set(sku_v2['净贡献'].nlargest(10).index)))} 出），集中度 {top_v2_share:.1f}%",
     "减弱", "新增 3 个月数据把 TikTok 腰部 SKU 抬进 Top10，集中度小幅下降"],
    ["I4", "在途库存占在手 47%，计入与否会翻转 13 个 SKU 的补货判定；20 个 SKU 无库存快照",
     "库存快照未随变更单更新，结论不变；仍须标注 20 个 SKU 缺失",
     "不变", "变更单不涉及库存数据，结论维持"],
    ["I5", "2026-04 三平台同跌（TikTok -30.1%、Amazon -25.3%、Shopee -7.3%），5 月恢复 +24%，判断为供给/铺货节奏而非平台流量",
     "扩期三个月 TikTok 广告占比 9.6%（三月合计）、净贡献率 49.3%，符合铺货期烧钱换量的特征",
     "加强", "新增时段重现「高广告、低效率、规模先行」的铺货期特征"],
], columns=["结论编号", "v1结论", "v2结论", "加强/减弱/反转", "原因"])
stability.to_csv(os.path.join(MID, "23_结论稳定性表.csv"), index=False, encoding="utf-8-sig")

print("平台 v1 vs v2：\n", cmp[["v1_GMV", "v1_GMV份额%", "v2_GMV", "v2_GMV份额%", "v1_净贡献率%", "v2_净贡献率%"]].round(1).to_string())
print("\nTikTok 扩期三月：\n", ext_month.round(0).to_string())
print("\nGBP 波动：\n", fx_effect.to_string(index=False))
print("\n退款口径差异（前 6 行）：\n", tab.head(6).to_string(index=False))
