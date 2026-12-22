# 输入素材 · 一湾潮水 · 2026 鹭湾潮汐年鉴

本目录是发给做题者的全部素材；`../brief.md` 是原始需求（R1–R3）与 §4 契约。

## 目录

| 路径 | 内容 |
| --- | --- |
| `data/tide-2026.csv` | 6 站 × 12 月 = 72 行原始观测（含 1 行缺测）；8 个原始字段 |
| `data/stations.json` | 6 个站点：id、全名、简称、位置、类型、底质、固定色、手记 |
| `data/meta.json` | 年份、标题、站数、记录数、有效数、各月天数、缺测说明、虚构声明 |
| `data/README.md` | 数据字典、派生口径、舍入、并列、缺测与已知边界事实 |
| `design/tokens.json` | 色板、六站色、字体、布局、断点、动效时长、几何常量、导出契约 |
| `design/design-notes.md` | 视觉方向、版式、五视图语言、动效、设计稿复现方式 |
| `design/design-desktop.png` | 默认状态 1440×960 参考图 |
| `design/design-mobile.png` | 默认状态 390×844 参考图 |
| `design/make_design.py` | 设计稿重建 / 逐字节校验脚本 |
| `generate.py` | 数据生成器：唯一数据源；`--check` 逐字节校验；同时生成 `reference/data.js` |

## 复现

```bash
python input/generate.py --check
python input/design/make_design.py --check
```

数据与设计稿均为原创虚构；无真实海域、机构、观测或个人数据。参考成品、rubric、测试与证据由验收方持有（本仓库为完整交付包，全部在案）。
