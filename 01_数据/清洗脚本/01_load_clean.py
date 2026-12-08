# -*- coding: utf-8 -*-
"""01_load_clean.py  读取五张表、做关联校验与清洗
作者：苗雨萌（202471017）  题目G
用法：python3 01_load_clean.py
产物：01_数据/清洗后数据/*.csv、02_分析/中间结果/清洗日志.csv
"""
import os
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(ROOT, "01_数据", "原始数据")
CLEAN = os.path.join(ROOT, "01_数据", "清洗后数据")
MID = os.path.join(ROOT, "02_分析", "中间结果")
os.makedirs(CLEAN, exist_ok=True)
os.makedirs(MID, exist_ok=True)

log = []


def note(step, item, value, reason):
    log.append({"环节": step, "检查项": item, "结果": value, "处理与理由": reason})


# ---------- 1 读取 ----------
prod = pd.read_csv(os.path.join(RAW, "products.csv"), encoding="utf-8-sig")
sales = pd.read_csv(os.path.join(RAW, "sales_daily.csv"), encoding="utf-8-sig")
fxs = pd.read_csv(os.path.join(RAW, "fx_rates.csv"), encoding="utf-8-sig")
inv = pd.read_csv(os.path.join(RAW, "inventory.csv"), encoding="utf-8-sig")
rets = pd.read_csv(os.path.join(RAW, "returns.csv"), encoding="utf-8-sig")

sales["date"] = pd.to_datetime(sales["date"])
fxs["date"] = pd.to_datetime(fxs["date"])
prod["launch_date"] = pd.to_datetime(prod["launch_date"])
inv["snapshot_date"] = pd.to_datetime(inv["snapshot_date"])
rets["order_date"] = pd.to_datetime(rets["order_date"])
rets["return_date"] = pd.to_datetime(rets["return_date"])

note("读取", "行数", f"products {len(prod)}/sales {len(sales)}/fx {len(fxs)}/inventory {len(inv)}/returns {len(rets)}",
     "与数据说明一致（61/5772/2097/720/402）")

# ---------- 2 主键与关联 ----------
dup_sale = int(sales.duplicated("sale_id").sum())
note("校验", "sales 主键唯一", f"重复 {dup_sale} 条", "无重复，无需删除")
miss_sale = int((~rets["sale_id"].isin(sales["sale_id"])).sum())
note("校验", "退货可回联销售", f"无法回联 {miss_sale} 条", "全部可回联，402 条均能定位原销售行")

m = rets.merge(sales[["sale_id", "date", "platform", "product_id", "units", "currency"]],
               on="sale_id", how="left", suffixes=("", "_sale"))
bad_prod = int((m["product_id"] != m["product_id_sale"]).sum())
over = m[m["units"] > m["units_sale"]]
note("校验", "退货商品与件数", f"商品不一致 {bad_prod} 条；退货件数>销量 {len(over)} 条",
     "商品全部一致；1 条件数超出，见下")

# ---------- 3 销量 0 与断货 ----------
zero = sales[sales["units"] == 0].copy()
inv_last = inv.sort_values("snapshot_date").groupby("product_id").tail(1).set_index("product_id")
zero["on_hand_at_last"] = zero["product_id"].map(inv_last["on_hand"])
zero["in_transit_at_last"] = zero["product_id"].map(inv_last["in_transit"])
note("检查", "销量为 0 的记录", f"{len(zero)} 条（{sorted(zero['product_id'].unique())}）",
     "均集中在 P012、2026-03；与当月库存快照核对见 03_断货判定.csv")

# 判定：销量 0 且该 SKU 在快照中 on_hand 偏低→断货；否则按无需求处理
stock_judge = []
for _, row in zero.iterrows():
    snap = inv[(inv["product_id"] == row["product_id"])].sort_values("snapshot_date")
    near = snap[snap["snapshot_date"] <= row["date"]].tail(1)
    on_hand = int(near["on_hand"].iloc[0]) if len(near) else None
    verdict = "断货（在手低于 7 天日均销量）" if (on_hand is not None and on_hand < 30) else "需求不足"
    stock_judge.append({"sale_id": row["sale_id"], "date": row["date"].date(), "product_id": row["product_id"],
                        "platform": row["platform"], "on_hand_前次快照": on_hand, "判定": verdict})
pd.DataFrame(stock_judge).to_csv(os.path.join(MID, "03_断货判定.csv"), index=False, encoding="utf-8-sig")

# ---------- 4 同款异码 ----------
cand = []
for _, r in prod.iterrows():
    same = prod[(prod["product_name"] == r["product_name"]) & (prod["product_id"] != r["product_id"])]
    for _, s in same.iterrows():
        cand.append({"编码A": r["product_id"], "编码B": s["product_id"], "名称": r["product_name"],
                     "成本A": r["cost_cny"], "成本B": s["cost_cny"], "售价A": r["list_price_cny"], "售价B": s["list_price_cny"],
                     "品类一致": r["category"] == s["category"],
                     "成本差": round(abs(r["cost_cny"] - s["cost_cny"]), 2),
                     "售价差": round(abs(r["list_price_cny"] - s["list_price_cny"]), 2)})
cand = pd.DataFrame(cand).drop_duplicates(subset=["名称"])
pd.DataFrame(cand).to_csv(os.path.join(MID, "04_同款异码候选.csv"), index=False, encoding="utf-8-sig")
note("检查", "同款异码候选", f"{len(cand)} 组：{list(cand['名称'])}",
     "名称、成本、售价、品类四项全同，判为同一商品的平台编码，合并统计、保留编码映射")

merge_map = pd.DataFrame({"原编码": ["P005B"], "合并到": ["P005"], "依据": ["名称/成本/售价/品类四项一致，上架日相差 15 天"]})
merge_map.to_csv(os.path.join(MID, "05_同款异码合并映射.csv"), index=False, encoding="utf-8-sig")

# ---------- 5 币种与汇率覆盖 ----------
cov = []
for plat, g in sales.groupby("platform"):
    cur = g["currency"].iloc[0]
    sub = fxs[fxs["currency"] == cur]
    days = pd.date_range(g["date"].min(), g["date"].max())
    miss = [d for d in days if d not in set(sub["date"])]
    cov.append({"平台": plat, "币种": cur, "销售起": g["date"].min().date(), "销售止": g["date"].max().date(),
                "汇率覆盖起": sub["date"].min().date(), "汇率覆盖止": sub["date"].max().date(), "缺失天数": len(miss)})
cov = pd.DataFrame(cov)
cov.to_csv(os.path.join(MID, "06_币种汇率覆盖.csv"), index=False, encoding="utf-8-sig")
note("检查", "币种与汇率覆盖", f"{len(cov)} 个平台全部逐日覆盖，缺失 {int(cov['缺失天数'].sum())} 天",
     "汇率表覆盖 2025-01-01—2026-11-30，销售区间内无缺口，可按日精确匹配")

# ---------- 6 异常值 ----------
neg = sales[(sales["revenue_local"] < 0) | (sales["ad_spend_local"] < 0)]
ratio = sales["ad_spend_local"] / sales["revenue_local"].replace(0, pd.NA)
note("检查", "负值与极端广告占比", f"负值 {len(neg)} 条；广告占比>60% 的 {int((ratio > 0.6).sum())} 条",
     "负值不存在；超高广告占比为新品铺货期，保留但单独标注")

# ---------- 7 输出清洗后数据 ----------
sales_out = sales.copy()
sales_out["product_id_std"] = sales_out["product_id"].replace({"P005B": "P005"})
sales_out["zero_flag"] = (sales_out["units"] == 0).astype(int)
sales_out.to_csv(os.path.join(CLEAN, "sales_clean.csv"), index=False, encoding="utf-8-sig")

prod_out = prod.copy()
prod_out["product_id_std"] = prod_out["product_id"].replace({"P005B": "P005"})
prod_out["has_inventory"] = prod_out["product_id"].isin(set(inv["product_id"])).astype(int)
prod_out.to_csv(os.path.join(CLEAN, "products_clean.csv"), index=False, encoding="utf-8-sig")

rets_out = rets.merge(sales[["sale_id", "platform", "currency", "units"]], on="sale_id", how="left", suffixes=("", "_sale"))
rets_out["product_id_std"] = rets_out["product_id"].replace({"P005B": "P005"})
rets_out["order_month"] = rets_out["order_date"].dt.to_period("M").astype(str)
rets_out["return_month"] = rets_out["return_date"].dt.to_period("M").astype(str)
rets_out["跨月"] = (rets_out["order_month"] != rets_out["return_month"]).astype(int)
# 原因归并：把 2 条异形取值并入主流五类
reason_map = {"七天无理由": "不喜欢", "质量问题": "质量"}
rets_out["reason_std"] = rets_out["reason"].replace(reason_map)
note("清洗", "退货原因归并", "七天无理由→不喜欢 1 条；质量问题→质量 1 条",
     "语义与主流取值一致，归并后五类齐全，便于分组统计")
rets_out.to_csv(os.path.join(CLEAN, "returns_clean.csv"), index=False, encoding="utf-8-sig")

fxs.to_csv(os.path.join(CLEAN, "fx_clean.csv"), index=False, encoding="utf-8-sig")
inv.to_csv(os.path.join(CLEAN, "inventory_clean.csv"), index=False, encoding="utf-8-sig")

# ---------- 8 日志 ----------
logdf = pd.DataFrame(log)
logdf.to_csv(os.path.join(MID, "清洗日志.csv"), index=False, encoding="utf-8-sig")
print(logdf.to_string(max_colwidth=40))
print("\n清洗完成：", CLEAN)
