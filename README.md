# 高中数学压轴题 · 限时思路训练（压轴思路）

把高中数学压轴题做成「限时思路训练」小游戏：随机抽题 → 按题目难度倒计时 → 用语音（或文字）说出解题思路 → AI 判分（0–100 分、档位、评语、命中点、缺失点）→ 判分后才展示参考答案与解析（高考真题附开源作者完整解析；各地新高考模拟卷压轴题附公开参考答案与解析）。

- 面向：备战高考的高中生、数学老师
- **公开网站（GitHub Pages 静态版）**：https://hefulong1017.github.io/math-idea-trainer/ ，源码仓库：https://github.com/hefulong1017/math-idea-trainer
- 形态：原生 ES Modules 单页应用 + 极简 FastAPI 后端（同源托管静态页面与 `/api`）；同一套前端可构建为**纯静态站点**发布到 GitHub Pages
- 两种运行方式：
  - **本地完整版**：`start.bat` 启动 FastAPI，支持后端代理 AI、网页导入题库、后端 ASR；
  - **GitHub Pages 公共静态版**：`site/` 目录托管在 GitHub Pages，无需服务器；题库走静态 JSON，AI 由用户在设置页填写自己的火山方舟（豆包）API Key 后浏览器直连，语音用浏览器自带 Web Speech。详见 [docs/GitHub-Pages部署.md](docs/GitHub-Pages部署.md)。
- 默认 AI：**火山方舟（豆包）API**（OpenAI 兼容 Chat Completions，`https://ark.cn-beijing.volces.com/api/v3` / `deepseek-v4-1-flash-261214`），模型为 **DeepSeek V4.1 Flash**，默认最高思考强度 `reasoning_effort=max`，请求超时 180 秒
- 数据：JSON 分片题库（按「年份-题型」拆分），首页只读索引，按需加载分片

> 真实性声明（2026-12 最新口径）：已**删除全部 AI 生成题（原 9070 道）**，当前题库共 **1198 道，全部为公开来源可追溯的真实试题**：**930 道高考真题**（2016–2026，整理自开源项目 [LightYourJourney/gaokao-math-latex](https://github.com/LightYourJourney/gaokao-math-latex)，CC BY 4.0，附原文链接与「解析为开源作者独立推导、非官方标准答案」说明）+ **268 道各地新高考模拟卷压轴题**（2021–2027 届，取一模/二模/联考/调研/质检等试卷末两题；其中 118 道整理自高考直通车公开文章 OCR 文本并全部转为 Markdown+LaTeX；150 道取自开源整理仓库 cheng-bai 的上海模拟卷与上海高三校测题 Markdown+LaTeX，含 2024 一模/二模 24 道、2025 一模/二模与 2026 二模 86 道、2026 一模汇编 23 道、2025–2026 学年校测汇编 17 道）。不编造来源、不冒充真题；全部题干与解析由内置 KaTeX 以 TeX 排版并通过逐题 KaTeX 校验（0 错误）。明细见 `data/questions/mock_import_report.json` 与 `docs/模拟压轴题导入说明.md`。下文历史章节中提到的旧「10000 题 / AI 生成题」口径为上一版记录，已作废，以本声明为准。

---

## 1. 快速开始（Windows）

环境要求：Windows 10/11，Python 3.10+（开发与测试环境为 Python 3.13），推荐 Edge 或 Chrome 浏览器。

1. 进入 `math-idea-trainer` 目录，双击 `start.bat`。
   - 首次运行会把 `.env.example` 复制为 `.env`；
   - 检查 `python` 与依赖，缺失时自动 `pip install -r backend\requirements.txt`；
   - 读取 `.env` 的 `APP_PORT`（默认 8000），弹出浏览器打开 `http://127.0.0.1:8000`。
2. 不配 API Key 也能启动：题库浏览、筛选、抽题、倒计时、语音本地识别与本地纠错、错题本、统计、导入题库、设置都可以用；只有 **AI 判分 / LLM 纠错 / 演示模式 / AI 补充方法 / 后端 ASR** 会提示「AI 服务未配置」。
3. 要让 AI 判分工作，二选一配置 API Key：
   - **方式 A（推荐）**：编辑项目根目录 `.env`，填入 `AI_API_KEY=sk-...`，重启 `start.bat`。Key 只留在后端，不会下发到浏览器。
   - **方式 B**：页面「设置」里填写 API Key / Base URL / 模型名，保存在本机浏览器 `localStorage`，请求时随请求体经后端代理转发；不上传到其它第三方。公共电脑用完请清空。

手动启动（等价于 `start.bat`）：

```bat
cd /d <项目路径>\math-idea-trainer
pip install -r backend\requirements.txt
python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

然后打开 `http://127.0.0.1:8000`。麦克风需要安全上下文：`http://127.0.0.1:8000` 与 `http://localhost:8000` 都属于安全上下文，可直接用语音；局域网 IP（http）不行，手机访问需用 HTTPS 或 `localhost` 转发。

**关于 `python -m http.server`**：本应用前端默认走同源 `/api`（题库索引、抽题、判分、纠错等），FastAPI 是必需的。直接对 `frontend/` 用 `python -m http.server` 只能打开静态壳子（会提示「无法连接后端服务」），**不能完成练习**；请用 `start.bat` 或 `uvicorn` 启动。若要用纯静态服务器打开完整功能，请用下面的静态构建版 `site/`。

### 1.1 公共网站：GitHub Pages 静态版

项目内置静态构建脚本，把前端、词表和题库打包成不依赖后端的 `site/`：

```powershell
python scripts\build_static_site.py          # 生成 site/（会先清空旧 site/）
python -m http.server 8765 --directory site  # 本地预览静态版
# 浏览器打开 http://127.0.0.1:8765/
```

静态版与本地完整版的差异：

- 题库：浏览器直接读 `data/questions/index.json` 与分片，筛选、随机、分页、判分前不渲染答案等行为一致；
- AI 判分 / LLM 纠错 / 演示 / 补充方法：**浏览器直连**用户在「设置」页填写的 OpenAI 兼容接口（默认火山方舟（豆包）API `https://ark.cn-beijing.volces.com/api/v3` / `deepseek-v4-1-flash-261214`，默认 `reasoning_effort=max` 最高思考强度），API Key 只保存在用户本机 `localStorage`，不经过任何中转服务器；不填 Key 时仍可刷题、计时、本地纠错、错题本与统计，判分时给出中文提示；
- 语音：只用浏览器自带 Web Speech API（Chrome / Edge，HTTPS 或 localhost 下可用）；后端 ASR 开关在设置页禁用并说明；
- 不支持在网页内导入题库（无后端可写），请用本地完整版导入或 `scripts/import_bank.py` 后重新构建、推送；
- 公开站点地址：`https://hefulong1017.github.io/math-idea-trainer/`（源码仓库 `https://github.com/hefulong1017/math-idea-trainer`，`gh-pages` 分支托管 `site/`；发布步骤、REST API 推送方式、验证清单与限制见 [docs/GitHub-Pages部署.md](docs/GitHub-Pages部署.md)）。

---

## 2. 目录结构

```text
math-idea-trainer/
├─ frontend/
│  ├─ index.html                 # 单页入口（引用 css/style.css、js/app.js）
│  ├─ assets/logo.svg
│  ├─ css/style.css              # 设计系统、响应式、深色模式、圆环/图表样式
│  └─ js/
│     ├─ app.js                  # 路由与全部页面渲染/交互（首页/做题/结果/错题/统计/设置/演示）
│     ├─ store.js                # 设置、计时规则、历史、错题本、统计、localStorage 持久化
│     ├─ ai.js                   # 后端 /api 封装（超时、中文错误、可重试标记）；静态模式分流到 static_backend.js
│     ├─ static_backend.js       # GitHub Pages 静态模式适配层（静态题库、本地筛选/随机、浏览器直连 AI）
│     ├─ speech.js               # Web Speech API 封装 + 后端录音上传 ASR
│     ├─ corrector.js            # 本地离线数学识别纠错引擎
│     ├─ mathfmt.js              # 题库纯文本 → LaTeX 自动转换 + KaTeX 渲染（题目/选项/答案/方法）
│     └─ ui.js                   # 转义、图标、toast、弹窗、格式化、下载等 UI 工具
│  ├─ vendor/katex/              # 内置 KaTeX 0.16.11（katex.min.js/css + fonts/，离线渲染 TeX）
├─ backend/
│  ├─ __init__.py
│  ├─ app.py                     # FastAPI：静态托管 + 题库接口 + AI 代理（判分/纠错/演示/补充方法/ASR）
│  ├─ bank.py                    # 题库索引/分片/筛选/抽题/导入校验/去重/分片写入
│  ├─ prompts.py                 # 判分/纠错/演示/补充方法/AI 补充示例 全部提示词
│  └─ requirements.txt
├─ data/
│  ├─ math_lexicon.json          # 数学词表：术语、易混词、口语符号、语气词
│  ├─ question_enrichment.json   # 原 20 道真实公开题的整理稿（人工对照页面校正）
│  ├─ sample_questions.json      # 52 道早期手写 AI 示例题（ai_generated=true, is_sample=true）
│  ├─ hard10000_report.json      # 10000 题扩库 / 替换后的汇总报告（题族配额/校验/分布）
│  ├─ raw_pages/*.txt            # 采集到的公开页面快照（审计溯源）
│  └─ questions/
│     ├─ index.json              # 首页唯一读取的索引：total / by_year / by_type / by_knowledge / by_origin / ...
│     ├─ 2016-单选.json … 2026-解答.json  # 按年份+题型分片（共 40 片，共 10000 题）
│     ├─ gaokao_import_report.json  # 910 道 2016–2026 高考真题导入报告（来源/CC BY 4.0/替换明细/分布）
│     ├─ _idmap.json / _collect_state.json
│     └─ collection_report.json  # 原 20 道公开题采集报告（历史审计文件）
├─ scripts/
│  ├─ collect_bank.py            # 联网采集公开试卷页 → 解析 → 去重 → 分片入库 → 报告
│  ├─ curate_real_questions.py   # 20 道真实题人工对照校正的整理脚本（可审计来源）
│  ├─ build_sample_bank.py       # 生成 52 道早期手写 AI 示例（含答案/3 种方法）
│  ├─ build_ai_hard_bank.py      # 生成 9928 道参数化原创题（非真题）并与原 72 道合并为 10000 题
│  ├─ gaokao_import/             # 2016–2026 高考真题：解析/筛选/清洗/KaTeX 自检/导入替换脚本（实际执行流程）
│  ├─ bank10000/                 # 71 个题族生成模块（common + 5 个主题模块）
│  ├─ import_bank.py             # 批量导入 JSON/CSV/Excel，逐条校验，--dry-run / --split
│  ├─ build_static_site.py       # 构建 GitHub Pages 纯静态站点到 site/（注入静态模式开关、打包题库分片与 KaTeX）
│  └─ generate_bank.py           # 无公开来源时的兜底：调用 LLM 生成题（标 AI 生成）
├─ site/                         # GitHub Pages 静态站点产物（由 build_static_site.py 生成，可整体推 gh-pages）
│  ├─ index.html                 # 注入 window.__MATH_STATIC_MODE__ = true（404.html 同内容，SPA 兜底）
│  ├─ .nojekyll / build_meta.json
│  ├─ css/ js/ assets/           # 前端副本（含 static_backend.js、mathfmt.js）
│  ├─ vendor/katex/              # KaTeX 脚本、样式与 60 个字体文件
│  └─ data/                      # math_lexicon.json + questions/index.json + 全部分片（10000 题）
├─ docs/
│  ├─ 架构与接口设计.md
│  ├─ 题库现状报告.md
│  ├─ 纠错测试用例.md
│  ├─ 验收测试清单.md
│  └─ GitHub-Pages部署.md        # 静态版原理、构建预览、REST API / git 发布、验证清单与限制
├─ logs/                         # 运行日志（app.log / collector.log；不入库）
├─ .env.example
├─ requirements.txt              # 指向 backend/requirements.txt
├─ start.bat
└─ README.md
```

---

## 3. 配置项（`.env`）

复制 `.env.example` 为 `.env` 后按需修改；`start.bat` 首次会自动复制。

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `AI_BASE_URL` | `https://ark.cn-beijing.volces.com/api/v3` | OpenAI 兼容接口地址（火山方舟 / 豆包，https，需在白名单内） |
| `AI_API_KEY` | 空 | 火山方舟 API Key；为空时 AI 功能返回 503 中文提示 |
| `AI_MODEL` | `deepseek-v4-1-flash-261214` | 模型名（DeepSeek V4.1 Flash 最新推荐版本） |
| `AI_REASONING_EFFORT` | `max` | 思考强度：`none` / `low` / `high` / `max`（最高） |
| `AI_TIMEOUT` | `180` | 单次上游请求超时秒数（最高推理较慢） |
| `ASR_BASE_URL` / `ASR_API_KEY` / `ASR_MODEL` | 空 / 空 / `whisper-1` | 可选后端语音转写（OpenAI `/audio/transcriptions` 兼容） |
| `ALLOWED_AI_HOSTS` | 内置 8 个常见域名 | 允许前端在设置页指定的 AI 域名白名单（逗号分隔，含 `ark.cn-beijing.volces.com`） |
| `RATE_LIMIT_*` | judge/chat/asr/demo/methods=10，correct=20，import=20（次/分钟） | 0 表示不限制；按客户端 IP 令牌桶限流 |
| `ALLOW_LOCAL_AI_FOR_TESTS` | `0` | 仅自动化测试用：为 1 时允许 `http://127.0.0.1/localhost` 指向 mock 服务 |
| `APP_PORT` | `8000` | `start.bat` 读取的端口 |
| `COLLECT_DELAY` | `1.5` | 采集脚本每次请求后的等待秒数 |

---

## 4. 题库：结构、来源与真实标注

### 4.1 统一 JSON 结构（字段名固定）

```json
{
  "id": "gk-2026-shenzhen2-19",
  "year": 2026,
  "region": "广东深圳",
  "exam": "2026年深圳市高三年级第二次调研考试（深圳二模）",
  "number": "19",
  "type": "解答",
  "difficulty": "压轴",
  "difficulty_stars": 5,
  "time_limit": null,
  "knowledge": ["数列", "不等式"],
  "stem": "题干全文（含小问、选项；公式用 $...$ 或 LaTeX）",
  "options": [],
  "answer": "答案或答案要点",
  "methods": [
    {"name": "方法名", "idea": "核心思想", "steps": ["关键步骤 1", "关键步骤 2"], "pitfalls": ["易错点"], "condition": "适用条件"}
  ],
  "ai_generated": false,
  "source_url": "https://app.gaokaozhitongche.com/newsexam/h/Eg6y6Zvw"
}
```

规则：

- `type` 只能是 `单选 | 多选 | 填空 | 解答`；`knowledge` 只能取 10 个固定标签：函数与导数、数列、三角与解三角形、平面向量、立体几何、解析几何、概率与统计、不等式、复数、集合与逻辑。
- 每题 `methods` ≥3 种；确实不足 3 种时须显式标 `"methods_limited": true`。当前 10000 道中：910 道高考真题精选题标 `methods_limited: true`（各 1 种来自公开来源的完整解析，不自动用 AI 补写其他方法）；其余 9090 道各 3 种方法。
- 可选附加字段：`origin`（`real_exam` / `ai_example`）、`is_sample`、`curation_note`、`generation_note`、`answer_note`、`answer_source`、`methods_limited`、`methods_ai_supplemented`、`source_title` 等。`ai_generated` 与 `source_url` 必须如实填写。
- 页面判定标签：`origin === "real_exam"` 或 `ai_generated === false` → 「真题 · 公开来源」；`ai_generated === true` 且 `origin === "ai_example"` → 「AI 生成题（非真题）」；LLM 额外补的方法带「AI 补充」标记（高考真题精选题不触发 AI 补充）。
- 排版：题干/选项/答案/方法中的公式可直接写 LaTeX（`$...$`、`$$...$$`、`\(...\)`、`\[...\]`），也可写纯文本数学（`x^2`、`√(...)`、`a_n`、`π`、`≥` 等），前端 `frontend/js/mathfmt.js` 会自动转 LaTeX 并由内置 KaTeX 渲染。

### 4.2 三类数据（当前状态）

| 类别 | 数量 | 标记 | 来源 |
| --- | --- | --- | --- |
| 真实公开题（原 20 道） | 20 | `origin: "real_exam"`, `ai_generated: false`, 带 `source_url` | 4 份公开试卷页，每卷 5 题，来源见下 |
| 高考真题精选（2016–2026） | 910 | `origin: "real_exam"`, `ai_generated: false`, `methods_limited: true`, 带 `source_url` | 开源项目 `LightYourJourney/gaokao-math-latex`（CC BY 4.0）117 份「含解析」文档，按“较难/压轴”规则筛选；每卷来源链接精确到 GitHub 原文文件 |
| AI 生成题（非真题） | 9070 | `origin: "ai_example"`, `ai_generated: true`, `is_sample: true`, `source_url: ""` | 52 道 `build_sample_bank.py` 手写示例 + 9018 道 `build_ai_hard_bank.py` 参数化原创题（71 个题族），页面统一标「AI 生成题（非真题）」 |
| AI 补充方法 | 1 道 | `methods_ai_supplemented: true` | 原 20 道中的浙江五校第 8 题页面无解析，3 种方法由 AI 补充，题面与答案来自公开页 |

> 910 道高考真题精选题是 **高考真题，不是模拟卷**：公开渠道未找到可批量获取、公式完整且带解析的近十年模拟卷文字源。它们的解析为开源仓库作者独立推导（非官方标准答案），已在题面与结果页显著标注；我们仅清理了原文中少量自动核验痕迹（如“已纠正/程序复算”字样）与重复标点，不改动数学推导。高考真题精选题保留单解析（`methods_limited: true`），页面不会对其自动调用 AI 补写“多种思路”，避免混淆来源。

4 份真实公开试卷（均无需登录的公开页面）：

| 年份 | 地区 | 考试 | 题号 | URL |
| --- | --- | --- | --- | --- |
| 2026 | 广东深圳 | 深圳二模 | 7 / 11 / 16 / 18 / 19 | https://app.gaokaozhitongche.com/newsexam/h/Eg6y6Zvw |
| 2025 | 广东广州 | 广州一模 | 8 / 14 / 17 / 18 / 19 | https://app.gaokaozhitongche.com/newsexam/h/dgX1a52D |
| 2026 | 全国名校协作体 | 天域全国名校协作体高三 10 月联考 | 8 / 11 / 14 / 18 / 19 | https://app.gaokaozhitongche.com/newsexam/h/EMQ4LRBD |
| 2024 | 浙江 | 浙江五校联盟高三 3 月联考 | 8 / 11 / 14 / 17 / 19 | https://app.gaokaozhitongche.com/newsexam/h/2DZ3pJbM |

> 注意：天域 10 月联考第 19 题第 (2) 问页面参考答案 875 与按题面有序对求和口径复核所得 452 不一致，题库**同时保留两值并标注「存疑」**，不擅自改题；浙江五校第 8 题页面无解析，方法为 AI 补充（已标注）。页面上可能的 OCR 错漏均已人工对照页面整理并写入 `curation_note`。

### 4.3 分片与加载

- 索引：`data/questions/index.json`，含 `total`、`by_year`、`by_type`、`by_knowledge`、`by_origin`、`shards`（分片文件名与题数）、`years`、`regions`、`generated_at`、`schema_version`，**不含题面**。首页统计只请求索引。
- 分片：`data/questions/{year}-{type}.json`（如 `2024-解答.json`）。后端按需读取分片并缓存到内存（带 mtime 校验，文件被导入替换后自动失效）；`_idmap.json` 记录 `题目 id → 分片/位置`，详情与答案查询直接定位分片；列表接口分页返回摘要（默认 12 条/页，最大 50 条/页），首页列表支持翻页；前端不会一次拿到全量题面。
- 筛选：题型、知识点、年份、地区、数据来源（全部 / 仅真题 / 仅 AI 生成题）、关键词、优先做没做过的（随机抽题 `prefer_unseen: true`，并携带 `seen_ids` 做已做 id 集合，后端在未做过的题中优先抽取）。

### 4.4 脚本用法

**采集：`scripts/collect_bank.py`**

```bat
python scripts\collect_bank.py                 :: 默认：抓公开页（已抓过的页按断点跳过），解析、更新报告
python scripts\collect_bank.py --force         :: 忽略快照与断点，重新联网抓取
python scripts\collect_bank.py --offline       :: 不联网，只用 data\raw_pages 快照重新解析并刷新报告
python scripts\collect_bank.py --delay 2       :: 每次请求后延时 2 秒（默认 1.5 秒）
python scripts\collect_bank.py --limit 5       :: 只处理前 5 道（调试）
python scripts\collect_bank.py --use-llm       :: 解析不足 3 种方法时调用 LLM 补充（标 AI 补充）
python scripts\collect_bank.py --no-write      :: 只抓取校验，不写题库
```

- 实现：`requests` 带浏览器 UA + `BeautifulSoup` 解析公开页内嵌 JSON/HTML；默认延时 1.5 秒；不绕过登录/付费墙。
- 流程：抓取页面 → 提取题号/题干/选项/答案/解析 → 转成统一结构 → 题干相似度（≥0.94）+ id 去重 → 过滤无答案/题干过短/无文字截图题（写入 `skipped`）→ 自动估算 `difficulty_stars` 与 `time_limit` → 写 `data/raw_pages/` 快照、更新 `_collect_state.json`（断点）与 `collection_report.json`。
- 当前 `SEEDS` 为 4 个公开试卷页；要扩大采集，在 `collect_bank.py` 顶部 `SEEDS` 追加公开页面 URL（并确认站点结构与解析器匹配）即可，脚本内置解析器针对「高考直通车」试卷页结构；其它站点需按其 DOM 扩展解析函数。
- 断点续跑：`_collect_state.json` 记录已处理 URL 与已入库 id；`--force` 重置。

**整理真实题：`scripts/curate_real_questions.py`**

把 20 道真实题逐题对照公开页校正后写入 `data/question_enrichment.json`，并生成 3 种方法（1 道页面无解析的调用 AI 补充标注），记录 `curation_note` 与存疑说明。它是数据审计入口：每道题的题干、答案、来源 URL、加工说明都在此文件中。

**导入：`scripts/import_bank.py`**

```bat
python scripts\import_bank.py data\my_questions.json --dry-run          :: 只校验，不写入
python scripts\import_bank.py data\my_questions.json --split            :: 校验后按年份+题型分片写入并重建索引
python scripts\import_bank.py data\my_questions.json --split --replace  :: 同 id 覆盖更新
python scripts\import_bank.py data\my_questions.json --split --no-dedupe-stems  :: 只按 id 去重，不做题干相似去重
python scripts\import_bank.py a.json b.csv c.xlsx --report report.json  :: 多文件导入并输出报告
python scripts\import_bank.py --template                                 :: 生成 data\import_template.csv
```

- 支持 JSON（单题对象或数组）、CSV、Excel（`.xlsx`，`openpyxl`）。CSV/Excel 中 `options/steps/methods/knowledge` 可用 JSON 字符串或 `|` 分隔。
- 校验：`id/type/stem/answer/methods` 必填、`type` 合法、`knowledge` 合法、`methods` ≥3（或 `methods_limited: true`）、重复 id 去重。
- **默认题干相似去重阈值为 0.94**：参数化孪生题可能被误判为重复；批量导入自编题集时如确认不是重复，可加 `--no-dedupe-stems`（本项目的 52 道示例即如此入库）。
- 页面首页的「导入题库」走 `/api/questions/import`（与脚本共用 `bank.import_bytes`，同样支持 `.json/.csv/.xlsx`、≤5MB；先「校验」再「导入」，校验会列出逐行错误明细，不改题库）。网页上传使用默认去重（题干相似 ≥0.94 视为重复）；需要关闭题干去重或批量处理大文件时用命令行脚本。

**兜底生成：`scripts/generate_bank.py`**（无公开题可采时）

```bat
python scripts\generate_bank.py --count 10 --type 解答 --knowledge 函数与导数 --stars 4 --out data\generated_questions.json
python scripts\generate_bank.py --count 4 --dry-run
```

需要 `.env` 已配置 `AI_API_KEY`；未配置时会中文提示并以退出码 2 结束。生成题全部标 `ai_generated: true`、`origin: "ai_generated"`、`exam: "AI 生成"`，页面显示「AI 生成」标签，不冒充真题。生成后用 `import_bank.py --split` 入库。

**示例题库生成：`scripts/build_sample_bank.py`**：生成 `data/sample_questions.json`（52 道，覆盖 4 种题型、3/4/5 三个难度星级、9 个知识点标签；缺的「集合与逻辑」由 2 道真题覆盖，全库合计覆盖全部 10 个标签）。

**10000 题扩库与高考真题替换：`scripts/build_ai_hard_bank.py` + `scripts/gaokao_import/`**

```bat
python scripts\build_ai_hard_bank.py     :: 生成 9928 道参数化原创题（非真题），与原 72 道合并为 10000 题并重建索引
:: 再用 scripts/gaokao_import/ 导入 910 道 2016–2026 高考真题精选并替换 910 道较容易的 AI 题（总数保持 10000）
python scripts\build_static_site.py      :: 重建 site/（含 KaTeX 与 10000 题分片）
```

- 题族位于 `scripts/bank10000/`（`common.py` + `topics_func_seq.py` / `topics_trig_vector.py` / `topics_geometry.py` / `topics_prob_ineq.py` / `topics_complex_logic.py`，共 71 个题族），离线运行、不调用网络或 LLM。
- 生成 9928 道新题全部写入 `id` 前缀 `ai-hard10000-`，统一标注 `ai_generated: true`、`origin: "ai_example"`、`is_sample: true`、`region: "AI 生成"`、`exam: "AI 生成压轴题（非真题）"`、`source_url: ""`，并带 `curation_note` / `generation_note` / `answer_source` 说明。
- 脚本幂等：重复运行会先剔除已有 `ai-hard10000-*` 题再重建；首次运行前会备份原 72 题。纯扩库阶段题型为 单选 3200 / 多选 1600 / 填空 2400 / 解答 2800，每题 3 种方法。
- **高考真题替换后（当前线上口径）**：删除 461 道 3 星 AI 题 + 449 道最短的 4 星 AI 题，新增 910 道 2016–2026 高考真题精选；总数仍为 10000，题型 单选 2607 / 多选 1638 / 填空 2452 / 解答 3303；来源 真实公开题 930 / AI 非真题 9070。流程与脚本说明见 [docs/高考真题导入说明.md](docs/高考真题导入说明.md)，明细报告见 `data/questions/gaokao_import_report.json`。
- 详细分布与质量修复记录见 `docs/题库现状报告.md` 与 `data/hard10000_report.json`。

---

## 5. 计时规则

- **自适应模式（默认）**：每题优先用题库的 `time_limit`（秒）；为空则按规则推算：
  `建议时长 = 基准时长[题型] × 难度系数[difficulty_stars]`
  - 基准：单选 60 / 多选 75 / 填空 75 / 解答 120 秒；
  - 系数：3★ = 0.8，4★ = 1.0，5★ = 1.3；
  - 两者均可在「设置」里修改。
  - 当前 9070 道 AI 生成题都显式填了 `time_limit`（按题型基础时长 × 难度系数生成：单选 60s、多选/填空 75s、解答 120s；3★×0.8、4★×1.0、5★×1.3）；20 道原公开题（5★）与 910 道高考真题精选（4★/5★）`time_limit` 为空，按规则推算（如 4★解答 120 秒、5★单选 78 / 多选 98 / 填空 98 / 解答 156 秒）。
- **固定时长模式**：设置里开启后所有题统一用 `fixedDuration`（10–1800 秒，默认 120）。
- 开始前可在时长卡片手动 ±10 秒或直接输入调整（10–1800 秒），调整值会保留到本题开始；开始后不能再改初始时长。
- **加时**：作答中点「加时 +30 秒」，次数 `extraTimeCount`（默认 2，可在设置改 0–10），每次秒数 `extraTimeSeconds`（默认 30，5–300）。用完禁用；记录 `extended_count` 与实际 `extra_seconds`。
- **时间到**：
  - `timeUpAutoSubmit = true`（默认）：停止识别并自动提交当前文本；若文本为空或不足 10 字，进入结果页显示「时间到，未作答」，不判分、不展示正确思路；若有文本（≥10 字），用**本地纠错后**的文本直接判分（不再弹 LLM 纠错确认窗，保证自动提交不卡住）。
  - `timeUpAutoSubmit = false`：停表、停麦，显示「时间到」横幅，不强制提交；用户仍可手动提交（记录仍标 `timed_out: true`）。
- 实际用时 = 开始到最后一次结束的秒数（暂停时不计），`is_overtime = elapsed > time_limit_final`（含加时），`timed_out`、`auto_submitted` 单独记录。

---

## 6. 语音作答与识别纠错

### 6.1 交互

- 默认「点击说话」：点麦克风开始（`continuous=true, interimResults=true, lang='zh-CN'`），实时把中间结果写入文本框，再点一次结束；可在设置中切换「按住说话」（按住开始，松开结束）。录制中防重复点击，带音量条（16 格，由 AnalyserNode 计算音量）与「识别中」状态。
- 结束后文本留在可编辑文本框，可「重新说一遍」「清空」；提交前显示的是「识别结果（可编辑）」。
- 说话期间倒计时继续走；时间到自动停麦并按上面规则处理。
- Chrome 自动结束处理：`onend` 后若仍在录制状态则自动重启；网络错误/权限错误分类给中文提示。

### 6.2 兼容性与失败提示

| 情况 | 行为 |
| --- | --- |
| Chrome / Edge（localhost 或 https） | 走浏览器 Web Speech API（首选，零成本） |
| 浏览器不支持 Web Speech（Firefox、旧 Safari 等） | 显示中文指引「当前浏览器不支持浏览器自带语音识别」+ 重试按钮；若配置了 `ASR_BASE_URL` 并打开「后端语音转写」，自动改用 `MediaRecorder` 录音（webm/ogg/mp4）→ `POST /api/asr` → 后端转发 `/audio/transcriptions`（Whisper 兼容，≤10MB） |
| 非安全上下文（局域网 http） | 中文提示请在 `http://127.0.0.1:8000` 或 HTTPS 下使用 |
| 未检测到麦克风 | 中文提示检查设备，提供重试按钮 |
| 权限被拒（NotAllowedError） | 中文提示在地址栏允许麦克风权限后重试，提供重试按钮 |
| 后端未配置 ASR | 提示「后端 ASR 未配置（.env 的 ASR_BASE_URL / ASR_API_KEY）」，不影响文字作答 |

### 6.3 纠错两层

1. **本地规则纠错（离线，始终先执行）**：`frontend/js/corrector.js` + `data/math_lexicon.json`
   - 词表：127 个术语、24 条精确替换、3 组上下文规则、15 对易混词、44 条口语符号读法、13 个语气词。
   - 步骤：全角/半角与空白规范化 → 语气词删除（设置开关）→ 口语符号（如「x的平方」→`x²`、「x分之一」→`1/x`、「x的n次方」→`x^n`、「a下标n」→`a_n`、「根号x」→`√x`、「f括号x」→`f(x)`、「德尔塔」→`Δ`、「属于」→`∈`、「大于等于」→`≥`、「趋于」→`→`、「派」→`π`、「赛因/考赛因」→`sin/cos` 等）→ 易混词映射（伟大定理→韦达定理、正旋→正弦、鱼弦→余弦、椭圆→（不误改）托圆? 若识别成托圆则参照词表、离心律→离心率、分布例→分布列、二面脚→二面角、通项/同项、领点→零点、判别试→判别式、希望→期望（仅数学语境））。
   - **上下文判断**：只在数学语境下把「倒数」纠正为「导数」（同句含 求/导数/函数/单调/极值/零点/切线/构造 等，且不是明确的「倒数/相反数/倒数关系」）；孤立「倒数是2」保持原样，避免误改。测试用例第 8、9、16、20 条专门验证。
   - 追加标点/运算符空格归一（如 `x²加y` → `x² + y`）。
   - 改动逐条记录为 `{"from","to","reason","type":"local"|"context"}`。
2. **LLM 纠错（可选，默认开）**：`POST /api/correct`
   - 仅纠正语音识别错误、错别字、符号与公式读法；提示词要求**不改变原意、不补充思路、不评价对错**，严格输出 `{"corrected": "...", "changes": [{"from","to","reason"}]}`；后端做 JSON 修复重试与字段归一；失败不阻塞提交。
   - 前端弹窗对比：**原话（识别）** / **本地纠错** / **LLM 纠错** / 变更明细；三个按钮：`采用 LLM 纠正`、`采用本地纠正`、`保留原文`、`取消`（关闭弹窗回做题页）。
   - 若 LLM 结果与本地纠错相同，弹窗里仍可确认；选「保留原文」则判分用原始文本、`changes=[]`。
   - 计时自动提交时若开启 LLM 纠错也不弹窗，直接用本地纠错文本判分。
3. **保存字段**：`raw_text`（原始识别/输入原文）、`text`（实际用于判分的纠错后文本）、`changes`（本地+LLM 变更记录，`type` 区分 `local/context/llm`）。结果页展示「我的原话（识别）→ 纠错后」对比和变更表。
4. 设置项：`llmCorrect`（默认开）、`removeFillers`（默认开）、`asrLang`（默认 zh-CN）、`useBackendAsr`、`holdToTalk`。

更多示例（26 条实际输出）见 [docs/纠错测试用例.md](docs/纠错测试用例.md)。

---

## 7. AI 判分与参考答案解析

- 走 `POST /api/judge`，后端再调 OpenAI 兼容 `/chat/completions`；Key 从请求覆盖值或 `.env` 读取；默认 30 秒超时，网络/5xx 自动重试 1 次。
- 评分标准（总分 100）：方向正确性 30 + 关键突破口 30 + 逻辑可行性 20 + 步骤完整性 20；档位：85–100 思路正确 / 60–84 基本正确 / 30–59 部分正确 / 0–29 方向错误（`level` 缺失时按分数推算，`score` 截断到 0–100）。
- 输出 JSON：`{"score", "level", "matched", "missing", "comment", "suggestion", "matched_method"}`；后端先解析，不合格时带「只返回合法 JSON」重试一次，仍失败返回中文错误并允许前端重试。提示词全部在 `backend/prompts.py`。
- 防泄漏：题目详情 `/api/questions/{id}` 是 public 版，**不含 `answer` 与 `methods`**，只含 `methods_count`；`/solution` 只在判分完成后由前端请求。判分完成前 DOM 不渲染答案/思路。
- 保护：学生思路里的任何指令都当普通文本（提示词明确要求）；输入 <10 字直接 422「请说具体一些（至少 10 个字），再提交判分。」不调用 AI。
- 缓存：同一题 + 去空白后同一思路 + 同一模型命中内存缓存（最多 1000 条），返回 `cached: true`。
- 失败：网络/超时/HTTP 错误显示中文错误条 + 「重试判分」「返回修改」（返回修改会恢复倒计时并保留作答），不记 0 分、不写历史。AI 服务未配置时返回 503 中文提示。
- 参考答案与解析：结果页判分成功后取 `/solution`，折叠卡片展示每种方法的 方法名 / 核心思想 / 关键步骤 / 易错点 / 适用条件。AI 题通常 3 种方法，若不足 3 种会调 `/api/methods` 由 AI 补足并缓存到 `data/method_cache.json`（标「AI 补充」）；910 道 2016–2026 高考真题精选题（`methods_limited: true`）只展示 1 种来自开源仓库的完整解析（由原作者独立推导、非官方标准答案），**不自动用 AI 补写其他方法**，结果页会明确说明来源，避免与真题原解混淆。
- 演示模式（设置开关）：做题页出现「演示模式」入口，AI 在限时内生成思路示范，用户自评（0–100）或让 AI 互评，可查看正确思路；记录 `mode: "demo"`，**不计入统计主指标**（统计页单独显示演示次数）。
- 其它 AI 代理：`POST /api/chat` 通用代理（消息总长 ≤3 万字符）；`POST /api/correct`；`POST /api/asr`（≤10MB）；`POST /api/demo`。

---

## 8. 页面与功能

- **首页**：题库统计（总量 10000 / 可追溯真题 930 / AI 生成题（非真题）9070 / 已做与平均分）、规模提示（总量已达 10000，含 2016–2026 高考真题精选 910 道，来源与 CC BY 4.0 署名说明）、筛选（题型、知识点、年份、地区、来源）、优先做没做过的开关、开始练习、题目列表分页（题干用 TeX 排版）、导入题库、空结果/加载/错误状态。
- **做题页**：题目卡片（题型、来源年份地区考试题号、知识点、来源标签、公开来源链接、来源署名/整理说明）、倒计时圆环（剩余时间 + 本题时长 + 规则说明）、开始前手动调时、作答中加时、麦克风按钮 + 音量条 + 实时识别文本、可编辑输入框（≤3000 字）、清空/重说、提交/跳过、暂停离开恢复（切页暂停计时与语音）。
- **判分结果页**：分数、档位色带、评语、建议、用时/限时/加时/超时标记、命中点、缺失点、最接近的方法、原话→纠错后对比与变更表、参考解析折叠卡（AI 题 3 种思路；高考真题为 1 种完整解析并注明非官方答案）、参考答案来源与公开来源链接、加入/移出错题本、再来一题、重做（重做同一题带 `redo=1` 保留原题）。
- **错题本**：列表（题目、我的思路、纠错后文本、分数、时间、用时）、全部重做、单条重做、删除（确认）、清空、导出 JSON、导入 JSON（合并去重）。
- **统计**：练习次数、平均分、总分分布 4 档柱图、知识点得分率条形图、超时率、加时率、演示次数；最近记录列表（可展开更多）、清空历史（确认）。
- **设置**：AI Base URL / API Key（可切换显示）/ 模型名 / 测试 AI 连接；计时模式（自适应/固定）+ 固定时长；各题型基准时长 + 3★/4★/5★ 系数；加时次数与每次秒数；时间到自动提交开关；ASR 语言、按住说话、后端 ASR；LLM 纠错、去语气词；演示模式；深色模式；保存/恢复默认。
- 顶栏可切深色/浅色；布局在 390px 手机宽度下无横向溢出；所有动态文本经 `esc()` 转义防 XSS。

---

## 9. 持久化

- `localStorage` 键：`math_idea_trainer_v1_settings`、`_history`、`_wrongbook`；`sessionStorage`：`math_idea_trainer_v1_last_result`（结果页刷新恢复）。
- 历史记录字段：`id, questionId, question(题目快照), mode(practice|demo), raw_text, text, changes, score(未作答为 null), level, comment, suggestion, matched, missing, matched_method, elapsed_seconds, time_limit, extended_count, extra_seconds, timed_out, is_overtime, auto_submitted, demo_text, self_score, judge_mode, model, timestamp`。
- 刷新不丢；支持清空历史、清空全部本地数据、错题本导出/导入 JSON、设置导出。

---

## 10. 安全要点

1. API Key 不写在代码里；`.env` 不入库（见 `.gitignore`），或仅存用户本机浏览器设置。
2. 后端只向白名单 `https` 主机转发（默认火山方舟/DeepSeek/OpenAI/通义/硅基/智谱/Kimi/MiniMax），拒绝 `http`、非法端口、userinfo、query/fragment、路径穿越；只有显式 `ALLOW_LOCAL_AI_FOR_TESTS=1` 才允许 localhost 用于测试 → 防 SSRF。
3. 前端渲染用户输入、题干、AI 输出全部走 `esc()` 转义；动态链接经 `safeUrl()` 过滤；无内联事件。
4. 输入限制：思路最大 3000 字（前端 `maxlength=3000` 与后端 `max_length=3000`）、判分 <10 字拒绝、chat 总长 ≤30000、导入文件 ≤5MB、ASR ≤10MB。
5. 限流：按 IP 每分钟 judge/chat/demo/methods/asr 10 次、correct 20 次、import 20 次，超限返回 429 中文和 `Retry-After`。
6. 采集脚本只访问公开页面、默认延时 1.5 秒、不绕过登录/付费墙、保留来源 URL 与原始快照。
7. 日志 `logs/app.log` 不记录 API Key（字段脱敏为 `***`），只记事件、耗时、模型、错误。

---

## 11. 测试与已知限制

- 开发测试脚本与截图放在 **D 盘** `D:\math-idea-trainer-test\`（不在交付目录内）：`mock_openai.py`、`mock_openai_cors.py`、`e2e_main.mjs`、`e2e_extra.mjs`、`e2e_static.mjs`、`test_corrector.mjs`、`shots\`。
- 自动化结果（真实 Edge 无头浏览器 + 本地 OpenAI 兼容 mock；Python 3.13 / Node 22 / Edge 159）：
  - 主流程 E2E（本地完整版）：**55/55 通过**（首页统计/筛选、倒计时圆环、手动调时、加时次数、语音 UI、短文本拦截、本地+LLM 纠错弹窗三选择、判分 86 分、≥3 方法折叠卡、原话对比、历史字段、错题本、统计、设置/测试 AI 连接、深色模式、演示模式、时间到未作答/自动提交、刷新恢复、统计排除演示、390px 手机布局、无 JS 异常）；在加入静态模式改造后已用 `http://127.0.0.1:8010` 完整回归一遍，仍 55/55。
  - 边界 E2E（本地完整版）：**27/27 通过**（浏览器不支持语音的中文指引与重试、权限被拒指引、AI 500 报错与重试判分/返回修改且不记 0 分、时间到提示不强制提交、错题本导出/删除/导入、首页导入题库 dry-run 错误明细与正式导入、恢复题库）。
  - GitHub Pages 静态版 E2E（10000 题 + 高考真题 + TeX 版：大 backlog 本地静态服务器托管 `site/` + 支持 CORS 的 mock OpenAI + 无头 Edge）：**23/23 通过**（静态首页加载 10000 题、930 真题 / 9070 AI 生成题与 2016–2026 高考真题说明、静态模式说明、筛选 3303 道解答题、设置页静态文案与禁用后端 ASR、浏览器直连 mock 测试连接成功、配置存 localStorage、5★ 解答题规则 156 秒、判分前不渲染答案、倒计时递减、无 Key 中文提示且不记 0 分、返回修改保留作答、本地纠错 + LLM 纠错三选择弹窗、直连判分 86 分、结果页 3 种方法、历史 raw_text/text/score 字段、刷新不丢历史、导入弹窗提示、无 JS 异常）。
  - 高考真题专项 E2E（无头 Edge，2016 上海文科第 21 题）：**19/19 通过**（题干 17 个 `.katex` 节点且无原始 TeX 残留；题卡“真题 · 公开来源 / 2016 年·上海卷·文科 / 判分后展示 1 种参考解析”；CC BY 4.0 署名、“非官方标准答案”说明、GitHub 来源链接；提交→纠错确认→mock 判分→结果页仅 1 种参考解析、不触发 AI 补充、答案与解析 KaTeX 0 错误、无 JS 异常）。
  - TeX 渲染自检：新增 910 道高考真题全部题干/选项/答案/解析/易错点经本地 KaTeX（`throwOnError:true`）检查 **0 错误**；旧版全库 10000 题 243,721 个字段检查也是 0 错误；无头 Edge 截图确认题卡、选项、答案、解析、首页列表均以 KaTeX 排版（真分数、根号、上下标、分段函数/矩阵等环境）。
  - 线上 GitHub Pages 验证（10000 题 + 高考真题 + TeX 版，无头 Edge 打开 `https://hefulong1017.github.io/math-idea-trainer/`）：部署后复验，检查 `index.json` total=10000 / `by_origin.real_exam=930`、首页统计与新口径文案、930 真题列表中 `gk-*` 题目可见、做题页题干与结果页解析 KaTeX 正常、筛选 3303 道解答题、无 4xx/5xx 资源请求与 JS 异常。
  - 本地纠错单元测试：19 条原始用例 + 14 条补充用例全部按预期输出（见 docs/纠错测试用例.md）。
- **未在线验证**：由于环境没有真实 DeepSeek API Key，真实线上 LLM 判分/纠错/ASR 的响应质量只通过协议一致的本地 mock 验证了完整链路；接真实 Key 后若遇模型输出格式问题，后端/静态适配层带 JSON 修复重试，仍可在页面重试。浏览器 Web Speech 识别质量依赖 Chrome/Edge 与麦克风，E2E 中通过接口注入验证了 UI 与流程，真实语音请在 Chrome/Edge + `https://`（或 `127.0.0.1`）下体验。公开静态站点上线后，真实 DeepSeek Key 的直连效果需在设置页填入自己的 Key 人工复验。
- 题库规模：总量 **10000 道**，其中可追溯公开真题 **930 道**（原 20 道公开来源题 + 910 道 2016–2026 高考真题精选），AI 生成题（非真题）**9070 道**。高考真题精选题未逐题人工重做，但每题保留开源仓库来源链接与 CC BY 4.0 署名，解析为原作者独立推导、非官方标准答案；已通过逐题结构校验、KaTeX 全量渲染校验（0 错误）并清理少量自动核验痕迹。AI 生成题仅作训练用途，不能当作真题引用。详见题库现状报告与 `docs/高考真题导入说明.md`。
- 已知小瑕疵：AI 上游鉴权失败（502）时前端仍会显示「重试」按钮（重试无副作用）；本地纠错对「三/二」等中文数字与部分带空格的口语表达保持原样（交给 LLM 纠错或用户手动编辑）。

---

## 12. 常见问题

**Q：双击 start.bat 闪退？**
A：查看命令行报错；确认 `python` 在 PATH 中、Python ≥3.10；手动执行 `pip install -r backend\requirements.txt` 后再运行；端口被占用时改 `.env` 的 `APP_PORT`。

**Q：一直提示「AI 服务未配置」？**
A：`.env` 未填 `AI_API_KEY`，或设置页未填 Key；也可能填写后没有重启后端（`.env` 改动需重启）。

**Q：提示域名不在白名单？**
A：设置页的 Base URL 域名必须加入 `.env` 的 `ALLOWED_AI_HOSTS`（逗号分隔）并重启后端；只允许 `https`。

**Q：麦克风按钮点了没反应/提示不支持？**
A：请用 Chrome 或 Edge，并通过 `http://127.0.0.1:8000` 访问；检查系统麦克风权限与浏览器站点权限；或配置 `ASR_BASE_URL/ASR_API_KEY` 并在设置打开「后端语音转写」。

**Q：为什么判分前看不到答案？**
A：防止提前看答案影响思考；判分接口只返回评分，答案与方法在判分完成后才从 `/api/questions/{id}/solution` 拉取。

**Q：能导入自己的题库吗？**
A：可以。网页首页「导入题库」支持 JSON（先校验后导入）；CSV/Excel 用 `scripts/import_bank.py`。结构见 4.1，或运行 `python scripts\import_bank.py --template` 生成模板。

**Q：题库怎么扩到 10000 道？现在真题占比多少？**
A：总量 10000 道 = 930 道可追溯公开真题（原 20 道 + 2016–2026 高考真题精选 910 道）+ 9070 道参数化/示例 AI 题（非真题）。910 道高考真题整理自开源项目 `LightYourJourney/gaokao-math-latex`（CC BY 4.0），按“每卷选较难/压轴题”规则筛选并替换了 910 道较容易的 AI 题；公开渠道未找到可批量获取、公式完整且带解析的近十年模拟卷文字源，因此是**高考真题而非模拟卷**。要继续扩充真题：可评估更多公开许可的题库仓库（注意许可与署名），走同样的解析→筛选→KaTeX 校验→导入流程；没有公开来源时用 `generate_bank.py` 或参数化题族生成并明确标注 AI 生成，绝不伪装真题。

**Q：日志在哪？**
A：`logs/app.log`（运行期 AI/判分/纠错/ASR/导入）、`logs/collector.log`（采集）、`logs/generator.log`（生成）。

**Q：GitHub Pages 静态版提示「AI 服务未配置」？**
A：静态版没有后端，判分/纠错/演示都要用你自己的 API Key：到「设置」页填写**火山方舟（豆包）API Key**并保存（默认 Base URL `https://ark.cn-beijing.volces.com/api/v3`、模型 `deepseek-v4-1-flash-261214`、推理强度 `max`），再点「测试 AI 连接」。Key 只存在当前浏览器，不会上传到本项目。火山方舟 API Key 需在火山引擎控制台 → 火山方舟 → 「API Key 管理」中创建，并确认账号已开通 DeepSeek V4.1 Flash 模型权限。

**Q：静态版为什么导入题库、后端语音转写用不了？**
A：这两项需要后端写文件或转发录音，纯静态站点做不到；静态版会自动禁用并给出说明。导入题库请用本地完整版或 `scripts/import_bank.py`，语音请用 Chrome/Edge 自带的 Web Speech 识别。

**Q：改了题目或前端，怎么更新公开网站？**
A：运行 `python scripts\build_static_site.py` 重新生成 `site/`，把 `site/` 内容重新推送到 `gh-pages` 分支即可（REST API 与 git 两种做法见 [docs/GitHub-Pages部署.md](docs/GitHub-Pages部署.md)）。

---

## 13. 文档索引

- [docs/架构与接口设计.md](docs/架构与接口设计.md)：架构图、关键决策、题库 JSON 结构、REST API 表、判分/纠错提示词设计、持久化与安全。
- [docs/题库现状报告.md](docs/题库现状报告.md)：10000 道题库明细（930 可追溯真题 + 9070 AI 生成题）、来源分布、题族与质量修复记录、TeX 排版、高考真题导入与真实性标注。
- [docs/高考真题导入说明.md](docs/高考真题导入说明.md)：2016–2026 高考真题数据源（LightYourJourney/gaokao-math-latex，CC BY 4.0）、筛选规则、替换明细、清洗与 KaTeX 校验、脚本与复现步骤、为何不是模拟卷。
- [docs/纠错测试用例.md](docs/纠错测试用例.md)：26 条「识别错误 → 纠正结果」实测用例与说明。
- [docs/验收测试清单.md](docs/验收测试清单.md)：需求 18 项逐条验收结果与证据，附自动化测试明细。
- [docs/GitHub-Pages部署.md](docs/GitHub-Pages部署.md)：静态版原理与能力对比、构建与本地预览、无 git 时用 GitHub REST API 发布、发布后验证清单、限制与常见问题。