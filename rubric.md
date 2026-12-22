# 验收 rubric · 一湾潮水 · 2026 鹭湾潮汐年鉴（Visual Coding SVG 与动画 · 图表切换过渡 · 专家）

> 适用对象：做题者交付的「一湾潮水」单页作品，以及本包 `reference/` 参考成品。
> 判定方式：每条只判「是 / 否」；「是」= 该条全部条件满足且可复现；「否」= 任一条件不满足。
> 证据来源：`tests/test_story.py`（42 项离线 Playwright + 独立 oracle，`python -m pytest -q`）、`evidence/`（实跑输出、截图、导出样例、oracle）、人工对照 `input/design/`。
> 标 **P0** 的条目为硬门槛：任一 P0 为「否」即整体不通过（见 §五 达标线）。

## 一、判定材料

| 材料 | 位置 | 用途 |
| --- | --- | --- |
| 题面与契约 | `brief.md`（R1–R3 + §4） | 需求逐条对应、DOM/动效/导出/URL 契约 |
| 输入素材 | `input/data/`、`input/design/` | 原始数据、口径、视觉 token 与目标参考图 |
| 参考成品 | `reference/index.html` + `styles.css` + `data.js` + `engine.js` + `app.js` | 达标样例；断网 `file://` 直开 |
| 自动验收 | `tests/test_story.py`、`tests/oracle.py`、`tests/conftest.py` | 42 项：数据/口径/几何/动效/导出/响应式/无障碍/合规 |
| 证据 | `evidence/tests.txt`、`oracle.txt`、`repro.txt`、`identify.txt`、`cross-check.txt`、`desktop-*.png`、`mobile-*.png`、`export-*.svg`、`export-sample.csv`、`summary.md`、`MANIFEST.sha256`、`fresh-clone.txt` | 实跑与可复核落点 |

## 二、判定表

### 视觉与动效（V）

| 编号 | 判定条件（可观察、可复现） | 判定 | 主要验证（用例/人工） | 反例（判「否」的情形） |
| --- | --- | --- | --- | --- |
| V1 | 1440×960 首屏完整：报头 / `一湾潮水。` / 六 KPI / 图表卡（标题、五 tab、看点、SVG、提示、12 月、播放）/ 侧栏图例与站点档案；SVG 与图例 bottom ≤ 960；无整页横向溢出；纸本底 + 朱砂重点 + 六站固定色与 `tokens.json`/`design-desktop.png` 气质一致 | 是 / 否 | `test_desktop_viewport_layout`、`test_default_state_and_kpis`、`test_four_parts_present` | 图例/图表被挤出首屏、KPI 换行错位、双栏重叠、主色或站色偏离 token |
| V2 | 五视图编码可辨且同站同色：年轮径向胶囊 / 潮线折线+圆点 / 潮历圆角格+数字 / 潮位高低胶囊 / 温潮气泡；轴、刻度、轴名、参考线、四象限、环长标尺、缺测注记齐全；图例顺序 = 站序 = 年均降序 | 是 / 否 | `test_initial_ring_geometry_matches_oracle`、`test_line_geometry_matches_oracle`、`test_calendar_geometry_and_heat`、`test_range_geometry_matches_oracle`、`test_scatter_geometry_and_reference_lines` | 视图只是换标题、格内无数字、缺轴名/参考线、同站换色、图例顺序错 |
| V3 | 年轮与潮位几何：6 环由内向外 = 外海→内湾；12 月角 `−90°+30°(m−1)`；环长 `Ro×(0.04+0.15v/5.2)`；潮位带从最低画到最高、带长 ∝ 潮差、月内 6 根偏移 `(k−2.5)×7.2` | 是 / 否 | `test_initial_ring_geometry_matches_oracle`、`test_range_geometry_matches_oracle` | 月份角度错、环长非线性、环序/站序错、潮位带方向反、带长与潮差不成比例 |
| V4 | 视图切换 600ms 连续变形：中帧几何严格位于起终点之间（150ms≈0.578、450ms≈0.984）；标记透明度/填色插值；静态层交叉淡入淡出；月楔淡出；520ms 仍在动、620ms 已收束；非整层淡入/硬切 | 是 / 否 | `test_transition_continuity_and_timing` | 硬切、整层淡入、中帧直接跳终点、时长明显不符、ease 方向错 |
| V5 | 打断与快速切换：从当前插值帧继续（不跳回起点/终点）；连续切视图/月份最终 = 最后目标；收束后无残留 rAF/定时器（再等 1s 几何不变）；72 标记不重复 | 是 / 否 | `test_transition_interruption_and_rapid_switch`、`test_transition_all_pairs` | 打断回到起点/终点、残留抖动、标记叠加、最终视图不是最后点击 |
| V6 | 月份切换焦点过渡：年轮 9→1 月月楔 150°→−90°（最短 +120°）；12→1 月 +30° 并回规范角 −90°；潮线焦点圆点 4.6→7.0 与月带平移；温潮焦点月 8 月 5 个；焦点月 1.0 / 非焦点 0.55（温潮 0.22） | 是 / 否 | `test_month_switch_focus_and_wrap` | 月楔瞬移/走长弧/不回规范角、圆点不放大、月带错位、8 月仍点亮 6 个 |
| V7 | 缺测语义：72 标记恒在、71 可见；盐田 8 月 `data-missing=true`、opacity 0、`pointer-events=none`；潮线断两段（11 点）；潮历斜线格 + 「缺测」；8 月湾均 5 站；各视图 8 月焦点 5 个；缺测不参与年聚合 | 是 / 否 | `test_missing_record_contract`、`test_calendar_geometry_and_heat` | 缺测被补 0 或补均值、潮线跨 8 月连线、8 月湾均按 6 站、缺测格无斜线、缺测标记可悬停 |
| V8 | 减少动态与焦点：`prefers-reduced-motion: reduce` 下切换 0ms、`data-animating` 不置 true，播放固定 1600ms/月；`:focus-visible` 2px 朱砂描边；跳过链接聚焦 `#main` 且不改 hash/状态；live 与描述同步 | 是 / 否 | `test_reduced_motion_instant`、`test_skip_link_and_focus_styles`、`test_accessibility_contract` | 减少动态仍有补间、播放失效、移除 outline、跳过后 hash 被重置、live 不更新 |
| V9 | 手机 390×844：单栏、KPI 2×3、图表紧凑 W×380（W≈342）、12 月 6×2、按钮 ≥36px、静态刻度 ≥10px、整页无横滚、数据表仅本地横滚；尺寸变化瞬时重排并保持状态 | 是 / 否 | `test_mobile_layout_and_touch`、`test_resize_relayout` | 整页横滚、控件挤出屏幕、字号过小、表格撑破页面、重排丢状态/重播动画 |
| V10 | 导出 SVG 视觉：1200×840 海报含报头/品牌徽标/标题 `一湾潮水`/当前视图/4 KPI/当前静态层/月带或月楔或缺测格/折线（仅潮线）/71 标记/潮历数字/6 站图例/来源与虚构声明；可在浏览器独立渲染（`evidence/export-scatter-render.png`） | 是 / 否 | `test_export_svg_ring`、`test_export_svg_all_views_and_station` | 导出空白/缺报头或图例/含脚本或外链/含缺测标记/当前视图不符/独立打开不渲染 |

### 功能与交互（F）

| 编号 | 判定条件（可观察、可复现） | 判定 | 主要验证（用例/人工） | 反例（判「否」的情形） |
| --- | --- | --- | --- | --- |
| F1 | 视图切换：5 tab 点击与 tablist `←/→/Home/End`（回绕）均生效；焦点随选中移动；roving tabindex / `aria-selected` / `aria-controls="chart"`；`data-view`、标题、看点、hash 同步 | 是 / 否 | `test_keyboard_tabs_and_months`、`test_transition_all_pairs` | 键盘切不动、焦点滞留、aria 不同步、hash 不更新 |
| F2 | 月份切换：12 按钮点击与 radiogroup `←/→/↑/↓/Home/End`（回绕）生效；`aria-checked`、roving、标题/看点/hash 同步；8 月专项正确 | 是 / 否 | `test_keyboard_tabs_and_months`、`test_month_switch_focus_and_wrap` | 方向键不回绕、aria-checked 不更新、月份与图表不一致 |
| F3 | 播放：1×/2×/0.5× 每 1600/800/3200ms 推进一月；12→1 循环；暂停停止；手动改月重置计时、改视图不重置、播放中切速度即时生效；按钮文案/`aria-pressed`/`data-playing` 同步 | 是 / 否 | `test_play_pause_speed_and_loop` | 速度无效、不循环、暂停后仍推进、改月被旧计时抢跑、切视图重置计时 |
| F4 | 图表区快捷键：聚焦 `#chart` 后 `←/→` 切月、`Home/End` 到 1/12 月、`1–5` 切视图、`Space`/`P` 播放暂停、`Esc` 取消选中并隐藏提示 | 是 / 否 | `test_keyboard_tabs_and_months`、`test_skip_link_and_focus_styles` | 快捷键无效、焦点丢失、Space 滚动页面、Esc 不清选中 |
| F5 | 悬停提示：5 行字段与 oracle 逐字一致（含距平符号、缺测不触发）；移出隐藏；切视图隐藏；缺测标记不拦截指针 | 是 / 否 | `test_tooltip_content_and_hide` | 缺字段/数字错、移出后不消失、缺测标记可悬停、tooltip 拦截点击 |
| F6 | 标记点击：选中并定位到该月；再点同站标记取消；点击另一站标记改选；图例选中/取消；Esc 取消；潮线视图同样生效；档案与 hash 同步 | 是 / 否 | `test_mark_click_and_legend_selection` | 点击不定位月份、同站再点不取消、Esc 无效、图例与标记不同步 |
| F7 | 选中站点：五视图加墨青描边（2.2px）、非选中站降透明（0.16 / 温潮 0.10）、选中站非焦点月 0.72 / 温潮 0.55；潮线 3.2px 与其余 0.26；站点档案六项指标、覆盖说明、`已选中` 签与 Esc 复原 | 是 / 否 | `test_selected_station_highlight_all_views`、`test_station_detail_all_stations` | 选中不高亮、降透明规则错、线宽不变、档案数字错、Esc 不复原 |
| F8 | URL 深链：加载恢复 view/month/station；操作后 `replaceState`（历史条数不变）；`hashchange` 生效；非法值逐项回退（view→ring、month→9、station→无）并写回规范 hash；多余键丢弃；无选中不写 `station=` | 是 / 否 | `test_hash_deeplink_and_history` | 刷新丢状态、pushState 堆历史、非法 hash 白屏/不写回、缺省 key 残留 |
| F9 | 复制链接：写入当前完整 URL（含 hash），成功提示「链接已复制」；剪贴板拒绝且 `execCommand` 失败 → 「复制失败，请手动复制：<URL>」；`execCommand` 成功 → 仍提示成功；无未处理拒绝/console.error | 是 / 否 | `test_copy_link_and_fallback` | 复制内容漏 hash、失败静默/报错、未处理 Promise 拒绝 |
| F10 | 导出 SVG：文件名 `egret-bay-tide-2026-<view>-m<month>.svg`；仅 71 个可见标记；潮线 6 线（盐田 2 段/11 点）、选中站 3.2/其余 1.9 且 0.26；潮历 71 个数字；缺测格仅潮历；月楔/月带/参考线按视图；`export-status` 正确 | 是 / 否 | `test_export_svg_ring`、`test_export_svg_all_views_and_station` | 文件名错、隐藏标记被导出、选中态丢失、元素串视图、状态不提示 |
| F11 | 导出 CSV 与数据表：CSV 72×12 逐字节 = oracle（BOM/CRLF/全引号/缺测行）；表 72×12 逐格 = oracle（`—`）、行序月→站、缺测行 `.is-missing`；toggle 文案与 `aria-expanded`/`hidden` 同步；与视图/月份无关 | 是 / 否 | `test_export_csv_exact`、`test_data_table_matches_oracle` | 缺 BOM、裸 LF、未全引号、缺测行填 0、行序错、表格撑破页面、展开状态错 |
| F12 | 尺寸变化：1440→900→390→1440 瞬时重排（无过渡），保持 view/month/station/hash；标记不重复；紧凑/桌面几何正确；过渡中改变尺寸 → 取消动画并收束到目标 | 是 / 否 | `test_resize_relayout` | 重排后状态丢失、动画重播、标记重复、布局/视口不符、残留动画 |

### 定量结果（Q）

| 编号 | 判定条件（可观察、可复现） | 判定 | 主要验证（用例/人工） | 反例（判「否」的情形） |
| --- | --- | --- | --- | --- |
| Q1 | 派生口径全量正确：月最大潮差 = 高−低；站年均按有效月；距平 = 潮差−站年均；大潮日占比 1 位；湾月均/湾年均/湾年均水温；全部半入且与独立 oracle 逐格一致 | 是 / 否 | `test_oracle_boundaries_ties_and_missing`、`test_oracle_formats_and_kpis` | 站年均用 12 月除 11 月数据、半入写成银行家舍入、占比舍入错、湾均把缺测当 0 |
| Q2 | 并列与极值：年最大 4.86 m（外海 1 月 / 北岬 9 月并列）；最暖 29.4 ℃（外海 / 灯塔 8 月并列）；5 月 3.88 m（灯塔 / 盐田并列）；站内峰值并列取较早月（灯塔 5 月）；最高潮位 5.36 m 北岬 9 月；最低 0.12 m 内湾 4 月；风暴潮 15 次 | 是 / 否 | `test_oracle_boundaries_ties_and_missing`、`test_oracle_formats_and_kpis` | 并列只取一个、并列站顺序错、峰值取较晚月、极值站月错、风暴潮合计错 |
| Q3 | 缺测定量：8 月有效 5 站、湾均 3.74 m、湾均水温 29.1 ℃；不参与湾年/最暖/风暴潮；盐田年均 3.53（11 月）；潮线 11 点 / 两段；潮历 8 月 5 个焦点；CSV/表缺测行空字段与 `0` | 是 / 否 | `test_missing_record_contract`、`test_oracle_boundaries_ties_and_missing`、`test_oracle_formats_and_kpis` | 8 月按 6 站、盐田年均按 12 月、缺测当 0 参与排序/合计、潮线跨月连线 |
| Q4 | 年轮定量：环长线性于潮差（1 月 vs 12 月半径差 = 潮差差/2 × 比例）；外环 > 内环；焦点月 6 个 1.0 / 其余 0.55；月楔 150°；环长标尺 2 m / 4 m 与比例一致 | 是 / 否 | `test_initial_ring_geometry_matches_oracle` | 环长非线性、站环序错、角度错、焦点透明度错、标尺与实际比例不符 |
| Q5 | 潮线定量：x 等距、y 线性 2.4–5.0 m；焦点圆点 7 / 其余 4.6；6 条线点 = 12×5+11；坐标与 oracle 逐点一致；线宽/透明度 1.9/0.92；8 月焦点 5 个 | 是 / 否 | `test_line_geometry_matches_oracle` | 各站各自缩放、x 错位、y 方向反、8 月点未断、线宽/透明度错 |
| Q6 | 潮历定量：格心 = 月列/站行中心；fill-opacity = 0.18+0.50×归一化（2.59→0.216、4.86→0.653）；71 个数字与潮差逐格一致；焦点列 1.0 / 其余 0.55；缺测行无数 | 是 / 否 | `test_calendar_geometry_and_heat`、`test_oracle_formats_and_kpis` | 热力非线性、数字错位/缺、焦点列不亮、缺测格有数字、色深与值反向 |
| Q7 | 潮位定量：y 线性 0–6 m；带中心 = 高低中点；带长 = 潮差/6×ph；6 根偏移 `(k−2.5)×7.2`；8 月 5 根；高/低潮位极值（5.36 / 0.12）落位正确 | 是 / 否 | `test_range_geometry_matches_oracle` | y 轴反向、带从 0 画起、带长不等于潮差、8 月仍 6 根、月内位置错 |
| Q8 | 温潮定量：x 线性 8–32 ℃、y 线性 2.4–5.0 m；半径 = 4+(大潮天数−6)（6→4、7→5、8→6）；焦点月 6 个 1.0 / 其余 0.22；参考线 3.61 / 18.8 与四象限；8 月焦点 5 个 | 是 / 否 | `test_scatter_geometry_and_reference_lines` | 半径恒定/线性于潮差、坐标轴反向、透明度不分月、参考线位置错、缺象限 |
| Q9 | 文案定量：6 KPI 逐字；60 组（5 视图 × 12 月）看点/标题/副题/提示/live/chart-desc 逐字 = oracle；tooltip 逐字（含 `+0.80`、`0.00`）；站点档案 6 站指标（含 3.65 半入、3.88 取 5 月、11 个月缺测） | 是 / 否 | `test_insights_match_oracle_all_views`、`test_default_state_and_kpis`、`test_station_detail_all_stations`、`test_oracle_formats_and_kpis` | 文案写死、切换不更新、数字与图不一致、漏并列/缺测、距平符号错、半入档错 |
| Q10 | 任意两两视图切换（20 组）与选中站状态下：72 标记、可见 71、几何/透明度/线宽/月带/月楔/缺测格/静态层/文案全部 = 目标口径；焦点月与非焦点月规则不串 | 是 / 否 | `test_transition_all_pairs`、`test_selected_station_highlight_all_views` | 某对切换后残留旧视图几何、可见数错、线未隐藏/未显示、选中态规则串视图 |

### 来源、合规与可复现（S）

| 编号 | 判定条件（可观察、可复现） | 判定 | 主要验证（用例/人工） | 反例（判「否」的情形） |
| --- | --- | --- | --- | --- |
| S1 | 四部分齐全并放一个目录/仓库：原始需求（`brief.md`，三轮演进 + §4）、输入素材（`input/data` + `input/design`）、参考成品（`reference/`，离线可运行 + 说明）、验收 rubric（`rubric.md`）；`README.md` 给出启动、一键复核、依赖与限制；`file://` 离线启动零网络 | 是 / 否 | `test_four_parts_present`、`test_readme_acceptance_and_commands`、`test_offline_boot_no_network` | 缺任一部分、素材与成品分离、无运行/复跑说明、启动需网络或构建 |
| S2 | 数据可复现与完整：`generate.py --check` 一致；`data.js` 只含 8 个原始字段、无派生值；重复生成幂等；72 行、月天数、盐田 8 月缺测、字段范围自洽 | 是 / 否 | `test_data_reproducible_from_generator`、`test_data_integrity_and_dates` | 手改数据与生成器不符、派生值写进数据、缺测行字段不空、重复生成漂移 |
| S3 | 来源与授权：全部虚构/原创；`SOURCES.md` 与 `LICENSE`（MIT）明确覆盖 AI 模型训练、评测与改写加工；无真实海域/机构/个人数据与凭证；参考成品无外链、无第三方库/字体/图片、严格 CSP、无 `eval/fetch/XHR/存储` | 是 / 否 | `test_sources_license_and_compliance` | 含真实数据或无权素材、无授权或未覆盖训练/改写、CDN/外链、内联脚本或样式、`unsafe-eval` |
| S4 | 场景与不重复：场景 = 图表切换过渡（Visual Coding SVG 与动画），题型 = 一道完整题；主题 = 虚构潮汐年鉴；机制 = 72 标记五视图连续变形；指纹（brief/data/key）可复算；与全部同批题包逐字节相同文件 0 个；差异表覆盖主题/场景/数据/呈现；rubric 37 条是/否 + 反例 + 用例映射 + P0 | 是 / 否 | `test_identify_and_dedup`、`test_rubric_has_yes_no_items_in_three_families_and_test_mapping` | 与 12278 等题包同题同数据、指纹相同、差异说明缺失、rubric 引用不存在用例、无 P0 |
| S5 | 证据链与设计稿：`evidence/tests.txt` 为实跑输出（42 passed、无 failed）；`oracle.txt`、`repro.txt`、`identify.txt`、`cross-check.txt`、五视图桌面截图、三张手机整页、五视图 SVG + 选中站 SVG + CSV、导出渲染图、`summary.md`、`MANIFEST.sha256` 齐全且 `--check` 一致；`fresh-clone.txt`（存在时）同为 42 passed；设计稿 1440×960 / 390×844、token 与成品一致、`make_design.py --check` 一致 | 是 / 否 | `test_evidence_bundle`、`test_design_assets_and_tokens` | 只有口头通过、缺截图/导出样例、清单不一致、设计稿与 token/成品脱节、fresh clone 失败 |

## 三、验收原文对照（ClawHunt #12277 五条）

| # | 验收原文 | 交付物 / 证据 | 主要用例 | 判定 |
| --- | --- | --- | --- | --- |
| 1 | 一道完整的「图表切换过渡·Visual Coding SVG 与动画·专家」题：原始需求、输入素材、参考成品、rubric 四部分齐全，放一个目录/仓库 | `brief.md` + `input/` + `reference/` + `rubric.md`；`README.md`；`MANIFEST.sha256` | `test_four_parts_present`、`test_readme_acceptance_and_commands`、`test_evidence_bundle` | 是 / 否 |
| 2 | 参考成品能在干净环境启动运行，与原始需求逐条对应，达可交付水准 | 离线成品 + `evidence/tests.txt`（42 passed）+ 桌面/手机截图 + 导出样例 + `oracle.txt` | `test_offline_boot_no_network`、`test_default_state_and_kpis`、`test_initial_ring_geometry_matches_oracle`、`test_transition_continuity_and_timing`、`test_transition_all_pairs` | 是 / 否 |
| 3 | rubric 对视觉、功能、定量结果各有可判定（是/否）的达标条件 | `rubric.md` 37 条（V10/F12/Q10/S5）+ 反例 + 验收原文对照 + 需求映射 + P0 | `test_rubric_has_yes_no_items_in_three_families_and_test_mapping` | 是 / 否 |
| 4 | 附素材来源与授权说明（覆盖训练并允许改写） | `SOURCES.md`、`LICENSE`（MIT）；全部虚构/原创；无真实数据/外链/第三方库 | `test_sources_license_and_compliance`、`test_design_assets_and_tokens` | 是 / 否 |
| 5 | 属指定场景与题型，不与其他单重复 | 场景=图表切换过渡、主题=虚构潮汐年鉴、机制=72 标记五视图连续变形；`SOURCES.md` §3 差异表；`identify.py` + `cross-check.txt`（0 个相同） | `test_identify_and_dedup`、`test_data_reproducible_from_generator` | 是 / 否 |

## 四、需求 → 测试映射

| 需求（brief） | 覆盖用例 |
| --- | --- |
| R1 五视图 + 月份 + 读数 + 数据表 + 口径 | `test_default_state_and_kpis`、`test_initial_ring_geometry_matches_oracle`、`test_line_geometry_matches_oracle`、`test_calendar_geometry_and_heat`、`test_range_geometry_matches_oracle`、`test_scatter_geometry_and_reference_lines`、`test_insights_match_oracle_all_views`、`test_station_detail_all_stations`、`test_data_table_matches_oracle` |
| R2 连续过渡 + 打断 + 播放 + 键盘 + 悬停/选中 + 减少动态 + URL | `test_transition_continuity_and_timing`、`test_transition_interruption_and_rapid_switch`、`test_transition_all_pairs`、`test_month_switch_focus_and_wrap`、`test_play_pause_speed_and_loop`、`test_keyboard_tabs_and_months`、`test_tooltip_content_and_hide`、`test_mark_click_and_legend_selection`、`test_selected_station_highlight_all_views`、`test_reduced_motion_instant`、`test_hash_deeplink_and_history` |
| R3 复制链接 + SVG/CSV 导出 + 手机 + 无障碍 + 工程质量 | `test_copy_link_and_fallback`、`test_export_svg_ring`、`test_export_svg_all_views_and_station`、`test_export_csv_exact`、`test_mobile_layout_and_touch`、`test_accessibility_contract`、`test_skip_link_and_focus_styles`、`test_resize_relayout`、`test_offline_boot_no_network` |
| §4.2–4.4 口径与边界（半入 / 并列 / 缺测） | `test_oracle_boundaries_ties_and_missing`、`test_oracle_formats_and_kpis`、`test_missing_record_contract`、`test_calendar_geometry_and_heat`、`test_month_switch_focus_and_wrap` |
| 四部分 + 来源 + 去重 + 证据 + 设计稿 | `test_four_parts_present`、`test_data_reproducible_from_generator`、`test_data_integrity_and_dates`、`test_sources_license_and_compliance`、`test_design_assets_and_tokens`、`test_identify_and_dedup`、`test_evidence_bundle`、`test_readme_acceptance_and_commands`、`test_rubric_has_yes_no_items_in_three_families_and_test_mapping` |

## 五、达标线

- **P0 硬门槛**（任一为「否」即整体不通过）：V1、V2、V3、V4、V5、V6、V7、V9、V10、F1、F2、F3、F5、F6、F7、F8、F9、F10、F11、F12、Q1、Q2、Q3、Q4、Q5、Q6、Q7、Q8、Q9、Q10、S1、S2、S3、S5。
- **总分**：37 条中 ≥ 34 条为「是」且全部 P0 为「是」→ 通过；34 条以下或任一 P0 为「否」→ 不通过。非 P0 项为 V8（减少动态/焦点/跳过链接）、F4（图表区快捷键）、S4（去重与 rubric 结构）。
- **允许的人工复核项**：V1/V2/V10 的视觉气质、版式节奏与 `design-*.png` 对照（自动断言覆盖布局、尺寸、色值 token、编码几何与溢出；审美一致由验收方人工确认）；其余条目均可用 `python -m pytest -q` 自动复核。
- **复核命令**：`python input/generate.py --check` → `python -m pytest -q` → `python tests/manifest.py --check`；期望 `42 passed`、`[ok] MANIFEST.sha256 与磁盘一致`。

## 六、关键反例与边界样例（验收时优先抽查）

1. **半入**：灯塔站 `43.74/12 = 3.645 → 3.65`；北岬 `48.75/12 = 4.0625 → 4.06`；3 月湾均 `20.55/6 = 3.425 → 3.43`；5 月 `3.60`；8 月 `3.74`；湾年均 `3.61`；水温 `18.8`。
2. **并列**：年最大 4.86 m = 外海 1 月 / 北岬 9 月；最暖 29.4 ℃ = 外海 8 月 / 灯塔 8 月；5 月 3.88 m = 灯塔 / 盐田；站内峰值灯塔 5 月与 10 月并列取 5 月。
3. **缺测**：盐田 8 月（valid_days=0）；8 月湾均按 5 站 = 3.74 m、水温 29.1 ℃；潮线断为 1–7 月 / 9–12 月；潮历斜线格「缺测」；年轮/潮位/温潮不画；CSV 缺测行 5 空 + valid 0 + 2 空。
4. **零距平**：内湾 6 月 `2.90 − 2.90 = 0.00`；外海 1 月 `+0.79`；北岬 9 月 `+0.80`；灯塔 5 月 `+0.23`。
5. **潮差焦点**：年轮焦点月 6 个 1.0 / 其余 0.55；温潮焦点月 6 个 1.0 / 其余 0.22；选中站后非选中站 0.16（温潮 0.10）。
6. **打断**：切温潮 200ms 后切潮线，从当前帧继续；连点 4 次最终 = 最后目标；收束后 1s 几何不变、无残留 rAF。
7. **12→1 月**：月楔从 240° 走最短 +30° 到 270°≡−90°，收束 `data-angle="-90"`；9→1 月走 +120°。
8. **导出**：SVG 只含 71 个可见标记、无脚本/外链/`foreignObject`/`xlink`；潮线 6 线（盐田 2 段 11 点）；潮历 71 个 `cell-label`；CSV 73 行全引号 + BOM + CRLF、逐字节 = oracle。
9. **手机**：390 下 12 月 6×2、按钮 ≥36px、图表 342×380、静态刻度 ≥10px；数据表仅 `.table-scroll` 内横滚；整页 `scrollWidth == innerWidth`。
10. **减少动态**：切换 0ms、无 `data-animating="true"`；播放仍 1600ms/月（2× 不缩短）。

## 七、复跑与判定记录

```bash
python input/generate.py --check     # 数据与生成器一致
python input/design/make_design.py --check   # 设计稿与默认视图逐字节一致
python -m pytest -q                  # 42 passed（离线 Chromium；无需网络）
python tests/manifest.py --check     # 文件清单哈希一致
python identify.py                   # brief / data / key 三列指纹
```

判定记录建议：按 §二 逐项填「是 / 否」，附失败用例名与证据文件；P0 项逐条复核；人工视觉项对照 `evidence/desktop-*.png`、`evidence/mobile-*-full.png`、`evidence/export-scatter-render.png` 与 `input/design/design-*.png`。
