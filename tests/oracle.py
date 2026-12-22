# -*- coding: utf-8 -*-
"""独立 oracle：只读 input/data/ 的原始 CSV / JSON，复算全部派生口径、文案与几何。

与 reference/engine.js 完全独立实现（Python + Decimal 半入），用于验收对照：
  - 口径：月最大潮差、站年均、距平、湾均、大潮日占比、并列 / 缺测 / 半入边界；
  - 文案：五视图 × 十二月的看点、KPI、站点档案、tooltip、图表描述；
  - 几何：五视图的标记中心 / 宽高 / 圆角 / 旋转、透明度、折线点、月带、月楔、缺测格；
  - 导出：CSV 逐格、数据表逐格、静态层文本。
"""
from __future__ import annotations

import csv
import json
import math
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "input" / "data"

VIEWS = ["ring", "line", "calendar", "range", "scatter"]
VIEW_LABEL = {"ring": "年轮", "line": "潮线", "calendar": "潮历", "range": "潮位", "scatter": "温潮"}
VIEW_SUBTITLE = {
    "ring": "六条年轮，一湾潮水的十二个月",
    "line": "六站十二个月的潮差起伏",
    "calendar": "六站 × 十二月：潮差矩阵",
    "range": "高低潮位带：一月里的起落",
    "scatter": "水温 × 潮差：哪个月最“暖而潮大”",
}
VIEW_HINT = {
    "ring": "由内向外依次为外海、北岬、灯塔、盐田、白鹭渡、内湾；每站一条环，环长 = 当月月最大潮差（0–5.2 m 比例）；朱砂扇形标出当前月份。",
    "line": "横轴 1–12 月，纵轴月最大潮差 2.4–5.0 m；每站一条折线，放大的圆点是当前月份，朱砂色带标出当月；盐田站 8 月缺测处断线。",
    "calendar": "行 = 六站（上→下：外海→内湾），列 = 十二月；色深与格内数字 = 月最大潮差；8 月盐田站缺测以斜线格表示。",
    "range": "横轴 1–12 月，纵轴潮位 0–6 m（站基面）；每月六根潮位带并排，从当月最低潮位画到最高潮位，带长 = 月最大潮差。",
    "scatter": "横轴海水月均温 8–32 ℃，纵轴月最大潮差 2.4–5.0 m；气泡面积 = 大潮天数（6–9 天）；虚线为湾年均潮差 3.61 m 与湾年均水温 18.8 ℃。",
}
DEFAULT_STATE = {"view": "ring", "month": 9, "station": ""}
FOCUS = {"ring": "年轮", "line": "潮线", "calendar": "潮历", "range": "潮位", "scatter": "温潮"}
C = {
    "paper": "#F4EEE2", "card": "#FBF8F1", "ink": "#1E2B2F", "muted": "#5C6B70", "rule": "#D8CEBC",
    "accent": "#C4472F", "sea": "#0B6E75", "note": "#6A6253",
}
GEO = {
    "heights": {"desktop": 420, "compact": 380},
    "pad": {"desktop": {"l": 52, "r": 22, "t": 30, "b": 40}, "compact": {"l": 38, "r": 14, "t": 26, "b": 34}},
    "compactBelow": 700,
    "view_ms": 600, "month_ms": 480, "select_ms": 260, "click_ms": 280,
    "play_ms": {"1": 1600, "2": 800, "0.5": 3200}, "reduced_play_ms": 1600,
    "ring": {"ro": 0.40, "r0": 0.30, "dr": 0.095, "lenBase": 0.04, "lenK": 0.15, "vmax": 5.2, "half": 14, "inner": 0.24, "outer": 0.965},
    "line": {"vmin": 2.4, "vmax": 5.0, "rBase": 4.6, "rFocus": 7.0, "rBaseC": 3.8, "rFocusC": 5.5},
    "cal": {"heatMin": 2.4, "heatMax": 5.0, "alpha0": 0.18, "alphaK": 0.50, "gap": 4, "gapC": 2, "textMinCell": 46},
    "range": {"vmin": 0, "vmax": 6.0, "w": 4.6, "wC": 2.6, "dx": 7.2, "dxC": 3.4},
    "scatter": {"xmin": 8, "xmax": 32, "ymin": 2.4, "ymax": 5.0, "rBase": 4.0, "rStep": 1.0, "rDays0": 6, "rC": 0.82},
}


def _load():
    stations = json.loads((DATA / "stations.json").read_text(encoding="utf-8"))
    meta = json.loads((DATA / "meta.json").read_text(encoding="utf-8"))
    with (DATA / "tide-2026.csv").open(encoding="utf-8", newline="") as fh:
        raw = list(csv.DictReader(fh))
    return stations, meta, raw


STATIONS, META, _RAW = _load()
STATION_ORDER = [s["id"] for s in STATIONS]
BY_ID = {s["id"]: dict(s, index=i) for i, s in enumerate(STATIONS)}
RAW_ROWS = _RAW


def half_up_int(num: int, den: int) -> int:
    """非负整数 num/den 四舍五入（半入）为整数。"""
    assert num >= 0 and den > 0
    return (2 * num + den) // (2 * den)


def dec2(v) -> Decimal:
    return Decimal(str(v))


def q(dec: Decimal, dp: int) -> Decimal:
    return dec.quantize(Decimal(1).scaleb(-dp), rounding=ROUND_HALF_UP)


def fmt2(cents: int) -> str:
    a = abs(cents)
    return ("-" if cents < 0 else "") + f"{a // 100}.{a % 100:02d}"


def signed2(cents: int) -> str:
    if cents > 0:
        return "+" + fmt2(cents)
    if cents < 0:
        return "-" + fmt2(-cents)
    return "0.00"


def fmt1(tenths: int) -> str:
    a = abs(tenths)
    return ("-" if tenths < 0 else "") + f"{a // 10}.{a % 10}"


# ---------- 建模 ----------
ROWS = {}
STATION_ROWS = {sid: [] for sid in STATION_ORDER}
ORDERED = []  # 月 → 站
for r in RAW_ROWS:
    sid, m = r["station_id"], int(r["month"])
    valid = int(r["valid_days"]) > 0 and r["high_tide_m"] != "" and r["low_tide_m"] != ""
    row = {
        "key": f"{sid}-m{m}", "station": sid, "month": m, "valid": valid,
        "high_cents": int(round(dec2(r["high_tide_m"]) * 100)) if valid else None,
        "low_cents": int(round(dec2(r["low_tide_m"]) * 100)) if valid else None,
        "sst_tenths": int(round(dec2(r["sst_c"]) * 10)) if valid else None,
        "spring": int(r["spring_days"]) if valid else None,
        "storm": int(r["storm_surges"]) if valid else None,
        "valid_days": int(r["valid_days"]),
    }
    row["range_cents"] = (row["high_cents"] - row["low_cents"]) if valid else None
    ROWS[row["key"]] = row
    STATION_ROWS[sid].append(row)
    ORDERED.append(row)

VALID_ROWS = [r for r in ORDERED if r["valid"]]
MISSING_ROWS = [r for r in ORDERED if not r["valid"]]

STATION_STATS = {}
for sid in STATION_ORDER:
    rs = [r for r in STATION_ROWS[sid] if r["valid"]]
    mean_cents = half_up_int(sum(r["range_cents"] for r in rs), len(rs))
    peak = max(r["range_cents"] for r in rs)
    peak_months = sorted(r["month"] for r in rs if r["range_cents"] == peak)
    hi = max(r["high_cents"] for r in rs)
    hi_months = sorted(r["month"] for r in rs if r["high_cents"] == hi)
    warm = max(r["sst_tenths"] for r in rs)
    warm_months = sorted(r["month"] for r in rs if r["sst_tenths"] == warm)
    STATION_STATS[sid] = {
        "mean_cents": mean_cents, "mean": fmt2(mean_cents),
        "peak_cents": peak, "peak": fmt2(peak), "peak_months": peak_months, "peak_month": peak_months[0],
        "high_cents": hi, "high": fmt2(hi), "high_months": hi_months, "high_month": hi_months[0],
        "warm_tenths": warm, "warm": fmt1(warm), "warm_months": warm_months, "warm_month": warm_months[0],
        "spring_total": sum(r["spring"] for r in rs),
        "storm_total": sum(r["storm"] for r in rs),
        "valid_months": len(rs),
        "missing_months": sorted(r["month"] for r in STATION_ROWS[sid] if not r["valid"]),
    }

MONTH_STATS = {}
for m in range(1, 13):
    rs = [r for r in VALID_ROWS if r["month"] == m]
    sum_cents = sum(r["range_cents"] for r in rs)
    bay_cents = half_up_int(sum_cents, len(rs))
    mx = max(r["range_cents"] for r in rs)
    mn = min(r["range_cents"] for r in rs)
    top = sorted([r["station"] for r in rs if r["range_cents"] == mx], key=lambda s: BY_ID[s]["index"])
    min_ids = sorted([r["station"] for r in rs if r["range_cents"] == mn], key=lambda s: BY_ID[s]["index"])
    hi = max(r["high_cents"] for r in rs)
    hi_ids = sorted([r["station"] for r in rs if r["high_cents"] == hi], key=lambda s: BY_ID[s]["index"])
    lo = min(r["low_cents"] for r in rs)
    lo_ids = sorted([r["station"] for r in rs if r["low_cents"] == lo], key=lambda s: BY_ID[s]["index"])
    sst_mean = half_up_int(sum(r["sst_tenths"] for r in rs), len(rs))
    warm = max(r["sst_tenths"] for r in rs)
    warm_ids = sorted([r["station"] for r in rs if r["sst_tenths"] == warm], key=lambda s: BY_ID[s]["index"])
    MONTH_STATS[m] = {
        "n": len(rs), "sum_cents": sum_cents, "bay_cents": bay_cents, "bay": fmt2(bay_cents),
        "max_cents": mx, "max": fmt2(mx), "top": top,
        "min_cents": mn, "min": fmt2(mn), "min_ids": min_ids,
        "high_cents": hi, "high": fmt2(hi), "high_ids": hi_ids,
        "low_cents": lo, "low": fmt2(lo), "low_ids": lo_ids,
        "sst_mean_tenths": sst_mean, "sst_mean": fmt1(sst_mean),
        "warm_tenths": warm, "warm": fmt1(warm), "warm_ids": warm_ids,
    }

BAY_MEAN_CENTS = half_up_int(sum(r["range_cents"] for r in VALID_ROWS), len(VALID_ROWS))
BAY_MEAN = fmt2(BAY_MEAN_CENTS)
BAY_SST_TENTHS = half_up_int(sum(r["sst_tenths"] for r in VALID_ROWS), len(VALID_ROWS))
BAY_SST = fmt1(BAY_SST_TENTHS)
YEAR_MAX_CENTS = max(r["range_cents"] for r in VALID_ROWS)
YEAR_MAX = fmt2(YEAR_MAX_CENTS)
YEAR_MAX_LIST = sorted(
    [r for r in VALID_ROWS if r["range_cents"] == YEAR_MAX_CENTS],
    key=lambda r: (BY_ID[r["station"]]["index"], r["month"]),
)
HIGH_MAX_CENTS = max(r["high_cents"] for r in VALID_ROWS)
HIGH_MAX = fmt2(HIGH_MAX_CENTS)
HIGH_MAX_LIST = sorted(
    [r for r in VALID_ROWS if r["high_cents"] == HIGH_MAX_CENTS],
    key=lambda r: (BY_ID[r["station"]]["index"], r["month"]),
)
LOW_MIN_CENTS = min(r["low_cents"] for r in VALID_ROWS)
LOW_MIN = fmt2(LOW_MIN_CENTS)
LOW_MIN_LIST = sorted(
    [r for r in VALID_ROWS if r["low_cents"] == LOW_MIN_CENTS],
    key=lambda r: (BY_ID[r["station"]]["index"], r["month"]),
)
WARM_MAX_TENTHS = max(r["sst_tenths"] for r in VALID_ROWS)
WARM_MAX = fmt1(WARM_MAX_TENTHS)
WARM_MAX_LIST = sorted(
    [r for r in VALID_ROWS if r["sst_tenths"] == WARM_MAX_TENTHS],
    key=lambda r: (BY_ID[r["station"]]["index"], r["month"]),
)
STORM_TOTAL = sum(r["storm"] for r in VALID_ROWS)

# 派生列：大潮日占比（1 位，半入）与距平（2 位，相对站年均）
for r in VALID_ROWS:
    r["share_tenths"] = half_up_int(r["spring"] * 1000, r["valid_days"])
    r["mean_cents"] = STATION_STATS[r["station"]]["mean_cents"]
    r["anomaly_cents"] = r["range_cents"] - r["mean_cents"]


# ---------- 文案 ----------
def names(ids):
    return " / ".join(BY_ID[i]["name"] for i in ids)


def top_desc(ids):
    return names(ids) + "（并列）" if len(ids) > 1 else names(ids)


def month_label(m):
    return f"{m} 月"


def year_max_phrase():
    parts = [f"{BY_ID[e['station']]['name']} {e['month']} 月" for e in YEAR_MAX_LIST]
    return "与".join(parts) + ("并列" if len(parts) > 1 else "")


def insight(view, month):
    ms = MONTH_STATS[month]
    top = top_desc(ms["top"])
    min_name = names(ms["min_ids"])
    low_name = names(ms["low_ids"])
    warm_desc = top_desc(ms["warm_ids"])
    miss_full = " 盐田站 8 月缺测，湾均按 5 站计。" if month == 8 else ""
    miss_short = " 盐田站 8 月缺测。" if month == 8 else ""
    if view == "ring":
        return (f"{month_label(month)}年轮：湾均潮差 {ms['bay']} m，{top} {ms['max']} m 最高，{min_name} {ms['min']} m 最低；"
                f"全年最大潮差 {YEAR_MAX} m 由{year_max_phrase()}。{miss_full}")
    if view == "line":
        diff = signed2(ms["bay_cents"] - BAY_MEAN_CENTS)
        return (f"{month_label(month)}潮线：湾均 {ms['bay']} m（较全年均值 {BAY_MEAN} m {diff}）；{top} {ms['max']} m 最高，"
                f"{min_name} {ms['min']} m 最低。{miss_full}")
    if view == "calendar":
        return (f"{month_label(month)}潮历：{top} {ms['max']} m 色最深，{min_name} {ms['min']} m 最浅；当月 {ms['n']} 站有效，"
                f"湾均 {ms['bay']} m。{miss_short}")
    if view == "range":
        return (f"{month_label(month)}潮位带：{names(ms['high_ids'])} {ms['high']} m 最高，{low_name} {ms['low']} m 最低；"
                f"最大潮差 {top} {ms['max']} m。{miss_short}")
    return (f"{month_label(month)}温潮：湾均水温 {ms['sst_mean']} ℃、湾均潮差 {ms['bay']} m；{warm_desc} {ms['warm']} ℃ 最暖，"
            f"{top} {ms['max']} m 潮差最大。{miss_full}")


def state_of(view="ring", month=9, station=""):
    return {"view": view, "month": month, "station": station}


def chart_title(state):
    return f"{VIEW_LABEL[state['view']]} · {month_label(state['month'])}"


def live_text(state):
    t = f"当前：{VIEW_LABEL[state['view']]} · {month_label(state['month'])}"
    if state.get("station"):
        t += " · 已选" + BY_ID[state["station"]]["name"]
    return t


def chart_desc(state):
    extra = (" 已选" + BY_ID[state["station"]]["name"] + "。") if state.get("station") else ""
    return (f"{VIEW_LABEL[state['view']]}视图 · {month_label(state['month'])}：{insight(state['view'], state['month'])}{extra}"
            " 键盘：方向键切月，1–5 切视图，空格播放或暂停，Esc 取消选中。")


def tooltip(key):
    r = ROWS[key]
    assert r["valid"], "缺测标记不应有 tooltip"
    return "\n".join([
        f"{BY_ID[r['station']]['name']} · {r['month']} 月",
        f"月最大潮差 {fmt2(r['range_cents'])} m（{signed2(r['anomaly_cents'])}）",
        f"最高潮位 {fmt2(r['high_cents'])} m · 最低潮位 {fmt2(r['low_cents'])} m",
        f"海水均温 {fmt1(r['sst_tenths'])} ℃ · 大潮 {r['spring']} 天",
        f"风暴潮 {r['storm']} 次 · 有效观测 {r['valid_days']} 天",
    ])


def kpis():
    ymax = " / ".join(f"{BY_ID[e['station']]['short']} {e['month']} 月" for e in YEAR_MAX_LIST) + ("（并列）" if len(YEAR_MAX_LIST) > 1 else "")
    warm = " / ".join(f"{BY_ID[e['station']]['short']} {e['month']} 月" for e in WARM_MAX_LIST) + ("（并列）" if len(WARM_MAX_LIST) > 1 else "")

    def one(lst):
        return " / ".join(f"{BY_ID[e['station']]['short']} {e['month']} 月" for e in lst)

    return [
        {"key": "bay-mean", "label": "湾年均潮差", "value": BAY_MEAN, "unit": "m", "sub": f"{len(VALID_ROWS)} 个有效站月"},
        {"key": "year-max", "label": "年最大潮差", "value": YEAR_MAX, "unit": "m", "sub": ymax},
        {"key": "high", "label": "最高潮位", "value": HIGH_MAX, "unit": "m", "sub": one(HIGH_MAX_LIST)},
        {"key": "low", "label": "最低潮位", "value": LOW_MIN, "unit": "m", "sub": one(LOW_MIN_LIST)},
        {"key": "warm", "label": "最暖站月", "value": WARM_MAX, "unit": "℃", "sub": warm},
        {"key": "storm", "label": "风暴潮次数", "value": str(STORM_TOTAL), "unit": "次", "sub": f"6 站合计 · 缺测 {len(MISSING_ROWS)} 站月"},
    ]


def station_detail(state):
    sid = state.get("station") or STATION_ORDER[0]
    st, ss = BY_ID[sid], STATION_STATS[sid]
    cov = f"有效观测 {ss['valid_months']} 个月 · " + ("、".join(f"{m} 月缺测" for m in ss["missing_months"]) if ss["missing_months"] else "无缺测")
    return {
        "station": sid, "chip": "已选中" if state.get("station") else "年均领跑",
        "name": st["name"], "code": sid.upper(), "site": f"{st['site']} · {st['kind']} · {st['substrate']}", "note": st["note"],
        "metrics": [
            {"label": "年均潮差", "value": ss["mean"], "unit": "m", "sub": ""},
            {"label": "年最大潮差", "value": ss["peak"], "unit": "m", "sub": f"{ss['peak_month']} 月"},
            {"label": "最高潮位", "value": ss["high"], "unit": "m", "sub": f"{ss['high_month']} 月"},
            {"label": "最暖站月", "value": ss["warm"], "unit": "℃", "sub": f"{ss['warm_month']} 月"},
            {"label": "大潮天合计", "value": str(ss["spring_total"]), "unit": "天", "sub": ""},
            {"label": "风暴潮合计", "value": str(ss["storm_total"]), "unit": "次", "sub": ""},
        ],
        "coverage": cov,
    }


# ---------- CSV / 数据表 ----------
CSV_HEADERS = ["站点", "站点代码", "月份", "最高潮位(米)", "最低潮位(米)", "月最大潮差(米)", "海水均温(℃)",
               "大潮天数", "风暴潮次数", "有效观测天", "大潮日占比(%)", "潮差距平(米)"]


def csv_row(row):
    if not row["valid"]:
        return [BY_ID[row["station"]]["name"], row["station"], str(row["month"]), "", "", "", "", "", "", "0", "", ""]
    return [
        BY_ID[row["station"]]["name"], row["station"], str(row["month"]),
        fmt2(row["high_cents"]), fmt2(row["low_cents"]), fmt2(row["range_cents"]),
        fmt1(row["sst_tenths"]), str(row["spring"]), str(row["storm"]), str(row["valid_days"]),
        fmt1(row["share_tenths"]), signed2(row["anomaly_cents"]),
    ]


def ordered_rows():
    out = []
    for m in range(1, 13):
        for sid in STATION_ORDER:
            out.append(ROWS[f"{sid}-m{m}"])
    return out


def csv_rows():
    return [csv_row(r) for r in ordered_rows()]


def csv_text():
    def q(s):
        return '"' + str(s).replace('"', '""') + '"'
    lines = [",".join(q(h) for h in CSV_HEADERS)]
    lines += [",".join(q(c) for c in csv_row(r)) for r in ordered_rows()]
    return "\ufeff" + "\r\n".join(lines) + "\r\n"


def table_rows():
    return [[("—" if c == "" else c) for c in csv_row(r)] for r in ordered_rows()]


# ---------- 坐标与几何 ----------
def layout(W, H, compact):
    pad = GEO["pad"]["compact" if compact else "desktop"]
    x0, y0 = pad["l"], pad["t"]
    x1, y1 = W - pad["r"], H - pad["b"]
    return {"W": W, "H": H, "compact": compact, "x0": x0, "y0": y0, "x1": x1, "y1": y1, "pw": x1 - x0, "ph": y1 - y0}


def dims(W, compact, H=None):
    return {"W": W, "H": H or GEO["heights"]["compact" if compact else "desktop"], "compact": compact}


def month_x(L, m):
    return L["x0"] + (m - 1) * L["pw"] / 11


def cell_x(L, m):
    return L["x0"] + (m - 0.5) * L["pw"] / 12


def line_y(L, v):
    return L["y0"] + (GEO["line"]["vmax"] - v) / (GEO["line"]["vmax"] - GEO["line"]["vmin"]) * L["ph"]


def range_y(L, v):
    return L["y0"] + (GEO["range"]["vmax"] - v) / (GEO["range"]["vmax"] - GEO["range"]["vmin"]) * L["ph"]


def scatter_x(L, v):
    return L["x0"] + (v - GEO["scatter"]["xmin"]) / (GEO["scatter"]["xmax"] - GEO["scatter"]["xmin"]) * L["pw"]


def scatter_y(L, v):
    return L["y0"] + (GEO["scatter"]["ymax"] - v) / (GEO["scatter"]["ymax"] - GEO["scatter"]["ymin"]) * L["ph"]


def month_angle(m):
    return -90 + (m - 1) * 30


def ring_layout(W, H):
    ro = min(W, H) * GEO["ring"]["ro"]
    return {"ro": ro, "cx": W / 2, "cy": H / 2, "labelR": ro + max(12, ro * 0.085)}


def opacity_for(view, row, state):
    if not row["valid"]:
        return 0.0
    focus = row["month"] == state["month"]
    sel = state.get("station") or ""
    if view == "scatter":
        if sel:
            if row["station"] == sel:
                return 1.0 if focus else 0.55
            return 0.10
        return 1.0 if focus else 0.22
    if sel:
        if row["station"] == sel:
            return 1.0 if focus else 0.72
        return 0.16
    return 1.0 if focus else 0.55


def fill_opacity_for(view, row):
    if not row["valid"]:
        return 0.0
    if view != "calendar":
        return 1.0
    t = max(0.0, min(1.0, (row["range_cents"] / 100 - GEO["cal"]["heatMin"]) / (GEO["cal"]["heatMax"] - GEO["cal"]["heatMin"])))
    return round(GEO["cal"]["alpha0"] + GEO["cal"]["alphaK"] * t, 3)


def geometry(view, month, station, W, compact, H=None):
    """返回目标帧的期望值（视图切换收束后 / 月份切换收束后）。"""
    d = dims(W, compact, H)
    L = layout(d["W"], d["H"], compact)
    state = state_of(view, month, station or "")
    ring = ring_layout(d["W"], d["H"])
    cellW, cellH = L["pw"] / 12, L["ph"] / 6
    gap = GEO["cal"]["gapC" if compact else "gap"]
    rBase = GEO["line"]["rBaseC" if compact else "rBase"]
    rFocus = GEO["line"]["rFocusC" if compact else "rFocus"]
    rw = GEO["range"]["wC" if compact else "w"]
    rdx = GEO["range"]["dxC" if compact else "dx"]
    sScale = GEO["scatter"]["rC"] if compact else 1.0
    marks = {}
    for row in ORDERED:
        k = BY_ID[row["station"]]["index"]
        val = row["range_cents"] / 100 if row["valid"] else STATION_STATS[row["station"]]["mean_cents"] / 100
        if view == "ring":
            r0 = (GEO["ring"]["r0"] + GEO["ring"]["dr"] * k) * ring["ro"]
            ln = ring["ro"] * (GEO["ring"]["lenBase"] + GEO["ring"]["lenK"] * val / GEO["ring"]["vmax"])
            mid = r0 + ln / 2
            ang = month_angle(row["month"]) * math.pi / 180
            h = max(5.0, ring["ro"] * 0.042)
            g = {"cx": ring["cx"] + mid * math.cos(ang), "cy": ring["cy"] + mid * math.sin(ang),
                 "w": ln, "h": h, "r": h / 2, "rot": month_angle(row["month"])}
        elif view == "line":
            rad = rFocus if row["month"] == month else rBase
            g = {"cx": month_x(L, row["month"]), "cy": line_y(L, val), "w": rad * 2, "h": rad * 2, "r": rad, "rot": 0.0}
        elif view == "calendar":
            w = cellW - gap
            hh = cellH - gap
            g = {"cx": cell_x(L, row["month"]), "cy": L["y0"] + (k + 0.5) * cellH, "w": w, "h": hh,
                 "r": min(6.0, w * 0.18, hh * 0.18), "rot": 0.0}
        elif view == "range":
            hc = row["high_cents"] / 100 if row["valid"] else STATION_STATS[row["station"]]["mean_cents"] / 100
            lc = row["low_cents"] / 100 if row["valid"] else STATION_STATS[row["station"]]["mean_cents"] / 100
            yhi, ylo = range_y(L, hc), range_y(L, lc)
            g = {"cx": cell_x(L, row["month"]) + (k - 2.5) * rdx, "cy": (yhi + ylo) / 2,
                 "w": rw, "h": max(1.0, abs(ylo - yhi)), "r": rw / 2, "rot": 0.0}
        else:
            mx = row["sst_tenths"] / 10 if row["valid"] else BAY_SST_TENTHS / 10
            my = row["range_cents"] / 100 if row["valid"] else STATION_STATS[row["station"]]["mean_cents"] / 100
            days = row["spring"] if row["valid"] else GEO["scatter"]["rDays0"]
            rr = (GEO["scatter"]["rBase"] + (days - GEO["scatter"]["rDays0"]) * GEO["scatter"]["rStep"]) * sScale
            g = {"cx": scatter_x(L, mx), "cy": scatter_y(L, my), "w": rr * 2, "h": rr * 2, "r": rr, "rot": 0.0}
        g["opacity"] = opacity_for(view, row, state)
        g["fill_opacity"] = fill_opacity_for(view, row)
        g["visible"] = bool(row["valid"] and g["opacity"] > 0.01)
        g["selected"] = bool(row["valid"] and station == row["station"])
        g["missing"] = not row["valid"]
        g["fill"] = BY_ID[row["station"]]["color"]
        marks[row["key"]] = g
    lines = {}
    for sid in STATION_ORDER:
        rs = [r for r in STATION_ROWS[sid] if r["valid"]]
        segs, pts = [], []
        for r in STATION_ROWS[sid]:
            if not r["valid"]:
                if pts:
                    segs.append(pts)
                    pts = []
                continue
            p = (month_x(L, r["month"]), line_y(L, r["range_cents"] / 100))
            pts.append(p)
        if pts:
            segs.append(pts)
        lines[sid] = {
            "points": sum(len(s) for s in segs), "segments": segs,
            "width": 3.2 if station == sid else 1.9,
            "opacity": (1.0 if station == sid else 0.26) if station else 0.92,
            "selected": station == sid,
        }
    static_op = {v: (1.0 if v == view else 0.0) for v in VIEWS}
    band = {
        "cx": month_x(L, month) if view == "line" else cell_x(L, month),
        "w": L["pw"] / 12,
        "opacity": 1.0 if view in ("line", "calendar", "range") else 0.0,
    }
    ghost = {
        "opacity": 1.0 if view == "calendar" else 0.0,
        "rect": (L["x0"] + 7 * cellW + gap / 2, L["y0"] + 3 * cellH + gap / 2, cellW - gap, cellH - gap),
    }
    return {
        "W": d["W"], "H": d["H"], "compact": compact, "L": L, "view": view,
        "marks": marks, "lines": lines,
        "static_op": static_op,
        "line_layer": 1.0 if view == "line" else 0.0,
        "band": band,
        "wedge": {"angle": month_angle(month), "opacity": 1.0 if view == "ring" else 0.0},
        "ghost": ghost,
        "label_layer": 1.0 if (view == "calendar" and cellW >= GEO["cal"]["textMinCell"]) else 0.0,
    }


# ---------- 静态层文本 ----------
def static_texts(view):
    if view == "ring":
        return [f"{m}月" for m in range(1, 13)] + ["环长标尺", "2 m", "4 m", "注：盐田站 8 月缺测"]
    if view == "line":
        return [f"{v:.1f}" for v in [2.5, 3.0, 3.5, 4.0, 4.5, 5.0]] + [f"{m}月" for m in range(1, 13)] + ["月最大潮差（m）", "注：盐田站 8 月缺测（折线断开）"]
    if view == "calendar":
        return ["外海", "北岬", "灯塔", "盐田", "白鹭渡", "内湾"] + [f"{m}月" for m in range(1, 13)] + ["色深与数字 = 月最大潮差（m）· 注：盐田站 8 月缺测"]
    if view == "range":
        return [str(i) for i in range(7)] + [f"{m}月" for m in range(1, 13)] + ["潮位（m，站基面）", "注：盐田站 8 月缺测"]
    return ([f"{v:.1f}" for v in [2.5, 3.0, 3.5, 4.0, 4.5, 5.0]] + ["10", "15", "20", "25", "30"]
            + ["月最大潮差（m）", "海水月均温（℃）", "湾年均水温 18.8 ℃", "湾年均潮差 3.61 m",
               "冷而潮大", "暖而潮大", "冷而潮小", "暖而潮小", "注：盐田站 8 月缺测"])


# ---------- 关键边界（测试与证据摘要共用） ----------
def boundaries():
    return {
        "bay_mean": BAY_MEAN, "bay_sst": BAY_SST,
        "station_means": {sid: STATION_STATS[sid]["mean"] for sid in STATION_ORDER},
        "year_max": (YEAR_MAX, [(e["station"], e["month"]) for e in YEAR_MAX_LIST]),
        "high_max": (HIGH_MAX, [(e["station"], e["month"]) for e in HIGH_MAX_LIST]),
        "low_min": (LOW_MIN, [(e["station"], e["month"]) for e in LOW_MIN_LIST]),
        "warm_max": (WARM_MAX, [(e["station"], e["month"]) for e in WARM_MAX_LIST]),
        "storm_total": STORM_TOTAL,
        "missing": [(e["station"], e["month"]) for e in MISSING_ROWS],
        "may_2026": {"bay": MONTH_STATS[5]["bay"], "top": MONTH_STATS[5]["top"], "max": MONTH_STATS[5]["max"]},
        "mar_2026": {"bay": MONTH_STATS[3]["bay"], "sum_cents": MONTH_STATS[3]["sum_cents"], "n": MONTH_STATS[3]["n"]},
        "aug_2026": {"bay": MONTH_STATS[8]["bay"], "n": MONTH_STATS[8]["n"], "sst_mean": MONTH_STATS[8]["sst_mean"]},
        "s3_mean": STATION_STATS["s3"]["mean"], "s2_mean": STATION_STATS["s2"]["mean"], "s1_mean": STATION_STATS["s1"]["mean"],
        "s3_peak": (STATION_STATS["s3"]["peak"], STATION_STATS["s3"]["peak_months"]),
        "s6_jun_anomaly": ROWS["s6-m6"]["anomaly_cents"],
    }
