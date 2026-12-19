# -*- coding: utf-8 -*-
"""题库存取、校验、分片、索引与导入。

设计要点：
- 题库与代码分离，所有分片放在 data/questions/ 下，文件名 {year}-{type}.json。
- index.json 只保存统计与分片清单；前端列表/抽题走 API，不一次下发全库。
- 真实题、AI 示例均用 ai_generated / origin 字段明确区分，绝不混充。
"""
from __future__ import annotations

import csv
import io
import json
import os
import random
import re
import tempfile
import threading
from collections import Counter
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Iterable

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
QUESTIONS_DIR = DATA_DIR / "questions"
INDEX_FILE = QUESTIONS_DIR / "index.json"
IDMAP_FILE = QUESTIONS_DIR / "_idmap.json"

TYPES = ["单选", "多选", "填空", "解答"]
CHOICE_TYPES = {"单选", "多选"}
KNOWLEDGE = [
    "函数与导数",
    "数列",
    "三角与解三角形",
    "平面向量",
    "立体几何",
    "解析几何",
    "概率与统计",
    "不等式",
    "复数",
    "集合与逻辑",
]

REQUIRED_FIELDS = ["id", "year", "region", "exam", "number", "type", "difficulty", "difficulty_stars",
                   "time_limit", "knowledge", "stem", "options", "answer", "methods", "ai_generated", "source_url"]

_shard_cache: dict[str, tuple[float, list[dict]]] = {}
_cache_lock = threading.Lock()


def utc_now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def norm_space(text: Any) -> str:
    if text is None:
        return ""
    return re.sub(r"[ \t\r\f\v]+", " ", str(text)).strip()


def norm_stem_key(stem: str) -> str:
    """用于题干相似度去重：只保留汉字、字母、数字。"""
    return re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]", "", stem or "").lower()


def _atomic_write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def _to_bool(v: Any, default: bool = False) -> bool:
    if isinstance(v, bool):
        return v
    if v is None:
        return default
    if isinstance(v, (int, float)):
        return bool(v)
    s = str(v).strip().lower()
    if s in {"1", "true", "yes", "y", "是", "ai", "ai生成", "ai 生成"}:
        return True
    if s in {"0", "false", "no", "n", "否", ""}:
        return False
    return default


def _to_int(v: Any) -> int | None:
    if v is None or v == "":
        return None
    if isinstance(v, bool):
        return None
    try:
        return int(float(str(v).strip()))
    except (ValueError, TypeError):
        return None


def _parse_maybe_json(v: Any, fallback: Any) -> Any:
    if isinstance(v, (list, dict)):
        return v
    if v is None:
        return fallback
    s = str(v).strip()
    if not s:
        return fallback
    if s[0] in "[{":
        try:
            return json.loads(s)
        except json.JSONDecodeError:
            return fallback
    return fallback


def _normalize_methods(raw_methods: Any) -> tuple[list[dict], list[str]]:
    errors: list[str] = []
    methods: list[dict] = []
    if isinstance(raw_methods, str):
        raw_methods = _parse_maybe_json(raw_methods, [])
    if not isinstance(raw_methods, list):
        return [], ["methods 必须是数组"]
    for i, m in enumerate(raw_methods):
        if not isinstance(m, dict):
            errors.append(f"methods[{i}] 不是对象")
            continue
        name = norm_space(m.get("name"))
        idea = norm_space(m.get("idea"))
        steps = m.get("steps") if isinstance(m.get("steps"), list) else []
        pitfalls = m.get("pitfalls") if isinstance(m.get("pitfalls"), list) else []
        steps = [norm_space(x) for x in steps if norm_space(x)]
        pitfalls = [norm_space(x) for x in pitfalls if norm_space(x)]
        if not name:
            errors.append(f"methods[{i}] 缺少 name")
            continue
        clean = {
            "name": name,
            "idea": idea,
            "steps": steps,
            "pitfalls": pitfalls,
            "condition": norm_space(m.get("condition")),
        }
        for optional in ("source", "ai_supplemented"):
            if optional in m:
                clean[optional] = m[optional]
        methods.append(clean)
    return methods, errors


def validate_question(raw: dict, *, require_solution: bool = True) -> tuple[dict | None, list[str]]:
    """校验并规范一道题。返回 (clean, errors)；有错误时 clean 为 None。"""
    errors: list[str] = []
    if not isinstance(raw, dict):
        return None, ["题目必须是 JSON 对象"]

    qid = norm_space(raw.get("id"))
    if not qid:
        errors.append("缺少 id")
    elif len(qid) > 128:
        errors.append("id 过长（>128）")

    qtype = norm_space(raw.get("type"))
    if qtype not in TYPES:
        errors.append(f"type 非法：{qtype!r}（应为 单选/多选/填空/解答）")

    stem = (str(raw.get("stem") or "")).strip()
    if not stem:
        errors.append("缺少 stem（题干）")
    elif len(stem) > 12000:
        errors.append("stem 过长（>12000 字）")

    year = _to_int(raw.get("year"))
    if year is None:
        errors.append("year 必须是整数年份")
    elif year < 1990 or year > 2100:
        errors.append("year 超出合理范围")

    region = norm_space(raw.get("region"))
    exam = norm_space(raw.get("exam"))
    number = norm_space(raw.get("number"))
    if not region:
        errors.append("缺少 region")
    if not exam:
        errors.append("缺少 exam")

    difficulty = norm_space(raw.get("difficulty")) or "压轴"
    stars = _to_int(raw.get("difficulty_stars"))
    if stars is not None and stars not in (3, 4, 5):
        errors.append("difficulty_stars 只能是 3/4/5 或留空")
    time_limit = _to_int(raw.get("time_limit"))
    if time_limit is not None and not (20 <= time_limit <= 1800):
        errors.append("time_limit 应在 20~1800 秒之间或留空")

    knowledge_raw = raw.get("knowledge")
    if isinstance(knowledge_raw, str):
        s = knowledge_raw.strip()
        if s.startswith("["):
            knowledge_raw = _parse_maybe_json(s, [s])
        else:
            knowledge_raw = [x.strip() for x in re.split(r"[,，、;；|]", s) if x.strip()]
    if not isinstance(knowledge_raw, list):
        knowledge_raw = []
    knowledge: list[str] = []
    for k in knowledge_raw:
        k = norm_space(k)
        if k not in KNOWLEDGE:
            errors.append(f"knowledge 含非法标签：{k!r}")
        elif k not in knowledge:
            knowledge.append(k)
    if not knowledge:
        errors.append("knowledge 至少需要一个合法知识点标签")

    options_raw = raw.get("options")
    if isinstance(options_raw, str):
        s = options_raw.strip()
        if s.startswith("["):
            options_raw = _parse_maybe_json(s, [])
        else:
            options_raw = [x.strip() for x in re.split(r"\s*[|｜]\s*|\n+", s) if x.strip()]
    if options_raw is None:
        options_raw = []
    if not isinstance(options_raw, list):
        errors.append("options 必须是数组")
        options_raw = []
    options = [str(x).strip() for x in options_raw if str(x).strip()]
    if qtype in CHOICE_TYPES and len(options) < 2:
        errors.append("选择题 options 至少 2 项（通常 4 项）")
    if qtype in {"填空", "解答"} and options:
        options = []

    answer = (str(raw.get("answer") or "")).strip()
    if require_solution and not answer:
        errors.append("缺少 answer（答案/答案要点）")

    methods, m_errs = _normalize_methods(raw.get("methods"))
    errors.extend(m_errs)
    methods_limited = _to_bool(raw.get("methods_limited"), False)
    if require_solution:
        if len(methods) < 3 and not methods_limited:
            errors.append("methods 少于 3 种时，必须显式标记 methods_limited=true")
        if len(methods) == 0:
            errors.append("methods 不能为空")

    ai_generated = _to_bool(raw.get("ai_generated"), False)
    source_url = str(raw.get("source_url") or "").strip()
    if source_url and not re.match(r"^https?://", source_url):
        errors.append("source_url 必须是 http(s) URL 或留空")
    if not ai_generated and not source_url and not _to_bool(raw.get("is_sample"), False):
        # 真实题必须可追溯；AI 示例必须标 ai_generated；纯示例必须 is_sample
        errors.append("非 AI 生成题必须提供可追溯的 source_url（或显式 is_sample=true 的示例）")

    if errors:
        return None, errors

    origin = norm_space(raw.get("origin"))
    if not origin:
        origin = "ai_example" if ai_generated else ("sample" if _to_bool(raw.get("is_sample"), False) else "real")

    clean: dict[str, Any] = {
        "id": qid,
        "year": year,
        "region": region,
        "exam": exam,
        "number": number,
        "type": qtype,
        "difficulty": difficulty,
        "difficulty_stars": stars,
        "time_limit": time_limit,
        "knowledge": knowledge,
        "stem": stem,
        "options": options,
        "answer": answer,
        "methods": methods,
        "ai_generated": ai_generated,
        "source_url": source_url,
    }
    optional_fields = [
        "methods_limited", "methods_ai_supplemented", "origin", "is_sample", "curation_note",
        "generation_note", "answer_source", "figure_note", "explanation",
    ]
    for key in optional_fields:
        if key in raw and raw[key] not in (None, ""):
            clean[key] = raw[key]
    clean["origin"] = origin
    if methods_limited:
        clean["methods_limited"] = True
    return clean, []


def _ensure_dirs() -> None:
    QUESTIONS_DIR.mkdir(parents=True, exist_ok=True)


def shard_name(year: int, qtype: str) -> str:
    return f"{year}-{qtype}.json"


def iter_shard_files(questions_dir: Path | None = None) -> list[Path]:
    d = questions_dir or QUESTIONS_DIR
    if not d.exists():
        return []
    out = []
    for p in sorted(d.glob("*.json")):
        if p.name in {"index.json"} or p.name.startswith("_"):
            continue
        out.append(p)
    return out


def load_shard(file_name: str, questions_dir: Path | None = None) -> list[dict]:
    d = questions_dir or QUESTIONS_DIR
    path = d / file_name
    if not path.exists():
        return []
    mtime = path.stat().st_mtime
    key = str(path)
    with _cache_lock:
        cached = _shard_cache.get(key)
        if cached and cached[0] == mtime:
            return cached[1]
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        data = []
    with _cache_lock:
        _shard_cache[key] = (mtime, data)
    return data


def clear_cache() -> None:
    with _cache_lock:
        _shard_cache.clear()


def rebuild_index(questions_dir: Path | None = None, write_idmap: bool = True) -> dict:
    """扫描分片，生成 index.json 与 _idmap.json。"""
    d = questions_dir or QUESTIONS_DIR
    d.mkdir(parents=True, exist_ok=True)
    total = 0
    by_year: Counter = Counter()
    by_type: Counter = Counter()
    by_knowledge: Counter = Counter()
    by_origin: Counter = Counter()
    shards = []
    years: set[int] = set()
    regions: set[str] = set()
    id_map: dict[str, str] = {}

    for path in iter_shard_files(d):
        try:
            with path.open("r", encoding="utf-8") as f:
                items = json.load(f)
        except Exception:
            continue
        if not isinstance(items, list):
            continue
        count = 0
        for q in items:
            if not isinstance(q, dict) or not q.get("id"):
                continue
            total += 1
            count += 1
            yr = q.get("year")
            if isinstance(yr, int):
                by_year[str(yr)] += 1
                years.add(yr)
            by_type[str(q.get("type", ""))] += 1
            for k in q.get("knowledge") or []:
                by_knowledge[str(k)] += 1
            origin = q.get("origin") or ("ai_example" if q.get("ai_generated") else "real")
            by_origin[origin] += 1
            if q.get("region"):
                regions.add(str(q["region"]))
            id_map[str(q["id"])] = path.name
        if count:
            shards.append({"file": path.name, "count": count})

    index = {
        "total": total,
        "by_year": dict(sorted(by_year.items())),
        "by_type": {t: int(by_type.get(t, 0)) for t in TYPES},
        "by_knowledge": {k: int(by_knowledge.get(k, 0)) for k in KNOWLEDGE},
        "by_origin": dict(by_origin),
        "shards": shards,
        "years": sorted(years),
        "regions": sorted(regions),
        "generated_at": utc_now(),
        "schema_version": 1,
    }
    _atomic_write_json(d / "index.json", index)
    if write_idmap:
        _atomic_write_json(d / "_idmap.json", id_map)
    clear_cache()
    return index


def load_index(rebuild_if_missing: bool = True) -> dict:
    if INDEX_FILE.exists():
        try:
            with INDEX_FILE.open("r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    if rebuild_if_missing:
        return rebuild_index()
    return {"total": 0, "by_year": {}, "by_type": {}, "by_knowledge": {}, "shards": [], "years": [], "regions": []}


def _load_idmap() -> dict[str, str]:
    if not IDMAP_FILE.exists():
        rebuild_index()
    try:
        with IDMAP_FILE.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    rebuild_index()
    try:
        with IDMAP_FILE.open("r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def get_question(qid: str) -> dict | None:
    qid = str(qid or "").strip()
    if not qid:
        return None
    idmap = _load_idmap()
    file_name = idmap.get(qid)
    if not file_name or not (QUESTIONS_DIR / file_name).exists():
        rebuild_index()
        idmap = _load_idmap()
        file_name = idmap.get(qid)
    if not file_name:
        return None
    for q in load_shard(file_name):
        if str(q.get("id")) == qid:
            return q
    return None


def public_question(q: dict) -> dict:
    """做题前/判分前返回的数据：不含 answer / methods / explanation。"""
    keys = [
        "id", "year", "region", "exam", "number", "type", "difficulty", "difficulty_stars",
        "time_limit", "knowledge", "stem", "options", "ai_generated", "source_url", "origin",
        "is_sample", "methods_limited", "methods_ai_supplemented", "curation_note", "figure_note",
    ]
    pub = {k: q.get(k) for k in keys if k in q}
    pub["methods_count"] = len(q.get("methods") or [])
    pub["origin"] = q.get("origin") or ("ai_example" if q.get("ai_generated") else "real")
    return pub


def solution_payload(q: dict) -> dict:
    return {
        "id": q.get("id"),
        "answer": q.get("answer", ""),
        "answer_source": q.get("answer_source"),
        "methods": q.get("methods") or [],
        "methods_limited": bool(q.get("methods_limited", False)),
        "methods_ai_supplemented": bool(q.get("methods_ai_supplemented", False)),
        "origin": q.get("origin") or ("ai_example" if q.get("ai_generated") else "real"),
        "curation_note": q.get("curation_note"),
        "explanation": q.get("explanation"),
    }


def _all_questions_filtered(filters: dict, questions_dir: Path | None = None) -> list[dict]:
    idx = load_index()
    shards = idx.get("shards") or []
    qtype = filters.get("type")
    year = filters.get("year")
    # 只加载可能命中的分片
    candidate_files: list[str] = []
    for s in shards:
        fname = s.get("file", "")
        if qtype and not fname.endswith(f"-{qtype}.json"):
            continue
        if year and not fname.startswith(f"{year}-"):
            continue
        candidate_files.append(fname)
    knowledge = filters.get("knowledge")
    region = (filters.get("region") or "").strip()
    keyword = (filters.get("q") or "").strip().lower()
    origin = filters.get("origin")
    include_ai = filters.get("include_ai", True)

    out: list[dict] = []
    for fname in candidate_files:
        for q in load_shard(fname, questions_dir):
            if qtype and q.get("type") != qtype:
                continue
            if year and q.get("year") != int(year):
                continue
            if knowledge and knowledge not in (q.get("knowledge") or []):
                continue
            if region and region not in str(q.get("region", "")):
                continue
            if origin and (q.get("origin") or "real") != origin:
                continue
            if not include_ai and (q.get("ai_generated") or q.get("origin") == "ai_example"):
                continue
            if keyword:
                hay = (str(q.get("stem", "")) + " " + " ".join(q.get("knowledge") or []) + " " + str(q.get("region", ""))).lower()
                if keyword not in hay:
                    continue
            out.append(q)
    return out


def query_questions(filters: dict | None = None, page: int = 1, page_size: int = 12) -> dict:
    filters = filters or {}
    page = max(1, int(page or 1))
    page_size = min(50, max(1, int(page_size or 12)))
    items = _all_questions_filtered(filters)
    total = len(items)
    items.sort(key=lambda q: (int(q.get("year") or 0), str(q.get("id"))), reverse=True)
    start = (page - 1) * page_size
    page_items = [public_question(q) for q in items[start:start + page_size]]
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size if total else 0,
        "items": page_items,
    }


def random_question(filters: dict | None = None) -> dict | None:
    filters = dict(filters or {})
    prefer_unseen = bool(filters.pop("prefer_unseen", False))
    seen_ids = set(filters.pop("seen_ids", []) or [])
    pool = _all_questions_filtered(filters)
    if not pool:
        return None
    if prefer_unseen and seen_ids:
        unseen = [q for q in pool if str(q.get("id")) not in seen_ids]
        if unseen:
            pool = unseen
    return public_question(random.choice(pool))


def _parse_bool_cell(v: Any) -> bool:
    return _to_bool(v, False)


def _parse_row(row: dict) -> dict:
    item: dict[str, Any] = {}
    for key, value in row.items():
        if key is None:
            continue
        k = str(key).strip()
        if k == "":
            continue
        item[k] = value
    for key in ("knowledge", "options", "methods"):
        if isinstance(item.get(key), str):
            item[key] = _parse_maybe_json(item[key], item[key])
    for key in ("difficulty_stars", "time_limit", "year"):
        if key in item:
            item[key] = _to_int(item[key])
    if "difficulty_stars" in item and item["difficulty_stars"] is None and str(row.get("difficulty_stars") or "").strip() not in {"", "None", "null"}:
        # 保留非法输入，让校验报错
        raw = str(row.get("difficulty_stars")).strip()
        item["difficulty_stars"] = raw if raw.isdigit() else raw
    for key in ("ai_generated", "methods_limited", "methods_ai_supplemented", "is_sample"):
        if key in item and not isinstance(item[key], bool):
            item[key] = _parse_bool_cell(item[key])
    for key in ("id", "type", "stem", "answer", "region", "exam", "number", "difficulty", "source_url", "origin"):
        if key in item and item[key] is not None and not isinstance(item[key], str):
            item[key] = str(item[key])
    return item


def parse_import_bytes(filename: str, data: bytes) -> list[dict]:
    ext = Path(filename or "").suffix.lower()
    if ext == ".json":
        text = data.decode("utf-8-sig")
        obj = json.loads(text)
        if isinstance(obj, dict):
            if "questions" in obj and isinstance(obj["questions"], list):
                rows = obj["questions"]
            elif "id" in obj and "stem" in obj:
                rows = [obj]
            else:
                raise ValueError("JSON 顶层应为题目数组，或 {\"questions\": [...]}")
        elif isinstance(obj, list):
            rows = obj
        else:
            raise ValueError("JSON 顶层应为数组或包含 questions 的对象")
        return [r for r in rows if isinstance(r, dict)]
    if ext == ".csv":
        text = data.decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text))
        return [_parse_row(r) for r in reader]
    if ext in {".xlsx", ".xlsm"}:
        try:
            from openpyxl import load_workbook
        except ImportError as exc:
            raise ValueError("缺少 openpyxl，请先 pip install openpyxl") from exc
        wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        ws = wb.active
        rows_iter = ws.iter_rows(values_only=True)
        headers = [str(h).strip() if h is not None else "" for h in next(rows_iter, [])]
        rows = []
        for values in rows_iter:
            if values is None or all(v is None for v in values):
                continue
            row = {headers[i]: values[i] for i in range(min(len(headers), len(values))) if headers[i]}
            rows.append(_parse_row(row))
        wb.close()
        return rows
    raise ValueError("仅支持 .json / .csv / .xlsx 文件")


def import_items(
    items: Iterable[dict],
    *,
    dry_run: bool = True,
    split: bool = True,
    replace_existing: bool = False,
    dedupe_stems: bool = True,
) -> dict:
    """校验并（可选）写入分片。返回导入报告。"""
    _ensure_dirs()
    report: dict[str, Any] = {
        "total_rows": 0,
        "valid": 0,
        "invalid": 0,
        "duplicates": 0,
        "similar_duplicates": 0,
        "imported": 0,
        "updated": 0,
        "dry_run": dry_run,
        "split": split,
        "errors": [],
        "per_row": [],
    }
    existing_ids: set[str] = set()
    existing_stems: list[str] = []
    if split:
        idmap = _load_idmap()
        existing_ids = set(idmap.keys())
        # 只为计算相似重复，读取库内已有题干；题量较大时限制为同类型/年份候选中做比较
        for path in iter_shard_files():
            try:
                arr = load_shard(path.name)
            except Exception:
                continue
            for q in arr:
                existing_stems.append(norm_stem_key(str(q.get("stem", ""))))

    seen_ids: set[str] = set()
    seen_stems: list[str] = []
    valid_items: list[dict] = []

    for idx, raw in enumerate(items):
        report["total_rows"] += 1
        clean, errors = validate_question(raw)
        if errors or clean is None:
            report["invalid"] += 1
            report["errors"].append({"row": idx + 1, "id": (raw or {}).get("id") if isinstance(raw, dict) else None, "errors": errors})
            report["per_row"].append({"row": idx + 1, "ok": False, "errors": errors})
            continue
        qid = clean["id"]
        stem_key = norm_stem_key(clean["stem"])
        dup_reason = None
        if qid in seen_ids:
            dup_reason = f"文件内重复 id：{qid}"
        elif dedupe_stems and stem_key and any(stem_key == s for s in seen_stems):
            dup_reason = "文件内题干重复"
        elif qid in existing_ids and not replace_existing:
            dup_reason = f"库内已存在 id：{qid}"
        elif dedupe_stems and stem_key and any(stem_key == s for s in existing_stems):
            dup_reason = "与库内题目题干重复"
        if dup_reason:
            report["duplicates"] += 1
            report["per_row"].append({"row": idx + 1, "id": qid, "ok": False, "duplicate": dup_reason})
            continue
        # 近似重复（针对较长题干，避免把短题干误判）
        if dedupe_stems and len(stem_key) >= 60:
            similar = None
            for other in existing_stems + seen_stems:
                if abs(len(other) - len(stem_key)) > max(20, len(stem_key) * 0.15):
                    continue
                if SequenceMatcher(None, stem_key, other).ratio() >= 0.94:
                    similar = True
                    break
            if similar:
                report["similar_duplicates"] += 1
                report["duplicates"] += 1
                report["per_row"].append({"row": idx + 1, "id": qid, "ok": False, "duplicate": "题干高度相似（≥0.94）"})
                continue
        seen_ids.add(qid)
        if stem_key:
            seen_stems.append(stem_key)
        valid_items.append(clean)
        report["valid"] += 1
        report["per_row"].append({"row": idx + 1, "id": qid, "ok": True})

    if dry_run:
        return report

    if not split:
        out_path = DATA_DIR / "imported_questions.json"
        existing: list[dict] = []
        if out_path.exists():
            try:
                existing = json.loads(out_path.read_text(encoding="utf-8"))
            except Exception:
                existing = []
        # 去重后再合并
        id_set = {q.get("id") for q in existing}
        for q in valid_items:
            if q["id"] in id_set and replace_existing:
                existing = [q if e.get("id") == q["id"] else e for e in existing]
            elif q["id"] not in id_set:
                existing.append(q)
        _atomic_write_json(out_path, existing)
        report["imported"] = len(valid_items)
        report["output"] = str(out_path)
        return report

    groups: dict[str, list[dict]] = {}
    for q in valid_items:
        groups.setdefault(shard_name(q["year"], q["type"]), []).append(q)

    for fname, new_items in groups.items():
        path = QUESTIONS_DIR / fname
        arr: list[dict] = []
        if path.exists():
            try:
                arr = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                arr = []
        by_id = {str(q.get("id")): i for i, q in enumerate(arr)}
        for q in new_items:
            qid = q["id"]
            if qid in by_id:
                if replace_existing:
                    arr[by_id[qid]] = q
                    report["updated"] += 1
                else:
                    report["duplicates"] += 1
                continue
            by_id[qid] = len(arr)
            arr.append(q)
            report["imported"] += 1
        _atomic_write_json(path, arr)

    report["index"] = rebuild_index()
    return report


def import_bytes(filename: str, data: bytes, *, dry_run: bool = False, split: bool = True, replace_existing: bool = False) -> dict:
    try:
        items = parse_import_bytes(filename, data)
    except Exception as exc:
        return {
            "total_rows": 0, "valid": 0, "invalid": 0, "duplicates": 0, "imported": 0, "updated": 0,
            "dry_run": dry_run, "split": split, "errors": [{"row": 0, "id": None, "errors": [str(exc)]}],
            "fatal": str(exc),
        }
    return import_items(items, dry_run=dry_run, split=split, replace_existing=replace_existing)


def upsert_questions(items: Iterable[dict], *, replace_existing: bool = True) -> dict:
    return import_items(list(items), dry_run=False, split=True, replace_existing=replace_existing, dedupe_stems=False)