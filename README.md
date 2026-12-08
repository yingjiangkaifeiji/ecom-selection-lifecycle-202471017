# 题目G　跨境电商选品与商品生命周期分析助手

- 作者：苗雨萌　202471017
- 班级：24 级电商（商务智能方向）班　指导教师：孙智广
- 数据期间：2025-06-01—2026-11-30（18 个月），变更增量 2026-12-01—2027-02-28
- 交付形态：离线单文件看板（HTML）＋实训报告（DOCX/PDF）＋一页纸摘要＋全套过程材料

## 一、题目与环境

三个站点 Amazon-US（USD）、Shopee-SG（SGD）、TikTokShop-UK（GBP），60 个标准 SKU、5 个品类。任务是在统一口径下回答：三平台真实规模与效率、SKU 生命周期与选品动作、库存两口径的影响、变更单 CR-G-01 之后结论是否稳定。

运行环境：Python 3.11、pandas 2.x、numpy、matplotlib 3.8、python-docx、openpyxl；PDF 由 LibreOffice 转换；看板在 Chromium 中实测（无外链、断网可用）。操作系统 Linux（云主机）。

## 二、一键运行

```bash
cd 02_分析/计算脚本
python3 01_load_clean.py      # 读入与清洗（在 01_数据/清洗脚本/ 下）
python3 02_baseline.py        # 手算基准
python3 03_metrics.py         # 指标、汇率、退款、混币扭曲
python3 04_lifecycle.py       # 生命周期
python3 05_score.py           # 评分卡与敏感性
python3 06_inventory.py       # 库存两口径
python3 07_change.py          # 变更响应
python3 08_charts.py          # 图 3—图 7
python3 09_build_app.py       # 生成 03_应用/选品决策台.html
python3 10_process.py         # 过程材料
python3 11_code_shots.py      # 代码截图
python3 12_build_report.py    # 报告 DOCX
python3 13_make_pdf.py        # 报告 PDF + 目录页码
python3 14_summary.py         # 一页纸摘要
```

看板直接双击 `03_应用/选品决策台.html` 即可，无需服务器。

## 三、数据字段

| 文件 | 行数 | 关键字段 |
|---|---|---|
| products.csv | 61 | product_id、product_name、category、cost_cny、launch_date、status |
| sales_daily.csv | 5,772 | sale_id、date、platform、product_id、currency、units、unit_price_local、revenue_local、ad_spend_local |
| fx_rates.csv | 2,097 | date、currency、rate_to_cny（699 天 × 3 币种） |
| inventory.csv | 720 | sku_id、snapshot_date、on_hand、in_transit（18 个月度快照、40 个 SKU） |
| returns.csv | 402 | return_id、sale_id、order_date、return_date、units、reason、refund_local |
| sales_daily_tiktok_ext.csv | 953 | 增量：TikTok 2026-12—2027-02 |
| fx_rates_ext.csv | 270 | 增量：90 天 × 3 币种 |

## 四、复现步骤与校验

1. 先跑 `01_load_clean.py`，核对 61/5,772/2,097/720/402 五个行数，清洗日志 9 条。
2. 再跑 `02_baseline.py`，手算 P003 四指标：GMV 41,359.75 元、广告占比 10.51%、退款率 2.01%，与脚本差异为 0。
3. 依次跑 03—09，得到 `02_分析/中间结果/` 下 24 张表与 6 张图。
4. 报告与摘要由 12—14 生成，目录页码用两遍法写入（`13_make_pdf.py` 自动迭代）。

## 五、目录结构

```
01_数据/{原始数据,清洗后数据,清洗脚本}
02_分析/{计算脚本,中间结果,口径卡}
03_应用/{选品决策台.html,启动说明.md}
04_报告/{实训报告.docx/.pdf,一页纸摘要.docx/.pdf,图表,素材}
05_演示/演示视频.mp4
06_过程/{手算稿,对账表,决策日志.md,变更响应.md,AI纠错记录.md,答辩记录,采集记录,假设清单.csv,人工基准}
```

## 六、已知限制

- 成本字段只有采购成本 cost_cny，头程运费与平台佣金缺失，毛利率 59.59% 为上限估计。
- 20 个 SKU（P041—P060、P005B）无库存快照，占 GMV 32.2%，周转维度按中性 50 分处理。
- 样本 18 个月、60 个 SKU；200 次权重扰动下 Top10 平均重合 9.06 个、完全一致仅 17%，第 8—12 名不宜当硬结论。
- 平台采集 5 条为同类目公开页面快照（价格与评分随平台变动），仅作外部参照，不用于校准 GMV。
