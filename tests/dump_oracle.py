#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""打印独立 oracle 的复算结果（evidence/oracle.txt 的来源）。

用法（包根）：python tests/dump_oracle.py [--out evidence/oracle.txt]
只读 input/data/ 的原始 CSV / JSON；不读取 reference/ 与 evidence/。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import oracle as O  # noqa: E402


def build() -> str:
    L = []
    add = L.append
    add("# 一湾潮水 · 2026 鹭湾潮汐年鉴 — 独立 oracle 复算")
    add("# 只读 input/data/{tide-2026.csv,stations.json,meta.json}；Python + Decimal 半入；不引用 reference/。")
    add("")
    add(f"数据规模：{len(O.ORDERED)} 条站月；有效 {len(O.VALID_ROWS)}；缺测 {len(O.MISSING_ROWS)}（" +
        "、".join(f"{O.BY_ID[e['station']]['name']} {e['month']} 月" for e in O.MISSING_ROWS) + "）")
    add(f"湾年均潮差：{O.BAY_MEAN} m（{sum(r['range_cents'] for r in O.VALID_ROWS)} 分 / {len(O.VALID_ROWS)}，半入 2 位）")
    add(f"湾年均水温：{O.BAY_SST} ℃（{sum(r['sst_tenths'] for r in O.VALID_ROWS)} 十分位 / {len(O.VALID_ROWS)}，半入 1 位）")
    add("")
    add("## 站年均潮差（有效月份；半入 2 位）")
    add("站 | 有效月 | 潮差合计(分) | 均值原值 | 年均 | 站内峰值 | 峰值月(并列) | 最高潮位 | 最暖站月 | 大潮合计 | 风暴潮合计")
    add("--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---")
    for sid in O.STATION_ORDER:
        ss = O.STATION_STATS[sid]
        rs = [r for r in O.STATION_ROWS[sid] if r["valid"]]
        raw = sum(r["range_cents"] for r in rs) / (100 * len(rs))
        add(f"{O.BY_ID[sid]['name']} {sid} | {ss['valid_months']} | {sum(r['range_cents'] for r in rs)} | {raw:.6f} | {ss['mean']} | {ss['peak']} | {ss['peak_month']} {ss['peak_months']} | {ss['high']} ({ss['high_month']} 月) | {ss['warm']} ({ss['warm_month']} 月) | {ss['spring_total']} | {ss['storm_total']}")
    add("")
    add("## 月表（有效站；湾均 / 最高 / 最低 / 水温 / 最暖；半入）")
    add("月 | n | 湾均 | 月最大 | 最高站(并列) | 月最小 | 最低站 | 最高潮位(站) | 最低潮位(站) | 湾均水温 | 最暖(并列)")
    add("--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---")
    for m in range(1, 13):
        ms = O.MONTH_STATS[m]
        add(f"{m} | {ms['n']} | {ms['bay']} | {ms['max']} | {' / '.join(ms['top'])} | {ms['min']} | {' / '.join(ms['min_ids'])} | "
            f"{ms['high']} ({'/'.join(ms['high_ids'])}) | {ms['low']} ({'/'.join(ms['low_ids'])}) | {ms['sst_mean']} | {' / '.join(ms['warm_ids'])}")
    add("")
    add("## 并列 / 极值 / 缺测（验收边界）")
    add(f"- 年最大潮差：{O.YEAR_MAX} m，并列 " + " / ".join(f"{O.BY_ID[e['station']]['name']} {e['month']} 月" for e in O.YEAR_MAX_LIST))
    add(f"- 最高潮位：{O.HIGH_MAX} m（" + " / ".join(f"{O.BY_ID[e['station']]['name']} {e['month']} 月" for e in O.HIGH_MAX_LIST) + "）")
    add(f"- 最低潮位：{O.LOW_MIN} m（" + " / ".join(f"{O.BY_ID[e['station']]['name']} {e['month']} 月" for e in O.LOW_MIN_LIST) + "）")
    add(f"- 最暖站月：{O.WARM_MAX} ℃，并列 " + " / ".join(f"{O.BY_ID[e['station']]['name']} {e['month']} 月" for e in O.WARM_MAX_LIST))
    add(f"- 5 月月最大潮差：{O.MONTH_STATS[5]['max']} m，并列 " + " / ".join(O.MONTH_STATS[5]["top"]))
    add(f"- 站内峰值并列：灯塔站 {O.STATION_STATS['s3']['peak']} m（" + "、".join(f"{m} 月" for m in O.STATION_STATS["s3"]["peak_months"]) + "）→ 取 5 月")
    add(f"- 风暴潮合计：{O.STORM_TOTAL} 次（" + " / ".join(f"{O.BY_ID[s]['short']} {O.STATION_STATS[s]['storm_total']}" for s in O.STATION_ORDER) + "）")
    add(f"- 缺测：盐田站 8 月（valid_days=0）；8 月湾均按 5 站 = {O.MONTH_STATS[8]['bay']} m；不参与最暖比较")
    add(f"- 半入边界：灯塔年均 43.74/12 = 3.645 → 3.65；北岬 48.75/12 = 4.0625 → 4.06；3 月湾均 20.55/6 = 3.425 → 3.43；5 月 21.60/6 = 3.60；湾年均 256.08/71 → 3.61")
    add(f"- 零距平：内湾站 6 月 2.90 − 2.90 = 0.00；距平样例：外海 1 月 +0.79、北岬 9 月 +0.80、灯塔 5 月 +0.23、盐田 9 月 +0.21")
    add("- 大潮日占比样例：7/31=22.6、8/30=26.7、6/28=21.4、8/31=25.8、6/30=20.0、7/30=23.3")
    m = O.MONTH_STATS[8]
    add(f"- 8 月：n={m['n']}，湾均 {m['bay']} m，最高 {'/'.join(m['top'])} {m['max']} m，最低 {'/'.join(m['min_ids'])} {m['min']} m，最暖 {'/'.join(m['warm_ids'])} {m['warm']} ℃，湾均水温 {m['sst_mean']} ℃")
    add("")
    add("## KPI 六卡（oracle 文本）")
    for k in O.kpis():
        add(f"- {k['key']}: {k['label']} {k['value']} {k['unit']} {k['sub']}")
    add("")
    add("## 导出 CSV（前 3 行 + 缺测行 + 末行）")
    lines = O.csv_text().split("\r\n")
    for i in [0, 1, 2, 3, 46, 72]:
        add(f"  L{i + 1}: {lines[i]}")
    add("")
    add("## 看点与描述样例")
    for view in O.VIEWS:
        add(f"- [{view} · 9 月] {O.insight(view, 9)}")
    for view in O.VIEWS:
        add(f"- [{view} · 8 月] {O.insight(view, 8)}")
    add(f"- tooltip s2-m9: {O.tooltip('s2-m9').replace(chr(10), ' | ')}")
    add(f"- tooltip s6-m6: {O.tooltip('s6-m6').replace(chr(10), ' | ')}")
    add("")
    add("## 几何常量（与 input/design/tokens.json 一致）")
    add(f"- 画布：W=chart-wrap 宽；H=420（W≥700）/380（W<700）；紧凑触发 W<700；桌面内边距 52/22/30/40，紧凑 38/14/26/34")
    add(f"- 五视图：ring={O.GEO['ring']}")
    add(f"- line={O.GEO['line']}")
    add(f"- calendar={O.GEO['cal']}")
    add(f"- range={O.GEO['range']}")
    add(f"- scatter={O.GEO['scatter']}")
    add("- 标记 72 个（含缺测 s4-m8）；可见 71；动效 600/480/260/280ms（easeOutCubic）；播放 1600/800/3200ms/月；减少动态 1600ms 固定、0ms 过渡")
    add("")
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    text = build()
    if args.out:
        (ROOT / args.out).write_text(text, encoding="utf-8")
        print(f"[ok] 已写入 {args.out}（{len(text)} chars）")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
