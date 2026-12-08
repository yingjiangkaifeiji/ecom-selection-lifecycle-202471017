# -*- coding: utf-8 -*-
"""11_code_shots.py  生成代码截图（图1、图2），带姓名学号水印
作者：苗雨萌（202471017）  题目G
"""
import html
import os
import pathlib
import subprocess
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "04_报告" / "图表"
OUT.mkdir(parents=True, exist_ok=True)

JOBS = [
    ("01_load_clean.py", "01_数据/清洗脚本/01_load_clean.py", (1, 46),
     "图1  数据读入与清洗代码（Python / pandas）", "图1_代码截图_清洗.png"),
    ("05_score.py", "02_分析/计算脚本/05_score.py", (1, 30),
     "图2  选品评分卡与敏感性检验代码（Python / pandas）", "图2_代码截图_评分卡.png"),
]

TPL = """<!doctype html><html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box}}
body{{margin:0;background:#f4f6f9;font-family:"Noto Sans CJK SC","Microsoft YaHei",sans-serif}}
.wrap{{width:1180px;margin:0 auto;padding:18px}}
.bar{{display:flex;justify-content:space-between;align-items:center;
 background:#1f3b57;color:#fff;padding:10px 16px;border-radius:8px 8px 0 0;font-size:15px}}
.bar .who{{font-weight:700;letter-spacing:.5px}}
.bar .file{{opacity:.85;font-family:Consolas,monospace;font-size:13px}}
.code{{background:#fbfcfe;border:1px solid #d7dee8;border-top:none;border-radius:0 0 8px 8px;
 padding:12px 0;font-family:"DejaVu Sans Mono",Consolas,monospace;font-size:12.5px;line-height:1.5}}
.row{{display:flex}}
.no{{width:52px;text-align:right;padding-right:12px;color:#9aa7b6;user-select:none;flex:0 0 52px}}
.tx{{white-space:pre;color:#22303f;flex:1;padding-right:16px}}
.cap{{margin:10px 2px 0;color:#5b6b7c;font-size:13px}}
</style></head><body><div class="wrap">
<div class="bar"><span class="who">苗雨萌　202471017　题目G　跨境电商选品与商品生命周期分析助手</span>
<span class="file">{fname}</span></div>
<div class="code">{rows}</div>
<div class="cap">{cap}　｜　环境：Python 3.11 + pandas 2.x + matplotlib 3.8　｜　数据：sales_daily 5,772 行</div>
</div></body></html>"""


def build(fname, path, rng, cap, out):
    lines = (ROOT / path).read_text(encoding="utf-8").splitlines()
    a, b = rng
    chunk = lines[a - 1:min(b, len(lines))]
    rows = []
    for i, t in enumerate(chunk, a):
        rows.append(f'<div class="row"><span class="no">{i}</span>'
                    f'<span class="tx">{html.escape(t) if t.strip() else " "}</span></div>')
    page = TPL.format(fname=fname, rows="".join(rows), cap=cap)
    tmp = pathlib.Path("/tmp/shot.html")
    tmp.write_text(page, encoding="utf-8")
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path="/usr/local/bin/chromium", args=["--no-sandbox"])
        pg = br.new_page(viewport={"width": 1216, "height": 900}, device_scale_factor=2)
        pg.goto(tmp.as_uri())
        pg.wait_for_timeout(300)
        pg.screenshot(path=str(OUT / out), full_page=True)
        br.close()
    print("生成", out)


for fname, path, rng, cap, out in JOBS:
    build(fname, path, rng, cap, out)
