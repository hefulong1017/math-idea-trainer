# -*- coding: utf-8 -*-
"""从解析后的 2016-2026 高考真题候选中选出「较难/压轴」题，规范成题库 schema 并校验。
输出：D:\math-idea-trainer-test\gaokao_selected_questions.json
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator\Doubao\chats\2026-12-19\new-chat-1\math-idea-trainer")
sys.path.insert(0, str(ROOT))
from backend import bank  # noqa: E402

SRC = Path(r"D:\math-idea-trainer-test\gaokao_all_parsed.json")
OUT = Path(r"D:\math-idea-trainer-test\gaokao_selected_questions.json")

MIN_SOLUTION_LEN = 100
ATTRIBUTION = "LightYourJourney/gaokao-math-latex（CC BY 4.0）"


def norm_key(s: str) -> str:
    return re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]", "", s or "").lower()


def main():
    data = json.loads(SRC.read_text(encoding="utf-8"))
    qs = data["questions"]
    by_paper = defaultdict(list)
    for q in qs:
        by_paper[q["paper_file"]].append(q)

    selected = []
    seen_keys = set()
    paper_stats = []
    for fname in sorted(by_paper):
        if "春季" in fname:  # 春季高考相对偏易，不纳入“较难”替换池
            continue
        items = by_paper[fname]
        groups = defaultdict(list)
        for q in items:
            groups[q["type"]].append(q)
        for g in groups.values():
            g.sort(key=lambda q: q["number"])
        chosen = []
        chosen += groups["多选"]  # 多选全部保留
        singles = groups["单选"]
        if len(singles) >= 8:
            chosen += singles[-3:]
        elif len(singles) >= 4:
            chosen += singles[-2:]
        elif singles:
            chosen += singles[-1:]
        fills = groups["填空"]
        chosen += fills[-2:] if len(fills) >= 2 else fills
        sols = groups["解答"]
        chosen += sols[-6:] if len(sols) > 6 else sols

        # 每卷每题型最后一题记为 5 星压轴，其余 4 星较难
        last_num_by_type = {t: g[-1]["number"] for t, g in groups.items() if g}
        kept_here = 0
        for q in chosen:
            if len(q["solution"]) < MIN_SOLUTION_LEN:
                continue
            k = norm_key(q["stem"])
            if len(k) < 12 or k in seen_keys:
                continue
            seen_keys.add(k)
            stars = 5 if q["number"] == last_num_by_type.get(q["type"]) else 4
            selected.append((q, stars))
            kept_here += 1
        paper_stats.append({"paper": fname, "parsed": len(items), "kept": kept_here})

    normed = []
    errors = []
    for q, stars in selected:
        exam = q["exam"].replace("年高考高考", "年高考")
        note = (
            f"2026-12 整理自开源项目 {ATTRIBUTION} 的 {q['year']} 年高考数学真题 LaTeX 文档；"
            "题干、选项、答案与解析均来自该仓库。解析为原作者依据试题独立推导，非官方标准答案；"
            "已做 Markdown→题库字段整理，并剔除需配图才能作答的题目。"
        )
        if "回忆版" in exam:
            note += "注意：本卷为考生回忆版，题面细节可能与官方原卷存在出入。"
        raw = {
            "id": q["id"],
            "year": q["year"],
            "region": q["region"],
            "exam": exam,
            "number": str(q["number"]),
            "type": q["type"],
            "difficulty": "压轴" if stars == 5 else "较难",
            "difficulty_stars": stars,
            "time_limit": None,
            "knowledge": q["knowledge"],
            "stem": q["stem"],
            "options": q["options"],
            "answer": q["answer"],
            "methods": [{
                "name": "完整解析（开源作者独立推导）",
                "idea": "梳理题设条件，按关键转化逐步推导；完整推导与关键结论见步骤。",
                "steps": q["steps"] or [q["solution"]],
                "pitfalls": q["pitfalls"],
                "condition": "按题干条件求解；注意定义域、端点与取等条件。",
                "source": ATTRIBUTION,
            }],
            "ai_generated": False,
            "source_url": q["source_url"],
            "methods_limited": True,
            "origin": "real_exam",
            "curation_note": note,
            "answer_source": f"{ATTRIBUTION} 作者独立推导解析（非官方标准答案）",
        }
        clean, errs = bank.validate_question(raw)
        if errs:
            errors.append({"id": raw["id"], "errors": errs})
        else:
            normed.append(clean)

    out = {
        "generated_at": "2026-12-19",
        "source": {
            "repo": "https://github.com/LightYourJourney/gaokao-math-latex",
            "license": "CC BY 4.0",
            "years": "2016-2026",
        },
        "policy": {
            "selection": "每卷：多选全部、单选最后 2-3 题、填空最后 2 题、解答全部（超过 6 题取最后 6 题）；剔除需配图题与解析过短题；跨卷同题干去重。",
            "min_solution_len": MIN_SOLUTION_LEN,
            "difficulty": "每卷每题型最后一题 5 星压轴，其余 4 星较难。",
        },
        "count": len(normed),
        "by_type": dict(Counter(q["type"] for q in normed)),
        "by_year": dict(sorted(Counter(q["year"] for q in normed).items())),
        "by_region": dict(Counter(q["region"] for q in normed).most_common()),
        "by_knowledge": dict(Counter(k for q in normed for k in q["knowledge"]).most_common()),
        "by_stars": dict(Counter(q["difficulty_stars"] for q in normed)),
        "papers": paper_stats,
        "validation_errors": errors,
        "questions": normed,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("selected", len(normed), "errors", len(errors))
    print("by_type", out["by_type"])
    print("by_year", out["by_year"])
    print("by_stars", out["by_stars"])
    print("by_knowledge", out["by_knowledge"])
    print("by_region", out["by_region"])
    if errors:
        print("ERR SAMPLE", errors[:5])
    print("written", OUT, OUT.stat().st_size)


if __name__ == "__main__":
    main()