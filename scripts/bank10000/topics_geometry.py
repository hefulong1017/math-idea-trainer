# -*- coding: utf-8 -*-
"""10000 题生成器 · 立体几何 + 解析几何。"""
from __future__ import annotations

import math
from fractions import Fraction

from .common import F, M, family, fill, fs, hseed, is_square, multi, pi_frac, shuffled, single, solve, true_false_multi


# ------------------------------------------------------------ 根式/分式格式化


def _squarefree_split(n: int) -> tuple[int, int]:
    """n = k²·m，返回 (k, m)，m 无平方因子。"""
    k = 1
    m = n
    p = 2
    while p * p <= m:
        while m % (p * p) == 0:
            k *= p
            m //= p * p
        p += 1
    return k, m


def _vsub(var: str, c: int) -> str:
    """var - c 的文本。"""
    if c == 0:
        return var
    return f"{var}-{c}" if c > 0 else f"{var}+{-c}"


def _dist_expr(k: int, cx: int, cy: int, m: int) -> str:
    """直线 kx-y+m=0 在 (cx,cy) 处的分子表达式。"""
    if k == 0:
        return f"|{_vsub(str(cy), m)}|"
    core = f"{k}×({cx})-({cy})"
    if m > 0:
        core += f"+{m}"
    elif m < 0:
        core += f"-{abs(m)}"
    return f"|{core}|"


def _rad_term(coef: Fraction | int, m: int) -> str:
    """coef·√m 的规范文本。"""
    f = F(coef)
    n, d = f.numerator, f.denominator
    if n == 0:
        return "0"
    sign = "-" if n < 0 else ""
    n = abs(n)
    num = "" if n == 1 else str(n)
    s = f"{sign}{num}√{m}" if m != 1 else f"{sign}{num or 1}"
    if d != 1:
        s += f"/{d}"
    return s


def _sqrt_q(fr: Fraction) -> str:
    """√(有理数) 的最简文本；要求 fr>0。"""
    f = F(fr)
    if f < 0:
        return "无实数"
    N = f.numerator * f.denominator
    D = f.denominator
    k, m = _squarefree_split(N)
    coef = F(k, D)
    if m == 1:
        return fs(coef)
    return _rad_term(coef, m)


def _over_sqrt_frac(num: int, N: int) -> str:
    """num/√N 的有理化最简文本。"""
    k, m = _squarefree_split(N)
    if m == 1:
        return fs(F(num, k))
    # num/(k√m) = num√m/(k m)
    return _rad_term(F(num, k * m), m)


def _pyth_triples_all(leg_limit: int = 45, hyp_limit: int = 90):
    """枚举 (x,y,z) 整数直角三角形，x<y≤leg_limit，z≤hyp_limit。"""
    out = []
    for x in range(3, leg_limit + 1):
        for y in range(x + 1, leg_limit + 1):
            z = is_square(x * x + y * y)
            if z and z <= hyp_limit:
                out.append((x, y, z))
    return sorted(set(out))


# ============================================================ 立体几何


@family("g1a_cuboid_sphere_single", "单选", "立体几何")
def g1a_cuboid_sphere_single():
    count = 0
    for a in range(1, 16):
        for b in range(a, 16):
            for c in range(b, 16):
                L = 4 * (a + b + c)
                S = 2 * (a * b + b * c + c * a)
                T = a * a + b * b + c * c
                correct = f"{T}π"
                stem = (
                    f"已知长方体的棱长之和为 {L}，表面积为 {S}，则该长方体外接球的表面积为（ ）"
                )
                wrong = [f"{T + 4}π", f"{S}π", f"{2 * T}π", f"{(L // 4) ** 2}π", f"{T - 2}π"]
                methods = [
                    M("公式法", "长方体外接球直径等于体对角线，半径 R=√(a²+b²+c²)/2。",
                      [f"设长方体从同一顶点出发的三条棱为 a,b,c，则 4(a+b+c)={L} ⇒ a+b+c={L // 4}；2(ab+bc+ca)={S} ⇒ ab+bc+ca={S // 2}。",
                       f"外接球直径 d=√(a²+b²+c²)，所以 S_球=4πR²=πd²=π(a²+b²+c²)。",
                       f"由 (a+b+c)²=a²+b²+c²+2(ab+bc+ca) 得 a²+b²+c²=({L // 4})²-2×{S // 2}={T}，故表面积为 {correct}。"],
                      ["外接球半径是体对角线的一半，4πR²=πd²；不要漏 π 或把半径当直径。"],
                      "长方体的外接球。"),
                    M("代数恒等式法", "用完全平方公式把 a²+b²+c² 转化为棱长和与表面积。",
                      [f"a+b+c={L // 4}，ab+bc+ca={S // 2}。",
                       f"a²+b²+c²=(a+b+c)²-2(ab+bc+ca)={L // 4}²-2×{S // 2}={T}。",
                       f"外接球表面积 S=4πR²=π(a²+b²+c²)={correct}。"],
                      ["完全平方公式展开时是减 2(ab+bc+ca)，不要写成加。"],
                      "已知棱长和与表面积。"),
                    M("补形/体对角线法", "把长方体补成外接球，球直径即体对角线；也可用坐标算体对角线。",
                      [f"以同一顶点为原点，三条棱为坐标轴，则对角顶点坐标为 ({a},{b},{c})（具体三棱长由方程可解但不唯一，T 唯一）。",
                       f"体对角线长 d=√(a²+b²+c²)=√{T}，外接球表面积=πd²={correct}。"],
                      ["底面式 S=πd² 而非 4πd²；d 是直径。"],
                      "补形法。"),
                ]
                yield single(stem, correct, wrong, methods, stars=4, seed=hseed("g1a", a, b, c))
                count += 1
                if count >= 200:
                    return


@family("g1b_tetra_sphere_single", "单选", "立体几何")
def g1b_tetra_sphere_single():
    count = 0
    for a in range(1, 31):
        for mode in (0, 1, 2):
            if mode == 0:
                correct = f"{fs(F(3 * a * a, 2))}π"
                stem = f"已知正四面体的棱长为 {a}，则其外接球的表面积为（ ）"
                wrong = [f"{fs(F(a * a, 2))}π", f"{fs(F(3 * a * a, 4))}π", f"{fs(F(a * a, 6))}π", f"{fs(F(3 * a * a, 2))}π + 1"]
                methods = [
                    M("补形正方体法", "把正四面体嵌入棱长为 a/√2 的正方体，外接球相同。",
                      [f"正四面体棱长 {a}，可看作正方体面对角线；正方体棱长 t 满足 √2 t={a}，即 t={a}/√2。",
                       f"正方体外接球直径 d=√3 t=√3×{a}/√2，半径 R=√6×{a}/4。",
                       f"外接球表面积 S=4πR²=4π×(6×{a * a}/16)=3×{a * a}π/2={correct}。"],
                      ["嵌入正方体时棱长关系是面对角线；不要忘记 R 是直径的一半。"],
                      "正四面体补形为正方体。"),
                    M("轴截面/勾股定理法", "球心在高线上，利用底面外接圆半径与勾股定理求 R。",
                      [f"正四面体高 h=√(2/3)a，底面外接圆半径 r=√3 a/3；设球心距底面 d=h-R。",
                       f"由 R²=r²+d²=r²+(h-R)² 解得 R=√6 a/4={_sqrt_q(F(6 * a * a, 16))}。",
                       f"表面积 S=4πR²=4π×{fs(F(6 * a * a, 16))}={correct}。"],
                      ["球心到底面的距离是 h-R 而不是 R；底面外接圆半径是 √3a/3。"],
                      "正四面体外接球。"),
                    M("公式记忆+比例验证法", "正四面体外接球半径 R=√6a/4、内切球半径 r=√6a/12（R=3r），直接用公式。",
                      [f"R=√6a/4=√6×{a}/4，S=4πR²=3πa²/2={correct}。",
                       f"也可用 R:r=3:1、r=√6a/12 验证；选项 {correct} 符合。"],
                      ["公式中 R 与 r 的比例是 3:1；不要与棱切球半径 √2a/4 混淆。"],
                      "正四面体外接球。"),
                ]
            elif mode == 1:
                correct = f"{fs(F(a * a, 6))}π"
                stem = f"已知正四面体的棱长为 {a}，则其内切球的表面积为（ ）"
                wrong = [f"{fs(F(a * a, 2))}π", f"{fs(F(a * a, 12))}π", f"{fs(F(3 * a * a, 2))}π", f"{fs(F(a * a, 6))}π + 1"]
                methods = [
                    M("等体积法", "内切球球心到四个面距离相等，由 V=1/3·S_表·r 求 r。",
                      [f"正四面体表面积 S_表=4×(√3/4)a²=√3 a²={_sqrt_q(F(3 * a ** 4))}（数值勿需展开）；体积 V=√2 a³/12。",
                       f"由 V=1/3·S_表·r 得 r=3V/S_表=(√6/12)a={_sqrt_q(F(6 * a * a, 144))}。",
                       f"内切球表面积 S=4πr²=4π×(6a²/144)=πa²/6={correct}。"],
                      ["正四面体表面积是四个面的面积之和；等体积公式中系数是 1/3。"],
                      "等体积法求内切球。"),
                    M("补形/比值法", "正四面体外接球与内切球同心，R=3r，先求 R 再求 r。",
                      [f"外接球半径 R=√6a/4；由 R=3r 得 r=√6a/12。",
                       f"内切球表面积 S=4πr²=4π×(6a²/144)=πa²/6={correct}。"],
                      ["R=3r 只对正四面体成立；不要套用到一般棱锥。"],
                      "正四面体比值。"),
                    M("轴截面/勾股定理法", "取一个面与高线作轴截面，球心到面距离为 r，球心到顶点距离 R=h-r。",
                      [f"高 h=√6a/3；内切球球心在高上，r=√6a/12。",
                       f"验证：r=(1/4)h=√6a/12；S=4πr²=πa²/6={correct}。"],
                      ["内切球半径是高 h 的 1/4，不是 1/3。"],
                      "轴截面。"),
                ]
            else:
                correct = _rad_term(F(a ** 3, 8), 6) + "π"
                stem = f"已知正四面体的棱长为 {a}，则其外接球的体积为（ ）"
                wrong = [
                    _rad_term(F(a ** 3, 8), 3) + "π",
                    _rad_term(F(a ** 3, 6), 6) + "π",
                    _rad_term(F(2 * a ** 3, 3), 6) + "π",
                    _rad_term(F(a ** 3, 8), 6) + "π + 1",
                ]
                methods = [
                    M("公式法", "外接球半径 R=√6a/4，体积 V=4πR³/3。",
                      [f"R=√6×{a}/4={_sqrt_q(F(6 * a * a, 16))}。",
                       f"V=4π/3×R³=4π/3×(6√6 a³/64)=√6πa³/8={correct}。"],
                      ["R³ 中 (√6)³=6√6，不要算成 6；最后约分。"],
                      "正四面体外接球体积。"),
                    M("补形正方体法", "嵌入正方体，体对角线为球直径，再算体积。",
                      [f"正方体棱长 t={a}/√2，体对角线 d=√3 t=√6 a/2，R=d/2=√6a/4。",
                       f"V=4πR³/3={correct}。"],
                      ["体对角线是直径 2R，算体积前要除以 2。"],
                      "补形法求体积。"),
                    M("比例/检验法", "用 R=√6a/4 与体积公式，检验选项的系数与次数。",
                      [f"R³=(√6a/4)³=6√6 a³/64=3√6a³/32。",
                       f"V=4π/3×3√6a³/32=√6πa³/8，与选项 {correct} 一致。"],
                      ["系数化简：4/3×3/32=1/8。"],
                      "公式检验。"),
                ]
            yield single(stem, correct, wrong, methods, stars=4, seed=hseed("g1b", a, mode))
            count += 1
            if count >= 120:
                return


@family("g1c_cone_metric_single", "单选", "立体几何")
def g1c_cone_metric_single():
    count = 0
    triples = []
    for x, y, z in _pyth_triples_all(60, 100):
        triples.append((x, y, z))
        triples.append((y, x, z))
    for r, h, l in triples:
        for mode in (0, 1, 2):
            if mode == 0:
                correct = f"{r * l}π"
                stem = f"已知圆锥的底面半径为 {r}，高为 {h}，则其侧面积为（ ）"
                wrong = [f"{fs(F(r * r * h, 3))}π", f"{r * h}π", f"{r * (r + l)}π", f"{2 * r * l}π"]
                ask = "侧面积"
            elif mode == 1:
                correct = f"{fs(F(r * r * h, 3))}π"
                stem = f"已知圆锥的底面半径为 {r}，高为 {h}，则其体积为（ ）"
                wrong = [f"{fs(F(r * r * l, 3))}π", f"{r * r * h}π", f"{fs(F(2 * r * r * h, 3))}π", f"{r * h}π"]
                ask = "体积"
            else:
                correct = f"{r * (r + l)}π"
                stem = f"已知圆锥的底面半径为 {r}，高为 {h}，则其表面积为（ ）"
                wrong = [f"{r * l}π", f"{r * (r + h)}π", f"{fs(F(r * r * h, 3))}π", f"{(2 * r + l) * r}π"]
                ask = "表面积"
            methods = [
                M("轴截面/勾股定理法", "圆锥的轴截面是等腰三角形，母线 l=√(r²+h²)。",
                  [f"底面半径 r={r}，高 h={h}，母线 l=√(r²+h²)=√({r * r}+{h * h})={l}。",
                   (f"侧面积 S_侧=πrl=π×{r}×{l}={correct}。" if mode == 0 else
                    f"体积 V=1/3·πr²h=1/3×π×{r * r}×{h}={correct}。" if mode == 1 else
                    f"侧面积 πrl={r * l}π，底面积 πr²={r * r}π，表面积={r * l}π+{r * r}π={correct}。")],
                  ["母线 l 不是高 h；侧面积用母线，体积用高，不要混用。"],
                  "圆锥基本量。"),
                M("展开图/公式法", "侧面展开图是扇形，弧长=2πr、半径=l，扇形面积=1/2·弧长·l=πrl。",
                  [f"母线 l={l}；扇形弧长 2πr=2π×{r}，侧面积 S=1/2×2πr×l=πrl={r * l}π。",
                   (f"侧面积为 {correct}；若求体积则 V=1/3πr²h={fs(F(r * r * h, 3))}π。" if mode == 0 else
                    f"底面积 πr²={r * r}π；体积 V=1/3×{r * r}π×{h}={correct}。" if mode == 1 else
                    f"加上底面积 πr²={r * r}π 得 S_表={correct}。")],
                  ["扇形面积公式中弧长是底面周长 2πr，不是 πr。"],
                  "展开图法。"),
                M("比例/体积公式检验法", "利用 V=1/3πr²h、S_侧=πrl 逐项代入检验。",
                  [f"l={l}；πrl={r * l}π，1/3πr²h={fs(F(r * r * h, 3))}π，πr(r+l)={r * (r + l)}π。",
                   f"题目求{ask}，答案为 {correct}。"],
                  ["先判断题目问的是侧面积、体积还是表面积；表面积要加底面积。"],
                  "公式检验。"),
            ]
            yield single(stem, correct, wrong, methods, stars=4, seed=hseed("g1c", r, h, l, mode))
            count += 1
            if count >= 180:
                return


@family("g2_cuboid_props_multi", "多选", "立体几何")
def g2_cuboid_props_multi():
    count = 0
    for a in range(1, 7):
        for b in range(1, 7):
            for c in range(1, 7):
                stem = (
                    f"在长方体 ABCD-A₁B₁C₁D₁ 中，AB={a}，AD={b}，AA₁={c}，则下列结论正确的是（ ）"
                )
                T = a * a + b * b + c * c
                pool = [
                    ("AC₁ 的长为 √(a²+b²+c²)", True),
                    ("AC₁ 的长为 a+b+c", False),
                    ("长方体外接球的表面积为 π(a²+b²+c²)", True),
                    ("长方体外接球的表面积为 4π(a²+b²+c²)", False),
                    ("三棱锥 A₁-ABD 的体积为 abc/6", True),
                    ("三棱锥 A₁-ABD 的体积为 abc/3", False),
                    ("异面直线 AB 与 B₁C 所成角为 90°", True),
                    ("AB 与 B₁C 平行", False),
                    ("直线 BD₁ 与平面 ABCD 所成角的正切值为 c/√(a²+b²)", True),
                    ("直线 BD₁ 与平面 ABCD 所成角的正切值为 c/a", False),
                    ("该长方体的表面积为 2(ab+bc+ca)", True),
                    ("A₁C⊥BD", a == b),
                    ("AC₁⊥BD", False),
                ]
                methods = [
                    M("坐标法", "以 A 为原点，AB、AD、AA₁ 为 x、y、z 轴建系，用向量判断垂直、成角。",
                      [f"取 A(0,0,0)，B({a},0,0)，D(0,{b},0)，A₁(0,0,{c})，C({a},{b},0)，B₁({a},0,{c})，C₁({a},{b},{c})，D₁(0,{b},{c})。",
                       f"AC₁=({a},{b},{c})，长 √{T}；BD=(-{a},{b},0)，A₁C=({a},{b},-{c})，A₁C·BD={b * b}-{a * a}；AB=({a},0,0)，B₁C=(0,{b},-{c})，点积=0，故 AB⊥B₁C。",
                       f"BD₁=(-{a},{b},{c})，与平面 ABCD 所成角的正弦为 {c}/√{T}，正切为 {c}/√({a * a}+{b * b})；三棱锥 A₁-ABD 体积=1/6×{a}×{b}×{c}=abc/6；外接球表面积=π(a²+b²+c²)。逐项核对选项。"],
                      ["A₁C·BD=b²-a²，只有 a=b 时才垂直；B₁C 的坐标是 (0,b,-c) 不要写成 (0,b,c)。"],
                      "长方体中的线面关系与度量。"),
                    M("几何判定定理/三垂线法", "用线面垂直判定、三垂线定理及几何体体积公式判断。",
                      ["AB⊥平面 BCC₁B₁，而 B₁C⊂平面 BCC₁B₁，所以 AB⊥B₁C；AC₁ 为体对角线，长 √(a²+b²+c²)。",
                       "A₁A⊥底面 ABD，故 A₁A 为三棱锥 A₁-ABD 的高，体积=1/3×1/2·ab×c=abc/6；长方体外接球直径即 AC₁，表面积=πAC₁²=π(a²+b²+c²)。",
                       "BD₁ 在底面的射影为 BD，∠D₁BD 为线面角，tan∠D₁BD=DD₁/BD=c/√(a²+b²)；A₁C⊥BD 需额外满足 a=b，本题 a、b 不一定相等。"],
                      ["线面角的射影要找准：BD₁ 的射影是 BD；三棱锥体积别漏 1/3 和 1/2。"],
                      "综合几何法。"),
                    M("特殊值/举反例排除法", "对错误结论举反例，对与 a、b、c 有关的结论代入数值验算。",
                      [f"取具体数值 a={a}, b={b}, c={c} 计算：AC₁²={T}，外接球表面积={T}π，V(A₁-ABD)={a * b * c}/6。",
                       f"计算 A₁C·BD={b * b}-{a * a}，若不为 0 则 A₁C 与 BD 不垂直；BD₁ 与底面所成角正切={c}/√{a * a + b * b}。"],
                      ["反例要具体说明哪条结论不成立；与字母有关的恒等式可直接证明。"],
                      "多选题排除法。"),
                ]
                raw = true_false_multi(stem, pool, seed=hseed("g2", a, b, c), methods=methods, stars=4)
                if raw is not None:
                    yield raw
                    count += 1
                    if count >= 230:
                        return


@family("g3a_tetra_fill", "填空", "立体几何")
def g3a_tetra_fill():
    count = 0
    for a in range(1, 25):
        for mode in (0, 1, 2):
            if mode == 0:
                stem = f"已知正四面体的棱长为 {a}，则其外接球的表面积为______。"
                ans = f"{fs(F(3 * a * a, 2))}π"
                main = f"R=√6a/4，S=4πR²=4π×6a²/16=3πa²/2={ans}"
            elif mode == 1:
                stem = f"已知正四面体的棱长为 {a}，则其内切球的表面积为______。"
                ans = f"{fs(F(a * a, 6))}π"
                main = f"r=√6a/12，S=4πr²=4π×6a²/144=πa²/6={ans}"
            else:
                stem = f"已知正四面体的棱长为 {a}，则其外接球的体积为______。"
                ans = _rad_term(F(a ** 3, 8), 6) + "π"
                main = f"R=√6a/4，V=4πR³/3=4π/3×6√6a³/64=√6πa³/8={ans}"
            methods = [
                M("补形正方体法", "正四面体可嵌入正方体，其外接球即正方体外接球；内切球用等体积法或 R=3r。",
                  [f"正方体棱长 t={a}/√2，体对角线 d=√3t=√6a/2，外接球半径 R=√6a/4，内切球半径 r=R/3=√6a/12。",
                   main + "。"],
                  ["补形时面对角线等于四面体棱长；R=3r 仅对正四面体成立。"],
                  "正四面体与球。"),
                M("勾股定理/轴截面法", "球心在高线上，利用底面外接圆半径与勾股定理确定球半径。",
                  [f"底面外接圆半径 ρ=√3a/3，高 h=√6a/3；外接球：R²=ρ²+(h-R)² ⇒ R=√6a/4；内切球：r=h/4=√6a/12。",
                   main + "。"],
                  ["外接球球心在高上且满足 R²=ρ²+(h-R)²，不要写成 (h+R)²。"],
                  "正四面体的轴截面。"),
                M("公式记忆/比例检验法", "直接使用正四面体 R=√6a/4、r=√6a/12 及球表面积/体积公式。",
                  [f"代入 a={a}：R=√6×{a}/4，r=√6×{a}/12。",
                   main + "。"],
                  ["注意区分表面积 4πR² 与体积 4πR³/3，系数不要混。"],
                  "公式法。"),
            ]
            yield fill(stem, ans, methods, stars=4)
            count += 1
            if count >= 90:
                return


@family("g3b_cuboid_fill", "填空", "立体几何")
def g3b_cuboid_fill():
    count = 0
    for a in range(1, 16):
        for b in range(a, 16):
            for c in range(b, 16):
                T = a * a + b * b + c * c
                stem = f"已知长方体的长、宽、高分别为 {a}、{b}、{c}，则该长方体外接球的表面积为______。"
                ans = f"{T}π"
                methods = [
                    M("体对角线=外接球直径法", "长方体外接球直径等于体对角线。",
                      [f"体对角线 d=√({a * a}+{b * b}+{c * c})=√{T}。",
                       f"外接球表面积 S=πd²={ans}。"],
                      ["4πR²=πd²；不要漏掉 π。"],
                      "长方体与外接球。"),
                    M("补形/坐标法", "以同一顶点为原点，对角顶点坐标 (a,b,c)，到原点距离为直径。",
                      [f"d=√(a²+b²+c²)=√{T}，S=πd²={ans}。"],
                      ["坐标法中线段的长度是 √(Δx²+Δy²+Δz²)。"],
                      "坐标法。"),
                    M("公式直接法", "R=1/2√(a²+b²+c²)，代入 S=4πR²。",
                      [f"R=√{T}/2，S=4π×{T}/4={ans}。"],
                      ["R²=(a²+b²+c²)/4，乘 4π 后系数为 π。"],
                      "公式法。"),
                ]
                yield fill(stem, ans, methods, stars=3)
                count += 1
                if count >= 160:
                    return


@family("g3c_cone_fill", "填空", "立体几何")
def g3c_cone_fill():
    count = 0
    triples = []
    for x, y, z in _pyth_triples_all(50, 90):
        triples.append((x, y, z))
        triples.append((y, x, z))
    seen = set()
    uniq = []
    for t in triples:
        if t not in seen:
            seen.add(t)
            uniq.append(t)
    for r, h, l in uniq:
        rin = F(r * h, r + l)
        sur = 4 * rin * rin
        for mode in (0, 1):
            if mode == 0:
                stem = f"已知圆锥的底面半径为 {r}，高为 {h}，则该圆锥内切球的半径为______。"
                ans = fs(rin)
            else:
                stem = f"已知圆锥的底面半径为 {r}，高为 {h}，则该圆锥内切球的表面积为______。"
                ans = f"{fs(sur)}π"
            methods = [
                M("轴截面内切圆法", "圆锥轴截面是等腰三角形，内切球半径等于该三角形内切圆半径。",
                  [f"轴截面等腰三角形底边 2r={2 * r}、高 h={h}、腰（母线）l=√(r²+h²)={l}。",
                   f"三角形面积=1/2×2r×h=rh={r * h}，半周长=r+l={r + l}，内切圆半径 ρ=面积/半周长={r * h}/{r + l}={ans}（若求表面积再算 4πρ²）。"],
                  ["半周长是 r+l，不是 r+h 或 2r+l；内切球半径是轴截面内切圆半径。"],
                  "圆锥的内切球。"),
                M("等体积法", "利用 V=1/3·S_表面积·r_in 求内切球半径。",
                  [f"V=1/3πr²h=π×{r * r}×{h}/3，S_表=πr(r+l)=π×{r}×({r}+{l})。",
                   f"由 V=1/3·S_表·ρ 得 ρ=3V/S_表=({r * r * h})/[3×{r}×({r + l})]={r * h}/({r + l})={ans}。"],
                  ["等体积公式中 V=1/3·S_表·r_in 对内心在几何体内部且各面都相切的旋转体成立；系数 3 要约掉。"],
                  "等体积法。"),
                M("球心在轴上的勾股方程法", "设球心在圆锥轴上，利用到侧面距离等于到轴距离/半径关系求。",
                  [f"轴截面中球心在三角形高的轴上；内切圆半径 ρ 满足 ρ={r * h}/({r + l})（可由切线长定理：底面切点到顶点的距离与到侧面切点距离相等列方程）。",
                   f"代入 r={r}, h={h}, l={l} 得 ρ={ans}；若求表面积 S=4πρ²={ans}²·4π。"],
                  ["用切线长定理时注意底面切点到顶点的线段长度是 l+r 的拆分，不要写错。"],
                  "轴截面法。"),
            ]
            yield fill(stem, ans, methods, stars=4)
            count += 1
            if count >= 140:
                return


@family("g4_pyramid_solve", "解答", "立体几何")
def g4_pyramid_solve():
    count = 0
    for a in range(1, 21):
        for h in range(1, 21):
            if a == 0 or h == 0:
                continue
            sin_val = F(a * h, a * a + h * h)
            cos_str = _over_sqrt_frac(a, a * a + h * h)
            stem = (
                f"如图，在四棱锥 P-ABCD 中，底面 ABCD 是边长为 {a} 的正方形，PA⊥底面 ABCD，PA={h}。\n"
                f"(1) 证明：BD⊥平面 PAC；\n"
                f"(2) 求直线 PB 与平面 PCD 所成角的正弦值；\n"
                f"(3) 求二面角 P-CD-A 的余弦值。"
            )
            ans = f"(1) 证明见解析；(2) {fs(sin_val)}；(3) {cos_str}。"
            methods = [
                M("坐标法", "以 A 为原点，AB、AD、AP 为 x、y、z 轴建系，用向量法求线面角与二面角。",
                  [f"取 A(0,0,0)，B({a},0,0)，D(0,{a},0)，C({a},{a},0)，P(0,0,{h})。",
                   f"BD=(-{a},{a},0)，AC=({a},{a},0)，AP=(0,0,{h})；BD·AC=0、BD·AP=0，故 BD⊥AC、BD⊥AP，又 AC∩AP=A，所以 BD⊥平面 PAC。",
                   f"(2) PB=({a},0,-{h})，平面 PCD 的一个法向量 n=(0,{h},{a})（由 n·CD=0、n·CP=0 求得）。",
                   f"sinθ=|PB·n|/(|PB||n|)={a}×{h}/(√({a * a}+{h * h})×√({h * h}+{a * a}))={fs(sin_val)}。",
                   f"(3) 平面 PCD 的法向量 n=(0,{h},{a})，底面 ABCD 的法向量 m=(0,0,1)；cos<n,m>={a}/√({a * a}+{h * h})={cos_str}，结合图形知二面角 P-CD-A 为锐角，故余弦值为 {cos_str}。"],
                  ["法向量要与平面内两条相交直线垂直；二面角余弦要结合图形判断正负。", "线面角的正弦等于方向向量与法向量夹角余弦的绝对值。"],
                  "空间向量法。"),
                M("综合几何法（三垂线定理/等体积法）", "利用线面垂直判定与三垂线定理作出平面角，结合等体积法求线面角。",
                  ["(1) 正方形 ABCD 中 BD⊥AC；又 PA⊥底面 ABCD，所以 PA⊥BD；AC∩PA=A，故 BD⊥平面 PAC。",
                   f"(2) 由 CD⊥AD、CD⊥PA 得 CD⊥平面 PAD，所以 CD⊥PD。三棱锥 P-BCD 体积 V=1/3×S_△BCD×PA=1/3×(1/2×{a}²)×{h}={a * a * h}/6。",
                   f"又 S_△PCD=1/2×CD×PD=1/2×{a}×√({a * a}+{h * h})；设 B 到平面 PCD 的距离为 d，由等体积法 d=3V/S_△PCD={a * h}/√({a * a}+{h * h})。",
                   f"PB=√(PA²+AB²)=√({a * a}+{h * h})，设 PB 与平面 PCD 所成角为 θ，则 sinθ=d/PB={fs(sin_val)}。",
                   f"(3) CD⊥AD、CD⊥PD，所以 ∠PDA 是二面角 P-CD-A 的平面角；在 Rt△PAD 中 tan∠PDA=PA/AD={h}/{a}，故 cos∠PDA=AD/PD={cos_str}。"],
                  ["等体积法中点到平面的距离是 3V/S；二面角平面角要证明两边分别垂直于棱 CD。"],
                  "综合几何法。"),
                M("向量+面积射影法", "用向量证垂直，用面积射影定理求二面角，用等积法/向量求线面角。",
                  ["(1) 同坐标法：BD⊥AC、BD⊥AP ⇒ BD⊥平面 PAC。",
                   f"(2) 取平面 PCD 法向量 n=(0,{h},{a})，PB=({a},0,-{h})，得 sinθ=|PB·n|/(|PB||n|)={fs(sin_val)}。",
                   f"(3) △PCD 在底面 ABCD 上的射影为 △ACD（P 的射影为 A），S_△ACD={a * a}/2，S_△PCD=1/2×{a}×√({a * a}+{h * h})。",
                   f"设二面角 P-CD-A 为 φ，由面积射影定理 cosφ=S_射影/S_原={a * a}/2 ÷ [{a}×√({a * a}+{h * h})/2]={cos_str}。"],
                  ["面积射影定理的比值是射影面积/原面积；要确认二面角为锐角时取正。"],
                  "面积射影定理。"),
            ]
            yield solve(stem, ans, methods, stars=4)
            count += 1
            if count >= 360:
                return


# ============================================================ 解析几何


@family("h1a_circle_chord_single", "单选", "解析几何")
def h1a_circle_chord_single():
    count = 0
    for cx in range(-4, 5):
        for cy in range(-4, 5):
            for r in range(3, 11):
                for k in (0, 1, -1, 2, -2):
                    for m in range(-14, 15):
                        num = k * cx - cy + m
                        den = k * k + 1
                        val = r * r - F(num * num, den)
                        if val <= 0:
                            continue
                        # 避免弦过长/过短；计算 2√val
                        chord_sq = 4 * val
                        # 只保留较简洁的（平方根内为整数或简单分数）
                        chord = _sqrt_q(chord_sq)
                        d = _sqrt_q(F(num * num, den))
                        line = f"y={m}" if k == 0 else f"{k}x-y{'+' if m >= 0 else '-'}{abs(m)}=0"
                        stem = f"已知圆 C: (x{'+' if -cx >= 0 else '-'}{abs(cx)})²+(y{'+' if -cy >= 0 else '-'}{abs(cy)})²={r * r}，直线 l: {line} 截圆 C 所得弦长为（ ）"
                        wrong = []
                        for m2 in (m + 1, m - 1, m + 2):
                            num2 = k * cx - cy + m2
                            val2 = r * r - F(num2 * num2, den)
                            wrong.append(_sqrt_q(4 * val2) if val2 > 0 else "无公共点")
                        wrong += [_sqrt_q(F(r * r)), str(2 * r), _sqrt_q(F(num * num, den) * 2) if num else "0"]
                        methods = [
                            M("几何法（弦心距+勾股定理）", "求圆心到直线距离 d，再用弦长=2√(r²-d²)。",
                              [f"圆心 C({cx},{cy})，半径 r={r}；直线 {line} 到圆心的距离 d={_dist_expr(k, cx, cy, m)}/√({den})={d}。",
                               f"弦长 |AB|=2√(r²-d²)=2√({r * r}-d²)={chord}。"],
                              ["点到直线距离公式分母是 √(A²+B²)；圆心坐标代入时注意符号。", "弦长是 2√(r²-d²)，不要漏乘 2 或写成 r²+d²。"],
                              "直线截圆所得弦长。"),
                            M("代数法（联立消元+韦达定理）", "联立直线与圆方程，消元后用弦长公式 √(1+k²)|x1-x2|。",
                              [f"联立圆与直线 {line}，消去 y 得关于 x 的二次方程（或代入 y={m} 直接解 x）。",
                               f"由韦达定理求 |x1-x2|=√((x1+x2)²-4x1x2)，弦长=√(1+k²)|x1-x2|={chord}。",
                               f"也可用垂径定理：弦中点与圆心连线垂直于直线，半弦长=√(r²-d²)，d={d}。"],
                              ["当直线斜率不存在时不能设 y=kx+b；本题直线为一般式/水平线，按实际情形消元。"],
                              "代数弦长公式。"),
                            M("垂径定理/检验法", "用垂径定理求半弦长，代回圆方程或选项检验。",
                              [f"圆心到直线距离 d={d}，半弦长=√({r * r}-d²)，弦长={chord}。",
                               "若直线水平 y=m，直接代入圆方程求 x 的两个解，相距即为弦长；与几何法结果互相验证。"],
                              ["垂径定理要求 d<r；若 d≥r 则无弦。"],
                              "垂径定理。"),
                        ]
                        yield single(stem, chord, wrong, methods, stars=4, seed=hseed("h1a", cx, cy, r, k, m))
                        count += 1
                        if count >= 260:
                            return


@family("h1b_circle_tangent_single", "单选", "解析几何")
def h1b_circle_tangent_single():
    count = 0
    for cx in range(-5, 6):
        for cy in range(-5, 6):
            for r in range(2, 9):
                for px in range(-7, 8):
                    for py in range(-7, 8):
                        d2 = (px - cx) ** 2 + (py - cy) ** 2
                        N = d2 - r * r
                        if N <= 0:
                            continue
                        tangent = _sqrt_q(F(N))
                        stem = (
                            f"已知圆 C: (x{'+' if -cx >= 0 else '-'}{abs(cx)})²+(y{'+' if -cy >= 0 else '-'}{abs(cy)})²={r * r}，"
                            f"点 P({px},{py}) 在圆外，过点 P 作圆 C 的切线，则切线长为（ ）"
                        )
                        wrong = [_sqrt_q(F(d2)), _sqrt_q(F(d2 + r * r)), _sqrt_q(F(N + 2)), _sqrt_q(F(N - 1)) if N > 1 else str(r), str(r)]
                        methods = [
                            M("切线长公式法", "切线长=√(|PC|²-r²)，切线、半径、PC 构成直角三角形。",
                              [f"圆心 C({cx},{cy})，半径 r={r}；|PC|²=({px}-({cx}))²+({py}-({cy}))²={d2}。",
                               f"切线长 l=√(|PC|²-r²)=√({d2}-{r * r})={tangent}。"],
                              ["切线长公式是 |PC|²-r²，不是 |PC|²+r²；开方取正。"],
                              "切线长定理。"),
                            M("勾股定理/直角三角形法", "设切点 T，则 CT⊥PT，Rt△PCT 中由勾股定理求 PT。",
                              [f"连接圆心 C 与切点 T，则 CT=r={r}，∠PTC=90°；|PC|=√{d2}。",
                               f"PT²=PC²-CT²={d2}-{r * r}={N}，所以 PT={tangent}。"],
                              ["切线与过切点的半径垂直是勾股定理成立的前提。"],
                              "勾股定理。"),
                            M("方程/斜率设切线验算法", "设切线斜率或切点坐标，由圆心到切线距离等于 r 或点乘为 0 验证。",
                              [f"若设切点 T(x0,y0)，则 PT⊥CT，即 ({_vsub('x0', px)},{_vsub('y0', py)})·({_vsub('x0', cx)},{_vsub('y0', cy)})=0，且 ({_vsub('x0', cx)})²+({_vsub('y0', cy)})²={r * r}。",
                               f"两式结合求 PT，结果 PT²=|PC|²-r²={N}，PT={tangent}。"],
                              ["设切线斜率时需单独讨论斜率不存在的情形；验证时要保证点在圆外。"],
                              "方程法验证。"),
                        ]
                        yield single(stem, tangent, wrong, methods, stars=4, seed=hseed("h1b", cx, cy, r, px, py))
                        count += 1
                        if count >= 240:
                            return


@family("h2a_ellipse_single", "单选", "解析几何")
def h2a_ellipse_single():
    triples = _pyth_triples_all(40, 75)
    count = 0
    for x, y, z in triples:
        # 椭圆：A=z（半长轴，斜边），B 取 x 或 y，c 为另一直角边
        for B, c in ((x, y), (y, x)):
            A = z
            B2 = B * B
            for mode in (0, 1, 2):
                if mode == 0:
                    correct = fs(F(c, A))
                    stem = f"已知椭圆 C: x²/{A * A}+y²/{B * B}=1，则椭圆 C 的离心率为（ ）"
                    wrong = [fs(F(A, c)), fs(F(B, A)), fs(F(c, B)), fs(F(A - c, A))]
                    methods = [
                        M("基本量关系法", "由椭圆方程读出 a²、b²，求 c=√(a²-b²)，再用 e=c/a。",
                          [f"由方程得 a²={A * A}，b²={B * B}，故 a={A}，b={B}，c=√(a²-b²)=√({A * A}-{B * B})={c}。",
                           f"离心率 e=c/a={c}/{A}={correct}。"],
                          ["椭圆中 c²=a²-b²，不要写成 a²+b²（那是双曲线）。"],
                          "椭圆离心率。"),
                        M("定义/几何性质法", "利用焦点、短轴端点构成的直角三角形：b²+c²=a²。",
                          [f"短轴端点 B 到两焦点距离均为 a={A}，且 OB=b={B}，OF=c={c}。",
                           f"e=c/a={c}/{A}={correct}。"],
                          ["短轴端点到焦点距离等于半长轴 a。"],
                          "椭圆的特征三角形。"),
                        M("方程/选项检验法", "把 c 与 a 代入 e 的定义，或用 e²=1-b²/a² 验证。",
                          [f"e²=1-b²/a²=1-{B * B}/{A * A}={fs(F(A * A - B * B, A * A))}，故 e={correct}。",
                           "也可核对选项的分子分母是否符合 c/a。"],
                          ["e∈(0,1)，可先用范围排除选项。"],
                          "离心率检验。"),
                    ]
                elif mode == 1:
                    correct = str(A * A)
                    stem = (
                        f"已知椭圆 C: x²/{A * A}+y²/{B * B}=1 的左、右焦点分别为 F₁、F₂，P 为椭圆 C 上一点，则 |PF₁|·|PF₂| 的最大值为（ ）"
                    )
                    wrong = [str(B2), str(2 * B2), str(B * c), str(A * B)]
                    methods = [
                        M("焦半径代数法", "设 P(x₀,y₀)，用焦半径公式把乘积写成二次函数求最值。",
                          [f"由方程 a={A}，b={B}，c={c}；焦半径 |PF₁|=a+ex₀，|PF₂|=a-ex₀（e=c/a）。",
                           f"|PF₁|·|PF₂|=a²-e²x₀²≤a²={A * A}，当 x₀=0（短轴端点）时取等。",
                           f"故最大值为 {A * A}。"],
                          ["椭圆上点到两焦点距离之积的最大值是 a²（短轴端点），最小值是 b²（长轴端点）。", "不要把长短轴端点对应的最值弄反。"],
                          "椭圆焦半径公式。"),
                        M("定义+基本不等式法", "由 |PF₁|+|PF₂|=2a，结合约束条件判断乘积上界能否取到。",
                          [f"|PF₁|+|PF₂|=2a={2 * A}；由均值不等式 |PF₁|·|PF₂|≤a²={A * A}，等号需 |PF₁|=|PF₂|=a。",
                           f"椭圆上存在 |PF₁|=|PF₂|=a 的点（短轴端点），所以上界 a²={A * A} 能取到。"],
                          ["均值不等式等号能否取到必须验证；本题短轴端点可取到。"],
                          "椭圆定义+基本不等式。"),
                        M("特征点/几何法", "分别考察长轴端点与短轴端点处的乘积，取最大。",
                          [f"长轴端点处：|PF₁|·|PF₂|=(a-c)(a+c)=a²-c²=b²={B * B}（最小值）。",
                           f"短轴端点处：|PF₁|=|PF₂|=a，乘积=a²={A * A}（最大值）。",
                           f"故最大值为 {A * A}。"],
                          ["短轴端点处两焦半径都等于 a，乘积是 a² 不是 ab。"],
                          "特征点法。"),
                    ]
                else:
                    correct = str(B * c)
                    stem = (
                        f"已知椭圆 C: x²/{A * A}+y²/{B * B}=1 的左、右焦点分别为 F₁、F₂，P 为椭圆 C 上一点，则 △PF₁F₂ 面积的最大值为（ ）"
                    )
                    wrong = [str(B2), str(A * c), str(A * B), str(B * c * 2)]
                    methods = [
                        M("底×高最大值法", "△PF₁F₂ 的底为 2c，高为 |y₀|，最大高为 b。",
                          [f"焦距 |F₁F₂|=2c={2 * c}；P 的纵坐标满足 |y₀|≤b={B}，当 P 为短轴端点时取等。",
                           f"面积 S=1/2×2c×|y₀|≤c×b={c}×{B}={B * c}。"],
                          ["面积最大值在短轴端点取得，高是 b 而不是 a。"],
                          "焦点三角形面积。"),
                        M("焦点三角形公式法", "S=1/2·|PF₁||PF₂|·sin∠F₁PF₂，结合椭圆的范围求最大。",
                          [f"当 P 为短轴端点时，|PF₁|=|PF₂|=a={A}，∠F₁PF₂ 最大，高最大为 b={B}。",
                           f"此时 S=1/2×2c×b={B * c}；其他位置高 |y₀|<b，面积更小。"],
                          ["焦点三角形面积最大时 P 在短轴端点；不要错用 a 作高。"],
                          "焦点三角形最值。"),
                        M("坐标法", "设 P(x₀,y₀) 在椭圆上，利用 y₀²=b²(1-x₀²/a²)≤b²。",
                          [f"底 |F₁F₂|=2c={2 * c}，S=c|y₀|；由 y₀²={B * B}(1-x₀²/{A * A})≤{B * B}，|y₀|≤{B}。",
                           f"所以 S≤{B * c}，当 x₀=0 时取等。"],
                          ["y₀ 的范围是 [-b,b]；x₀=0 对应短轴端点。"],
                          "坐标法求面积最值。"),
                    ]
                yield single(stem, correct, wrong, methods, stars=4, seed=hseed("h2a", A, B, mode))
                count += 1
                if count >= 220:
                    return


def _asym(b: int, a: int) -> str:
    q = F(b, a)
    sfrac = fs(q)
    return f"y=±{sfrac}x" if q.denominator == 1 else f"y=±({sfrac})x"


@family("h2b_hyperbola_single", "单选", "解析几何")
def h2b_hyperbola_single():
    triples = _pyth_triples_all(35, 60)
    count = 0
    for x, y, z in triples:
        for A, B in ((x, y), (y, x)):
            c = z
            for mode in (0, 1, 2):
                if mode == 0:
                    correct = fs(F(c, A))
                    stem = f"已知双曲线 C: x²/{A * A}-y²/{B * B}=1，则双曲线 C 的离心率为（ ）"
                    wrong = [fs(F(A, c)), fs(F(c, B)), fs(F(B, A)), fs(F(A, B))]
                elif mode == 1:
                    correct = str(B)
                    stem = f"已知双曲线 C: x²/{A * A}-y²/{B * B}=1，则双曲线 C 的一个焦点到一条渐近线的距离为（ ）"
                    wrong = [str(A), str(c), fs(F(A * B, c)), str(B + 1)]
                else:
                    correct = _asym(B, A)
                    stem = f"已知双曲线 C: x²/{A * A}-y²/{B * B}=1，则双曲线 C 的渐近线方程为（ ）"
                    wrong = [_asym(A, B), _asym(B, c), (f"x=±{fs(F(B, A))}y" if F(B, A).denominator == 1 else f"x=±({fs(F(B, A))})y"), _asym(A, c)]
                methods = [
                    M("基本量关系法", "由双曲线方程得 a²、b²，c²=a²+b²，再求离心率/渐近线/距离。",
                      [f"由方程得 a={A}，b={B}，c=√(a²+b²)=√({A * A}+{B * B})={c}。",
                       (f"离心率 e=c/a={c}/{A}={correct}。" if mode == 0 else
                        f"渐近线方程为 {_asym(B, A)}；焦点 (±{c},0) 到渐近线 bx-ay=0 的距离 d=|b·(±c)|/√(a²+b²)=bc/c=b={B}。" if mode == 1 else
                        f"渐近线方程为 {_asym(B, A)}。")],
                      ["双曲线中 c²=a²+b²（不是 a²-b²）；渐近线斜率是 ±b/a。"],
                      "双曲线的基本量。"),
                    M("渐近线与焦点距离性质法", "双曲线的渐近线为 y=±(b/a)x，焦点到渐近线的距离恒等于 b。",
                      [f"渐近线 bx±ay=0，焦点 (±c,0)；距离 d=bc/√(b²+a²)=bc/c=b={B}。",
                       (f"离心率 e=c/a={correct}。" if mode == 0 else
                        f"故焦点到渐近线距离为 {B}。" if mode == 1 else
                        f"渐近线斜率 ±b/a=±{fs(F(B, A))}，方程 {correct}。")],
                      ["焦点到渐近线的距离等于 b，不是 a 或 c；注意题目问的是距离。"],
                      "双曲线的几何性质。"),
                    M("方程/选项验证法", "把方程化为标准形式读出 a、b，再用 e²=1+b²/a² 或渐近线定义验证。",
                      [(f"e²=1+b²/a²=1+{B * B}/{A * A}={fs(F(A * A + B * B, A * A))} ⇒ e={fs(F(c, A))}。" if mode == 0 else
                        f"b={B}，c={c}，焦点到渐近线距离=b={B}。" if mode == 1 else
                        f"渐近线令 x²/a²-y²/b²=0，得 {_asym(B, A)}。"),
                       f"渐近线：令 x²/a²-y²/b²=0 得 {_asym(B, A)}；焦点到渐近线距离为 b={B}。"],
                      ["令右端为 0 求渐近线；双曲线 e>1，可用于排除选项。"],
                      "渐近线方程与检验。"),
                ]
                yield single(stem, correct, wrong, methods, stars=4, seed=hseed("h2b", A, B, mode))
                count += 1
                if count >= 220:
                    return


@family("h3_conic_props_multi", "多选", "解析几何")
def h3_conic_props_multi():
    triples = _pyth_triples_all(110, 160)
    count = 0
    # 椭圆
    for x, y, z in triples:
        for B, c in ((x, y), (y, x)):
            A = z
            stem = f"已知椭圆 C: x²/{A * A}+y²/{B * B}=1（A>B>0），F₁、F₂ 为左、右焦点，则下列结论正确的是（ ）"
            pool = [
                (f"椭圆 C 的离心率为 {fs(F(c, A))}", True),
                (f"椭圆 C 的离心率为 {fs(F(B, A))}", False),
                (f"椭圆 C 的焦距为 {2 * c}", True),
                (f"椭圆 C 的焦距为 {2 * B}", False),
                (f"椭圆 C 的短轴长为 {2 * B}", True),
                (f"椭圆 C 的短轴长为 {2 * c}", False),
                (f"椭圆 C 的通径长为 {fs(F(2 * B * B, A))}", True),
                (f"椭圆 C 的通径长为 {fs(F(B * B, A))}", False),
                (f"椭圆 C 的焦点坐标为 (±{c},0)", True),
                (f"椭圆 C 的焦点坐标为 (±{A},0)", False),
                ("对椭圆上任意一点 P，都有 |PF₁|+|PF₂|=2A", True),
                ("对椭圆上任意一点 P，都有 |PF₁|+|PF₂|=2B", False),
                (f"椭圆上一点 P 与两焦点构成的三角形面积最大值为 {B * c}", True),
                (f"椭圆上一点 P 与两焦点构成的三角形面积最大值为 {A * c}", False),
            ]
            methods = [
                M("基本量关系法", "由方程读出 a、b，求 c，再逐项判断周期/轴/焦点/定义结论。",
                  [f"a²={A * A}，b²={B * B}，c=√(a²-b²)={c}。",
                   f"离心率 e=c/a={fs(F(c, A))}，焦距 2c={2 * c}，短轴长 2b={2 * B}，通径 2b²/a={fs(F(2 * B * B, A))}，焦点 (±{c},0)。",
                   f"由椭圆定义 |PF₁|+|PF₂|=2a={2 * A}；焦点三角形底 2c 固定，高最大为 b={B}，面积最大值=1/2×2c×b={B * c}。逐项核对选项。"],
                  ["椭圆 c²=a²-b²；通径是过焦点垂直于长轴的弦，长为 2b²/a。"],
                  "椭圆的基本性质。"),
                M("定义/几何特征法", "利用椭圆定义与特征直角三角形判断各结论。",
                  [f"特征三角形边长 a={A}、b={B}、c={c}；e=c/a，通径的一半=b²/a={fs(F(B * B, A))}。",
                   "由定义，椭圆上任意点到两焦点距离和为 2a；焦点三角形高≤b，故面积≤bc=A?" .replace("A?", f"{B * c}")],
                  ["焦点三角形面积最大值是 bc，不是 ac；注意高最大为 b。"],
                  "定义与几何特征。"),
                M("特值/反例排除法", "取特殊点（长轴端点、短轴端点）验证定义与面积最值，并对错误选项举反例。",
                  [f"在长轴端点处 |PF₁|·|PF₂|=c²-b² 并非恒为 b²；改用定义验证：|PF₁|+|PF₂|=2a={2 * A}。",
                   f"短轴端点处焦点三角形高为 b={B}，面积=bc={B * c}，说明选项中的 {A * c} 过大、不成立；逐项排除。"],
                  ["反例要具体：如焦点坐标写成长轴顶点坐标 (±A,0) 即错。"],
                  "多选题排除。"),
            ]
            # 修正 m2 的 f-string 笔误
            methods[1] = M("定义/几何特征法", "利用椭圆定义与特征直角三角形判断各结论。",
                           [f"特征三角形边长 a={A}、b={B}、c={c}；e=c/a，通径长为 2b²/a={fs(F(2 * B * B, A))}。",
                            f"由定义，椭圆上任意点到两焦点距离和为 2a={2 * A}；焦点三角形底 2c，高≤b，面积≤1/2×2c×b={B * c}。"],
                           ["焦点三角形面积最大值是 bc，不是 ac；注意高最大为 b。"],
                           "定义与几何特征。")
            raw = true_false_multi(stem, pool, seed=hseed("h3e", A, B), methods=methods, stars=4)
            if raw is not None:
                yield raw
                count += 1
                if count >= 260:
                    return
    # 双曲线
    for x, y, z in triples:
        for A, B in ((x, y), (y, x)):
            c = z
            stem = f"已知双曲线 C: x²/{A * A}-y²/{B * B}=1，F₁、F₂ 为左、右焦点，则下列结论正确的是（ ）"
            pool = [
                (f"双曲线 C 的离心率为 {fs(F(c, A))}", True),
                (f"双曲线 C 的离心率为 {fs(F(c, B))}", False),
                (f"双曲线 C 的实轴长为 {2 * A}", True),
                (f"双曲线 C 的实轴长为 {2 * B}", False),
                (f"双曲线 C 的虚轴长为 {2 * B}", True),
                (f"双曲线 C 的虚轴长为 {2 * c}", False),
                (f"双曲线 C 的焦距为 {2 * c}", True),
                (f"双曲线 C 的焦距为 {2 * A}", False),
                (f"双曲线 C 的渐近线方程为 {_asym(B, A)}", True),
                (f"双曲线 C 的渐近线方程为 {_asym(A, B)}", False),
                (f"双曲线 C 的一个焦点到一条渐近线的距离为 {B}", True),
                (f"双曲线 C 的一个焦点到一条渐近线的距离为 {A}", False),
                (f"双曲线 C 的通径长为 {fs(F(2 * B * B, A))}", True),
                (f"双曲线 C 的通径长为 {fs(F(B * B, A))}", False),
            ]
            methods = [
                M("基本量关系法", "由方程读出 a、b，求 c=√(a²+b²)，逐项判断轴长、离心率、渐近线与通径。",
                  [f"a={A}，b={B}，c=√(a²+b²)={c}。",
                   f"实轴长 2a={2 * A}，虚轴长 2b={2 * B}，焦距 2c={2 * c}，e=c/a={fs(F(c, A))}。",
                   f"渐近线 {_asym(B, A)}；焦点到渐近线距离 b={B}；通径长 2b²/a={fs(F(2 * B * B, A))}。逐项核对选项。"],
                  ["双曲线 c²=a²+b²；虚轴长是 2b，不要写成 2c；渐近线斜率 ±b/a。"],
                  "双曲线基本性质。"),
                M("渐近线/距离性质法", "利用渐近线方程与焦点到渐近线距离等于 b 的结论判断。",
                  [f"渐近线 bx±ay=0，焦点 (±c,0) 到渐近线距离 d=bc/c=b={B}。",
                   f"e=c/a={c}/{A}，实轴 2a={2 * A}，虚轴 2b={2 * B}，通径 2b²/a={fs(F(2 * B * B, A))}。"],
                  ["焦点到渐近线距离恒为 b；不要与椭圆中 b²/c 混淆。"],
                  "双曲线几何性质。"),
                M("反例/特殊点排除法", "对错误选项举反例或比较数量大小排除。",
                  [f"c={c}，a={A}，b={B}；显然 2a 与 2b 不一定相等，焦距 2c 最大（因 c>a,b）。",
                   f"通径长 2b²/a={fs(F(2 * B * B, A))} 不是 b²/a；焦点到渐近线距离为 b={B} 而非 a={A}。逐项判断。"],
                  ["双曲线中 c>a 且 c>b；排除时先看数量关系。"],
                  "多选题排除。"),
            ]
            raw = true_false_multi(stem, pool, seed=hseed("h3h", A, B), methods=methods, stars=4)
            if raw is not None:
                yield raw
                count += 1
                if count >= 270:
                    return


@family("h4a_ellipse_latus_fill", "填空", "解析几何")
def h4a_ellipse_latus_fill():
    triples = _pyth_triples_all(45, 80)
    count = 0
    for x, y, z in triples:
        for B, c in ((x, y), (y, x)):
            A = z
            ans = fs(F(2 * B * B, A))
            stem = f"已知椭圆 C: x²/{A * A}+y²/{B * B}=1，过右焦点且垂直于 x 轴的弦长为______。"
            methods = [
                M("通径公式法", "过焦点垂直于长轴的弦为通径，长 2b²/a。",
                  [f"a={A}，b={B}，c={c}；右焦点 ({c},0)。",
                   f"通径长=2b²/a=2×{B * B}/{A}={ans}。"],
                  ["通径是垂直于长轴的焦点弦；公式 2b²/a 不要记成 b²/a。"],
                  "椭圆的通径。"),
                M("代入方程计算法", "令 x=c 代入椭圆方程求 y，得弦长 2|y|。",
                  [f"令 x=c={c}，代入 x²/{A * A}+y²/{B * B}=1：",
                   f"y²={B * B}×(1-{c * c}/{A * A})={fs(F(B * B * (A * A - c * c), A * A))}={fs(F(B ** 4, A * A))}，所以 |y|={fs(F(B * B, A))}。",
                   f"弦长=2|y|={ans}。"],
                  ["x=c 时椭圆上两点关于 x 轴对称；开方取正后不要漏乘 2。"],
                  "坐标代入法。"),
                M("焦点弦/焦半径法", "焦点弦垂直于长轴时，两端点的焦半径相等，各为 b²/a。",
                  [f"由椭圆第二定义/焦半径公式，椭圆上点 (c,y) 到右焦点距离为 b²/a={fs(F(B * B, A))}。",
                   f"上下两点距离为 2×{fs(F(B * B, A))}={ans}。"],
                  ["通径的一半为 b²/a；注意是 b² 除以 a。"],
                  "焦半径公式。"),
            ]
            yield fill(stem, ans, methods, stars=4)
            count += 1
            if count >= 120:
                return


@family("h4b_parabola_focus_chord_fill", "填空", "解析几何")
def h4b_parabola_focus_chord_fill():
    count = 0
    angles = [(30, "30°", "1/4", "√3/3"), (45, "45°", "1/2", "1"), (60, "60°", "3/4", "√3"), (90, "90°", "1", "不存在")]
    for p in range(1, 21):
        for th, label, sin2_str, k_str in angles:
            if th == 30:
                ans = str(8 * p)
                xsum_str = str(7 * p)
            elif th == 45:
                ans = str(4 * p)
                xsum_str = str(3 * p)
            elif th == 60:
                ans = fs(F(8 * p, 3))
                xsum_str = fs(F(5 * p, 3))
            else:
                ans = str(2 * p)
                xsum_str = "0"
            stem = f"已知抛物线 C: y²={2 * p}x 的焦点为 F，过 F 且倾斜角为 {label} 的直线交抛物线于 A、B 两点，则弦长 |AB|=______。"
            methods = [
                M("焦点弦倾斜角公式法", "抛物线 y²=2px 的焦点弦长 l=2p/sin²θ。",
                  [f"p={p}，倾斜角 θ={label}，sin²θ={sin2_str}。",
                   f"|AB|=2p/sin²θ=2×{p}÷({sin2_str})={ans}。"],
                  ["公式中是 sin²θ，不要漏平方；p 是标准方程 y²=2px 中的参数。"],
                  "抛物线焦点弦公式。"),
                M("联立方程+韦达定理法", "写出直线方程与抛物线联立，用焦点弦长公式 |AB|=x₁+x₂+p（斜率不存在时单独讨论）。",
                  ([f"焦点 F({p / 2:g},0)，倾斜角 90°，直线为 x={p / 2:g}，代入 y²={2 * p}x 得 y=±{p}，故 |AB|={ans}。"]
                   if th == 90 else
                   [f"焦点 F({p / 2:g},0)，倾斜角 {label}，斜率 k={k_str}，直线 y={k_str}(x-{p / 2:g})。",
                    f"代入 y²={2 * p}x 消元，由韦达定理得 x₁+x₂={xsum_str}，故 |AB|=x₁+x₂+p={xsum_str}+{p}={ans}。"]),
                  ["焦点弦长公式 |AB|=x₁+x₂+p 只适用于过焦点的弦；斜率不存在时不能设斜截式。"],
                  "联立韦达定理。"),
                M("定义法（焦半径和）", "设 A(x₁,y₁)、B(x₂,y₂)，由抛物线定义 |AB|=x₁+x₂+p，再结合直线倾斜角求 x₁+x₂。",
                  [f"抛物线准线 x=-{p}/2，A、B 到焦点距离等于到准线距离 x+{p}/2，所以 |AB|=x₁+x₂+p。",
                   (f"倾斜角 90° 时直线垂直 x 轴，x₁=x₂={p / 2:g}，故 |AB|=2p={ans}。" if th == 90 else
                    f"由焦点弦性质 x₁+x₂={xsum_str}，代入得 |AB|={xsum_str}+{p}={ans}。")],
                  ["焦半径等于点到准线的距离；不要漏掉最后加上的 p。"],
                  "抛物线定义。"),
            ]
            yield fill(stem, ans, methods, stars=4)
            count += 1
            if count >= 90:
                return


@family("h4c_parabola_area_fill", "填空", "解析几何")
def h4c_parabola_area_fill():
    angles = [(30, "30°", "half"), (45, "45°", "sqrt2"), (60, "60°", "sqrt3"), (120, "120°", "sqrt3"), (135, "135°", "sqrt2"), (150, "150°", "half")]
    count = 0
    for p in range(1, 16):
        for th, label, kind in angles:
            # 面积 = p²/(2 sinθ)
            if kind == "half":  # sin=1/2 → p²
                ans = str(p * p)
            elif kind == "sqrt2":  # sin=√2/2 → p²√2/2
                ans = _rad_term(F(p * p, 2), 2)
            else:  # sin=√3/2 → p²/√3 = √3 p²/3
                ans = _rad_term(F(p * p, 3), 3)
            stem = (
                f"已知抛物线 C: y²={2 * p}x 的焦点为 F，O 为坐标原点，过 F 且倾斜角为 {label} 的直线交抛物线于 A、B 两点，"
                f"则 △OAB 的面积为______。"
            )
            sin_str = {"half": "1/2", "sqrt2": "√2/2", "sqrt3": "√3/2"}[kind]
            methods = [
                M("面积分割+焦点弦性质法", "以 OF 为底，A、B 纵坐标差的绝对值为高，S=1/2·|OF|·|y₁-y₂|。",
                  [f"焦点 F({p / 2:g},0)，|OF|={p}/2；焦点弦 |AB|=2p/sin²θ={fs(F(8 * p, 3)) if th == 60 or th == 120 else (str(8 * p) if th == 30 or th == 150 else str(4 * p) if th == 45 or th == 135 else str(2 * p))}。",
                   f"弦长 |AB|=|y₁-y₂|/sinθ（因直线倾斜角为 θ），所以 |y₁-y₂|=|AB|·sinθ=2p/sinθ。",
                   f"S=1/2×({p}/2)×(2p/sinθ)=p²/(2 sinθ)，代入 sinθ={sin_str} 得 S={ans}。"],
                  ["三角形的高是 |y₁-y₂|，不是 |AB|；注意面积系数 1/2 和 |OF|=p/2 相乘为 p/4。"],
                  "焦点弦与原点三角形面积。"),
                M("弦长×点到直线距离法", "用 |AB| 与原点 O 到直线 AB 的距离求面积。",
                  [f"焦点弦长 |AB|=2p/sin²θ；直线过焦点 F，所以 O 到直线 AB 的距离 d=|OF|·sinθ=(p/2)sinθ。",
                   f"所以 S=1/2·|AB|·d=1/2×(2p/sin²θ)×(p/2·sinθ)=p²/(2 sinθ)={ans}。"],
                  ["点到直线距离用 |OF|sinθ，因为直线过焦点 F；不要算成 |OF|cosθ。"],
                  "弦长×距离。"),
                M("坐标/极坐标法", "设直线参数方程或极坐标方程，求 A、B 的极径，再算面积。",
                  [f"以 F 为极点、x 轴正向为极轴，抛物线方程 ρ=2p/(1-cosφ)；直线倾斜角 θ，A、B 对应极角 θ 与 θ+π。",
                   f"由焦半径公式可求得 |AB|=2p/sin²θ（也可直接用焦点弦公式）。",
                   f"面积 S=1/2·|OF|·|y₁-y₂|=p²/(2 sinθ)={ans}。"],
                  ["极坐标方程与直角坐标焦点弦公式形式不同，考试中直接用直角坐标公式更稳。"],
                  "极坐标/参数法。"),
            ]
            yield fill(stem, ans, methods, stars=4)
            count += 1
            if count >= 90:
                return


@family("h4d_ellipse_triangle_fill", "填空", "解析几何")
def h4d_ellipse_triangle_fill():
    triples = _pyth_triples_all(40, 75)
    count = 0
    thetas = [("60°", F(1, 2)), ("90°", F(0)), ("120°", F(-1, 2))]
    for x, y, z in triples:
        for B, c in ((x, y), (y, x)):
            A = z
            for label, cosT in thetas:
                if label == "60°":
                    ans = _rad_term(F(B * B, 3), 3)
                    area_formula = "S=b²tan30°=b²/√3=√3b²/3"
                elif label == "90°":
                    ans = str(B * B)
                    area_formula = "S=b²tan45°=b²"
                else:
                    ans = _rad_term(B * B, 3)
                    area_formula = "S=b²tan60°=√3b²"
                stem = (
                    f"已知椭圆 C: x²/{A * A}+y²/{B * B}=1 的左、右焦点分别为 F₁、F₂，P 为椭圆 C 上一点，"
                    f"且 ∠F₁PF₂={label}，则 △PF₁F₂ 的面积为______。"
                )
                methods = [
                    M("焦点三角形面积公式法", "椭圆焦点三角形面积 S=b²·tan(θ/2)，其中 θ=∠F₁PF₂。",
                      [f"a²={A * A}，b²={B * B}，c={c}；θ={label}。",
                       f"由结论 S=b²tan(θ/2)=b²·tan({'30°' if label == '60°' else '45°' if label == '90°' else '60°'})，即 {area_formula}。",
                       f"代入 b²={B * B} 得 S={ans}。"],
                      ["焦点三角形面积公式是 b²tan(θ/2)，不要写成 b²sinθ 或 b²cot(θ/2)。"],
                      "椭圆焦点三角形面积。"),
                    M("定义+余弦定理推导法", "设 |PF₁|=m，|PF₂|=n，由 m+n=2a 与余弦定理求 mn，再算面积。",
                      [f"m+n=2a={2 * A}；由余弦定理 4c²=m²+n²-2mn cosθ=(m+n)²-2mn(1+cosθ)。",
                       f"代入 c²={c * c}、a²={A * A}、cosθ={fs(cosT)}：mn=2(a²-c²)/(1+cosθ)=2b²/(1+cosθ)={fs(F(2 * B * B, 1 + cosT))}。",
                       f"S=1/2·mn·sinθ={ans}。"],
                      ["余弦定理中 (m+n)²=m²+n²+2mn，作差时系数是 -2mn(1+cosθ)。"],
                      "定义+余弦定理。"),
                    M("坐标/整体代换法", "利用 S=1/2·mn·sinθ 与 b² 的关系，或设 P(x₀,y₀) 由面积公式反求高。",
                      [f"由 (1) 的结论 mn=2b²/(1+cosθ)，S=1/2·mn·sinθ=b²·sinθ/(1+cosθ)=b²tan(θ/2)。",
                       f"代入 b²={B * B}、θ={label} 得 S={ans}。"],
                      ["整体代换要熟记 sinθ/(1+cosθ)=tan(θ/2)。"],
                      "整体代换/半角公式。"),
                ]
                yield fill(stem, ans, methods, stars=4)
                count += 1
                if count >= 120:
                    return


@family("h5_ellipse_focus_triangle_solve", "解答", "解析几何")
def h5_ellipse_focus_triangle_solve():
    triples = _pyth_triples_all(110, 160)
    count = 0
    thetas = ["60°", "90°", "120°"]
    for x, y, z in triples:
        for B, c in ((x, y), (y, x)):
            A = z
            for theta in thetas:
                if theta == "60°":
                    product = fs(F(4 * B * B, 3))
                    area = _rad_term(F(B * B, 3), 3)
                    height = _rad_term(F(B * B, 3 * c), 3)
                    one_cos = F(1, 2)
                    tan_half = "tan30°=√3/3"
                elif theta == "90°":
                    product = str(2 * B * B)
                    area = str(B * B)
                    height = fs(F(B * B, c))
                    one_cos = F(1)
                    tan_half = "tan45°=1"
                else:
                    product = str(4 * B * B)
                    area = _rad_term(B * B, 3)
                    height = _rad_term(F(B * B, c), 3)
                    one_cos = F(1, 2)
                    tan_half = "tan60°=√3"
                stem = (
                    f"已知椭圆 C: x²/{A * A}+y²/{B * B}=1（A>B>0）的左、右焦点分别为 F₁、F₂，P 为椭圆 C 上一点（不在 x 轴上），"
                    f"且 ∠F₁PF₂={theta}。\n"
                    f"(1) 求 |PF₁|·|PF₂|；\n"
                    f"(2) 求 △PF₁F₂ 的面积；\n"
                    f"(3) 求点 P 到 x 轴的距离。"
                )
                ans = f"(1) |PF₁|·|PF₂|={product}；(2) 面积={area}；(3) 距离={height}。"
                methods = [
                    M("椭圆定义+余弦定理法", "由 |PF₁|+|PF₂|=2a 与余弦定理求乘积，再用面积公式求高。",
                      [f"a={A}，b={B}，c={c}；设 |PF₁|=m，|PF₂|=n，则 m+n=2a={2 * A}。",
                       f"由余弦定理 4c²={4 * c * c}=m²+n²-2mn cos{theta}=(m+n)²-2mn(1+cosθ)，即 {4 * A * A}-2mn×{fs(1 + one_cos)}={4 * c * c}。",
                       f"解得 mn=2b²/(1+cosθ)=2×{B * B}÷{fs(1 + one_cos)}={product}。",
                       f"S=1/2·mn·sin{theta}={area}；又 S=1/2×|F₁F₂|×h=1/2×{2 * c}×h=c h，所以 h=S/c={height}。"],
                      ["余弦定理中 (m+n)²=m²+n²+2mn，整理得到 -2mn(1+cosθ)；面积等于 c·h（因为底 2c）。"],
                      "焦点三角形。"),
                    M("焦点三角形公式+定义法", "直接用 S=b²tan(θ/2) 与 mn=2b²/(1+cosθ) 求值。",
                      [f"椭圆焦点三角形面积 S=b²tan(θ/2)={B * B}×{tan_half}={area}。",
                       f"又 S=1/2·mn·sin{theta}，所以 mn=2S/sinθ={product}。",
                       f"高 h=S/c={area}÷{c}={height}（因为底 |F₁F₂|=2c，S=1/2×2c×h=c h）。"],
                      ["h=S/c 而不是 2S/c；因为底是 2c，1/2×2c=c。"],
                      "焦点三角形公式。"),
                    M("坐标法/焦半径公式", "设 P(x₀,y₀)，用焦半径公式与数量积/余弦关系求 y₀。",
                      [f"设 P(x₀,y₀) 在椭圆上，c={c}；焦半径 |PF₁|=a+ex₀，|PF₂|=a-ex₀（e=c/a={fs(F(c, A))}）。",
                       f"由 (1) mn={product} 得 a²-e²x₀²={product}，解出 x₀，再代入椭圆方程求 |y₀|={height}。",
                       f"面积 S=c|y₀|={area}，再次核对。"],
                      ["坐标法中焦半径公式的加减号要统一；求出 y₀ 后取绝对值作为距离。"],
                      "坐标/焦半径法。"),
                ]
                # 修正 height for 120° 使用 _rad_term
                if theta == "120°":
                    height = _rad_term(F(B * B, c), 3)
                    ans = f"(1) |PF₁|·|PF₂|={product}；(2) 面积={area}；(3) 距离={height}。"
                yield solve(stem, ans, methods, stars=5)
                count += 1
                if count >= 260:
                    return


@family("h6_parabola_focus_solve", "解答", "解析几何")
def h6_parabola_focus_solve():
    slopes = ["1", "-1", "2", "-2", "3", "-3", "1/2", "-1/2", "1/3", "-1/3"]
    count = 0
    for p in range(1, 21):
        for ks in slopes:
            k = F(ks)
            # 弦长 |AB| = 2p(k²+1)/k²
            chord = 2 * p * (k * k + 1) / (k * k)
            # 面积 = p²√(1+k²)/(2|k|)
            a_num = abs(k.numerator)
            q_den = k.denominator
            N = a_num * a_num + q_den * q_den
            sqk, m = _squarefree_split(N)
            coef = F(p * p * sqk, 2 * a_num)
            area_s = _rad_term(coef, m)
            stem = (
                f"已知抛物线 C: y²={2 * p}x 的焦点为 F，过 F 且斜率为 k={ks} 的直线 l 与抛物线交于 A、B 两点，O 为坐标原点。\n"
                f"(1) 求弦长 |AB|；\n"
                f"(2) 求 △OAB 的面积。"
            )
            ans = f"(1) |AB|={fs(chord)}；(2) S_△OAB={area_s}。"
            sin_theta = f"{abs(a_num)}/√{q_den * q_den + a_num * a_num}" if q_den != 1 else f"{abs(a_num)}/√{a_num * a_num + 1}"
            methods = [
                M("联立+韦达+焦点弦公式", "联立直线与抛物线，用韦达定理与焦点弦公式求弦长，再求面积。",
                  [f"焦点 F({fs(F(p, 2))},0)，直线 l: y={ks}(x-{fs(F(p, 2))})。代入 y²={2 * p}x 得 k²x²-(k²·{p}+{2 * p})x+k²·{p}²/4=0。",
                   f"由韦达定理 x₁+x₂=p(k²+2)/k²={fs(F(p * (k * k + 2), k * k))}，焦点弦 |AB|=x₁+x₂+p={fs(chord)}。",
                   f"|x₁-x₂|=√((x₁+x₂)²-4x₁x₂)={_sqrt_q(F((p * (k * k + 2) / (k * k)) ** 2 - 4 * (p * p / 4)))}，故 |y₁-y₂|=|k||x₁-x₂|；",
                   f"S_△OAB=1/2×|OF|×|y₁-y₂|=1/2×({p}/2)×|y₁-y₂|={area_s}。"],
                  ["联立时注意 y=k(x-p/2) 的常数项；焦点弦长等于 x₁+x₂+p（p 是参数，标准方程 y²=2px）。"],
                  "直线与抛物线。"),
                M("焦点弦倾斜角公式法", "把斜率转化为倾斜角，用 |AB|=2p/sin²θ 与面积公式 S=p²/(2sinθ)。",
                  [f"由 k={ks} 得 sinθ=|k|/√(1+k²)={sin_theta}，sin²θ={fs(F(k * k, k * k + 1))}。",
                   f"焦点弦 |AB|=2p/sin²θ=2×{p}÷{fs(F(k * k, k * k + 1))}={fs(chord)}。",
                   f"又 |y₁-y₂|=2p/sinθ（焦点弦性质），S=1/2·|OF|·|y₁-y₂|=1/2×({p}/2)×{2 * p}/sinθ=p²/(2sinθ)={area_s}。"],
                  ["由斜率求 sinθ 时要用 |k|/√(1+k²)；y 坐标差公式为 2p/sinθ（θ 为倾斜角）。"],
                  "焦点弦公式。"),
                M("弦长×点到直线距离法", "先求弦长，再求原点 O 到直线 l 的距离，用 1/2·|AB|·d 求面积。",
                  [f"同法一求得 |AB|={fs(chord)}；直线 l 化为一般式：{ks}x-y-{ks}·{p}/2=0。",
                   f"O 到 l 的距离 d=|−{ks}·{p}/2|/√(1+k²)={fs(F(p, 2))}×|k|/√(1+k²)={_sqrt_q(F((p * p / 4) * k * k / (k * k + 1)))}。",
                   f"S=1/2×|AB|×d=1/2×{fs(chord)}×d={area_s}。"],
                  ["直线方程常数项是 -k·p/2；点到直线距离公式分母是 √(A²+B²)。"],
                  "弦长×距离求面积。"),
            ]
            yield solve(stem, ans, methods, stars=5)
            count += 1
            if count >= 210:
                return