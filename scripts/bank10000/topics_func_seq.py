# -*- coding: utf-8 -*-
"""10000 题生成器 · 函数与导数 + 数列。"""
from __future__ import annotations

import itertools
import math
import random
from fractions import Fraction

from .common import F, M, family, fill, fs, hseed, multi, pi_frac, shuffled, single, solve, true_false_multi


def _poly3(a: int, b: int, c: int) -> str:
    """x^3 + a x^2 + b x + c → 文本。"""
    out = "x^3"
    if a:
        out += f"{'+' if a > 0 else '-'}{'' if abs(a) == 1 else abs(a)}x^2"
    if b:
        out += f"{'+' if b > 0 else '-'}{'' if abs(b) == 1 else abs(b)}x"
    if c:
        out += f"{'+' if c > 0 else '-'}{abs(c)}"
    return out


def _root_fac(r: int) -> str:
    if r == 0:
        return "x"
    return f"(x-{r})" if r > 0 else f"(x+{-r})"


def _sgn(v: int | Fraction) -> str:
    return f"+{v}" if v >= 0 else f"{v}"


def _deriv_cubic(a: int, b: int) -> str:
    """3x^2+2a x+b 的规范文本。"""
    out = "3x^2"
    if 2 * a:
        out += f"{'+' if 2 * a > 0 else '-'}{'' if abs(2 * a) == 1 else abs(2 * a)}x"
    if b:
        out += f"{'+' if b > 0 else '-'}{'' if abs(b) == 1 else abs(b)}"
    return out


def _sub_term(coef: int, factor: str) -> str:
    if coef == 0:
        return ""
    mag = abs(coef)
    magstr = "" if mag == 1 else str(mag)
    return f"{'+' if coef > 0 else '-'}{magstr}{factor}"


def _eval_cubic(a: int, b: int, c: int, x: int) -> str:
    xt = f"({x})" if x < 0 else str(x)
    parts = [f"{xt}^3", _sub_term(a, f"{xt}^2"), _sub_term(b, f"{xt}")]
    if c:
        parts.append(f"{'+' if c > 0 else '-'}{abs(c)}")
    return "".join(parts)


def _linear(m: int, k: int) -> str:
    """mx+k 的规范文本（省略系数 1 与零项）。"""
    if m == 0:
        s = ""
    elif m == 1:
        s = "x"
    elif m == -1:
        s = "-x"
    else:
        s = f"{m}x"
    if k:
        if not s:
            return str(k)
        s += f"{'+' if k > 0 else '-'}{abs(k)}"
    return s or "0"


# ============================================================ 函数与导数


@family("f1_cubic_extrema", "单选", "函数与导数")
def f1_cubic_extrema():
    for r1 in range(-7, 5):
        for r2 in range(r1 + 2, 10, 2):
            if (r1 + r2) % 2:
                continue
            for c in range(-7, 8):
                a = -3 * (r1 + r2) // 2
                b = 3 * r1 * r2
                f = lambda x: x ** 3 + a * x ** 2 + b * x + c
                Mx = f(r1)
                mn = f(r2)
                t = (3 * r2 - r1) // 2
                stem = f"已知函数 f(x)={_poly3(a, b, c)}，则 f(x) 的极大值为（ ）"
                methods = [
                    M("求导因式分解法", "先求导并因式分解，判断导数符号变化确定极大值点。",
                      [f"f'(x)={_deriv_cubic(a, b)}=3{_root_fac(r1)}{_root_fac(r2)}。",
                       f"f'(x)>0 得 x<{r1} 或 x>{r2}；f'(x)<0 得 {r1}<x<{r2}，所以 f 在 (-∞,{r1}) 递增、({r1},{r2}) 递减、({r2},+∞) 递增。",
                       f"因此 x={r1} 为极大值点，极大值 f({r1})={_eval_cubic(a, b, c, r1)}={Mx}。"],
                      ["导数符号由正变负才是极大值点，不要与极小值点混淆。", "代入极值点计算时注意负数的平方、立方符号。"],
                      "三次函数，三次项系数为正。"),
                    M("作差因式分解法", "利用 f'(r1)=0 把 f(x)-f(r1) 分解出 (x-r1)^2，直接判断极大值。",
                      [f"由 f'(r1)=0，可设 f(x)-f({r1})={_root_fac(r1)}^2{_root_fac(t)}；比较 x^2 的系数可得 t={t}。",
                       f"因为 {t}-{r1}={t - r1}>0，所以当 x≠{r1} 且 x 充分接近 {r1} 时，f(x)-f({r1})<0，即 f({r1}) 为极大值。",
                       f"计算 f({r1})={Mx}。"],
                      ["作差分解后要说明 (x-t) 在 x=r1 附近为负，才能断定极大值。"],
                      "已知一个驻点，且三次项系数为正。"),
                    M("图象趋势+选项检验法", "由三次函数两端趋势与极值点个数定位极大值，再代入检验选项。",
                      [f"x→-∞ 时 f(x)→-∞，x→+∞ 时 f(x)→+∞，且 f'(x) 有两个零点 {r1}<{r2}，故先增后减再增，极大值在 x={r1} 处。",
                       f"f({r1})={Mx}；也可把选项值代回 f(x)-f({r1})，检验 x={r1} 是否为二重根。",
                       f"故极大值为 {Mx}。"],
                      ["只看端点趋势无法确定极值大小，必须结合导数零点。"],
                      "选择题快速定位与验算。"),
                ]
                distractors = [str(c), str(mn), str(Mx + (r2 - r1)), str(Mx - 1), str(Mx + 1), str(mn + 1)]
                yield single(stem, str(Mx), distractors, methods, stars=4, seed=hseed("f1", r1, r2, c))


@family("f2_odd_monotone", "单选", "函数与导数")
def f2_odd_monotone():
    def lin(p: int, b: int) -> str:
        s = "x" if p == 1 else f"{p}x"
        if b:
            s += f"{'+' if b > 0 else '-'}{abs(b)}"
        return s

    def iv(a_: Fraction, b_: Fraction) -> str:
        return f"({fs(a_)}, {fs(b_)})"

    for a in range(1, 6):
        for p in (1, 2, 3):
            for b in range(-8, 9):
                if b == 0 and p == 1:
                    continue
                for mode in (0, 1):  # 0: <0, 1: >0
                    # 解 t = p x - b
                    # <0: t<-a 或 0<t<a ; >0: -a<t<0 或 t>a
                    sols = []
                    if mode == 0:
                        s1 = (F(-10 ** 9), F(b - a, p))
                        s2 = (F(b, p), F(b + a, p))
                        sym = "<"
                    else:
                        s1 = (F(b - a, p), F(b, p))
                        s2 = (F(b + a, p), F(10 ** 9))
                        sym = ">"
                    def fmt_iv(pair):
                        lo, hi = pair
                        left = "-∞" if lo <= -10 ** 8 else fs(lo)
                        right = "+∞" if hi >= 10 ** 8 else fs(hi)
                        return f"({left}, {right})"
                    correct = fmt_iv(s1) + "∪" + fmt_iv(s2)
                    # 干扰项：另一符号的解集、端点符号写反等
                    other_mode = 1 - mode
                    if other_mode == 0:
                        o1, o2 = (F(-10 ** 9), F(b - a, p)), (F(b, p), F(b + a, p))
                    else:
                        o1, o2 = (F(b - a, p), F(b, p)), (F(b + a, p), F(10 ** 9))
                    wrong_other = fmt_iv(o1) + "∪" + fmt_iv(o2)
                    w2 = fmt_iv((F(b - a, p), F(b + a, p))) if mode == 0 else fmt_iv((F(b - a, p), F(b + a, p)))
                    w3 = f"({fs(F(b, p) - a)}, {fs(F(b, p) + a)})"
                    w4 = fmt_iv((F(-10 ** 9), F(b, p))) + "∪" + fmt_iv((F(b + a, p), F(10 ** 9)))
                    expr = f"f({lin(p, -b)}){sym}0"
                    stem = (
                        f"已知定义在 R 上的奇函数 f(x) 在 (0,+∞) 上单调递增，且 f({a})=0，"
                        f"则不等式 {expr} 的解集为（ ）"
                    )
                    sign_word = "小于 0" if mode == 0 else "大于 0"
                    methods = [
                        M("奇函数对称性+单调性法", "先确定 f(t) 的零点与符号分布，再把 t 换成 px-b 解不等式。",
                          [f"f(x) 为奇函数且 f({a})=0 ⇒ f(-{a})=-f({a})=0，f(0)=0；f 在 (0,+∞) 递增，由奇函数对称性 f 在 (-∞,0) 上也递增。",
                           f"故 f(t){'<0' if mode == 0 else '>0'} ⇔ t∈{'(-∞,-%d)∪(0,%d)' % (a, a) if mode == 0 else '(-%d,0)∪(%d,+∞)' % (a, a)}。",
                           f"令 t={lin(p, -b)}，解对应一次不等式得解集 {correct}。"],
                          ["开区间端点处的函数值为 0，不满足严格不等式，端点不能取。", "奇函数在对称区间上单调性相同，不要误判为相反。"],
                          "定义域为 R 的奇函数，已知正半轴单调性与一个正零点。"),
                        M("数形结合法", "画出 f(t) 的草图，按 t 的符号区间读出解集，再作线性变换。",
                          [f"草图过 (-{a},0)、(0,0)、({a},0)，且自左向右上升，因此 x 轴下方为 {'(-∞,-%d)∪(0,%d)' % (a, a) if mode == 0 else '(-%d,0)∪(%d,+∞)' % (a, a)}。",
                           f"把横坐标换成 {lin(p, -b)}，由图象读出满足 {expr} 的 x 范围为 {correct}。"],
                          ["图像法要注意平移与伸缩方向，解出 x 后要检查端点开闭。"],
                          "适合选择题快速作图。"),
                        M("特殊点检验排除法", "用零点与符号关键点对选项进行排除，再验证边界。",
                          [f"取 t=-{a}、0、{a} 时 f(t)=0；取 t=-{a}-1、-{a // 2 if a > 1 else 1}、{a // 2 if a > 1 else 1}、{a + 1} 可知 f(t) 的符号为：负区间 {'(-∞,-%d) 与 (0,%d)' % (a, a) if mode == 0 else '(-%d,0) 与 (%d,+∞)' % (a, a)}。",
                           f"将 t={lin(p, -b)} 代入上述区间求交，可得解集 {correct}，排除其余选项。"],
                          ["特殊点只能用于排除，最终要用单调性确认；端点处严格不等号要开区间。"],
                          "选择题排除法。"),
                    ]
                    yield single(stem, correct, [wrong_other, w2, w3, w4], methods, stars=4, seed=hseed("f2", a, p, b, mode))


@family("f3_cubic_props_multi", "多选", "函数与导数")
def f3_cubic_props_multi():
    for a in range(1, 11):
        for c in range(-8, 9):
            Mx = 2 * a ** 3 + c
            mn = c - 2 * a ** 3
            if Mx > 0 and mn < 0:
                z = 3
            elif Mx == 0 or mn == 0:
                z = 2
            else:
                z = 1
            wrong_z = 4 - z if z != 4 else 2
            stem = f"已知函数 f(x)=x^3-{3 * a * a}x{_sgn(c)}，则下列结论正确的是（ ）"
            pool = [
                (f"函数 f(x) 的图象关于点 (0,{c}) 对称", True),
                (f"函数 f(x) 在 (-∞,-{a}) 上单调递增", True),
                (f"函数 f(x) 在 (-∞,-{a}) 上单调递减", False),
                (f"x={a} 是函数 f(x) 的极小值点", True),
                (f"x={a} 是函数 f(x) 的极大值点", False),
                (f"函数 f(x) 的极大值为 {Mx}", True),
                (f"函数 f(x) 的极小值为 {mn}", True),
                (f"函数 f(x) 的极小值为 {Mx}", False) if Mx != mn else (f"函数 f(x) 的极小值为 {mn + 2}", False),
                (f"函数 f(x) 恰有 {z} 个零点", True),
                (f"函数 f(x) 恰有 {wrong_z} 个零点", False),
                (f"曲线 y=f(x) 在 x=0 处的切线斜率为 -{3 * a * a}", True),
                ("曲线 y=f(x) 在 x=0 处的切线斜率为 0", False),
                ("函数 f(x) 为奇函数", c == 0),
                ("函数 f(x) 为偶函数", False),
                ("函数 f(x) 在 (-∞,+∞) 上单调递增", False),
            ]
            # 若 c==0 会出现“奇函数”真与“偶函数”假，足够；若真项数量不足补足
            raw = true_false_multi(stem, pool, seed=hseed("f3", a, c),
                                   methods=[
                                       M("求导+单调性法", "求导确定单调区间、极值点与极值，再逐项判断。",
                                                         [f"f'(x)=3x^2-{3 * a * a}=3(x-{a})(x+{a})；f'(x)>0 得 x<-{a} 或 x>{a}，f'(x)<0 得 -{a}<x<{a}。",
                                          f"故增区间为 (-∞,-{a})、({a},+∞)，减区间为 (-{a},{a})；极大值 f(-{a})={Mx}，极小值 f({a})={mn}。",
                                          f"由极值符号：极大值 {Mx} 与极小值 {mn} 比较，结合三次函数两端趋势可得零点个数为 {z}；再逐项核对选项。"],
                                         ["极值点处导数为 0 只是必要条件，要说明导数变号。", "零点个数由极值正负与两端趋势共同决定。"],
                                         "三次多项式函数。"),
                                       M("奇偶/对称中心法", "分离常数项，利用 y=x^3-3a^2x 为奇函数得到对称中心与单调性。",
                                         [f"设 g(x)=x^3-{3 * a * a}x，则 g(-x)=-g(x) 为奇函数，f(x)=g(x){_sgn(c)} 的图象关于点 (0,{c}) 对称。",
                                          f"g'(x)=3(x-{a})(x+{a})，可判断 g 的单调区间与极值；f 的图象由 g 上下平移 {c} 个单位得到，极值分别为 {Mx}、{mn}。",
                                          "结合奇函数对称性与平移后的零点情况逐项判断。"],
                                         ["平移只改变纵坐标，不改变对称轴/极值点横坐标。"],
                                         "三次函数可拆为奇函数+常数。"),
                                       M("零点存在与图像法", "利用极值符号判断零点个数，用特殊值排除错误选项。",
                                         [f"极大值 f(-{a})={Mx}，极小值 f({a})={mn}；x→-∞ 时 f→-∞，x→+∞ 时 f→+∞。",
                                          f"当极大值>0 且极小值<0 时有 3 个零点；有一个极值为 0 时有 2 个零点；同号时有 1 个零点。本题极大值 {Mx}，极小值 {mn}，故零点个数为 {z}。",
                                          "再用 x=0 处切线斜率等具体结论核对选项。"],
                                         ["极值恰好为 0 时是重根，零点个数要相应减少。"],
                                         "三次函数零点个数判断。"),
                                   ],
                                   stars=4)
            if raw is not None:
                yield raw


@family("f4_cubic_multi2", "多选", "函数与导数")
def f4_cubic_multi2():
    for r1 in range(-5, 4):
        for r2 in range(r1 + 2, 8, 2):
            for c in range(-5, 6):
                a = -3 * (r1 + r2) // 2
                b = 3 * r1 * r2
                f = lambda x: x ** 3 + a * x ** 2 + b * x + c
                Mx, mn = f(r1), f(r2)
                zeros = 3 if (Mx > 0 and mn < 0) else (2 if (Mx == 0 or mn == 0) else 1)
                x0 = (r1 + r2) // 2
                y0 = f(x0)
                stem = f"已知函数 f(x)={_poly3(a, b, c)}，则下列结论正确的是（ ）"
                pool = [
                    (f"函数 f(x) 在 (-∞,{r1}) 上单调递增", True),
                    (f"函数 f(x) 在 ({r1},{r2}) 上单调递减", True),
                    (f"函数 f(x) 在 ({r1},{r2}) 上单调递增", False),
                    (f"x={r1} 是函数 f(x) 的极大值点", True),
                    (f"x={r1} 是函数 f(x) 的极小值点", False),
                    (f"x={r2} 是函数 f(x) 的极小值点", True),
                    (f"x={r2} 是函数 f(x) 的极大值点", False),
                    (f"函数 f(x) 的极大值为 {Mx}", True),
                    (f"函数 f(x) 的极小值为 {mn}", True),
                    (f"函数 f(x) 的极大值为 {mn}", False) if Mx != mn else (f"函数 f(x) 的极大值为 {Mx + 1}", False),
                    (f"点 ({x0},{y0}) 是曲线 y=f(x) 的对称中心", True),
                    (f"直线 x={r1} 是曲线 y=f(x) 的对称轴", False),
                    (f"函数 f(x) 恰有 {zeros} 个零点", True),
                    (f"函数 f(x) 恰有 {zeros + 1} 个零点", False),
                ]
                raw = true_false_multi(
                    stem, pool, seed=hseed("f4", r1, r2, c),
                    methods=[
                        M("求导定单调与极值法", "因式分解导数，得到单调区间、极值点与极值。",
                          [f"f'(x)={_deriv_cubic(a, b)}=3{_root_fac(r1)}{_root_fac(r2)}。",
                           f"导数符号：x<{r1} 或 x>{r2} 为正，{r1}<x<{r2} 为负，故增区间 (-∞,{r1})、({r2},+∞)，减区间 ({r1},{r2})。",
                           f"x={r1} 为极大值点，极大值 f({r1})={Mx}；x={r2} 为极小值点，极小值 f({r2})={mn}。"],
                          ["判断极值必须看导数在零点两侧是否变号。"],
                          "三次函数，导数可因式分解。"),
                        M("零点个数与极值符号法", "三次函数的零点个数由极大值、极小值的符号决定。",
                          [f"极大值 {Mx}，极小值 {mn}；又 x→-∞ 时 f(x)→-∞，x→+∞ 时 f(x)→+∞。",
                           f"极大值{'>0' if Mx > 0 else '=0' if Mx == 0 else '<0'}，极小值{'>0' if mn > 0 else '=0' if mn == 0 else '<0'}，结合图象与 x 轴交点个数得零点数为 {zeros}。"],
                          ["极大值或极小值等于 0 时对应切触，零点个数会少一个。"],
                          "三次函数零点个数判断。"),
                        M("对称中心与整体平移法", "利用三次函数对称中心公式或平移后为奇函数判断对称性。",
                          [f"三次函数 f(x)=x^3+Ax^2+Bx+C 的对称中心横坐标为 x=-A/3={x0}，纵坐标 y0=f({x0})={y0}。",
                           f"令 x={x0}+t 代入可验证 f({x0}+t)-{y0} 是关于 t 的奇函数（常数项与二次项抵消），故对称中心为 ({x0},{y0})，不是对称轴。"],
                          ["三次函数只有对称中心，没有对称轴；注意区分选项措辞。"],
                          "三次函数图象对称性。"),
                    ],
                    stars=4,
                )
                if raw is not None:
                    yield raw


@family("f5_cubic_tangent_fill", "填空", "函数与导数")
def f5_cubic_tangent_fill():
    for a in range(-8, 9):
        for b in range(-8, 9):
            if a == 0 and b == 0:
                continue
            n = 1 + a + b
            m = 3 + 2 * a + b
            k = n - m  # 切线 y=m x + k
            stem = (
                f"已知曲线 y={_poly3(a, b, 0)} 在 x=1 处的切线方程为 y={_linear(m, k)}，"
                f"则 ab 的值为______。"
            )
            ans = a * b
            a_term = "" if a == 0 else f"{'+' if a > 0 else '-'}{'' if abs(a) == 1 else abs(a)}(1+t)^2"
            b_term = "" if b == 0 else f"{'+' if b > 0 else '-'}{'' if abs(b) == 1 else abs(b)}(1+t)"
            methods = [
                M("导数几何意义法", "切点处函数值等于切线值、导数值等于切线斜率，联立求 a,b。",
                  [f"f(x)={_poly3(a, b, 0)}，f(1)=1+a+b={n}；切线 y={_linear(m, k)} 在 x=1 处纵坐标为 {n} ✓。",
                   f"f'(x)={_deriv_cubic(a, b)}，斜率 f'(1)=3+2a+b={m}。",
                   f"联立 1+a+b={n} 与 3+2a+b={m}，两式相减得 a={a}，回代得 b={b}，所以 ab={ans}。"],
                  ["切点处导数值是切线斜率，不要把 f'(1) 与 f(1) 混用。"],
                  "切点横坐标已知的多项式曲线。"),
                M("切线重根/比较系数法", "切线方程与曲线方程联立后，x=1 是差函数的二重根，用 F(1)=0、F'(1)=0 求解。",
                  [f"令 F(x)=f(x)-y_切={_poly3(a, b, 0)}-({_linear(m, k)})。",
                   f"相切要求 x=1 为二重根：F(1)=0 且 F'(1)=0，即 1+a+b={n} 与 3+2a+b={m}。",
                   f"解得 a={a}，b={b}，故 ab={ans}。"],
                  ["只令 F(1)=0 只能保证相交，必须同时令 F'(1)=0。"],
                  "多项式曲线与直线相切。"),
                M("局部展开法", "把 f(x) 在 x=1 处按增量 t=x-1 展开，一次项系数即斜率、常数项即切点纵坐标。",
                  [f"设 x=1+t，则 f(1+t)=(1+t)^3{a_term}{b_term}={n}{_sgn(m)}t{_sgn(3 + a)}t^2+t^3。",
                   f"一次项系数 {m} 应为切线斜率，常数项 {n} 应为切线在 x=1 处纵坐标；对照所给切线 y={_linear(m, k)} 在 x=1 时为 {n} ✓。",
                   f"由展开式常数项 1+a+b={n}、一次项 3+2a+b={m}，解得 a={a}、b={b}，ab={ans}。"],
                  ["局部展开时注意 (1+t)^2 的系数是 2，不要漏项。"],
                  "多项式函数在已知点处的局部展开。"),
            ]
            yield fill(stem, str(ans), methods, stars=4)


@family("f6_cubic_zeros_fill", "填空", "函数与导数")
def f6_cubic_zeros_fill():
    for a in range(1, 8):
        for t in range(-4, 5):
            ext = 2 * a ** 3
            for mode in (0, 1, 2):
                poly = f"(x{'+' if -t > 0 else '-'}{abs(t)})^3" if t != 0 else "x^3"
                u_expr = f"x-{t}" if t > 0 else (f"x+{-t}" if t < 0 else "x")
                mid = f"-{3 * a * a}(x{'+' if -t > 0 else '-'}{abs(t)})" if t != 0 else f"-{3 * a * a}x"
                stem_head = f"已知函数 f(x)={poly}{mid}+b（b 为实数）。"
                if mode == 0:
                    stem = stem_head + "若 f(x) 恰有三个不同的零点，则 b 的取值范围是______。"
                    ans = f"(-{ext}, {ext})"
                    ans_desc = f"(-{ext},{ext})"
                elif mode == 1:
                    stem = stem_head + "若 f(x) 恰有两个不同的零点，则 b 的值为______。"
                    ans = f"{ext} 或 -{ext}"
                    ans_desc = f"b=±{ext}"
                else:
                    stem = stem_head + "若 f(x) 有且只有一个零点，则 b 的取值范围是______。"
                    ans = f"(-∞, -{ext}) ∪ ({ext}, +∞)"
                    ans_desc = f"(-∞,-{ext})∪({ext},+∞)"
                methods = [
                    M("求导+极值符号法", "求导得两个极值点，算极值后按零点个数讨论 b 的范围。",
                      [f"令 u={u_expr}，则 f(x)=g(u)=u^3-{3 * a * a}u+b，g'(u)=3u^2-{3 * a * a}=3(u-{a})(u+{a})。",
                       f"u=-{a} 时 g 取极大值 {2 * a ** 3}+b；u={a} 时取极小值 b-{2 * a ** 3}；且 u→-∞ 时 g→-∞，u→+∞ 时 g→+∞。",
                       f"三个不同零点 ⇔ 极大值>0 且极小值<0 ⇔ -{ext}<b<{ext}；恰有两个零点 ⇔ 极值为 0 ⇔ b=±{ext}；一个零点 ⇔ 极值同号 ⇔ b<-{ext} 或 b>{ext}。本题：{ans_desc}。"],
                      ["平移只改变零点位置不改变个数；注意极值等于 0 时是重根（两个不同零点）。"],
                      "三次函数零点个数讨论。"),
                    M("平移换元法", "把 x-t 看作整体 u，转化为标准三次函数 u^3-3a^2u+b 的零点问题。",
                      [f"令 u={u_expr}，则 f(x)=u^3-{3 * a * a}u+b，零点个数与 x 无关，只取决于 u 的方程。",
                       f"h(u)=u^3-{3 * a * a}u 在 u=-{a} 取极大值 {ext}，在 u={a} 取极小值 -{ext}；f(x)=0 ⇔ h(u)=-b。",
                       f"水平线 y=-b 与 h(u) 图象交点个数：-{ext}<-b<{ext} 时 3 个；-b=±{ext} 时 2 个；-b<-{ext} 或 -b>{ext} 时 1 个。解得 {ans_desc}。"],
                      ["换元后要说明 u 与 x 一一对应，零点个数不变。"],
                      "可平移的三次函数。"),
                    M("分离参数/水平线法", "把 b 分离到等式一侧，用一条水平线与固定三次曲线交点个数求解。",
                      [f"方程 f(x)=0 ⇔ b=-({u_expr})^3+{3 * a * a}({u_expr}) =: h(x)。",
                       f"h'(x)=-3({u_expr})^2+{3 * a * a}，h 在 x={t - a} 取极小值 -{ext}，在 x={t + a} 取极大值 {ext}。",
                       f"由 h(x) 的图象，水平线 y=b 与其交点个数随 b 变化：{ans_desc} 对应题目要求的零点个数。"],
                      ["分离参数后要画/说明 h(x) 的单调性与两端趋势，避免只凭极值猜测。"],
                      "参数可分离的三次方程根的个数。"),
                ]
                yield fill(stem, ans, methods, stars=4)


@family("f7_cubic_param_solve", "解答", "函数与导数")
def f7_cubic_param_solve():
    for a in range(1, 8):
        for d in range(1, 7):
            for c in range(-5, 6):
                r1, r2 = a - d, a + d
                bcoef = 3 * (a * a - d * d)
                f = lambda x: x ** 3 - 3 * a * x ** 2 + bcoef * x + c
                Mx, mn = f(r1), f(r2)
                assert Mx > mn
                stem = (
                    f"已知函数 f(x)=x^3-{3 * a}x^2{_sgn(bcoef)}x{_sgn(c)}。\n"
                    f"(1) 求 f(x) 的单调区间与极值；\n"
                    f"(2) 若关于 x 的方程 f(x)=m 有三个互不相同的实数根，求实数 m 的取值范围。"
                )
                ans = (
                    f"(1) 单调递增区间为 (-∞,{r1}) 和 ({r2},+∞)，单调递减区间为 ({r1},{r2})；"
                    f"极大值 f({r1})={Mx}，极小值 f({r2})={mn}；"
                    f"(2) m∈({mn}, {Mx})。"
                )
                methods = [
                    M("求导因式分解+单调区间法", "求导并因式分解，列表确定单调区间与极值。",
                      [f"f'(x)=3x^2{_sgn(-6 * a)}x{_sgn(bcoef)}=3{_root_fac(r1)}{_root_fac(r2)}。",
                       f"令 f'(x)>0 得 x<{r1} 或 x>{r2}；令 f'(x)<0 得 {r1}<x<{r2}。故增区间为 (-∞,{r1})、({r2},+∞)，减区间为 ({r1},{r2})。",
                       f"x={r1} 处导数由正变负，取极大值 f({r1})={Mx}；x={r2} 处由负变正，取极小值 f({r2})={mn}。",
                       f"方程 f(x)=m 有三个不同实根 ⇔ 水平线 y=m 与曲线有三个交点 ⇔ 极小值<m<极大值，即 {mn}<m<{Mx}。"],
                      ["极点处要说明导数变号；第(2)问不要漏掉两端趋势（三次项系数为正时两端分别趋于 -∞、+∞）。"],
                      "三次函数，导数为开口向上的二次函数。"),
                    M("配方换元/对称中心法", "利用 f'(x)=3[(x-a)^2-d^2] 与换元 x=a+t 简化极值计算。",
                      [f"f'(x)=3[(x-{a})^2-{d * d}]，零点为 x={a}±{d}，即 {r1}、{r2}；导数符号只由 |x-{a}| 与 {d} 的大小决定。",
                       f"令 x={a}+t，由 f'(x)=3[(x-{a})^2-{d * d}] 知 f({a}+t) 在 t=-{d}、t={d} 处取极值；展开整理得 f({a}+t)=t^3-{3 * d * d}t{_sgn(a ** 3 - 3 * a * d * d + c)}。",
                       f"t=-{d} 时取极大值 {Mx}，t={d} 时取极小值 {mn}；由单调性知 f 在 (-∞,{r1}) 增、({r1},{r2}) 减、({r2},+∞) 增，所以 m∈({mn},{Mx})。"],
                      ["换元展开时注意常数项与一次项系数，避免符号错误。"],
                      "三次函数对称中心在 x=a 的变形技巧。"),
                    M("方程根分布/水平线法", "把方程 f(x)=m 的根个数转化为曲线与水平线的交点个数。",
                      [f"由 (1) 的单调性：f 在 (-∞,{r1}) 从 -∞ 增到极大值 {Mx}，在 ({r1},{r2}) 从 {Mx} 减到极小值 {mn}，在 ({r2},+∞) 从 {mn} 增到 +∞。",
                       f"当 m<{mn} 时只有 1 个交点；当 m={mn} 或 m={Mx} 时有 2 个交点；当 {mn}<m<{Mx} 时有 3 个不同交点。",
                       f"故 f(x)=m 有三个互不相同实根时，m∈({mn},{Mx})。"],
                      ["水平线恰过极值时交点个数为 2（其中一个为重根），不满足“互不相同”。"],
                      "三次函数图象与水平线交点个数。"),
                ]
                yield solve(stem, ans, methods, stars=5)


@family("f8_separation_solve", "解答", "函数与导数")
def f8_separation_solve():
    for p in range(1, 9):
        for L in range(1, 7):
            for U in range(L + 1, 10):
                h = lambda x: 3 * p * x - x * x
                cands = [F(h(L)), F(h(U))]
                vertex = F(3 * p, 2)
                if L <= vertex <= U:
                    cands.append(F(9 * p * p, 4))
                mx, mn = max(cands), min(cands)
                stem = (
                    f"已知函数 f(x)=x^3-{3 * p}x^2+ax，其中 a∈R。\n"
                    f"(1) 若不等式 f(x)≥0 对任意 x∈[{L},{U}] 恒成立，求实数 a 的取值范围；\n"
                    f"(2) 若存在 x∈[{L},{U}]，使得 f(x)≥0 成立，求实数 a 的取值范围。"
                )
                ans = f"(1) a≥{fs(mx)}；(2) a≥{fs(mn)}。"
                methods = [
                    M("参变分离+二次函数最值法", "因 x>0，把 a 分离出来，转化为二次函数在闭区间上的最值。",
                      [f"x∈[{L},{U}] 时 x>0，f(x)≥0 ⇔ a≥3·{p}x-x^2=:h(x)。",
                       f"h(x)=-x^2+{3 * p}x 的图象开口向下，对称轴为 x={fs(vertex)}。",
                       f"在 [{L},{U}] 上：h({L})={h(L)}，h({U})={h(U)}" + (f"，顶点 h({fs(vertex)})={fs(F(9 * p * p, 4))}" if L <= vertex <= U else "") + f"；故 h(x) 的最大值为 {fs(mx)}，最小值为 {fs(mn)}。",
                       f"(1) 恒成立需 a≥h(x) 对所有 x 成立，即 a≥{fs(mx)}；(2) 存在 x 使 a≥h(x) 成立，只需 a≥h_min，即 a≥{fs(mn)}。"],
                      ["分离参数前必须确认 x>0 才能除以 x 且不等号不变向；恒成立对应最大值，存在性对应最小值。"],
                      "区间在正半轴上的三次不等式恒成立/存在性问题。"),
                    M("二次函数配方法", "直接研究 g(x)=x^2-3px+a（或 h(x)）的对称轴与区间位置关系。",
                      [f"因为 x>0，f(x)≥0 ⇔ g(x)=x^2-{3 * p}x+a≥0。g(x) 的对称轴为 x={fs(vertex)}，开口向上。",
                       f"在 [{L},{U}] 上，g 的最小值在离对称轴最近的点取得，最大值在离对称轴最远的端点取得。",
                       f"计算端点与顶点（若在区间内）得 h(x)=3·{p}x-x^2 的最大值 {fs(mx)}、最小值 {fs(mn)}，即 g(x) 的最小值为 a-{fs(mx)}、最大值为 a-{fs(mn)}。",
                       f"(1) g(x)≥0 恒成立 ⇔ a-{fs(mx)}≥0 ⇔ a≥{fs(mx)}；(2) 存在 x 使 g(x)≥0 ⇔ 最大值 a-{fs(mn)}≥0 ⇔ a≥{fs(mn)}。"],
                      ["闭区间上二次函数最值要在端点与顶点中比较，不能只看顶点。"],
                      "二次函数在闭区间上的最值。"),
                    M("最值候选点比较法", "闭区间上二次函数 h(x) 的最值只可能在端点或顶点取得，逐点计算并验证。",
                      [f"h(x)=3·{p}x-x^2，h'(x)=3·{p}-2x，驻点 x={fs(vertex)}。",
                       f"候选值：h({L})={h(L)}，h({U})={h(U)}" + (f"，h({fs(vertex)})={fs(F(9 * p * p, 4))}" if L <= vertex <= U else "（驻点不在区间内）") + "。",
                       f"比较得 h_max={fs(mx)}，h_min={fs(mn)}。",
                       f"由 f(x)≥0 ⇔ a≥h(x)（x>0）：(1) 对任意 x 成立 ⇔ a≥h_max={fs(mx)}；(2) 存在 x 成立 ⇔ a≥h_min={fs(mn)}。"],
                      ["端点值是闭区间最值的必要候选；驻点不在区间内时不要强行代入。"],
                      "闭区间上二次函数最值的候选点法。"),
                ]
                yield solve(stem, ans, methods, stars=4)


@family("f9_log_min_solve", "解答", "函数与导数")
def f9_log_min_solve():
    for t in range(0, 9):
        for A in range(2, 31):
            shift = "x" if t == 0 else f"(x-{t})"
            stem = (
                f"已知函数 f(x)=ln({ 'x' if t == 0 else f'x-{t}' })+{A}/({'x' if t == 0 else f'x-{t}'})-b（x>{t}，b∈R）。\n"
                f"(1) 求 f(x) 的单调区间与最小值（用含 b 的式子表示）；\n"
                f"(2) 若 f(x)≥0 对任意 x>{t} 恒成立，求实数 b 的取值范围；\n"
                f"(3) 若曲线 y=f(x) 在 x={t + 1} 处的切线经过点 ({t},0)，求 b 的值。"
            )
            ans = (
                f"(1) 单调递减区间为 ({t},{t + A})，单调递增区间为 ({t + A},+∞)，"
                f"最小值为 ln{A}+1-b；"
                f"(2) b≤ln{A}+1；"
                f"(3) b={2 * A - 1}。"
            )
            methods = [
                M("直接求导法", "对 f(x) 直接求导，判断单调性并处理恒成立与切线条件。",
                  [f"f'(x)=1/(x-{t})-{A}/(x-{t})^2=(x-{t - A})/(x-{t})^2。",
                   f"当 {t}<x<{t + A} 时 f'(x)<0，当 x>{t + A} 时 f'(x)>0，故减区间 ({t},{t + A})，增区间 ({t + A},+∞)，最小值 f({t + A})=ln{A}+1-b。",
                   f"(2) f(x)≥0 恒成立 ⇔ f_min=ln{A}+1-b≥0 ⇔ b≤ln{A}+1。",
                   f"(3) f({t + 1})={A}-b，f'({t + 1})=1-{A}，切线 y-({A}-b)=(1-{A})(x-{t + 1})；令 x={t} 得 y={2 * A}-b-1=0，所以 b={2 * A - 1}。"],
                  ["求导时注意 (x-t) 为内层函数；切线经过点 (t,0) 要代入切线方程求 b。"],
                  "定义域 x>t，含对数与分式。"),
                M("换元法", "令 u=x-t>0，把函数化为标准形式 g(u)=ln u+A/u-b，再求导。",
                  [f"设 u=x-{t}>0，则 g(u)=ln u+{A}/u-b，g'(u)=1/u-{A}/u^2=(u-{A})/u^2。",
                   f"g 在 (0,{A}) 上递减，在 ({A},+∞) 上递增，最小值 g({A})=ln{A}+1-b；回到 x 即减区间 ({t},{t + A})、增区间 ({t + A},+∞)。",
                   f"(2) g_min≥0 ⇔ b≤ln{A}+1。",
                   f"(3) 在 u=1（x={t + 1}）处 g(1)={A}-b，g'(1)=1-{A}，切线过 (u=0,y=0)：0-({A}-b)=(1-{A})(0-1) ⇒ b={2 * A - 1}。"],
                  ["换元后定义域变为 u>0，点 (t,0) 对应 u=0（不在定义域内，只是切线经过该点）。"],
                  "平移换元简化运算。"),
                M("不等式放缩/切线放缩法", "利用 ln v≥1-1/v（v>0）求最小值，再用导数处理切线条件。",
                  [f"令 v=u/{A}，则 ln u+{A}/u=ln{A}+ln v+1/v；由 ln v≥1-1/v 得 ln v+1/v≥1，等号当且仅当 v=1 即 u={A} 时成立。",
                   f"所以 f(x)≥ln{A}+1-b，且最小值在 x={t + A} 处取得；单调区间由 u<{A} 与 u>{A} 得到。",
                   f"(2) 恒成立 ⇔ 最小值≥0 ⇔ b≤ln{A}+1；(3) 切线条件用导数 g'(1)=1-{A}、g(1)={A}-b 代入点 (t,0)，解得 b={2 * A - 1}。"],
                  ["放缩等号成立条件要验证；切线问题仍需回到导数计算，不能只用放缩。"],
                  "指对放缩与切线问题。"),
            ]
            yield solve(stem, ans, methods, stars=5)


# ============================================================ 数列


@family("n1_basic_single", "单选", "数列")
def n1_basic_single():
    # 等差
    for p in range(1, 8):
        for q in range(p + 1, 11):
            for r in range(q + 1, 13):
                for a1 in (-3, -2, -1, 1, 2, 3):
                    for d in (-3, -2, -1, 1, 2, 3):
                        ap = a1 + (p - 1) * d
                        aq = a1 + (q - 1) * d
                        ar = a1 + (r - 1) * d
                        if (p, q, r) == (1, 2, 3) and a1 == 1 and d == 1:
                            # 避免与原 sample 题过于接近的个别组合仍可保留，但略去
                            pass
                        stem = f"已知等差数列 {{a_n}} 中，a_{p}={ap}，a_{q}={aq}，则 a_{r}=（ ）"
                        # 三个不同错误答案
                        wrong_candidates = [
                            aq + (r - q + 1) * d,
                            aq - (r - q) * d,
                            aq + (r - q) * (d + 1 if d > 0 else d - 1),
                            ap + (r - p + 1) * d,
                            aq + (r - q) * d + (q - p),
                            a1 + (r - 1) * d + (q - p),
                            ar + 1,
                            ar + 2,
                            ar - 1,
                        ]
                        methods = [
                            M("基本量法", "用首项 a1 与公差 d 表示已知两项，解方程组。",
                              [f"a_{q}-a_{p}=({q}-{p})d，即 {aq}-({ap})={q - p}d，d={d}。",
                               f"a_1=a_{p}-({p}-1)d={a1}，所以 a_{r}=a_1+({r}-1)d={ar}。"],
                              ["下标差是 q-p，不要用 q 或 p 直接作分母。", "负数公差运算注意符号。"],
                              "等差数列已知两项求另一项。"),
                            M("通项线性性质法", "等差中下标成比例对应项也成比例：a_r=a_p+(r-p)/(q-p)·(a_q-a_p)。",
                              [f"a_r=a_{p}+({r}-{p})·d，且 d=(a_{q}-a_{p})/({q}-{p})={d}。",
                               f"所以 a_{r}={ap}+({r - p})×{d}={ar}。"],
                              ["比例系数是 (r-p)/(q-p)，不要写成 (r-p)/(q-p)+1。"],
                              "等差数列任意两项可定通项。"),
                            M("一次函数模型法", "通项 a_n=dn+(a_1-d) 是关于 n 的一次函数，过点 (p,a_p),(q,a_q)。",
                              [f"两点 ({p},{ap})、({q},{aq}) 确定直线，斜率 d=({aq}-{ap})/({q}-{p})={d}。",
                               f"当 n={r} 时，a_{r}={ap}+({r}-{p})×{d}={ar}。"],
                              ["把 n 代入时不要漏掉截距；可再核对 a_q。"],
                              "等差数列通项是一次函数。"),
                        ]
                        yield single(stem, str(ar), [str(x) for x in wrong_candidates], methods, stars=3 if q - p <= 2 else 4,
                                     seed=hseed("n1a", p, q, r, a1, d))
    # 等比
    for p in range(1, 4):
        for q in range(p + 1, 6):
            for r in range(q + 1, 7):
                for a1 in (1, 2, 3, -1, -2):
                    for ratio in (2, 3, -2):
                        ap = a1 * ratio ** (p - 1)
                        aq = a1 * ratio ** (q - 1)
                        ar = a1 * ratio ** (r - 1)
                        stem = f"已知等比数列 {{a_n}} 中，a_{p}={ap}，a_{q}={aq}，则 a_{r}=（ ）"
                        wrong = [
                            a1 * ratio ** (r - 1) * (-1 if ratio > 0 else 1),
                            aq * (r - q) * ratio,
                            aq * ratio ** (r - q + 1),
                            aq * ratio ** (r - q - 1) if r - q - 1 >= 0 else aq + ratio,
                            ar + (q - p),
                            ap * ratio ** (r - p + 1),
                            ar + 1,
                            ar + 2,
                            ar - 1,
                        ]
                        qpow = ratio ** (q - p)
                        a1_actual = a1
                        methods = [
                            M("基本量法", "设首项 a1 与公比 Q（Q≠0），列方程求 Q 再求 a_r。",
                              [f"由 a_{q}/a_{p}={aq}/{ap}={qpow} 得 Q^{q - p}={qpow}，所以公比 Q={ratio}。",
                               f"a_1=a_{p}÷Q^{p - 1}={a1_actual}，从而 a_{r}=a_1·Q^{r - 1}={ar}。"],
                              ["开方时注意公比可以为负；分母不能为 0；指数是项数减 1。"],
                              "等比数列已知两项。"),
                            M("等比中项/项的性质法", "下标差相等则项的比值相等，直接用 a_r=a_q·Q^{r-q}。",
                              [f"由 a_q/a_p=Q^{q-p} 得 Q={ratio}。",
                               f"a_{r}=a_{q}·Q^{r-q}={aq}×({ratio})^{r - q}={ar}。"],
                              ["指数是 r-q 而不是 r-q+1；注意负公比的符号随指数变化。"],
                              "等比数列通项性质。"),
                            M("指数函数模型法", "等比通项 a_n=a_1 Q^{n-1} 是指数型函数，可由两项比值定公比。",
                              [f"a_n 关于 n 的指数增长率为 Q，Q^{q - p}=a_q/a_p={qpow} ⇒ Q={ratio}。",
                               f"a_{r}=a_{p}·Q^{r-p}={ap}×({ratio})^{r - p}={ar}。"],
                              ["计算幂时注意先定符号再乘方。"],
                              "等比数列通项模型。"),
                        ]
                        yield single(stem, str(ar), [str(x) for x in wrong], methods, stars=4,
                                     seed=hseed("n1g", p, q, r, a1, ratio))


@family("n2_sum_single", "单选", "数列")
def n2_sum_single():
    for k in range(2, 8):
        for a1 in range(-6, 9):
            for d in range(1, 6):
                m1 = k * a1 + k * (k - 1) // 2 * d
                m2 = 2 * k * a1 + k * (2 * k - 1) * d
                s3 = 3 * k * a1 + 3 * k * (3 * k - 1) // 2 * d
                assert s3 == 3 * (m2 - m1)
                stem = f"已知等差数列 {{a_n}} 的前 n 项和为 S_n，若 S_{k}={m1}，S_{2 * k}={m2}，则 S_{3 * k}=（ ）"
                methods = [
                    M("片段和成等差法", "S_k, S_2k-S_k, S_3k-S_2k 成等差数列。",
                      [f"S_k={m1}，S_{{2k}}-S_k={m2}-({m1})={m2 - m1}。",
                       f"下一段 S_{{3k}}-S_{{2k}}=({m2 - m1})+[(S_{{2k}}-S_k)-S_k]={2 * m2 - 3 * m1}。",
                       f"所以 S_{{3k}}=S_{{2k}}+({2 * m2 - 3 * m1})={m2}+({2 * m2 - 3 * m1})={s3}。"],
                      ["三段的公差是 (S_2k-S_k)-S_k，不要误认为还是 S_k。"],
                      "等差数列前 n 项和的片段和性质。"),
                    M("基本量/求和公式法", "用 S_n=na_1+n(n-1)d/2 列方程组求 a1,d，再算 S_3k。",
                      [f"由 S_{k}={k}a_1+{k * (k - 1) // 2}d={m1}，S_{2 * k}={2 * k}a_1+{k * (2 * k - 1)}d={m2}。",
                       f"解得 a_1={a1}，d={d}。",
                       f"所以 S_{3 * k}={3 * k}×{a1}+{3 * k * (3 * k - 1) // 2}×{d}={s3}。"],
                      ["解方程组时注意第二式系数是 2k(2k-1)/2=k(2k-1)。"],
                      "等差数列基本量法。"),
                    M("二次函数待定系数法", "S_n=An^2+Bn 无常数项，用 S_k、S_2k 待定 A、B 再求 S_3k。",
                      [f"设 S_n=An^2+Bn（X=Ak^2，Y=Bk），则 X+Y={m1}，4X+2Y={m2}，解得 X={fs(F(m2 - 2 * m1, 2))}，Y={fs(F(4 * m1 - m2, 2))}。",
                       f"S_{{3k}}=9X+3Y=9×{fs(F(m2 - 2 * m1, 2))}+3×{fs(F(4 * m1 - m2, 2))}={s3}。"],
                      ["S_n 是过原点的二次函数（公差 d≠0 时）；待定后可用已知 S_k 复核。"],
                      "等差数列前 n 项和的二次函数模型。"),
                ]
                wrong = [3 * m2 - m1, 3 * m2, 3 * m1, 3 * (m2 - m1) + k, m2 + (m2 - m1) + (m1 + k), s3 + (m2 - m1)]
                yield single(stem, str(s3), [str(x) for x in wrong], methods, stars=4, seed=hseed("n2", k, a1, d))


@family("n3_seq_multi", "多选", "数列")
def n3_seq_multi():
    for a1 in range(-10, 13):
        for d in (-5, -4, -3, -2, -1, 1, 2, 3, 4, 5):
            rng = random.Random(hseed("n3", a1, d))
            k = rng.randint(3, 8)
            m = rng.randint(4, 10)
            ak = a1 + (k - 1) * d
            ak1 = a1 + k * d
            Sm = m * a1 + m * (m - 1) // 2 * d
            cond_min_k = (d > 0 and ak <= 0 <= ak1)
            cond_max_k = (d < 0 and ak >= 0 >= ak1)
            stem = f"已知等差数列 {{a_n}} 的首项 a_1={a1}，公差 d={d}，其前 n 项和为 S_n，则下列结论正确的是（ ）"
            pool = [
                (f"a_{k} = {ak}", True),
                (f"a_{k} = {ak + 1}", False),
                ("数列 {a_n} 是递增数列", d > 0),
                ("数列 {a_n} 是递减数列", d < 0),
                ("S_n 存在最小值", d > 0),
                ("S_n 存在最大值", d < 0),
                ("S_n 存在最小值", False) if d < 0 else ("S_n 存在最大值", False),
                (f"S_{m} = {Sm}", True),
                (f"S_{m} = {Sm + 1}", False),
                (f"当 n={k} 时 S_n 取得最小值", cond_min_k),
                (f"当 n={k} 时 S_n 取得最大值", cond_max_k),
                (f"当 n={k} 时 S_n 取得最小值", False) if not cond_min_k else (f"当 n={k} 时 S_n 取得最大值", False),
            ]
            # 去重：上面同一文本可能重复 True/False（如 S_n 存在最小值），去掉冲突的假项
            ded = {}
            for text, ok in pool:
                if text not in ded:
                    ded[text] = ok
            pool2 = [(t, ok) for t, ok in ded.items()]
            # 保证至少有 2 真 2 假
            if sum(1 for _, ok in pool2 if ok) < 2:
                pool2.append((f"S_1 = {a1}", True))
            methods = [
                M("基本量法", "由通项公式与求和公式逐项计算验证。",
                  [f"a_n={a1}+(n-1)×({d})，所以 a_{k}={ak}；S_n={a1}n+{d if d != 1 else ''}n(n-1)/2。",
                   f"d={d}{'>0' if d > 0 else '<0'}，数列{'递增' if d > 0 else '递减'}；S_n 是关于 n 的二次函数，开口{'向上' if d > 0 else '向下'}，故存在{'最小值' if d > 0 else '最大值'}。",
                   f"计算 S_{m}={Sm}；再按 a_n 的符号变化判断 S_n 的最值位置。"],
                  ["S_n 的二次函数不含常数项，其最值在正整数 n 中取得，要结合 a_n 的符号判断。"],
                  "等差数列通项与求和公式。"),
                M("邻项差/二次函数法", "利用 a_n 的符号确定 S_n 的增减，再利用 S_n 的二次函数开口判断最值。",
                  [f"S_n-S_{{n-1}}=a_n；a_n={a1}+(n-1)({d}) 随 n 单调{'递增' if d > 0 else '递减'}。",
                   f"S_n 的开口由 d 的符号决定：d={d}{'>0，开口向上，有最小值' if d > 0 else '<0，开口向下，有最大值'}。",
                   f"当 a_{k}={ak}，a_{k + 1}={ak1} 时，S_n 在 n={k} 附近的变化由二者符号决定（本题 a_{k}{'≤' if ak <= 0 else '>'}0，a_{k + 1}{'≥' if ak1 >= 0 else '<'}0）。"],
                  ["不要只看 S_n 的对称轴是否为整数，还要比较相邻两项的大小。"],
                  "等差数列前 n 项和最值判断。"),
                M("特值/排除法", "取 n=1,2,3,k,m 等具体值计算，结合单调性排除错误选项。",
                  [f"逐项算：a_1={a1}，a_2={a1 + d}，a_3={a1 + 2 * d}，a_{k}={ak}，S_{m}={Sm}。",
                   "由 d 的符号判断数列单调性与 S_n 的开口方向，再核对最值位置；与计算结果不符的选项排除。"],
                  ["特值只能验证有限项，存在性结论仍需公式或单调性支撑。"],
                  "选择题快速验证。"),
            ]
            raw = true_false_multi(stem, pool2, seed=hseed("n3m", a1, d), methods=methods, stars=4)
            if raw is not None:
                yield raw


@family("n4a_telescope_fill", "填空", "数列")
def n4a_telescope_fill():
    for kcoef in range(1, 6):
        for p in range(2, 6):
            for a in range(1, 10):
                ans = F(kcoef, a * (p + a))  # 用 n=1 占位，下面重算一般 S_n
                # 一般 n 的 S_n 公式是 kcoef·n/[a(pn+a)]；为了让答案与题干 n 对应，取具体 n=1..? 会重复
                # 改为问具体前 m 项和，题面唯一且答案数值确定
                for m in (5, 6, 7, 8, 9, 10, 11, 12):
                    Sm = F(kcoef * m, a * (p * m + a))
                    stem = (
                        f"已知数列 {{a_n}} 的通项公式为 a_n={kcoef}/[({p}n-{p}+{a})({p}n+{a})]，"
                        f"其前 n 项和为 S_n，则 S_{{{m}}}=______。"
                    )
                    methods = [
                        M("裂项相消法", "把通项拆成两个相邻分式之差，求和时中间项相消。",
                          [f"因为 {kcoef}/[({p}n-{p}+{a})({p}n+{a})]=({kcoef}/{p})·[1/({p}n-{p}+{a})-1/({p}n+{a})]。",
                           f"所以 S_n=({kcoef}/{p})·[1/{a}-1/({p}n+{a})]=({kcoef}/{p})·[{p}n/({a}({p}n+{a}))]={kcoef}n/[{a}({p}n+{a})]。",
                           f"取 n={m}：S_{{{m}}}={kcoef}×{m}/[{a}×({p}×{m}+{a})]={fs(Sm)}。"],
                          ["裂项系数是 k/p，不要漏乘；末项是 1/(pn+a) 而不是 1/(pn+a-p)。", "代入具体 n 时不要漏掉分母中的 a。"],
                          "分母为两个等差数列对应项乘积的分式数列。"),
                        M("归纳猜想验证法", "计算 S_1,S_2,S_3 猜想公式，再验证并代入 n。",
                          [f"S_1={kcoef}/[{a}×({p}+{a})]={fs(F(kcoef, a * (p + a)))}，S_2=S_1+{kcoef}/[({p + a})({2 * p + a})]={fs(F(2 * kcoef, a * (2 * p + a)))}。",
                           f"观察规律：S_n={kcoef}n/[{a}({p}n+{a})]；用裂项相消可验证对任意 n 成立。",
                           f"代入 n={m} 得 S_{{{m}}}={fs(Sm)}。"],
                          ["猜想必须验证；代入时注意 n 出现在分子与分母两处。"],
                          "可先猜后证的求和题。"),
                        M("待定系数部分分式法", "设通项为 A/(pn-p+a)-A/(pn+a)，比较系数求 A。",
                          [f"设 {kcoef}/[({p}n-{p}+{a})({p}n+{a})]=A[1/({p}n-{p}+{a})-1/({p}n+{a})]，通分得 A·{p}/分母={kcoef}/分母，所以 A={kcoef}/{p}。",
                           f"求和得 S_n=({kcoef}/{p})[1/{a}-1/({p}n+{a})]={kcoef}n/[{a}({p}n+{a})]；代入 n={m} 得 {fs(Sm)}。"],
                          ["待定系数时注意分母差是 p，不是 1；系数 A 含分子 k。"],
                          "部分分式分解。"),
                    ]
                    yield fill(stem, fs(Sm), methods, stars=3 if m <= 7 else 4)


@family("n4b_arithmetic_geometric_fill", "填空", "数列")
def n4b_arithmetic_geometric_fill():
    for q in (2, 3):
        for c in range(0, 7):
            for n in range(4, 12):
                S = sum((k + c) * q ** k for k in range(1, n + 1))
                stem = f"已知数列 {{a_n}} 的通项公式为 a_n=(n+{c})·{q}^n，则其前 {n} 项和 S_{{{n}}}=______。"
                methods = [
                    M("错位相减法", "写出 S_n 与 q S_n，错位相减后求和。",
                      [f"S_{{{n}}}=Σ(k+{c})·{q}^k（k=1..{n}）；{q}S_{{{n}}}=Σ(k+{c})·{q}^{{k+1}}。",
                       f"两式相减：({q}-1)S_{{{n}}}=({c + 1})·{q}+Σ_{{k=2}}^{{{n}}}{q}^k-({n}+{c})·{q}^{{{n}+1}}，中间用等比数列求和公式计算。",
                       f"两边除以 {q}-1 并代入 n={n}，得 S_{{{n}}}={S}。"],
                      ["错位相减时首项、末项和中间等比求和要分别写清，符号易错；最后除以 q-1。"],
                      "等差×等比型数列求和。"),
                    M("差分/构造法", "利用 (q-1)S_n = Σ a_k·q - Σ a_k 构造差分式求和。",
                      [f"({q}-1)S_{{{n}}}=Σ_{{k=1}}^{{{n}}}(k+{c})·{q}^{{k+1}}-Σ_{{k=1}}^{{{n}}}(k+{c})·{q}^k = Σ_{{k=1}}^{{{n}}}{q}^{{k+1}} - ({n}+{c})·{q}^{{{n}+1}} + ({c + 1})·{q}。",
                       f"中间 Σ q^{{k+1}} 是首项 {q * q}、公比 {q}、共 {n} 项的等比数列，求和后除以 {q - 1}，得 S_{{{n}}}={S}。"],
                      ["构造差分时注意首尾项与中间项的下标对齐；指数比 k 多 1。"],
                      "错位相减的简化写法。"),
                    M("待定系数公式法", "设 S_n=(An+B)q^{n+1}+C，由 S_0=0、S_1、S_2 定系数后用 a_n=S_n-S_{n-1} 验证。",
                      [f"设 S_n=(An+B)·{q}^{{n+1}}+C，代入 S_0=0、S_1、S_2 可确定 A、B、C（验证 S_n-S_{{n-1}}=(n+{c})·{q}^n）。",
                       f"代入 n={n} 计算得 S_{{{n}}}={S}。"],
                      ["待定系数后要用通项验证；注意 S_0=0 作为初始条件。"],
                      "等差乘等比求和公式结构。"),
                ]
                yield fill(stem, str(S), methods, stars=4)


@family("n4c_recurrence_fill", "填空", "数列")
def n4c_recurrence_fill():
    for p in (2, 3):
        for A in range(-4, 9):
            for r in range(-5, 6):
                c = A + r
                if c == 0 or r == 0:
                    # 保留少量退化情形也可以，但优先非退化保证方法有效
                    if r == 0 and c == 0:
                        continue
                q = r * (p - 1)
                if r == 0:
                    expr = (f"{c}·{p}^{{n-1}}" if c != 1 else f"{p}^{{n-1}}")
                elif c == 0:
                    expr = str(-r)
                else:
                    expr = f"{c}·{p}^{{n-1}}{_sgn(-r)}"
                stem = f"已知数列 {{a_n}} 满足 a_1={A}，a_{{n+1}}={p}a_n{_sgn(q)}（n∈N*），则 a_n=______。"
                methods = [
                        M("构造等比数列法", "设 a_{n+1}+λ=p(a_n+λ)，求出 λ 后构造等比数列。",
                          [f"令 a_{{n+1}}+λ={p}(a_n+λ)，展开得 a_{{n+1}}={p}a_n+({p}-1)λ，与 a_{{n+1}}={p}a_n{_sgn(q)} 比较得 λ={r}。",
                           f"所以 {{a_n+{r}}} 是首项 a_1+{r}={c}、公比 {p} 的等比数列，故 a_n+{r}={c}·{p}^{{n-1}}，a_n={expr}。"],
                          ["待定常数 λ=q/(p-1)，注意 p≠1；首项是 a1+λ 而不是 a1。"],
                          "一阶线性递推 a_{n+1}=pa_n+q（p≠1）。"),
                        M("迭代展开法", "逐次代入并利用等比数列求和公式求通项。",
                          [f"a_n={p}a_{{n-1}}+{q}={p}^2 a_{{n-2}}+{q}({p}+1)=…={p}^{{n-1}}a_1+{q}({p}^{{n-1}}-1)/({p}-1)。",
                           f"代入 a_1={A}：a_n={p}^{{n-1}}×({A})+{q}×({p}^{{n-1}}-1)/{p - 1}，化简得 a_n={expr}。"],
                          ["等比求和首项是 1，项数是 n-1；注意 q 的符号。"],
                          "迭代/累加法。"),
                        M("前几项归纳+数学归纳法", "算前 3 项找规律，猜想后可用归纳法证明。",
                          [f"a_1={A}，a_2={p}×({A}){_sgn(q)}={p * A + q}，a_3={p}×({p * A + q}){_sgn(q)}={p * (p * A + q) + q}。",
                           f"观察前几项与 {p}^n 的关系，猜想 a_n={expr}；若 a_k={c}·{p}^{{k-1}}{_sgn(-r)}，则 a_{{k+1}}={p}a_k{_sgn(q)}={expr.replace('n', 'k+1')}，归纳成立。"],
                          ["归纳证明时要从 a_k 推出 a_{k+1}，不能只验证前几项。"],
                          "递推数列猜通项。"),
                    ]
                yield fill(stem, expr, methods, stars=4)


@family("n5_recurrence_solve", "解答", "数列")
def n5_recurrence_solve():
    for p in (2, 3):
        for A in range(-4, 9):
            for r in range(-5, 6):
                if r == 0:
                    continue
                c = A + r
                if c == 0:
                    continue
                q = r * (p - 1)
                expr = f"{c}·{p}^{{n-1}}{_sgn(-r)}"
                Sn = f"({c})·({p}^n-1)/{p - 1}{_sgn(-r)}·n"
                stem = (
                    f"已知数列 {{a_n}} 满足 a_1={A}，a_{{n+1}}={p}a_n{_sgn(q)}（n∈N*）。\n"
                    f"(1) 求数列 {{a_n}} 的通项公式；\n"
                    f"(2) 求数列 {{a_n}} 的前 n 项和 S_n。"
                )
                ans = f"(1) a_n={expr}；(2) S_n={Sn}。"
                methods = [
                    M("构造等比数列法", "把递推式改写为 a_{n+1}+λ=p(a_n+λ)，构造等比数列求通项，再分组求和。",
                      [f"设 a_{{n+1}}+λ={p}(a_n+λ)，则 ({p}-1)λ={q}，λ={r}。",
                       f"所以 {{a_n+{r}}} 是首项 {c}、公比 {p} 的等比数列，a_n+{r}={c}·{p}^{{n-1}}，即 a_n={expr}。",
                       f"S_n=Σ[a_n]={c}(1+{p}+…+{p}^{{n-1}}){_sgn(-r)}n={Sn}。"],
                      ["待定 λ 的方程是 (p-1)λ=q；分组求和时常数项 -r 要乘 n。"],
                      "一阶线性递推。"),
                    M("迭代累加法", "反复代入递推式，把 a_n 表示为 a_1 与等比和的形式。",
                      [f"a_n={p}a_{{n-1}}+{q}={p}^2a_{{n-2}}+{q}({p}+1)=…={p}^{{n-1}}a_1+{q}·({p}^{{n-1}}-1)/({p}-1)。",
                       f"代入 a_1={A} 并化简：a_n={expr}；再对 {c}·{p}^{{n-1}} 与常数项分别求和得 S_n={Sn}。"],
                      ["迭代时项数为 n-1；q 为负时注意括号内符号。"],
                      "递推式展开。"),
                    M("归纳法+分组求和法", "先计算前几项猜出通项并用数学归纳法证明，再用等比求和公式。",
                      [f"a_1={A}，a_2={p * A + q}，a_3={p * (p * A + q) + q}，猜想 a_n={expr}。",
                       f"若 a_k={c}·{p}^{{k-1}}{_sgn(-r)}，则 a_{{k+1}}={p}a_k{_sgn(q)}={c}·{p}^k{_sgn(-r)}，归纳成立。",
                       f"求和：S_n={c}·({p}^n-1)/({p}-1){_sgn(-r)}·n={Sn}。"],
                      ["归纳证明要写清归纳假设与递推步骤。"],
                      "递推数列求通项与求和。"),
                ]
                yield solve(stem, ans, methods, stars=4)


@family("n6_biased_sum_solve", "解答", "数列")
def n6_biased_sum_solve():
    for q in (2, 3, 4):
        for c in range(1, 8):
            for d in range(0, 9):
                u = F(c, q - 1)
                v = F(d * (q - 1) + q * c, (q - 1) ** 2)
                # 最小整数 m 使 S_n < m 恒成立
                m_min = (v.numerator + v.denominator - 1) // v.denominator
                stem = (
                    f"已知数列 {{a_n}} 的通项公式为 a_n=({c}n+{d})/{q}^n（n∈N*），其前 n 项和为 S_n。\n"
                    f"(1) 求 S_n（用 n 的式子表示）；\n"
                    f"(2) 若不等式 S_n<m 对任意 n∈N* 恒成立，求整数 m 的最小值。"
                )
                ans = f"(1) S_n={fs(v)}-({fs(u)}n+{fs(v)})/{q}^n；(2) m 的最小值为 {m_min}。"
                methods = [
                    M("错位相减法", "写出 S_n 与 qS_n，错位相减求和。",
                      [f"S_n=Σ(k项) a_k；{q}S_n=Σ ({c}k+{d})/{q}^{{k-1}}。",
                       f"两式相减得 ({q}-1)S_n=({c}+{d})+Σ_{{k=2}}^n {c}/{q}^{{k-1}} - ({c}n+{d})/{q}^n。",
                       f"整理得 S_n={fs(v)}-({fs(u)}n+{fs(v)})/{q}^n。"],
                      ["错位相减时指数对齐；首项与末项不要漏掉。"],
                      "等差型/指数型数列求和。"),
                    M("待定系数/差分关系法", "由 a_n=S_n-S_{n-1} 反设 S_n=v-(un+v)/q^n，比较系数求 u,v。",
                      [f"设 S_n=v-(un+v)/{q}^n，则 a_n=S_n-S_{{n-1}}=[u({q}-1)n+(qv-qu-v)]/{q}^n。",
                       f"与 a_n=({c}n+{d})/{q}^n 比较：u({q}-1)={c} ⇒ u={fs(u)}；qv-qu-v={d} ⇒ v={fs(v)}。",
                       f"由 S_0=0 也满足上式，故 S_n={fs(v)}-({fs(u)}n+{fs(v)})/{q}^n。"],
                      ["待定系数后要用 S_1=a_1 或 S_0=0 校验常数。"],
                      "由通项反求和的待定系数法。"),
                    M("单调性+极限上界法", "利用 a_n>0 得 S_n 递增，再求上界 v 并取整数 m。",
                      [f"因为 c={c}>0，d={d}≥0，所以 a_n=({c}n+{d})/{q}^n>0，S_n 关于 n 单调递增。",
                       f"由 (1) S_n={fs(v)}-({fs(u)}n+{fs(v)})/{q}^n<{fs(v)}，且当 n→+∞ 时 ({fs(u)}n+{fs(v)})/{q}^n→0，S_n 可无限接近 {fs(v)}。",
                       f"因此 S_n<m 恒成立 ⇔ m≥{fs(v)}（或 m 为大于 {fs(v)} 的整数）；最小整数 m={m_min}。"],
                      ["若 v 不是整数，最小整数为 ceil(v)；若 v 是整数，m=v 已满足严格小于。"],
                      "数列单调性与恒成立整数参数。"),
                ]
                yield solve(stem, ans, methods, stars=5)