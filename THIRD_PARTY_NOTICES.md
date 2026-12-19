# 第三方内容与许可声明（Third-Party Notices）

本项目题库中 910 道 **2016–2026 年高考数学真题精选**（题目 id 前缀 `gk-`，不含原有 20 道公开来源题）整理自以下开源项目：

- **项目名称**：LightYourJourney/gaokao-math-latex
- **项目地址**：https://github.com/LightYourJourney/gaokao-math-latex
- **许可协议**：Creative Commons Attribution 4.0 International（CC BY 4.0）
- **许可全文**：https://creativecommons.org/licenses/by/4.0/legalcode
- **使用范围**：2016–2026 年“含解析”Markdown 共 117 份（2026 年部分为回忆版）

## 署名（Attribution）

- 题目题干、选项、答案与解析的原始整理文本来自上述项目，版权归原作者及贡献者所有。
- 本项目对原始内容进行了以下修改（modifications）：
  1. 按“较难/压轴”规则筛选出 910 道题，剔除需配图题、选修题与解析过短题；
  2. 将 Markdown 转换为题库 JSON 字段（`stem`、`options`、`answer`、`methods.steps` 等），统一 id、年份、地区、知识点、难度与来源字段；
  3. 保守清理原文中少量自动核验/修订痕迹（如“答案（已纠正）”“置信度 H”“程序复核/程序验算”字样）与重复标点，不改动数学推导与答案数值；
  4. 使用 KaTeX 在网页端渲染 LaTeX 公式。

- 每道题在 `source_url` 字段中保留对应原始 Markdown 文件的 GitHub 链接；页面题卡与结果页展示“查看公开来源”链接、CC BY 4.0 署名及“解析为开源作者独立推导、非官方标准答案”的说明。
- 本项目与原作者无关联，也未暗示原作者对本项目的认可或背书。
- 上述开源项目的解析由作者独立推导（部分含自动核验辅助），**不是官方标准答案**；如需引用官方答案请以各地教育考试院或官方发布为准。

## 其他数据来源（原有 20 道公开来源题）

- 原 20 道公开来源题来自高考直通车公开试卷页面，逐题 URL 见 `README.md` 第 4.2 节与 `data/question_enrichment.json`，版权归原发布方/命题机构所有，仅用于学习与训练展示；如权利人认为不宜展示，可联系删除或替换。
- 其余 9070 道 AI 生成题（`ai_generated: true`, `origin: "ai_example"`）由本项目参数化题族生成或早期手写示例整理，页面统一标注「AI 生成题（非真题）」，不是真题。
- 公式渲染使用 KaTeX 0.16.11（MIT License）：https://github.com/KaTeX/KaTeX