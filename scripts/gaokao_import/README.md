# 高考真题导入脚本（实际执行流程留档）

本目录保存 2026-12 将 910 道 2016–2026 高考真题精选导入题库、替换 910 道 AI 题时实际执行的脚本副本，供审计与复现。脚本内的数据路径为当时执行环境（`D:\math-idea-trainer-test\`）的绝对路径，换机器运行前请先修改路径常量。

| 顺序 | 脚本 | 作用 |
| --- | --- | --- |
| 1 | `parse_gaokao_latex.py` | 解析下载的 117 份 `_含解析.md`（2069 题），输出 `gaokao_all_parsed.json` |
| 2 | `make_real_selection.py` | 按“较难/压轴”规则筛选 910 题并规范化为题库 schema，输出 `gaokao_selected_questions.json` |
| 3 | `clean_gaokao_text.py` | 保守清理原文中的自动核验痕迹（“已纠正/置信度/程序复核”等）与重复标点，首次运行会备份 `*.raw.json` |
| 4 | `check_new_katex.mjs` | 用项目内置 KaTeX 校验 910 题全部数学片段（0 errors） |
| 5 | `import_gaokao_bank.py` | 默认 dry-run；`--apply` 时备份旧题库、删除 910 道 AI 题、写入 910 道真题、重建 40 个分片与索引，输出 `data/questions/gaokao_import_report.json` |

更完整的来源、筛选规则、数量分布、清洗说明与“为何不是模拟卷”见 [`docs/高考真题导入说明.md`](../../docs/高考真题导入说明.md) 与 [`THIRD_PARTY_NOTICES.md`](../../THIRD_PARTY_NOTICES.md)。

数据源：[`LightYourJourney/gaokao-math-latex`](https://github.com/LightYourJourney/gaokao-math-latex)（CC BY 4.0）。解析为原作者独立推导，非官方标准答案。