# GitHub Pages 公共静态版部署说明

本项目除了「本机 FastAPI 完整版」之外，还可以构建为**纯静态站点**免费托管在 GitHub Pages 上，得到任何人都能打开的公共网址，无需服务器、无需数据库。

- 线上地址：`https://hefulong1017.github.io/math-idea-trainer/`
- 源码仓库：`https://github.com/hefulong1017/math-idea-trainer`（公开仓库，`main` 放完整工程，`gh-pages` 放 `site/` 静态产物）
- 静态站点产物目录：`site/`（由 `scripts/build_static_site.py` 生成，可整体提交到 `gh-pages` 分支）

---

## 1. 两种运行模式对比

| 能力 | 本地完整版（FastAPI） | GitHub Pages 静态版 |
| --- | --- | --- |
| 题库浏览 / 筛选 / 随机抽题 / 分页 | 后端 `/api/questions` | 浏览器读取 `data/questions/*.json` 分片（纯前端计算） |
| 倒计时、计时规则、加时、演示模式、错题本、统计、历史 | 本机 `localStorage` | 本机 `localStorage`（完全相同） |
| 本地规则纠错（`corrector.js`） | 可用 | 可用（离线） |
| AI 判分 / LLM 纠错 / AI 示范 / AI 补充方法 | 后端用 `.env` 的 Key 或设置页 Key 代理转发 | **浏览器直连** OpenAI 兼容接口，Key 由用户在「设置」页自行填写，只存本机 `localStorage` |
| 语音作答 | Web Speech API + 可选后端 ASR 录音上传 | 仅浏览器自带 Web Speech API（Chrome / Edge） |
| 网页内导入题库 | 可用（写入后端） | 不可用（无后端可写），会提示到本地完整版导入后重新构建推送 |
| 后端 ASR 开关 | 可用 | 设置页禁用并说明原因 |
| 公开可见性 | 仅本机 `127.0.0.1` | 任何人通过 HTTPS 访问，麦克风可用（安全上下文） |

静态版没有隐藏任何「假后端」：题目答案与解析直接打包在静态 JSON 中，判分前前端不会渲染，但懂技术的人可以从 `data/` 文件里看到；这适合公开练习工具，不适合保密题库。

---

## 2. 静态模式是怎么实现的

不维护两套前端，而是在同一套原生 ES Modules 前端里加一层适配：

1. `frontend/js/static_backend.js`（静态模式适配层）
   - `isStaticMode()` 判定：`window.__MATH_STATIC_MODE__ === true`、域名以 `.github.io` 结尾、或 `file:` 协议打开。
   - 题库：`fetch('data/questions/index.json')` 与按需分片，在前端完成筛选、分页、随机、详情与答案加载。
   - AI：直接 `fetch(baseUrl + '/chat/completions')`，带用户的 Bearer Key；含超时、一次重试、JSON 修复重试、中文错误分类（401/403/404/429/5xx/网络或 CORS 失败）。
   - 判分、LLM 纠错、演示、补充方法：复用 `frontend/js/ai.js` 中相同的返回结构与降级逻辑；同一题同一思路在同一次会话内缓存。
   - 无 Key 时抛 503 中文提示「AI 服务未配置：GitHub Pages 静态版没有后端…」；导入题库、后端 ASR 抛 400 中文说明。
2. `frontend/js/ai.js`：所有 API 封装入口按 `isStaticMode()` 分流到 `static_backend.js`；本地完整版仍走原来的同源 `/api/*`。
3. `frontend/js/app.js`：首页增加静态版说明条；设置页在静态模式下改为「自带 Key、浏览器直连」文案，禁用并说明后端 ASR；其余页面与交互完全复用。
4. `scripts/build_static_site.py`：把 `frontend/`、`data/math_lexicon.json`、`data/questions/index.json` 与索引列出的全部分片复制到 `site/`，在 `index.html` 的 `js/app.js` 之前注入 `<script>window.__MATH_STATIC_MODE__ = true;</script>`，并生成 `404.html`（SPA 兜底）、`.nojekyll`（关闭 Jekyll）与 `build_meta.json`。

静态模式下 AI 的默认值是**火山方舟（豆包）API** `https://ark.cn-beijing.volces.com/api/v3` + `deepseek-v4-1-flash-261214`（DeepSeek V4.1 Flash 最新推荐版本），并默认携带 `reasoning_effort: "max"`（最高思考强度）；实测其接口允许 GitHub Pages 来源跨域并放行 `Authorization` 头。用户需要填写自己在火山引擎火山方舟控制台创建的 API Key。也可以在设置页换成其它支持 CORS 的 OpenAI 兼容服务；`http://127.0.0.1` / `http://localhost` 仅用于本地 mock 测试。HTTPS 页面请求非本地的 `http://` 接口会被浏览器混合内容策略拦截，适配层会提前给出中文提示。

> API Key 安全提示：静态版没有后端代管 Key，Key 仅存于用户自己浏览器的 `localStorage`，请求由浏览器直接发往 AI 服务，不经过本项目的任何服务器。公共电脑使用后请在设置页清空并保存。

---

## 3. 本地构建与预览

在项目根目录进入 PowerShell：

```powershell
# 1) 构建静态站点（输出到 site/，每次构建会先清空 site/）
python scripts\build_static_site.py

# 2) 本地预览（务必通过 http 服务访问，不要直接双击 index.html，ES Modules 需要同源 http）
python -m http.server 8765 --directory site
# 打开 http://127.0.0.1:8765/
```

- 构建脚本会校验：题库索引 `shards` 中列出的分片必须全部存在且是题目数组；分片合计与 `index.total` 不一致会打印警告。
- 当前产物：120 个文件、约 31.5 MB，题库 10000 道（930 道可追溯公开真题 = 原 20 道 + 2016–2026 高考真题精选 910 道；9070 道 AI 生成题（非真题），页面均有标注；其中 9018 道为参数化原创题、52 道早期示例），40 个分片；内置 `vendor/katex/`（KaTeX 0.16.11 脚本、样式与 60 个字体文件）和 `js/mathfmt.js`，全站题目/选项/答案/解析以 TeX 排版；`data/questions/gaokao_import_report.json` 与 `collection_report.json` 一并随站点公开用于审计。
- 只改前端或题库后，需重新执行构建再发布；不要手工改 `site/`。

无真实 Key 时如何本地验证 AI 链路：准备一个 OpenAI 兼容的本地 mock（`POST /chat/completions`，返回 `choices[0].message.content` 为判分/纠错 JSON，并带 `Access-Control-Allow-Origin: *` 与 `Access-Control-Allow-Headers: authorization, content-type`、响应 `OPTIONS`），然后：

1. 用 `python -m http.server 8765 --directory site` 起静态站点；
2. 打开站点 → 设置 → Base URL 填 `http://127.0.0.1:<mock 端口>`、模型任意、API Key 任意（mock 校验 `Bearer test-key`）→ 「测试 AI 连接」；
3. 进入题目提交，验证本地纠错 → LLM 纠错弹窗 → 判分结果页 → 历史记录。

> 注意：若在设置页填了本地 mock 的 HTTP 地址并保存，回到 `http://127.0.0.1:8765` 的静态站点可正常使用；正式线上 `https://*.github.io` 页面只能填 `https://` 接口。发布前建议确认交付的 localStorage 不会被带进任何提交（它在浏览器里，不在仓库里）。

---

## 4. 发布到 GitHub Pages

### 方式 A：不装 git / gh，用 GitHub REST API（本次采用）

1. **授权**：在 GitHub 创建设备流授权（OAuth App `client_id` 如 GitHub CLI 的公开客户端 `178c6fc778ccc68e1d6a`，scope `repo`），用户在 `https://github.com/login/device` 输入一次性 `user_code`，脚本轮询拿到 `access_token`（仅在内存/临时文件使用，不写入仓库，用完删除）。
2. **创建公开仓库**：`POST https://api.github.com/user/repos`，`{"name":"math-idea-trainer","private":false,"description":"...","has_issues":true}`。同名仓库已存在时跳过创建。
3. **推送 `main` 分支（完整源码）**：用 Git Data API 依次 `POST /git/blobs`（逐个文件 base64）、`POST /git/trees`（按路径建树，遵守 `.gitignore`：不含 `.env`、`logs/*.log`、`data/method_cache.json`、`__pycache__` 等）、`POST /git/commits`、`POST /git/refs`（或更新已有 ref）。
4. **推送 `gh-pages` 分支（`site/` 内容，位于分支根目录）**：同样用 blobs → tree → commit → ref，把 `site/` 内的所有文件（含 `.nojekyll`、`404.html`、`data/`、`js/`、`css/`、`assets/`）直接放在树根。
5. **开启 Pages**：`POST /repos/{owner}/{repo}/pages`，`{"source":{"branch":"gh-pages","path":"/"}}`（或 `PUT` 更新）；随后 `GET /repos/{owner}/{repo}/pages` 查看 `status`、`html_url`。
6. **验证**：等待 Pages 构建完成（首次约 1–3 分钟），访问 `https://<owner>.github.io/math-idea-trainer/`，确认首页能加载 10000 道题、无 404（含 `vendor/katex/*`、`js/mathfmt.js`）、静态版提示条出现。

`gh-pages` 分支只放 `site/` 产物，`main` 分支放完整工程与文档，两者互不影响；更新站点时只需重新构建 `site/` 并重新推 `gh-pages`。

### 方式 B：本机装有 git 时

```powershell
cd <项目路径>\math-idea-trainer
python scripts\build_static_site.py
git init
git add . && git commit -m "feat: 高中数学压轴题限时思路训练（含 GitHub Pages 静态版）"
git branch -M main
git remote add origin https://github.com/<owner>/math-idea-trainer.git
git push -u origin main

# 仅把 site/ 推送到 gh-pages 分支
git subtree push --prefix site origin gh-pages
```

然后在仓库 `Settings → Pages → Build and deployment` 选择 `Deploy from a branch` → `gh-pages` → `/ (root)` 保存。

### 方式 C：纯网页上传

仓库 `Add file → Upload files` 把 `site/` 里的**全部内容**上传到 `gh-pages` 分支根目录（确保 `.nojekyll` 也在，注意以点开头的文件在文件选择器中需显示隐藏文件），再到 `Settings → Pages` 选 `gh-pages` 根目录。

### 自定义域名（可选）

仓库 `Settings → Pages → Custom domain` 填自己的域名并在 DNS 加 CNAME 记录；HTTPS 证书由 GitHub 自动签发。不绑定自定义域名不影响使用。

---

## 5. 发布后验证清单

> 2026-12-19 高考真题版已按本清单复验：重新发布 `main`（`ca6be14`）与 `gh-pages`（`5faca60`），GitHub Pages `status=built`；HTTP 侧首页/索引/全部分片/关键静态资源（含 `js/mathfmt.js`、`vendor/katex/*`、`gaokao_import_report.json`）均 200；无头 Edge 打开线上地址跑 `verify_online_gaokao.mjs` **34/34 通过**（含 10000 / 930 / 9070 统计、解答筛选 3303、线上真题 `gk-2016-shw-21` 的 TeX 题干/来源/结果页单解析，无 4xx/5xx 与 JS 异常；日志 `D:\math-idea-trainer-test\verify_online_gaokao.log`，线上 1280 截图 `shots\45_online_gaokao_result_1280.png`、`46_online_gaokao_home_1280.png`、`47_online_gaokao_question_1280.png`；详见 `docs/验收测试清单.md` 的「线上 GitHub Pages 验证」）。真实 DeepSeek Key 的直连判分需使用者自行在设置页填 Key 复验。

- `GET https://<owner>.github.io/math-idea-trainer/` 返回 200，页面标题与首页统计（题库总量 10000 / 可追溯真题 930 / AI 生成题（非真题）9070 / 含 2016–2026 年高考真题精选说明）正确。
- `GET .../data/questions/index.json`、任一分片、`js/static_backend.js`、`js/mathfmt.js`、`vendor/katex/katex.min.js`、`vendor/katex/katex.min.css` 均返回 200；页面出现 `.katex` 渲染节点，且题干/解析无原始 TeX 残留。
- 首页出现「GitHub Pages 公共静态版」说明条；设置页显示「自带 API Key、浏览器直连」说明，后端 ASR 勾选框禁用。
- 不填 Key 进入任意题目提交：出现中文「AI 服务未配置…」且不记 0 分，可返回修改。
- 用真实 DeepSeek Key 保存后：「测试 AI 连接」成功；提交一道题可完成纠错弹窗 → 判分 → 结果页参考解析（AI 题 3 种方法；高考真题 1 种完整解析并注明来源）；刷新后历史仍在本机。
- 手机浏览器可直接用 HTTPS 打开，麦克风按钮在 Chrome/Edge 可用（Web Speech）。
- 仓库为 Public，但不含 `.env`、API Key、日志等敏感文件。

---

## 6. 已知限制（如实说明）

1. **AI 依赖用户自己的 Key**：静态版不内置任何 Key；没有 Key 可刷题、看题、计时、本地纠错、错题本与统计，但不能 AI 判分。
2. **CORS 依赖 AI 服务**：默认的火山方舟（豆包）接口 `ark.cn-beijing.volces.com` 实测对 GitHub Pages 来源返回 200 跨域预检并放行 `Authorization`；其它兼容服务若不允许跨域，会提示「无法连接 AI 服务：可能是网络异常，或该服务不允许浏览器跨域（CORS）」。本项目不提供静态版的中转代理。
3. **无后端 ASR**：静态版只用浏览器自带 Web Speech（Chrome/Edge，HTTPS 或 localhost 下可用），不支持录音上传；不支持 Web Speech 的浏览器只能文字输入。
4. **不能在网页导入题库**：题库是构建时打包的静态文件，新增题需在本地完整版导入/编辑后重新运行 `build_static_site.py` 并推送 `gh-pages`。
5. **缓存与判分只在当前浏览器**：历史、错题本、设置都在用户本机 `localStorage`；判分缓存是内存级，刷新即失效。
6. **答案数据可被查看**：静态 JSON 对任何访问者可见，只是界面在判分前不渲染；请勿把需要保密的题目放进公开仓库。
7. **题库规模口径**：总量 10000 道 = 930 道可追溯公开真题（原 20 道 + 2016–2026 高考真题精选 910 道）+ 9070 道 AI 生成题（非真题：52 道手写示例 + 9018 道参数化原创题）。910 道高考真题为 CC BY 4.0 开源项目整理、解析为作者独立推导（非官方标准答案），页面逐题标注来源链接与许可，不冒充模拟卷。
8. **静态包体积**：`site/` 约 31.5 MB（题库 JSON 约 29.5 MB，KaTeX 与字体约 1.4 MB），静态版浏览器会加载全部分片（40 片），首次打开请耐心等待加载提示。
9. **未用真实火山方舟 API Key 做线上实测**：默认 AI 已切换为火山方舟（豆包）API + DeepSeek V4.1 Flash（`deepseek-v4-1-flash-261214`）+ `reasoning_effort=max`。静态版完整链路通过「本地静态服务器 + 支持 CORS 的 OpenAI 兼容 mock + 无头 Edge」E2E 验证（26/26 + 高考专项 19/19，mock 记录到测试连接/纠错/判分请求体均带 `reasoning_effort=max` 与相应 `max_tokens`）；对真实方舟端点探活确认 GitHub Pages 来源跨域 200、无效 Key 返回 401；线上站点另用无头 Edge 跑线上验证；真实 Key 的线上人工复验需使用者在设置页填入自己在火山方舟控制台创建的 Key 完成。

---

## 7. 常见问题

**Q：打开 Pages 链接首页一直转圈或提示无法加载静态数据？**
A：确认推送 `gh-pages` 的是 `site/` 目录**里面的内容**而不是 `site/` 这一层文件夹；确认 `data/questions/index.json` 与全部分片、`.nojekyll` 都在仓库根目录；在浏览器 DevTools Network 看哪个请求 404；等待 Pages 首次构建完成（Actions 或 Settings → Pages 可看进度）。

**Q：点「测试 AI 连接」提示 CORS / 无法连接？**
A：默认 Base URL 是 `https://ark.cn-beijing.volces.com/api/v3`（火山方舟，不要带 `/chat/completions` 后缀）；确认填写的是火山方舟控制台「API Key 管理」里创建的 API Key，且账号已开通 `deepseek-v4-1-flash-261214`（DeepSeek V4.1 Flash）模型；确认网络可访问 `ark.cn-beijing.volces.com`；`reasoning_effort=max` 响应较慢，页面超时为 180 秒，请耐心等待；静态版不能访问 `http://` 的非本地地址。

**Q：为什么设置页里的「后端语音转写」点不了？**
A：静态版没有 FastAPI 后端，没有 `/api/asr` 转发；这是预期行为，设置页有文字说明。Chrome / Edge 的浏览器自带语音识别不受影响。

**Q：更新了题库或前端，怎么让线上生效？**
A：在项目根目录运行 `python scripts\build_static_site.py` 重新生成 `site/`，把新的 `site/` 内容重新推送到 `gh-pages` 分支（方式 A 的步骤 4），等 1 分钟左右 Pages 自动重新发布并强刷浏览器缓存。

**Q：本地完整版还保留吗？**
A：保留，且未被静态版替代。`start.bat` / `uvicorn backend.app:app` 启动的仍是带后端代理、网页导入、后端 ASR 的完整版；两套模式共用同一份前端代码，按打开方式自动切换。

---

## 8. 本轮发布记录（火山方舟 / DeepSeek V4.1 Flash 接入）

- 发布：`main` 提交 `ba6fdd6`（完整工程，283 文件）与 `gh-pages` 提交 `4008033`（`site/`，120 文件，40 分片），GitHub Pages `status=built`。
- 线上验证 `verify_online_ark.mjs`：**40/40 通过**（日志 `D:\math-idea-trainer-test\verify_online_ark.log`），覆盖：线上 `js/static_backend.js` 默认值、首页说明文案、设置页默认 Base URL/模型占位符与 `reasoning_effort=max` 下拉、测试连接请求体 `reasoning_effort=max / max_tokens=4096`、10000 题首页与筛选、2016 上海文科 21 题真题 KaTeX 0 错、结果页 1 种参考解析、无 4xx/5xx 与无 JS 异常。
- 浏览器直连探活：火山方舟端点对 Origin `https://hefulong1017.github.io` 的 OPTIONS 返回 200 并放行 `Authorization`；无效 Key 返回 401。真实使用只需在「设置」填写用户自己的火山方舟 API Key（仅存本机 `localStorage`），无需改动站点代码。