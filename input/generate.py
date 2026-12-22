#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""鹭湾海洋观测站 · 2026 年潮汐观测数据生成器（唯一数据源）。

用法（包根）：
    python input/generate.py          # 由下方原始记录重写 input/data/*
    python input/generate.py --check  # 重算并与磁盘逐字节比对（不写盘）

字段只有原始观测值：station_id, month, high_tide_m, low_tide_m, sst_c,
spring_days, storm_surges, valid_days。月最大潮差、站年均、距平、湾均、
大潮日占比等派生值一律由参考成品 / 验收 oracle 实时计算，不写进数据文件。

数据全部虚构合成：6 个虚构站点 × 2026 年 12 个月 = 72 个站月，其中
盐田站 8 月因风暴潮损毁栈桥整月缺测（valid_days=0，其余原始字段留空）。
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "input" / "data"

STATIONS = [
    {"id": "s1", "name": "外海站", "short": "外海", "site": "湾口 3 号浮标", "kind": "外海浮标",
     "substrate": "沙砾", "color": "#0B6E75", "note": "直面外海涌浪，全年潮差最大、风暴潮最频。"},
    {"id": "s2", "name": "北岬站", "short": "北岬", "site": "北岬灯塔东 200 m", "kind": "岸基验潮井",
     "substrate": "基岩", "color": "#355C8A", "note": "北岬迎浪面，9 月风暴潮把潮位推到全年最高。"},
    {"id": "s3", "name": "灯塔站", "short": "灯塔", "site": "灯塔码头", "kind": "岸基验潮井",
     "substrate": "礁石", "color": "#8E5A2B", "note": "湾口东南侧，5 月与 10 月潮差并列站内峰值。"},
    {"id": "s4", "name": "盐田站", "short": "盐田", "site": "盐田栈桥", "kind": "岸基验潮井",
     "substrate": "粉砂", "color": "#B58A2B", "note": "盐田浅滩，8 月 12 日风暴潮损毁栈桥，8 月整月缺测。"},
    {"id": "s5", "name": "白鹭渡站", "short": "白鹭渡", "site": "白鹭渡口", "kind": "岸基验潮井",
     "substrate": "淤泥", "color": "#5E7F3C", "note": "湾中段渡口，潮差居中，全年 12 个月有效。"},
    {"id": "s6", "name": "内湾站", "short": "内湾", "site": "内湾红树林外缘", "kind": "岸基验潮井",
     "substrate": "淤泥", "color": "#7C4A6E", "note": "受湾口遮蔽，潮差最小，4 月出现全年最低潮位。"},
]

# 月份天数（2026 非闰年）
MONTH_DAYS = {1: 31, 2: 28, 3: 31, 4: 30, 5: 31, 6: 30, 7: 31, 8: 31, 9: 30, 10: 31, 11: 30, 12: 31}

# 原始观测记录：字段与输出 CSV 一致（不含任何派生值）。
# 缺测行：station_id=s4, month=8，high/low/sst/spring/storm 留空，valid_days=0。
RAW = [
    # station, month, high_tide_m, low_tide_m, sst_c, spring_days, storm_surges, valid_days
    # ---- 外海站 s1（湾口浮标，全年有效） ----
    ("s1", 1, "5.20", "0.34", "12.4", 7, 1, 31),
    ("s1", 2, "4.48", "0.46", "11.8", 6, 0, 28),
    ("s1", 3, "4.24", "0.52", "12.6", 7, 0, 31),
    ("s1", 4, "4.28", "0.44", "15.2", 6, 0, 30),
    ("s1", 5, "4.28", "0.62", "19.4", 7, 0, 31),
    ("s1", 6, "4.40", "0.50", "23.1", 6, 0, 30),
    ("s1", 7, "4.44", "0.42", "26.6", 7, 1, 31),
    ("s1", 8, "4.98", "0.58", "29.4", 8, 2, 31),
    ("s1", 9, "5.32", "0.70", "26.8", 8, 1, 30),
    ("s1", 10, "4.40", "0.64", "22.4", 7, 0, 31),
    ("s1", 11, "4.48", "0.56", "17.6", 6, 0, 30),
    ("s1", 12, "4.58", "0.48", "13.8", 7, 1, 31),
    # ---- 北岬站 s2（岸基验潮井，全年有效） ----
    ("s2", 1, "4.94", "0.62", "11.2", 7, 1, 31),
    ("s2", 2, "4.44", "0.54", "10.8", 6, 0, 28),
    ("s2", 3, "4.40", "0.50", "11.6", 7, 0, 31),
    ("s2", 4, "4.14", "0.44", "14.4", 6, 0, 30),
    ("s2", 5, "3.94", "0.36", "18.6", 7, 0, 31),
    ("s2", 6, "4.56", "0.52", "22.4", 7, 0, 30),
    ("s2", 7, "4.58", "0.48", "25.8", 8, 0, 31),
    ("s2", 8, "4.65", "0.60", "29.1", 8, 1, 31),
    ("s2", 9, "5.36", "0.50", "26.2", 7, 2, 30),
    ("s2", 10, "4.94", "0.66", "21.8", 7, 1, 31),
    ("s2", 11, "4.70", "0.58", "16.8", 7, 0, 30),
    ("s2", 12, "4.42", "0.52", "12.6", 6, 0, 31),
    # ---- 灯塔站 s3（岸基验潮井，全年有效） ----
    ("s3", 1, "4.12", "0.56", "11.8", 7, 0, 31),
    ("s3", 2, "3.96", "0.48", "11.2", 6, 0, 28),
    ("s3", 3, "4.04", "0.44", "12.0", 7, 0, 31),
    ("s3", 4, "4.16", "0.52", "14.8", 7, 0, 30),
    ("s3", 5, "4.48", "0.60", "19.0", 8, 0, 31),
    ("s3", 6, "3.92", "0.42", "22.8", 7, 0, 30),
    ("s3", 7, "3.90", "0.46", "26.2", 7, 0, 31),
    ("s3", 8, "4.10", "0.50", "29.4", 7, 1, 31),
    ("s3", 9, "4.24", "0.54", "26.4", 7, 0, 30),
    ("s3", 10, "4.40", "0.52", "22.0", 8, 1, 31),
    ("s3", 11, "4.20", "0.48", "17.2", 7, 0, 30),
    ("s3", 12, "4.18", "0.44", "13.2", 7, 0, 31),
    # ---- 盐田站 s4（8 月缺测） ----
    ("s4", 1, "3.92", "0.52", "12.0", 6, 0, 31),
    ("s4", 2, "3.72", "0.40", "11.4", 6, 0, 28),
    ("s4", 3, "3.90", "0.46", "12.2", 7, 0, 31),
    ("s4", 4, "3.94", "0.44", "15.0", 6, 0, 30),
    ("s4", 5, "4.32", "0.44", "19.2", 8, 0, 31),
    ("s4", 6, "3.74", "0.38", "23.0", 6, 0, 30),
    ("s4", 7, "3.94", "0.42", "26.4", 7, 0, 31),
    ("s4", 8, "", "", "", "", "", 0),
    ("s4", 9, "4.20", "0.46", "26.6", 8, 1, 30),
    ("s4", 10, "4.12", "0.50", "22.2", 7, 0, 31),
    ("s4", 11, "4.06", "0.48", "17.4", 6, 0, 30),
    ("s4", 12, "3.92", "0.42", "13.4", 7, 0, 31),
    # ---- 白鹭渡站 s5（全年有效） ----
    ("s5", 1, "3.76", "0.44", "12.2", 6, 0, 31),
    ("s5", 2, "3.62", "0.38", "11.6", 6, 0, 28),
    ("s5", 3, "3.64", "0.34", "12.4", 7, 0, 31),
    ("s5", 4, "3.60", "0.36", "14.8", 6, 0, 30),
    ("s5", 5, "3.92", "0.48", "19.0", 7, 0, 31),
    ("s5", 6, "4.06", "0.50", "22.8", 7, 0, 30),
    ("s5", 7, "4.06", "0.46", "26.2", 7, 0, 31),
    ("s5", 8, "4.18", "0.54", "29.0", 8, 0, 31),
    ("s5", 9, "4.10", "0.52", "26.4", 7, 1, 30),
    ("s5", 10, "3.94", "0.46", "22.0", 7, 0, 31),
    ("s5", 11, "3.78", "0.38", "17.2", 6, 0, 30),
    ("s5", 12, "3.72", "0.40", "13.2", 6, 0, 31),
    # ---- 内湾站 s6（全年有效） ----
    ("s6", 1, "3.18", "0.38", "12.6", 6, 0, 31),
    ("s6", 2, "3.06", "0.34", "12.0", 6, 0, 28),
    ("s6", 3, "2.91", "0.32", "12.8", 6, 0, 31),
    ("s6", 4, "3.22", "0.12", "15.4", 7, 0, 30),
    ("s6", 5, "3.44", "0.28", "19.6", 7, 0, 31),
    ("s6", 6, "3.26", "0.36", "23.4", 6, 0, 30),
    ("s6", 7, "3.38", "0.40", "26.8", 7, 0, 31),
    ("s6", 8, "3.46", "0.44", "28.6", 7, 0, 31),
    ("s6", 9, "3.32", "0.38", "27.0", 7, 0, 30),
    ("s6", 10, "3.24", "0.36", "22.6", 6, 0, 31),
    ("s6", 11, "3.20", "0.34", "17.8", 6, 0, 30),
    ("s6", 12, "3.16", "0.32", "13.8", 6, 0, 31),
]

META = {
    "slug": "egret-bay-tide-2026",
    "year": 2026,
    "title": "一湾潮水",
    "subtitle": "2026 鹭湾潮汐年鉴",
    "institution": "鹭湾海洋观测站",
    "institution_en": "EGRET BAY MARINE OBSERVATORY",
    "datum": "站基面（理论最低潮面）",
    "units": {"tide": "m", "sst": "℃"},
    "stations": 6,
    "records": 72,
    "valid_records": 71,
    "months": [{"month": m, "label": f"{m} 月", "days": MONTH_DAYS[m]} for m in range(1, 13)],
    "missing": [{"station": "s4", "month": 8, "reason": "8 月 12 日风暴潮损毁盐田栈桥，整月停测"}],
    "note": "全部站点、站名、观测值与事件均为虚构合成，不对应任何真实海域、机构或事件。",
}

CSV_HEADER = ["station_id", "month", "high_tide_m", "low_tide_m", "sst_c",
              "spring_days", "storm_surges", "valid_days"]


def render_csv() -> bytes:
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(CSV_HEADER)
    for row in RAW:
        w.writerow([str(x) for x in row])
    return buf.getvalue().encode("utf-8")


def render_json(obj) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


DATA_JS_HEADER = (
    "// 由 input/generate.py 生成；请勿手改。\n"
    "// 原始字段：station_id / month / high_tide_m / low_tide_m / sst_c / spring_days / storm_surges / valid_days；\n"
    "// 月最大潮差、站年均、距平、湾均、大潮日占比等派生值由 reference/engine.js 按 brief.md §4 实时推导。\n"
)


def data_payload() -> dict:
    rows = []
    for sid, month, high, low, sst, spring, storm, valid in RAW:
        rows.append({
            "station_id": sid,
            "month": int(month),
            "high_tide_m": float(high) if high != "" else None,
            "low_tide_m": float(low) if low != "" else None,
            "sst_c": float(sst) if sst != "" else None,
            "spring_days": int(spring) if spring != "" else None,
            "storm_surges": int(storm) if storm != "" else None,
            "valid_days": int(valid),
        })
    return {"meta": META, "stations": STATIONS, "rows": rows}


def targets() -> list[tuple[Path, bytes]]:
    return [
        (DATA / "tide-2026.csv", render_csv()),
        (DATA / "stations.json", render_json(STATIONS)),
        (DATA / "meta.json", render_json(META)),
        (ROOT / "reference" / "data.js",
         (DATA_JS_HEADER + "window.TIDE_DATA = " + json.dumps(data_payload(), ensure_ascii=False, indent=2) + ";\n").encode("utf-8")),
    ]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    files = targets()
    bad = []
    for path, data in files:
        if args.check:
            if not path.is_file() or path.read_bytes() != data:
                bad.append(path.name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    if args.check:
        if bad:
            print("[fail] 与生成器不一致：" + "、".join(bad))
            return 1
        print(f"[ok] 数据与生成器一致（{len(files)} 个文件：tide-2026.csv / stations.json / meta.json / reference/data.js）")
        return 0
    for path, data in files:
        print(f"[ok] 已写入 {path.relative_to(ROOT).as_posix()}（{len(data)} bytes）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
