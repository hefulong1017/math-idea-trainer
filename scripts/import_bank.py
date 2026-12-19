# -*- coding: utf-8 -*-
"""批量导入自有题库（JSON / CSV / Excel .xlsx）。

逐条校验（backend.bank.validate_question）：
- 必填：id / type / stem / answer / methods
- type ∈ 单选 | 多选 | 填空 | 解答
- knowledge 必须是固定 10 个标签之一（可为空数组，不合法会报错）
- methods ≥ 3，或显式 methods_limited=true
- 重复 id 去重；可选题干去重（默认开启）
- --dry-run 只校验不写入；--split 按年份+题型分片写入 data/questions/ 并重建 index.json

用法：
  python scripts/import_bank.py data/sample_questions.json --dry-run
  python scripts/import_bank.py data/sample_questions.json --split
  python scripts/import_bank.py 我的题库.xlsx --split --replace
  python scripts/import_bank.py my.csv --split --report logs/import_report.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend import bank  # noqa: E402

TEMPLATE_FIELDS = [
    "id", "year", "region", "exam", "number", "type", "difficulty", "difficulty_stars",
    "time_limit", "knowledge", "stem", "options", "answer", "methods", "ai_generated",
    "source_url", "methods_limited",
]


def print_report(report: dict, *, verbose: bool = False, max_errors: int = 30) -> None:
    print("=" * 64)
    print(f"文件：{report.get('file', '-')}")
    print(f"模式：{'DRY-RUN（仅校验，不写入）' if report.get('dry_run') else '写入'}"
          f" | 分片：{'是' if report.get('split') else '否（写入 data/imported_questions.json）'}")
    print(f"总行数：{report.get('total_rows', 0)}  合法：{report.get('valid', 0)}  "
          f"非法：{report.get('invalid', 0)}  重复：{report.get('duplicates', 0)}"
          f"（其中高度相似：{report.get('similar_duplicates', 0)}）")
    if not report.get("dry_run"):
        print(f"新写入：{report.get('imported', 0)}  覆盖更新：{report.get('updated', 0)}")
        if report.get("index"):
            idx = report["index"]
            by_origin = idx.get("by_origin") or {}
            print(f"当前题库总量：{idx.get('total', 0)}（来源分布：{by_origin}）")
    errors = report.get("errors") or []
    if errors:
        print(f"校验错误（共 {len(errors)} 条，最多展示 {max_errors} 条）：")
        for e in errors[:max_errors]:
            print(f"  - 第 {e.get('row')} 行 id={e.get('id')}: {'；'.join(e.get('errors', []))}")
    elif verbose:
        for row in report.get("per_row", []):
            if row.get("duplicate"):
                print(f"  - 第 {row.get('row')} 行 id={row.get('id')}: 跳过（{row['duplicate']}）")
    print("=" * 64)


def main() -> int:
    parser = argparse.ArgumentParser(description="批量导入题库（JSON/CSV/Excel）")
    parser.add_argument("files", nargs="+", help="待导入文件（.json / .csv / .xlsx）")
    parser.add_argument("--dry-run", action="store_true", help="只校验，不写入题库")
    parser.add_argument("--split", action="store_true", help="按年份+题型分片写入 data/questions/ 并重建索引")
    parser.add_argument("--replace", action="store_true", help="库内已存在同 id 时覆盖更新（默认跳过并记为重复）")
    parser.add_argument("--no-dedupe-stems", action="store_true", help="不做题干去重（仅按 id 去重）")
    parser.add_argument("--report", default="", help="把报告写入指定 JSON 文件")
    parser.add_argument("--template", action="store_true", help="导出 CSV/Excel 导入模板到 data/import_template.csv")
    args = parser.parse_args()

    if args.template:
        import csv
        out = ROOT / "data" / "import_template.csv"
        with out.open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=TEMPLATE_FIELDS)
            w.writeheader()
            w.writerow({
                "id": "my-001", "year": 2024, "region": "示例地区", "exam": "示例考试", "number": "19",
                "type": "解答", "difficulty": "压轴", "difficulty_stars": 4, "time_limit": 120,
                "knowledge": "[\"函数与导数\"]",
                "stem": "已知函数 $f(x)=...$，求 ...。",
                "options": "[]",
                "answer": "答案要点",
                "methods": json.dumps([
                    {"name": "方法一", "idea": "核心思想", "steps": ["步骤1", "步骤2"], "pitfalls": ["易错点"], "condition": "适用条件"},
                    {"name": "方法二", "idea": "核心思想", "steps": ["步骤1"], "pitfalls": [], "condition": "适用条件"},
                    {"name": "方法三", "idea": "核心思想", "steps": ["步骤1"], "pitfalls": [], "condition": "适用条件"},
                ], ensure_ascii=False),
                "ai_generated": "false", "source_url": "", "methods_limited": "false",
            })
        print(f"模板已写入：{out}")
        return 0

    all_reports = []
    exit_code = 0
    for file in args.files:
        path = Path(file)
        if not path.is_absolute():
            path = (Path.cwd() / path).resolve() if (Path.cwd() / path).exists() else (ROOT / path).resolve()
        if not path.exists():
            print(f"[错误] 文件不存在：{file}")
            exit_code = 2
            continue
        data = path.read_bytes()
        report = bank.import_bytes(
            path.name, data,
            dry_run=args.dry_run,
            split=args.split,
            replace_existing=args.replace,
        )
        if args.no_dedupe_stems and report.get("invalid", 0) == 0:
            # import_bytes 内部固定 dedupe_stems=True；如需关闭，走 parse + import_items
            try:
                items = bank.parse_import_bytes(path.name, data)
                report = bank.import_items(
                    items, dry_run=args.dry_run, split=args.split,
                    replace_existing=args.replace, dedupe_stems=False,
                )
            except Exception as exc:  # noqa: BLE001
                print(f"[错误] 解析失败：{exc}")
                exit_code = 2
                continue
        report["file"] = str(path)
        all_reports.append(report)
        print_report(report)
        if report.get("invalid") or report.get("fatal"):
            exit_code = max(exit_code, 1)

    if args.report:
        out = Path(args.report)
        if not out.is_absolute():
            out = ROOT / out
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(all_reports, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"报告已写入：{out}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())