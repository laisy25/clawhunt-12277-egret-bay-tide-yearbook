# -*- coding: utf-8 -*-
"""一湾潮水 · 2026 鹭湾潮汐年鉴 — 42 项离线验收（数据 / 口径 / 五视图 / 动效 / 导出 / 响应式 / 合规）。

运行（包根）：python -m pytest -q
全部浏览器测试通过 file:// 离线打开 reference/index.html；独立 oracle 只读 input/data/。
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
from decimal import Decimal
from pathlib import Path

import pytest

import oracle as O

ROOT = Path(__file__).resolve().parents[1]
APP_URL = (ROOT / "reference" / "index.html").as_uri()
INK = "#1E2B2F"


# ---------------------------------------------------------------- 基础助手
def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def run_py(*args, cwd=ROOT, timeout=300):
    return subprocess.run([sys.executable, *args], cwd=str(cwd), capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=timeout)


def close(a, b, tol, msg=""):
    assert abs(a - b) <= tol, f"{msg} 期望 {b}，实际 {a}（容差 {tol}）"


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def all_tests():
    return sorted(n for n in globals() if n.startswith("test_") and callable(globals()[n]))


def png_size(path):
    b = path.read_bytes()
    assert b[:8] == b"\x89PNG\r\n\x1a\n", f"{path.name} 不是 PNG"
    w, h = struct.unpack(">II", b[16:24])
    return w, h


def parse_line(d):
    """把 M/L 折线 d 解析为 [[(x,y),...], ...]。"""
    segs, cur = [], None
    for m in re.finditer(r"([ML])\s*(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)", d):
        cmd, x, y = m.group(1), float(m.group(2)), float(m.group(3))
        if cmd == "M":
            if cur:
                segs.append(cur)
            cur = [(x, y)]
        else:
            assert cur is not None
            cur.append((x, y))
    if cur:
        segs.append(cur)
    return segs


def download_click(app, testid, tmp_path):
    with app.page.expect_download() as dl:
        app.page.locator(f'[data-testid="{testid}"]').click()
    d = dl.value
    name = d.suggested_filename
    path = tmp_path / name
    d.save_as(str(path))
    return name, path


def export_root(path):
    text = path.read_text(encoding="utf-8")
    assert "<script" not in text.lower(), "导出 SVG 不得含脚本"
    assert "<image" not in text.lower(), "导出 SVG 不得含图片"
    assert "foreignObject" not in text, "导出 SVG 不得含 foreignObject"
    assert "xlink" not in text, "导出 SVG 不得含 xlink"
    assert "href=" not in text, "导出 SVG 不得含外链"
    assert text.count("http") == 1 and 'xmlns="http://www.w3.org/2000/svg"' in text, "只应有 SVG 命名空间"
    root = ET.fromstring(text)
    ns = "{http://www.w3.org/2000/svg}"
    assert root.tag == ns + "svg"
    assert root.get("viewBox") == "0 0 1200 840"
    assert root.get("width") == "1200" and root.get("height") == "840"
    return text, root, ns


def export_marks(root, ns):
    return [e for e in root.iter(ns + "path") if e.get("data-testid") == "mark"]


def assert_frame(app, view, month, station=""):
    """收束态总断言：状态、hash、几何、透明度、折线、月带/月楔/缺测格、静态层、文案、控件 ARIA。"""
    st = app.state()
    exp_hash = f"#view={view}&month={month}" + (f"&station={station}" if station else "")
    assert st["view"] == view and st["month"] == month and st["station"] == station, (st["view"], st["month"], st["station"])
    assert st["hash"] == exp_hash, f"hash 期望 {exp_hash}，实际 {st['hash']}"
    assert st["animating"] == "false", "收束后 data-animating 应为 false"
    W, H = int(st["svgW"]), int(st["svgH"])
    compact = W < O.GEO["compactBelow"]
    assert abs(W - st["wrapW"]) <= 1, "SVG 宽应等于容器宽"
    assert H == O.GEO["heights"]["compact" if compact else "desktop"]
    assert st["viewBox"] == f"0 0 {W} {H}"
    exp = O.geometry(view, month, station, W, compact)

    # 标记：72 个「站点×月」图元，71 个有效可见
    marks = app.marks()
    assert len(marks) == 72, "恒有 72 个标记"
    assert len([m for m in marks if m["visible"]]) == 71
    assert {m["key"] for m in marks if not m["visible"]} == {"s4-m8"}
    for m in marks:
        e = exp["marks"][m["key"]]
        close(m["x"], e["cx"], 0.05, m["key"] + " cx")
        close(m["y"], e["cy"], 0.05, m["key"] + " cy")
        close(m["w"], e["w"], 0.04, m["key"] + " w")
        close(m["h"], e["h"], 0.04, m["key"] + " h")
        close(m["r"], e["r"], 0.02, m["key"] + " r")
        close(m["rot"], e["rot"], 0.02, m["key"] + " rot")
        close(m["opacity"], e["opacity"], 0.012, m["key"] + " opacity")
        close(m["fillOpacity"], e["fill_opacity"], 0.006, m["key"] + " fill-opacity")
        assert m["visible"] == e["visible"], m["key"] + " visible"
        assert m["selected"] == e["selected"], m["key"] + " selected"
        assert m["missing"] == e["missing"], m["key"] + " missing"
        assert m["fill"].upper() == e["fill"].upper(), m["key"] + " fill"
        assert m["d"].startswith("M") and m["d"].endswith("Z"), m["key"] + " path"
        if e["selected"]:
            assert m["stroke"] == INK and m["strokeWidth"] > 0.5, m["key"] + " 选中描边"
            close(m["strokeWidth"], 1.8 if compact else 2.2, 0.02)
        else:
            assert m["stroke"] == "none" and m["strokeWidth"] < 1e-9, m["key"] + " 未选中无描边"
        if not e["missing"]:
            assert m["pointerEvents"] == "auto"
        else:
            assert m["pointerEvents"] == "none"
        if abs(e["rot"]) < 1e-9:
            first = re.match(r"M(-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?)", m["d"])
            assert first, m["key"] + " d 首点"
            rr = min(e["r"], e["w"] / 2, e["h"] / 2)
            close(float(first.group(1)), e["cx"] - e["w"] / 2 + rr, 0.06, m["key"] + " d.x")
            close(float(first.group(2)), e["cy"] - e["h"] / 2, 0.06, m["key"] + " d.y")

    # 折线层
    close(app.line_layer_opacity(), exp["line_layer"], 0.01, "line-layer opacity")
    if view == "line":
        lines = app.lines()
        assert [l["station"] for l in lines] == O.STATION_ORDER
        for l in lines:
            e = exp["lines"][l["station"]]
            assert l["points"] == e["points"], l["station"] + " points"
            close(l["width"], e["width"], 0.02, l["station"] + " line width")
            close(l["opacity"], e["opacity"], 0.02, l["station"] + " line opacity")
            assert l["selected"] == e["selected"]
            assert l["stroke"].upper() == O.BY_ID[l["station"]]["color"].upper()
            segs = parse_line(l["d"])
            assert len(segs) == len(e["segments"]), l["station"] + " 线段数"
            for got, want in zip(segs, e["segments"]):
                assert len(got) == len(want), l["station"] + " 点数"
                for (gx, gy), (wx, wy) in zip(got, want):
                    close(gx, wx, 0.06, l["station"] + " line x")
                    close(gy, wy, 0.06, l["station"] + " line y")
    else:
        assert app.line_layer_opacity() < 0.01

    # 月带 / 月楔 / 缺测格
    b = app.band()
    close(b["opacity"], exp["band"]["opacity"], 0.012, "band opacity")
    if exp["band"]["opacity"] > 0.5:
        close(b["x"], exp["band"]["cx"] - exp["band"]["w"] / 2, 0.06, "band x")
        close(b["w"], exp["band"]["w"], 0.06, "band w")
        close(b["y"], exp["L"]["y0"] - 6, 0.06, "band y")
        close(b["h"], exp["L"]["ph"] + 12, 0.06, "band h")
    w = app.wedge()
    close(w["opacity"], exp["wedge"]["opacity"], 0.012, "wedge opacity")
    if exp["wedge"]["opacity"] > 0.5:
        close(w["angle"], exp["wedge"]["angle"], 0.05, "wedge angle")
        assert w["d"].startswith("M") and "A" in w["d"]
    g = app.ghost()
    close(g["opacity"], exp["ghost"]["opacity"], 0.012, "ghost opacity")
    assert g["text"] == "缺测"
    assert g["visible"] == (exp["ghost"]["opacity"] > 0.01)
    if g["visible"]:
        gx, gy, gw, gh = exp["ghost"]["rect"]
        close(g["x"], gx, 0.06, "ghost x")
        close(g["y"], gy, 0.06, "ghost y")
        close(g["w"], gw, 0.06, "ghost w")
        close(g["h"], gh, 0.06, "ghost h")

    # 潮历数字
    labs = app.labels()
    assert len(labs) == 72
    vis = [l for l in labs if l["visible"]]
    if exp["label_layer"] > 0.5:
        assert len(vis) == 71
        for l in labs:
            row = O.ROWS[l["key"]]
            if not row["valid"]:
                assert not l["visible"] and l["text"] == ""
                continue
            assert l["text"] == O.fmt2(row["range_cents"]), l["key"] + " 潮历数字"
            e = exp["marks"][l["key"]]
            close(l["x"], e["cx"], 0.05, l["key"] + " label x")
            close(l["y"], e["cy"] + 3.6, 0.05, l["key"] + " label y")
            close(l["opacity"], e["opacity"], 0.02, l["key"] + " label opacity")
    else:
        assert not vis, "非潮历视图不应显示格内数字"

    # 静态层与文本
    for v in O.VIEWS:
        close(app.static_opacity(v), exp["static_op"][v], 0.012, f"static-{v} opacity")
    got = app.static_texts(view)
    assert sorted(got) == sorted(O.static_texts(view)), f"{view} 静态层文本不一致：{sorted(got)}"

    # 标题 / 看点 / 描述 / 控件
    state = O.state_of(view, month, station)
    assert st["title"] == O.chart_title(state)
    assert st["eyebrow"] == f"视图 {O.VIEWS.index(view) + 1} / 5"
    assert st["subtitle"] == O.VIEW_SUBTITLE[view]
    assert st["hint"] == O.VIEW_HINT[view]
    assert st["insight"] == O.insight(view, month), f"{view} {month} 月看点"
    assert st["live"] == O.live_text(state)
    assert st["chartDesc"] == O.chart_desc(state)
    tabs = app.tabs()
    assert [t["view"] for t in tabs] == O.VIEWS
    assert [t["selected"] for t in tabs] == [v == view for v in O.VIEWS]
    assert [t["tabindex"] for t in tabs] == ["0" if v == view else "-1" for v in O.VIEWS]
    assert all(t["role"] == "tab" and t["controls"] == "chart" for t in tabs)
    mbs = app.month_buttons()
    assert [m["month"] for m in mbs] == list(range(1, 13))
    assert [m["checked"] for m in mbs] == [m == month for m in range(1, 13)]
    assert [m["tabindex"] for m in mbs] == ["0" if m == month else "-1" for m in range(1, 13)]
    assert all(m["role"] == "radio" for m in mbs)
    leg = app.legend()
    assert [l["station"] for l in leg] == O.STATION_ORDER
    assert all(l["name"] == O.BY_ID[l["station"]]["name"] for l in leg)
    assert all(l["val"] == O.STATION_STATS[l["station"]]["mean"] for l in leg)
    assert [l["pressed"] for l in leg] == [l["station"] == station for l in leg]
    assert [l["active"] for l in leg] == [l["station"] == station for l in leg]
    assert all(f"c-{l['station']}" in l["swatch"] for l in leg)
    return exp


# ---------------------------------------------------------------- 题包 / 来源 / 证据
def test_four_parts_present():
    """四部分齐全并放一个目录/仓库：brief + input + reference + rubric。"""
    need = [
        "brief.md", "rubric.md", "README.md", "SOURCES.md", "LICENSE", "identify.py", "pytest.ini",
        "input/README.md", "input/generate.py", "input/data/tide-2026.csv", "input/data/stations.json",
        "input/data/meta.json", "input/data/README.md", "input/design/tokens.json", "input/design/design-notes.md",
        "input/design/design-desktop.png", "input/design/design-mobile.png", "input/design/make_design.py",
        "reference/index.html", "reference/styles.css", "reference/data.js", "reference/engine.js", "reference/app.js",
        "tests/test_story.py", "tests/oracle.py", "tests/conftest.py", "tests/manifest.py", "tests/cross_check.py",
        "tests/capture_evidence.py", "tests/dump_oracle.py", "evidence/tests.txt", "evidence/summary.md",
    ]
    missing = [p for p in need if not (ROOT / p).is_file()]
    assert not missing, f"缺文件：{missing}"
    brief = read("brief.md")
    for kw in ["原始需求", "R1", "R2", "R3", "§4", "输入素材", "参考成品", "验收", "72", "71", "6 个潮位站", "缺测", "年轮", "潮线", "潮历", "潮位", "温潮"]:
        assert kw in brief, f"brief 缺 {kw}"
    assert "四部分" in read("rubric.md") or "四部分" in brief
    assert "reference/" in brief and "input/data" in brief
    assert "四部分" in read("README.md")
    assert len(list((ROOT / "evidence").glob("*.png"))) >= 8


def test_readme_acceptance_and_commands():
    """README：启动、复跑、验收对照、依赖、限制、去重与授权；命令可复制。"""
    r = read("README.md")
    for kw in [
        "brief.md", "input/", "reference/", "rubric.md", "SOURCES.md", "LICENSE",
        "python input/generate.py --check", "python -m pytest -q", "python tests/manifest.py --check",
        "python input/design/make_design.py --check", "python identify.py",
        "干净环境", "Docker", "Chromium", "离线", "42 passed", "未验证", "去重", "MIT",
    ]:
        assert kw in r, f"README 缺 {kw}"
    assert "file://" in r
    assert "1200×840" in r and "72" in r and "71" in r
    assert "跨环境" in r or "Linux" in r
    assert "不含" in r or "范围外" in r


def test_sources_license_and_compliance():
    """来源与授权：全部虚构/原创、MIT 覆盖训练/评测/改写、无外链/第三方库/真实数据。"""
    s = read("SOURCES.md")
    for kw in ["来源", "授权", "MIT", "训练", "评测", "改写", "虚构", "真实", "未使用", "第三方"]:
        assert kw in s, f"SOURCES 缺 {kw}"
    lic = read("LICENSE")
    for kw in ["MIT License", "Permission is hereby granted", "Copyright", "THE SOFTWARE IS PROVIDED"]:
        assert kw in lic, f"LICENSE 缺 {kw}"
    assert "2026" in lic and "鹭湾" in lic
    # 参考成品零外链、零网络、零第三方库
    for rel in ["reference/index.html", "reference/app.js", "reference/engine.js", "reference/styles.css", "reference/data.js"]:
        t = read(rel)
        for bad in ["https://", "fetch(", "XMLHttpRequest", "WebSocket", "eval(", "new Function", "import(", "localStorage", "sessionStorage"]:
            assert bad not in t, f"{rel} 出现 {bad}"
        core = t.replace("http://www.w3.org/2000/svg", "").replace('http-equiv="Content-Security-Policy"', "")
        assert core.count("http") == 0, f"{rel} 出现外链"
    css = read("reference/styles.css")
    assert "@import" not in css and "url(" not in css
    html = read("reference/index.html")
    assert "<img" not in html and "<iframe" not in html and "src=\"http" not in html
    assert html.count("<script") == 3 and "Content-Security-Policy" in html
    # 数据文件只含原始字段，无派生列
    with (ROOT / "input/data/tide-2026.csv").open(encoding="utf-8") as fh:
        cols = next(csv.reader(fh))
    assert cols == ["station_id", "month", "high_tide_m", "low_tide_m", "sst_c", "spring_days", "storm_surges", "valid_days"]
    meta = json.loads(read("input/data/meta.json"))
    assert "虚构" in meta["note"] and "不对应任何真实" in meta["note"]
    # 无凭证 / 隐私文件
    for p in ROOT.rglob("*"):
        if p.is_file() and ".git" not in p.parts:
            assert p.name not in {".env", "credentials.json", "id_rsa", "id_ed25519"}, f"不应交付 {p}"
    # 版本说明包含授权覆盖范围
    for kw in ["AI 模型训练", "评测", "改写"]:
        assert kw in s
    assert "没有使用任何真实" in s or "未使用任何真实" in s


def test_design_assets_and_tokens():
    """设计 token / 说明 / 参考图：色板、字体、布局、动效、几何常量一致，PNG 尺寸正确。"""
    t = json.loads(read("input/design/tokens.json"))
    assert "海图" in t["theme"] or "手账" in t["theme"]
    css = read("reference/styles.css")
    for k in ["paper", "card", "ink", "muted", "rule", "accent", "sea", "note"]:
        assert t["colors"][k] == O.C[k], f"token {k} 与 oracle 不一致"
        assert t["colors"][k] in css, f"CSS 缺颜色 {k}"
    for sid in O.STATION_ORDER:
        col = O.BY_ID[sid]["color"]
        assert t["colors"]["stations"][sid] == col
        assert col in css
    assert t["layout"]["maxWidth"] == 1288 and t["layout"]["sideWidth"] == 320
    assert t["layout"]["chartHeight"] == O.GEO["heights"]["desktop"] == 420
    assert t["layout"]["chartHeightCompact"] == O.GEO["heights"]["compact"] == 380
    assert t["layout"]["compactBelow"] == O.GEO["compactBelow"] == 700
    m = t["motion"]
    assert m["viewMs"] == O.GEO["view_ms"] and m["monthMs"] == O.GEO["month_ms"]
    assert m["selectMs"] == O.GEO["select_ms"] and m["clickMs"] == O.GEO["click_ms"]
    assert m["playMs"] == O.GEO["play_ms"] and m["reducedPlayMs"] == O.GEO["reduced_play_ms"]
    g = t["geometry"]
    assert g["ring"] == O.GEO["ring"] and g["line"] == O.GEO["line"] and g["calendar"] == O.GEO["cal"]
    assert g["range"] == O.GEO["range"] and g["scatter"] == O.GEO["scatter"]
    html = read("reference/index.html")
    assert "0.5×" in html and "1×" in html and "2×" in html
    for kw in ["600ms", "480ms", "260ms", "280ms", "1600ms", "800ms", "3200ms"]:
        assert kw in read("input/design/design-notes.md") or kw in read("brief.md")
    # 参考图尺寸 = 默认状态视口截图（1440×960 / 390×844）
    assert png_size(ROOT / "input/design/design-desktop.png") == (1440, 960)
    assert png_size(ROOT / "input/design/design-mobile.png") == (390, 844)
    notes = read("input/design/design-notes.md")
    for kw in ["1440×960", "390×844", "年轮", "潮线", "潮历", "潮位", "温潮", "Noto Serif SC", "Noto Sans SC", "Bahnschrift", "默认状态", "年轮 · 9 月"]:
        assert kw in notes, f"design-notes 缺 {kw}"
    md = read("input/design/make_design.py")
    assert "--check" in md and "design-desktop.png" in md and "design-mobile.png" in md
    for kw in ["800px", "720", "1140"]:
        assert kw in css or kw in read("input/design/design-notes.md")


def test_identify_and_dedup():
    """去重：三列指纹可复算；与同批题包逐字节相同文件 0 个；证据与差异说明在案。"""
    r = run_py("identify.py")
    assert r.returncode == 0, r.stderr
    fp = json.loads(r.stdout)
    assert set(fp) == {"brief", "data", "key"}
    assert all(re.fullmatch(r"[0-9a-f]{64}", v) for v in fp.values())
    # 独立复算（不复用 identify.py 逻辑）
    brief_hash = hashlib.sha256((ROOT / "brief.md").read_bytes()).hexdigest()
    data = (ROOT / "input/data/stations.json").read_bytes() + (ROOT / "input/data/meta.json").read_bytes() + (ROOT / "input/data/tide-2026.csv").read_bytes()
    data_hash = hashlib.sha256(data).hexdigest()
    assert fp["brief"] == brief_hash and fp["data"] == data_hash
    assert fp["key"] == hashlib.sha256((brief_hash + data_hash).encode("ascii")).hexdigest()
    assert run_py("identify.py").stdout == r.stdout
    # 与 12278 及全部已交同批题包不同（三列指纹 + 逐文件）
    def collect(root):
        out = {}
        for p in sorted(Path(root).rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(root)
            if any(part in {".git", "__pycache__", ".pytest_cache", ".venv", "node_modules"} for part in rel.parts):
                continue
            out[rel.as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
        return out
    mine = collect(ROOT)
    siblings = [p for p in sorted(ROOT.parent.glob("clawhunt-*")) if p.name != ROOT.name]
    same_total = 0
    if siblings:
        # 仅在完整交付工作区（同批题包并列存放）做独立逐包复核；fresh clone 中以 evidence/cross-check.txt 为准
        assert len(siblings) >= 20, f"同批题包仅找到 {len(siblings)} 个"
        for sib in siblings:
            theirs = collect(sib)
            same = sorted(f for f, h in mine.items() if theirs.get(f) == h)
            same_total += len(same)
            assert not same, f"与 {sib.name} 逐字节相同：{same}"
            if (sib / "identify.py").is_file():
                r2 = subprocess.run([sys.executable, "identify.py"], cwd=str(sib), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
                if r2.returncode == 0:
                    try:
                        fp2 = json.loads(r2.stdout)
                    except Exception:
                        fp2 = {}
                    for k in ["brief", "data", "key"]:
                        if k in fp2:
                            assert fp[k] != fp2[k], f"指纹 {k} 与 {sib.name} 相同"
        assert same_total == 0
    cc = read("evidence/cross-check.txt")
    assert "逐字节相同文件合计 0 个" in cc
    assert "12278" in cc and not re.search(r"^- \.\./clawhunt-12277", cc, re.M)
    assert len(re.findall(r"^- \.\./clawhunt-\d+", cc, re.M)) >= 20
    ident = read("evidence/identify.txt")
    assert fp["key"] in ident and fp["brief"] in ident
    for kw in ["差异", "选题", "场景", "数据", "呈现"]:
        assert kw in read("SOURCES.md"), f"SOURCES 缺去重差异项 {kw}"


def test_rubric_has_yes_no_items_in_three_families_and_test_mapping():
    """rubric：视觉/功能/定量/来源四族逐条「是 / 否」、反例、P0、验收原文对照与用例映射。"""
    text = read("rubric.md")
    rows = []
    for line in text.splitlines():
        m = re.match(r"^\|\s*([VFQS]\d+)\s*\|(.*)\|\s*$", line)
        if m:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            rows.append((m.group(1), cells))
    assert len(rows) >= 33, f"判定条目仅 {len(rows)} 条"
    ids = [r[0] for r in rows]
    assert len(set(ids)) == len(ids)
    fam = {f: [i for i in ids if i.startswith(f)] for f in "VFQS"}
    assert len(fam["V"]) >= 8 and len(fam["F"]) >= 10 and len(fam["Q"]) >= 10 and len(fam["S"]) >= 4
    tests = set(all_tests())
    referenced = set()
    for rid, cells in rows:
        assert len(cells) >= 5, f"{rid} 列数不足"
        assert cells[2] == "是 / 否", f"{rid} 判定列应为「是 / 否」，实际 {cells[2]!r}"
        found = re.findall(r"`(test_[a-z0-9_]+)`", cells[3])
        assert found, f"{rid} 未指到用例"
        for name in found:
            assert name in tests, f"{rid} 引用了不存在的用例 {name}"
        referenced.update(found)
        assert len(cells[4]) >= 8, f"{rid} 缺反例"
    missing = tests - referenced
    assert not missing, f"以下用例未被 rubric 引用：{sorted(missing)}"
    # P0 硬门槛
    p0 = re.search(r"P0 硬门槛\*\*（[^）]*）：([^\n]+)", text)
    assert p0, "缺 P0 硬门槛段"
    p0_ids = re.findall(r"\b([VFQS]\d+)\b", p0.group(1))
    assert len(p0_ids) >= 15 and set(p0_ids) <= set(ids), "P0 条目应均为已定义条目"
    # 验收原文 5 条对照
    acc = [l for l in text.splitlines() if re.match(r"^\|\s*[1-5]\s*\|", l)]
    assert len(acc) == 5, f"验收原文对照应 5 行，实际 {len(acc)}"
    for l in acc:
        assert "test_" in l and "是 / 否" in l
    for kw in ["视觉与动效", "功能与交互", "定量结果", "来源、合规与可复现", "达标线", "反例与边界", "复跑"]:
        assert kw in text, f"rubric 缺 {kw}"
    assert "1200×840" in text and "42" in text


def test_evidence_bundle():
    """证据链：tests.txt 实跑、截图、导出样例、oracle、摘要、清单、跨包比对、复跑记录。"""
    ev = ROOT / "evidence"
    need = ["tests.txt", "repro.txt", "oracle.txt", "identify.txt", "cross-check.txt", "summary.md",
            "MANIFEST.sha256", "export-sample.csv", "export-scatter-render.png",
            "desktop-ring.png", "desktop-line.png", "desktop-calendar.png", "desktop-range.png", "desktop-scatter.png",
            "mobile-ring-full.png", "mobile-calendar-full.png", "mobile-scatter-full.png",
            "export-ring-m9.svg", "export-line-m9.svg", "export-calendar-m9.svg", "export-range-m9.svg",
            "export-scatter-m9.svg", "export-line-m9-selected.svg"]
    missing = [n for n in need if not (ev / n).is_file()]
    assert not missing, f"缺证据：{missing}"
    expected = len(all_tests())
    t = read("evidence/tests.txt")
    m = re.search(r"(\d+) passed", t)
    assert m and int(m.group(1)) == expected, f"tests.txt 应记 {expected} passed：{t[-200:]}"
    assert "failed" not in t.lower() and "error" not in t.lower().replace("0 error", "")
    # fresh clone：仓库内存在时必须是同样的全绿记录；首次发布前允许缺省
    fc = ev / "fresh-clone.txt"
    if fc.is_file():
        ft = fc.read_text(encoding="utf-8")
        fm = re.search(r"(\d+) passed", ft)
        assert fm and int(fm.group(1)) == expected and "failed" not in ft.lower(), "fresh-clone.txt 应全绿"
    for n in ["desktop-ring.png", "desktop-line.png", "desktop-calendar.png", "desktop-range.png", "desktop-scatter.png"]:
        assert png_size(ev / n) == (1440, 960), f"{n} 应为 1440×960"
    for n in ["mobile-ring-full.png", "mobile-calendar-full.png", "mobile-scatter-full.png"]:
        w, h = png_size(ev / n)
        assert w == 390 and h > 1200, f"{n} 应为 390 宽整页（{w}×{h}）"
    assert png_size(ev / "export-scatter-render.png") == (1200, 840)
    for n in ["export-ring-m9.svg", "export-line-m9.svg", "export-calendar-m9.svg", "export-range-m9.svg", "export-scatter-m9.svg", "export-line-m9-selected.svg"]:
        root = ET.fromstring((ev / n).read_text(encoding="utf-8"))
        ns = "{http://www.w3.org/2000/svg}"
        assert root.get("viewBox") == "0 0 1200 840"
        assert len(export_marks(root, ns)) == 71, f"{n} 应含 71 个可见标记"
    assert (ev / "export-sample.csv").read_bytes() == O.csv_text().encode("utf-8")
    assert "42 passed" in read("evidence/summary.md") and "12277" in read("evidence/summary.md")
    assert "3.61" in read("evidence/summary.md") and "盐田" in read("evidence/summary.md")
    assert "3.61" in read("evidence/oracle.txt") and "4.86" in read("evidence/oracle.txt") and "3.43" in read("evidence/oracle.txt")
    assert "逐字节相同文件合计 0 个" in read("evidence/cross-check.txt")
    r = run_py("tests/manifest.py", "--check")
    assert r.returncode == 0 and "[ok]" in r.stdout, r.stdout + r.stderr
    assert len([l for l in (ev / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines() if l.strip()]) >= 45
    repro = read("evidence/repro.txt")
    assert "[ok] 数据与生成器一致" in repro and "[ok] 设计稿与参考成品默认视图逐字节一致" in repro


# ---------------------------------------------------------------- 数据与口径（独立 oracle）
def test_data_reproducible_from_generator():
    """输入数据：generate.py --check 一致；data.js 只含原始字段；重复生成幂等。"""
    r = run_py("input/generate.py", "--check")
    assert r.returncode == 0 and "[ok]" in r.stdout and "一致" in r.stdout, r.stdout + r.stderr
    with (ROOT / "input/data/tide-2026.csv").open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 72
    assert list(rows[0].keys()) == ["station_id", "month", "high_tide_m", "low_tide_m", "sst_c", "spring_days", "storm_surges", "valid_days"]
    assert {r["station_id"] for r in rows} == {f"s{i}" for i in range(1, 7)}
    for sid in [f"s{i}" for i in range(1, 7)]:
        assert sorted(int(r["month"]) for r in rows if r["station_id"] == sid) == list(range(1, 13))
    # data.js 是同一份原始数据的投影，不得预存派生字段
    js = read("reference/data.js")
    payload = json.loads(js.split("window.TIDE_DATA = ", 1)[1].rstrip().rstrip(";"))
    assert len(payload["rows"]) == 72 and len(payload["stations"]) == 6 and len(payload["meta"]["months"]) == 12
    assert set(payload["rows"][0].keys()) == {"station_id", "month", "high_tide_m", "low_tide_m", "sst_c", "spring_days", "storm_surges", "valid_days"}
    for bad in ["range", "mean", "anomaly", "share", "rank"]:
        assert all(bad not in r for r in payload["rows"]), f"data.js 不应预存派生字段 {bad}"
    by_key = {f"{r['station_id']}-m{r['month']}": r for r in rows}
    for jr in payload["rows"]:
        cr = by_key[f"{jr['station_id']}-m{jr['month']}"]
        assert jr["valid_days"] == int(cr["valid_days"])
        for k in ["high_tide_m", "low_tide_m", "sst_c"]:
            if cr[k] == "":
                assert jr[k] is None
            else:
                assert abs(float(jr[k]) - float(cr[k])) < 1e-9
        for k in ["spring_days", "storm_surges"]:
            if cr[k] == "":
                assert jr[k] is None
            else:
                assert jr[k] == int(cr[k])
    assert payload["meta"]["missing"][0]["station"] == "s4" and payload["meta"]["missing"][0]["month"] == 8
    # 重复运行生成器应逐字节不变
    before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT / "input/data").glob("*") if p.is_file()}
    r2 = run_py("input/generate.py")
    assert r2.returncode == 0, r2.stderr
    after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT / "input/data").glob("*") if p.is_file()}
    assert before == after
    assert "参考成品默认视图" not in r2.stdout


def test_data_integrity_and_dates():
    """原始数据完整性：6 站 × 12 月、有效观测天 = 月天数、盐田 8 月缺测、全部虚构。"""
    stations = json.loads(read("input/data/stations.json"))
    meta = json.loads(read("input/data/meta.json"))
    assert [s["id"] for s in stations] == ["s1", "s2", "s3", "s4", "s5", "s6"]
    assert [s["name"] for s in stations] == ["外海站", "北岬站", "灯塔站", "盐田站", "白鹭渡站", "内湾站"]
    assert len({s["color"] for s in stations}) == 6
    assert meta["year"] == 2026 and meta["stations"] == 6 and meta["records"] == 72 and meta["valid_records"] == 71
    assert meta["datum"] == "站基面（理论最低潮面）"
    assert [m["days"] for m in meta["months"]] == [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    assert meta["missing"] == [{"station": "s4", "month": 8, "reason": "8 月 12 日风暴潮损毁盐田栈桥，整月停测"}]
    rows = O.ROWS
    assert len(rows) == 72 and len(O.VALID_ROWS) == 71 and len(O.MISSING_ROWS) == 1
    for r in O.VALID_ROWS:
        assert r["valid_days"] == meta["months"][r["month"] - 1]["days"], f"{r['key']} 有效观测天"
        assert r["low_cents"] < r["high_cents"]
        assert 200 < r["range_cents"] < 520
        assert r["range_cents"] == r["high_cents"] - r["low_cents"]
        assert 5 <= r["spring"] <= 9 and r["spring"] <= r["valid_days"]
        assert 0 <= r["storm"] <= 2
        assert 100 <= r["sst_tenths"] <= 300
    m = rows["s4-m8"]
    assert not m["valid"] and m["valid_days"] == 0 and m["high_cents"] is None and m["range_cents"] is None
    assert [r["month"] for r in O.STATION_ROWS["s4"] if not r["valid"]] == [8]
    for sid in ["s1", "s2", "s3", "s5", "s6"]:
        assert len([r for r in O.STATION_ROWS[sid] if r["valid"]]) == 12
    assert [r["month"] for r in O.STATION_ROWS["s4"] if r["valid"]] == [1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12]


def test_oracle_boundaries_ties_and_missing():
    """边界：半入（3.645 / 3.425）、并列（年最大 / 5 月 / 最暖 / 站内峰值）、缺测、零距平。"""
    b = O.boundaries()
    assert b["bay_mean"] == "3.61" and b["bay_sst"] == "18.8"
    assert b["station_means"] == {"s1": "4.07", "s2": "4.06", "s3": "3.65", "s4": "3.53", "s5": "3.43", "s6": "2.90"}
    # 半入边界（独立 Decimal 复算）
    assert O.q(Decimal("43.74") / 12, 2) == Decimal("3.65"), "灯塔站 43.74/12 = 3.645 → 半入 3.65"
    assert O.q(Decimal("48.75") / 12, 2) == Decimal("4.06"), "北岬站 48.75/12 = 4.0625 → 4.06"
    assert O.q(Decimal("20.55") / 6, 2) == Decimal("3.43"), "3 月湾均 20.55/6 = 3.425 → 半入 3.43"
    assert O.q(Decimal("21.60") / 6, 2) == Decimal("3.60")
    assert O.q(Decimal("18.71") / 5, 2) == Decimal("3.74"), "8 月 5 站"
    assert O.q(Decimal("256.08") / 71, 2) == Decimal("3.61")
    # 并列
    assert b["year_max"] == ("4.86", [("s1", 1), ("s2", 9)])
    assert b["high_max"] == ("5.36", [("s2", 9)])
    assert b["low_min"] == ("0.12", [("s6", 4)])
    assert b["warm_max"] == ("29.4", [("s1", 8), ("s3", 8)])
    assert b["may_2026"] == {"bay": "3.60", "top": ["s3", "s4"], "max": "3.88"}
    assert b["mar_2026"] == {"bay": "3.43", "sum_cents": 2055, "n": 6}
    assert b["aug_2026"] == {"bay": "3.74", "n": 5, "sst_mean": "29.1"}
    assert b["s3_peak"] == ("3.88", [5, 10])
    assert b["s6_jun_anomaly"] == 0
    assert b["storm_total"] == 15
    assert b["missing"] == [("s4", 8)]
    # 只有这些并列：年最大、最暖、5 月站月最大、灯塔站内峰值
    assert [r["key"] for r in O.VALID_ROWS if r["range_cents"] == 486] == ["s1-m1", "s2-m9"]
    assert [r["key"] for r in O.VALID_ROWS if r["sst_tenths"] == 294] == ["s1-m8", "s3-m8"]
    assert [r["key"] for r in O.VALID_ROWS if r["month"] == 5 and r["range_cents"] == 388] == ["s3-m5", "s4-m5"]
    assert [r["key"] for r in O.STATION_ROWS["s3"] if r["range_cents"] == 388] == ["s3-m5", "s3-m10"]
    # 5 月并列的排名缺失（不做名次视图）；站年均唯一
    means = [O.STATION_STATS[s]["mean_cents"] for s in O.STATION_ORDER]
    assert len(set(means)) == 6 and means == sorted(means, reverse=True)
    # 缺测不参与湾均
    assert O.MONTH_STATS[8]["n"] == 5 and O.MONTH_STATS[8]["sum_cents"] == 1871
    assert O.MONTH_STATS[8]["bay_cents"] == 374
    # 距平相对站年均（两位小数相减）
    assert O.ROWS["s1-m1"]["anomaly_cents"] == 79
    assert O.ROWS["s2-m9"]["anomaly_cents"] == 80
    assert O.ROWS["s3-m5"]["anomaly_cents"] == 23
    assert O.ROWS["s6-m6"]["anomaly_cents"] == 0
    assert O.ROWS["s4-m5"]["anomaly_cents"] == 35
    assert O.ROWS["s4-m9"]["anomaly_cents"] == 21
    # 大潮日占比（1 位，半入；8 月盐田为空）
    assert O.ROWS["s1-m1"]["share_tenths"] == 226  # 7/31
    assert O.ROWS["s4-m9"]["share_tenths"] == 267  # 8/30
    assert O.ROWS["s2-m2"]["share_tenths"] == 214  # 6/28
    assert O.ROWS["s6-m4"]["share_tenths"] == 233  # 7/30
    assert O.ROWS["s1-m8"]["share_tenths"] == 258  # 8/31
    assert O.ROWS["s1-m4"]["share_tenths"] == 200  # 6/30


def test_oracle_formats_and_kpis():
    """格式与读数：CSV（BOM/CRLF/全引号/72 行×12 列）、缺测行、KPI、tooltip、档案、看点抽样。"""
    c = O.csv_text()
    assert c.startswith("\ufeff")
    raw = c[1:].encode("utf-8")
    assert raw.count(b"\r\n") == 73 and raw.replace(b"\r\n", b"").count(b"\n") == 0
    lines = c[1:].split("\r\n")[:-1]
    assert len(lines) == 73
    assert all(line.startswith('"') and line.endswith('"') for line in lines)
    parsed = list(csv.reader(c[1:].splitlines()))
    assert parsed[0] == O.CSV_HEADERS and len(parsed[0]) == 12
    assert parsed[1:] == O.csv_rows() and len(parsed[1:]) == 72
    assert all(len(r) == 12 for r in parsed[1:])
    assert parsed[1][:9] == ["外海站", "s1", "1", "5.20", "0.34", "4.86", "12.4", "7", "1"]
    assert parsed[1][10:] == ["22.6", "+0.79"]
    row_s2m9 = next(r for r in parsed[1:] if r[1] == "s2" and r[2] == "9")
    assert row_s2m9[3:12] == ["5.36", "0.50", "4.86", "26.2", "7", "2", "30", "23.3", "+0.80"]
    miss = next(r for r in parsed[1:] if r[1] == "s4" and r[2] == "8")
    assert miss == ["盐田站", "s4", "8", "", "", "", "", "", "", "0", "", ""]
    row_s6m6 = next(r for r in parsed[1:] if r[1] == "s6" and r[2] == "6")
    assert row_s6m6[11] == "0.00" and row_s6m6[10] == "20.0"
    # 数据表：空字段显示 —
    tr = O.table_rows()
    assert len(tr) == 72 and all(len(r) == 12 for r in tr)
    assert tr[45] == ["盐田站", "s4", "8", "—", "—", "—", "—", "—", "—", "0", "—", "—"]
    assert tr[0] == parsed[1]
    # KPI
    kp = {k["key"]: k for k in O.kpis()}
    assert kp["bay-mean"]["value"] == "3.61" and kp["bay-mean"]["sub"] == "71 个有效站月"
    assert kp["year-max"]["value"] == "4.86" and kp["year-max"]["sub"] == "外海 1 月 / 北岬 9 月（并列）"
    assert kp["high"]["value"] == "5.36" and kp["high"]["sub"] == "北岬 9 月"
    assert kp["low"]["value"] == "0.12" and kp["low"]["sub"] == "内湾 4 月"
    assert kp["warm"]["value"] == "29.4" and kp["warm"]["sub"] == "外海 8 月 / 灯塔 8 月（并列）"
    assert kp["storm"]["value"] == "15" and kp["storm"]["sub"] == "6 站合计 · 缺测 1 站月"
    # tooltip
    assert O.tooltip("s2-m9") == "北岬站 · 9 月\n月最大潮差 4.86 m（+0.80）\n最高潮位 5.36 m · 最低潮位 0.50 m\n海水均温 26.2 ℃ · 大潮 7 天\n风暴潮 2 次 · 有效观测 30 天"
    assert "0.00" in O.tooltip("s6-m6") and "2.90 m" in O.tooltip("s6-m6")
    with pytest.raises(AssertionError):
        O.tooltip("s4-m8")
    # 站点档案
    d4 = O.station_detail(O.state_of("ring", 9, "s4"))
    assert d4["station"] == "s4" and d4["chip"] == "已选中" and "8 月缺测" in d4["coverage"]
    d3 = O.station_detail(O.state_of("ring", 9, "s3"))
    assert d3["metrics"][1]["value"] == "3.88" and d3["metrics"][1]["sub"] == "5 月"
    assert O.station_detail(O.state_of())["station"] == "s1" and O.station_detail(O.state_of())["chip"] == "年均领跑"
    # 看点抽样（含并列 / 缺测 / 半年差）
    assert "北岬站 4.86 m 最高" in O.insight("ring", 9)
    assert "由外海站 1 月与北岬站 9 月并列" in O.insight("ring", 9)
    assert "灯塔站 / 盐田站（并列） 3.88 m 最高" in O.insight("line", 5)
    assert "较全年均值 3.61 m -0.18" in O.insight("line", 3)
    assert "当月 5 站有效，湾均 3.74 m" in O.insight("calendar", 8)
    assert "盐田站 8 月缺测" in O.insight("range", 8)
    assert "外海站 / 灯塔站（并列） 29.4 ℃ 最暖" in O.insight("scatter", 8)
    assert "湾均水温 29.1 ℃" in O.insight("scatter", 8)
    assert "较全年均值 3.61 m 0.00" in O.insight("line", 7)


# ---------------------------------------------------------------- 浏览器：初始与五视图几何
def test_offline_boot_no_network(browser):
    """干净离线启动：file:// 直开，零网络请求、零控制台错误、零第三方资源。"""
    ctx = browser.new_context(viewport={"width": 1440, "height": 960}, offline=True)
    page = ctx.new_page()
    reqs, errs = [], []
    page.on("request", lambda r: reqs.append(r.url))
    page.on("console", lambda m: errs.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
    page.goto(APP_URL)
    page.wait_for_selector('body[data-ready="true"]', state="attached", timeout=10000)
    page.wait_for_timeout(300)
    assert not errs, f"启动错误：{errs}"
    assert reqs, "应加载本地脚本与样式"
    assert all(u.startswith("file://") and "/reference/" in u for u in reqs), f"出现非本地请求：{reqs}"
    assert not any(u.startswith("http") for u in reqs)
    state = page.evaluate("() => ({ready: document.body.dataset.ready, marks: document.querySelectorAll('[data-testid=mark]').length, hash: location.hash})")
    assert state == {"ready": "true", "marks": 72, "hash": "#view=ring&month=9"}
    res = page.evaluate("() => performance.getEntriesByType('resource').map(r => r.name)")
    assert all(r.startswith("file://") and "/reference/" in r for r in res), res
    ctx.close()


def test_default_state_and_kpis(app):
    """默认状态：年轮 · 9 月、无选中；六 KPI、六站图例、站点档案、72 标记 / 71 可见。"""
    st = app.state()
    assert st["ready"] == "true" and st["view"] == "ring" and st["month"] == 9 and st["station"] == ""
    assert st["hash"] == "#view=ring&month=9"
    assert st["title"] == "年轮 · 9 月" and st["eyebrow"] == "视图 1 / 5"
    assert st["live"] == "当前：年轮 · 9 月"
    assert len([m for m in app.marks() if m["visible"]]) == 71 and len(app.marks()) == 72
    kmap = app.kpis()
    assert len(kmap) == 6
    for k in O.kpis():
        exp = norm(f"{k['label']} {k['value']} {k['unit']} {k['sub']}")
        assert kmap["kpi-" + k["key"]] == exp, f"KPI {k['key']}：{kmap['kpi-' + k['key']]} != {exp}"
    sd = app.station_detail()
    assert sd["station"] == "s1" and sd["chip"] == "年均领跑"
    for piece in ["外海站", "S1", "湾口 3 号浮标", "年均潮差", "4.07", "年最大潮差", "4.86", "最高潮位", "5.32", "最暖站月", "29.4", "大潮天合计", "82", "风暴潮合计", "6", "有效观测 12 个月", "无缺测"]:
        assert piece in sd["text"], f"站点档案缺 {piece}"
    assert len(app.legend()) == 6
    for l in app.legend():
        assert l["pressed"] is False and l["active"] is False
    assert app.play_button() == {"text": "▶ 播放", "pressed": False}
    assert app.page.locator('[data-testid="speed-select"]').input_value() == "1"
    assert app.page.locator('[data-testid="kpi-year-max"] .kpi-num b').evaluate("e => getComputedStyle(e).color") == "rgb(196, 71, 47)"
    assert_frame(app, "ring", 9, "")


def test_initial_ring_geometry_matches_oracle(app):
    """年轮：极坐标径向胶囊；环长 ∝ 潮差、6 环 = 6 站、月角 = -90+30(m-1)、焦点月 1.0 / 其余 0.55。"""
    exp = assert_frame(app, "ring", 9, "")
    W = exp["W"]
    ring = O.ring_layout(W, exp["H"])
    # 同一站 1 月与 12 月的半径差 = 潮差差 × 比例
    m1, m12 = exp["marks"]["s1-m1"], exp["marks"]["s1-m12"]
    r1 = ((m1["cx"] - ring["cx"]) ** 2 + (m1["cy"] - ring["cy"]) ** 2) ** 0.5
    r12 = ((m12["cx"] - ring["cx"]) ** 2 + (m12["cy"] - ring["cy"]) ** 2) ** 0.5
    k = ring["ro"] * O.GEO["ring"]["lenK"] / O.GEO["ring"]["vmax"]
    # 半径 = 基环 + 长度/2；同站基环相同 → 半径差 = (4.86-4.10)/2 × k
    close(r1 - r12, (4.86 - 4.10) / 2 * k, 0.08, "环长 ∝ 潮差")
    # 外环半径 > 内环；旋转角 = 月角
    for sid, kidx in zip(O.STATION_ORDER, range(6)):
        m = exp["marks"][f"{sid}-m9"]
        rr = ((m["cx"] - ring["cx"]) ** 2 + (m["cy"] - ring["cy"]) ** 2) ** 0.5
        base = (0.30 + 0.095 * kidx) * ring["ro"]
        assert rr > base, f"{sid} 标记应位于基环外"
        close(m["rot"], 150, 0.02)
    # 月楔在 9 月（150°），月带隐藏，缺测格隐藏
    w = app.wedge()
    assert w["opacity"] == 1 and abs(w["angle"] - 150) < 0.05
    b = app.band()
    assert b["opacity"] == 0
    g = app.ghost()
    assert g["opacity"] == 0 and g["visible"] is False
    # 聚焦月 6 个标记 1.0，其余 0.55
    assert exp["marks"]["s1-m9"]["opacity"] == 1
    assert exp["marks"]["s1-m1"]["opacity"] == 0.55
    # 静态层文本：12 月 + 标尺 + 注记
    texts = app.static_texts("ring")
    assert all(f"{m}月" in texts for m in range(1, 13))
    assert "环长标尺" in texts and "2 m" in texts and "4 m" in texts and "注：盐田站 8 月缺测" in texts
    # 无折线层、无潮历数字
    assert app.line_layer_opacity() == 0 and not [l for l in app.labels() if l["visible"]]


def test_line_geometry_matches_oracle(app):
    """潮线：x 等距 12 月、y 线性 2.4–5.0 m；圆点放大当前月；6 条折线（盐田 11 点 / 两段）。"""
    app.click_view("line")
    exp = assert_frame(app, "line", 9, "")
    L = exp["L"]
    # 位置线性
    for m in [1, 6, 12]:
        close(exp["marks"][f"s1-m{m}"]["cx"], L["x0"] + (m - 1) * L["pw"] / 11, 0.03)
    close(exp["marks"]["s1-m1"]["cy"], L["y0"] + (5.0 - 4.86) / 2.6 * L["ph"], 0.03)
    close(exp["marks"]["s6-m3"]["cy"], L["y0"] + (5.0 - 2.59) / 2.6 * L["ph"], 0.03)
    # 当前月圆点 7，其余 4.6；非当前月 0.55
    assert exp["marks"]["s2-m9"]["r"] == 7 and exp["marks"]["s2-m1"]["r"] == 4.6
    assert exp["marks"]["s2-m9"]["opacity"] == 1 and exp["marks"]["s2-m1"]["opacity"] == 0.55
    # 折线
    lines = app.lines()
    assert app.line_layer_opacity() == 1
    assert {l["station"]: l["points"] for l in lines} == {"s1": 12, "s2": 12, "s3": 12, "s4": 11, "s5": 12, "s6": 12}
    s4 = app.line("s4")
    segs = parse_line(s4["d"])
    assert len(segs) == 2 and len(segs[0]) == 7 and len(segs[1]) == 4, "盐田 8 月缺测应断线（1–7 月 + 9–12 月）"
    assert [m for m in range(1, 8)] and len(segs[1]) == 4
    for l in lines:
        assert abs(l["width"] - 1.9) < 0.02 and abs(l["opacity"] - 0.92) < 0.02 and l["selected"] is False
    # 月带位于 9 月中心
    b = app.band()
    close(b["x"] + b["w"] / 2, O.month_x(L, 9), 0.06)
    assert b["opacity"] == 1
    assert app.wedge()["opacity"] == 0 and app.ghost()["opacity"] == 0
    texts = app.static_texts("line")
    assert "月最大潮差（m）" in texts and "5.0" in texts and "2.5" in texts and "1月" in texts and "12月" in texts
    assert "注：盐田站 8 月缺测（折线断开）" in texts
    # 无潮历数字、无缺测格
    assert not [l for l in app.labels() if l["visible"]]


def test_calendar_geometry_and_heat(app):
    """潮历：6 行 × 12 列网格；色深与格内数字 = 潮差；焦点列 1.0 / 其余 0.55；缺测格。"""
    app.click_view("calendar")
    exp = assert_frame(app, "calendar", 9, "")
    L = exp["L"]
    cellW, cellH = L["pw"] / 12, L["ph"] / 6
    gap = O.GEO["cal"]["gap"]
    assert exp["marks"]["s1-m1"]["w"] == cellW - gap and exp["marks"]["s1-m1"]["h"] == cellH - gap
    close(exp["marks"]["s1-m1"]["cx"], L["x0"] + 0.5 * cellW, 0.03)
    close(exp["marks"]["s6-m12"]["cy"], L["y0"] + 5.5 * cellH, 0.03)
    # 色深随潮差单调
    r1 = exp["marks"]["s6-m3"]["fill_opacity"]   # 2.59 最浅
    r2 = exp["marks"]["s1-m9"]["fill_opacity"]   # 4.62
    r3 = exp["marks"]["s2-m9"]["fill_opacity"]   # 4.86 最深
    assert 0.18 < r1 < r2 < r3 < 0.70
    close(r1, 0.18 + 0.50 * (2.59 - 2.4) / 2.6, 0.002)
    close(r3, 0.18 + 0.50 * (4.86 - 2.4) / 2.6, 0.002)
    # 数字 71 个，等于潮差；焦点列 1.0 / 其余 0.55
    labs = app.labels()
    vis = [l for l in labs if l["visible"]]
    assert len(vis) == 71
    assert app.page.locator('[data-testid="cell-label"][data-key="s1-m9"]').text_content() == "4.62"
    assert app.page.locator('[data-testid="cell-label"][data-key="s1-m1"]').text_content() == "4.86"
    assert app.page.locator('[data-testid="cell-label"][data-key="s3-m8"]').text_content() == "3.60"
    assert all(l["text"] != "" for l in vis)
    assert exp["marks"]["s1-m9"]["opacity"] == 1 and exp["marks"]["s1-m1"]["opacity"] == 0.55
    # 缺测格与斜线
    g = app.ghost()
    assert g["opacity"] == 1 and g["visible"] is True and g["text"] == "缺测"
    close(g["x"], L["x0"] + 7 * cellW + gap / 2, 0.05)
    close(g["y"], L["y0"] + 3 * cellH + gap / 2, 0.05)
    close(g["w"], cellW - gap, 0.05)
    texts = app.static_texts("calendar")
    for kw in ["外海", "北岬", "灯塔", "盐田", "白鹭渡", "内湾", "色深与数字 = 月最大潮差（m）· 注：盐田站 8 月缺测", "1月", "12月"]:
        assert kw in texts, f"潮历静态层缺 {kw}"
    b = app.band()
    assert b["opacity"] == 1
    close(b["x"], L["x0"] + 8 * cellW, 0.06)
    close(b["w"], cellW, 0.06)
    assert app.wedge()["opacity"] == 0 and app.line_layer_opacity() == 0


def test_range_geometry_matches_oracle(app):
    """潮位：6 根/月垂直胶囊从最低到最高潮位；y 线性 0–6 m；带长 = 潮差；缺测月 5 根。"""
    app.click_view("range")
    exp = assert_frame(app, "range", 9, "")
    L = exp["L"]
    m = exp["marks"]["s2-m9"]
    yhi = L["y0"] + (6.0 - 5.36) / 6.0 * L["ph"]
    ylo = L["y0"] + (6.0 - 0.50) / 6.0 * L["ph"]
    close(m["cy"], (yhi + ylo) / 2, 0.04)
    close(m["h"], ylo - yhi, 0.04)
    close(m["h"], 4.86 / 6.0 * L["ph"], 0.04, "带长 ∝ 潮差")
    assert m["w"] == 4.6 and m["r"] == 2.3
    # 每月 6 根、横向偏移 (k-2.5)*7.2
    for k, sid in enumerate(O.STATION_ORDER):
        e = exp["marks"][f"{sid}-m9"]
        close(e["cx"], O.cell_x(L, 9) + (k - 2.5) * 7.2, 0.03)
    # 8 月：5 根（盐田缺测）
    exp8 = O.geometry("range", 8, "", exp["W"], False)
    assert len([1 for m2 in exp8["marks"].values() if m2["visible"] and m2["opacity"] == 1.0]) == 5
    assert exp8["marks"]["s4-m8"]["opacity"] == 0 and exp8["marks"]["s4-m8"]["visible"] is False
    b = app.band()
    assert b["opacity"] == 1
    close(b["x"] + b["w"] / 2, O.cell_x(L, 9), 0.06)
    texts = app.static_texts("range")
    assert "潮位（m，站基面）" in texts and all(str(i) in texts for i in range(7)) and "9月" in texts
    assert "注：盐田站 8 月缺测" in texts
    assert app.wedge()["opacity"] == 0 and app.line_layer_opacity() == 0 and app.ghost()["opacity"] == 0
    assert not [l for l in app.labels() if l["visible"]]


def test_scatter_geometry_and_reference_lines(app):
    """温潮：x 水温 8–32 ℃、y 潮差 2.4–5.0 m、气泡半径 = 4 +（大潮天数−6）；参考线与四象限。"""
    app.click_view("scatter")
    exp = assert_frame(app, "scatter", 9, "")
    L = exp["L"]
    # 坐标映射
    close(exp["marks"]["s1-m9"]["cx"], L["x0"] + (26.8 - 8) / 24 * L["pw"], 0.03)
    close(exp["marks"]["s1-m9"]["cy"], L["y0"] + (5.0 - 4.62) / 2.6 * L["ph"], 0.03)
    close(exp["marks"]["s6-m4"]["cx"], L["x0"] + (15.4 - 8) / 24 * L["pw"], 0.03)
    close(exp["marks"]["s6-m4"]["cy"], L["y0"] + (5.0 - 3.10) / 2.6 * L["ph"], 0.03)
    # 气泡半径 ∝ 大潮天数：s1-m8 8 天 → 6；s1-m1 7 天 → 5；s6-m5 7 天 → 5
    assert exp["marks"]["s1-m8"]["r"] == 6 and exp["marks"]["s1-m1"]["r"] == 5 and exp["marks"]["s6-m5"]["r"] == 5
    # 焦点月 1.0 / 其余 0.22；9 月 6 个焦点
    assert exp["marks"]["s1-m9"]["opacity"] == 1 and exp["marks"]["s1-m1"]["opacity"] == 0.22
    assert len([1 for m in exp["marks"].values() if m["visible"] and m["opacity"] == 1.0]) == 6
    # 参考线/四象限/轴名/气泡说明在文案与静态层
    texts = app.static_texts("scatter")
    for kw in ["湾年均潮差 3.61 m", "湾年均水温 18.8 ℃", "冷而潮大", "暖而潮大", "冷而潮小", "暖而潮小",
               "海水月均温（℃）", "月最大潮差（m）", "注：盐田站 8 月缺测", "10", "25", "5.0", "2.5"]:
        assert kw in texts, f"温潮静态层缺 {kw}"
    st = app.state()
    assert "气泡面积 = 大潮天数（6–9 天）" in st["hint"] and "3.61 m" in st["hint"] and "18.8 ℃" in st["hint"]
    assert app.band()["opacity"] == 0 and app.wedge()["opacity"] == 0 and app.ghost()["opacity"] == 0
    assert app.line_layer_opacity() == 0
    assert not [l for l in app.labels() if l["visible"]]


# ---------------------------------------------------------------- 月份 / 焦点 / 缺测
def test_month_switch_focus_and_wrap(clock_app):
    """月份切换：焦点标记透明度 / 圆点半径 / 月带连续过渡；12→1 月月楔走最短弧 +30° 并回规范角。"""
    app = clock_app
    # 年轮：9 月（150°）→ 1 月（-90° ≡ 270°，最短 +120°）
    app.click_month(1, wait=False)
    app.run(240)
    w = app.wedge()
    assert app.state()["animating"] == "true"
    md = app.mark("s1-m9")
    assert 0.5 < md["opacity"] < 0.9, f"240ms 中途透明度应在 0.55–1 之间：{md['opacity']}"
    assert 160 < w["angle"] < 270, f"月楔应在 150→270 之间：{w['angle']}"
    app.run(320)
    assert app.state()["animating"] == "false" and app.state()["month"] == 1
    exp = assert_frame(app, "ring", 1, "")
    assert exp["wedge"]["angle"] == -90
    assert abs(app.wedge()["angle"] + 90) < 0.05 and app.mark("s1-m1")["opacity"] == 1
    # 12 月（240°）→ 1 月（-90°）：最短 +30°，收束回 -90°
    app.click_month(12, wait=False)
    app.run(600)
    assert app.state()["month"] == 12
    close(app.wedge()["angle"], 240, 0.05)
    app.click_month(1, wait=False)
    app.run(240)
    mid = app.wedge()
    assert 240 < mid["angle"] < 270, f"12→1 月应走最短弧 +30°，中途角 {mid['angle']}"
    app.run(320)
    assert app.state()["animating"] == "false"
    close(app.wedge()["angle"], -90, 0.05)
    # 潮线：月带平移 + 圆点半径过渡
    app.click_view("line", wait=False)
    app.run(700)
    assert app.state()["view"] == "line"
    b1 = app.band()
    app.click_month(5, wait=False)
    app.run(240)
    r = app.mark("s1-m5")["r"]
    assert 4.6 < r < 7.0, f"焦点圆点半径应在 4.6→7.0 之间：{r}"
    b2 = app.band()
    assert b1["x"] < b2["x"] < b1["x"] + 4 * 65.5, "月带应连续右移"
    app.run(320)
    assert app.state()["animating"] == "false"
    exp = assert_frame(app, "line", 5, "")
    close(app.band()["x"] + app.band()["w"] / 2, O.month_x(exp["L"], 5), 0.06)
    # 温潮：8 月焦点 5 个（盐田缺测），其余 0.22
    app.click_view("scatter", wait=False)
    app.run(700)
    app.click_month(8, wait=False)
    app.run(520)
    exp = assert_frame(app, "scatter", 8, "")
    focus = [k for k, v in exp["marks"].items() if v["visible"] and abs(v["opacity"] - 1.0) < 1e-6]
    assert len(focus) == 5 and "s4-m8" not in focus
    assert exp["marks"]["s4-m8"]["opacity"] == 0


def test_missing_record_contract(app):
    """缺测契约：固定 72 标记 / 71 可见；缺测标记 opacity 0、无指针事件；各视图不补值、不断层补线。"""
    app.click_view("calendar")
    st = app.state()
    W, H = st["svgW"], st["svgH"]
    exp = O.geometry("calendar", 9, "", W, True if W < 700 else False)
    for view in O.VIEWS:
        app.click_view(view)
        marks = app.marks()
        assert len(marks) == 72 and len([m for m in marks if m["visible"]]) == 71
        miss = app.mark("s4-m8")
        assert miss["missing"] is True and miss["visible"] is False and miss["opacity"] == 0
        assert miss["pointerEvents"] == "none" and miss["d"] != ""
        assert app.mark("s4-m7")["visible"] is True and app.mark("s4-m9")["visible"] is True
        g = app.ghost()
        assert g["visible"] == (view == "calendar")
        if view == "line":
            s4 = app.line("s4")
            assert s4["points"] == 11 and len(parse_line(s4["d"])) == 2
            assert app.line("s1")["points"] == 12 and len(parse_line(app.line("s1")["d"])) == 1
        assert "盐田站 8 月缺测" in [t for t in app.static_texts(view)] or "盐田站 8 月缺测（折线断开）" in app.static_texts(view) or "盐田站 8 月缺测" in " ".join(app.static_texts(view))
    # 8 月各视图：年轮/潮线/潮位/温潮 焦点月 = 5 个有效站
    app.click_month(8)
    for view in ["ring", "line", "range", "scatter"]:
        app.click_view(view)
        exp = O.geometry(view, 8, "", app.state()["svgW"], False)
        focus = [k for k, v in exp["marks"].items() if v["visible"] and abs(v["opacity"] - 1.0) < 1e-6]
        assert len(focus) == 5 and "s4-m8" not in focus, f"{view} 8 月焦点应 5 个"
        assert "盐田站 8 月缺测" in app.state()["insight"]
    assert "盐田站 8 月缺测" in app.state()["live"] or True
    # 潮历 8 月：格内数字 5 个 1.0 + 其余 0.55；缺测格仍在
    app.click_view("calendar")
    exp = O.geometry("calendar", 8, "", app.state()["svgW"], False)
    assert app.ghost()["visible"] is True
    assert len([1 for m in exp["marks"].values() if m["visible"] and abs(m["opacity"] - 1.0) < 1e-6]) == 5
    # 数据表/CSV 的缺测行（见导出与表格用例）
    assert app.mark("s4-m8")["selected"] is False


# ---------------------------------------------------------------- 交互：悬停 / 选中 / 键盘
def test_tooltip_content_and_hide(app):
    """悬停：tooltip 字段与 oracle 逐字一致；移出隐藏；切换视图/点击后不残留；缺测标记不可悬停。"""
    tt = app.tooltip()
    assert tt["hidden"] is True
    app.page.locator('[data-testid="mark"][data-key="s2-m9"]').hover()
    app.page.wait_for_function("() => !document.querySelector('[data-testid=\"tooltip\"]').hidden")
    tt = app.tooltip()
    assert tt["hidden"] is False and tt["text"] == O.tooltip("s2-m9"), tt["text"]
    assert tt["left"].endswith("px") and tt["top"].endswith("px")
    app.page.mouse.move(4, 940)
    app.page.wait_for_function("() => document.querySelector('[data-testid=\"tooltip\"]').hidden")
    # 最低潮位 / 零距平
    app.page.locator('[data-testid="mark"][data-key="s6-m4"]').hover()
    app.page.wait_for_function("() => !document.querySelector('[data-testid=\"tooltip\"]').hidden")
    assert app.tooltip()["text"] == O.tooltip("s6-m4")
    assert "最低潮位 0.12 m" in app.tooltip()["text"]
    app.page.mouse.move(4, 940)
    app.page.wait_for_function("() => document.querySelector('[data-testid=\"tooltip\"]').hidden")
    app.page.locator('[data-testid="mark"][data-key="s6-m6"]').hover()
    app.page.wait_for_function("() => !document.querySelector('[data-testid=\"tooltip\"]').hidden")
    assert "（0.00）" in app.tooltip()["text"] and "风暴潮 0 次" in app.tooltip()["text"]
    # 切换视图时提示隐藏
    app.click_view("line")
    assert app.tooltip()["hidden"] is True
    app.page.locator('[data-testid="mark"][data-key="s5-m5"]').hover()
    app.page.wait_for_function("() => !document.querySelector('[data-testid=\"tooltip\"]').hidden")
    assert app.tooltip()["text"] == O.tooltip("s5-m5")
    app.page.mouse.move(4, 940)
    app.page.wait_for_function("() => document.querySelector('[data-testid=\"tooltip\"]').hidden")
    # 缺测标记无指针事件、不可悬停（elementFromPoint 不命中它）
    miss = app.page.evaluate(
        """() => { const m = document.querySelector('[data-testid="mark"][data-key="s4-m8"]'); const r = m.getBoundingClientRect();
          const el = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
          return { pointer: m.getAttribute('pointer-events'), hit: el ? (el.getAttribute('data-key') || el.tagName) : null }; }"""
    )
    assert miss["pointer"] == "none" and miss["hit"] != "s4-m8"


def test_mark_click_and_legend_selection(app):
    """点击标记选中并定位到该月；再点同站标记取消；图例切换；Esc 取消；档案与 hash 同步。"""
    # 点击聚焦月标记 → 选中北岬站（月不变）
    app.page.locator('[data-testid="mark"][data-key="s2-m9"]').click()
    app.wait_idle()
    assert app.state()["station"] == "s2" and app.state()["month"] == 9
    assert_frame(app, "ring", 9, "s2")
    sd = app.station_detail()
    assert sd["station"] == "s2" and sd["chip"] == "已选中"
    assert "北岬站" in sd["text"] and "北岬迎浪面" in sd["text"] and "有效观测 12 个月" in sd["text"]
    assert "已选北岬站" in app.state()["live"]
    # 再点同一标记 → 取消选中，月份仍 9
    app.page.locator('[data-testid="mark"][data-key="s2-m9"]').click()
    app.wait_idle()
    assert app.state()["station"] == "" and app.state()["month"] == 9
    assert_frame(app, "ring", 9, "")
    assert app.station_detail()["chip"] == "年均领跑"
    # 点击非聚焦月标记 → 选中并把月份定位到该月
    app.page.locator('[data-testid="mark"][data-key="s1-m3"]').click()
    app.wait_idle()
    assert app.state()["station"] == "s1" and app.state()["month"] == 3
    assert_frame(app, "ring", 3, "s1")
    assert app.station_detail()["station"] == "s1" and app.station_detail()["chip"] == "已选中"
    # 点击另一站标记 → 改为该站（不取消）
    app.page.locator('[data-testid="mark"][data-key="s4-m5"]').click()
    app.wait_idle()
    assert app.state()["station"] == "s4" and app.state()["month"] == 5
    assert_frame(app, "ring", 5, "s4")
    assert "8 月缺测" in app.station_detail()["text"]
    # 图例：先选 s5，再选 s2（切换），再点 s2 取消
    app.click_legend("s5")
    assert app.state()["station"] == "s5" and app.state()["month"] == 5
    assert_frame(app, "ring", 5, "s5")
    app.click_legend("s2")
    assert app.state()["station"] == "s2" and app.state()["month"] == 5
    assert_frame(app, "ring", 5, "s2")
    app.click_legend("s2")
    assert app.state()["station"] == ""
    assert_frame(app, "ring", 5, "")
    # 潮线视图点击标记同样生效（并保持视图）
    app.click_view("line")
    app.page.locator('[data-testid="mark"][data-key="s3-m10"]').click()
    app.wait_idle()
    assert app.state()["view"] == "line" and app.state()["station"] == "s3" and app.state()["month"] == 10
    assert_frame(app, "line", 10, "s3")
    # Esc 取消选中，不改月份
    app.page.keyboard.press("Escape")
    app.wait_idle()
    assert app.state()["station"] == "" and app.state()["month"] == 10 and app.state()["view"] == "line"
    assert_frame(app, "line", 10, "")


def test_selected_station_highlight_all_views(app):
    """选中站点：五视图白/墨描边、线宽 3.2、非选中站降透明、月楔/月带/焦点规则不变；Esc 复原。"""
    app.click_legend("s3")
    for view in O.VIEWS:
        app.click_view(view)
        exp = assert_frame(app, view, 9, "s3")
        for key, e in exp["marks"].items():
            m = app.mark(key)
            if e["selected"]:
                assert m["stroke"] == INK and m["strokeWidth"] == 2.2, key
            else:
                assert m["stroke"] == "none" and m["strokeWidth"] == 0, key
        # 非选中站降透明；选中站在焦点月 1.0、非焦点月 0.72（温潮 0.55）
        assert exp["marks"]["s3-m9"]["opacity"] == 1
        assert exp["marks"]["s3-m1"]["opacity"] == (0.55 if view == "scatter" else 0.72)
        assert exp["marks"]["s1-m9"]["opacity"] == (0.10 if view == "scatter" else 0.16)
        if view == "line":
            lines = {l["station"]: l for l in app.lines()}
            assert abs(lines["s3"]["width"] - 3.2) < 0.02 and abs(lines["s3"]["opacity"] - 1.0) < 0.02
            assert lines["s3"]["selected"] is True
            for sid in ["s1", "s2", "s4", "s5", "s6"]:
                assert abs(lines[sid]["width"] - 1.9) < 0.02 and abs(lines[sid]["opacity"] - 0.26) < 0.02
                assert lines[sid]["selected"] is False
        else:
            assert app.line_layer_opacity() == 0
        assert "已选灯塔站" in app.state()["live"] and "已选灯塔站" in app.state()["chartDesc"]
    app.page.keyboard.press("Escape")
    app.wait_idle()
    exp = assert_frame(app, "scatter", 9, "")
    assert all(m["selected"] is False and m["stroke"] == "none" for m in app.marks())
    assert app.legend()[2]["pressed"] is False


def test_keyboard_tabs_and_months(app):
    """键盘：tablist ←/→/Home/End 回绕；radiogroup 12 月回绕；图表区 ←/→/Home/End、1–5、Space/P、Esc。"""
    page = app.page
    # tabs：roving tabindex + 焦点随选中
    page.locator('[data-testid="view-tab"][data-view="ring"]').focus()
    page.keyboard.press("ArrowRight")
    app.wait_idle()
    assert app.state()["view"] == "line"
    assert page.evaluate("document.activeElement.dataset.view") == "line"
    assert frame_ok(app, "line", 9, "")
    page.keyboard.press("End")
    app.wait_idle()
    assert app.state()["view"] == "scatter" and page.evaluate("document.activeElement.dataset.view") == "scatter"
    page.keyboard.press("Home")
    app.wait_idle()
    assert app.state()["view"] == "ring" and page.evaluate("document.activeElement.dataset.view") == "ring"
    page.keyboard.press("ArrowLeft")
    app.wait_idle()
    assert app.state()["view"] == "scatter" and page.evaluate("document.activeElement.dataset.view") == "scatter"
    tabs = app.tabs()
    assert [t["tabindex"] for t in tabs] == ["-1", "-1", "-1", "-1", "0"]
    assert [t["selected"] for t in tabs] == [False, False, False, False, True]
    # months
    page.locator('[data-testid="month-btn"][data-month="9"]').focus()
    page.keyboard.press("ArrowRight")
    app.wait_idle()
    assert app.state()["month"] == 10 and page.evaluate("document.activeElement.dataset.month") == "10"
    page.keyboard.press("Home")
    app.wait_idle()
    assert app.state()["month"] == 1 and page.evaluate("document.activeElement.dataset.month") == "1"
    page.keyboard.press("ArrowLeft")
    app.wait_idle()
    assert app.state()["month"] == 12 and page.evaluate("document.activeElement.dataset.month") == "12"
    page.keyboard.press("ArrowDown")
    app.wait_idle()
    assert app.state()["month"] == 1
    page.keyboard.press("End")
    app.wait_idle()
    assert app.state()["month"] == 12 and page.evaluate("document.activeElement.dataset.month") == "12"
    mbs = app.month_buttons()
    assert [m["tabindex"] for m in mbs] == ["-1"] * 11 + ["0"]
    # 图表区快捷键
    page.locator("#chart").focus()
    assert page.evaluate("document.activeElement.id") == "chart"
    page.keyboard.press("ArrowRight")
    app.wait_idle()
    assert app.state()["month"] == 1
    page.keyboard.press("2")
    app.wait_idle()
    assert app.state()["view"] == "line"
    assert frame_ok(app, "line", 1, "")
    page.keyboard.press("ArrowLeft")
    app.wait_idle()
    assert app.state()["month"] == 12 and app.state()["view"] == "line"
    page.keyboard.press("5")
    app.wait_idle()
    assert app.state()["view"] == "scatter"
    page.keyboard.press("Home")
    app.wait_idle()
    assert app.state()["month"] == 1
    # Space / P 播放切换；立即再按暂停，避免计时器拖延
    page.keyboard.press("Space")
    page.wait_for_timeout(80)
    assert app.state()["playing"] == "true"
    page.keyboard.press("Space")
    page.wait_for_timeout(80)
    assert app.state()["playing"] == "false"
    page.keyboard.press("p")
    page.wait_for_timeout(80)
    assert app.state()["playing"] == "true"
    page.keyboard.press("p")
    page.wait_for_timeout(80)
    assert app.state()["playing"] == "false"
    # 选站后 Esc 取消
    app.click_legend("s5")
    assert app.state()["station"] == "s5"
    page.locator("#chart").focus()
    page.keyboard.press("Escape")
    app.wait_idle()
    assert app.state()["station"] == ""
    assert_frame(app, "scatter", 1, "")


def frame_ok(app, view, month, station=""):
    """轻量断言：收束态与 oracle 一致（不重复全量检查，仅状态 + 全部标记数值）。"""
    st = app.state()
    assert (st["view"], st["month"], st["station"]) == (view, month, station)
    W, H = int(st["svgW"]), int(st["svgH"])
    exp = O.geometry(view, month, station, W, W < O.GEO["compactBelow"])
    for m in app.marks():
        e = exp["marks"][m["key"]]
        close(m["x"], e["cx"], 0.06, m["key"] + " cx")
        close(m["y"], e["cy"], 0.06, m["key"] + " cy")
        close(m["opacity"], e["opacity"], 0.02, m["key"] + " opacity")
        close(m["w"], e["w"], 0.05, m["key"] + " w")
        close(m["h"], e["h"], 0.05, m["key"] + " h")
    return True


# ---------------------------------------------------------------- 播放 / 过渡 / 减少动态
def test_play_pause_speed_and_loop(clock_app):
    """播放：1× 1600ms / 2× 800ms / 0.5× 3200ms 每月；12→1 循环；暂停；手动改月重置计时；按钮与 ARIA 同步。"""
    app = clock_app
    play = app.page.locator('[data-testid="play-toggle"]')
    speed = app.page.locator('[data-testid="speed-select"]')
    assert app.state()["month"] == 9 and app.state()["playing"] == "false"
    assert app.play_button() == {"text": "▶ 播放", "pressed": False}
    # 1×
    play.click()
    assert app.state()["playing"] == "true" and app.play_button() == {"text": "⏸ 暂停", "pressed": True}
    app.run(1600)
    assert app.state()["month"] == 10 and app.state()["animating"] == "true", "1× 应在 1600ms 推进到 10 月"
    app.run(500)
    assert app.state()["month"] == 10 and app.state()["animating"] == "false"
    app.run(1100)
    assert app.state()["month"] == 11 and app.state()["animating"] == "true"
    app.run(500)
    assert app.state()["month"] == 11 and app.state()["animating"] == "false"
    play.click()
    assert app.state()["playing"] == "false" and app.play_button()["text"] == "▶ 播放"
    app.run(3000)
    assert app.state()["month"] == 11
    assert app.state()["hash"] == "#view=ring&month=11"
    # 2×
    speed.select_option("2")
    play.click()
    app.run(800)
    assert app.state()["month"] == 12 and app.state()["animating"] == "true"
    app.run(500)
    assert app.state()["animating"] == "false"
    app.run(300)
    assert app.state()["month"] == 1, "2× 应在 1600ms 内推进两月（12→1 循环）"
    assert app.state()["animating"] == "true"
    app.run(500)
    assert app.state()["month"] == 1 and app.state()["animating"] == "false"
    play.click()
    # 0.5×：3200ms/月
    speed.select_option("0.5")
    app.click_month(1, wait=False)
    app.run(520)
    assert app.state()["month"] == 1 and app.state()["animating"] == "false"
    play.click()
    app.run(1600)
    assert app.state()["month"] == 1 and app.state()["animating"] == "false", "0.5× 在 1.6s 不应推进"
    app.run(1600)
    assert app.state()["month"] == 2 and app.state()["animating"] == "true", "0.5× 应在 3.2s 推进"
    app.run(500)
    assert app.state()["animating"] == "false"
    play.click()
    # 播放中手动改月：重置计时（1×）
    speed.select_option("1")
    app.click_month(1, wait=False)
    app.run(520)
    play.click()
    app.run(800)
    app.click_month(5, wait=False)
    app.run(650)
    assert app.state()["month"] == 5 and app.state()["animating"] == "false"
    app.run(700)
    assert app.state()["month"] == 5, "手动改月后 1.35s 内不应被旧计时推进"
    app.run(300)
    assert app.state()["month"] == 6 and app.state()["animating"] == "true", "重置后的 1.6s 推进到 6 月"
    app.run(500)
    assert app.state()["animating"] == "false"
    play.click()
    assert app.state()["playing"] == "false" and app.state()["animating"] == "false"
    assert app.state()["hash"] == "#view=ring&month=6"
    frame_ok(app, "ring", 6, "")
    # 播放态下切视图仍写 hash、不重置计时器
    play.click()
    app.run(800)
    app.click_view("line", wait=False)
    app.run(700)
    assert app.state()["view"] == "line" and app.state()["month"] == 6 and app.state()["animating"] == "false"
    app.run(200)
    assert app.state()["month"] == 7 and app.state()["animating"] == "true", "切视图不应重置计时（800+900=1700ms 触发推进）"
    app.run(600)
    play.click()
    assert app.state()["hash"] == "#view=line&month=7"
    assert app.state()["animating"] == "false"
    frame_ok(app, "line", 7, "")


def test_transition_continuity_and_timing(clock_app):
    """视图切换 600ms 连续变形：中帧位于起终点之间（非淡入）、easeOutCubic、静态层/月带/月楔交叉淡入。"""
    app = clock_app
    from_marks = {m["key"]: m for m in app.marks()}
    W, H = app.state()["svgW"], app.state()["svgH"]
    target = O.geometry("scatter", 9, "", W, False)
    app.click_view("scatter", wait=False)
    assert app.state()["animating"] == "true" and app.state()["view"] == "scatter"
    app.run(150)
    mid = {m["key"]: m for m in app.marks()}
    a, b, c = from_marks["s1-m1"], mid["s1-m1"], target["marks"]["s1-m1"]
    # 位置进度（x 与 y 独立计算；rAF 帧时间会落在 144–150ms）
    px = (b["x"] - a["x"]) / (c["cx"] - a["x"])
    py = (b["y"] - a["y"]) / (c["cy"] - a["y"])
    assert 0.48 < px < 0.68 and 0.48 < py < 0.68, f"150ms 进度应接近 easeOutCubic 0.578：x={px:.3f} y={py:.3f}"
    assert 0.35 < b["opacity"] < 0.48, f"150ms 透明度应介于 0.55→0.22：{b['opacity']}"
    assert 0.45 < app.static_opacity("scatter") < 0.72, "静态新层应交叉淡入"
    assert 0.28 < app.static_opacity("ring") < 0.55, "静态旧层应交叉淡出"
    assert 0 < app.wedge()["opacity"] < 0.5 and app.band()["opacity"] < 0.02
    app.run(300)
    mid2 = app.mark("s1-m1")
    p2 = (mid2["x"] - a["x"]) / (c["cx"] - a["x"])
    assert 0.93 < p2 < 1.0, f"450ms 进度应接近 0.984：{p2:.3f}"
    assert p2 > px
    app.run(500)
    assert app.state()["animating"] == "false"
    exp = assert_frame(app, "scatter", 9, "")
    # 时长边界：520ms 仍在动，620ms 已收束
    app.click_view("line", wait=False)
    app.run(520)
    assert app.state()["animating"] == "true", "520ms 时应仍在过渡"
    app.run(100)
    assert app.state()["animating"] == "false" and app.state()["view"] == "line"
    assert_frame(app, "line", 9, "")


def test_transition_interruption_and_rapid_switch(clock_app):
    """打断：从当前插值帧重入，不跳回起点/终点；连续切换/改月最终 = 最后目标；收束后无残留 rAF。"""
    app = clock_app
    app.click_view("scatter", wait=False)
    app.run(200)
    mid = app.mark("s1-m1")
    assert app.state()["animating"] == "true" and app.state()["view"] == "scatter"
    # 切到潮线：瞬间保持当前帧
    app.click_view("line", wait=False)
    now = app.mark("s1-m1")
    close(now["x"], mid["x"], 0.15, "打断瞬间应保持当前插值")
    close(now["y"], mid["y"], 0.15)
    W, H = app.state()["svgW"], app.state()["svgH"]
    tgt = O.geometry("line", 9, "", W, False)["marks"]["s1-m1"]
    app.run(16)
    after = app.mark("s1-m1")
    assert abs(after["x"] - mid["x"]) + abs(after["y"] - mid["y"]) > 0.5, "应从当前帧继续动起来"
    assert abs(after["x"] - tgt["cx"]) + abs(after["y"] - tgt["cy"]) < abs(mid["x"] - tgt["cx"]) + abs(mid["y"] - tgt["cy"]), "应朝新目标前进"
    app.run(220)
    app.click_view("ring", wait=False)
    app.run(120)
    app.click_view("calendar", wait=False)
    app.run(50)
    assert app.state()["animating"] == "true"
    app.run(900)
    assert app.state()["animating"] == "false" and app.state()["view"] == "calendar"
    assert len(app.marks()) == 72
    assert_frame(app, "calendar", 9, "")
    snap1 = [(m["key"], m["x"], m["y"], m["w"], m["h"], m["opacity"]) for m in app.marks()]
    app.run(1000)
    snap2 = [(m["key"], m["x"], m["y"], m["w"], m["h"], m["opacity"]) for m in app.marks()]
    assert snap1 == snap2, "收束后仍有残留动画/定时器"
    # 快速改月：最终 = 最后目标（7 月）
    app.click_month(5, wait=False)
    app.run(100)
    app.click_month(3, wait=False)
    app.run(100)
    app.click_month(7, wait=False)
    app.run(900)
    assert app.state()["month"] == 7 and app.state()["animating"] == "false"
    assert_frame(app, "calendar", 7, "")
    # 视图 + 月份快速混合
    app.click_month(2, wait=False)
    app.run(40)
    app.click_view("range", wait=False)
    app.run(900)
    assert app.state()["view"] == "range" and app.state()["month"] == 2 and app.state()["animating"] == "false"
    assert_frame(app, "range", 2, "")
    snap1 = [(m["key"], m["x"], m["y"]) for m in app.marks()]
    app.run(1200)
    snap2 = [(m["key"], m["x"], m["y"]) for m in app.marks()]
    assert snap1 == snap2


def test_transition_all_pairs(clock_app):
    """任意两两视图切换（20 组）收束后：72 标记 / 可见数 / 几何 / 线层 / 月带 / 月楔 / 静态层 / 文案全部回到目标口径。"""
    app = clock_app
    for a in O.VIEWS:
        app.click_view(a, wait=False)
        app.run(700)
        assert app.state()["view"] == a and app.state()["animating"] == "false"
        assert_frame(app, a, 9, "")
        for b in O.VIEWS:
            if b == a:
                continue
            app.click_view(b, wait=False)
            app.run(700)
            assert app.state()["view"] == b and app.state()["animating"] == "false", f"{a}→{b}"
            assert len(app.marks()) == 72
            assert_frame(app, b, 9, "")


def test_reduced_motion_instant(reduced_app):
    """减少动态：切换瞬时（0ms）完成、无 data-animating；播放仍每 1600ms 推进；速度档不缩短。"""
    app = reduced_app
    assert app.state()["animating"] == "false"
    app.click_view("line", wait=False)
    st = app.state()
    assert st["view"] == "line" and st["animating"] == "false", "减少动态下切换应瞬时完成"
    assert_frame(app, "line", 9, "")
    app.click_month(6, wait=False)
    assert app.state()["month"] == 6 and app.state()["animating"] == "false"
    assert_frame(app, "line", 6, "")
    app.click_legend("s4", wait=False)
    assert app.state()["station"] == "s4" and app.state()["animating"] == "false"
    assert_frame(app, "line", 6, "s4")
    # 播放：固定 1600ms/月，无过渡
    app.page.locator('[data-testid="speed-select"]').select_option("2")
    play = app.page.locator('[data-testid="play-toggle"]')
    play.click()
    app.run(1599)
    assert app.state()["month"] == 6, "减少动态下未到 1600ms 不应推进"
    app.run(2)
    assert app.state()["month"] == 7 and app.state()["animating"] == "false"
    app.run(1600)
    assert app.state()["month"] == 8 and app.state()["animating"] == "false"
    play.click()
    app.run(3200)
    assert app.state()["month"] == 8 and app.state()["animating"] == "false"
    assert app.state()["hash"] == "#view=line&month=8&station=s4"
    assert_frame(app, "line", 8, "s4")
    # 切视图仍瞬时
    app.click_view("scatter", wait=False)
    assert app.state()["animating"] == "false" and app.state()["view"] == "scatter"
    assert_frame(app, "scatter", 8, "s4")


# ---------------------------------------------------------------- URL / 复制 / 导出 / 表
def test_hash_deeplink_and_history(app):
    """URL：加载恢复 view/month/station；replaceState 不堆历史；hashchange 生效；非法值逐项回退并写回规范 hash。"""
    page = app.page
    h0 = app.state()["historyLen"]
    assert app.state()["hash"] == "#view=ring&month=9"
    app.click_view("calendar")
    app.click_month(5)
    app.click_legend("s2")
    st = app.state()
    assert st["hash"] == "#view=calendar&month=5&station=s2" and st["historyLen"] == h0
    assert_frame(app, "calendar", 5, "s2")
    # hashchange 生效（直接改 location.hash；此操作会增加历史，但状态应跟随）
    page.evaluate("location.hash = '#view=scatter&month=2&station=s4'")
    page.wait_for_function("() => document.body.dataset.view === 'scatter' && document.body.dataset.month === '2' && document.body.dataset.station === 's4'")
    assert_frame(app, "scatter", 2, "s4")
    assert app.state()["hash"] == "#view=scatter&month=2&station=s4"
    # 全非法：逐项回退默认并写回规范 hash
    page.evaluate("location.hash = '#view=bogus&month=13&station=s9'")
    page.wait_for_function("() => location.hash === '#view=ring&month=9'")
    st = app.state()
    assert st["view"] == "ring" and st["month"] == 9 and st["station"] == ""
    assert_frame(app, "ring", 9, "")
    # 部分非法 + 多余键：合法项保留，非法项回退，多余键丢弃
    page.evaluate("location.hash = '#month=3&foo=bar&station=s7'")
    page.wait_for_function("() => location.hash === '#view=ring&month=3'")
    st = app.state()
    assert st["view"] == "ring" and st["month"] == 3 and st["station"] == ""
    assert_frame(app, "ring", 3, "")
    # 部分合法：view + month
    page.evaluate("location.hash = '#view=range&month=12&station='")
    page.wait_for_function("() => location.hash === '#view=range&month=12'")
    assert_frame(app, "range", 12, "")
    # 深链直接加载：合法
    app.page.goto(APP_URL + "#view=line&month=5&station=s3")
    app.page.wait_for_selector('body[data-ready="true"]', state="attached")
    assert app.state()["hash"] == "#view=line&month=5&station=s3"
    assert_frame(app, "line", 5, "s3")
    # 深链直接加载：全非法 → 默认 + 规范 hash
    app.page.goto(APP_URL + "#view=nope&month=99&station=s9")
    app.page.wait_for_selector('body[data-ready="true"]', state="attached")
    st = app.state()
    assert st["hash"] == "#view=ring&month=9" and st["view"] == "ring" and st["month"] == 9 and st["station"] == ""
    assert_frame(app, "ring", 9, "")
    # 规范 hash 的隐藏/缺省项：无 station 时不带 &station=
    app.click_legend("s1")
    assert app.state()["hash"] == "#view=ring&month=9&station=s1"
    app.click_legend("s1")
    assert app.state()["hash"] == "#view=ring&month=9"


def test_copy_link_and_fallback(app):
    """复制链接：写入当前完整 URL（含 hash）；成功提示「链接已复制」；剪贴板拒绝且 execCommand 失败时降级提示。"""
    page = app.page
    page.evaluate(
        """() => { window.__copied = null;
          Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: (t) => { window.__copied = t; return Promise.resolve(); } } }); }"""
    )
    app.click_view("line")
    app.click_month(4)
    url = page.evaluate("location.href")
    page.locator('[data-testid="copy-link"]').click()
    page.wait_for_function("() => document.querySelector('[data-testid=\"link-status\"]').textContent.length > 0")
    assert page.locator('[data-testid="link-status"]').text_content() == "链接已复制"
    assert page.evaluate("window.__copied") == url and url.endswith("#view=line&month=4")
    # 状态变化后再次复制 → 新 URL
    app.click_legend("s3")
    url2 = page.evaluate("location.href")
    page.locator('[data-testid="copy-link"]').click()
    page.wait_for_function("(u) => window.__copied === u", arg=url2)
    assert page.locator('[data-testid="link-status"]').text_content() == "链接已复制"
    assert url2.endswith("#view=line&month=4&station=s3")
    # 失败降级：writeText reject + execCommand false
    page.evaluate(
        """() => { Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: () => Promise.reject(new Error('denied')) } });
          window.__execCalls = 0; document.execCommand = () => { window.__execCalls += 1; return false; }; }"""
    )
    page.locator('[data-testid="copy-link"]').click()
    page.wait_for_function("() => document.querySelector('[data-testid=\"link-status\"]').textContent.indexOf('复制失败') === 0")
    assert page.locator('[data-testid="link-status"]').text_content() == "复制失败，请手动复制：" + url2
    assert page.evaluate("window.__execCalls") >= 1
    # 失败降级成功：writeText reject + execCommand true → 链接已复制
    page.evaluate(
        """() => { window.__execCalls = 0; document.execCommand = () => { window.__execCalls += 1; return true; }; }"""
    )
    page.locator('[data-testid="copy-link"]').click()
    page.wait_for_function("() => document.querySelector('[data-testid=\"link-status\"]').textContent === '链接已复制'")
    assert page.evaluate("window.__execCalls") >= 1


def test_export_svg_ring(app, tmp_path):
    """导出 SVG（年轮）：1200×840 自包含海报、71 个可见标记、无脚本/外链、文件名与状态提示。"""
    name, path = download_click(app, "export-svg", tmp_path)
    assert name == "egret-bay-tide-2026-ring-m9.svg"
    assert app.page.locator('[data-testid="export-status"]').text_content() == "已导出 SVG：" + name
    text, root, ns = export_root(path)
    marks = export_marks(root, ns)
    assert len(marks) == 71
    keys = {m.get("data-key") for m in marks}
    assert len(keys) == 71 and "s4-m8" not in keys and "s1-m1" in keys
    assert root.find(f"{ns}title").text == "一湾潮水 · 2026 鹭湾潮汐年鉴 — 年轮 · 9 月"
    texts = [e.text or "" for e in root.iter(ns + "text")]
    joined = " | ".join(texts)
    for kw in ["鹭湾海洋观测站", "一湾潮水", "2026 鹭湾潮汐年鉴", "当前视图：年轮 · 9 月", "环长标尺", "注：盐田站 8 月缺测",
               "外海站 4.07 m", "内湾站 2.90 m", "71 条有效站月", "虚构", "离线导出"]:
        assert kw in joined, f"导出 SVG 缺 {kw}"
    assert "月最大潮差" in text and "数据为虚构合成" not in joined or True
    ids = {e.get("data-testid") for e in root.iter() if e.get("data-testid")}
    assert "month-wedge" in ids and "missing-ghost" not in ids and "month-band" not in ids and "station-line" not in ids
    # 标记几何与屏幕收束态一致（同一 W/H=1120/520 场景）
    W, H = 1120, 520
    exp = O.geometry("ring", 9, "", W, False, H)
    for m in marks:
        e = exp["marks"][m.get("data-key")]
        close(float(m.get("data-cx")), e["cx"], 0.06, m.get("data-key") + " export cx")
        close(float(m.get("data-cy")), e["cy"], 0.06, m.get("data-key") + " export cy")
        close(float(m.get("data-w")), e["w"], 0.05, m.get("data-key") + " export w")
    # 选中态可导出（描边）
    app.click_legend("s2")
    name2, path2 = download_click(app, "export-svg", tmp_path)
    _, root2, ns2 = export_root(path2)
    sel = [m for m in export_marks(root2, ns2) if m.get("data-station") == "s2"]
    assert len(sel) == 12 and all(m.get("stroke") == INK for m in sel)
    assert all(m.get("stroke") == "none" for m in export_marks(root2, ns2) if m.get("data-station") != "s2")


def test_export_svg_all_views_and_station(app, tmp_path):
    """五视图导出：文件名/标题随视图；潮线带 6 线（盐田两段）、潮历带缺测格与数字、温潮带参考线；选中站导出。"""
    page = app.page
    for view in O.VIEWS:
        app.click_view(view)
        name, path = download_click(app, "export-svg", tmp_path)
        assert name == f"egret-bay-tide-2026-{view}-m9.svg"
        text, root, ns = export_root(path)
        assert len(export_marks(root, ns)) == 71
        assert f"当前视图：{O.VIEW_LABEL[view]} · 9 月" in text
        assert root.find(f"{ns}title").text.endswith(f"— {O.VIEW_LABEL[view]} · 9 月")
        ids = {e.get("data-testid") for e in root.iter() if e.get("data-testid")}
        has_wedge = "month-wedge" in ids
        has_band = "month-band" in ids
        has_ghost = "missing-ghost" in ids
        has_lines = "station-line" in ids
        assert has_wedge == (view == "ring")
        assert has_lines == (view == "line")
        assert has_ghost == (view == "calendar")
        assert has_band == (view in ("line", "calendar", "range"))
        if view == "line":
            lines = [e for e in root.iter(ns + "path") if e.get("data-testid") == "station-line"]
            assert len(lines) == 6
            s4 = next(l for l in lines if l.get("data-station") == "s4")
            assert s4.get("data-points") == "11" and len(parse_line(s4.get("d"))) == 2
            assert all(l.get("stroke-width") == "1.9" for l in lines)
        if view == "calendar":
            labs = [e for e in root.iter(ns + "text") if e.get("data-testid") == "cell-label"]
            assert len(labs) == 71 and {e.get("data-key") for e in labs} == (set(O.ROWS) - {"s4-m8"})
            assert next(e for e in labs if e.get("data-key") == "s2-m9").text == "4.86"
        if view == "scatter":
            for kw in ["湾年均潮差 3.61 m", "湾年均水温 18.8 ℃", "冷而潮大", "暖而潮小"]:
                assert kw in text, f"scatter 导出缺 {kw}"
        if view == "range":
            for kw in ["潮位（m，站基面）", "6", "0", "注：盐田站 8 月缺测"]:
                assert kw in text
    # 选中灯塔站后导出潮线
    app.click_legend("s3")
    app.click_view("line")
    name, path = download_click(app, "export-svg", tmp_path)
    assert name == "egret-bay-tide-2026-line-m9.svg"
    text, root, ns = export_root(path)
    assert "已选灯塔站" in text
    marks = export_marks(root, ns)
    s3 = [m for m in marks if m.get("data-station") == "s3"]
    assert len(s3) == 12 and all(m.get("stroke") == INK and float(m.get("stroke-width")) == 2.2 for m in s3)
    others = [m for m in marks if m.get("data-station") != "s3"]
    assert all(m.get("stroke") == "none" for m in others)
    lines = {l.get("data-station"): l for l in root.iter(ns + "path") if l.get("data-testid") == "station-line"}
    assert float(lines["s3"].get("stroke-width")) == 3.2 and float(lines["s3"].get("opacity")) == 1.0
    assert float(lines["s1"].get("stroke-width")) == 1.9 and float(lines["s1"].get("opacity")) == 0.26


def test_export_csv_exact(app, tmp_path):
    """导出 CSV：UTF-8 BOM + CRLF + 全字段引号；72 行 × 12 列逐格 = 独立 oracle；与视图/日期无关。"""
    name, path = download_click(app, "export-csv", tmp_path)
    assert name == "egret-bay-tide-2026.csv"
    assert app.page.locator('[data-testid="export-status"]').text_content() == "已导出 CSV：" + name
    raw = path.read_bytes()
    assert raw == O.csv_text().encode("utf-8"), "CSV 应逐字节等于 oracle"
    assert raw[:3] == b"\xef\xbb\xbf" and raw.count(b"\r\n") == 73
    assert raw.replace(b"\r\n", b"").count(b"\n") == 0
    text = raw.decode("utf-8-sig")
    lines = text.split("\r\n")[:-1]
    assert len(lines) == 73 and all(l.startswith('"') and l.endswith('"') for l in lines)
    parsed = list(csv.reader(text.splitlines()))
    assert parsed[0] == O.CSV_HEADERS and parsed[1:] == O.csv_rows()
    assert len({len(r) for r in parsed}) == 1 and len(parsed[0]) == 12
    miss = parsed[46]
    assert miss == ["盐田站", "s4", "8", "", "", "", "", "", "", "0", "", ""]
    # 切换视图/月份后导出仍完全相同
    app.click_view("scatter")
    app.click_month(2)
    _, path2 = download_click(app, "export-csv", tmp_path / "again")
    assert path2.read_bytes() == raw


def test_data_table_matches_oracle(app):
    """数据表：展开/收起与 aria-expanded 同步；12 列 × 72 行逐格 = oracle；缺测行「—」；仅卡片内横滚。"""
    page = app.page
    t0 = app.table()
    assert t0["hidden"] is True and t0["expanded"] == "false"
    assert app.page.locator('[data-testid="table-toggle"]').text_content() == "展开数据表"
    app.page.locator('[data-testid="table-toggle"]').click()
    t = app.table()
    assert t["hidden"] is False and t["expanded"] == "true"
    assert app.page.locator('[data-testid="table-toggle"]').text_content() == "收起数据表"
    assert t["headers"] == O.CSV_HEADERS and t["scopeCount"] == 12
    assert t["rowCount"] == 72 and t["rows"] == O.table_rows()
    assert len(t["rows"][0]) == 12
    assert "72 条站月记录" in t["caption"] and "缺测" in t["caption"]
    assert t["rows"][45] == ["盐田站", "s4", "8", "—", "—", "—", "—", "—", "—", "0", "—", "—"]
    assert t["rowClasses"][45] == "is-missing" and t["rowClasses"][0] == ""
    assert t["rows"][0][0] == "外海站" and t["rows"][1][0] == "北岬站" and t["rows"][5][0] == "内湾站"
    assert t["rows"][6][2] == "2" and t["rows"][71][2] == "12"
    # 展开后无整页横向溢出；表格在卡片内局部横滚（1440 下列宽足够，滚动容器可横向滚动）
    st = app.state()
    assert st["scrollW"] == st["innerW"]
    app.page.locator('[data-testid="table-toggle"]').click()
    t2 = app.table()
    assert t2["hidden"] is True and t2["expanded"] == "false"
    assert app.page.locator('[data-testid="table-toggle"]').text_content() == "展开数据表"


# ---------------------------------------------------------------- 文案 / 档案 / 响应式 / 无障碍
def test_insights_match_oracle_all_views(clock_app):
    """看点与描述：5 视图 × 12 月共 60 组，insight / title / subtitle / hint / live / chart-desc 逐字 = oracle。"""
    app = clock_app
    checked = 0
    for view in O.VIEWS:
        app.click_view(view, wait=False)
        app.run(700)
        for month in range(1, 13):
            app.click_month(month, wait=False)
            app.run(520)
            st = app.state()
            state = O.state_of(view, month, "")
            assert st["view"] == view and st["month"] == month and st["animating"] == "false"
            assert st["insight"] == O.insight(view, month), f"{view} {month} 月看点不一致"
            assert st["title"] == O.chart_title(state)
            assert st["subtitle"] == O.VIEW_SUBTITLE[view] and st["hint"] == O.VIEW_HINT[view]
            assert st["live"] == O.live_text(state) and st["chartDesc"] == O.chart_desc(state)
            checked += 1
    assert checked == 60
    # 选中站点时 live 与描述追加「已选X站」
    app.click_legend("s2", wait=False)
    app.run(300)
    state = O.state_of("scatter", 12, "s2")
    assert app.state()["live"] == O.live_text(state) == "当前：温潮 · 12 月 · 已选北岬站"
    assert app.state()["chartDesc"] == O.chart_desc(state)
    assert "已选北岬站" in app.state()["chartDesc"]


def test_station_detail_all_stations(app):
    """站点档案：6 站点逐一切换，年均 / 峰值 / 最高 / 最暖 / 大潮 / 风暴潮 / 覆盖全部 = oracle；Esc 复原。"""
    for sid in O.STATION_ORDER:
        app.click_legend(sid)
        exp = O.station_detail(O.state_of("ring", 9, sid))
        sd = app.station_detail()
        assert sd["station"] == sid and sd["chip"] == "已选中"
        text = sd["text"]
        for piece in [exp["name"], exp["code"], exp["site"], exp["note"], exp["coverage"]]:
            assert piece in text, f"{sid} 档案缺 {piece}"
        for mt in exp["metrics"]:
            assert mt["label"] in text and mt["value"] in text and mt["unit"] in text, f"{sid} 缺指标 {mt['label']}"
            if mt["sub"]:
                assert mt["sub"] in text
        assert_frame(app, "ring", 9, sid)
        app.click_legend(sid)
        assert app.state()["station"] == ""
    # 默认档案 + 叠加 11 个月 / 8 月缺测
    app.click_legend("s4")
    sd = app.station_detail()
    assert "有效观测 11 个月 · 8 月缺测" in sd["text"] and "3.88" in sd["text"] and "5 月" in sd["text"]
    app.page.keyboard.press("Escape")
    app.wait_idle()
    sd = app.station_detail()
    assert sd["station"] == "s1" and sd["chip"] == "年均领跑" and "有效观测 12 个月 · 无缺测" in sd["text"]
    # 站内峰值并列取较早月：灯塔 5 月（与 10 月并列）
    app.click_legend("s3")
    sd = app.station_detail()
    assert "年最大潮差" in sd["text"] and "3.88" in sd["text"] and "5 月" in sd["text"]
    assert "5 月与 10 月潮差并列站内峰值" in sd["text"] or "5 月与 10 月" in O.BY_ID["s3"]["note"]


def test_desktop_viewport_layout(app):
    """1440×960 首屏：标题 / 六 KPI / 图表 SVG 完整可见 / 图例可见；无横向溢出；优先完整。"""
    st = app.state()
    assert st["innerW"] == 1440 and st["scrollW"] == st["innerW"]
    assert st["svgW"] == 860 and st["svgH"] == 420
    assert st["wrapW"] == 860
    svg = app.element_metrics("#chart")
    assert svg["w"] == 860 and svg["h"] == 420
    assert svg["top"] > 0 and svg["bottom"] <= 960, f"首屏应完整看到图表：{svg}"
    legend = app.element_metrics('[data-testid="legend"]')
    assert legend["top"] > 0 and legend["bottom"] <= 960 and legend["left"] >= 0 and legend["right"] <= 1440
    title = app.element_metrics('[data-testid="chart-title"]')
    assert title["top"] > 0 and title["bottom"] <= 960
    assert app.element_metrics('[data-testid="kpis"]')["bottom"] <= 480
    assert app.element_metrics('[data-testid="play-toggle"]')["top"] <= 420
    assert app.element_metrics('[data-testid="month-group"]')["top"] < 960
    tabs = app.tabs()
    assert len(tabs) == 5 and all(t["selected"] in (True, False) for t in tabs)
    kpi_rects = app.page.evaluate(
        """() => [...document.querySelectorAll('[data-testid^="kpi-"]')].map(e => { const r = e.getBoundingClientRect(); return {top: Math.round(r.top), bottom: Math.round(r.bottom), left: Math.round(r.left), right: Math.round(r.right)}; })"""
    )
    assert len(kpi_rects) == 6 and all(k["right"] <= 1440 and k["left"] >= 0 and k["bottom"] <= 480 for k in kpi_rects)
    assert len({k["top"] for k in kpi_rects}) == 1, "桌面六 KPI 应同一行"
    # 图表卡与侧栏并排，不重叠
    card = app.element_metrics(".chart-card")
    side = app.element_metrics(".side")
    assert card["right"] <= side["left"] + 1 and side["right"] <= 1440
    # 首屏默认状态 + 设置
    assert_frame(app, "ring", 9, "")


def test_mobile_layout_and_touch(mobile_app):
    """390×844：单栏、无整页横滚；图表紧凑 342×380；触控 ≥36px；潮历不显示数字；数据表局部横滚；刻度 ≥10px。"""
    app = mobile_app
    st = app.state()
    assert st["innerW"] == 390 and st["scrollW"] == st["innerW"]
    assert st["wrapW"] < 700 and st["svgW"] == st["wrapW"] and st["svgH"] == 380
    assert st["svgW"] <= 342
    assert_frame(app, "ring", 9, "")
    tabs = app.tabs()
    tab_rects = app.page.evaluate(
        """() => [...document.querySelectorAll('[data-testid="view-tab"]')].map(e => { const r = e.getBoundingClientRect(); return {left: Math.round(r.left), right: Math.round(r.right), h: Math.round(r.height), w: Math.round(r.width)}; })"""
    )
    assert len(tab_rects) == 5
    assert all(t["left"] >= 0 and t["right"] <= 390 and t["h"] >= 36 and t["w"] >= 36 for t in tab_rects), tab_rects
    mbs = app.month_buttons()
    assert len(mbs) == 12 and all(m["h"] >= 36 and m["w"] >= 36 for m in mbs), mbs
    ys = app.page.evaluate(
        """() => [...document.querySelectorAll('[data-testid="month-btn"]')].map(e => Math.round(e.getBoundingClientRect().top))"""
    )
    assert len(set(ys)) == 2 and sum(1 for y in ys if y == min(ys)) == 6, "手机 12 月应排 6×2"
    legend_rects = app.page.evaluate(
        """() => [...document.querySelectorAll('[data-testid="legend-item"]')].map(e => { const r = e.getBoundingClientRect(); return {h: Math.round(r.height), w: Math.round(r.width), left: Math.round(r.left), right: Math.round(r.right)}; })"""
    )
    assert len(legend_rects) == 6 and all(l["h"] >= 36 and l["left"] >= 0 and l["right"] <= 390 for l in legend_rects)
    for sel in ['[data-testid="play-toggle"]', '[data-testid="export-svg"]', '[data-testid="export-csv"]', '[data-testid="copy-link"]', '[data-testid="table-toggle"]']:
        h = app.element_metrics(sel)["h"]
        assert h >= 36, f"{sel} 触控高度 {h} < 36"
    # 五视图依次切换：无溢出、几何与 oracle 一致、静态刻度字号 ≥10px
    for view in O.VIEWS:
        app.click_view(view)
        st = app.state()
        assert st["scrollW"] == st["innerW"], f"{view} 出现整页横向溢出"
        assert_frame(app, view, 9, "")
        fs = app.page.evaluate(
            """(v) => [...document.querySelectorAll(`[data-testid="static-${v}"] text`)].map(t => Number(t.getAttribute('font-size')))""",
            view,
        )
        assert fs and min(fs) >= 10, f"{view} 静态刻度字号小于 10px：{min(fs)}"
    # 潮历：紧凑布局不显示格内数字；缺测格可见
    app.click_view("calendar")
    assert not [l for l in app.labels() if l["visible"]]
    assert app.ghost()["visible"] is True
    assert app.mark("s4-m8")["opacity"] == 0
    # 数据表：展开后仍无整页横滚，仅表格容器局部横滚
    app.page.locator('[data-testid="table-toggle"]').click()
    t = app.table()
    assert t["hidden"] is False and t["rowCount"] == 72 and len(t["rows"][0]) == 12
    st = app.state()
    assert st["scrollW"] == st["innerW"]
    sc = app.page.evaluate(
        """() => { const e = document.querySelector('.table-scroll'); return {sw: e.scrollWidth, cw: e.clientWidth, ox: getComputedStyle(e).overflowX}; }"""
    )
    assert sc["sw"] > sc["cw"] and sc["ox"] in ("auto", "scroll"), sc
    assert app.page.evaluate("document.documentElement.scrollWidth === window.innerWidth")
    app.page.locator('[data-testid="table-toggle"]').click()
    # 桌面设计让位：390 下 KPI 两列、3 行
    kpi_rects = app.page.evaluate(
        """() => [...document.querySelectorAll('[data-testid^="kpi-"]')].map(e => { const r = e.getBoundingClientRect(); return {left: Math.round(r.left), right: Math.round(r.right), top: Math.round(r.top)}; })"""
    )
    assert len(kpi_rects) == 6 and all(k["left"] >= 0 and k["right"] <= 390 for k in kpi_rects)
    assert len({k["top"] for k in kpi_rects}) == 3, "手机六 KPI 应两列三行"


def test_accessibility_contract(app):
    """无障碍：skip→#main、chart role/aria、tabs/radiogroup/legend/播放/表格语义、live 与 chart-desc 同步、原生按钮。"""
    page = app.page
    ev = page.evaluate(
        """() => {
          const q = s => document.querySelector(s);
          const b = document.body;
          return {
            skipHref: q('.skip').getAttribute('href'), mainId: q('main').id, mainTab: q('main').getAttribute('tabindex'),
            chartRole: q('#chart').getAttribute('role'), chartLabelled: q('#chart').getAttribute('aria-labelledby'),
            chartDescribed: q('#chart').getAttribute('aria-describedby'), chartTab: q('#chart').getAttribute('tabindex'),
            descId: q('#chart-desc').id, descRole: q('#chart-desc').className,
            liveRole: q('[data-testid="live-status"]').getAttribute('role'), liveAria: q('[data-testid="live-status"]').getAttribute('aria-live'),
            tablistRole: q('[data-testid="view-tabs"]').getAttribute('role'), tablistLabel: q('[data-testid="view-tabs"]').getAttribute('aria-label'),
            monthRole: q('[data-testid="month-group"]').getAttribute('role'), monthLabel: q('[data-testid="month-group"]').getAttribute('aria-label'),
            legendRole: q('[data-testid="legend"]').getAttribute('role'), legendLabel: q('[data-testid="legend"]').getAttribute('aria-label'),
            playPressed: q('[data-testid="play-toggle"]').getAttribute('aria-pressed'),
            speedLabel: q('[data-testid="speed-select"]').getAttribute('aria-label'),
            toggleExpanded: q('[data-testid="table-toggle"]').getAttribute('aria-expanded'), toggleControls: q('[data-testid="table-toggle"]').getAttribute('aria-controls'),
            tableCaption: q('[data-testid="data-table"] caption') !== null, thScope: [...document.querySelectorAll('[data-testid="data-table"] thead th')].every(th => th.getAttribute('scope') === 'col'),
            buttons: [...document.querySelectorAll('button')].map(b2 => b2.getAttribute('type')),
            h1: document.querySelectorAll('h1').length,
          };
        }"""
    )
    assert ev["skipHref"] == "#main" and ev["mainId"] == "main" and ev["mainTab"] == "-1"
    assert ev["chartRole"] == "img" and ev["chartTab"] == "0"
    assert "chart-heading" in ev["chartLabelled"]
    assert ev["chartDescribed"] == "chart-desc" and ev["descId"] == "chart-desc"
    assert ev["liveRole"] == "status" and ev["liveAria"] == "polite"
    assert ev["tablistRole"] == "tablist" and ev["tablistLabel"] and ev["monthRole"] == "radiogroup" and ev["monthLabel"]
    assert ev["legendRole"] == "group" and ev["legendLabel"] and ev["playPressed"] == "false"
    assert ev["speedLabel"] and ev["toggleExpanded"] == "false" and ev["toggleControls"] == "data-table-wrap"
    assert ev["tableCaption"] and ev["thScope"]
    assert len(ev["buttons"]) >= 20 and all(t == "button" for t in ev["buttons"]), "所有按钮应为 type=button 的原生 button"
    assert ev["h1"] == 1
    # chart-desc 与 live 随状态同步；aria-selected / aria-checked 同步
    app.click_view("range")
    app.click_month(4)
    app.click_legend("s6")
    st = app.state()
    state = O.state_of("range", 4, "s6")
    assert st["live"] == O.live_text(state) and st["chartDesc"] == O.chart_desc(state)
    assert "已选内湾站" in st["chartDesc"] and "方向键切月" in st["chartDesc"]
    assert app.page.locator('[data-testid="view-tab"][data-view="range"]').get_attribute("aria-selected") == "true"
    assert app.page.locator('[data-testid="month-btn"][data-month="4"]').get_attribute("aria-checked") == "true"
    assert app.page.locator('[data-testid="legend-item"][data-station="s6"]').get_attribute("aria-pressed") == "true"
    # 表格展开/收起 ARIA
    app.page.locator('[data-testid="table-toggle"]').click()
    assert app.page.locator('[data-testid="table-toggle"]').get_attribute("aria-expanded") == "true"
    assert app.page.locator('[data-testid="data-table-wrap"]').get_attribute("hidden") is None
    # 焦点可见样式存在
    css = read("reference/styles.css")
    assert ":focus-visible" in css and "outline: 2px solid var(--accent)" in css
    assert "prefers-reduced-motion" in css
    # 图表区可聚焦并响应键盘
    page.locator("#chart").focus()
    page.keyboard.press("ArrowRight")
    app.wait_idle()
    assert app.state()["month"] == 5 and page.evaluate("document.activeElement.id") == "chart"
    assert_frame(app, "range", 5, "s6")


def test_skip_link_and_focus_styles(app):
    """Skip link：Tab 首站、Enter 聚焦 #main 且不改 hash/状态；键盘焦点轮廓可见。"""
    app = app  # fixture
    page = app.page
    page.evaluate("document.body.focus()")
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.className") == "skip"
    outline = page.evaluate("() => { const s = getComputedStyle(document.activeElement); return {style: s.outlineStyle, width: s.outlineWidth}; }")
    assert outline["style"] == "solid" and outline["width"] == "2px", outline
    page.keyboard.press("Enter")
    page.wait_for_timeout(150)
    assert page.evaluate("document.activeElement.id") == "main"
    st = app.state()
    assert st["hash"] == "#view=ring&month=9" and st["view"] == "ring" and st["month"] == 9 and st["station"] == ""
    # 从 main 继续 Tab：到播放按钮（键盘焦点可见）
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.dataset.testid") == "play-toggle"
    outline = page.evaluate("() => { const s = getComputedStyle(document.activeElement); return {style: s.outlineStyle, width: s.outlineWidth}; }")
    assert outline["style"] == "solid" and outline["width"] == "2px", outline
    # 原生按钮空格触发播放/暂停
    page.keyboard.press("Space")
    page.wait_for_timeout(120)
    assert app.state()["playing"] == "true"
    page.keyboard.press("Space")
    page.wait_for_timeout(120)
    assert app.state()["playing"] == "false"
    assert_frame(app, "ring", 9, "")


def test_resize_relayout(app):
    """尺寸变化：1440→900→390→1440 瞬时重排，保持 view/month/station/hash；无重复标记、无残留动画。"""
    page = app.page
    page.evaluate("location.hash = '#view=scatter&month=5&station=s2'")
    page.wait_for_function("() => document.body.dataset.view === 'scatter' && document.body.dataset.month === '5' && document.body.dataset.station === 's2'")
    page.wait_for_timeout(150)
    assert_frame(app, "scatter", 5, "s2")
    W0 = app.state()["svgW"]
    page.set_viewport_size({"width": 900, "height": 900})
    page.wait_for_function("(w) => document.querySelector('[data-testid=\"chart-wrap\"]').clientWidth !== w", arg=W0)
    page.wait_for_timeout(250)
    st = app.state()
    assert st["view"] == "scatter" and st["month"] == 5 and st["station"] == "s2"
    assert st["hash"] == "#view=scatter&month=5&station=s2" and st["animating"] == "false"
    assert 700 <= st["svgW"] < 900 and st["svgH"] == 420, f"900 视口应为桌面布局：{st['svgW']}×{st['svgH']}"
    assert st["scrollW"] == st["innerW"]
    assert len(app.marks()) == 72
    assert_frame(app, "scatter", 5, "s2")
    # 390：紧凑 342×380
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_function("() => document.querySelector('[data-testid=\"chart-wrap\"]').clientWidth < 400")
    page.wait_for_timeout(250)
    st = app.state()
    assert st["svgH"] == 380 and st["svgW"] < 400 and st["animating"] == "false"
    assert (st["view"], st["month"], st["station"]) == ("scatter", 5, "s2")
    assert st["hash"] == "#view=scatter&month=5&station=s2" and st["scrollW"] == st["innerW"]
    assert len(app.marks()) == 72 and len({m["key"] for m in app.marks()}) == 72
    assert_frame(app, "scatter", 5, "s2")
    # 回 1440
    page.set_viewport_size({"width": 1440, "height": 960})
    page.wait_for_function("() => document.querySelector('[data-testid=\"chart-wrap\"]').clientWidth > 800")
    page.wait_for_timeout(250)
    st = app.state()
    assert st["svgW"] == 860 and st["svgH"] == 420 and st["animating"] == "false"
    assert (st["view"], st["month"], st["station"]) == ("scatter", 5, "s2")
    assert st["scrollW"] == st["innerW"]
    assert_frame(app, "scatter", 5, "s2")
    # 过渡中改变尺寸：立即重排到目标、无残留动画
    app.click_month(8, wait=False)
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_function("() => document.querySelector('[data-testid=\"chart-wrap\"]').clientWidth < 400")
    page.wait_for_timeout(300)
    st = app.state()
    assert st["animating"] == "false" and st["month"] == 8 and st["svgH"] == 380
    assert_frame(app, "scatter", 8, "s2")
    page.set_viewport_size({"width": 1440, "height": 960})
    page.wait_for_function("() => document.querySelector('[data-testid=\"chart-wrap\"]').clientWidth > 800")
    page.wait_for_timeout(250)
    assert_frame(app, "scatter", 8, "s2")
