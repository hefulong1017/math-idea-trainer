# -*- coding: utf-8 -*-
"""10000 题生成器 · 复数 + 集合与逻辑。"""
from __future__ import annotations

import math
from fractions import Fraction

from .common import F, M, family, fill, fs, hseed, is_square, multi, shuffled, single, solve, true_false_multi


def _cplx(a: int, b: int) -> str:
    """a+bi 的规范文本（b 可正可负，a 可零）。"""
    if b == 0:
        return str(a)
    if a == 0:
        return f"{'-' if b < 0 else ''}{'' if abs(b) == 1 else abs(b)}i"
    bs = f"+{'' if b == 1 else b}i" if b > 0 else f"-{'' if b == -1 else abs(b)}i"
    return f"{a}{bs}"


def _fac(r: int) -> str:
    """x-r 的因式文本（r<0 写成 x+r）。"""
    return f"x-{r}" if r >= 0 else f"x+{-r}"


def _quad(a: int, b: int, c: int) -> str:
    """ax²+bx+c 的文本（a≠0）。"""
    out = f"{'-' if a < 0 else ''}{'' if abs(a) == 1 else abs(a)}x²"
    if b:
        out += f"{'+' if b > 0 else '-'}{'' if abs(b) == 1 else abs(b)}x"
    if c:
        out += f"{'+' if c > 0 else '-'}{abs(c)}"
    return out


def _set_str(s) -> str:
    arr = sorted(s)
    if not arr:
        return "∅"
    return "{" + ",".join(str(x) for x in arr) + "}"


# ============================================================ 复数


@family("c1_complex_ops_single", "单选", "复数")
def c1_complex_ops_single():
    count = 0
    idx = 0
    for c in range(1, 6):
        for d in range(-4, 5):
            for a in range(-5, 6):
                for b in range(-5, 6):
                    if a == 0 and b == 0:
                        continue
                    idx += 1
                    mode = idx % 3
                    znum = _cplx(a, b)
                    zden = _cplx(c, d)
                    if mode == 0:
                        imag = F(b * c - a * d, c * c + d * d)
                        real = F(a * c + b * d, c * c + d * d)
                        correct = fs(imag)
                        stem = f"已知复数 z=({znum})/({zden})，则 z 的虚部为（ ）"
                        wrong = [fs(imag + 1), fs(imag + 2), fs(imag - 1), fs(real), fs(-imag), fs(F(b * c + a * d, c * c + d * d))]
                        methods = [
                            M("分母实数化法", "分子分母同乘分母的共轭复数 c-di，整理成实部+虚部形式。",
                              [f"z=({znum})({_cplx(c, -d)})/({c * c + d * d})。",
                               f"分子实部={a * c + b * d}，虚部={b * c - a * d}；分母={c * c + d * d}。",
                               f"所以虚部为 {correct}。"],
                              ["虚部是不含 i 的实数系数，不是带 i 的项。", "分母实数化时乘的是 c-di，符号不要写错。"],
                              "复数的除法。"),
                            M("共轭/乘法公式法", "利用 (a+bi)/(c+di)=(ac+bd+(bc-ad)i)/(c²+d²) 直接套公式。",
                              [f"a={a}, b={b}, c={c}, d={d}；按公式虚部=(bc-ad)/(c²+d²)。",
                               f"代入得 ({b}×{c}-{a}×({d}))/{c * c + d * d}={correct}。"],
                              ["公式分子是 bc-ad，注意 b 与 a 的位置。"],
                              "复数除法公式。"),
                            M("特殊值/共轭检验法", "用共轭复数的性质或实部、虚部关系检验计算结果。",
                              [f"先算 z 的实部 {fs(real)}，虚部 {correct}；选项应只取虚部这一数值。",
                               "也可用 z+z̄=2Re(z)、z-z̄=2i·Im(z) 核对。"],
                              ["不要把虚部与 |z| 或共轭复数的虚部混淆。"],
                              "复数概念检验。"),
                        ]
                    elif mode == 1:
                        re = a * c - b * d
                        im = a * d + b * c
                        if re == 0 or im == 0:
                            continue
                        if re > 0 and im > 0:
                            correct = "第一象限"
                        elif re < 0 and im > 0:
                            correct = "第二象限"
                        elif re < 0 and im < 0:
                            correct = "第三象限"
                        else:
                            correct = "第四象限"
                        stem = f"在复平面内，复数 z=({znum})({zden}) 对应的点位于（ ）"
                        wrong = [q for q in ("第一象限", "第二象限", "第三象限", "第四象限") if q != correct]
                        methods = [
                            M("乘法展开法", "按多项式乘法展开 (a+bi)(c+di)，整理实部与虚部。",
                              [f"z=({znum})({zden})：实部 ac-bd={a}×{c}-{b}×({d})={re}。",
                               f"虚部 ad+bc={a}×{d}+{b}×{c}={im}。",
                               f"对应点为 ({re},{im})，位于{correct}。"],
                              ["i²=-1，所以实部是 ac-bd，不要写成 ac+bd。", "虚部是 ad+bc，对应纵坐标。"],
                              "复数乘法与复平面。"),
                            M("坐标/向量法", "把复数看成向量 (a,b)、(c,d)，乘积对应坐标 (ac-bd, ad+bc)。",
                              [f"两向量坐标相乘得 ({re},{im})；横坐标与纵坐标符号分别为 {'正' if re > 0 else '负'}、{'正' if im > 0 else '负'}。",
                               f"所以点位于{correct}。"],
                              ["复平面对应点横坐标是实部、纵坐标是虚部，不要颠倒。"],
                              "复数乘法的坐标表示。"),
                            M("特殊值/符号检验法", "只判断实部和虚部的正负号，即可确定象限。",
                              [f"计算 ac-bd={re}，ad+bc={im}；实部{'大于' if re > 0 else '小于'} 0，虚部{'大于' if im > 0 else '小于'} 0。",
                               f"确定对应点位于{correct}。"],
                              ["若实部或虚部为 0，点落在坐标轴上，不属于任何象限。"],
                              "符号判断。"),
                        ]
                    else:
                        conj_imag = F(a * d - b * c, c * c + d * d)
                        correct = fs(conj_imag)
                        stem = f"已知复数 z=({znum})/({zden})，则 z 的共轭复数 z̄ 的虚部为（ ）"
                        wrong = [
                            fs(conj_imag + 1), fs(conj_imag + 2), fs(conj_imag - 1),
                            fs(-conj_imag),
                            fs(F(a * c + b * d, c * c + d * d)),
                            fs(F(a * d + b * c, c * c + d * d)),
                            fs(F(b * c - a * d, c * c + d * d)),
                        ]
                        methods = [
                            M("先求 z 再取共轭法", "先对 z 分母实数化，求出 z 的实部和虚部，再写出共轭复数的虚部。",
                              [f"z=({znum})({_cplx(c, -d)})/{c * c + d * d}，其实部={fs(F(a * c + b * d, c * c + d * d))}，虚部={fs(F(b * c - a * d, c * c + d * d))}。",
                               f"z̄ 的虚部为 z 的虚部的相反数，即 {correct}。"],
                              ["共轭复数实部不变、虚部变号；问的是虚部而不是 z̄ 本身。"],
                              "共轭复数的定义。"),
                            M("公式法", "直接利用 z̄ 的虚部 = -(bc-ad)/(c²+d²) = (ad-bc)/(c²+d²)。",
                              [f"由复数除法公式，z 的虚部=(bc-ad)/(c²+d²)；取相反数得 (ad-bc)/(c²+d²)。",
                               f"代入数据得 {correct}。"],
                              ["注意区分“z 的虚部”与“z̄ 的虚部”，两者互为相反数。"],
                              "复数除法与共轭。"),
                            M("共轭性质检验法", "利用 z·z̄=|z|² 及共轭的运算性质核对符号。",
                              [f"先算 |z|²={fs(F(a * a + b * b, c * c + d * d))}，z+z̄ 为 2 倍实部。",
                               f"z 的虚部为 {fs(F(b * c - a * d, c * c + d * d))}，故 z̄ 的虚部为 {correct}。"],
                              ["共轭只改变虚部符号，不改变实部。"],
                              "共轭性质。"),
                        ]
                    yield single(stem, correct, wrong, methods, stars=4, seed=hseed("c1", a, b, c, d, mode))
                    count += 1
                    if count >= 260:
                        return


@family("c2_quadratic_complex_multi", "多选", "复数")
def c2_quadratic_complex_multi():
    count = 0
    for q in range(1, 31):
        for p in range(-10, 11):
            if p * p - 4 * q >= 0:
                continue
            pterm = "" if p == 0 else (f"+{p}z" if p > 0 else f"-{abs(p)}z")
            stem = f"已知关于 z 的方程 z²{pterm}+{q}=0，则下列结论正确的是（ ）"
            pool = [
                ("该方程在实数集内没有实数根", True),
                ("方程的两个复数根互为共轭复数", True),
                (f"z₁+z₂={-p}", True),
                (f"z₁z₂={q}", True),
                (f"|z₁|=√{q}", True),
                (f"z₁²+z₂²={p * p - 2 * q}", True),
                ("该方程有两个不相等的实数根", False),
                (f"z₁z₂={-q}", False),
                (f"z₁²+z₂²={p * p + 2 * q}", False),
                (f"|z₁|²={-q}", False),
            ]
            if p != 0:
                pool.append((f"z₁+z₂={p}", False))
                pool.append(("方程的两个根都是纯虚数", False))
            methods = [
                M("判别式法", "计算 Δ=p²-4q，由 Δ<0 判断根的类型，再由实系数方程根的性质判断共轭。",
                  [f"Δ={p}²-4×{q}={p * p - 4 * q}<0，方程无实数根，有一对共轭虚根。",
                   "因此“无实数根”“两根互为共轭复数”均正确；实数根、纯虚根等说法需具体验证。"],
                  ["Δ<0 只说明无实根；两根何时为纯虚数还要看一次项系数 p 是否为 0。"],
                  "判别式与共轭根。"),
                M("韦达定理/根与系数关系法", "由 z₁+z₂=-p、z₁z₂=q 及 |z₁|²=z₁z₂ 判断各等式。",
                  [f"由方程得 z₁+z₂=-({p})={-p}，z₁z₂={q}。",
                   f"因为两根共轭，|z₁|²=z₁z₂={q}；z₁²+z₂²=(z₁+z₂)²-2z₁z₂={p * p}-2×{q}={p * p - 2 * q}。",
                   "据此逐项判断选项中的等式是否成立。"],
                  ["韦达定理中一次项系数为 p，所以两根之和是 -p 不是 p；z₁z₂ 前不要加负号。"],
                  "韦达定理。"),
                M("特殊值/共轭复数检验法", "设 z₁=x+yi、z₂=x-yi，代入方程系数关系或取特殊值检验错误选项。",
                  [f"因 Δ={p * p - 4 * q}<0，可设两根为共轭复数 x±yi（y≠0），则 2x=-p，x²+y²={q}。",
                   "由 y≠0 可判断两根不是实数；再结合 p 是否为 0 判断是否为纯虚数。"],
                  ["共轭虚根要求虚部不为 0；“两根都是纯虚数”还需实部 x=0 即 p=0。"],
                  "共轭虚根检验。"),
            ]
            raw = true_false_multi(stem, pool, seed=hseed("c2", p, q), methods=methods, stars=4)
            if raw is not None:
                yield raw
                count += 1
                if count >= 110:
                    return


@family("c3_complex_modulus_fill", "填空", "复数")
def c3_complex_modulus_fill():
    count = 0
    idx = 0
    for a in range(1, 21):
        for b in range(1, 21):
            c = is_square(a * a + b * b)
            if not c or c > 25:
                continue
            for sign in (1, -1):
                z0 = _cplx(a, sign * b)
                for r in range(1, 11):
                    idx += 1
                    if idx % 2 == 0:
                        ans = str(c + r)
                        stem = (
                            f"已知复数 z 满足 |z-({z0})|≤{r}，则 |z| 的最大值为______。"
                        )
                        methods = [
                            M("几何意义法", "|z-z₀|≤r 表示复平面内以 z₀ 为圆心、r 为半径的圆及其内部。",
                              [f"z₀={z0}，|z₀|=√({a * a}+{b * b})={c}。",
                               f"|z| 表示点 z 到原点的距离，圆盘上到原点最远的点与 z₀、原点共线且方向相同，距离为 |z₀|+r={c}+{r}={ans}。"],
                              ["最大距离是 |z₀|+r；不要算成 |z₀| 或 2r。"],
                              "复数模的几何意义。"),
                            M("三角不等式法", "由 |z|≤|z₀|+|z-z₀|≤|z₀|+r，并验证等号可取到。",
                              [f"|z|=|(z-z₀)+z₀|≤|z-z₀|+|z₀|≤{r}+{c}={ans}。",
                               "当 z-z₀ 与 z₀ 同向且 |z-z₀|=r 时等号成立，故最大值就是该上界。"],
                              ["要说明等号能取到，否则只能得到上界而不是最大值。"],
                              "三角不等式。"),
                            M("参数方程/坐标法", "设 z=z₀+r(cosθ+i sinθ)，展开 |z|² 求最大值。",
                              [f"z={z0}，|z₀|={c}。设 z=z₀+{r}(cosθ+i sinθ)。",
                               f"|z|²=|z₀|²+r²+2r|z₀|cos(θ-φ)，当 cos(θ-φ)=1 时取最大值 ({c}+{r})²={int(ans) ** 2}，故最大值为 {ans}。"],
                              ["复数模的平方展开时交叉项是 2r|z₀|cos(θ-φ)，最大值在 cos=1 时取得。"],
                              "参数方程法。"),
                        ]
                    else:
                        ans = str(0 if r >= c else c - r)
                        stem = (
                            f"已知复数 z 满足 |z-({z0})|≤{r}，则 |z| 的最小值为______。"
                        )
                        methods = [
                            M("几何意义法", "|z-z₀|≤r 是圆盘，|z| 是点到原点的距离；最小值看圆盘是否包含原点。",
                              [f"z₀={z0}，|z₀|={c}，半径 r={r}。",
                               (f"因为 r={r}≥|z₀|={c}，圆盘包含原点，所以 |z| 的最小值为 0。" if r >= c else
                                f"因为 r={r}<|z₀|={c}，圆盘不含原点，最近点与 z₀、原点共线且位于 z₀ 与原点之间，距离为 |z₀|-r={c}-{r}={ans}。")],
                              ["若圆盘包含原点，最小值是 0，不能用 |z₀|-r 得到负数。"],
                              "复数模的几何意义。"),
                            M("三角不等式法", "由 |z₀|≤|z|+|z₀-z|≤|z|+r 得 |z|≥|z₀|-r，再与 0 比较。",
                              [f"|z₀|={c}，|z₀-z|≤{r}，所以 |z|≥{c}-{r}={c - r}。",
                               (f"但 |z|≥0，且圆盘包含原点，故最小值为 0。" if r >= c else
                                f"且等号可在 z 位于 O 与 z₀ 连线上、距原点 {ans} 处取到，故最小值为 {ans}。")],
                              ["模非负，所以下界 |z₀|-r 若为负要截断为 0。"],
                              "三角不等式。"),
                            M("坐标/参数法", "设 z=z₀+r(cosθ+i sinθ)，求 |z|² 的最小值。",
                              [f"|z|²={c * c}+{r * r}+2×{r}×{c}cos(θ-φ)。",
                               (f"当 r≥c 时 cos(θ-φ)=-1 可取得 |z|²=({r}-{c})²，同时圆盘含原点，最小值为 0。" if r >= c else
                                f"当 cos(θ-φ)=-1 时取最小值 ({c}-{r})²，故 |z| 最小值为 {ans}。")],
                              ["注意 |z|² 的最小值开方时取非负平方根。"],
                              "参数方程法。"),
                        ]
                    yield fill(stem, ans, methods, stars=4)
                    count += 1
                    if count >= 240:
                        return


# ============================================================ 集合与逻辑


@family("l1_set_subset_single", "单选", "集合与逻辑")
def l1_set_subset_single():
    count = 0
    for r1 in range(-8, 9):
        for r2 in range(r1 + 1, 11):
            poly = _quad(1, -(r1 + r2), r1 * r2)
            for mode in (0, 1):
                if mode == 0:
                    correct = f"m≤{r1}"
                    stem = (
                        f"已知集合 A={{x | {poly}<0}}，B={{x | x≥m}}。"
                        f"若 x∈A 是 x∈B 的充分不必要条件，则实数 m 的取值范围是（ ）"
                    )
                    wrong = [f"m<{r1}", f"m≥{r1}", f"m≤{r2}", f"m≥{r2}"]
                    methods = [
                        M("因式分解求集合法", "先解一元二次不等式得到 A，再根据充分不必要条件判断包含关系。",
                          [f"{poly}=({_fac(r1)})({_fac(r2)})<0，所以 A=({r1},{r2})。",
                           "x∈A 是 x∈B 的充分不必要条件，等价于 A⊊B（A 是 B 的真子集）。",
                           f"B=[m,+∞)，要求 A⊂B，故 m≤{r1}；当 m={r1} 时 r1∈B 但 r1∉A，仍为真子集。"],
                          ["充分不必要对应真包含 A⊊B；端点处 m=r1 时 A 仍在 B 内且不相等，可以取等号。"],
                          "充分必要条件与集合包含。"),
                        M("数轴法", "在数轴上画出开区间 A 和射线 B，观察 A 必须完全落在 B 内。",
                          [f"A=({r1},{r2}) 是以 {r1}、{r2} 为端点的开区间，B 是从 m 向右的射线（含端点 m）。",
                           f"要让 A 中每个 x 都满足 x≥m，射线起点 m 必须在 {r1} 的左侧或与 {r1} 重合，即 m≤{r1}。",
                           "若 m>r1，取 x∈(r1,min(m,r2)) 可得 x∈A 但 x∉B，不满足充分性。"],
                          ["区间端点是否包含要分清：A 在 r1 处取不到，但靠近 r1 的点都在 A 中，所以 m 不能大于 r1。"],
                          "数轴与区间包含。"),
                        M("端点检验/补集思想", "先保证充分性 A⊆B，再排除 A=B 的可能，最后检验端点。",
                          [f"由 A⊆B 得 m≤{r1}；若 m<r1，B 多出 (-∞,r1] 等元素，A≠B；若 m={r1}，B 含 {r1} 而 A 不含，仍 A≠B。",
                           f"所以充分不必要条件下 m 的范围为 m≤{r1}，必要性不成立。"],
                          ["若区间 A 是开区间而 B 是闭射线，端点相等时两集合也不相等。"],
                          "端点检验法。"),
                    ]
                else:
                    correct = f"m≥{r2}"
                    stem = (
                        f"已知集合 A={{x | {poly}<0}}，B={{x | x≤m}}。"
                        f"若 x∈A 是 x∈B 的充分不必要条件，则实数 m 的取值范围是（ ）"
                    )
                    wrong = [f"m>{r2}", f"m≤{r2}", f"m≥{r1}", f"m≤{r1}"]
                    methods = [
                        M("因式分解求集合法", "先求 A=(r1,r2)，再由充分不必要条件转化为真包含关系。",
                          [f"{poly}<0 的解集为 A=({r1},{r2})。",
                           "x∈A 是 x∈B 的充分不必要条件 ⇔ A⊊B。",
                           f"B=(-∞,m]，要求区间右端点 r2≤m，即 m≥{r2}；m={r2} 时 A 仍不含端点 {r2}，A≠B。"],
                          ["B 是向左的射线，要覆盖 A 必须 m 不小于 r2；等号可取。"],
                          "充分必要条件与集合包含。"),
                        M("数轴法", "画数轴直观看出 B 的右端点 m 必须在 A 的右端点 r2 右侧或重合。",
                          [f"A=({r1},{r2})，B=(-∞,m]。",
                           f"若 m≥{r2}，则 A 中任意 x 都满足 x≤m；若 m<{r2}，取 x∈(max(m,r1),r2) 属于 A 但不属于 B。",
                           f"因此 m≥{r2}，且当 m={r2} 时 r2∈B 不属于 A，真包含成立。"],
                          ["充分性要求 B 完全盖住 A；端点 m=r2 时 A 的开端让它仍是真子集。"],
                          "数轴包含。"),
                        M("端点检验法", "分别验证 m=r2 与 m<r2 的情形，确定范围的端点与不等号。",
                          [f"当 m={r2} 时，A=({r1},{r2})⊂B=(-∞,{r2}]，且 {r2}∈B\\A，满足充分不必要。",
                           f"当 m<{r2} 时取 x=(max(m,r1)+r2)/2（在 A 内但大于 m），不满足充分性。",
                           f"故 m 的取值范围是 m≥{r2}。"],
                          ["端点检验要注意开闭区间差异，不能漏掉等号。"],
                          "端点检验。"),
                    ]
                yield single(stem, correct, wrong, methods, stars=4, seed=hseed("l1", r1, r2, mode))
                count += 1
                if count >= 160:
                    return


@family("l2_set_multi", "多选", "集合与逻辑")
def l2_set_multi():
    count = 0
    for n in range(6, 9):
        U = set(range(1, n + 1))
        for a in range(2, n):
            for b in range(2, n):
                A = set(range(1, a + 1))
                B = set(range(b, n + 1))
                inter = A & B
                union = A | B
                compA = U - A
                stem = (
                    f"设全集 U={{1,2,…,{n}}}，集合 A={_set_str(A)}，B={_set_str(B)}，则下列结论正确的是（ ）"
                )
                pool = [
                    (f"A∩B={_set_str(inter)}", True),
                    (f"A∪B={_set_str(union)}", True),
                    (f"∁_U A={_set_str(compA)}", True),
                    (f"集合 B 的子集个数为 {2 ** len(B)}", True),
                    (f"集合 A∩B 的真子集个数为 {2 ** len(inter) - 1}", True),
                    ("A∩B=∅", len(inter) == 0),
                    (f"A∩B={_set_str({1})}", inter == {1}),
                    (f"A∪B={{1}}", union == {1}),
                    ("A⊆B", A <= B),
                    ("x∈A 是 x∈B 的充分条件", A <= B),
                ]
                # 保证至少有 2 条真、2 条假（冗余写入确保不同题干下池子稳定）
                if len([1 for _, ok in pool if ok]) < 2:
                    continue
                if len([1 for _, ok in pool if not ok]) < 2:
                    continue
                methods = [
                    M("列举元素法", "把 A、B 中的元素逐一列出，再求交集、并集与补集。",
                      [f"U={_set_str(U)}，A={_set_str(A)}，B={_set_str(B)}。",
                       f"公共元素为 {_set_str(inter)}，合并元素为 {_set_str(union)}，U 中不属于 A 的元素为 {_set_str(compA)}。",
                       "对照各选项判断。"],
                      ["求补集是在全集 U 中剔除 A 的元素；交集只取公共元素。"],
                      "集合运算。"),
                    M("集合运算/子集计数法", "用交集、并集、补集定义运算，并记住含 k 个元素的集合子集数为 2^k。",
                      [f"|B|={len(B)}，所以 B 的子集个数为 2^{len(B)}={2 ** len(B)}；|A∩B|={len(inter)}，真子集个数为 2^{len(inter)}-1={2 ** len(inter) - 1}。",
                       f"再验证 A⊆B 是否成立：A={_set_str(A)}，B={_set_str(B)}，{'成立' if A <= B else '不成立'}。"],
                      ["真子集个数要在子集数基础上减 1（去掉集合本身）；空集的真子集个数为 0。"],
                      "子集个数与包含关系。"),
                    M("反例/充分条件检验法", "对包含关系与空集类结论举反例，对计数类结论用公式核算。",
                      [f"A={_set_str(A)}，B={_set_str(B)}；A∩B={_set_str(inter)}。",
                       "若交集非空则“交集为空”错误；若 A 中存在不属于 B 的元素，则 A⊆B 及充分条件均不成立。"],
                      ["充分条件 x∈A⇒x∈B 等价于 A⊆B，不要与必要条件混淆。"],
                      "反例与充分条件。"),
                ]
                raw = true_false_multi(stem, pool, seed=hseed("l2", n, a, b), methods=methods, stars=4)
                if raw is not None:
                    yield raw
                    count += 1
                    if count >= 60:
                        return


@family("l3_set_count_fill", "填空", "集合与逻辑")
def l3_set_count_fill():
    count = 0
    for r1 in range(-7, 7):
        for r2 in range(r1 + 1, 10):
            poly = _quad(1, -(r1 + r2), r1 * r2)
            k = r2 - r1 + 1
            total = (r1 + r2) * k // 2
            subsets = 2 ** k - 1
            for mode in (0, 1, 2):
                if mode == 0:
                    ans = str(k)
                    stem = f"已知集合 A={{x∈Z | {poly}≤0}}，则 A 中元素的个数为______。"
                    methods = [
                        M("解二次不等式法", "先因式分解求出 x 的范围，再数其中的整数个数。",
                          [f"{poly}=(x-({r1}))(x-({r2}))≤0，解得 {r1}≤x≤{r2}。",
                           f"A={{x∈Z | {r1}≤x≤{r2}}}，共有 {r2}-({r1})+1={k} 个整数。"],
                          ["注意是闭区间且 x 为整数，端点都要计入。"],
                          "一元二次不等式与整数计数。"),
                        M("整数枚举法", "把范围内的整数逐一列出，避免端点漏算。",
                          [f"满足条件的整数依次为 {r1}, {r1 + 1}, …, {r2}。",
                           f"从 {r1} 到 {r2} 的整数个数为 |{r2}-({r1})|+1={k}。"],
                          ["连续整数个数是“末-首+1”，不要漏加 1。"],
                          "枚举计数。"),
                        M("因式分解/端点检验法", "确认二次项系数为正且不等号为 ≤，解集为两根之间（含端点）。",
                          [f"二次项系数为 1>0，对应方程两根为 {r1} 与 {r2}，所以 ≤0 的解集为 [{r1},{r2}]。",
                           f"其中整数个数为 {k}。"],
                          ["若不等号为 < 则不含端点，计数会少 2，要注意符号。"],
                          "端点检验。"),
                    ]
                elif mode == 1:
                    ans = str(total)
                    stem = f"已知集合 A={{x∈Z | {poly}≤0}}，则 A 中所有元素之和为______。"
                    methods = [
                        M("解集+等差数列求和法", "求出整数范围后，用等差数列求和公式计算。",
                          [f"{poly}≤0 的解为 {r1}≤x≤{r2}，A 中整数构成首项 {r1}、末项 {r2}、项数 {k} 的等差数列。",
                           f"元素和=({r1}+{r2})×{k}/2={total}。"],
                          ["项数是 k=r2-r1+1；求和时注意负数项的符号。"],
                          "等差数列求和。"),
                        M("首尾配对法", "把首尾配对为和为 r1+r2 的若干对，再求总和。",
                          [f"首尾配对：{r1}+{r2}={r1 + r2}，共有 {k} 项。",
                           f"总和={k}×({r1 + r2})/2={total}。"],
                          ["若项数为奇数，中间项单独计算也满足同一公式。"],
                          "首尾配对。"),
                        M("直接枚举/检验法", "列出集合 A 的元素再相加，或用平均数为 (r1+r2)/2 检验。",
                          [f"A={{{', '.join(str(x) for x in range(r1, r2 + 1))}}}。",
                           f"这些数的平均数为 ({r1}+{r2})/2，个数为 {k}，总和={total}。"],
                          ["检验时元素个数与总和应同时符合公式。"],
                          "枚举检验。"),
                    ]
                else:
                    ans = str(subsets)
                    stem = f"已知集合 A={{x∈Z | {poly}≤0}}，则 A 的非空子集个数为______。"
                    methods = [
                        M("子集个数公式法", "先求集合元素个数 k，再用非空子集数 2^k-1。",
                          [f"{poly}≤0 得 A={{x∈Z | {r1}≤x≤{r2}}}，元素个数 k={k}。",
                           f"子集总数为 2^{k}={2 ** k}，去掉空集，非空子集个数为 {2 ** k}-1={subsets}。"],
                          ["非空子集要减 1（空集）；非空真子集还要再减 1（集合本身）。"],
                          "子集个数公式。"),
                        M("组合计数/分类相加法", "按子集元素个数分类求和 C(k,1)+…+C(k,k)，结果等于 2^k-1。",
                          [f"k={k}，非空子集数为 Σ_{{j=1}}^{k} C({k},j)=2^{k}-1={subsets}。"],
                          ["二项式系数和公式中包括 C(k,0)=1，减去它才是非空子集。"],
                          "组合计数。"),
                        M("递推/检验法", "每个元素有“选或不选”两种状态，共 2^k 个子集。",
                          [f"A 有 {k} 个元素，构造子集时每个元素都有选与不选 2 种选择，故共有 2^{k}={2 ** k} 个子集。",
                           f"其中空集 1 个，非空子集为 {subsets} 个。"],
                          ["不要漏掉“空集”或把“非空子集”与“真子集”混淆。"],
                          "乘法原理。"),
                    ]
                yield fill(stem, ans, methods, stars=4)
                count += 1
                if count >= 210:
                    return


@family("l4_sufficient_condition_solve", "解答", "集合与逻辑")
def l4_sufficient_condition_solve():
    count = 0
    for b in range(-8, 9):
        for c in range(b + 2, 13):
            A_poly = f"x²-(2a+1)x+a(a+1)"
            B_poly = _quad(1, -(b + c), b * c)
            stem = (
                f"已知集合 A={{x | {A_poly}<0}}，B={{x | {B_poly}<0}}。"
                f"若“x∈A”是“x∈B”的充分不必要条件，求实数 a 的取值范围。"
            )
            ans = f"{b}≤a≤{c - 1}"
            methods = [
                M("因式分解求集合法", "先分别解两个一元二次不等式，得到 A 与 B 的区间形式。",
                  [f"A：x²-(2a+1)x+a(a+1)=(x-a)(x-a-1)<0，所以 A=(a,a+1)。",
                   f"B：{B_poly}<0，即 ({_fac(b)})({_fac(c)})<0，所以 B=({b},{c})。"],
                  ["A 的两根是 a 和 a+1，不要写反；B 的两根为 b、c 且 b<c，解集在两根之间。"],
                  "一元二次不等式的解法。"),
                M("数轴/区间包含法", "充分不必要条件转化为 A⊊B，用区间端点列不等式组。",
                  [f"A=(a,a+1)，B=({b},{c})，且 A⊊B。",
                   f"因为 c-b={c - b}>1，A 的长度为 1、B 的长度大于 1，两区间不可能相等；只需 A⊆B。",
                   f"A⊆B 要求左端点 {b}≤a 且右端点 a+1≤{c}，即 {b}≤a≤{c - 1}。"],
                  ["开区间 (a,a+1) 包含于 (b,c) 的条件是 b≤a 且 a+1≤c，端点可以相等。", "要说明真子集：B 长度更大，故包含关系自动为真包含。"],
                  "集合包含与数轴。"),
                M("充分必要/端点检验法", "验证端点与区间内外情形，确保充分性成立且必要性不成立。",
                  [f"当 {b}≤a≤{c - 1} 时，A=(a,a+1)⊆({b},{c})，且因 c-b={c - b}>1，B 中还含有 A 以外的元素，所以 A 是 B 的真子集，x∈A 是 x∈B 的充分不必要条件。",
                   f"若 a<{b}，取 x∈(a,min(a+1,{b})) 属于 A 但不属于 B，充分性不成立；若 a>{c - 1}，则 a+1>{c}，取 x∈(max(a,{b}),{c}) 在 A 中但不在 B 中。",
                   f"因此 a 的取值范围为 {b}≤a≤{c - 1}。"],
                  ["必要性和充分性要分别对应“B⊆A”与“A⊆B”，不要颠倒；本题只要求充分不必要，即 A⊊B。"],
                  "充分必要条件与端点检验。"),
            ]
            yield solve(stem, ans, methods, stars=4)
            count += 1
            if count >= 150:
                return
