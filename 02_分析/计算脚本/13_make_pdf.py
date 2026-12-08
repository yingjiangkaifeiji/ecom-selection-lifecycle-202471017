# -*- coding: utf-8 -*-
"""13_make_pdf.py  转 PDF + 两遍法目录
作者：苗雨萌（202471017）  题目G
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BUILD = os.path.join(ROOT, "02_分析", "计算脚本", "12_build_report.py")
DOCX = os.path.join(ROOT, "04_报告", "202471017-苗雨萌-题目G-实训报告.docx")
PDF = DOCX[:-5] + ".pdf"
TOC = os.path.join(ROOT, "04_报告", "_toc.json")

ENTRIES = [
    (1, "一、总体介绍"),
    (2, "（一）本次项目背景及目的"),
    (2, "（二）数据介绍"),
    (2, "（三）技术说明"),
    (1, "二、数据分析"),
    (2, "（一）数据观察"),
    (3, "1. 准备环境"),
    (3, "2. 读入五张表"),
    (3, "3. 检查数据"),
    (3, "3.1 重复与销量为 0"),
    (3, "3.2 币种汇率与同款异码"),
    (2, "（二）数据清洗"),
    (3, "1. 重复处理"),
    (3, "2. 空值与断货"),
    (3, "3. 异常值与同款异码合并"),
    (2, "（三）数据分析"),
    (3, "1. 汇率折算与退款归属"),
    (3, "2. 看板与 5 条洞察"),
    (1, "三、数据可视化"),
    (2, "（一）环境"),
    (2, "（二）13 条绘图设置"),
    (1, "四、运行结果及总结分析"),
    (1, "五、感想及体会"),
    (1, "附　录"),
    (2, "附录 A　关键口径与影响"),
    (2, "附录 B　过程材料与中间结果索引"),
    (2, "附录 C　看板问答示例"),
    (2, "附录 D　复现步骤与核对点"),
]


def build(toc_path=None):
    cmd = [sys.executable, BUILD, DOCX] + ([toc_path] if toc_path else [])
    subprocess.run(cmd, check=True, capture_output=True)
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir",
                    os.path.dirname(DOCX), DOCX], check=True, capture_output=True)


def pages():
    txt = subprocess.run(["pdftotext", "-layout", PDF, "-"], capture_output=True, text=True).stdout
    return [p.replace(" ", "").replace("\u3000", "") for p in txt.split("\f") if p.strip()]


def locate(pgs):
    out = []
    for level, text in ENTRIES:
        key = text.replace(" ", "").replace("\u3000", "").replace("\t", "")
        page = None
        for i, p in enumerate(pgs, 1):
            if i < 3:
                continue
            if key in p:
                page = i
                break
        out.append((level, text, page if page else 0))
    return out


if __name__ == "__main__":
    build(None)
    pgs = pages()
    entries = locate(pgs)
    missing = [e for e in entries if e[2] == 0]
    if missing:
        print("未定位：", missing)
    json.dump([list(e) for e in entries], open(TOC, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    build(TOC)
    pgs2 = pages()
    entries2 = locate(pgs2)
    diff = [(a[1], a[2], b[2]) for a, b in zip(entries, entries2) if a[2] != b[2]]
    if diff:
        print("页码漂移，再迭代一次：", diff)
        json.dump([list(e) for e in entries2], open(TOC, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        build(TOC)
        pgs3 = pages()
        entries3 = locate(pgs3)
        diff2 = [(a[1], a[2], b[2]) for a, b in zip(entries2, entries3) if a[2] != b[2]]
        print("二轮漂移：", diff2)
        print("总页数：", len(pgs3))
        for e in entries3:
            print(e)
    else:
        print("总页数：", len(pgs2), "目录稳定")
        for e in entries2:
            print(e)
