# -*- coding: utf-8 -*-
"""10000 题参数化原创题库生成器 · 公共工具与题族注册表。

所有题族均为参数化原创题（非真题），统一由 build_ai_hard_bank.py 包装为
ai_generated=true / origin=ai_example 并校验入库。
"""
from __future__ import annotations

import math
import random
import zlib
from fractions import Fraction
from typing import Any, Callable, Iterable, Iterator

FAMILIES: dict[str, dict[str, Any]] = {}


def hseed(*key: Any) -> int:
    """跨进程稳定的整数种子（不要用内置 hash，字符串哈希带随机盐）。"""
    return zlib.crc32(repr(key).encode("utf-8")) & 0x7FFFFFFF


def family(name: str, qtype: str, knowledge: str):
    """注册一个题族。被装饰函数是无参生成器，产出原始题目 dict。"""

    def deco(fn: Callable[[], Iterator[dict]]):
        if name in FAMILIES:
            raise ValueError(f"重复题族：{name}")
        FAMILIES[name] = {"name": name, "qtype": qtype, "knowledge": knowledge, "fn": fn}
        return fn

    return deco


def M(name: str, idea: str, steps: Iterable[str], pitfalls: Iterable[str], condition: str) -> dict:
    steps = [str(s).strip() for s in steps if str(s).strip()]
    pitfalls = [str(p).strip() for p in pitfalls if str(p).strip()]
    if not steps:
        steps = [idea or name]
    if not pitfalls:
        pitfalls = ["注意公式适用条件与等号成立条件。"]
    return {"name": name.strip(), "idea": (idea or name).strip(), "steps": steps, "pitfalls": pitfalls, "condition": condition.strip()}


def F(x: Any, den: int | None = None) -> Fraction:
    if den is not None:
        return Fraction(x, den)
    if isinstance(x, Fraction):
        return x
    if isinstance(x, float):
        return Fraction(x).limit_denominator(10 ** 6)
    if isinstance(x, str):
        return Fraction(x)
    return Fraction(x, 1)


def fs(x: Any) -> str:
    """Fraction/int → 最简分数文本（整数不带分母）。"""
    f = F(x)
    if f.denominator == 1:
        return str(f.numerator)
    return f"{f.numerator}/{f.denominator}"


def f_latex_frac(x: Any) -> str:
    f = F(x)
    return str(f.numerator) if f.denominator == 1 else f"{f.numerator}/{f.denominator}"


def pi_frac(coef: Any) -> str:
    """π 的有理倍数 → 文本，如 1/6 → π/6，5/6 → 5π/6，1 → π，0 → 0。"""
    f = F(coef)
    if f.numerator == 0:
        return "0"
    n, d = f.numerator, f.denominator
    sign = "-" if n < 0 else ""
    n = abs(n)
    if d == 1:
        return f"{sign}{n}π" if n != 1 else f"{sign}π"
    num = f"{n}π" if n != 1 else "π"
    return f"{sign}{num}/{d}"


def is_square(n: int) -> int | None:
    if n < 0:
        return None
    r = math.isqrt(n)
    return r if r * r == n else None


def pythagorean_pairs(limit: int = 120, *, a_gt_b: bool = True) -> list[tuple[int, int, int]]:
    """枚举 (A,B,c) 满足 A²+B²=c²，1≤A,B≤limit；按 A>B（或 B>A）过滤。"""
    out = []
    for a in range(1, limit + 1):
        for b in range(1, limit + 1):
            if a_gt_b and a <= b:
                continue
            c = is_square(a * a + b * b)
            if c:
                out.append((a, b, c))
    return out


def _unique_distractors(correct: str, pool: Iterable[str], seed: int, need: int = 3) -> list[str]:
    rng = random.Random(seed)
    cand = []
    for p in pool:
        p = str(p)
        if p != correct and p not in cand:
            cand.append(p)
    if len(cand) < need:
        # 用 correct±k 兜底
        suffix = 1
        while len(cand) < need:
            alt = f"{correct}（变式{suffix}）"
            if alt not in cand and alt != correct:
                cand.append(alt)
            suffix += 1
    rng.shuffle(cand)
    return cand[:need]


def single(stem: str, correct: str, distractors: Iterable[str], methods: list[dict], *, stars: int = 4, seed: int = 0) -> dict:
    """单选题：4 选项，答案形如 B（value）。"""
    correct = str(correct)
    wrong = _unique_distractors(correct, distractors, seed, 3)
    rng = random.Random(seed * 7919 + 17)
    pos = rng.randrange(4)
    opts = list(wrong)
    opts.insert(pos, correct)
    letters = "ABCD"
    options = [f"{letters[i]}. {opts[i]}" for i in range(4)]
    return {
        "stem": stem.strip(),
        "options": options,
        "answer": f"{letters[pos]}（{correct}）",
        "methods": methods,
        "stars": stars,
    }


def multi(stem: str, pairs: Iterable[tuple[str, bool]], methods: list[dict], *, stars: int = 4, seed: int = 0) -> dict:
    """多选题：从 (文本, 是否正确) 中取 4 项，要求 2~3 项正确。"""
    arr = [(str(t), bool(ok)) for t, ok in pairs]
    if len(arr) != 4:
        raise ValueError("多选题需要恰好 4 个选项")
    k = sum(1 for _, ok in arr if ok)
    if k not in (2, 3):
        raise ValueError(f"多选题正确项数量必须为 2 或 3，当前 {k}")
    rng = random.Random(seed * 104729 + 31)
    rng.shuffle(arr)
    letters = "ABCD"
    ans = "".join(letters[i] for i, (_, ok) in enumerate(arr) if ok)
    options = [f"{letters[i]}. {arr[i][0]}" for i in range(4)]
    return {"stem": stem.strip(), "options": options, "answer": ans, "methods": methods, "stars": stars}


def fill(stem: str, answer: str, methods: list[dict], *, stars: int = 4) -> dict:
    return {"stem": stem.strip(), "options": [], "answer": str(answer), "methods": methods, "stars": stars}


def solve(stem: str, answer: str, methods: list[dict], *, stars: int = 4) -> dict:
    return {"stem": stem.strip(), "options": [], "answer": str(answer), "methods": methods, "stars": stars}


def shuffled(seq: Iterable, seed: int) -> list:
    arr = list(seq)
    random.Random(seed).shuffle(arr)
    return arr


def true_false_multi(stem: str, pool: list[tuple[str, bool]], seed: int, methods: list[dict], *, stars: int = 4, need_true: int | None = None) -> dict | None:
    """从候选 (陈述, 真假) 池中挑 4 条，凑成 2~3 条真；同文本去重。返回 multi 或 None。

    pool 中文本允许重复（但会去重）；若候选数量不足或无法配成 2~3 真返回 None。
    """
    seen = set()
    ded = []
    for text, ok in pool:
        text = str(text)
        if text in seen:
            continue
        seen.add(text)
        ded.append((text, bool(ok)))
    trues = [x for x in ded if x[1]]
    falses = [x for x in ded if not x[1]]
    rng = random.Random(seed)
    rng.shuffle(trues)
    rng.shuffle(falses)
    options_sets: list[list[tuple[str, bool]]] = []
    for nt in (2, 3):
        if need_true is not None and nt != need_true:
            continue
        nf = 4 - nt
        if len(trues) >= nt and len(falses) >= nf:
            options_sets.append(trues[:nt] + falses[:nf])
    if not options_sets:
        return None
    chosen = options_sets[rng.randrange(len(options_sets))]
    # 选项内部也打乱，让正确项分布随机
    rng.shuffle(chosen)
    letters = "ABCD"
    ans = "".join(letters[i] for i, (_, ok) in enumerate(chosen) if ok)
    options = [f"{letters[i]}. {chosen[i][0]}" for i in range(4)]
    return {"stem": stem.strip(), "options": options, "answer": ans, "methods": methods, "stars": stars}