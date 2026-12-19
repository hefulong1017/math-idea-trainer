# -*- coding: utf-8 -*-
"""10000 题生成器 · 概率与统计 + 不等式。"""
from __future__ import annotations

import math
from fractions import Fraction

from .common import F, M, family, fill, fs, hseed, multi, shuffled, single, solve, true_false_multi


def _lin(a: int, b: int, x: str = "x", y: str = "y") -> str:
    """a x + b y（a,b>0）的文本。"""
    def term(c: int, v: str, first: bool) -> str:
        if c == 1:
            s = v
        else:
            s = f"{c}{v}"
        return s if first else f"+{s}"
    return f"{term(a, x, True)}{term(b, y, False)}"


def _sgn_term(c: int, v: str = "") -> str:
    if c == 0:
        return ""
    sign = "+" if c > 0 else "-"
    n = abs(c)
    body = v if n == 1 and v else f"{n}{v}" if v else str(n)
    return f"{sign}{body}"


def _quad(a: int, b: int, c: int) -> str:
    """ax²+bx+c 的文本（a≠0）。"""
    out = f"{'-' if a < 0 else ''}{'' if abs(a) == 1 else abs(a)}x²"
    if b:
        out += _sgn_term(b, "x")
    if c:
        out += _sgn_term(c)
    return out


# ============================================================ 概率与统计


@family("p1a_binom_single", "单选", "概率与统计")
def p1a_binom_single():
    count = 0
    for n in (4, 5, 6):
        for k in range(1, n):
            e = 2 * n - 3 * k
            if e <= 0:
                continue
            for a in range(1, 5):
                for b in range(1, 5):
                    coef = math.comb(n, k) * (a ** (n - k)) * (b ** k)
                    correct = str(coef)
                    stem = (
                        f"在 ({a}x² + {b}/x)^{n} 的展开式中，x^{e} 的系数为（ ）"
                    )
                    wrong = [
                        str(coef + 1), str(coef * 2), str(coef * 3),
                        str(math.comb(n, k) * (a ** k) * (b ** (n - k))),
                        str(math.comb(n, k - 1) * (a ** (n - k + 1)) * (b ** (k - 1))) if k > 1 else str(coef + 4),
                        str((a ** (n - k)) * (b ** k)),
                    ]
                    methods = [
                        M("通项公式法", "写出二项展开式的通项，令 x 的指数等于目标指数求出 r。",
                          [f"T_{{r+1}}=C({n},r)({a}x²)^{{{n}-r}}({b}/x)^r=C({n},r){a}^{{{n}-r}}{b}^r x^{{2({n}-r)-r}}。",
                           f"令 2×{n}-3r={e}，解得 r={k}。",
                           f"所以 x^{e} 的系数为 C({n},{k})×{a}^{n - k}×{b}^{k}={coef}。"],
                          ["通项中 b/x 的指数是 r，注意 x 的指数为 2(n-r)-r=2n-3r。", "别把 a、b 的指数写反。"],
                          "二项式定理通项。"),
                        M("指数配凑/组合意义法", "从 n 个因式中选出 r 个取 b/x、其余取 ax²，使总指数为 e。",
                          [f"选 r 个因式取第二项，则 x 的指数为 2({n}-r)+(-1)r={2 * n}-3r。",
                           f"由 {2 * n}-3r={e} 得 r={k}；选法有 C({n},{k}) 种，每种系数为 {a}^{{{n}-k}}·{b}^{k}。",
                           f"故所求系数为 {coef}。"],
                          ["指数方程要保证 0≤r≤n；组合数前不要漏乘系数幂。"],
                          "二项展开式的组合意义。"),
                        M("验算/排除法", "先判断 r 是否合法，再计算组合数与系数幂，检验正负号与量级。",
                          [f"r={k} 在 0 到 {n} 之间，系数为正整数；C({n},{k})={math.comb(n, k)}。",
                           f"计算 {math.comb(n, k)}×{a ** (n - k)}×{b ** k}={coef}，与选项比对。"],
                          ["系数幂计算注意指数是 n-r 与 r，不是 n 与 k。"],
                          "选项验算。"),
                    ]
                    yield single(stem, correct, wrong, methods, stars=4, seed=hseed("p1a", n, k, a, b))
                    count += 1
                    if count >= 180:
                        return


@family("p1b_arrange_single", "单选", "概率与统计")
def p1b_arrange_single():
    count = 0
    for m in range(4, 11):
        for n in range(2, 9):
            for k in range(3, 6):
                if k > m + n or k > 7:
                    continue
                total = math.comb(m + n, k)
                all_male = math.comb(m, k) if m >= k else 0
                correct = str(total - all_male)
                if total - all_male <= 0:
                    continue
                stem = (
                    f"某小组有 {m} 名男生和 {n} 名女生，现从中任选 {k} 人参加活动，要求至少有 1 名女生，则不同的选法种数为（ ）"
                )
                wrong = [
                    str(total),
                    str(all_male),
                    str(total - math.comb(n, k) if n >= k else total - 1),
                    str(math.comb(m + n - 1, k - 1) * n),
                    str(total - all_male + 1),
                ]
                methods = [
                    M("间接法（补集）", "用任选 k 人的总数减去全是男生的选法数。",
                      [f"从 {m + n} 人中任选 {k} 人共有 C({m + n},{k})={total} 种。",
                       f"其中没有女生（全为男生）的选法有 C({m},{k})={all_male} 种。",
                       f"所以至少有 1 名女生的选法有 {total}-{all_male}={correct} 种。"],
                      ["“至少 1 名女生”的反面是“全是男生”，不要误用成女生数为 0 以外的其他情况。"],
                      "组合计数中的补集思想。"),
                    M("直接分类法", "按选出的女生人数 j=1,2,…,k 分类求和 Σ C(n,j)C(m,k-j)。",
                      [f"女生人数 j 可取 1 到 min({k},{n})，选法数为 Σ_j C({n},j)C({m},{k}-j)。",
                       f"展开逐项相加并与间接法结果 {correct} 核对（间接法计算更简便）。"],
                      ["分类时 j 的上界是 min(k,n)，且要保证 k-j≤m。"],
                      "分类加法计数。"),
                    M("特殊元素/检验法", "先确定“至少 1 名女生”的补集规模，再用总数与补集之差验算选项。",
                      [f"总数 C({m + n},{k})={total}，全男生 C({m},{k})={all_male}。",
                       f"相减得 {correct}，且结果应不超过总数、不小于 0。"],
                      ["注意组合数定义：当 k>m 时 C(m,k)=0。"],
                      "组合数计算与检验。"),
                ]
                yield single(stem, correct, wrong, methods, stars=4, seed=hseed("p1b", m, n, k))
                count += 1
                if count >= 120:
                    return


@family("p2a_cond_prob_single", "单选", "概率与统计")
def p2a_cond_prob_single():
    count = 0
    for r in range(2, 14):
        for w in range(1, 12):
            correct = fs(F(r - 1, r + w - 1))
            stem = (
                f"袋中有 {r} 个红球、{w} 个白球，除颜色外其余完全相同。现不放回地随机摸出 2 个球，"
                f"已知第一次摸到红球，则第二次也摸到红球的概率为（ ）"
            )
            wrong = [fs(F(r, r + w)), fs(F(r - 1, r + w)), fs(F(r, r + w - 1)), fs(F(r - 2, r + w - 2)) if r >= 2 else "0"]
            methods = [
                M("条件概率定义法", "用 P(B|A)=P(AB)/P(A) 或缩小样本空间计算。",
                  [f"设 A=“第一次摸到红球”，B=“第二次摸到红球”。P(A)={r}/{r + w}。",
                   f"P(AB)=P(A)P(B|A)={r}/{r + w}×{(r - 1)}/{r + w - 1}。",
                   f"故 P(B|A)=P(AB)/P(A)={r - 1}/{r + w - 1}={correct}。"],
                  ["不放回摸球，第二次的概率要在第一次发生后的剩余球中计算。", "不要用独立重复试验的二项概率。"],
                  "条件概率定义。"),
                M("缩减样本空间法", "已知第一次摸到红球后，袋中还剩 r-1 个红球和 w 个白球。",
                  [f"第一次摸出红球后，剩余球总数为 {r}+{w}-1={r + w - 1}。",
                   f"其中红球剩 {r - 1} 个，所以第二次摸到红球的概率为 {correct}。"],
                  ["缩减样本空间时，总数与红球数都要各减 1，白球数不变。"],
                  "缩减样本空间。"),
                M("乘法公式检验法", "逆用条件概率乘法公式 P(AB)=P(A)P(B|A)，检验选项。",
                  [f"P(AB) 表示两次都摸到红球，等于 {r}/{r + w}×{r - 1}/{r + w - 1}。",
                   f"除以 P(A)={r}/{r + w}，得 {correct}，与选项一致。"],
                  ["约分前先确认分子分母都不为 0；红球至少 2 个。"],
                  "乘法公式检验。"),
            ]
            yield single(stem, correct, wrong, methods, stars=4, seed=hseed("p2a", r, w))
            count += 1
            if count >= 120:
                return


@family("p2b_stat_transform_single", "单选", "概率与统计")
def p2b_stat_transform_single():
    count = 0
    for a in range(1, 9):
        for d in range(1, 5):
            data = [a + d * i for i in range(5)]
            mean0 = F(a + 2 * d)
            var0 = F(2 * d * d)
            for k in (2, 3, 4, 5):
                for b in (0, 1, 3, 5):
                    correct = str(k * k * 2 * d * d)
                    data_str = "，".join(str(x) for x in data)
                    y_expr = f"{k}x" if b == 0 else f"{k}x+{b}"
                    stem = (
                        f"已知一组数据 {data_str} 的方差为 {fs(var0)}。若将这组数据中的每个数都按 y={y_expr} 变换得到新数据，"
                        f"则新数据的方差为（ ）"
                    )
                    wrong = [str(k * 2 * d * d), str(2 * d * d), str(k * k * 2 * d * d + b), str(k * k * 2 * d * d + 2), str((k + b) * 2 * d * d)]
                    methods = [
                        M("线性变换性质法", "若 y_i=ax_i+b，则平均数变为 a x̄+b，方差变为 a²s²。",
                          [f"这里系数 a={k}，常数 b={b}；原方差 s²={fs(var0)}。",
                           f"新方差 s'²=a²s²={k}²×{fs(var0)}={correct}。"],
                          ["加上常数不改变方差；乘以 k 后方差乘以 k²，不是 k。"],
                          "方差线性变换性质。"),
                        M("定义计算法", "先求新数据的平均数，再按方差定义 1/n Σ(y_i-ȳ)² 计算。",
                          [f"原数据平均数 x̄={fs(mean0)}，新平均数 ȳ={k}×{fs(mean0)}+{b}={fs(k * mean0 + b)}。",
                           f"因为 y_i-ȳ={k}(x_i-x̄)，所以新方差=1/5 Σ{k}²(x_i-x̄)²={k}²×{fs(var0)}={correct}。"],
                          ["方差的定义是平方偏差的平均，不要漏平方或除以 n。"],
                          "方差定义。"),
                        M("选项/量级检验法", "平移不影响方差，伸缩按平方倍变化，检查选项的倍率关系。",
                          [f"原方差 {fs(var0)}，新方差应为 {k}²={k * k} 倍且与 b 无关。",
                           f"故为 {k * k}×{fs(var0)}={correct}，可排除含 b 或倍率为 {k} 的选项。"],
                          ["方差非负；与常数 b 无关。"],
                          "性质检验。"),
                    ]
                    yield single(stem, correct, wrong, methods, stars=4, seed=hseed("p2b", a, d, k, b))
                    count += 1
                    if count >= 160:
                        return


@family("p3_stat_multi", "多选", "概率与统计")
def p3_stat_multi():
    seen = set()
    count = 0
    datasets = []

    def add(data):
        key = tuple(sorted(data))
        if key not in seen:
            seen.add(key)
            datasets.append(list(key))

    for a in range(1, 21):
        for d in range(1, 5):
            add([a + i * d for i in range(5)])
    for a in range(1, 21):
        for pat in ([0, 1, 2, 4, 5], [0, 1, 3, 5, 6], [0, 2, 3, 4, 6]):
            add([a + x for x in pat])
    for a in range(1, 16):
        for t in range(1, 5):
            add([a, a + 1, a + 3, a + 5 + t, a + 6 + t])

    for data in datasets:
        vals = [F(x) for x in data]
        n = len(vals)
        mean = sum(vals) / n
        median = sorted(vals)[n // 2]
        var = sum((x - mean) ** 2 for x in vals) / n
        rng = max(vals) - min(vals)
        stem = f"已知一组数据为 {', '.join(str(x) for x in data)}，则下列结论正确的是（ ）"
        pool = [
            (f"这组数据的平均数为 {fs(mean)}", True),
            (f"这组数据的平均数为 {fs(mean + 1)}", False),
            (f"这组数据的中位数为 {fs(median)}", True),
            (f"这组数据的中位数为 {fs(median + 1)}", False),
            (f"这组数据的方差为 {fs(var)}", True),
            (f"这组数据的方差为 {fs(var + 1)}", False),
            (f"这组数据的极差为 {fs(rng)}", True),
            (f"这组数据的极差为 {fs(rng + 1)}", False),
            (f"将这组数据中的每个数都加 3，所得新数据的平均数为 {fs(mean + 3)}", True),
            (f"将这组数据中的每个数都加 3，所得新数据的方差为 {fs(var + 3)}", False),
            (f"将这组数据中的每个数都乘 2，所得新数据的方差为 {fs(var * 4)}", True),
            (f"将这组数据中的每个数都乘 2，所得新数据的方差为 {fs(var * 2)}", False),
        ]
        methods = [
            M("定义法", "按平均数、中位数、方差、极差的定义逐项计算。",
              [f"数据之和为 {sum(data)}，n={n}，平均数={fs(mean)}；从小到大排列后中间位置为第 {n // 2 + 1} 个，中位数={fs(median)}。",
               f"方差=1/{n}·Σ(x_i-x̄)²={fs(var)}；极差=最大值-最小值={fs(rng)}。",
               "据此逐项判断选项真假。"],
              ["中位数要先排序；方差要除以数据个数 n。", "极差是最大值减最小值。"],
              "统计量定义。"),
            M("线性变换性质法", "数据整体加常数，平均数加常数、方差不变；整体乘常数，方差乘平方。",
              [f"原平均数 {fs(mean)}、方差 {fs(var)}。",
               f"每个数加 3：平均数变为 {fs(mean + 3)}，方差仍为 {fs(var)}；每个数乘 2：方差变为 4×{fs(var)}={fs(4 * var)}。",
               "结合原数据的统计量判断各选项。"],
              ["“加常数方差不变”“乘 k 方差乘 k²”是判断变换类选项的关键。"],
              "平均数与方差的线性变换。"),
            M("数据特征/选项核查法", "利用数据的对称性、离散程度和选项数值特征进行核对。",
              [f"观察数据 {', '.join(str(x) for x in data)} 的分布，平均数 {fs(mean)} 位于数据范围内，中位数 {fs(median)} 居中间。",
               f"方差 {fs(var)} 为正且与数据离散程度相符，极差 {fs(rng)} 等于两端之差。",
               "逐条核对四个选项，避免把方差写成标准差或漏乘倍数。"],
              ["不要混淆方差与标准差；选项中的数值要与计算值完全一致。"],
              "数据特征与排除法。"),
        ]
        raw = true_false_multi(stem, pool, seed=hseed("p3", tuple(data)), methods=methods, stars=4)
        if raw is not None:
            yield raw
            count += 1
            if count >= 190:
                return


@family("p4a_binom_fill", "填空", "概率与统计")
def p4a_binom_fill():
    count = 0
    for n in (4, 5, 6):
        for k in range(1, n):
            e = 2 * n - 3 * k
            if e <= 0:
                continue
            for a in range(1, 5):
                for b in range(1, 5):
                    coef = math.comb(n, k) * (a ** (n - k)) * (b ** k)
                    stem = f"在 ({a}x² + {b}/x)^{n} 的展开式中，x^{e} 的系数为______。"
                    methods = [
                        M("通项公式法", "用二项展开式通项确定 r，再代入求系数。",
                          [f"T_{{r+1}}=C({n},r)({a}x²)^{{{n}-r}}({b}/x)^r，x 的指数为 {2 * n}-3r。",
                           f"令 {2 * n}-3r={e}，得 r={k}，系数为 C({n},{k})·{a}^{n - k}·{b}^{k}={coef}。"],
                          ["注意 (b/x)^r 中 x 的指数是 -r。"],
                          "二项式通项。"),
                        M("组合计数法", "从 n 个因式中选 r 个取第二项，使 x 的总指数为 e。",
                          [f"取 r 个因式贡献 -1 次、其余 {n}-r 个贡献 2 次，总指数为 2({n}-r)-r={2 * n}-3r。",
                           f"由 2×{n}-3r={e} 得 r={k}；系数为 C({n},{k})×{a ** (n - k)}×{b ** k}={coef}。"],
                          ["确认 r 是整数且 0≤r≤n。"],
                          "组合意义。"),
                        M("验算检验法", "按指数方程求出 r 后，重新核对组合数与 a、b 的幂次。",
                          [f"r={k}，C({n},{k})={math.comb(n, k)}，{a}^{n - k}={a ** (n - k)}，{b}^{k}={b ** k}。",
                           f"三者相乘得 {coef}，符号为正。"],
                          ["正项展开式系数均为正；若指数方程无整数解则该项不存在。"],
                          "系数验算。"),
                    ]
                    yield fill(stem, str(coef), methods, stars=4)
                    count += 1
                    if count >= 120:
                        return


@family("p4b_classical_fill", "填空", "概率与统计")
def p4b_classical_fill():
    count = 0
    # 模式一：1..N 任取两数，和为偶数
    for N in range(4, 36):
        even = N // 2
        odd = N - even
        total = math.comb(N, 2)
        fav = math.comb(even, 2) + math.comb(odd, 2)
        ans = fs(F(fav, total))
        stem = f"从 1,2,…,{N} 中任取两个不同的数，则这两个数的和为偶数的概率为______。"
        methods = [
            M("古典概型直接计数法", "总基本事件数为 C(N,2)，和为偶数要求两数同为奇数或同为偶数。",
              [f"1 到 {N} 中有 {even} 个偶数、{odd} 个奇数；任取两个不同数共有 C({N},2)={total} 种。",
               f"两数和为偶数：同为偶数的 C({even},2)={math.comb(even, 2)} 种，同为奇数的 C({odd},2)={math.comb(odd, 2)} 种。",
               f"概率 P=({math.comb(even, 2)}+{math.comb(odd, 2)})/{total}={ans}。"],
              ["两数之和为偶数等价于同奇偶；注意是“不同的数”，不能用有放回计数。"],
              "古典概型。"),
            M("组合恒等式法", "用 C(e,2)+C(o,2) 或总数减一奇一偶的选法计算。",
              [f"一奇一偶的选法有 {even}×{odd}={even * odd} 种。",
               f"P=1-{even * odd}/{total}={fs(F(total - even * odd, total))}={ans}。"],
              ["一奇一偶选法数是 e·o，不是 C(e,1)C(o,1) 之外再乘 2（e·o 已包含顺序无关的配对）。"],
              "补事件法。"),
            M("列举/约分检验法", "小规模或按奇偶分组验证分子分母是否合理。",
              [f"分子 {fav}、分母 {total}，均为非负整数且分子≤分母。",
               f"约分后得 {ans}，与原分数值相等。"],
              ["概率应在 0 与 1 之间；结果要化为最简分数。"],
              "结果检验。"),
        ]
        yield fill(stem, ans, methods, stars=4)
        count += 1
        if count >= 160:
            return
    # 模式二：m 男 n 女任选 2 人，恰有 1 男 1 女
    for m in range(2, 13):
        for n in range(2, 13):
            total = math.comb(m + n, 2)
            fav = m * n
            ans = fs(F(fav, total))
            stem = f"从 {m} 名男生和 {n} 名女生中任选 2 人，则恰好选中 1 名男生和 1 名女生的概率为______。"
            methods = [
                M("直接计数法", "总选法 C(m+n,2)，有利选法为 m×n（先选 1 男再选 1 女）。",
                  [f"总选法 C({m + n},2)={total}；恰好 1 男 1 女的选法 {m}×{n}={fav}。",
                   f"概率 P={fav}/{total}={ans}。"],
                  ["有利事件不要漏乘或重复：1 男 1 女的组合数是 m·n，不是 2mn。"],
                  "古典概型。"),
                M("组合数公式法", "用 C(m,1)C(n,1)/C(m+n,2) 并约分。",
                  [f"P=C({m},1)C({n},1)/C({m + n},2)={m}×{n}/{total}={ans}。"],
                  ["组合数 C(m+n,2)=(m+n)(m+n-1)/2，不要漏除以 2。"],
                  "组合概率公式。"),
                M("补事件/检验法", "用 1 减去全男、全女的概率也可得到相同结果。",
                  [f"全男概率 C({m},2)/{total}，全女概率 C({n},2)/{total}。",
                   f"P=1-[C({m},2)+C({n},2)]/{total}={ans}。"],
                  ["补事件包括“全男”和“全女”两类，不能只减一类。"],
                  "补事件检验。"),
            ]
            yield fill(stem, ans, methods, stars=4)
            count += 1
            if count >= 160:
                return


@family("p4c_cond_fill", "填空", "概率与统计")
def p4c_cond_fill():
    count = 0
    for m in range(2, 13):
        for n in range(2, 13):
            total2 = math.comb(m + n, 2)
            both_girls = math.comb(n, 2)
            at_least_one_girl = total2 - math.comb(m, 2)
            ans = fs(F(both_girls, at_least_one_girl))
            stem = (
                f"某小组有 {m} 名男生和 {n} 名女生，现从中任选 2 人。已知选出的 2 人中至少有 1 名女生，"
                f"则选出的 2 人都是女生的概率为______。"
            )
            methods = [
                M("条件概率定义/缩小样本空间", "在“至少有 1 名女生”的条件样本空间中计数。",
                  [f"任选 2 人总数为 C({m + n},2)={total2}；全为男生 C({m},2)={math.comb(m, 2)}。",
                   f"至少 1 名女生的选法数为 {total2}-{math.comb(m, 2)}={at_least_one_girl}。",
                   f"其中 2 人都是女生有 C({n},2)={both_girls} 种，概率 P={both_girls}/{at_least_one_girl}={ans}。"],
                  ["条件概率的分母是“至少 1 名女生”的选法数，不是总数 C(m+n,2)。", "“都是女生”与“至少 1 名女生”是包含关系。"],
                  "条件概率与组合计数。"),
                M("约简公式法", "设 A=“至少 1 名女生”，B=“都是女生”，则 B⊂A，P(B|A)=P(B)/P(A)。",
                  [f"P(A)=1-C({m},2)/C({m + n},2)={fs(F(at_least_one_girl, total2))}。",
                   f"P(B)=C({n},2)/C({m + n},2)={fs(F(both_girls, total2))}。",
                   f"P(B|A)=P(B)/P(A)={ans}。"],
                  ["由于 B⊂A，所以 AB=B，P(AB)=P(B)，不要重复乘条件概率。"],
                  "条件概率公式。"),
                M("直接约分/补事件验证", "也可用 (n-1)/(2m+n-1) 的直接公式核对组合计算结果。",
                  [f"P=C({n},2)/[C({m + n},2)-C({m},2)]，化简为 ({n}×{n - 1})/(2×{m}×{n}+{n}×{n - 1})={ans}。",
                   "代回组合数验证分子分母与原比值一致。"],
                  ["化简时注意分母是 2mn+n(n-1)，不要漏项。"],
                  "公式化简与验证。"),
            ]
            yield fill(stem, ans, methods, stars=4)
            count += 1
            if count >= 100:
                return


@family("p5a_binom_dist_solve", "解答", "概率与统计")
def p5a_binom_dist_solve():
    probs = [F(1, 2), F(1, 3), F(2, 3), F(1, 4), F(3, 4), F(1, 5), F(2, 5), F(3, 5), F(4, 5)]
    count = 0
    for n in range(3, 9):
        for p in probs:
            q = 1 - p
            ex = n * p
            dx = n * p * q
            p_ge2 = 1 - (q ** n) - n * p * (q ** (n - 1))
            ans = (
                f"(1) E(X)={fs(ex)}，D(X)={fs(dx)}；"
                f"(2) P(X≥2)={fs(p_ge2)}。"
            )
            stem = (
                f"某次投篮测试中，每次投中的概率均为 {fs(p)}，各次投篮相互独立。"
                f"某人投篮 {n} 次，设投中的次数为 X。\n"
                f"(1) 求 X 的数学期望 E(X) 与方差 D(X)；\n"
                f"(2) 求 P(X≥2)。"
            )
            methods = [
                M("二项分布公式法", "由 X∼B(n,p) 直接使用 E(X)=np、D(X)=np(1-p)。",
                  [f"X∼B({n},{fs(p)})，所以 E(X)=np={n}×{fs(p)}={fs(ex)}。",
                   f"D(X)=np(1-p)={n}×{fs(p)}×{fs(q)}={fs(dx)}。",
                   f"P(X≥2)=1-P(X=0)-P(X=1)=1-{fs(q ** n)}-{n * p * q ** (n - 1)}={fs(p_ge2)}。"],
                  ["方差公式是 np(1-p)，不要写成 np；P(X≥2) 的反面是 X=0 或 1。"],
                  "二项分布的数字特征。"),
                M("概率公式逐项展开", "用 P(X=k)=C(n,k)p^k(1-p)^{n-k} 计算所需概率。",
                  [f"P(X=0)=(1-{fs(p)})^{n}={fs(q ** n)}，P(X=1)=C({n},1)×{fs(p)}×(1-{fs(p)})^{n - 1}={fs(n * p * q ** (n - 1))}。",
                   f"所以 P(X≥2)=1-{fs(q ** n)}-{fs(n * p * q ** (n - 1))}={fs(p_ge2)}。"],
                  ["各次独立同分布才能用二项分布公式；展开时注意 C(n,0)=1、C(n,1)=n。"],
                  "二项分布概率公式。"),
                M("补事件与检验法", "先求对立事件的概率，再用期望、方差的合理性检验。",
                  [f"对立事件为“至多投中 1 次”，概率为 P(X=0)+P(X=1)={fs(q ** n + n * p * q ** (n - 1))}。",
                   f"故 P(X≥2)={fs(p_ge2)}；同时 0<D(X)={fs(dx)}，E(X)={fs(ex)} 与 0≤X≤{n} 相符。"],
                  ["补事件的概率必须在 [0,1] 内；E(X) 与 D(X) 不能混淆。"],
                  "补事件法。"),
            ]
            yield solve(stem, ans, methods, stars=4)
            count += 1
            if count >= 60:
                return


@family("p5b_hypergeom_solve", "解答", "概率与统计")
def p5b_hypergeom_solve():
    count = 0
    for a in range(3, 17):
        for b in range(3, 17):
            den = math.comb(a + b, 3)
            ps = []
            for k in range(4):
                fav = math.comb(a, k) * math.comb(b, 3 - k)
                ps.append(F(fav, den))
            ex = F(3 * a, a + b)
            dx = F(3 * a * b * (a + b - 3), (a + b) ** 2 * (a + b - 1))
            dist = "，".join(f"P(X={k})={fs(ps[k])}" for k in range(4))
            ans = f"(1) {dist}；(2) E(X)={fs(ex)}，D(X)={fs(dx)}。"
            stem = (
                f"袋中有 {a} 个红球和 {b} 个白球，这些球除颜色外完全相同。现从中一次性随机摸出 3 个球，"
                f"用 X 表示摸出的红球个数。\n"
                f"(1) 求 X 的分布列；\n"
                f"(2) 求 X 的数学期望 E(X) 与方差 D(X)。"
            )
            methods = [
                M("超几何分布公式法", "X 服从超几何分布，P(X=k)=C(a,k)C(b,3-k)/C(a+b,3)。",
                  [f"总取法 C({a + b},3)={den}。",
                   f"依次计算 k=0,1,2,3：{dist}；检验各项之和为 1。",
                   f"E(X)=n·M/N=3×{a}/{a + b}={fs(ex)}，D(X)=n·M/N·(1-M/N)·(N-n)/(N-1)={fs(dx)}。"],
                  ["超几何分布是不放回抽取；方差公式中的修正因子是 (N-n)/(N-1)。"],
                  "超几何分布的分布列与数字特征。"),
                M("组合计数逐项法", "逐项计算 C(a,k)C(b,3-k)，再除以总组合数。",
                  [f"k=0 时 C({a},0)C({b},3)={math.comb(b, 3)}；k=1 时 C({a},1)C({b},2)={a * math.comb(b, 2)}；"
                   f"k=2 时 C({a},2)C({b},1)={math.comb(a, 2) * b}；k=3 时 C({a},3)={math.comb(a, 3)}。",
                   f"分别除以 {den} 得 {dist}；分子之和应等于 {den}：{den}。"],
                  ["k 的取值范围要满足 k≤3 且 3-k≤b；各概率之和必须为 1。"],
                  "古典概型计数。"),
                M("期望定义/公式检验法", "由 E(X)=Σ kP(X=k) 或超几何期望公式计算并检验。",
                  [f"E(X)=Σ k P(X=k)=3×{a}/{a + b}={fs(ex)}（与公式一致）。",
                   f"D(X)=Σ k²P(X=k)-[E(X)]²={fs(dx)}（也可用方差公式 n·M/N(1-M/N)(N-n)/(N-1) 得到）。"],
                  ["用定义计算方差时不要漏减 [E(X)]²；E(X) 应在 [0,3] 内。"],
                  "期望与方差公式。"),
            ]
            yield solve(stem, ans, methods, stars=4)
            count += 1
            if count >= 170:
                return


@family("p6a_linear_reg_solve", "解答", "概率与统计")
def p6a_linear_reg_solve():
    count = 0
    noise = [1, -2, 0, 2, -1]
    seen_y = set()
    for a0 in range(0, 5):
        for d in (1, 2):
            x = [a0 + i * d for i in range(5)]
            xbar = F(sum(x), 5)
            for m in range(1, 6):
                for c in range(0, 8):
                    for t in (1, 2):
                        y = [m * xi + c + t * noise[i] for i, xi in enumerate(x)]
                        key = (tuple(x), tuple(y))
                        if key in seen_y:
                            continue
                        seen_y.add(key)
                        ybar = F(sum(y), 5)
                        sxy = sum((F(xi) - xbar) * (F(yi) - ybar) for xi, yi in zip(x, y))
                        sxx = sum((F(xi) - xbar) ** 2 for xi in x)
                        slope = sxy / sxx
                        intercept = ybar - slope * xbar
                        x0 = a0 + 5 * d
                        pred = slope * x0 + intercept
                        table = "；".join(f"({xi},{yi})" for xi, yi in zip(x, y))
                        stem = (
                            f"某研究机构获得了一组样本数据：{table}。\n"
                            f"(1) 求 y 关于 x 的线性回归方程 ŷ=bx+a；\n"
                            f"(2) 根据所求方程预测 x={x0} 时的 y 值。"
                        )
                        ans = f"(1) ŷ={fs(slope)}x{'+' if intercept >= 0 else ''}{fs(intercept)}；(2) 当 x={x0} 时，ŷ={fs(pred)}。"
                        methods = [
                            M("最小二乘公式法", "用 b=Σ(x_i-x̄)(y_i-ȳ)/Σ(x_i-x̄)²，a=ȳ-bx̄ 求回归方程。",
                              [f"n=5，x̄={fs(xbar)}，ȳ={fs(ybar)}。",
                               f"Σ(x_i-x̄)²={fs(sxx)}，Σ(x_i-x̄)(y_i-ȳ)={fs(sxy)}。",
                               f"所以 b={fs(sxy)}/{fs(sxx)}={fs(slope)}，a={fs(ybar)}-{fs(slope)}×{fs(xbar)}={fs(intercept)}，回归方程为 ŷ={fs(slope)}x{'+' if intercept >= 0 else ''}{fs(intercept)}。",
                               f"当 x={x0} 时，ŷ={fs(pred)}。"],
                              ["公式中分子是乘积偏差之和，分母是 x 的偏差平方和；不要漏减均值。", "预测值代入回归方程计算，不要代入原始数据点。"],
                              "最小二乘估计。"),
                            M("中心化/表格计算法", "先算 x̄、ȳ，再列偏差表求 Σ(x_i-x̄)(y_i-ȳ) 与 Σ(x_i-x̄)²。",
                              [f"由数据计算 x̄={fs(xbar)}，ȳ={fs(ybar)}。",
                               f"代入偏差表：Σ(x_i-x̄)²={fs(sxx)}，Σ(x_i-x̄)(y_i-ȳ)={fs(sxy)}，故 b={fs(slope)}。",
                               f"由回归直线过样本中心点 (x̄,ȳ) 得 a={fs(intercept)}；预测 x={x0} 得 {fs(pred)}。"],
                              ["回归直线必过样本中心点 (x̄,ȳ)，可用它求截距 a。"],
                              "中心化计算。"),
                            M("残差/检验法", "求回归方程后，用残差平方和较小或数据趋势检验，并核对选项/结果。",
                              [f"斜率 b={fs(slope)} 为正/负与数据 x 增大时 y 的趋势一致。",
                               f"回归直线过 (x̄,ȳ)=({fs(xbar)},{fs(ybar)})；代入 x={x0} 得预测值 {fs(pred)}。",
                               "预测值应与原始 y 的取值范围相协调，且残差和为 0。"],
                              ["预测值不是实际值；线性回归方程只在样本范围内/附近较为可靠。"],
                              "结果检验。"),
                        ]
                        yield solve(stem, ans, methods, stars=4)
                        count += 1
                        if count >= 110:
                            return


@family("p6b_independence_solve", "解答", "概率与统计")
def p6b_independence_solve():
    count = 0
    for a in range(4, 11):
        for b in range(4, 11):
            for c in range(4, 11):
                for d in range(4, 11):
                    n = a + b + c + d
                    num = n * (a * d - b * c) ** 2
                    den = (a + b) * (c + d) * (a + c) * (b + d)
                    k2 = F(num, den)
                    has = k2 > F(3841, 1000)
                    k2_str = fs(k2)
                    k2_dec = f"{float(k2):.2f}"
                    ans = f"(1) K²={k2_str}≈{k2_dec}；(2) {'有' if has else '没有'}95%的把握认为喜欢运动与性别有关。"
                    stem = (
                        f"为了了解学生是否喜欢某项运动与性别的关系，随机调查了 {n} 名学生，得到如下列联表：\n"
                        f"喜欢运动：男生 {a} 人，女生 {c} 人；不喜欢运动：男生 {b} 人，女生 {d} 人。\n"
                        f"(1) 求 K² 的观测值；\n"
                        f"(2) 能否在犯错误的概率不超过 0.05 的前提下认为喜欢运动与性别有关？"
                    )
                    methods = [
                        M("独立性检验公式法", "先明确 2×2 列联表的四个数，再代入 K²=n(ad-bc)²/[(a+b)(c+d)(a+c)(b+d)]。",
                          [f"取 a={a}, b={b}, c={c}, d={d}，则 n={n}，ad-bc={a * d - b * c}。",
                           f"K²={n}×({a * d - b * c})²/[({a + b})({c + d})({a + c})({b + d})]={k2_str}≈{k2_dec}。",
                           f"与临界值 3.841 比较：{k2_str} {'>' if has else '≤'} 3.841，故{'有' if has else '没有'} 95% 的把握认为喜欢运动与性别有关。"],
                          ["公式中 (ad-bc) 要平方；四个分母因子别漏乘。", "K² 越大越有把握认为两分类变量有关，临界值 3.841 对应 95% 把握。"],
                          "独立性检验。"),
                        M("逐项计算/表格法", "先算行和、列和与 n，再分步代入公式避免算错。",
                          [f"行和：男生 {a + b}，女生 {c + d}；列和：喜欢 {a + c}，不喜欢 {b + d}；n={n}。",
                           f"K²={n}×({a * d - b * c})²/[{a + b}×{c + d}×{a + c}×{b + d}]={k2_str}。",
                           f"因为 {k2_str} {'>' if has else '≤'} 3.841，结论为{'有' if has else '没有'} 95% 的把握认为两者有关。"],
                          ["列联表的 a、b、c、d 位置要和公式对应（a、d 同向，b、c 反向）。"],
                          "分步计算。"),
                        M("临界值判定/反推法", "把算得的 K² 与 3.841 比较，并检查频率差异方向是否一致。",
                          [f"计算得 K²≈{k2_dec}；{'大于' if has else '不超过'}临界值 3.841。",
                           f"因此{'可以' if has else '不能'}在犯错误概率不超过 0.05 的前提下认为喜欢运动与性别有关。"],
                          ["结论表述要完整：不能把“没有把握”说成“两变量无关”，只是证据不足。"],
                          "独立性检验结论。"),
                    ]
                    yield solve(stem, ans, methods, stars=4)
                    count += 1
                    if count >= 90:
                        return


# ============================================================ 不等式


@family("u1_basic_ineq_single", "单选", "不等式")
def u1_basic_ineq_single():
    count = 0
    # 模式 0：ax+by=s，求 xy 最大值
    c0 = 0
    for s in range(2, 21):
        for a in range(1, 5):
            for b in range(1, 5):
                correct = fs(F(s * s, 4 * a * b))
                stem = f"已知 x>0，y>0，且 {_lin(a, b)}={s}，则 xy 的最大值为（ ）"
                cval = F(s * s, 4 * a * b)
                wrong = [
                    fs(cval + 1), fs(cval + 2), fs(cval / 2),
                    fs(F(s * s, 2 * a * b)),
                    fs(F(s * s, 4 * a)),
                    fs(F(s * s, 4 * b)),
                    fs(F(s * s, 2 * (a + b))),
                ]
                methods = [
                    M("基本不等式法", "对 ax 与 by 使用 AM-GM：ax+by≥2√(abxy)。",
                      [f"由 {_lin(a, b)}={s} 及基本不等式，{s}=ax+by≥2√({a * b}xy)。",
                       f"两边平方得 xy≤{correct}，等号当 ax=by={fs(F(s, 2))}，即 x={fs(F(s, 2 * a))}，y={fs(F(s, 2 * b))} 时取到。"],
                      ["使用基本不等式要求各项为正（x>0,y>0,a,b>0）；等号条件必须能同时满足。"],
                      "基本不等式求积的最大值。"),
                    M("代入消元/二次函数法", "由约束解出 y，代入 xy 得关于 x 的二次函数求最大值。",
                      [f"由 {_lin(a, b)}={s} 得 y=({s}-{a}x)/{b}（要求 x>0,y>0）。",
                       f"xy=x({s}-{a}x)/{b}=(-{a}x²+{s}x)/{b}，开口向下，对称轴 x={fs(F(s, 2 * a))}。",
                       f"代入得最大值 {correct}，此时 y={fs(F(s, 2 * b))}。"],
                      ["消元后要注意 x>0 及 y>0 对 x 范围的限制；最大值点必须在范围内。"],
                      "二次函数最值。"),
                    M("判别式/配方法检验", "把 xy=t 与线性约束联立，用判别式 Δ≥0 求 t 的最大值。",
                      [f"令 xy=t，则 ax 与 by 是方程的两项，由 (ax+by)²≥4ab·xy 得 {s * s}≥4{a * b}t。",
                       f"所以 t≤{correct}；当 x={fs(F(s, 2 * a))}，y={fs(F(s, 2 * b))} 时等号成立。"],
                      ["判别式法中要确认等号条件对应正数解 x,y>0。"],
                      "判别式/配方法。"),
                ]
                yield single(stem, correct, wrong, methods, stars=4, seed=hseed("u1a", s, a, b))
                count += 1
                c0 += 1
                if c0 >= 150:
                    break
            if c0 >= 150:
                break
        if c0 >= 150:
            break
    # 模式 1：x+y=s，求 1/x + k/y 最小值
    qs = [1, 2, 3, 4, 5]
    c1 = 0
    for s in range(2, 28):
        for q in qs:
            k = q * q
            correct = fs(F((1 + q) ** 2, s))
            stem = f"已知 x>0，y>0，且 x+y={s}，则 1/x+{k}/y 的最小值为（ ）"
            cval = F((1 + q) ** 2, s)
            wrong = [
                fs(cval + 1), fs(cval + 2), fs(cval / 2),
                fs(F(1 + k, s)),
                fs(F((1 + q) ** 2, s + 1)),
                fs(F((2 + q) ** 2, s)),
                fs(F(2 * q, s)),
            ]
            methods = [
                M("常数代换+基本不等式", "用 (x+y)(1/x+k/y) 展开，再用 AM-GM 求最小值。",
                  [f"因为 x+y={s}，所以 1/x+{k}/y=(x+y)(1/x+{k}/y)/{s}。",
                   f"展开得 (x+y)(1/x+{k}/y)=1+{k}+y/x+{k}x/y≥{1 + k}+2√{k}={1 + k + 2 * q}。",
                   f"所以原式≥{correct}，当 y/x={q}，即 x={fs(F(s, 1 + q))}，y={fs(F(s * q, 1 + q))} 时取等。"],
                  ["乘 1 的代换需要除以 s；AM-GM 的两项是 y/x 与 k x/y，等号条件 y/x=√k。"],
                  "常数代换与基本不等式。"),
                M("柯西不等式法", "由 (x+y)(1/x+k/y)≥(1+√k)² 直接得最小值。",
                  [f"由柯西不等式 (x+y)(1/x+{k}/y)≥(1+√{k})²=({1 + q})²。",
                   f"结合 x+y={s}，得 1/x+{k}/y≥{correct}。",
                   f"等号条件为 x:y=1:√k=1:{q}，结合和为 {s} 得 x={fs(F(s, 1 + q))}，y={fs(F(s * q, 1 + q))}。"],
                  ["柯西不等式取等条件是两项成比例，注意本题比例是 x:y=1:√k。"],
                  "柯西不等式。"),
                M("消元/判别式法", "令 x+y=s 消去 y，得关于 x 的有理函数，用均值或判别式求最值。",
                  [f"y={s}-x（0<x<{s}），原式=1/x+{k}/({s}-x)。",
                   f"通分后利用 {s}²≥4xy 型关系或求导可得最小值为 {correct}，等号在 x={fs(F(s, 1 + q))} 处取得。"],
                  ["消元后定义域为 0<x<s；要验证最值点落在定义域内。"],
                  "消元法。"),
            ]
            yield single(stem, correct, wrong, methods, stars=4, seed=hseed("u1b", s, q))
            count += 1
            c1 += 1
            if c1 >= 150 or count >= 300:
                return


@family("u2_quadratic_ineq_multi", "多选", "不等式")
def u2_quadratic_ineq_multi():
    count = 0
    for a in (-1, -2):
        for r1 in range(-5, 4):
            for r2 in range(r1 + 1, 6):
                b = -a * (r1 + r2)
                c = a * r1 * r2
                f1 = a + b + c
                stem = f"已知关于 x 的不等式 {_quad(a, b, c)}>0 的解集为 ({r1},{r2})，则下列结论正确的是（ ）"
                pool = [
                    ("a<0", True),
                    (f"b={b}", True),
                    (f"c={c}", True),
                    (f"a+b+c={f1}", True),
                    (f"不等式 ax²-bx+c>0 的解集为 ({-r2},{-r1})", True),
                    ("a>0", False),
                    (f"b={b + 1}", False),
                    (f"c={c + 1}", False),
                    (f"a+b+c={f1 + 1}", False),
                    (f"不等式 ax²-bx+c>0 的解集为 ({r1},{r2})", False),
                ]
                methods = [
                    M("根与系数关系法", "由二次不等式解集端点是对应方程的根，结合开口方向确定 a,b,c 关系。",
                      [f"解集为 ({r1},{r2}) 且不等式为“>0”，说明抛物线开口向下，即 a={a}<0。",
                       f"两根为 {r1}、{r2}，由韦达定理：-b/a={r1}+{r2}={r1 + r2}，c/a={r1}×{r2}={r1 * r2}。",
                       f"代入 a={a} 得 b={b}、c={c}；a+b+c={f1}，逐项核对选项。"],
                      ["“>0 的解集在两根之间”对应开口向下 a<0；不要漏判 a 的符号。", "b/a 的关系是 -(r1+r2)，不是 r1+r2。"],
                      "二次不等式与韦达定理。"),
                    M("因式分解/符号讨论法", "把 ax²+bx+c 写成 a(x-r1)(x-r2)，比较系数并讨论符号。",
                      [f"{_quad(a, b, c)}=({a})(x-{r1})(x-{r2})，因为解集为 ({r1},{r2}) 且取 >0，需 {a}<0。",
                       f"展开比较得 b={b}、c={c}；f(1)=a+b+c={f1}。",
                       "对于 ax²-bx+c>0，相当于把 x 换为 -x，解集变为 (-r2,-r1)。"],
                      ["把 x 换成 -x 时不等式方向不变，但区间端点都变号并交换左右端。"],
                      "因式分解与整体代换。"),
                    M("特殊值/端点检验法", "用解集端点代入方程根的关系，取特殊 x 值检验选项。",
                      [f"因为 x={r1} 和 x={r2} 是方程 {_quad(a, b, c)}=0 的两根，代入可解出 b、c。",
                       f"计算 f(1)={f1}、f(-1)={a - b + c}，以及对应方程的另一不等式解集，逐项判断。"],
                      ["选择题要把每个选项独立验证；注意选项中的区间是否将端点保留/交换。"],
                      "特殊值检验。"),
                ]
                raw = true_false_multi(stem, pool, seed=hseed("u2", a, r1, r2), methods=methods, stars=4)
                if raw is not None:
                    yield raw
                    count += 1
                    if count >= 120:
                        return


@family("u3a_basic_ineq_fill", "填空", "不等式")
def u3a_basic_ineq_fill():
    count = 0
    qs = [2, 3, 4, 5, 6]
    for s in range(2, 31):
        for q in qs:
            k = q * q
            ans = fs(F((1 + q) ** 2, s))
            stem = f"已知 x>0，y>0，且 x+y={s}，则 1/x+{k}/y 的最小值为______。"
            methods = [
                M("常数代换法", "把 1/x+k/y 乘以 (x+y)/s 后展开，再用 AM-GM。",
                  [f"1/x+{k}/y=[(x+y)(1/x+{k}/y)]/{s}。",
                   f"展开得 [1+{k}+y/x+{k}x/y]/{s}≥[{1 + k}+2√{k}]/{s}={ans}。",
                   f"等号当 y/x={q}，结合 x+y={s} 得 x={fs(F(s, 1 + q))}，y={fs(F(s * q, 1 + q))}。"],
                  ["常数代换后要除以 s；AM-GM 两项的等号条件为 y/x=q。"],
                  "基本不等式常数代换。"),
                M("柯西不等式法", "直接用 (x+y)(1/x+k/y)≥(1+√k)²。",
                  [f"(x+y)(1/x+{k}/y)≥(1+{q})²={((1 + q) ** 2)}。",
                   f"除以 x+y={s} 得最小值 {ans}；等号在 x:y=1:{q} 时成立。"],
                  ["柯西不等式中两括号的项要对应；等号条件比例是 1:q。"],
                  "柯西不等式。"),
                M("消元求导/判别式法", "令 y=s-x，转化为一元函数求最小值并验证。",
                  [f"y={s}-x，原式=1/x+{k}/({s}-x)（0<x<{s}）。",
                   f"求导或通分后用判别式可求得最小值 {ans}，在 x={fs(F(s, 1 + q))} 处取得。"],
                  ["不要忘记定义域 0<x<s；等号点必须在区间内。"],
                  "消元法。"),
            ]
            yield fill(stem, ans, methods, stars=4)
            count += 1
            if count >= 130:
                return


@family("u3b_hold_fill", "填空", "不等式")
def u3b_hold_fill():
    count = 0
    for q in range(1, 9):
        c = q * q
        for L in range(1, 13):
            for U in range(L + 1, 17):
                if L <= q <= U:
                    ans = str(2 * q)
                elif q < L:
                    ans = fs(F(L * L + c, L))
                else:
                    ans = fs(F(U * U + c, U))
                stem = (
                    f"对任意 x∈[{L},{U}]，不等式 x²-mx+{c}≥0 恒成立，则实数 m 的最大值为______。"
                )
                methods = [
                    M("分离参数法", "因为 x>0，把不等式变形为 m≤x+c/x 恒成立，转化为求右侧最小值。",
                      [f"x∈[{L},{U}]⊂(0,+∞)，由 x²-mx+{c}≥0 得 m≤x+{c}/x。",
                       f"所以 m≤min_{{x∈[{L},{U}]}} (x+{c}/x)；计算该最小值（见下）得 {ans}，故 m 的最大值为 {ans}。"],
                      ["除以 x 时要注意 x 为正；恒成立问题中 m≤f(x) 恒成立等价于 m≤f(x)_min。"],
                      "分离参数与恒成立。"),
                    M("对勾函数单调性法", "函数 g(x)=x+c/x 在 (0,√c] 递减、[√c,+∞) 递增。",
                      [f"c={c}，√c={q}；区间为 [{L},{U}]。",
                       (f"因为 √c={q}∈[{L},{U}]，最小值在 x={q} 处取得，g({q})=2×{q}={2 * q}。" if L <= q <= U else
                        f"因为 √c={q}<{L}，g(x) 在 [{L},{U}] 上递增，最小值 g({L})={L}+{c}/{L}={fs(F(L * L + c, L))}。" if q < L else
                        f"因为 √c={q}>{U}，g(x) 在 [{L},{U}] 上递减，最小值 g({U})={U}+{c}/{U}={fs(F(U * U + c, U))}。"),
                       f"所以 m 的最大值为 {ans}。"],
                      ["对勾函数的拐点是 x=√c；只有当 √c 在区间内时最小值才是 2√c，否则取端点。"],
                      "对勾函数最值。"),
                    M("端点/均值不等式检验", "先比较端点函数值与 2√c，确认最小值位置后再取 m 的上界。",
                      [f"g({L})={fs(F(L * L + c, L))}，g({U})={fs(F(U * U + c, U))}，2√c={2 * q}。",
                       f"三者的最小值为 {ans}，即 g(x) 在区间上的最小值；因此 m≤{ans}，最大值为 {ans}。"],
                      ["最小值是三者中实际取到的那个；要结合区间是否包含 √c 判断。"],
                      "端点与均值检验。"),
                ]
                yield fill(stem, ans, methods, stars=4)
                count += 1
                if count >= 90:
                    return


@family("u4_ineq_solve", "解答", "不等式")
def u4_ineq_solve():
    count = 0
    for a in (1, 4):
        for k in (1, 4):
            r = int(math.isqrt(a * k))
            for s in range(3, 41):
                xy_max = fs(F(s * s, 4 * a))
                min_val = fs(F((1 + r) ** 2, s))
                x_eq = fs(F(s, 1 + r))
                y_eq = fs(F(s * r, a * (1 + r)))
                stem = (
                    f"已知 x>0，y>0，且 x+{a}y={s}。\n"
                    f"(1) 求 xy 的最大值；\n"
                    f"(2) 求 1/x+{k}/y 的最小值。"
                )
                ans = f"(1) xy 的最大值为 {xy_max}；(2) 1/x+{k}/y 的最小值为 {min_val}。"
                methods = [
                    M("基本不等式法", "对和式使用 AM-GM，对倒数和用常数代换或柯西不等式。",
                      [f"(1) 由 x+{a}y={s} 及 AM-GM：{s}≥2√({a}xy)，所以 xy≤{xy_max}，等号当 x={a}y={s}/2，即 x={fs(F(s, 2))}，y={fs(F(s, 2 * a))}。",
                       f"(2) 由柯西不等式 (x+{a}y)(1/x+{k}/y)≥(1+√({a}·{k}))²=({1 + r})²。",
                       f"结合 x+{a}y={s}，得 1/x+{k}/y≥{min_val}；等号当 x:y=1:√({k}/{a})，即 x={x_eq}，y={y_eq} 时取得。"],
                      ["(1) 中 AM-GM 的两项是 x 与 ay；等号条件 x=ay 要结合约束求具体值。", "(2) 柯西不等式取等条件是 x 与 ay 的比对应 1 与 √k 的比，不要写反。"],
                      "基本不等式与柯西不等式。"),
                    M("常数代换/展开法", "把 (2) 乘以 (x+ay)/s 后展开，用 AM-GM 求最小值。",
                      [f"(2) 1/x+{k}/y=[(x+{a}y)(1/x+{k}/y)]/{s}。",
                       f"展开得 [1+{a * k}+{a}y/x+{k}x/y]/{s}≥[1+{a * k}+2√({a * k})]/{s}=({1 + r})²/{s}={min_val}。",
                       f"等号当 {a}y/x=√({a * k})，即 y/x={fs(F(r, a))} 时成立，结合约束得 x={x_eq}，y={y_eq}。"],
                      ["展开时 y/x 与 x/y 的系数分别是 a 与 k，乘积为 ak；不要漏 a 或 k。"],
                      "常数代换。"),
                    M("消元/判别式法", "用约束消去 y，转化为一元函数并用二次方程判别式或均值不等式求最值。",
                      [f"(1) 由 y=({s}-x)/{a}（0<x<{s}），xy=x({s}-x)/{a}，二次函数最大值为 {xy_max}。",
                       f"(2) 消元后 1/x+{k}/({a}({s}-x))，通分整理为关于 x 的分式，利用均值不等式或判别式得最小值 {min_val}，在 x={x_eq} 处取得。"],
                      ["消元后 x 的范围为 0<x<s；还要检查对应 y>0。"],
                      "消元与二次函数。"),
                ]
                yield solve(stem, ans, methods, stars=4)
                count += 1
                if count >= 155:
                    return