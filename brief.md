# 一湾潮水 · 2026 鹭湾潮汐年鉴 —— Visual Coding 出题委托（R1–R3）

> 委托方：鹭湾海洋观测站（虚构机构）· 2026 年度观测编印组
> 执行方：你（前端 / 可视化工程师）
> 交付物：一个可离线运行的单页数据故事（HTML + CSS + JS，无构建、无外链、无第三方库）+ 源码 + 运行说明
> 输入素材：`input/data/`（原始数据与数据字典）、`input/design/`（视觉 token、设计说明、目标参考图）
> 说明：本 brief 与 `input/` 发给做题者；`reference/`（参考成品）、`rubric.md`（验收 rubric）、`tests/` 与 `evidence/` 由验收方持有。

## 原始需求（客户委托 · 三轮演进）

### 委托背景

2026 年观测季结束后，鹭湾海洋观测站要上线一期年度数据故事《一湾潮水》：6 个潮位站、12 个月、72 条站月记录。站长的要求只有一句话——**"同一条潮，五种看法；切换看法时，潮痕要连着走，像潮水转向，不像翻页。"**

数据在 `input/data/`：`tide-2026.csv` 只有 8 个原始字段（`station_id, month, high_tide_m, low_tide_m, sst_c, spring_days, storm_surges, valid_days`）；站点元数据在 `stations.json`；月份天数、缺测说明等常量在 `meta.json`；全部派生口径见 `input/data/README.md` 与本文件 §4。数据全部为虚构合成，不得替换为真实海域、真实站点或真实观测。

### R1 · 第一轮：把潮汐讲成五张图（静态数据故事）

1. **一个单页作品**：桌面 1440×960 首屏即可看到报头、标题、六项关键读数、图表卡（标题 / 五视图 tab / 看点 / SVG / 读图提示 / 12 月按钮 / 播放）与侧栏站点档案、图例；断网 `file://` 直接打开可运行。
2. **五种视图**（同一批 72 个「站点×月」数据标记，切换只改编码，不换数据）：
   - **年轮（ring）**：极坐标年轮。12 个月按 30° 均布（1 月在正上、顺时针）；6 条同心环由内向外 = 外海、北岬、灯塔、盐田、白鹭渡、内湾；每站每月一根径向胶囊，长度 ∝ 月最大潮差（0–5.2 m 比例）。朱砂扇形标出当前月份；左下角 2 m / 4 m 环长标尺。
   - **潮线（line）**：6 条折线 + 圆点。x = 1–12 月等距，y = 月最大潮差 2.4–5.0 m；当前月圆点放大（7px，其余 4.6px），朱砂色带标出当月；盐田站 8 月缺测处断线、不跨月连线。
   - **潮历（calendar）**：6 行（站，上→下 = 外海→内湾）× 12 列（月）圆角格；格色 = 站点固定色，色深（fill-opacity）随潮差增大，格内数字 = 月最大潮差（2 位小数）；8 月盐田格为斜线缺测格，文字「缺测」。格宽 < 46px 时不显示格内数字。
   - **潮位（range）**：每月六根并排的垂直胶囊（站序外海→内湾），从当月最低潮位画到最高潮位，y 轴潮位 0–6 m（站基面），带长 = 月最大潮差。
   - **温潮（scatter）**：气泡散点。x = 海水月均温 8–32 ℃，y = 月最大潮差 2.4–5.0 m，气泡半径 = `4 + (大潮天数 − 6)`（紧凑 ×0.82）；朱砂虚线为湾年均潮差 3.61 m 与湾年均水温 18.8 ℃；四象限文字「冷而潮大 / 暖而潮大 / 冷而潮小 / 暖而潮小」。
3. **月份切换**：1–12 月 12 个按钮；切月时焦点月标记的透明度/圆点半径、色带、月楔、静态高亮连续过渡；8 月按 5 站（盐田缺测）口径。
4. **读数与叙事**：
   - 六张 KPI 卡：湾年均潮差、年最大潮差、最高潮位、最低潮位、最暖站月、风暴潮次数（数值与副文见 §4.6）；
   - 「本期看点」随视图与月份更新，必须说清该视图/该月的关键数字（§4.6）；
   - 「站点档案」默认显示年均领跑的外海站，点击图例或图中标记后显示所选站：年均潮差、年最大潮差（月份）、最高潮位（月份）、最暖站月（月份）、大潮天合计、风暴潮合计、有效观测月数与缺测说明；
   - 图例 6 枚（站序，含年均潮差），可点击选中/取消；可展开的数据表 72 行 × 12 列。
5. **口径必须可复算**：月最大潮差、站年均潮差、月潮差距平、大潮日占比、湾月均潮差、湾年均潮差、湾月均水温、湾年均水温；缺测与并列规则见 §4.2–4.4。
6. **视觉**：按 `input/design/tokens.json` 与 `design-notes.md`；`design-desktop.png`（1440×960）与 `design-mobile.png`（390×844）是默认状态（年轮 · 9 月）的视觉目标参考。纸本观测年鉴气质：暖纸底、墨青字、朱砂重点、六站固定六色、宋体标题 + 无衬线正文 + 等宽数字。

### R2 · 第二轮：切换要像潮水转向，不像翻页（动效与交互）

1. **连续变形**：视图切换或月份切换时，72 个数据标记从当前几何**连续**过渡到目标几何（视图 600ms、月份 480ms，easeOutCubic），不是整层淡入淡出 / 硬切；径向胶囊、圆点、圆角格、垂直胶囊、气泡是同一个标记的不同形态；月带平移、月楔按最短弧旋转、静态层交叉淡入淡出、折线层与潮历数字随层显隐；8 月缺测标记始终隐藏。
2. **可打断**：过渡中再次切换（视图或月份）必须从**当前插值帧**继续到新目标，不跳回起点、不重播；快速连点只保留最后一次目标；收束后不得残留 rAF / 定时器 / 重复标记。
3. **播放**：播放/暂停按钮 + 0.5× / 1× / 2× 速度；1× 每 1600ms、2× 每 800ms、0.5× 每 3200ms 推进一个月；12 月后回 1 月；暂停停止；播放中手动改月重置计时（改视图不重置）；速度切换在播放中即时生效。
4. **键盘**：
   - 视图 tablist：`←/→/Home/End`，回绕，roving tabindex，焦点随选中移动；
   - 月份 radiogroup：`←/→/↑/↓/Home/End`，回绕，roving tabindex；
   - 图表区可聚焦：`←/→` 切月（回绕）、`Home/End` 到 1/12 月、`1–5` 切视图、`Space`/`P` 播放暂停、`Esc` 取消选中站点并隐藏提示；
   - 焦点可见（`:focus-visible` 2px 朱砂描边）。
5. **悬停与选中**：悬停标记显示 tooltip（站名、月份、月最大潮差与距平、最高/最低潮位、海水均温、大潮天数、风暴潮次数、有效观测天）；移出即隐藏；选中站点在五视图加墨青描边（桌面 2.2px / 紧凑 1.8px），非选中站降透明；潮线选中站线宽 3.2px、其余 1.9px 且透明度 0.26；温潮焦点月 1.0、其余 0.22。
6. **减少动态**：`prefers-reduced-motion: reduce` 时所有切换瞬时（0ms）、无补间、`data-animating` 不置 true；播放仍每 1600ms 推进一个月（不加速、无过渡）。
7. **URL 深链**：`#view=<ring|line|calendar|range|scatter>&month=<1-12>[&station=<s1..s6>]`；加载时恢复；操作后用 `history.replaceState` 写规范 hash（不堆历史）；`hashchange` 生效；非法值逐项回退（view→ring、month→9、station→无）并写回规范 hash。

### R3 · 第三轮：发布前收口（分享、导出、手机与无障碍）

1. **复制链接**：写入当前完整 URL（含 hash），成功提示「链接已复制」；剪贴板不可用或拒绝时降级尝试 `execCommand('copy')`；仍失败则明确提示「复制失败，请手动复制：<URL>」。
2. **导出当前视图 SVG**：固定 1200×840 自包含海报（报头、标题、当前视图/月份/选中站、KPI 摘要、当前视图静态层、当前数据几何、图例、来源行与虚构声明）；无 `<script>`、无图片、无外链、无 `foreignObject`；文件名 `egret-bay-tide-2026-<view>-m<month>.svg`；可独立在浏览器打开渲染。
3. **导出数据 CSV**：72 行 × 12 列（与视图/月份无关）；UTF-8 BOM、CRLF、全字段引号；列序与口径见 §4.8；文件名 `egret-bay-tide-2026.csv`。
4. **手机 390×844**：单栏、KPI 两列 × 三行、图表紧凑布局（容器宽 < 700 时 `viewBox` 宽 = 容器宽、高 380）、12 月排 6×2、播放/导出/复制/图例/月份/数据表按钮触控高度 ≥ 36px；任何视口不得整页横向溢出；数据表只在卡片内局部横滚；图表刻度与静态层文字 ≥ 10px。
5. **无障碍**：跳过链接 → `#main`（不改变 hash/状态）；图表 `role="img"` + `aria-labelledby="chart-heading"` + `aria-describedby="chart-desc"`；tablist/radiogroup/图例/播放/表格的 ARIA 语义；`role="status" aria-live="polite"` 的 live 区与复制/导出状态；数据表带 caption 与 `scope="col"`；所有按钮为原生 `<button type="button">` 可 Tab 到达。
6. **工程质量**：严格 CSP（`default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self' data:`），无内联脚本/内联样式/内联事件；无 `eval` / `new Function` / `fetch` / `XHR` / 动态 import / 存储写入；无第三方库与外部字体/图片；控制台零报错；尺寸变化时瞬时重排且保持视图/月份/选中站与 hash。

## §4 验收契约（可自动核对）

### 4.1 数据与口径

- 原始字段仅 `station_id, month, high_tide_m, low_tide_m, sst_c, spring_days, storm_surges, valid_days`；6 站 × 12 月 = 72 行；盐田站（s4）8 月整月缺测（五个原始字段留空、`valid_days=0`）。数据源与全部边界事实见 `input/data/README.md`。
- 站点：s1 外海站（`#0B6E75`）、s2 北岬站（`#355C8A`）、s3 灯塔站（`#8E5A2B`）、s4 盐田站（`#B58A2B`）、s5 白鹭渡站（`#5E7F3C`）、s6 内湾站（`#7C4A6E`）；顺序 = 年均潮差降序。
- 不得修改原始数据；派生值必须由原始字段实时计算（不得把派生值预存进数据文件）。

### 4.2 派生公式与舍入（全部非负半入，half-up）

- **月最大潮差** = `high_tide_m − low_tide_m`，2 位小数。
- **站年均潮差** = 本站有效站月潮差的算术平均，2 位小数、半入（盐田 11 个月，其余 12 个月）。
- **月潮差距平** = 当月潮差 − 本站年均潮差（两者 2 位小数后相减），2 位小数；UI/CSV 带符号：正数 `+0.79`、负数 `-0.05`、零 `0.00`。
- **大潮日占比** = `spring_days ÷ valid_days × 100`，1 位小数、半入。
- **湾月均潮差** = 当月有效站点潮差均值，2 位小数、半入；8 月按 5 站。
- **湾年均潮差** = 71 个有效站月潮差均值，2 位小数、半入；**湾年均水温** = 71 个有效站月 `sst_c` 均值，1 位小数、半入。
- 已知边界：灯塔站年均 `43.74/12 = 3.645 → 3.65`；北岬站 `48.75/12 = 4.0625 → 4.06`；3 月湾均 `20.55/6 = 3.425 → 3.43`；5 月 `21.60/6 = 3.60`；8 月 `18.71/5 = 3.742 → 3.74`；湾年均 `256.08/71 → 3.61`；湾年均水温 `1336.4/71 → 18.8`。

### 4.3 并列、极值与缺测

- 站年均：外海 `4.07`、北岬 `4.06`、灯塔 `3.65`、盐田 `3.53`、白鹭渡 `3.43`、内湾 `2.90`（无并列）。
- **年最大潮差** `4.86 m`：外海站 1 月与北岬站 9 月**并列**；列表按站点顺序（s1→s6）再月份升序。
- **最高潮位** `5.36 m` 北岬站 9 月；**最低潮位** `0.12 m` 内湾站 4 月。
- **最暖站月** `29.4 ℃`：外海站 8 月与灯塔站 8 月**并列**。
- **5 月月最大潮差** `3.88 m`：灯塔站与盐田站**并列**；月榜 `top` 按站点顺序为 `[s3, s4]`。
- 站内峰值并列取**较早月**：灯塔站 5 月与 10 月同为 `3.88 m`，档案显示 5 月。
- **风暴潮合计** `15` 次（外海 6、北岬 5、灯塔 2、盐田 1、白鹭渡 1、内湾 0）。
- **缺测**（盐田 8 月）：不参与月/年湾均、最暖比较与风暴潮合计；年轮/潮位/温潮不画该标记；潮线断为 1–7 月与 9–12 月两段（11 点）；潮历为斜线缺测格；数据表/CSV 缺测行见 §4.8。
- 标记总数恒为 72（DOM 内保留缺测标记，`data-missing="true"`、`opacity=0`、`pointer-events="none"`）；可见标记恒为 71。

### 4.4 五视图几何

记画布 `W × H`：`W` = `[data-testid="chart-wrap"]` 的 `clientWidth`（取整）；`H = 420`（`W ≥ 700`）或 `380`（`W < 700`）。绘图区：`PL/PR/PT/PB` 桌面 `52/22/30/40`、紧凑 `38/14/26/34`；`x0=PL, y0=PT, x1=W−PR, y1=H−PB`，`pw=x1−x0`，`ph=y1−y0`。`xMonth(m)=x0+(m−1)·pw/11`；`xCell(m)=x0+(m−0.5)·pw/12`；`cellW=pw/12`；`cellH=ph/6`。

- **年轮**：`Ro=min(W,H)×0.40`，圆心 `(W/2,H/2)`；第 k 环（k=0..5）基线半径 `r0=(0.30+0.095k)·Ro`；胶囊长度 `L(v)=Ro×(0.04+0.15·v/5.2)`（v = 月最大潮差 m）；角度 `θ=−90°+30°(m−1)`；标记中心在 `r0+L/2` 处沿 θ；`w=L`、`h=max(5, Ro×0.042)`、`r=h/2`、`rot=θ`。月楔：半角 14°、内半径 `0.24Ro`、外半径 `0.965Ro`，角度 = 当前月 θ；环长标尺 2 m / 4 m；月标签半径 `Ro+max(12, Ro×0.085)`；缺测标记位置取站年均值但 `opacity=0`。
- **潮线**：`y(v)=y0+(5.0−v)/2.6·ph`；`cx=xMonth(m)`；焦点月圆点 `r=7`（紧凑 5.5），其余 `4.6`（紧凑 3.8）；`w=h=2r`、`rot=0`。6 条折线按站点顺序；盐田站 11 点 / 两段，其余 12 点 / 单段；线宽 1.9（选中 3.2）；线透明度 0.92（选中 1、其余 0.26）；仅在潮线视图 `[data-testid="line-layer"]` 的 `opacity=1`，其余视图为 0。
- **潮历**：`cx=xCell(m)`、`cy=y0+(k+0.5)·cellH`；`w=cellW−gap`、`h=cellH−gap`（gap 桌面 4、紧凑 2）；`r=min(6, w×0.18, h×0.18)`；`rot=0`；`fill`=站点色；`fill-opacity=0.18+0.50×clamp((range−2.4)/2.6, 0, 1)`（保留 3 位）；缺测格为 s4、8 月位置，斜线填充 + 文字「缺测」。潮历数字：仅当 `cellW ≥ 46`；`cell-label` 位置 = 标记中心 `+3.6y`，`opacity = 标记 opacity`，文本 = 潮差 2 位小数；其余视图不可见。
- **潮位**：`y(v)=y0+(6.0−v)/6.0·ph`；`cx=xCell(m)+(k−2.5)·dx`（dx 桌面 7.2、紧凑 3.4）；`w=4.6`（紧凑 2.6）、`r=w/2`；`cy=(y(high)+y(low))/2`；`h=y(low)−y(high)`；`rot=0`。月带中心 = `xCell(m)`。
- **温潮**：`x(v)=x0+(v−8)/24·pw`；`y(v)` 同潮线；气泡半径 `r=(4+(spring_days−6))`（桌面 ×1、紧凑 ×0.82）；`w=h=2r`、`rot=0`。参考线：水平 `y=3.61`、垂直 `x=18.8`；四象限文字与轴名见 §4.5。
- **透明度**：
  - 温潮：无选中站时焦点月 `1.0`、其余 `0.22`；有选中站时选中站焦点月 `1.0` / 非焦点月 `0.55`，其余站 `0.10`；
  - 其余视图：无选中站时焦点月 `1.0`、其余 `0.55`；有选中站时选中站 `1.0` / `0.72`，其余站 `0.16`；
  - 缺测标记恒 `0`；`data-visible = 有效且 opacity > 0.01`（71 个）。
- **选中描边**：选中站点标记 `stroke="#1E2B2F"`、`stroke-width=2.2`（紧凑 1.8）；其余 `stroke="none"`、`stroke-width=0`；`data-selected` 同步。
- **月带**：`width=pw/12`、`x=中心−w/2`、`y=y0−6`、`h=ph+12`；中心 = 潮线视图 `xMonth(m)`、其余视图 `xCell(m)`；`opacity=1` 仅潮线/潮历/潮位，年轮/温潮为 0。
- **月楔**：`opacity=1` 仅年轮，其余 0；`data-angle` = 当前月角（收束态 = `−90+30(m−1)`）。
- **缺测格**：`opacity=1` 仅潮历；矩形 = s4、8 月格内缩 `gap/2`，圆角同格；`data-visible` 同步。
- **静态层**：`[data-testid="static-<view>"]` 仅当前视图 `opacity=1`，其余 0；内容见 §4.5。

### 4.5 静态层与视觉

- `static-ring`：6 条基线圆、12 个月标签（`1月`…`12月`）、`环长标尺`、`2 m`、`4 m`、`注：盐田站 8 月缺测`；`static-line`：y 刻度 `2.5…5.0`、`月最大潮差（m）`、12 月标签、`注：盐田站 8 月缺测（折线断开）`；`static-calendar`：行标签 `外海/北岬/灯塔/盐田/白鹭渡/内湾`、12 月标签、`色深与数字 = 月最大潮差（m）· 注：盐田站 8 月缺测`；`static-range`：y 刻度 `0…6`、`潮位（m，站基面）`、12 月标签、`注：盐田站 8 月缺测`；`static-scatter`：y 刻度 `2.5…5.0`、x 刻度 `10/15/20/25/30`、`月最大潮差（m）`、`海水月均温（℃）`、`湾年均潮差 3.61 m`、`湾年均水温 18.8 ℃`、`冷而潮大/暖而潮大/冷而潮小/暖而潮小`、`注：盐田站 8 月缺测`。
- 视觉 token 见 `input/design/tokens.json`；纸本、暖纸底、墨青、朱砂；五视图与设计稿默认状态（年轮 · 9 月）一致。

### 4.6 读数与文案（精确字符串）

- **标题/状态**：`chart-title` = `<视图名> · <m> 月`（如 `年轮 · 9 月`）；`view-eyebrow` = `视图 N / 5`；`view-subtitle` 与 `view-hint` 按 `reference/engine.js` 的 `VIEW_META`（即设计说明与参考成品）；`live-status` = `当前：<视图名> · <m> 月`，选中站时追加 ` · 已选<站名>`（如 `当前：温潮 · 12 月 · 已选北岬站`）。
- **KPI 六卡**（`data-testid` = `kpi-bay-mean` / `kpi-year-max` / `kpi-high` / `kpi-low` / `kpi-warm` / `kpi-storm`）：
  `湾年均潮差 3.61 m 71 个有效站月`；`年最大潮差 4.86 m 外海 1 月 / 北岬 9 月（并列）`；`最高潮位 5.36 m 北岬 9 月`；`最低潮位 0.12 m 内湾 4 月`；`最暖站月 29.4 ℃ 外海 8 月 / 灯塔 8 月（并列）`；`风暴潮次数 15 次 6 站合计 · 缺测 1 站月`（标签 + 数值 + 单位 + 副文，空格分隔）。
- **本期看点** `insight`（每视图每月，见 `reference/engine.js` 模板；`m 月` 带空格；并列站以 ` / ` 连接并追加 `（并列）`）：
  - 年轮：`m 月年轮：湾均潮差 {湾均} m，{最高站} {max} m 最高，{最低站} {min} m 最低；全年最大潮差 4.86 m 由外海站 1 月与北岬站 9 月并列。`
  - 潮线：`m 月潮线：湾均 {湾均} m（较全年均值 3.61 m {±x.xx}）；{最高站} {max} m 最高，{最低站} {min} m 最低。`（差值 = 月湾均 − 3.61，带符号，零 `0.00`）
  - 潮历：`m 月潮历：{最高站} {max} m 色最深，{最低站} {min} m 最浅；当月 {n} 站有效，湾均 {湾均} m。`
  - 潮位：`m 月潮位带：{最高潮位站} {high} m 最高，{最低潮位站} {low} m 最低；最大潮差 {最高站} {max} m。`
  - 温潮：`m 月温潮：湾均水温 {sst} ℃、湾均潮差 {湾均} m；{最暖站} {warm} ℃ 最暖，{最高站} {max} m 潮差最大。`
  - 8 月追加：年轮/潮线/温潮 ` 盐田站 8 月缺测，湾均按 5 站计。`；潮历/潮位 ` 盐田站 8 月缺测。`
- **图表描述** `#chart-desc`：`<视图名>视图 · m 月：<insight>` + 选中时 ` 已选<站名>。` + ` 键盘：方向键切月，1–5 切视图，空格播放或暂停，Esc 取消选中。`
- **Tooltip**（5 行，`\n` 分隔；缺测标记不触发）：
  `{站名} · {m} 月` / `月最大潮差 {range} m（{±x.xx}）` / `最高潮位 {high} m · 最低潮位 {low} m` / `海水均温 {sst} ℃ · 大潮 {spring} 天` / `风暴潮 {storm} 次 · 有效观测 {valid_days} 天`。例：北岬站 9 月 → `北岬站 · 9 月\n月最大潮差 4.86 m（+0.80）\n最高潮位 5.36 m · 最低潮位 0.50 m\n海水均温 26.2 ℃ · 大潮 7 天\n风暴潮 2 次 · 有效观测 30 天`。
- **站点档案**：`data-station` = 选中站或默认 `s1`；`station-chip` = `已选中` 或 `年均领跑`；展示站名、代码（`S1`…`S6`）、`位置 · 类型 · 底质`、手记、六项指标（年均潮差 / 年最大潮差（月份） / 最高潮位（月份） / 最暖站月（月份） / 大潮天合计 / 风暴潮合计）、`有效观测 N 个月 · 无缺测` 或 `有效观测 11 个月 · 8 月缺测`。
- **图例**：6 个按钮（站序），显示站点色点、站名、年均潮差（如 `外海站 4.07`）；`aria-pressed` 与 `.is-active` 同步。

### 4.7 动效与播放

- 视图切换 600ms、月份切换 480ms、选中站点 260ms、点击标记 280ms（可同时改月与选站），easeOutCubic；`body[data-animating]` 在过渡中 `"true"`、收束 `"false"`；`body[data-view]/[data-month]/[data-station]` 立即更新。
- 打断：从当前插值帧继续；新目标收束后几何 = 目标布局；空闲后无残留 rAF / 定时器；尺寸变化时取消动画并瞬时重排到目标。
- 播放：1× 1600ms、2× 800ms、0.5× 3200ms/月；12 月 → 1 月；暂停即时停；播放中手动改月重置计时（改视图不重置、切速度即时重置）；`play-toggle` 文案 `▶ 播放` / `⏸ 暂停`，`aria-pressed` 与 `body[data-playing]` 同步。
- 减少动态：所有切换 0ms；播放固定 1600ms/月；不出现 `data-animating="true"`。

### 4.8 URL、复制与导出契约

- **URL**：规范顺序 `view`、`month`、`station`；`station` 缺省不写；加载/`hashchange` 解析；非法项逐项回退（view→ring、month→9、station→无）；`replaceState` 写规范 hash，不新增历史；非法值回退后写回规范 hash；多余键丢弃。
- **复制**：写入 `location.href`；成功 `link-status` = `链接已复制`；失败 `复制失败，请手动复制：<URL>`；失败不得产生未处理 Promise 拒绝或 console.error。
- **导出 SVG**：`viewBox="0 0 1200 840"`、`width="1200"`、`height="840"`；含 `<title>`、`<desc>`、报头、`一湾潮水`、`2026 鹭湾潮汐年鉴`、`当前视图：<视图名> · <m> 月[ · 已选<站名>]`、KPI 摘要（4 项）、当前视图静态层、月带/月楔/缺测格（按当前视图）、折线（仅潮线，选中站 3.2 / 其余 1.9，其余 0.26）、**仅 71 个可见标记**（缺测标记不导出）、潮历数字（潮历且 cellW≥46）、6 站图例、来源行与「虚构」声明；无脚本/图片/外链/`foreignObject`/`xlink`；仅 `xmlns` 一个 `http` 字符串。文件名 `egret-bay-tide-2026-<view>-m<month>.svg`；`export-status` = `已导出 SVG：<文件名>`。
- **导出 CSV**：列序 = `站点, 站点代码, 月份, 最高潮位(米), 最低潮位(米), 月最大潮差(米), 海水均温(℃), 大潮天数, 风暴潮次数, 有效观测天, 大潮日占比(%), 潮差距平(米)`；行序 = 月份升序 → 站点顺序；72 数据行；UTF-8 BOM + CRLF + 全字段引号；缺测行 = `"盐田站","s4","8","","","","","","","0","",""`；文件名 `egret-bay-tide-2026.csv`；`export-status` = `已导出 CSV：<文件名>`。
- **数据表**：默认收起；`table-toggle` 文案 `展开数据表` / `收起数据表`，`aria-expanded` 与 `hidden` 同步；caption 含 `72 条站月记录` 与 `缺测`；表头 `scope="col"`；72 行 × 12 列，空字段显示 `—`，缺测行加 `.is-missing`；仅表格容器横向滚动。

### 4.9 DOM 契约（验收自动化依赖）

- 根：`body[data-view][data-month][data-station][data-animating][data-playing][data-ready]`（无选中站时 `data-station=""`；`data-ready="true"` 表示初始化完成）。
- 图表：`svg#chart[data-testid="chart"]`（`role="img"`、`tabindex="0"`、`aria-labelledby="chart-heading"`、`aria-describedby="chart-desc"`），`viewBox="0 0 W H"`、`width=W`、`height=H`；层：`#static-layers`（`[data-testid="static-<view>"]`）、`#band-layer`（`month-band`、`month-wedge`、`missing-ghost`）、`#line-layer`、`#mark-layer`、`#label-layer`。
- 标记：`path[data-testid="mark"][data-key][data-station][data-month][data-cx][data-cy][data-w][data-h][data-r][data-rot][data-opacity][data-fill-opacity][data-visible][data-selected][data-missing]`；`fill` = 站点色；`stroke`/`stroke-width` = 选中态；缺测 `pointer-events="none"`。
- 折线：`path[data-testid="station-line"][data-station][data-points][data-selected]`；`opacity`、`stroke-width`、`d`（`M/L`，缺测断为多段）。
- 月带：`rect[data-testid="month-band"]`（`x/y/width/height/opacity`）；月楔：`path[data-testid="month-wedge"][data-angle]`；缺测格：`g[data-testid="missing-ghost"][data-visible]`（内含 `rect` 与 `text`「缺测」）；潮历数字：`text[data-testid="cell-label"][data-key][data-visible]`；`month-wedge` 的 `d` 含 `A`（圆弧）。
- 视图 tab：`[data-testid="view-tabs"]`（`role="tablist"`）内 5 个 `[data-testid="view-tab"][data-view]`（`role="tab"`、`aria-selected`、`aria-controls="chart"`、`tabindex` roving）。
- 月份：`[data-testid="month-group"]`（`role="radiogroup"`、`aria-label="选择月份"`）内 12 个 `[data-testid="month-btn"][data-month]`（`role="radio"`、`aria-checked`、roving）。
- 图例：`[data-testid="legend"]`（`role="group"`）内 6 个 `[data-testid="legend-item"][data-station]`（`aria-pressed`）；播放：`[data-testid="play-toggle"]`（`aria-pressed`）、`[data-testid="speed-select"]`（值 `0.5/1/2`）。
- 读数：`chart-title`、`view-eyebrow`、`view-subtitle`、`view-hint`、`insight`、`live-status`、`chart-desc`、`kpis`、`kpi-<key>`、`station-detail`（`data-station`）、`station-chip`、`tooltip`（`hidden` 切换）。
- 导出/分享：`export-svg`、`export-csv`、`copy-link`、`link-status`、`export-status`。
- 数据表：`table-toggle`（`aria-expanded`、`aria-controls="data-table-wrap"`）、`data-table-wrap`、`data-table`、`table-caption`。

### 4.10 响应式与无障碍

- 断点：`> 1140px` 两栏（主栏 + 320px 侧栏，KPI 6 列）；`≤ 1140px` 单栏、侧栏两列、KPI 3 列；`≤ 900px` 报头换行；`≤ 720px` 手机版式：KPI 2 列 × 3 行、月份 6×2、侧栏单列、`btn/tab/month/legend/select` 最小高度 38px。任何视口 `document.documentElement.scrollWidth == window.innerWidth`；数据表仅 `.table-scroll` 内横滚；图表不越界；紧凑刻度与静态层字号 ≥ 10px。
- 跳过链接 → `#main`（聚焦并滚动，**不改变 hash/状态**）；`:focus-visible` 2px 朱砂描边；`prefers-reduced-motion` 生效；`aria-live="polite"` 的 `live-status`、`link-status`、`export-status`；数据表 caption 与 `scope="col"`；全部按钮原生可 Tab。

### 4.11 性能与范围外

- 72 标记 + 6 折线 + 5 静态层；动画只用 rAF；600ms 内收束；快速连点不产生重复标记或残留定时器；控制台零 error / pageerror；零外部请求。
- 不接后端 / 数据库 / 账号 / 多用户 / 爬虫；不接第三方图表或动画库、外部字体、图片、CDN；不做浅色/深色切换（本作品固定纸本浅色）、多语言、原生 App、地图；不替换真实海域或真实观测；不要求 Docker / 云 CI（本机离线 Chromium 等价实跑即可）。

## 交付与自测（给做题者）

- 交付一个仓库/目录：`index.html`、样式、脚本、数据、`README.md`（运行方式 + 口径 + 自测命令）；建议附 `tests/`（独立复算 + 离线 Playwright）与 `evidence/`（实跑输出、截图、导出样例）。
- 运行环境：任意近期桌面 Chromium，`file://` 直接打开；零构建、零网络、零环境变量；不要求 Docker/CI。
- 自测建议：`python -m pytest -q`（或等价脚本）；对 §4 的每条契约给出可核对断言；证据写明环境与未验证范围。
- 素材与代码须原创/可追溯；授权需覆盖 AI 模型训练、评测与改写加工；不得含真实数据、凭证、隐私或无权交付的第三方内容。

## 验收方式（客户 / 验收方）

1. 四部分齐全（本 brief、`input/`、参考成品、rubric）并在一个目录/仓库。
2. 参考成品在干净环境可启动运行、与原始需求逐条对应、达可交付水准。
3. `rubric.md` 对视觉、功能、定量结果各有可判定的「是 / 否」条件，并有反例与验收原文对照。
4. 附素材来源与授权说明（覆盖训练并允许改写）。
5. 属「图表切换过渡 · Visual Coding SVG 与动画 · 专家」场景与题型，不与其他单重复。
