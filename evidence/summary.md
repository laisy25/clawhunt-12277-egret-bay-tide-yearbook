# 证据摘要 · 一湾潮水 · 2026 鹭湾潮汐年鉴（ClawHunt #12277）

## 结论

- 交付：一道完整的「图表切换过渡 · Visual Coding SVG 与动画 · 专家」题——**虚构海洋观测站 2026 年度潮汐年鉴**：6 站 × 12 月 = 72 条站月（71 有效 + 1 缺测），5 视图连续变形（年轮 / 潮线 / 潮历 / 潮位 / 温潮）。
- 参考成品：离线单页，`file://` 直开，零构建、零网络、零第三方库；严格 CSP；无真实数据/外链/第三方字体图片。
- 验收：`python -m pytest -q` → **42 passed**（0 failed）；本地与 fresh clone 均通过；`evidence/tests.txt` / `fresh-clone.txt` 为实跑输出。
- fresh clone 复核：`main 2b64954` 全新克隆 `python -m pytest -q` → **42 passed in 109.85s**；`main 86d7ed8` → **42 passed in 109.37s**；`main f41f3d5`（README 评审建议闭环后）→ **42 passed in 110.49s**（三次记录见 `evidence/fresh-clone.txt`）；其后仅 README 映射表/声明与证据文档变更（函数与测试未变）。
- 评分材料：`rubric.md` **37 条**（V10 / F12 / Q10 / S5），每条「是 / 否」+ 反例 + 用例映射；P0 硬门槛 34 条（非 P0：V8、F4、S4）；5 条验收原文对照。
- 去重：与 `deliveries/` 下 **31 个同批已交题包**逐文件 SHA-256 比对，**0 个逐字节相同**；三列指纹见 `identify.txt`；与 #12278（票房五视图）主题/数据/呈现/代码均独立。
- 授权：MIT（`LICENSE`），明确覆盖 AI 模型训练、评测与改写加工；`SOURCES.md` 逐项列出素材来源与追溯命令。

## 环境（如实记录）

- Windows 11；Python 3.14.0；pytest 9.2.0；Playwright 1.62.0；Chromium 151.0.7922.34（headless，`offline=True`，`file://`）；Node 仅用于交付流程，不参与运行。
- 未验证：Linux / macOS 实机、Firefox / WebKit、真机手机、Safari、Docker / 云 CI。本机无容器环境；参考成品为纯静态单页，`file://` + 离线 Chromium 等价实跑；验收方可在 Linux/macOS 按 README §八 复跑（预期 42 passed）。

## 关键数字（独立 oracle 复算，见 `oracle.txt`）

- 湾年均潮差 `3.61 m`（256.08 / 71）；湾年均水温 `18.8 ℃`（1336.4 / 71）。
- 站年均：外海 `4.07`、北岬 `4.06`、灯塔 `3.65`（43.74/12=3.645 半入）、盐田 `3.53`（11 月）、白鹭渡 `3.43`、内湾 `2.90`。
- 年最大潮差 `4.86 m`：外海 1 月 / 北岬 9 月**并列**；最高潮位 `5.36 m`（北岬 9 月）；最低潮位 `0.12 m`（内湾 4 月）。
- 最暖站月 `29.4 ℃`：外海 8 月 / 灯塔 8 月**并列**；5 月最大潮差 `3.88 m`：灯塔 / 盐田**并列**；站内峰值并列取较早月（灯塔 5 月与 10 月 → 5 月）。
- 缺测：盐田站 8 月（`valid_days=0`）；8 月 5 站湾均 `3.74 m`、湾均水温 `29.1 ℃`；不参与年聚合/最暖/风暴潮合计；潮线 11 点 / 两段；潮历斜线格；年轮/潮位/温潮不画。
- 风暴潮合计 `15 次`；3 月湾均 `20.55/6 = 3.425 → 3.43`（半入）；内湾 6 月距平 `0.00`；外海 1 月 `+0.79`；北岬 9 月 `+0.80`。
- 几何：年轮 `Ro=min(W,H)×0.40`、`L=Ro×(0.04+0.15v/5.2)`；潮线 y 2.4–5.0 m；潮历 `fill-opacity=0.18+0.50×归一化`；潮位 y 0–6 m；温潮 `r=4+(大潮天数−6)`；缺测标记恒 `opacity=0`，可见恒 71。
- 动效：视图 600ms / 月 480ms / 选站 260ms / 点击 280ms（easeOutCubic）；播放 1600 / 800 / 3200ms 每月；减少动态 0ms + 固定 1600ms/月。

## 证据文件

| 文件 | 内容 |
| --- | --- |
| `tests.txt` | 本地 `python -m pytest -q` 实跑输出（42 passed） |
| `fresh-clone.txt` | fresh clone 复核输出（42 passed） |
| `repro.txt` | `generate.py --check` / `make_design.py --check` / `manifest.py --check` 输出 |
| `oracle.txt` | 独立 oracle 复算：站年均、月表、并列、缺测、半入、KPI、CSV 样例、看点、几何常量 |
| `identify.txt` | 三列指纹（brief / data / key） |
| `cross-check.txt` | 31 个同批题包逐文件 SHA-256 比对：0 个相同 |
| `desktop-ring/line/calendar/range/scatter.png` | 1440×960 五视图实拍 |
| `mobile-ring/calendar/scatter-full.png` | 390 宽整页实拍（三视图） |
| `export-ring/line/calendar/range/scatter-m9.svg` | 五视图 1200×840 导出海报 |
| `export-line-m9-selected.svg` | 选中灯塔站 + 潮线导出（描边/线宽/0.26 其余线） |
| `export-sample.csv` | 73 行 × 12 列 CSV（逐字节 = oracle） |
| `export-scatter-render.png` | 导出 SVG 独立在浏览器渲染（1200×840） |
| `MANIFEST.sha256` | 全包文件清单哈希（`tests/manifest.py --check` 校验） |

## 去重与指纹

- `brief = SHA-256(brief.md)`；`data = SHA-256(stations.json ‖ meta.json ‖ tide-2026.csv)`；`key = SHA-256(brief_hex ‖ data_hex)`；三列均与 #12278 等已交题包不同。
- 全量逐文件比对 31 个同批题包：0 个相同；差异表（选题/场景/数据/呈现/交互）见 `SOURCES.md` §3。

## 限制与范围外

- 不含：后端/数据库/账号/多用户/爬虫/真实数据/地图/多语言/深浅主题切换/原生 App/Docker/云 CI。
- 已知限制：视觉气质（V1/V2/V10）需人工对照参考图；自动验收只覆盖 Chromium 151；系统字体缺失时字形略有差异；导出 SVG 固定 1200×840 版式。
- 发布状态：public 仓库 https://github.com/laisy25/clawhunt-12277-egret-bay-tide-yearbook（MIT）；`main` = 本证据集中所述提交；fresh clone 与最终 HEAD 均复核通过。
