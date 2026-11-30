#!/usr/bin/env python3
"""shoot_preview.py — 用 Playwright(Edge) 对本地预览页逐部分真实截图。"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
HTML = os.path.join(ROOT, "docs", "screens", "preview.html")
OUTDIR = os.path.join(ROOT, "docs", "screens")

SECTIONS = ["A", "B", "C", "D", "E", "F", "G"]


def main():
    url = "file:///" + HTML.replace("\\", "/")
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        page = browser.new_page(viewport={"width": 900, "height": 1200}, device_scale_factor=2)
        page.goto(url)
        page.wait_for_timeout(300)
        # 头部 + 卷首说明
        page.locator(".header").screenshot(path=os.path.join(OUTDIR, "shot-01.png"))
        n = 2
        for code in SECTIONS:
            loc = page.locator(f"#sec-{code}")
            loc.screenshot(path=os.path.join(OUTDIR, f"shot-{n:02d}.png"))
            n += 1
        browser.close()
    print(f"shots written: {n-1} files (shot-01..shot-{n-1:02d})")


if __name__ == "__main__":
    main()
