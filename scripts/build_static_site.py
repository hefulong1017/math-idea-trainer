# -*- coding: utf-8 -*-
"""构建可直接托管到 GitHub Pages 的纯静态站点（输出到项目根目录 site/）。

用法：
    python scripts/build_static_site.py
    python scripts/build_static_site.py --out site

产物：
    site/index.html            注入 window.__MATH_STATIC_MODE__=true，自动切换前端到静态模式
    site/css / js / assets     前端源码（含 static_backend.js）
    site/data/math_lexicon.json
    site/data/questions/index.json + 全部分片（按 index.json 的 shards 列表）
    site/.nojekyll             关闭 GitHub Pages 的 Jekyll 处理
    site/404.html              与 index.html 相同（SPA 兜底）

说明：静态模式下没有 FastAPI 后端；AI 判分/纠错由浏览器直接请求用户在设置页填写的
OpenAI 兼容接口（默认火山方舟 / 豆包 API：deepseek-v4-1-flash-261214，reasoning_effort=max，支持 CORS）。网页内导入题库与后端 ASR 不可用。
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FRONTEND = ROOT / "frontend"
DATA = ROOT / "data"
QUESTIONS = DATA / "questions"
DEFAULT_OUT = ROOT / "site"

STATIC_FLAG_SCRIPT = '  <script>window.__MATH_STATIC_MODE__ = true;</script>\n'


def fail(msg: str) -> None:
    print(f"[错误] {msg}", file=sys.stderr)
    raise SystemExit(1)


def build(out_dir: Path) -> dict:
    if not FRONTEND.exists():
        fail(f"找不到前端目录：{FRONTEND}")
    index_file = QUESTIONS / "index.json"
    if not index_file.exists():
        fail(f"找不到题库索引：{index_file}")
    index = json.loads(index_file.read_text(encoding="utf-8"))
    shards = index.get("shards") or []
    if not shards:
        fail("题库索引中没有任何分片（shards 为空），无法构建静态站点。")

    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1) 复制前端静态文件
    for item in FRONTEND.iterdir():
        dest = out_dir / item.name
        if item.is_dir():
            shutil.copytree(item, dest)
        else:
            shutil.copy2(item, dest)

    # 2) 注入静态模式开关
    index_html = out_dir / "index.html"
    html = index_html.read_text(encoding="utf-8")
    marker = '<script type="module" src="js/app.js"></script>'
    if marker not in html:
        fail("frontend/index.html 中找不到 app.js 入口脚本标记，无法注入静态模式开关。")
    if "window.__MATH_STATIC_MODE__" not in html:
        html = html.replace(marker, STATIC_FLAG_SCRIPT + marker, 1)
    index_html.write_text(html, encoding="utf-8")
    (out_dir / "404.html").write_text(html, encoding="utf-8")
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")

    # 3) 复制数据：词表 + 题库索引 + 全部分片
    q_out = out_dir / "data" / "questions"
    q_out.mkdir(parents=True, exist_ok=True)
    shutil.copy2(DATA / "math_lexicon.json", out_dir / "data" / "math_lexicon.json")
    shutil.copy2(index_file, q_out / "index.json")

    copied_shards = []
    total_from_shards = 0
    for s in shards:
        fname = str(s.get("file") or "").strip()
        if not fname:
            continue
        src = QUESTIONS / fname
        if not src.exists():
            fail(f"索引列出的分片不存在：{fname}")
        data = json.loads(src.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            fail(f"分片格式不是题目数组：{fname}")
        shutil.copy2(src, q_out / fname)
        copied_shards.append({"file": fname, "count": len(data)})
        total_from_shards += len(data)

    # 可选：复制采集/导入报告，便于公开审计（不含敏感信息）
    for report_name in ("collection_report.json", "gaokao_import_report.json", "mock_import_report.json"):
        report = QUESTIONS / report_name
        if report.exists():
            shutil.copy2(report, q_out / report_name)

    meta = {
        "built_at": datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds"),
        "mode": "static-github-pages",
        "total": index.get("total", 0),
        "shards": copied_shards,
        "total_from_shards": total_from_shards,
    }
    (out_dir / "build_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    if total_from_shards != index.get("total"):
        print(f"[警告] 分片题目总数 {total_from_shards} 与 index.total {index.get('total')} 不一致，请先重建索引。")
    return meta


def main() -> None:
    parser = argparse.ArgumentParser(description="构建 GitHub Pages 纯静态站点到 site/")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="输出目录（默认：项目根目录/site）")
    args = parser.parse_args()
    out_dir = Path(args.out).resolve()
    meta = build(out_dir)
    files = [p for p in out_dir.rglob("*") if p.is_file()]
    size = sum(p.stat().st_size for p in files)
    print("静态站点构建完成：")
    print(f"  输出目录：{out_dir}")
    print(f"  题目总数：{meta['total']}（分片合计 {meta['total_from_shards']}，{len(meta['shards'])} 个分片）")
    print(f"  文件数量：{len(files)}，总大小：{size / 1024:.1f} KB")
    print("  下一步：将 site/ 目录内容发布到 GitHub Pages（gh-pages 分支根目录），或参考 docs/GitHub-Pages部署.md。")


if __name__ == "__main__":
    main()