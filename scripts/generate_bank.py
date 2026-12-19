# -*- coding: utf-8 -*-
"""用 LLM 生成“压轴题”题库（兜底方案，全部标记 ai_generated=true / origin=ai_example）。

⚠️ 生成题不是真题，页面会显示“AI 生成”标签；严禁冒充真题。
生成结果先写入 data/generated_questions.json，再用 scripts/import_bank.py --split 入库。

用法：
  set AI_API_KEY=sk-xxx  （或在项目根 .env 中配置 AI_BASE_URL / AI_API_KEY / AI_MODEL）
  python scripts/generate_bank.py --count 10 --type 解答 --knowledge 函数与导数
  python scripts/generate_bank.py --count 20 --year 2026 --out data/generated_questions.json
  python scripts/generate_bank.py --count 5 --dry-run

没有配置 AI_API_KEY 时脚本会明确提示并退出（不伪造）。已有的 data/sample_questions.json
（52 道由 scripts/build_sample_bank.py 离线构造的参数化 AI 示例）可直接导入使用。
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend import bank  # noqa: E402

try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except Exception:  # noqa: BLE001
    pass

LOG_DIR = ROOT / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler(LOG_DIR / "generator.log", encoding="utf-8")],
)
log = logging.getLogger("generator")

TYPES = ["单选", "多选", "填空", "解答"]


def build_prompt(qtype: str, knowledge: str, stars: int, count: int, year: int) -> str:
    return f"""你是资深的高中数学命题老师。请原创 {count} 道高考数学“压轴题”难度的{qtype}题（知识点：{knowledge}，难度星级 {stars}/5，年份标注 {year}）。
要求：
1. 每道题必须数学严谨、答案正确、条件和结论自洽，计算量可控但思维含量高；
2. 每题给出至少 3 种不同且都可行的解题方法（若该题型客观上确实难以凑出 3 种，可给出 1~2 种并在 methods_limited 标 true）；
3. 只输出 JSON 数组，不要 Markdown 代码块，不要任何多余文字；数组每一项严格包含字段：
id（唯一字符串，如 "ai-{year}-{qtype}-{knowledge}-001"）、year（整数）、region（"AI 生成"）、exam（"AI 生成压轴题（非真题）"）、number（字符串）、type（"{qtype}"）、difficulty（"压轴"）、difficulty_stars（整数 {stars}）、time_limit（整数秒，可为 null）、knowledge（["{knowledge}"]）、stem（题干全文，公式用 $...$ LaTeX；选择题把选项写在 options 中）、options（字符串数组，非选择题为 []）、answer（答案或答案要点）、methods（数组，每项含 name、idea、steps 字符串数组、pitfalls 字符串数组、condition）、ai_generated（true）、source_url（""）。
注意：{qtype} 题型的格式要求 —— 单选 4 个选项且仅一个正确；多选 4 个选项、2~3 个正确；填空无选项；解答含 1~3 个小问。"""


def extract_json_array(text: str) -> list[dict]:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    try:
        obj = json.loads(text)
        if isinstance(obj, list):
            return [x for x in obj if isinstance(x, dict)]
        if isinstance(obj, dict) and isinstance(obj.get("questions"), list):
            return [x for x in obj["questions"] if isinstance(x, dict)]
        if isinstance(obj, dict):
            return [obj]
    except Exception:  # noqa: BLE001
        pass
    start = text.find("[")
    end = text.rfind("]")
    if start != -1 and end > start:
        arr = json.loads(text[start:end + 1])
        if isinstance(arr, list):
            return [x for x in arr if isinstance(x, dict)]
    raise ValueError("模型输出不是合法 JSON 数组")


def call_llm(messages: list[dict], retry: int = 1, timeout: int = 180) -> str:
    base_url = os.getenv("AI_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3").rstrip("/")
    api_key = os.getenv("AI_API_KEY", "").strip()
    model = os.getenv("AI_MODEL", "deepseek-v4-1-flash-261214")
    effort = os.getenv("AI_REASONING_EFFORT", "max").strip().lower()
    payload = {"model": model, "messages": messages, "temperature": 0.6}
    if effort and effort not in {"default", "none"}:
        payload["reasoning_effort"] = effort
    last_err: Exception | None = None
    for attempt in range(retry + 1):
        try:
            resp = requests.post(
                f"{base_url}/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json=payload,
                timeout=timeout,
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            log.warning("LLM 调用失败（第 %s 次）：%s", attempt + 1, exc)
            time.sleep(1.5)
    raise RuntimeError(f"LLM 调用失败：{last_err}")


def normalize_generated(item: dict, *, qtype: str, knowledge: str, stars: int, year: int, seq: int, batch_tag: str) -> dict:
    item = dict(item or {})
    item["id"] = f"ai-{year}-{qtype}-{batch_tag}-{seq:03d}"
    item["year"] = year
    item["region"] = item.get("region") or "AI 生成"
    item["exam"] = item.get("exam") or "AI 生成压轴题（非真题）"
    item["number"] = str(item.get("number") or seq)
    item["type"] = qtype
    item["difficulty"] = "压轴"
    item["difficulty_stars"] = stars
    item["knowledge"] = [knowledge]
    item["ai_generated"] = True
    item["is_sample"] = True
    item["origin"] = "ai_example"
    item["source_url"] = ""
    item["methods_ai_supplemented"] = True
    item["generation_note"] = "由 scripts/generate_bank.py 调用大模型原创生成，非真题；仅供思路训练，请核对后使用。"
    if qtype not in ("单选", "多选"):
        item["options"] = []
    if len(item.get("methods") or []) < 3:
        item["methods_limited"] = True
    return item


def main() -> int:
    parser = argparse.ArgumentParser(description="用 LLM 原创生成压轴题（全部标记 AI 生成）")
    parser.add_argument("--count", type=int, default=6, help="生成题目数量（默认 6）")
    parser.add_argument("--type", dest="qtype", default="解答", choices=TYPES, help="题型")
    parser.add_argument("--knowledge", default="函数与导数", choices=bank.KNOWLEDGE, help="知识点标签")
    parser.add_argument("--stars", type=int, default=4, choices=[3, 4, 5], help="难度星级")
    parser.add_argument("--year", type=int, default=datetime.now().year, help="标注年份")
    parser.add_argument("--batch-size", type=int, default=2, help="每次请求生成的题数")
    parser.add_argument("--out", default="data/generated_questions.json", help="输出 JSON 文件")
    parser.add_argument("--dry-run", action="store_true", help="只生成与校验，不写入输出文件")
    args = parser.parse_args()

    api_key = os.getenv("AI_API_KEY", "").strip()
    if not api_key:
        print("[错误] 未检测到 AI_API_KEY。请先在项目根目录 .env 中配置 AI_BASE_URL / AI_API_KEY / AI_MODEL，")
        print("       或直接使用已有的离线 AI 示例：data/sample_questions.json（52 道，运行 python scripts/import_bank.py data/sample_questions.json --split）。")
        return 2

    out_path = Path(args.out)
    if not out_path.is_absolute():
        out_path = ROOT / out_path
    collected: list[dict] = []
    if out_path.exists():
        try:
            collected = json.loads(out_path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            collected = []
    existing_ids = {x.get("id") for x in collected if isinstance(x, dict)}
    batch_tag = datetime.now().strftime("%m%d%H%M")
    seq = 1
    batch_size = max(1, min(args.batch_size, 5))
    created = 0
    failed = 0
    while created < args.count:
        need = min(batch_size, args.count - created)
        prompt = build_prompt(args.qtype, args.knowledge, args.stars, need, args.year)
        log.info("请求生成 %s 道（已有 %s/%s）…", need, created, args.count)
        try:
            content = call_llm([{"role": "system", "content": "你是严谨的高中数学命题老师，只输出合法 JSON。"},
                                {"role": "user", "content": prompt}], retry=1, timeout=90)
            arr = extract_json_array(content)
        except Exception as exc:  # noqa: BLE001
            failed += 1
            log.error("生成失败：%s", exc)
            if failed >= 3:
                print("[中止] 连续 3 次生成失败，已保留成功结果。")
                break
            continue
        for raw in arr[:need]:
            item = normalize_generated(raw, qtype=args.qtype, knowledge=args.knowledge, stars=args.stars,
                                       year=args.year, seq=seq, batch_tag=batch_tag)
            while item["id"] in existing_ids:
                seq += 1
                item["id"] = f"ai-{args.year}-{args.qtype}-{batch_tag}-{seq:03d}"
            clean, errs = bank.validate_question(item)
            seq += 1
            if errs or clean is None:
                log.warning("校验失败，跳过：%s", errs)
                continue
            existing_ids.add(clean["id"])
            collected.append(clean)
            created += 1
            if created >= args.count:
                break
        time.sleep(0.8)

    print(f"生成完成：成功 {created} 道（均标记 ai_generated=true / origin=ai_example），失败批次 {failed}，累计文件内 {len(collected)} 道。")
    if args.dry_run:
        print("DRY-RUN：未写入文件。")
        return 0
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(collected, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"已写入：{out_path}")
    print(f"入库命令：python scripts/import_bank.py {args.out} --split --replace --no-dedupe-stems")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())