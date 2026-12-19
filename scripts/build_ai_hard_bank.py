# -*- coding: utf-8 -*-
"""生成 9928 道 AI 参数化原创压轴题（非真题），与原有 72 题合并为 10000 题并重建索引。

说明：
- 新题全部为离线参数化题族生成，统一标记 ai_generated=true、origin=ai_example、region="AI 生成"、
  exam="AI 生成压轴题（非真题）"、source_url=""，不冒充真实考试题。
- 生成过程先按题族去重，再用稳定随机种子打乱后选取配额，避免参数集中在循环开头。
- 原题库中非 ai-hard10000- 前缀的题目原样保留；原 data/questions 在首次运行前备份到 D 盘测试目录。

用法：
  python scripts/build_ai_hard_bank.py
  python scripts/build_ai_hard_bank.py --dry-run   # 只生成/校验并打印报告，不写题库文件
"""
from __future__ import annotations

import argparse
import json
import random
import re
import shutil
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(SCRIPTS))

from backend import bank  # noqa: E402
from bank10000 import common as C  # noqa: E402
from bank10000 import topics_func_seq  # noqa: E402,F401
from bank10000 import topics_trig_vector  # noqa: E402,F401
from bank10000 import topics_geometry  # noqa: E402,F401
from bank10000 import topics_prob_ineq  # noqa: E402,F401
from bank10000 import topics_complex_logic  # noqa: E402,F401

# 题族 → 配额（按知识点×题型矩阵精确分配，合计 9928）
PLAN = {
    # 函数与导数 1900 = 单选600 + 多选280 + 填空360 + 解答660
    "f1_cubic_extrema": 300,
    "f2_odd_monotone": 300,
    "f3_cubic_props_multi": 150,
    "f4_cubic_multi2": 130,
    "f5_cubic_tangent_fill": 180,
    "f6_cubic_zeros_fill": 180,
    "f7_cubic_param_solve": 220,
    "f8_separation_solve": 220,
    "f9_log_min_solve": 220,
    # 数列 1150 = 350 + 190 + 260 + 350
    "n1_basic_single": 180,
    "n2_sum_single": 170,
    "n3_seq_multi": 190,
    "n4a_telescope_fill": 90,
    "n4b_arithmetic_geometric_fill": 90,
    "n4c_recurrence_fill": 80,
    "n5_recurrence_solve": 180,
    "n6_biased_sum_solve": 170,
    # 三角与解三角形 1100 = 340 + 190 + 240 + 330
    "t1_trig_identity_single": 170,
    "t2_trig_mono_single": 170,
    "t3_trig_props_multi": 190,
    "t4_triangle_extreme_fill": 240,
    "t5_triangle_solve": 170,
    "t6_trig_parse_solve": 160,
    # 平面向量 600 = 240 + 120 + 150 + 90
    "v1_vector_ops_single": 120,
    "v1b_vector_projection_single": 120,
    "v2_vector_multi": 120,
    "v3_vector_fill": 150,
    "v4_vector_triangle_solve": 90,
    # 立体几何 1150 = 340 + 210 + 260 + 340
    "g1a_cuboid_sphere_single": 150,
    "g1b_tetra_sphere_single": 90,
    "g1c_cone_metric_single": 100,
    "g2_cuboid_props_multi": 210,
    "g3a_tetra_fill": 60,
    "g3b_cuboid_fill": 100,
    "g3c_cone_fill": 100,
    "g4_pyramid_solve": 340,
    # 解析几何 1350 = 420 + 220 + 320 + 390
    "h1a_circle_chord_single": 120,
    "h1b_circle_tangent_single": 110,
    "h2a_ellipse_single": 105,
    "h2b_hyperbola_single": 85,
    "h3_conic_props_multi": 220,
    "h4a_ellipse_latus_fill": 46,
    "h4b_parabola_focus_chord_fill": 80,
    "h4c_parabola_area_fill": 90,
    "h4d_ellipse_triangle_fill": 104,
    "h5_ellipse_focus_triangle_solve": 200,
    "h6_parabola_focus_solve": 190,
    # 概率与统计 1100 = 330 + 170 + 250 + 350
    "p1a_binom_single": 90,
    "p1b_arrange_single": 80,
    "p2a_cond_prob_single": 80,
    "p2b_stat_transform_single": 80,
    "p3_stat_multi": 170,
    "p4a_binom_fill": 100,
    "p4b_classical_fill": 80,
    "p4c_cond_fill": 70,
    "p5a_binom_dist_solve": 50,
    "p5b_hypergeom_solve": 150,
    "p6a_linear_reg_solve": 75,
    "p6b_independence_solve": 75,
    # 不等式 600 = 200 + 100 + 160 + 140
    "u1_basic_ineq_single": 200,
    "u2_quadratic_ineq_multi": 100,
    "u3a_basic_ineq_fill": 100,
    "u3b_hold_fill": 60,
    "u4_ineq_solve": 140,
    # 复数 500 = 230 + 70 + 200
    "c1_complex_ops_single": 230,
    "c2_quadratic_complex_multi": 70,
    "c3_complex_modulus_fill": 200,
    # 集合与逻辑 478 = 130 + 39 + 185 + 124
    "l1_set_subset_single": 130,
    "l2_set_multi": 39,
    "l3_set_count_fill": 185,
    "l4_sufficient_condition_solve": 124,
}

TARGET_KNOWLEDGE_NEW = {
    "函数与导数": 1900,
    "数列": 1150,
    "三角与解三角形": 1100,
    "平面向量": 600,
    "立体几何": 1150,
    "解析几何": 1350,
    "概率与统计": 1100,
    "不等式": 600,
    "复数": 500,
    "集合与逻辑": 478,
}
TARGET_TYPE_TOTAL = {"单选": 3200, "多选": 1600, "填空": 2400, "解答": 2800}
BASE_TIME = {"单选": 60, "多选": 75, "填空": 75, "解答": 120}
MULT = {3: 0.8, 4: 1.0, 5: 1.3}
NEW_ID_PREFIX = "ai-hard10000-"
BACKUP_DIR = Path(r"D:\math-idea-trainer-test\backup_questions_before_10000")


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def check_plans() -> None:
    total = sum(PLAN.values())
    assert total == 9928, f"PLAN 合计应为 9928，当前 {total}"
    by_know = Counter()
    by_type = Counter()
    for fam, need in PLAN.items():
        if fam not in C.FAMILIES:
            raise SystemExit(f"PLAN 引用了未注册题族：{fam}")
        meta = C.FAMILIES[fam]
        by_know[meta["knowledge"]] += need
        by_type[meta["qtype"]] += need
    if dict(by_know) != TARGET_KNOWLEDGE_NEW:
        raise SystemExit(f"知识点配额不符：{dict(by_know)}")
    expect_type = {t: TARGET_TYPE_TOTAL[t] - {"单选": 20, "多选": 11, "填空": 15, "解答": 26}[t] for t in TARGET_TYPE_TOTAL}
    if dict(by_type) != expect_type:
        raise SystemExit(f"新增题型配额不符：{dict(by_type)} vs {expect_type}")


def clean_text(s: str) -> str:
    """清理参数化题文本中的表面排版瑕疵（不改变数学含义）。"""
    out = str(s)
    for _ in range(3):
        prev = out
        out = out.replace("+-", "-").replace("-+", "-").replace("--", "+")
        if out == prev:
            break
    # 系数 1 省略：1x / -1x / 1ab / 1sin / 1·x
    out = re.sub(r"(?<![0-9])1(?=[A-Za-z])", "", out)
    out = re.sub(r"\(-1\)(?=[A-Za-z])", "-", out)
    out = re.sub(r"\(1\)(?=[A-Za-z])", "", out)
    out = re.sub(r"(?<![0-9])1·", "", out)
    # 乘除号后直接跟负数时补括号：2×-3 -> 2×(-3)
    out = re.sub(r"([·×÷])-(\d+(?:\.\d+)?)", r"\1(-\2)", out)
    out = re.sub(r"/-(\d+(?:\.\d+)?)", r"/(-\1)", out)
    # 去掉零系数单项式：3x^2+0x-27 -> 3x^2-27；-4+0λ -> -4
    out = re.sub(r"[+-]0[A-Za-zλ](?:\^\d+)?", "", out)
    # 去掉 +0 / -0 尾项（保留 +0.5 这类小数）
    out = re.sub(r"(?<![0-9])[+-]0(?![0-9.])", "", out)
    # 去括号内负数：x-(-6) -> x+6；+(-3) -> -3
    out = re.sub(r"-\(-(\d+(?:\.\d+)?)\)", r"+\1", out)
    out = re.sub(r"\+\(-(\d+(?:\.\d+)?)\)", r"-\1", out)
    # 指数花括号改为圆括号：Q^{r-q} -> Q^(r-q)
    for _ in range(3):
        prev = out
        out = re.sub(r"\^\{([^{}]+)\}", r"^(\1)", out)
        if out == prev:
            break
    out = out.replace("+-", "-").replace("-+", "-").replace("--", "+")
    return out


def clean_obj(x):
    if isinstance(x, str):
        return clean_text(x)
    if isinstance(x, list):
        return [clean_obj(v) for v in x]
    if isinstance(x, dict):
        return {k: clean_obj(v) for k, v in x.items()}
    return x


def select_family(fam: str, need: int, forbidden: set[str]) -> tuple[list[dict], dict]:
    meta = C.FAMILIES[fam]
    pool = [clean_obj(item) for item in meta["fn"]()]
    # 同一题族内按题干去重（保留第一次出现），并排除与原题库/已选题重复的题干
    seen = set()
    uniq = []
    for item in pool:
        stem = str(item.get("stem", "")).strip()
        if stem in seen or stem in forbidden:
            continue
        seen.add(stem)
        uniq.append(item)
    if len(uniq) < need:
        raise SystemExit(f"题族 {fam} 可用题池不足：去重并排除冲突后 {len(uniq)} < 配额 {need}")
    rng = random.Random(C.hseed("select10000", fam))
    rng.shuffle(uniq)
    chosen = uniq[:need]
    return chosen, {"family": fam, "qtype": meta["qtype"], "knowledge": meta["knowledge"],
                    "raw_total": len(pool), "pool_available": len(uniq), "need": need}


def wrap_question(raw: dict, seq: int, fam: str, meta: dict) -> dict:
    stars = int(raw.get("stars") or 4)
    if stars not in (3, 4, 5):
        stars = 4
    qtype = meta["qtype"]
    q = {
        "id": f"{NEW_ID_PREFIX}{seq:05d}",
        "year": 2026,
        "region": "AI 生成",
        "exam": "AI 生成压轴题（非真题）",
        "number": str(seq),
        "type": qtype,
        "difficulty": "压轴",
        "difficulty_stars": stars,
        "time_limit": int(round(BASE_TIME[qtype] * MULT[stars])),
        "knowledge": [meta["knowledge"]],
        "stem": raw["stem"],
        "options": list(raw.get("options") or []),
        "answer": str(raw["answer"]),
        "methods": raw.get("methods") or [],
        "ai_generated": True,
        "source_url": "",
        "origin": "ai_example",
        "is_sample": True,
        "curation_note": f"由参数化原创题族 {fam} 生成；AI 原创压轴题（非真题），无对应公开考试来源。",
        "generation_note": f"scripts/build_ai_hard_bank.py 离线参数化生成，题族 {fam}",
        "answer_source": "参数化原创题（AI 生成），答案由题族公式计算得出",
    }
    return q


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    check_plans()
    print(f"题族数量：{len(PLAN)}，计划生成：{sum(PLAN.values())} 道")

    existing_files = [p for p in bank.iter_shard_files()
                      if re.match(r"^\d{4}-(单选|多选|填空|解答)\.json$", p.name)]
    existing_by_file: dict[str, list[dict]] = {}
    existing_stems = set()
    for path in existing_files:
        with path.open("r", encoding="utf-8") as f:
            arr = json.load(f)
        kept = [q for q in arr if isinstance(q, dict) and not str(q.get("id", "")).startswith(NEW_ID_PREFIX)]
        existing_by_file[path.name] = kept
        for q in kept:
            existing_stems.add(str(q.get("stem", "")).strip())
    existing_count = sum(len(v) for v in existing_by_file.values())
    print(f"原有题目（保留）：{existing_count} 道；分片 {len(existing_by_file)} 个")

    new_questions: list[dict] = []
    family_stats = []
    seen_new_stems: set[str] = set()
    validation_errors: list[tuple[str, list[str]]] = []
    type_counter = Counter()
    know_counter = Counter()
    seq = 0

    for fam, need in PLAN.items():
        chosen, st = select_family(fam, need, existing_stems | seen_new_stems)
        meta = C.FAMILIES[fam]
        for raw in chosen:
            seq += 1
            q = wrap_question(raw, seq, fam, meta)
            stem = q["stem"].strip()
            if stem in existing_stems:
                validation_errors.append((q["id"], ["新题题干与原题库重复"]))
            if stem in seen_new_stems:
                validation_errors.append((q["id"], ["新题题干与其他题族/题目重复"]))
            seen_new_stems.add(stem)
            clean, errs = bank.validate_question(q)
            if errs:
                validation_errors.append((q["id"] + f" [{fam}]", errs))
                continue
            text_fields = [clean["stem"], str(clean["answer"])] + list(clean["options"])
            for m in clean["methods"]:
                text_fields.append(str(m.get("name", "")))
                text_fields.append(str(m.get("idea", "")))
                text_fields.extend(str(x) for x in m.get("steps", []))
                text_fields.extend(str(x) for x in m.get("pitfalls", []))
                text_fields.append(str(m.get("summary", "")))
            quality_issues = []
            for t in text_fields:
                if "变式" in t:
                    quality_issues.append("残留“变式”兜底选项")
                    break
                if "+-" in t or "--" in t or "⊊?" in t or re.search(r"(?<![0-9])1[A-Za-z]", t):
                    quality_issues.append(f"残留未清理排版：{t[:80]}")
                    break
            if quality_issues:
                validation_errors.append((q["id"] + f" [{fam}]", quality_issues))
                continue
            # 选择题结构检查
            if q["type"] == "单选":
                opts = clean["options"]
                vals = [o.split(". ", 1)[-1] for o in opts]
                if len(opts) != 4 or len(set(vals)) != 4:
                    validation_errors.append((q["id"], [f"单选题选项结构异常：{opts}"]))
                if not clean["answer"] or clean["answer"][0] not in "ABCD":
                    validation_errors.append((q["id"], [f"单选题答案异常：{clean['answer']}"]))
            elif q["type"] == "多选":
                if len(clean["options"]) != 4 or len(str(clean["answer"])) not in (2, 3):
                    validation_errors.append((q["id"], [f"多选题结构异常：opts={len(clean['options'])}, ans={clean['answer']}"]))
            new_questions.append(clean)
            type_counter[q["type"]] += 1
            know_counter[meta["knowledge"]] += 1
        st["selected"] = len(chosen)
        family_stats.append(st)

    if validation_errors:
        print(f"校验失败 {len(validation_errors)} 条，示例：")
        for ident, errs in validation_errors[:15]:
            print(" -", ident, "；".join(errs))
        raise SystemExit(1)

    print(f"新题生成并校验通过：{len(new_questions)} 道")
    print("新增题型：", dict(type_counter))
    print("新增知识点：", dict(know_counter))
    assert len(new_questions) == 9928
    assert dict(know_counter) == TARGET_KNOWLEDGE_NEW, dict(know_counter)

    if args.dry_run:
        print("DRY-RUN：未写入题库文件。")
        return

    # 备份原题库（仅首次）
    if not BACKUP_DIR.exists():
        BACKUP_DIR.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(bank.QUESTIONS_DIR, BACKUP_DIR)
        print(f"已备份原题库到：{BACKUP_DIR}")

    # 按年份-题型写入分片：原有 2026 四类分片保留原题并追加新题；2024/2025 不动
    new_by_type: dict[str, list[dict]] = {}
    for q in new_questions:
        new_by_type.setdefault(q["type"], []).append(q)
    for qtype in bank.TYPES:
        fname = bank.shard_name(2026, qtype)
        items = list(existing_by_file.get(fname, [])) + list(new_by_type.get(qtype, []))
        path = bank.QUESTIONS_DIR / fname
        tmp = path.with_suffix(".json.tmp")
        with tmp.open("w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, separators=(",", ":"))
        tmp.replace(path)
        print(f"写入 {fname}：{len(items)} 道（原 {len(existing_by_file.get(fname, []))} + 新 {len(new_by_type.get(qtype, []))}）")

    idx = bank.rebuild_index()
    print("重建索引完成：total =", idx.get("total"))
    print("by_type =", idx.get("by_type"))
    print("by_knowledge =", idx.get("by_knowledge"))
    print("by_origin =", idx.get("by_origin"))

    # 最终核对
    problems = []
    if idx.get("total") != 10000:
        problems.append(f"total={idx.get('total')} != 10000")
    if idx.get("by_type") != TARGET_TYPE_TOTAL:
        problems.append(f"by_type={idx.get('by_type')} != {TARGET_TYPE_TOTAL}")
    for k, expect_total in TARGET_KNOWLEDGE_NEW.items():
        # 知识点统计允许原题多标签叠加，最终值 = 原题统计 + 新增配额
        old_k = 0
        for q in (q for arr in existing_by_file.values() for q in arr):
            if k in (q.get("knowledge") or []):
                old_k += 1
        if idx.get("by_knowledge", {}).get(k) != old_k + expect_total:
            problems.append(f"知识点 {k}: {idx.get('by_knowledge', {}).get(k)} != {old_k}+{expect_total}")
    if problems:
        print("最终核对失败：")
        for p in problems:
            print(" -", p)
        raise SystemExit(1)

    # 全量读取并校验唯一 id / stem
    all_items = []
    ids = set()
    stems = set()
    dup_ids, dup_stems = [], []
    shard_counts = {}
    for p in bank.iter_shard_files():
        if not re.match(r"^\d{4}-(单选|多选|填空|解答)\.json$", p.name):
            continue
        with p.open("r", encoding="utf-8") as f:
            arr = json.load(f)
        shard_counts[p.name] = len(arr)
        for q in arr:
            if q["id"] in ids:
                dup_ids.append(q["id"])
            ids.add(q["id"])
            s = q["stem"].strip()
            if s in stems:
                dup_stems.append(q["id"])
            stems.add(s)
            all_items.append(q)
    if dup_ids:
        problems.append(f"重复 id {len(dup_ids)} 个：{dup_ids[:5]}")
    if dup_stems:
        problems.append(f"重复题干 {len(dup_stems)} 个：{dup_stems[:5]}")
    if len(all_items) != 10000:
        problems.append(f"全量读取 {len(all_items)} != 10000")
    if problems:
        print("最终核对失败：")
        for p in problems:
            print(" -", p)
        raise SystemExit(1)

    report = {
        "generated_at": now_iso(),
        "total": len(all_items),
        "existing_kept": existing_count,
        "new_ai_parametric": len(new_questions),
        "by_type": idx.get("by_type"),
        "by_knowledge": idx.get("by_knowledge"),
        "by_origin": idx.get("by_origin"),
        "by_year": idx.get("by_year"),
        "shards": shard_counts,
        "new_by_knowledge_target": TARGET_KNOWLEDGE_NEW,
        "new_by_knowledge_actual": dict(know_counter),
        "families": family_stats,
        "truth_note": "新题全部为离线参数化原创题（AI 生成，非真题）；原题库保留真实题 20 道、AI 示例 52 道。真实题仍为 20 道，距 10000 道真实题目标差 9980 道。",
    }
    report_path = bank.DATA_DIR / "hard10000_report.json"
    bank._atomic_write_json(report_path, report)
    print(f"报告已写入：{report_path}")
    print("最终分片：", shard_counts)
    print("核对通过：10000 题，id 与题干均唯一。")


if __name__ == "__main__":
    main()