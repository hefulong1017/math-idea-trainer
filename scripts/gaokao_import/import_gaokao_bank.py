# -*- coding: utf-8 -*-
"""把 2016–2026 高考真题精选（910 道，CC BY 4.0）并入题库，替换同等数量的最易 AI 题，保持总数 10000。
用法：python import_gaokao_bank.py --apply
"""
import argparse
import json
import re
import shutil
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Doubao\chats\2026-12-19\new-chat-1\math-idea-trainer")
sys.path.insert(0, str(ROOT))
from backend import bank  # noqa: E402

SELECTED = Path(r"D:\math-idea-trainer-test\gaokao_selected_questions.json")
TEST_DIR = Path(r"D:\math-idea-trainer-test")
BACKUP = TEST_DIR / "backup_questions_before_gaokao"
QUESTIONS = ROOT / "data" / "questions"


def load_all_questions():
    qs = []
    for p in bank.iter_shard_files(QUESTIONS):
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, list):
            qs.extend(data)
    return qs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    sel_data = json.loads(SELECTED.read_text(encoding="utf-8"))
    new_qs = sel_data["questions"]
    n_new = len(new_qs)
    print("new selected:", n_new, "by_type", sel_data["by_type"])

    old_qs = load_all_questions()
    print("old total:", len(old_qs))
    assert len(old_qs) == 10000, "现有题库不是 10000 道"
    assert n_new == 910, f"预期 910 道，实际 {n_new}"

    old_ids = {q["id"] for q in old_qs}
    new_ids = {q["id"] for q in new_qs}
    assert len(old_ids) == len(old_qs), "旧题库有重复 id"
    assert len(new_ids) == n_new, "新题有重复 id"
    assert not (old_ids & new_ids), f"id 冲突: {list(old_ids & new_ids)[:5]}"

    # 1) 先删 AI 3 星题；不足部分再删最短的 AI 4 星题（单选优先→填空→多选→解答）
    removable3 = [q for q in old_qs if str(q["id"]).startswith("ai-hard10000-") and q.get("difficulty_stars") == 3]
    removable4 = [q for q in old_qs if str(q["id"]).startswith("ai-hard10000-") and q.get("difficulty_stars") == 4]
    type_rank = {"单选": 0, "填空": 1, "多选": 2, "解答": 3}
    removable4.sort(key=lambda q: (type_rank.get(q.get("type"), 9), len(q.get("stem", "")), q["id"]))
    need4 = n_new - len(removable3)
    assert need4 >= 0 and len(removable4) >= need4, f"可删 4 星题不足：{len(removable4)} < {need4}"
    remove_ids = {q["id"] for q in removable3} | {q["id"] for q in removable4[:need4]}
    assert len(remove_ids) == n_new
    removed_breakdown = {
        "ai_3star_removed": len(removable3),
        "ai_4star_removed": need4,
        "by_type": dict(Counter(q["type"] for q in old_qs if q["id"] in remove_ids)),
        "by_knowledge": dict(Counter(k for q in old_qs if q["id"] in remove_ids for k in q.get("knowledge", []))),
    }
    print("remove breakdown", removed_breakdown)

    kept_old = [q for q in old_qs if q["id"] not in remove_ids]
    all_qs = kept_old + new_qs

    # 2) 逐题重新用 bank.validate_question 校验
    clean_qs = []
    bad = []
    for q in all_qs:
        clean, errs = bank.validate_question(q)
        if errs:
            bad.append({"id": q.get("id"), "errors": errs})
        else:
            clean_qs.append(clean)
    if bad:
        print("VALIDATION FAILED", bad[:10])
        raise SystemExit(1)
    assert len(clean_qs) == 10000

    # 3) 统计
    now = datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds")
    by_type = {t: sum(1 for q in clean_qs if q["type"] == t) for t in bank.TYPES}
    by_knowledge = {k: sum(1 for q in clean_qs if k in q["knowledge"]) for k in bank.KNOWLEDGE}
    by_origin = dict(Counter(q["origin"] for q in clean_qs))
    by_year = {str(y): c for y, c in sorted(Counter(q["year"] for q in clean_qs).items())}
    by_stars = {str(s): c for s, c in sorted(Counter(q.get("difficulty_stars") for q in clean_qs).items(), key=lambda x: str(x[0]))}
    print("after total:", len(clean_qs))
    print("by_type", by_type)
    print("by_origin", by_origin)
    print("by_year", by_year)
    print("by_stars", by_stars)
    assert sum(by_type.values()) == 10000
    assert by_origin.get("real_exam") == 20 + n_new
    assert by_origin.get("ai_example") == 9980 - n_new

    if not args.apply:
        print("DRY RUN OK (未写入题库)")
        return

    # 4) 备份并写回题库
    if not BACKUP.exists():
        shutil.copytree(QUESTIONS, BACKUP)
        print("backup ->", BACKUP)
    else:
        print("backup exists ->", BACKUP)

    # 清理旧分片（只删除标准年份-题型分片）
    for p in list(QUESTIONS.glob("*.json")):
        if re.fullmatch(r"\d{4}-(?:单选|多选|填空|解答)\.json", p.name):
            p.unlink()
    groups = defaultdict(list)
    for q in clean_qs:
        groups[(q["year"], q["type"])].append(q)
    for (year, qtype), arr in sorted(groups.items()):
        arr.sort(key=lambda q: (int(q.get("number") or 0) if str(q.get("number", "")).isdigit() else 999, q["id"]))
        bank._atomic_write_json(QUESTIONS / f"{year}-{qtype}.json", arr)
    index = bank.rebuild_index(QUESTIONS)
    print("rebuilt index total", index["total"], "shards", len(index["shards"]))

    # 5) gaokao_import_report.json（公开可审计）
    removed_by_type = removed_breakdown["by_type"]
    report = {
        "generated_at": now,
        "source": {
            "name": "LightYourJourney/gaokao-math-latex",
            "url": "https://github.com/LightYourJourney/gaokao-math-latex",
            "license": "CC BY 4.0",
            "years_covered": "2016-2026",
            "papers_downloaded": 117,
            "note": "题干、选项、答案与解析整理自该开源仓库的“含解析”Markdown；解析为原作者独立推导，非官方标准答案。",
        },
        "selection_policy": sel_data["policy"],
        "imported_real_questions": n_new,
        "imported_by_type": sel_data["by_type"],
        "imported_by_year": sel_data["by_year"],
        "imported_by_region": sel_data["by_region"],
        "imported_by_knowledge": sel_data["by_knowledge"],
        "imported_by_stars": sel_data["by_stars"],
        "replaced_ai_questions": n_new,
        "replacement": removed_breakdown,
        "bank_after": {
            "total": 10000,
            "by_origin": by_origin,
            "by_type": by_type,
            "by_year": by_year,
            "by_stars": by_stars,
            "by_knowledge": by_knowledge,
        },
        "notes": [
            "原 20 道公开真题/模拟题保留（来自高考直通车公开页面）。",
            "新入库 910 道均为 2016–2026 年高考数学真题（开源项目整理），不是模拟卷；页面明确标注真实来源链接与 CC BY 4.0 署名。",
            "因无法找到可批量获取、公式完整且带解析的近十年模拟卷文字源，本轮以高质量高考真题替换最易的 AI 参数化题。",
            "被替换的 910 道 AI 题：461 道 3 星题全部 + 449 道最短的 4 星题（优先单选/填空）。",
        ],
    }
    bank._atomic_write_json(QUESTIONS / "gaokao_import_report.json", report)

    # 更新 hard10000_report 的汇总口径（保留 families 作为历史生成记录）
    hp = ROOT / "data" / "hard10000_report.json"
    hrep = json.loads(hp.read_text(encoding="utf-8"))
    hrep.update({
        "updated_at": now,
        "total": 10000,
        "by_type": by_type,
        "by_knowledge": by_knowledge,
        "by_origin": by_origin,
        "by_year": by_year,
        "shards": {s["file"]: s["count"] for s in index["shards"]},
        "ai_parametric_remaining": sum(1 for q in clean_qs if str(q["id"]).startswith("ai-hard10000-")),
        "ai_example_remaining": by_origin.get("ai_example", 0),
        "real_exam_total": by_origin.get("real_exam", 0),
        "gaokao_2016_2026_imported": n_new,
        "ai_removed_for_gaokao": n_new,
        "truth_note": (
            f"题库共 10000 道：真实公开题 {by_origin.get('real_exam', 0)} 道（原 20 道公开真题/模拟题 + 新入库 {n_new} 道 2016–2026 高考真题，"
            f"均附可追溯来源链接）；AI 生成题 {by_origin.get('ai_example', 0)} 道（全部标注“AI 生成 / 非真题”）。"
            "本轮新增真题来自开源项目 LightYourJourney/gaokao-math-latex（CC BY 4.0），解析为原作者独立推导，非官方标准答案。"
        ),
    })
    hp.write_text(json.dumps(hrep, ensure_ascii=False, indent=2), encoding="utf-8")
    (TEST_DIR / "gaokao_import_result.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("APPLIED. report:", QUESTIONS / "gaokao_import_report.json")


if __name__ == "__main__":
    main()