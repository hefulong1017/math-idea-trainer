# -*- coding: utf-8 -*-
"""10000 题生成器 · 三角函数与解三角形 + 平面向量。"""
from __future__ import annotations

import math
from fractions import Fraction

from .common import F, M, family, fill, fs, hseed, is_square, multi, pi_frac, shuffled, single, solve, true_false_multi


def _abs_str(x) -> str:
    return str(x)


def _lam_comp(a: int, b: int) -> str:
    """a + b·λ 的规范文本。"""
    if b == 0:
        return str(a)
    bt = "λ" if b == 1 else ("-λ" if b == -1 else f"{b}λ")
    if a == 0:
        return bt
    return f"{a}{'+' if b > 0 else ''}{bt}"




# ============================================================ 三角与解三角形


def _pyth_triples(max_m: int = 9):
    out = set()
    for m in range(2, max_m + 1):
        for n in range(1, m):
            if (m - n) % 2 == 0 or math.gcd(m, n) != 1:
                continue
            x, y, z = 2 * m * n, m * m - n * n, m * m + n * n
            if z <= 100:
                out.add((x, y, z))
                out.add((y, x, z))
    return sorted(out)


@family("t1_trig_identity_single", "单选", "三角与解三角形")
def t1_trig_identity_single():
    quads = [("第一象限", 1, 1), ("第二象限", -1, 1), ("第三象限", -1, -1), ("第四象限", 1, -1)]
    modes = ["sin2", "cos2", "tan2", "tan_add"]
    count = 0
    for s_num, c_num, hyp in _pyth_triples():
        for qname, c_sign, s_sign in quads:
            for mode in modes:
                sinv = F(s_sign * s_num, hyp)
                cosv = F(c_sign * c_num, hyp)
                tanv = sinv / cosv
                if mode == "sin2":
                    correct = 2 * sinv * cosv
                    ask = "sin 2α"
                    wrong = [-correct, 2 * sinv, cosv * cosv - sinv * sinv, correct / 2, -2 * sinv * cosv / 2]
                elif mode == "cos2":
                    correct = cosv * cosv - sinv * sinv
                    ask = "cos 2α"
                    wrong = [-correct, 2 * sinv * cosv, 1 - 2 * sinv * sinv * 2, 2 * cosv * cosv - 1 + F(1, 1), -correct + 1]
                elif mode == "tan2":
                    correct = 2 * tanv / (1 - tanv * tanv)
                    ask = "tan 2α"
                    wrong = [-correct, 2 * tanv, tanv * tanv, (1 - tanv * tanv) / (2 * tanv), correct + 1]
                else:
                    correct = (tanv + 1) / (1 - tanv)
                    ask = "tan(α+π/4)"
                    wrong = [(tanv - 1) / (1 + tanv), -correct, 1 / correct if correct else F(2), tanv + 1, correct - 1]
                cstr = str(cosv.numerator) + ("/" + str(cosv.denominator) if cosv.denominator != 1 else "")
                stem = f"已知 α 是{qname}角，cos α={cstr}，则 {ask}=（ ）"
                correct_s = fs(correct)
                wrong_s = [fs(w) for w in wrong]
                methods = [
                    M("同角关系+二倍角/和角公式法", "由象限确定 sinα 的符号，再用二倍角或和角公式计算。",
                      [f"由 cos α={cstr}、α 在{qname}，得 sin α={fs(sinv)}（符号由象限确定）。",
                       (f"sin 2α=2sinαcosα=2×({fs(sinv)})×({fs(cosv)})={correct_s}。" if mode == "sin2" else
                        f"cos 2α=cos²α-sin²α=({fs(cosv)})²-({fs(sinv)})²={correct_s}。" if mode == "cos2" else
                        f"tan α=sinα/cosα={fs(tanv)}，tan 2α=2tanα/(1-tan²α)={correct_s}。" if mode == "tan2" else
                        f"tan α={fs(tanv)}，tan(α+π/4)=(tanα+1)/(1-tanα)={correct_s}。")],
                      ["由象限定符号时不要想当然；分母为 0 的情形要排除（本题各值均不为 0）。"],
                      "已知一个三角函数值求二倍角/和角三角函数值。"),
                    M("商数关系/万能公式法", "先求 tanα，再用只含 tan 的公式，减少符号判断。",
                      [f"tan α=sinα/cosα={fs(sinv)}÷({fs(cosv)})={fs(tanv)}。",
                       ("sin 2α=2tanα/(1+tan²α)" if mode == "sin2" else "cos 2α=(1-tan²α)/(1+tan²α)" if mode == "cos2" else "tan 2α=2tanα/(1-tan²α)" if mode == "tan2" else "tan(α+π/4)=(tanα+1)/(1-tanα)") + f"={correct_s}。"],
                      ["使用 tan 的倍角公式时需 |tanα|≠1；注意 α 所在象限对 tan 符号的影响。"],
                      "商数关系与万能公式。"),
                    M("构造直角三角形+符号检验法", "画出参考直角三角形，利用边长比与象限符号检验结果。",
                      [f"参考直角三角形三边为 {abs(s_num)}、{abs(c_num)}、{hyp}，结合{qname}得 sinα={fs(sinv)}、cosα={fs(cosv)}。",
                       f"分别估计 sinα、cosα 的大小与符号，代入 {ask} 的公式估算大小与符号，与 {correct_s} 比较，排除符号或数量级不符的选项。"],
                      ["参考三角形只给绝对值，符号必须由象限决定；选项排除时至少检验符号与绝对值范围。"],
                      "选择题快速检验。"),
                ]
                yield single(stem, correct_s, wrong_s, methods, stars=4, seed=hseed("t1", s_num, c_num, hyp, qname, mode))
                count += 1
                if count >= 520:
                    return


@family("t2_trig_mono_single", "单选", "三角与解三角形")
def t2_trig_mono_single():
    count = 0
    for omega in (2, 3, 4, 5):
        for s0 in (0, 1, 2):
            for k in range(-6, 13):
                theta_units = omega * s0 + k
                r = theta_units % 12
                if r in (3, 9):
                    continue
                if r in (10, 11, 0, 1, 2):
                    delta = (3 - r) % 12
                    direction = "递增"
                else:
                    delta = (9 - r) % 12
                    direction = "递减"
                if delta == 0 or delta >= 12:
                    continue
                s_str = pi_frac(F(s0, 6))
                phi_str = pi_frac(F(k, 6))
                w_str = "" if omega == 1 else str(omega)
                fun = f"f(x)=2sin({w_str}x{('+' if k >= 0 else '-')}{pi_frac(F(abs(k), 6))})" if k != 0 else f"f(x)=2sin({w_str}x)"
                stem = (
                    f"已知函数 {fun}（ω>0，本题 ω={omega}，φ={phi_str}），若 f(x) 在区间 [{s_str}, {s_str}+t]（t>0）上单调{direction}，"
                    f"则 t 的最大值为（ ）"
                )
                # 简化题干（不啰嗦）
                stem = (
                    f"已知函数 f(x)=2sin({w_str}x{('+' if k >= 0 else '-')}{pi_frac(F(abs(k), 6))})"
                    + (f"，若 f(x) 在区间 [{s_str}, {s_str}+t]（t>0）上单调{direction}，则 t 的最大值为（ ）" if s0 else
                       f"，若 f(x) 在区间 [0, t]（t>0）上单调{direction}，则 t 的最大值为（ ）")
                ) if k != 0 else (
                    f"已知函数 f(x)=2sin({w_str}x)"
                    + (f"，若 f(x) 在区间 [{s_str}, {s_str}+t]（t>0）上单调{direction}，则 t 的最大值为（ ）" if s0 else
                       f"，若 f(x) 在区间 [0, t]（t>0）上单调{direction}，则 t 的最大值为（ ）")
                )
                # 实际上 k==0 时 theta 由 omega*s0 决定，上面 direction 已按 theta 计算；为严谨仍写上 ω,φ 数值
                correct = pi_frac(F(delta, 6 * omega))
                wrong_pool = [
                    pi_frac(F(delta + 1, 6 * omega)),
                    pi_frac(F(max(1, delta - 1), 6 * omega)),
                    pi_frac(F(12 - delta, 6 * omega)),
                    pi_frac(F(1, omega)),
                    pi_frac(F(1, 2 * omega)),
                    pi_frac(F(delta, 3 * omega)),
                    pi_frac(F(delta, 12 * omega)),
                ]
                theta0 = pi_frac(F(theta_units, 6))
                boundary = "π/2" if direction == "递增" else "3π/2"
                delta_phase = pi_frac(F(delta, 6))
                methods = [
                    M("整体代换相位区间法", "令 θ=ωx+φ，把 x 的单调区间转化为 θ 落在正弦单调区间内。",
                      [f"令 θ={omega}x+φ，则 x∈[{'π/6·' + str(s0) if s0 else '0'}, {'π/6·' + str(s0) if s0 else '0'}+t] 时 θ 从 θ0={theta0} 增加到 θ0+{omega}t。",
                       f"y=sinθ 的单调{direction}区间端点为 {boundary}（周期 2π）；起点 θ0 位于{'增' if direction == '递增' else '减'}区间内部，到右侧端点相位差为 Δθ={delta_phase}。",
                       f"令 {omega}t≤Δθ={delta_phase} 得 t≤{correct}；当 t={correct} 时 θ 恰到达端点，仍保持单调，故最大值为 {correct}。"],
                      ["要先判断起点相位落在增区间还是减区间；边界相位差不要跨周期取错。", "t 的上界由 ωt 不超过相位差决定，最后要除以 ω。"],
                      "正弦型函数在给定起点区间上的单调长度。"),
                    M("导数符号法", "求导 f'(x)=2ωcos(ωx+φ)，由 cos 的符号保持区间求 t 的上界。",
                      [f"f'(x)=2×{omega}cos({omega}x+φ)。在区间起点处相位 θ0={theta0}，cosθ0 的符号与所需单调性一致（{direction}）。",
                       f"单调{direction}要求 cosθ 在区间内部保持同号或为 0；θ 从 θ0 增至 {boundary} 时首次变号，相位增量 Δθ={delta_phase}。",
                       f"由 {omega}t≤{delta_phase} 得 t≤{correct}，故最大值为 {correct}。"],
                      ["端点处导数为 0 不影响闭区间单调；超过边界后 cos 变号，单调性被破坏。"],
                      "导数判断单调区间。"),
                    M("五点法/图象法", "画出正弦曲线一个周期，从起点相位向右量到相邻峰值或谷值。",
                      [f"y=2sinθ 的一个周期为 2π；在 θ=π/2 取最大值 2，在 θ=3π/2 取最小值 -2。",
                       f"起点相位为 θ0={theta0}，{direction}方向上最近的关键相位（{'峰' if direction == '递增' else '谷'}值点）相位差为 {delta_phase}。",
                       f"对应横坐标长度 t=Δθ/ω={delta_phase}÷{omega}={correct}，对照选项选 {correct}。"],
                      ["关键相位不要选成平衡点；横坐标长度=相位差/ω。"],
                      "图象法求单调区间长度。"),
                ]
                yield single(stem, correct, wrong_pool, methods, stars=4, seed=hseed("t2", omega, s0, k))
                count += 1
                if count >= 400:
                    return


def _sin_mul_str(A: int, k: int) -> str:
    r = k % 12
    if r in (0, 6):
        return "0"
    sign = 1 if r < 6 else -1
    if r == 3:
        return str(sign * A)
    if r == 9:
        return str(sign * A)
    if r in (1, 5, 7, 11):
        v = sign * A
        return fs(F(v, 2))
    # √3/2
    v = sign * A
    f = F(v, 2)
    n, d = f.numerator, f.denominator
    s = ("-" if n < 0 else "") + ("" if abs(n) == 1 else str(abs(n))) + "√3"
    if d != 1:
        s += f"/{d}"
    return s


def _sin_mul_val(A: int, k: int) -> float:
    return A * math.sin(k * math.pi / 6)


@family("t3_trig_props_multi", "多选", "三角与解三角形")
def t3_trig_props_multi():
    count = 0
    for omega in (1, 2, 3, 4, 5, 6):
        for k in range(12):
            for A in (1, 2, 3):
                phi_str = pi_frac(F(k, 6))
                w_str = "" if omega == 1 else str(omega)
                fun = f"f(x)={A}sin({w_str}x{('+' if k >= 0 else '-')}{phi_str})" if k != 0 else f"f(x)={A}sin({w_str}x)"
                stem = f"已知函数 {fun}，则下列结论正确的是（ ）"
                T = pi_frac(F(2, omega))
                T_wrong = pi_frac(F(4, omega)) if omega > 1 else "4π"
                x_axis = pi_frac(F(15 - k, 6 * omega))
                x_axis_bad = pi_frac(F(15 - k + 3, 6 * omega))  # 相位加 π/2 → 平衡点
                x_center = pi_frac(F(6 - k, 6 * omega))
                x_center_bad = pi_frac(F(6 - k + 3, 6 * omega))
                f0 = _sin_mul_str(A, k)
                f0_bad = _sin_mul_str(A, (k + 1) % 12)
                if f0_bad == f0:
                    f0_bad = _sin_mul_str(A, (k + 2) % 12)
                if f0_bad == f0:
                    f0_bad = str(A)
                pool = [
                    (f"函数 f(x) 的最小正周期为 {T}", True),
                    (f"函数 f(x) 的最小正周期为 {T_wrong}", False),
                    (f"函数 f(x) 的最大值为 {A}", True),
                    (f"函数 f(x) 的最大值为 {A + 1}", False),
                    (f"函数 f(x) 的图象关于直线 x={x_axis} 对称", True),
                    (f"函数 f(x) 的图象关于直线 x={x_axis_bad} 对称", False),
                    (f"函数 f(x) 的图象关于点 ({x_center},0) 对称", True),
                    (f"函数 f(x) 的图象关于点 ({x_center_bad},0) 对称", False),
                    (f"f(0)={f0}", True),
                    (f"f(0)={f0_bad}", False),
                ]
                methods = [
                    M("整体相位法", "由周期公式、对称轴/对称中心相位条件与函数值逐项判断。",
                      [f"ω={omega}，最小正周期 T=2π/ω={T}；最大值为 A={A}。",
                       f"对称轴：令 ωx+φ=π/2+kπ，解得 x={(F(15 - k, 6 * omega))}π 是其中一条对称轴；令 ωx+φ=kπ 得对称中心 x={F(6 - k, 6 * omega)}π；代入验证选项。",
                       f"f(0)={A}sin({phi_str})={f0}（若 φ=0 则 f(0)=0）。逐项判断得正确选项。"],
                      ["对称轴对应 sin 取最值（相位 π/2+kπ），对称中心对应 sin=0（相位 kπ）；不要混淆。"],
                      "正弦型函数的周期、最值、对称性。"),
                    M("五点法/图象平移法", "把 f(x) 看成 y=A sin(ωx) 左右平移 |φ|/ω 得到，用五点法读出对称轴与中心。",
                      [f"令 θ=ωx+φ，五点为 θ=0,π/2,π,3π/2,2π；对应 x 值可读出对称轴/对称中心。",
                       f"周期 T={T}；最大值 {A}；f(0)={f0}；结合五点位置判断各选项真假。"],
                      ["平移量是 φ/ω 而不是 φ；五点法要对应到正确的周期分支。"],
                      "正弦型函数图象与性质。"),
                    M("特殊值/代入检验法", "对每个选项代入具体 x 或利用周期/最值定义验证，举反例排除错误项。",
                      [f"取 x=0 得 f(0)={f0}；取对称轴候选值 x 计算相位 ωx+φ 是否为 π/2+kπ。",
                       f"最大值为 {A}、周期为 {T}；对错误选项（如 x={x_axis_bad} 处相位对应平衡点）可用反例排除。"],
                      ["代入检验要算相位是否满足 π/2+kπ 或 kπ；不可只看 x 的大小。"],
                      "多选题检验。"),
                ]
                raw = true_false_multi(stem, pool, seed=hseed("t3", omega, k, A), methods=methods, stars=4)
                if raw is not None:
                    yield raw
                    count += 1
                    if count >= 300:
                        return


def _fmt_rad(coef: int, den: int = 1, rad: int = 3) -> str:
    f = F(coef, den)
    n, d = f.numerator, f.denominator
    if n == 0:
        return "0"
    s = ("-" if n < 0 else "") + ("" if abs(n) == 1 else str(abs(n))) + f"√{rad}"
    if d != 1:
        s += f"/{d}"
    return s


@family("t4_triangle_extreme_fill", "填空", "三角与解三角形")
def t4_triangle_extreme_fill():
    count = 0
    for k in (1, 2, 3):
        if k == 1:
            C, cosC, sinC = "120°", F(-1, 2), F(1, 2)
            cos_half = None
        elif k == 2:
            C, cosC, sinC = "90°", F(0), F(1)
        else:
            C, cosC, sinC = "60°", F(1, 2), F(1, 2)
        for s in range(4, 45):
            for mode in ("area", "cmin"):
                if mode == "area":
                    if k == 2:
                        ans = fs(F(s * s, 8))
                    else:
                        ans = _fmt_rad(s * s, 16, 3)
                    stem = (
                        f"在 △ABC 中，角 A,B,C 的对边分别为 a,b,c，已知 (a+b-c)(a+b+c)={k}ab，且 a+b={s}。"
                        f"则 △ABC 面积的最大值为______。"
                    )
                else:
                    if k == 3:  # C=60°
                        ans = fs(F(s, 2))
                    elif k == 2:  # C=90° → c_min = s sin45° = s√2/2
                        ans = _fmt_rad(s, 2, 2)
                    else:  # C=120° → c_min = s sin60° = s√3/2
                        ans = _fmt_rad(s, 2, 3)
                    stem = (
                        f"在 △ABC 中，角 A,B,C 的对边分别为 a,b,c，已知 (a+b-c)(a+b+c)={k}ab，且 a+b={s}。"
                        f"则边 c 的最小值为______。"
                    )
                area_max = _fmt_rad(s * s, 8, 3) if k != 2 else fs(F(s * s, 8))
                if k == 1:
                    cmin_str = _fmt_rad(s, 2, 3)
                elif k == 2:
                    cmin_str = _fmt_rad(s, 2, 2)
                else:
                    cmin_str = fs(F(s, 2))
                methods = [
                    M("余弦定理+基本不等式法", "先由条件化出 cosC，再用面积公式或余弦定理与 ab≤((a+b)/2)² 求最值。",
                      [f"(a+b-c)(a+b+c)=(a+b)²-c²=a²+b²-c²+2ab={k}ab，所以 a²+b²-c²={k - 2}ab。",
                       f"由余弦定理 cosC=(a²+b²-c²)/(2ab)={k - 2}/2={fs(cosC)}，故 C={C}。",
                       (f"面积 S=1/2·ab·sinC，且 ab≤((a+b)/2)²={s * s}/4，所以 S≤1/2×{s * s}/4×{fs(sinC)}={area_max}，当且仅当 a=b={fs(F(s, 2))} 时取等。"
                        if mode == "area" else
                        f"由余弦定理 c²=a²+b²-2ab·cosC=(a+b)²-2ab(1+cosC)={s * s}-2ab×{fs(1 + cosC)}。因为 1+cosC={fs(1 + cosC)}>0，ab 越大 c² 越小；而 ab≤{s * s}/4，故 c²≥{s * s}-2×{s * s}/4×{fs(1 + cosC)}，c≥{cmin_str}，当且仅当 a=b={fs(F(s, 2))} 时取等。"),
                       f"所以答案为 {ans}。"],
                      ["余弦定理中 a²+b²-c² 前面的系数要对应 2ab cosC；基本不等式取等条件是 a=b。", "求 c 最小值时注意 c>0，对 c² 开方。"],
                      "已知边和与角，求面积最大值或第三边最小值。"),
                    M("对称/几何极值法", "固定 a+b 与夹角 C，当 a=b 时图形关于角平分线对称，面积最大、第三边最小。",
                      [f"由条件（同法一）得 C={C}。把 a,b 看作以 C 为顶点的两条边，a+b={s} 固定。",
                       f"以 CA、CB 为边作三角形，当 a=b={fs(F(s, 2))} 时两动点关于角平分线对称，面积 S=1/2 ab sinC 中 ab 取最大，故 S_max={area_max}；同时由余弦定理 c²=a²+b²-2ab cosC，取等时 c²={fs(F(s * s, 4))}×{fs(2 - 2 * cosC)}，c_min={cmin_str}。",
                       f"故填 {ans}。"],
                      ["几何对称性结论需与代数不等式 ab≤((a+b)/2)² 对应；注意 C 是钝角时 c_min 仍由 a=b 取得。"],
                      "对称取等/几何直观。"),
                    M("消元/二次函数法", "令 a=s/2+t，b=s/2-t，把最值化为关于 t 的二次函数。",
                      [f"由条件得 C={C}。设 a={fs(F(s, 2))}+t，b={fs(F(s, 2))}-t（|t|<{fs(F(s, 2))}），则 ab={fs(F(s * s, 4))}-t²。",
                       (f"S=1/2·ab·sinC=1/2×({fs(F(s * s, 4))}-t²)×{fs(sinC)}，当 t=0 即 a=b 时最大，S_max={area_max}。"
                        if mode == "area" else
                        f"c²=(a+b)²-2ab(1+cosC)={s * s}-2(1+cosC)×({fs(F(s * s, 4))}-t²)={fs(F(s * s * (1 - cosC), 2))}+{fs(2 * (1 + cosC))}t²，当 t=0 即 a=b 时 c² 最小，c_min={cmin_str}。"),
                       f"所以答案为 {ans}。"],
                      ["换元后注意 t 的范围 |t|<s/2；a,b 必须为正。"],
                      "对称换元+二次函数最值。"),
                ]
                yield fill(stem, ans, methods, stars=4)
                count += 1
                if count >= 260:
                    return


@family("t5_triangle_solve", "解答", "三角与解三角形")
def t5_triangle_solve():
    count = 0
    for a in range(4, 41):
        for s in range(a + 1, 2 * a + 1):
            if (s * s - a * a) % 3 != 0:
                continue
            N = (s * s - a * a) // 3
            if N <= 0:
                continue
            area_str = _fmt_rad(N, 4, 3)
            stem = (
                f"在 △ABC 中，内角 A,B,C 的对边分别为 a,b,c，且 (2b-c)cos A=a cos C。\n"
                f"(1) 求角 A；\n"
                f"(2) 若 a={a}，△ABC 的面积为 {area_str}，求 b+c 的值及 △ABC 的周长。"
            )
            ans = f"(1) A=60°（π/3）；(2) b+c={s}，周长为 {a + s}。"
            methods = [
                M("正弦定理化角法", "把边化为角，利用和角公式与 sinB≠0 求角 A。",
                  ["由正弦定理，设 a=2RsinA，b=2RsinB，c=2RsinC，代入 (2b-c)cosA=a cosC。",
                   "约去 2R 得 (2sinB-sinC)cosA=sinA cosC，即 2sinB cosA=sinA cosC+sinC cosA=sin(A+C)=sinB。",
                   "因为 sinB>0，所以 cosA=1/2；又 A∈(0,π)，故 A=π/3。",
                   f"(2) S=1/2·bc·sinA=√3/4·bc={area_str}，所以 bc={N}。由余弦定理 a²=b²+c²-bc=(b+c)²-3bc，得 (b+c)²={a * a}+3×{N}={s * s}，故 b+c={s}，周长={a}+{s}={a + s}。"],
                  ["两边约去 sinB 前要说明 sinB≠0；面积公式中 sin60°=√3/2 不要代错。"],
                  "已知边角混合关系求角，再结合面积与余弦定理求周长。"),
                M("射影定理化边法", "利用 a cosC+c cosA=b 直接化简条件，再由余弦定理求 b+c。",
                  ["由射影定理（或余弦定理相加）恒有 a cosC+c cosA=b。",
                   "条件 (2b-c)cosA=a cosC 可写为 2b cosA-c cosA=a cosC，即 2b cosA=(a cosC+c cosA)=b。",
                   "因为 b>0，所以 cosA=1/2，A=π/3。",
                   f"(2) 由 S=√3/4·bc={area_str} 得 bc={N}；再由 a²=(b+c)²-3bc 得 (b+c)²={a * a}+3×{N}={s * s}，所以 b+c={s}，周长为 {a + s}。"],
                  ["射影定理中哪条边对应哪两个余弦要记清：b=a cosC+c cosA。"],
                  "射影定理与余弦定理综合。"),
                M("余弦定理化边/代数法", "把余弦写成边的关系，去分母整理成二次等式。",
                  ["由余弦定理 cosA=(b²+c²-a²)/(2bc)，cosC=(a²+b²-c²)/(2ab)，代入 (2b-c)cosA=a cosC。",
                   "去分母并整理（注意 b,c>0）得 a²=b²+c²-bc，即 cosA=(b²+c²-a²)/(2bc)=1/2。",
                   "又 A∈(0,π)，所以 A=π/3。",
                   f"(2) 面积条件给出 bc={N}；把 a²=b²+c²-bc 写成 a²=(b+c)²-3bc，代入 a={a}、bc={N} 得 (b+c)²={a * a}+{3 * N}={s * s}，故 b+c={s}，周长={a + s}。"],
                  ["代数整理时不要漏掉 b,c 的正性；开方取正根 b+c>0。"],
                  "余弦定理统一处理边角混合条件。"),
            ]
            yield solve(stem, ans, methods, stars=4)
            count += 1
            if count >= 190:
                return


@family("t6_trig_parse_solve", "解答", "三角与解三角形")
def t6_trig_parse_solve():
    count = 0
    for omega in (2, 3, 4, 5, 6):
        for k in (-2, -1, 0, 1, 2):
            for A in (2, 3, 4):
                phi = F(k, 6)
                d_str = pi_frac(F(1, omega))
                x0 = F(3 - k, 6 * omega)
                x0_str = pi_frac(x0)
                for t_idx in (1, 2, 3):
                    t_str = pi_frac(F(t_idx, 2))
                    upp_u = k + 3 * t_idx * omega
                    # 扫描 φ 到 ωt+φ 的全部 π/6 格点与端点，取最值
                    vals = [( _sin_mul_val(A, u), _sin_mul_str(A, u)) for u in range(k, upp_u + 1)]
                    mx_val = max(vals, key=lambda z: z[0])[0]
                    mn_val = min(vals, key=lambda z: z[0])[0]
                    max_s = next(s for v, s in vals if abs(v - mx_val) < 1e-9)
                    min_s = next(s for v, s in vals if abs(v - mn_val) < 1e-9)
                    # 相位表达式（kπ/6）
                    if k == 0:
                        phase = f"{omega}x" if omega != 1 else "x"
                    else:
                        phase = f"{omega}x{'+' if k > 0 else '-'}{pi_frac(F(abs(k), 6))}"
                    stem = (
                        f"已知函数 f(x)=A sin(ωx+φ)（A>0，ω>0，|φ|<π/2）的图象上相邻两条对称轴之间的距离为 {d_str}，"
                        f"且图象经过最高点 ({x0_str}, {A})。\n"
                        f"(1) 求 f(x) 的解析式；\n"
                        f"(2) 当 x∈[0, {t_str}] 时，求 f(x) 的最大值与最小值。"
                    )
                    ans = f"(1) f(x)={A}sin({phase})；(2) 最大值为 {max_s}，最小值为 {min_s}。"
                    # 端点相位单位与区间
                    lo_u, hi_u = k, upp_u
                    methods = [
                        M("由对称轴距离与最高点求解析式法", "先由相邻对称轴距离求周期与 ω，再由最高点相位求 φ；最后整体代换求值域。",
                          [f"相邻对称轴距离为 T/2={d_str}，所以 T=2{d_str}={pi_frac(F(2, omega))}，ω=2π/T={omega}；最高点纵坐标为 A={A}。",
                           f"最高点 ({x0_str}, {A}) 处相位满足 ωx0+φ=π/2+2mπ，即 {omega}×{x0_str}+φ=π/2+2mπ，结合 |φ|<π/2 解得 φ={pi_frac(phi)}，故 f(x)={A}sin({phase})。",
                           f"(2) 令 θ={phase}，当 x∈[0, {t_str}] 时 θ∈[{pi_frac(F(lo_u, 6))}, {pi_frac(F(hi_u, 6))}]；结合 y={A}sinθ 的图象得最大值 {max_s}，最小值 {min_s}。"],
                          ["相邻对称轴距离是 T/2 不是 T；由最高点求 φ 时注意 |φ|<π/2 的限制。", "整体代换后要看 θ 的区间是否跨过最高/最低点，不能只代端点。"],
                          "由图象特征求解析式并求闭区间最值。"),
                        M("五点法/图象法", "用半周期定 ω、用最高点定初相，再在图象上标出区间端点与峰谷。",
                          [f"T=2×{d_str}={pi_frac(F(2, omega))} ⇒ ω={omega}；最高点对应相位 π/2+2kπ，代入得 φ={pi_frac(phi)}（满足 |φ|<π/2）。",
                           f"画出 f(x)={A}sin({phase}) 在区间 [0,{t_str}] 上的图象：相位从 {pi_frac(F(lo_u, 6))} 变到 {pi_frac(F(hi_u, 6))}，标出端点与峰/谷值，读出最大值为 {max_s}，最小值为 {min_s}。"],
                          ["画图时横轴刻度按 ωx+φ 的相位分布；不要漏掉区间内的峰谷点。"],
                          "五点法作图求最值。"),
                        M("换元/单位圆法", "令 u=ωx+φ，转化为在给定角区间上求 A sin u 的最值。",
                          [f"由条件得 ω={omega}、A={A}、φ={pi_frac(phi)}；令 u={phase}。",
                           f"x∈[0,{t_str}] ⇒ u∈[{pi_frac(F(lo_u, 6))}, {pi_frac(F(hi_u, 6))}]。在单位圆上标出该角区间，sin u 的最大值对应点纵坐标最高处，最小值对应最低处。",
                           f"结合特殊角三角函数值，得 f(x) 最大值 {max_s}、最小值 {min_s}（端点值也要比较）。"],
                          ["单位圆上角区间是连续的一段，要看是否包含 π/2+2kπ 或 -π/2+2kπ。"],
                          "换元+单位圆。"),
                    ]
                    yield solve(stem, ans, methods, stars=4)
                    count += 1
                    if count >= 180:
                        return


# ============================================================ 平面向量


@family("v1_vector_ops_single", "单选", "平面向量")
def v1_vector_ops_single():
    # mode 0: 当 |a+t b| 最小时 t
    count = 0
    for a1 in range(-4, 5):
        for a2 in range(-4, 5):
            if a1 == 0 and a2 == 0:
                continue
            for b1 in range(-3, 4):
                for b2 in range(-3, 4):
                    if b1 == 0 and b2 == 0:
                        continue
                    nb2 = b1 * b1 + b2 * b2
                    dot = a1 * b1 + a2 * b2
                    t = F(-dot, nb2)
                    correct = fs(t)
                    stem = (
                        f"已知向量 a=({a1},{a2})，b=({b1},{b2})。当 |a+t b|（t∈R）取得最小值时，t=（ ）"
                    )
                    wrong = [fs(t + 1), fs(t + 2), fs(t - 1), fs(-t), fs(F(dot, nb2)), fs(t + F(1, 2))]
                    methods = [
                        M("坐标+二次函数配方法", "把 |a+t b|² 展开为 t 的二次函数，顶点处取得最小值。",
                          [f"|a+t b|²=|a|²+2t(a·b)+t²|b|²，其中 a·b={a1}×{b1}+{a2}×{b2}={dot}，|b|²={nb2}。",
                           f"配方得 |b|²(t+({dot}/{nb2}))²+|a|²-{dot}²/{nb2}，当 t=-({dot})/{nb2}={correct} 时取最小值。"],
                          ["最小值点在对称轴 t=-(a·b)/|b|²，不要漏负号。"],
                          "向量模的二次函数最值。"),
                        M("投影/几何意义法", "|a+t b| 最小时 a+t b 与 b 垂直（即 t b 是 -a 在 b 上的投影向量）。",
                          [f"取最小值的充要条件是 (a+t b)·b=0，即 a·b+t|b|²=0。",
                           f"解得 t=-(a·b)/|b|²=-({dot})/{nb2}={correct}。"],
                          ["几何条件是 (a+t b)⊥b，不是 a⊥b；注意 t 的符号。"],
                          "向量投影的几何意义。"),
                        M("导数/判别式法", "对 f(t)=|a+t b|² 求导或利用判别式求顶点。",
                          [f"f(t)={nb2}t²+{2 * dot}t+({a1 * a1 + a2 * a2})，f'(t)=2×{nb2}t+{2 * dot}=0。",
                           f"解得 t={correct}，且二次项系数 {nb2}>0，故为最小值点。"],
                          ["求导后要确认二次项系数为正，才是最小值点。"],
                          "二次函数求导。" ),
                    ]
                    yield single(stem, correct, wrong, methods, stars=3, seed=hseed("v1m0", a1, a2, b1, b2))
                    count += 1
                    if count >= 260:
                        break
                if count >= 260:
                    break
            if count >= 260:
                break
        if count >= 260:
            break
    # mode 1: 垂直求 λ
    count1 = 0
    for a1 in range(-4, 5):
        for a2 in range(-4, 5):
            if a1 == 0 and a2 == 0:
                continue
            for b1 in (-2, -1, 0, 1, 2):
                for b2 in (-2, -1, 0, 1, 2):
                    if b1 == 0 and b2 == 0:
                        continue
                    for c1 in (-2, -1, 0, 1, 2):
                        for c2 in (-2, -1, 0, 1, 2):
                            if c1 == 0 and c2 == 0:
                                continue
                            bc = b1 * c1 + b2 * c2
                            if bc == 0:
                                continue
                            ac = a1 * c1 + a2 * c2
                            lam = F(-ac, bc)
                            stem = (
                                f"已知向量 a=({a1},{a2})，b=({b1},{b2})，c=({c1},{c2})。"
                                f"若 (a+λ b)⊥c，则实数 λ=（ ）"
                            )
                            correct = fs(lam)
                            wrong = [fs(lam + 1), fs(lam + 2), fs(lam - 1), fs(-lam), fs(F(ac, bc))]
                            methods = [
                                M("坐标法", "由垂直条件得数量积为 0，代入坐标解方程。",
                                  [f"a+λ b=({a1}+{b1}λ, {a2}+{b2}λ)。",
                                   f"(a+λ b)·c={c1}({a1}+{b1}λ)+{c2}({a2}+{b2}λ)=({a1 * c1 + a2 * c2})+({bc})λ=0。",
                                   f"解得 λ=-({ac})/({bc})={correct}。"],
                                  ["展开时每一项都要乘 λ；b·c 不能为 0（本题已保证）。"],
                                  "坐标法处理向量垂直。"),
                                M("分配展开法", "先展开 (a+λb)·c=a·c+λ b·c=0。",
                                  [f"a·c={ac}，b·c={bc}。",
                                   f"由 a·c+λ b·c=0 得 λ=-({ac})/({bc})={correct}。"],
                                  ["注意 λ 的符号；不要写成 λ=(a·c)/(b·c)。"],
                                  "数量积分配律。"),
                                M("投影/特殊值检验法", "利用 λ 的几何意义或代值检验选项。",
                                  [f"条件等价于 a·c=-λ(b·c)，故 λ=-(a·c)/(b·c)。",
                                   f"计算得 λ={correct}；可把 λ 代回 (a+λb) 与 c 求数量积验证为 0。"],
                                  ["检验时先求 a+λb 坐标再点乘 c，不要只验一个分量。"],
                                  "选择题检验。"),
                            ]
                            yield single(stem, correct, wrong, methods, stars=3, seed=hseed("v1m1", a1, a2, b1, b2, c1, c2))
                            count1 += 1
                            if count1 >= 260:
                                return
    return


@family("v1b_vector_projection_single", "单选", "平面向量")
def v1b_vector_projection_single():
    pyth = [(3, 4, 5), (4, 3, 5), (6, 8, 10), (8, 6, 10), (5, 12, 13), (12, 5, 13), (8, 15, 17),
            (15, 8, 17), (7, 24, 25), (24, 7, 25), (0, 5, 5), (5, 0, 5), (9, 12, 15), (12, 9, 15),
            (20, 21, 29), (21, 20, 29)]
    count = 0
    for bx, by, length in pyth:
        for a1 in range(-5, 6):
            for a2 in range(-5, 6):
                if a1 == 0 and a2 == 0:
                    continue
                dot = a1 * bx + a2 * by
                proj = F(dot, length)
                stem = f"已知向量 a=({a1},{a2})，b=({bx},{by})，则 a 在 b 方向上的投影数量为（ ）"
                correct = fs(proj)
                wrong = [fs(proj + 1), fs(proj + 2), fs(proj - 1), str(dot), fs(-proj), fs(proj * 2), fs(F(a1 * bx - a2 * by, length))]
                methods = [
                    M("投影公式法", "投影数量 = a·b/|b|。",
                      [f"a·b={a1}×{bx}+{a2}×{by}={dot}，|b|=√({bx}²+{by}²)={length}。",
                       f"所以 a 在 b 方向上的投影数量为 (a·b)/|b|={dot}/{length}={correct}。"],
                      ["投影数量是数量（可正可负），不是向量；除以 |b| 不是 |b|²。"],
                      "数量积与投影。"),
                    M("坐标法+单位向量法", "先求 b 方向单位向量 e=b/|b|，投影数量 = a·e。",
                      [f"e=b/|b|=({bx}/{length},{by}/{length})。",
                       f"a·e={a1}×({bx}/{length})+{a2}×({by}/{length})={correct}。"],
                      ["单位向量要与 b 同向；分母是有理化的 |b|。"],
                      "单位向量与投影。"),
                    M("几何意义/检验法", "由 a·b=|a||b|cosθ 得投影数量=|a|cosθ。",
                      [f"由 a·b={dot}、|b|={length}，得 |a|cosθ=(a·b)/|b|={correct}。",
                       "可验证：投影数量乘以 |b| 应等于 a·b。"],
                      ["θ 为 a 与 b 的夹角；投影数量符号与 a·b 相同。"],
                      "几何意义检验。"),
                ]
                yield single(stem, correct, wrong, methods, stars=3, seed=hseed("v1p", bx, by, a1, a2))
                count += 1
                if count >= 260:
                    return


@family("v2_vector_multi", "多选", "平面向量")
def v2_vector_multi():
    count = 0
    for x1 in range(-3, 4):
        for y1 in range(-3, 4):
            if x1 == 0 and y1 == 0:
                continue
            for x2 in range(-3, 4):
                for y2 in range(-3, 4):
                    if x2 == 0 and y2 == 0:
                        continue
                    dot = x1 * x2 + y1 * y2
                    cross = x1 * y2 - y1 * x2
                    s1 = x1 + x2
                    s2 = y1 + y2
                    nab2 = s1 * s1 + s2 * s2
                    na2 = x1 * x1 + y1 * y1
                    nb2 = x2 * x2 + y2 * y2
                    stem = f"已知向量 a=({x1},{y1})，b=({x2},{y2})，则下列结论正确的是（ ）"
                    pool = [
                        ("a⊥b", dot == 0),
                        ("a∥b", cross == 0),
                        (f"a·b={dot}", True),
                        (f"a·b={dot + 1}", False),
                        (f"|a+b|²={nab2}", True),
                        (f"|a+b|²={nab2 + 1}", False),
                        (f"(a+b)·(a-b)={na2 - nb2}", True),
                        (f"(a+b)·(a-b)={na2 + nb2}", False),
                        (f"|a|²={na2}", True),
                        (f"|a|²={na2 + 1}", False),
                        ("a 与 b 的夹角为锐角", dot > 0 and cross != 0),
                        ("a 与 b 的夹角为钝角", dot < 0 and cross != 0),
                        (f"2a-b=({2 * x1 - x2},{2 * y1 - y2})", True),
                        (f"2a-b=({2 * x1 + x2},{2 * y1 + y2})", False),
                    ]
                    # 去重并去除同文本冲突
                    ded = {}
                    for t, ok in pool:
                        if t not in ded:
                            ded[t] = ok
                    pool2 = [(t, ok) for t, ok in ded.items()]
                    methods = [
                        M("坐标运算法", "直接由坐标计算数量积、模、平行/垂直条件，逐项判断。",
                          [f"a·b={x1}×{x2}+{y1}×{y2}={dot}；x1y2-y1x2={x1 * y2 - y1 * x2}（=0 才平行）。",
                           f"|a+b|²=({s1})²+({s2})²={nab2}；(a+b)·(a-b)=|a|²-|b|²={na2}-{nb2}={na2 - nb2}。",
                           f"夹角锐角需 a·b>0 且不共线，钝角需 a·b<0 且不共线；本题 a·b={dot}，共线情况由 cross={cross} 判断。逐项核对选项。"],
                          ["a·b>0 只说明夹角为锐角或零角（同向共线），还要排除共线。", "|a+b|² 不是 |a|²+|b|²，要加 2a·b。"],
                          "平面向量坐标运算。"),
                        M("数量积定义/几何意义法", "利用 a·b=|a||b|cosθ、垂直/平行的充要条件判断。",
                          [f"由坐标得 |a|²={na2}，|b|²={nb2}，a·b={dot}。",
                           f"a⊥b ⇔ a·b=0（{dot}{'=0' if dot == 0 else '≠0'}）；a∥b ⇔ x1y2-y1x2=0（{cross}{'=0' if cross == 0 else '≠0'}）。",
                           "夹角范围 [0,π]：锐角需 0≤cosθ<1 且不共线；逐项判断。"],
                          ["平行/垂直公式不要写反：垂直是 x1x2+y1y2=0，平行是 x1y2-x2y1=0。"],
                          "数量积定义与位置关系。"),
                        M("反例/特殊值排除法", "对不确定的选项构造简单反例或代入数值验证。",
                          [f"计算 a·b={dot}、|a+b|²={nab2}、|a|²={na2} 等具体值直接核对。",
                           "对于平行、垂直、夹角类型等选项，用坐标行列式/点积符号判断；必要时取特例验证不成立的选项并排除。"],
                          ["多选题需逐项确认；排除法要有明确反例。"],
                          "多选题检验。"),
                    ]
                    raw = true_false_multi(stem, pool2, seed=hseed("v2", x1, y1, x2, y2), methods=methods, stars=4)
                    if raw is not None:
                        yield raw
                        count += 1
                        if count >= 240:
                            return


@family("v3_vector_fill", "填空", "平面向量")
def v3_vector_fill():
    count = 0
    for p in range(2, 21):
        for q in range(2, 21):
            for m in range(-p * q + 1, p * q):
                k2 = p * p + q * q + 2 * m
                l2 = p * p + q * q - 2 * m
                k = is_square(k2)
                l = is_square(l2)
                if not k or not l:
                    continue
                if k <= 0 or l <= 0:
                    continue
                stem = f"已知非零向量 a,b 满足 |a|={p}，|b|={q}，|a+b|={k}，则 a·b=______，|a-b|=______。"
                ans = f"{m}，{l}"
                methods = [
                    M("模长平方展开法", "利用 |a+b|²=|a|²+|b|²+2a·b 求数量积，再求 |a-b|。",
                      [f"|a+b|²={k}²={k2}=|a|²+|b|²+2a·b={p * p}+{q * q}+2a·b。",
                       f"所以 a·b=({k2}-{p * p}-{q * q})/2={m}。",
                       f"|a-b|²=|a|²+|b|²-2a·b={p * p}+{q * q}-2×({m})={l2}，故 |a-b|={l}。"],
                      ["展开时中间项是 ±2a·b，符号不要写错；开方取正。"],
                      "已知两边及和向量模，求数量积与差向量模。"),
                    M("平行四边形定理/恒等式法", "用 |a+b|²+|a-b|²=2(|a|²+|b|²) 与平方差求值。",
                      [f"由平行四边形定理：|a-b|²=2(|a|²+|b|²)-|a+b|²=2({p * p}+{q * q})-{k2}={l2}，所以 |a-b|={l}。",
                       f"又 |a+b|²-|a-b|²=4a·b，所以 a·b=({k2}-{l2})/4={m}。"],
                      ["平行四边形定理系数是 2；两边平方差等于 4a·b。"],
                      "平行四边形定理。"),
                    M("坐标构造/余弦定理法", "设 a=(p,0)，b=(x,y)，由 |b|=q、|a+b|=k 解 x，再算数量积与 |a-b|。",
                      [f"设 a=({p},0)，b=(x,y)，则 x²+y²={q * q}，(x+{p})²+y²={k2}。",
                       f"两式相减得 2{p}x+{p * p}={k2}-{q * q} ⇒ x=({k2 - q * q - p * p})/(2×{p})={fs(F(m, p))}，于是 a·b={p}x={m}。",
                       f"|a-b|²=({p}-x)²+y²=|a|²+|b|²-2a·b={l2}，所以 |a-b|={l}。"],
                      ["坐标法要保证 y≠0 或允许 y=0（共线情形也要满足 |m|<pq，本题已保证非共线）；开方正根。"],
                      "坐标构造/余弦定理。"),
                ]
                yield fill(stem, ans, methods, stars=4)
                count += 1
                if count >= 300:
                    return


@family("v4_vector_triangle_solve", "解答", "平面向量")
def v4_vector_triangle_solve():
    ratios = [(1, 1), (1, 2), (2, 1), (1, 3), (3, 1), (2, 3)]
    count = 0
    for b in range(3, 10):
        for c in range(3, 10):
            for m in range(-b * c + 2, b * c - 1):
                if m == 0:
                    continue
                for pp, qq in ratios:
                    # BD:DC = pp:qq → AD = (qq AB + pp AC)/(pp+qq)
                    ad_dot_bc = F((qq - pp) * m - qq * c * c + pp * b * b, pp + qq)
                    ad2 = F(qq * qq * c * c + pp * pp * b * b + 2 * pp * qq * m, (pp + qq) ** 2)
                    if pp == qq:
                        ad_expr = f"(AB+AC)/{pp + qq}"
                    else:
                        ad_expr = f"({qq}AB+{pp}AC)/{pp + qq}"
                    stem = (
                        f"在 △ABC 中，|AB|={c}，|AC|={b}，AB·AC={m}。点 D 在边 BC 上，且 BD:DC={pp}:{qq}。\n"
                        f"(1) 用 AB、AC 表示向量 AD；\n"
                        f"(2) 求 AD·BC 的值；\n"
                        f"(3) 求 |AD|² 的值。"
                    )
                    ans = f"(1) AD={ad_expr}；(2) AD·BC={fs(ad_dot_bc)}；(3) |AD|²={fs(ad2)}。"
                    methods = [
                        M("基底法", "取 AB、AC 为基底，由定比分点表示 AD，再用数量积运算。",
                          [f"因为 BD:DC={pp}:{qq}，所以 AD=AB+BD=AB+{pp}/({pp + qq})(AC-AB)=({qq}AB+{pp}AC)/{pp + qq}。",
                           f"BC=AC-AB；AD·BC=1/{pp + qq}[{qq}AB+{pp}AC]·(AC-AB)。",
                           f"代入 AB·AC={m}、|AB|²={c * c}、|AC|²={b * b} 得 AD·BC=[{qq}×{m}-{qq}×{c * c}+{pp}×{b * b}-{pp}×{m}]/{pp + qq}={fs(ad_dot_bc)}。",
                           f"|AD|²=1/{pp + qq}²[{qq * qq}×{c * c}+{pp * pp}×{b * b}+2×{pp * qq}×{m}]={fs(ad2)}。"],
                          ["定比分点公式方向不要反：BD:DC=p:q 时 AD=(q AB+p AC)/(p+q)。", "AD·BC 展开时 BC=AC-AB 的符号易错。"],
                          "平面向量基底法。"),
                        M("坐标法", "以 A 为原点、AB 为 x 轴建系，用坐标计算数量积。",
                          [f"设 A(0,0)，B({c},0)，C(x,y)。由 |AC|²=x²+y²={b * b}，AB·AC={c}x={m} 得 x={fs(F(m, c))}。",
                           f"由定比分点得 D=({qq}·B+{pp}·C)/({pp + qq})，坐标为 (({qq * c}+{pp}x)/({pp + qq})，{pp}y/({pp + qq}))。",
                           f"BC=(x-{c},y)；计算 AD·BC、|AD|²（利用 x²+y²={b * b}、{c}x={m}）得 AD·BC={fs(ad_dot_bc)}，|AD|²={fs(ad2)}。"],
                          ["坐标法设 C(x,y) 时不要忘记 x²+y²=|AC|²；计算量较大要细心。"],
                          "坐标法。"),
                        M("几何法/中线长公式推广", "用向量平方/余弦定理与定比分点长度关系求值。",
                          [f"由定比分点，AD 是 BC 上的分点向量；先算 BC²={c * c}+{b * b}-2×{m}={b * b + c * c - 2 * m}。",
                           f"用向量恒等式 AD=(q AB+p AC)/(p+q) 的平方与点乘计算：AD·BC={fs(ad_dot_bc)}，|AD|²={fs(ad2)}。",
                           "也可在 △ABD、△ACD 中用余弦定理列方程并消元验证。"],
                          ["几何法要注意 BD、DC 与 BC 的比例关系；向量法更直接，几何法用于验算。"],
                          "定比分点与中线长公式推广。"),
                    ]
                    yield solve(stem, ans, methods, stars=4)
                    count += 1
                    if count >= 120:
                        return