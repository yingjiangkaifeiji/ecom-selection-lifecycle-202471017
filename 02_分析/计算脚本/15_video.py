# -*- coding: utf-8 -*-
"""15_video.py  看板演示视频：逐帧截图 + ffmpeg 合成 mp4
作者：苗雨萌（202471017）  题目G
"""
import os
import pathlib
import subprocess
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
HTML = (ROOT / "03_应用" / "选品决策台.html").resolve()
OUTDIR = ROOT / "05_演示"
OUTDIR.mkdir(parents=True, exist_ok=True)
FR = pathlib.Path("/tmp/frames")
FR.mkdir(exist_ok=True)
for f in FR.glob("*.png"):
    f.unlink()

n = 0


def shot(pg):
    global n
    n += 1
    pg.screenshot(path=str(FR / ("f%03d.png" % n)))


with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path="/usr/local/bin/chromium", args=["--no-sandbox"])
    pg = br.new_page(viewport={"width": 1280, "height": 800})
    pg.goto(HTML.as_uri())
    pg.wait_for_timeout(1500)
    shot(pg)
    for i in range(6):
        pg.mouse.wheel(0, 220)
        pg.wait_for_timeout(450)
        shot(pg)
    pg.select_option("#f-pf", index=1)
    pg.wait_for_timeout(900)
    shot(pg)
    shot(pg)
    pg.mouse.wheel(0, -1600)
    pg.wait_for_timeout(800)
    shot(pg)
    pg.select_option("#f-cat", index=2)
    pg.wait_for_timeout(900)
    shot(pg)
    for i in range(4):
        pg.mouse.wheel(0, 300)
        pg.wait_for_timeout(500)
        shot(pg)
    pg.fill("#q", "哪些 SKU 该清仓？")
    pg.click("#ask")
    pg.wait_for_timeout(1200)
    shot(pg)
    shot(pg)
    pg.select_option("#f-pf", index=0)
    pg.select_option("#f-cat", index=0)
    pg.wait_for_timeout(900)
    for i in range(3):
        pg.mouse.wheel(0, -700)
        pg.wait_for_timeout(450)
        shot(pg)
    shot(pg)
    br.close()

mp4 = OUTDIR / "演示视频.mp4"
subprocess.run(["ffmpeg", "-y", "-framerate", "2", "-i", str(FR / "f%03d.png"),
                "-vf", "scale=1280:800", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-crf", "26", str(mp4)], check=True, capture_output=True)
print("frames", n, "video", mp4, round(mp4.stat().st_size / 1e6, 1), "MB")
