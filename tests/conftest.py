# -*- coding: utf-8 -*-
"""Playwright 夹具与页面读取助手。

约定：
  - 页面通过 file:// 打开 reference/index.html，浏览器上下文 offline=True，禁止网络。
  - 每个测试结束断言未出现 console.error / pageerror（导出、复制失败等预期路径也不产生错误）。
  - 动画与播放相关测试使用 Playwright Clock（install → run_for），不依赖真实等待。
"""
from __future__ import annotations

from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
APP_URL = (ROOT / "reference" / "index.html").as_uri()


class App:
    def __init__(self, page, errors, clock=False):
        self.page = page
        self.errors = errors
        self.clock = clock

    # ---------- 导航 ----------
    def goto(self, hash_=""):
        self.page.goto(APP_URL + hash_)
        self.page.wait_for_selector('body[data-ready="true"]', state="attached", timeout=10000)
        return self

    def run(self, ms):
        """仅 clock 模式：推进虚拟时间。"""
        assert self.clock, "run() 只用于 clock 夹具"
        self.page.clock.run_for(ms)
        return self

    def wait_idle(self, timeout=8000):
        self.page.wait_for_selector('body[data-animating="false"]', state="attached", timeout=timeout)
        return self

    def click_view(self, view, wait=True):
        self.page.locator(f'[data-testid="view-tab"][data-view="{view}"]').click()
        if wait:
            self.wait_idle()
        return self

    def click_month(self, month, wait=True):
        self.page.locator(f'[data-testid="month-btn"][data-month="{month}"]').click()
        if wait:
            self.wait_idle()
        return self

    def click_legend(self, station, wait=True):
        self.page.locator(f'[data-testid="legend-item"][data-station="{station}"]').click()
        if wait:
            self.wait_idle()
        return self

    # ---------- 读取 ----------
    def state(self):
        return self.page.evaluate(
            """() => {
              const b = document.body;
              const q = (s) => document.querySelector(s);
              return {
                ready: b.dataset.ready, view: b.dataset.view, month: Number(b.dataset.month),
                station: b.dataset.station || '', animating: b.dataset.animating, playing: b.dataset.playing,
                hash: location.hash, title: q('[data-testid="chart-title"]').textContent,
                eyebrow: q('[data-testid="view-eyebrow"]').textContent,
                subtitle: q('[data-testid="view-subtitle"]').textContent,
                hint: q('[data-testid="view-hint"]').textContent,
                insight: q('[data-testid="insight"]').textContent,
                live: q('[data-testid="live-status"]').textContent,
                chartDesc: q('#chart-desc').textContent,
                scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth,
                scrollH: document.documentElement.scrollHeight,
                svgW: Number(q('#chart').getAttribute('width')), svgH: Number(q('#chart').getAttribute('height')),
                viewBox: q('#chart').getAttribute('viewBox'),
                wrapW: Math.round(q('[data-testid="chart-wrap"]').clientWidth),
                historyLen: history.length,
              };
            }"""
        )

    def marks(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('[data-testid="mark"]')].map(m => ({
              key: m.dataset.key, station: m.dataset.station, month: Number(m.dataset.month),
              x: Number(m.dataset.cx), y: Number(m.dataset.cy), w: Number(m.dataset.w), h: Number(m.dataset.h),
              r: Number(m.dataset.r), rot: Number(m.dataset.rot), opacity: Number(m.dataset.opacity),
              fillOpacity: Number(m.dataset.fillOpacity || m.getAttribute('data-fill-opacity')),
              visible: m.dataset.visible === 'true', selected: m.dataset.selected === 'true',
              missing: m.dataset.missing === 'true', stroke: m.getAttribute('stroke'),
              strokeWidth: Number(m.getAttribute('stroke-width')), fill: m.getAttribute('fill'),
              pointerEvents: m.getAttribute('pointer-events'), d: m.getAttribute('d') || '',
            }))"""
        )

    def mark(self, key):
        for m in self.marks():
            if m["key"] == key:
                return m
        raise AssertionError(f"找不到标记 {key}")

    def visible_keys(self):
        return [m["key"] for m in self.marks() if m["visible"]]

    def lines(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('[data-testid="station-line"]')].map(l => ({
              station: l.dataset.station, points: Number(l.dataset.points),
              opacity: Number(l.getAttribute('opacity')), width: Number(l.getAttribute('stroke-width')),
              selected: l.dataset.selected === 'true', stroke: l.getAttribute('stroke'), d: l.getAttribute('d') || '',
            }))"""
        )

    def line(self, station):
        for l in self.lines():
            if l["station"] == station:
                return l
        raise AssertionError(f"找不到折线 {station}")

    def line_layer_opacity(self):
        return float(self.page.locator('[data-testid="line-layer"]').get_attribute("opacity") or 0)

    def band(self):
        return self.page.evaluate(
            """() => { const r = document.querySelector('[data-testid="month-band"]'); return {
              x: Number(r.getAttribute('x')), y: Number(r.getAttribute('y')), w: Number(r.getAttribute('width')),
              h: Number(r.getAttribute('height')), opacity: Number(r.getAttribute('opacity')) }; }"""
        )

    def wedge(self):
        return self.page.evaluate(
            """() => { const w = document.querySelector('[data-testid="month-wedge"]'); return {
              opacity: Number(w.getAttribute('opacity')), angle: Number(w.getAttribute('data-angle')),
              d: w.getAttribute('d') || '' }; }"""
        )

    def ghost(self):
        return self.page.evaluate(
            """() => { const g = document.querySelector('[data-testid="missing-ghost"]'); const r = g.querySelector('rect');
              return { opacity: Number(g.getAttribute('opacity')), visible: g.dataset.visible === 'true',
                x: Number(r.getAttribute('x')), y: Number(r.getAttribute('y')), w: Number(r.getAttribute('width')),
                h: Number(r.getAttribute('height')), text: g.querySelector('text').textContent }; }"""
        )

    def labels(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('[data-testid="cell-label"]')].map(t => ({
              key: t.dataset.key, text: t.textContent, x: Number(t.getAttribute('x')), y: Number(t.getAttribute('y')),
              opacity: Number(t.getAttribute('opacity')), visible: t.dataset.visible === 'true' }))"""
        )

    def static_texts(self, view):
        return self.page.evaluate(
            """(v) => { const g = document.querySelector(`[data-testid="static-${v}"]`); return g ? [...g.querySelectorAll('text')].map(t => t.textContent) : []; }""",
            view,
        )

    def static_opacity(self, view):
        return self.page.evaluate(
            """(v) => { const g = document.querySelector(`[data-testid="static-${v}"]`); return g ? Number(g.getAttribute('opacity')) : null; }""",
            view,
        )

    def kpis(self):
        return self.page.evaluate(
            """() => Object.fromEntries([...document.querySelectorAll('[data-testid^="kpi-"]')].map(e => [e.dataset.testid, e.innerText.replace(/\\s+/g, ' ').trim()]))"""
        )

    def legend(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('[data-testid="legend-item"]')].map(e => ({
              station: e.dataset.station, name: e.querySelector('.legend-name').textContent,
              val: e.querySelector('.legend-val').textContent,
              pressed: e.getAttribute('aria-pressed') === 'true', active: e.classList.contains('is-active'),
              swatch: e.querySelector('.swatch').className }))"""
        )

    def station_detail(self):
        return self.page.evaluate(
            """() => { const d = document.querySelector('[data-testid="station-detail"]'); return {
              station: d.dataset.station, text: d.innerText.replace(/\\s+/g, ' ').trim(),
              chip: document.querySelector('[data-testid="station-chip"]').textContent }; }"""
        )

    def tooltip(self):
        return self.page.evaluate(
            """() => { const t = document.querySelector('[data-testid="tooltip"]'); return {
              hidden: t.hidden, text: t.textContent, left: t.style.left, top: t.style.top }; }"""
        )

    def tabs(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('[data-testid="view-tab"]')].map(e => ({
              view: e.dataset.view, selected: e.getAttribute('aria-selected') === 'true',
              tabindex: e.getAttribute('tabindex'), role: e.getAttribute('role'),
              controls: e.getAttribute('aria-controls'), active: e.classList.contains('is-active'),
              text: e.innerText.replace(/\\s+/g, ' ').trim() }))"""
        )

    def month_buttons(self):
        return self.page.evaluate(
            """() => [...document.querySelectorAll('[data-testid="month-btn"]')].map(e => ({
              month: Number(e.dataset.month), checked: e.getAttribute('aria-checked') === 'true',
              tabindex: e.getAttribute('tabindex'), role: e.getAttribute('role'),
              text: e.innerText.replace(/\\s+/g, ' ').trim(),
              w: Math.round(e.getBoundingClientRect().width), h: Math.round(e.getBoundingClientRect().height) }))"""
        )

    def table(self):
        return self.page.evaluate(
            """() => { const t = document.querySelector('[data-testid="data-table"]'); return {
              headers: [...t.querySelectorAll('thead th')].map(th => th.textContent.trim()),
              rows: [...t.querySelectorAll('tbody tr')].map(tr => [...tr.querySelectorAll('td')].map(td => td.textContent.trim())),
              rowClasses: [...t.querySelectorAll('tbody tr')].map(tr => tr.className),
              rowCount: t.querySelectorAll('tbody tr').length,
              hidden: document.querySelector('[data-testid="data-table-wrap"]').hidden,
              expanded: document.querySelector('[data-testid="table-toggle"]').getAttribute('aria-expanded'),
              caption: t.querySelector('caption') ? t.querySelector('caption').textContent.trim() : '',
              scopeCount: t.querySelectorAll('thead th[scope="col"]').length,
            }; }"""
        )

    def play_button(self):
        return self.page.evaluate(
            """() => { const b = document.querySelector('[data-testid="play-toggle"]'); return { text: b.textContent.trim(), pressed: b.getAttribute('aria-pressed') === 'true' }; }"""
        )

    def element_metrics(self, selector):
        return self.page.evaluate(
            """(sel) => { const e = document.querySelector(sel); if (!e) return null; const r = e.getBoundingClientRect();
              return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height),
                top: Math.round(r.top), bottom: Math.round(r.bottom), left: Math.round(r.left), right: Math.round(r.right) }; }""",
            selector,
        )


def _make_context(browser, **kwargs):
    opts = {"viewport": {"width": 1440, "height": 960}, "offline": True, "accept_downloads": True}
    opts.update(kwargs)
    return browser.new_context(**opts)


def _attach(page):
    errors = []
    page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    return errors


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        yield b
        b.close()


@pytest.fixture
def app(browser):
    ctx = _make_context(browser)
    page = ctx.new_page()
    errors = _attach(page)
    a = App(page, errors).goto()
    yield a
    assert not a.errors, f"页面出现错误：{a.errors}"
    ctx.close()


@pytest.fixture
def clock_app(browser):
    """虚拟时钟：用于动画中帧、打断、播放与精确时长断言。"""
    ctx = _make_context(browser)
    page = ctx.new_page()
    errors = _attach(page)
    page.clock.install(time="2026-12-22T00:00:00Z")
    a = App(page, errors, clock=True).goto()
    # 固定起点：跳到一个未来的整点并暂停，避免实时时钟与 pause_at 的竞争（Cannot fast-forward to the past）。
    page.clock.pause_at("2026-12-22T00:00:10Z")
    yield a
    assert not a.errors, f"页面出现错误：{a.errors}"
    ctx.close()


@pytest.fixture
def mobile_app(browser):
    ctx = _make_context(browser, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
    page = ctx.new_page()
    errors = _attach(page)
    a = App(page, errors).goto()
    yield a
    assert not a.errors, f"页面出现错误：{a.errors}"
    ctx.close()


@pytest.fixture
def reduced_app(browser):
    ctx = _make_context(browser, reduced_motion="reduce")
    page = ctx.new_page()
    errors = _attach(page)
    page.clock.install(time="2026-12-22T00:00:00Z")
    a = App(page, errors, clock=True).goto()
    page.clock.pause_at("2026-12-22T00:00:10Z")
    yield a
    assert not a.errors, f"页面出现错误：{a.errors}"
    ctx.close()
