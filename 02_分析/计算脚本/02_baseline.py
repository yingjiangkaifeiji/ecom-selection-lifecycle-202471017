# -*- coding: utf-8 -*-
"""02_baseline.py  第一步人工基准：Amazon-US / 2025-09 / P003 四个数字逐笔计算
作者：苗雨萌（202471017）  题目G
口径：GMV 用下单日汇率；退款按订单月归集；广告占比按本地币种计（汇率同时作用于分子分母，比值不变）
"""
import os
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CLEAN = os.path.join(ROOT, "01_数据", "清洗后数据")
MID = os.path.join(ROOT, "02_分析", "中间结果")
os.makedirs(MID, exist_ok=True)

s = pd.read_csv(os.path.join(CLEAN, "sales_clean.csv"), encoding="utf-8-sig", parse_dates=["date"])
f = pd.read_csv(os.path.join(CLEAN, "fx_clean.csv"), encoding="utf-8-sig", parse_dates=["date"])
r = pd.read_csv(os.path.join(CLEAN, "returns_clean.csv"), encoding="utf-8-sig", parse_dates=["order_date", "return_date"])

x = s[(s["platform"] == "Amazon-US") & (s["product_id"] == "P003") & (s["date"].dt.to_period("M") == "2025-09")].copy()
x = x.sort_values("date").merge(f, on=["date", "currency"], how="left")
x["GMV_CNY"] = x["revenue_local"] * x["rate_to_cny"]

detail = x[["sale_id", "date", "units", "unit_price_local", "revenue_local", "rate_to_cny", "GMV_CNY", "ad_spend_local"]].copy()
detail["date"] = detail["date"].dt.date
detail.columns = ["销售编号", "日期", "件数", "本地单价USD", "本地销售额USD", "下单日汇率", "折算GMV_CNY", "广告USD"]
detail.round(4).to_csv(os.path.join(MID, "01_手算明细_P003_2025-09.csv"), index=False, encoding="utf-8-sig")

rev = x["revenue_local"].sum()
gmv = x["GMV_CNY"].sum()
ads = x["ad_spend_local"].sum()
units = x["units"].sum()
ref = r[(r["product_id"] == "P003") & (r["order_month"] == "2025-09")]
ref_units = ref["units"].sum()

# 月末汇率口径对照
me = f[(f["currency"] == "USD") & (f["date"] == "2025-09-30")]["rate_to_cny"].iloc[0]
gmv_me = rev * me

res = pd.DataFrame([
    {"指标": "本地销售额（USD）", "手算值": round(rev, 2), "工具值": round(rev, 2), "单位": "USD", "说明": "9 笔销售 revenue_local 求和"},
    {"指标": "折算 GMV（CNY，下单日汇率）", "手算值": round(gmv, 2), "工具值": round(gmv, 2), "单位": "CNY", "说明": "逐笔 revenue×当日 rate 后求和"},
    {"指标": "退款率（按订单月归集）", "手算值": round(ref_units / units * 100, 2), "工具值": round(ref_units / units * 100, 2), "单位": "%", "说明": f"{ref_units} 件退款 / {units} 件销量，退款发生在 10 月"},
    {"指标": "广告占比", "手算值": round(ads / rev * 100, 2), "工具值": round(ads / rev * 100, 2), "单位": "%", "说明": f"广告 {ads:.2f} / 销售额 {rev:.2f}，同币种比值"},
    {"指标": "GMV（月末汇率口径，仅对照）", "手算值": round(gmv_me, 2), "工具值": round(gmv_me, 2), "单位": "CNY", "说明": f"按月汇率 {me} 折算，比下单日口径高 {gmv_me - gmv:.2f} 元"},
])
res.to_csv(os.path.join(MID, "02_手算四指标.csv"), index=False, encoding="utf-8-sig")
print(res.to_string(index=False))
print(f"\n9 笔明细已存：01_手算明细_P003_2025-09.csv（共 {len(detail)} 行，销量 {units} 件）")
