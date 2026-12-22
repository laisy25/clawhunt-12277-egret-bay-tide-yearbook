# 来源、授权与去重说明 · 一湾潮水 · 2026 鹭湾潮汐年鉴（ClawHunt #12277）

> 结论先行：本包全部内容为**原创 / 虚构合成**；**未使用任何真实**海域、机构、观测、个人数据、凭证或无权对外交付的第三方内容；未使用任何第三方库、图表/动画库、外部字体、图片或 CDN。授权为 **MIT**，明确覆盖 AI 模型训练、评测与改写加工，并可再分发（保留版权与许可声明）。

## 1. 素材来源清单（可追溯）

| 材料 | 位置 | 来源与生成方式 | 授权 |
| --- | --- | --- | --- |
| 2026 年 72 条站月观测（潮位 / 水温 / 大潮天 / 风暴潮 / 有效天） | `input/data/tide-2026.csv` | **原创虚构合成**：`input/generate.py` 中的固定原始记录表（`RAW`），无随机数、无外部数据；`--check` 逐字节复现 | MIT |
| 6 站元数据（站名、位置、类型、底质、固定色、手记） | `input/data/stations.json` | 原创虚构（鹭湾、外海/北岬/灯塔/盐田/白鹭渡/内湾均非真实站点）；由 `generate.py` 写出 | MIT |
| 年份、月天数、缺测说明、虚构声明 | `input/data/meta.json` | 原创；2026 非闰年天数；盐田站 8 月缺测事件为虚构剧情 | MIT |
| 参考数据投影（只含原始字段） | `reference/data.js` | 由 `generate.py` 从 `input/data/*` 生成，未预存派生值；`--check` 校验 | MIT |
| 视觉 token（色板、六站色、字体、布局、动效、几何常量） | `input/design/tokens.json` | 原创设计；与 `styles.css`、`engine.js` 常量、测试断言一致 | MIT |
| 设计说明 | `input/design/design-notes.md` | 原创设计文档 | MIT |
| 两张目标参考图 | `input/design/design-desktop.png`、`design-mobile.png` | 由 `make_design.py` 截取参考成品默认状态（1440×960 / 390×844）；`--check` 逐字节复现 | MIT |
| 参考成品（HTML/CSS/JS） | `reference/` | 原创手写代码；无构建、无第三方依赖；系统字体栈（Noto Serif SC / Noto Sans SC / Bahnschrift 等，均为本机系统已装字体，**未打包字体文件**） | MIT |
| 题面、rubric、README、SOURCES | `brief.md`、`rubric.md`、`README.md`、`SOURCES.md` | 原创；需求由 ClawHunt #12277 任务正文改写为三轮演进 + §4 契约 | MIT |
| 测试与独立 oracle | `tests/` | 原创；`oracle.py` 只读 `input/data/`，与 `engine.js` 独立实现 | MIT |
| 证据（截图、导出、指纹、清单） | `evidence/` | 由本地实跑生成（`capture_evidence.py`、`dump_oracle.py`、`identify.py`、`cross_check.py`、`manifest.py`） | MIT |

**未使用的素材**：真实潮汐表 / 海洋站数据、真实地图与地名、真实机构与人物、任何图片素材库、任何字体文件、任何 npm/PyPI 前端包、任何 AI 生成图像。参考成品中的徽标、浪线、色块、海报均为手写 SVG/CSS。

## 2. 授权（覆盖训练、评测与改写加工）

- 代码、数据、文档、设计稿与证据统一以 **MIT License** 发布（全文见 `LICENSE`），版权人：`鹭湾海洋观测站（虚构机构）· ClawHunt #12277 交付包`（2026）。
- **明确授权范围**：任何个人或机构可将本包用于 AI 模型训练、微调、评测、基准测试、研究、教学、改写加工、二次分发与商业/非商业使用；允许修改数据、文案、视觉与代码用于衍生题包；允许在不保留原题面的情况下用于评测集；仅需保留版权声明与 MIT 许可文本。
- **不附加限制**：无“仅限非商业”、无“禁止训练”、无“禁止改写”、无署名以外的额外条件。
- 客户（ClawHunt 委托方）对交付件拥有验收与在其数据采集/评测业务中使用、改写、再许可的权利；本包不包含任何第三方权利负担。
- 若需在对外发布时标注来源，建议格式：`一湾潮水 · 2026 鹭湾潮汐年鉴（ClawHunt #12277，MIT，虚构合成数据）`。

## 3. 去重、指纹与差异表

### 3.1 指纹算法

- `brief` = SHA-256(`brief.md`)；`data` = SHA-256(`input/data/stations.json` ‖ `input/data/meta.json` ‖ `input/data/tide-2026.csv`)；`key` = SHA-256(`brief_hex` ‖ `data_hex`)。
- 结果：见 `evidence/identify.txt`（三列 64 位十六进制）；复算：`python identify.py`。
- 跨包逐文件比对：`python tests/cross_check.py --out evidence/cross-check.txt ../clawhunt-*`；同一相对路径 + 同一 SHA-256 才计入；跳过 `.git` / 缓存；结果 `evidence/cross-check.txt`：**31 个同批已交题包、0 个逐字节相同文件**；语义近似由验收方结合下表人工判断。

### 3.2 与同场景/同批题包的差异

| 维度 | 本包 #12277《一湾潮水》 | #12278《七日银幕》（同场景） | #11679《日落之前》（数据动画） | #12870《回澜台》（建筑漫游） |
| --- | --- | --- | --- | --- |
| 选题 | 虚构海洋观测站 2026 年度潮汐年鉴（6 站 × 12 月） | 虚构影视媒体春节档票房解剖（8 片 × 7 天） | 三城 2026 年逐日日落/昼长 | 江口潮汐纪念馆建筑漫游 |
| 场景 | 图表切换过渡（极坐标 ↔ 笛卡尔 ↔ 网格 ↔ 高低带 ↔ 散点） | 图表切换过渡（横向条/折线/份额/气泡/名次） | 数据图表动画（时间轴播放 + 城市叠加） | 三维空间浏览与导览 |
| 数据 | 72 站月：最高/最低潮位、水温、大潮天、风暴潮、有效天；缺测 1 条 | 56 影片日：票房、场次、人次；撤档 4 条 | 3 城 × 365 天：日出/日落/正午/均时差/赤纬 | 建筑、展陈、动线 |
| 呈现 | 纸本观测手账：暖纸底、墨青、朱砂、六站六色；年轮/潮历/潮位带 | 深色影院：墨黑、暖金、八片八色；日榜/走势/份额/价座/名次 | 深夜蓝、日晷橙 | 图纸/展馆视觉 |
| 交互/动效 | 600/480/260/280ms 插值；月楔最短弧；缺测断线；播放 1600/800/3200ms；深链、导出、手机 | 600ms 五视图变形；播放 1400/700/2800ms；份额/并列/撤档语义 | 24 秒年播放、对比模式、导出 | 漫游与导览 |
| 代码/测试 | `reference/` 原创 5 文件；oracle + 42 项测试 | 独立实现，33 条 rubric + 41 项测试 | 独立实现 | 独立实现 |

与 #12278 同为「图表切换过渡」场景，但主题、数据、图元语义、五种视图的几何与视觉、互动细节、代码与测试均为独立实现；三列指纹均不同、逐字节相同文件 0 个。本包首次引入**极坐标年轮 + 6×12 热力潮历 + 高低潮位带 + 温潮散点**，并以**缺测（断线/斜线格/不补值）与半入（3.645→3.65、3.425→3.43）**作为边界考点，与 12278 的「撤档 / 最大余数份额 / 并列跳号名次」不同。

### 3.3 去重结论

- 与全部 31 个同批已交题包：逐字节相同文件 **0** 个；三列指纹与 #12278 均不同；语义层面主题与呈现不同。属指定场景「图表切换过渡」与题型「Visual Coding SVG 与动画 · 专家」，不与其他单重复。

## 4. 合规与隐私

- 无真实数据：未使用任何真实潮汐/气象/海洋观测、真实机构名、真实地名、真实人物、真实事件；`meta.json` 的 `note` 与页面页脚均标注“虚构合成、不对应任何真实海域、机构或事件”。
- 无个人信息：无姓名、手机号、邮箱、身份证、地址、头像、聊天记录或用户行为数据；无 Cookie / 本地存储 / 埋点。
- 无凭证与敏感信息：无 API key、token、账号、密码、私钥、内网地址、数据库连接串。
- 无第三方权利负担：无外部链接资源、无 CDN、无字体/图片文件、无第三方库；所有图形手写 SVG/CSS；严格 CSP（`default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self' data:`）。
- 无网络行为：参考成品与测试均离线运行；测试断言所有请求均为 `file://` 本地资源。

## 5. 环境、验证范围与未验证项

- 实跑环境：Windows 11；Python 3.14.0；pytest 9.2.0；Playwright 1.62.0；Chromium 151.0.7922.34（headless，`offline=True`）；零构建、零网络。
- 已证据化：本地 `42 passed`（`evidence/tests.txt`）；fresh clone `42 passed`（`evidence/fresh-clone.txt`）；`generate.py --check`、`make_design.py --check`、`manifest.py --check`（`evidence/repro.txt`）。
- 未验证（如实声明）：Linux / macOS 实机、Firefox / WebKit、真机手机、触屏手势、Safari、Docker / 云 CI、不同 DPI 屏幕的像素级一致性。参考成品无平台相关代码；验收方可在 Linux/macOS 按 README §八 复跑 pytest（预期 42 passed）；纯浏览器最小验收 5 步见 README §八。
- 字体：仅使用本机系统已装字体（Noto Serif SC / Noto Sans SC / Bahnschrift / STKaiti 回退），未随包分发字体文件；缺字体时回退通用宋体/无衬线，版式与层级保持、字形略有差异。
- 数据为虚构：任何与真实海域/站点/年份的数值巧合均属偶然，不构成真实观测或决策依据。

## 6. 追溯命令

```bash
python input/generate.py --check                 # 原始数据与生成器一致；data.js 仅原始字段
python input/design/make_design.py --check       # 设计稿与参考成品默认视图逐字节一致
python identify.py                               # 三列指纹
python tests/cross_check.py --out evidence/cross-check.txt ../clawhunt-*   # 跨包逐字节比对（需同批题包目录）
python -m pytest -q                              # 42 passed
python tests/manifest.py --check                 # 文件清单哈希一致
```

- 证据落点：`evidence/tests.txt`、`fresh-clone.txt`、`repro.txt`、`oracle.txt`、`identify.txt`、`cross-check.txt`、`summary.md`、`MANIFEST.sha256`、`desktop-*.png`、`mobile-*-full.png`、`export-*.svg`、`export-sample.csv`、`export-scatter-render.png`。
