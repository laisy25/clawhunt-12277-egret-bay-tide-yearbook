#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""采集证据：五视图桌面截图、三张手机整页、五视图导出 SVG、选中站导出、CSV 样例、导出渲染图。

用法（包根）：python tests/capture_evidence.py
运行前请先跑过 pytest（evidence/tests.txt 另由命令行重定向落盘）。
"""
from __future__ import annotations

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
EV = ROOT / "evidence"
APP = (ROOT / "reference" / "index.html").as_uri()
VIEWS = ["ring", "line", "calendar", "range", "scatter"]


def wait_idle(page):
    page.wait_for_selector('body[data-animating="false"]', state="attached", timeout=10000)
    page.wait_for_timeout(160)


def grab(page, testid, target: Path):
    with page.expect_download() as dl:
        page.locator(f'[data-testid="{testid}"]').click()
    d = dl.value
    d.save_as(str(target))
    return d.suggested_filename


def main() -> int:
    EV.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        # ---------- 桌面：五视图截图 + 导出 ----------
        ctx = browser.new_context(viewport={"width": 1440, "height": 960}, offline=True, accept_downloads=True)
        page = ctx.new_page()
        errs = []
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(APP)
        page.wait_for_selector('body[data-ready="true"]', state="attached", timeout=10000)
        page.wait_for_timeout(400)
        for view in VIEWS:
            page.locator(f'[data-testid="view-tab"][data-view="{view}"]').click()
            wait_idle(page)
            page.screenshot(path=str(EV / f"desktop-{view}.png"), full_page=False)
            name = grab(page, "export-svg", EV / f"export-{view}-m9.svg")
            assert name == f"egret-bay-tide-2026-{view}-m9.svg", name
        # 选中灯塔站 → 潮线 → 导出
        page.locator('[data-testid="legend-item"][data-station="s3"]').click()
        wait_idle(page)
        page.locator('[data-testid="view-tab"][data-view="line"]').click()
        wait_idle(page)
        name = grab(page, "export-svg", EV / "export-line-m9-selected.svg")
        assert name == "egret-bay-tide-2026-line-m9.svg", name
        page.locator('[data-testid="copy-link"]').click()  # 仅确认可点，不写证据
        name = grab(page, "export-csv", EV / "export-sample.csv")
        assert name == "egret-bay-tide-2026.csv", name
        assert not errs, f"桌面采集出现错误：{errs}"
        ctx.close()

        # ---------- 导出 SVG 独立打开渲染截图 ----------
        ctx = browser.new_context(viewport={"width": 1200, "height": 840}, offline=True)
        page = ctx.new_page()
        page.goto((EV / "export-scatter-m9.svg").as_uri())
        page.wait_for_timeout(500)
        page.screenshot(path=str(EV / "export-scatter-render.png"), full_page=False)
        ctx.close()

        # ---------- 手机：整页截图 ----------
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                                  device_scale_factor=1, offline=True)
        page = ctx.new_page()
        merrs = []
        page.on("console", lambda m: merrs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: merrs.append(str(e)))
        page.goto(APP)
        page.wait_for_selector('body[data-ready="true"]', state="attached", timeout=10000)
        page.wait_for_timeout(400)
        for view in ["ring", "calendar", "scatter"]:
            page.locator(f'[data-testid="view-tab"][data-view="{view}"]').click()
            wait_idle(page)
            page.wait_for_timeout(200)
            page.screenshot(path=str(EV / f"mobile-{view}-full.png"), full_page=True)
        assert not merrs, f"手机采集出现错误：{merrs}"
        ctx.close()
        browser.close()
    for p in sorted(EV.glob("*.png")):
        print(f"[ok] {p.name} ({p.stat().st_size} bytes)")
    for p in sorted(EV.glob("export-*.svg")):
        print(f"[ok] {p.name} ({p.stat().st_size} bytes)")
    print(f"[ok] export-sample.csv ({ (EV / 'export-sample.csv').stat().st_size } bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
