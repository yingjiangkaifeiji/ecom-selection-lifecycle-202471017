# -*- coding: utf-8 -*-
"""06_inventory.py  库存周转与「在途是否计入」两种口径
作者：苗雨萌（202471017）  题目G
口径：可售天数 = 最新快照在手库存 / 近 30 天日均销量；含在途口径把 in_transit 一并计入
说明：库存快照仅覆盖 40 个 SKU，P041—P060 无快照，评分卡中标注"库存数据缺失"，不估算
"""
import os
import pandas as pd
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CLEAN = os.path.join(ROOT, "01_数据", "清洗后数据")
MID = os.path.join(ROOT, "02_分析", "中间结果")

s = pd.read_csv(os.path.join(CLEAN, "sales_clean.csv"), encoding="utf-8-sig", parse_dates=["date"])
inv = pd.read_csv(os.path.join(CLEAN, "inventory_clean.csv"), encoding="utf-8-sig", parse_dates=["snapshot_date"])
p = pd.read_csv(os.path.join(CLEAN, "products_clean.csv"), encoding="utf-8-sig")

last = inv.sort_values("snapshot_date").groupby("product_id").tail(1).set_index("product_id")
daily = s[s["date"] > s["date"].max() - pd.Timedelta(days=30)].groupby("product_id_std")["units"].sum() / 30

out = pd.DataFrame({"SKU": last.index, "快照日": last["snapshot_date"].dt.date, "在手": last["on_hand"], "在途": last["in_transit"]})
out["近30日日均销量"] = out["SKU"].map(daily).round(2)
out["可售天数_不计在途"] = np.where(out["近30日日均销量"] > 0, out["在手"] / out["近30日日均销量"], np.nan)
out["可售天数_计入在途"] = np.where(out["近30日日均销量"] > 0, (out["在手"] + out["在途"]) / out["近30日日均销量"], np.nan)
out["在途占在手%"] = (out["在途"] / out["在手"] * 100).round(1)
out["成本单价"] = out["SKU"].map(p.set_index("product_id")["cost_cny"])
out["库存金额"] = (out["在手"] * out["成本单价"]).round(0)
out["品类"] = out["SKU"].map(p.set_index("product_id")["category"])
out["状态"] = out["SKU"].map(p.set_index("product_id")["status"])


def band(x):
    if pd.isna(x):
        return "无法计算"
    if x < 15:
        return "断货风险"
    if x <= 90:
        return "健康"
    if x <= 180:
        return "偏高"
    return "滞销"


out["判定_不计在途"] = out["可售天数_不计在途"].apply(band)
out["判定_计入在途"] = out["可售天数_计入在途"].apply(band)
out = out.sort_values("可售天数_不计在途", ascending=False)
out.round(1).to_csv(os.path.join(MID, "11_库存可售天数.csv"), index=False, encoding="utf-8-sig")

# 两口径差异明细
diff = out[out["判定_不计在途"] != out["判定_计入在途"]][["SKU", "在手", "在途", "可售天数_不计在途", "判定_不计在途", "可售天数_计入在途", "判定_计入在途"]]
diff.round(1).to_csv(os.path.join(MID, "12_库存口径差异.csv"), index=False, encoding="utf-8-sig")

# 缺失清单
missing = sorted(set(s["product_id_std"]) - set(out["SKU"]))
gmv_share = s[s["product_id_std"].isin(missing)]["revenue_local"].sum()
pd.DataFrame({"SKU": missing, "说明": "无库存快照，可售天数不可计算，评分卡按缺失处理"}) \
    .to_csv(os.path.join(MID, "13_库存缺失清单.csv"), index=False, encoding="utf-8-sig")

summary = {
    "有快照SKU数": len(out),
    "缺失快照SKU数": len(missing),
    "可售天数中位数": round(out["可售天数_不计在途"].median(), 1),
    "滞销（>180天）数_不计在途": int((out["判定_不计在途"] == "滞销").sum()),
    "滞销（>180天）数_计入在途": int((out["判定_计入在途"] == "滞销").sum()),
    "断货风险数_不计在途": int((out["判定_不计在途"] == "断货风险").sum()),
    "断货风险数_计入在途": int((out["判定_计入在途"] == "断货风险").sum()),
    "口径改变判定结果的SKU数": len(diff),
    "在途/在手": round(out["在途"].sum() / out["在手"].sum(), 2),
    "库存资金占用_万元": round(out["库存金额"].sum() / 1e4, 2),
    "停售SKU仍有库存数": int(out[(out["状态"] == "停售") & (out["在手"] > 0)].shape[0]),
    "停售SKU库存金额_万元": round(out[(out["状态"] == "停售") & (out["在手"] > 0)]["库存金额"].sum() / 1e4, 2),
}
pd.DataFrame([summary]).T.rename(columns={0: "值"}).to_csv(os.path.join(MID, "14_库存汇总.csv"), encoding="utf-8-sig")
print(pd.Series(summary).to_string())
print("\n口径改变判定的 SKU：\n", diff.round(1).to_string(index=False))
