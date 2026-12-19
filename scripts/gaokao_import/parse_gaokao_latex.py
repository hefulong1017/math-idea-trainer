# -*- coding: utf-8 -*-
"""解析 LightYourJourney/gaokao-math-latex（CC BY 4.0）2016-2026 高考真题 Markdown。
输出结构化候选题，供题库替换/导入使用。运行于 D:\math-idea-trainer-test。
"""
import json
import re
from pathlib import Path
from collections import Counter

REPO_ROOT = Path(r"D:\math-idea-trainer-test\gaokao_repo")
MD_DIR = REPO_ROOT / "md"

KNOWLEDGE = [
    "函数与导数", "数列", "三角与解三角形", "平面向量", "立体几何",
    "解析几何", "概率与统计", "不等式", "复数", "集合与逻辑",
]

# ---------------------------------------------------------------------------
# 基础清洗
# ---------------------------------------------------------------------------
MATH_MASK_RE = re.compile(r"\$\$[\s\S]+?\$\$|\\\[[\s\S]+?\\\]|\\\([\s\S]+?\\\)|\$[^$\n]+?\$")


def clean_markdown(text: str) -> str:
    """只清洗数学片段之外的 Markdown，避免把 TeX 里的 **、|、* 等误删。"""
    if not text:
        return ""
    s = text.replace("\r\n", "\n")
    # 先把数学片段整体占位保护
    math_holder: list[str] = []

    def _mask(mm):
        math_holder.append(mm.group(0))
        return f"\uE900{len(math_holder) - 1}\uE901"

    s = MATH_MASK_RE.sub(_mask, s)
    s = re.sub(r"\\Needspace\{[^{}]*\}", "", s)
    s = re.sub(r"\\(?:newpage|clearpage|noindent|centering)\b", "", s)
    s = re.sub(r"\\(?:vspace|hspace)\{[^{}]*\}", "", s)
    # 图片引用整行删除
    s = re.sub(r"^.*!\[[^\]]*\]\([^)]*\).*$", "", s, flags=re.M)
    s = re.sub(r"^.*\[(?:题图|第\s*\d+\s*题[^\]]*)\]\([^)]*\).*$", "", s, flags=re.M)
    # markdown 链接保留文字
    s = re.sub(r"\[([^\]]+)\]\((?:[^()]+)\)", r"\1", s)
    # 粗体；数学片段已被占位，所以不会误伤 \tag{$**$} 等 TeX
    s = s.replace("**", "")
    # 行内代码
    s = s.replace("`", "")
    # 引用块
    s = re.sub(r"^\s*>\s?", "", s, flags=re.M)
    # 分隔线
    s = re.sub(r"^\s*[-*_]{3,}\s*$", "", s, flags=re.M)
    # 标题行去掉井号
    s = re.sub(r"^\s*#{1,6}\s*", "", s, flags=re.M)
    # Markdown 无序列表符号（选项/步骤）
    s = re.sub(r"^[ \t]*[-*+]\s+", "", s, flags=re.M)
    # Markdown 表格（数学已被占位，单元格内的 | 不会误切）：转为逐行「表头 ｜ 值」
    raw_lines = s.split("\n")
    tbl_out = []
    i = 0
    sep_re = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)+\|?\s*$")
    while i < len(raw_lines):
        if i + 1 < len(raw_lines) and "|" in raw_lines[i] and sep_re.match(raw_lines[i + 1]):
            def cells_of(ln: str):
                t = ln.strip().strip("|")
                return [c.strip() for c in t.split("|")]
            header = cells_of(raw_lines[i])
            tbl_out.append(" ｜ ".join(c for c in header if c))
            j = i + 2
            while j < len(raw_lines) and "|" in raw_lines[j] and raw_lines[j].strip():
                row = cells_of(raw_lines[j])
                tbl_out.append(" ｜ ".join(c for c in row if c))
                j += 1
            tbl_out.append("")
            i = j
        else:
            tbl_out.append(raw_lines[i])
            i += 1
    s = "\n".join(tbl_out)
    # 还原数学片段
    s = re.sub(r"\uE900(\d+)\uE901", lambda mm: math_holder[int(mm.group(1))], s)
    # 压缩 3 个以上空行为 2 个
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


def norm_inline_ws(s: str) -> str:
    """题干/选项单段内的换行与多余空白压成单空格（保留 TeX 内部空白）。"""
    s = re.sub(r"[ \t\u3000]+", " ", s)
    s = re.sub(r"\s*\n\s*", " ", s)
    return s.strip()


# ---------------------------------------------------------------------------
# 选项解析
# ---------------------------------------------------------------------------
OPT_DOT_RE = re.compile(r"(^|[\n\r\s\u3000])([A-D])\s*[．.、]\s*")
OPT_PAREN_RE = re.compile(r"(^|[\n\r\s\u3000])[（(]\s*([A-D])\s*[）)]\s*")


def parse_options(stem_raw: str):
    """从题干文本中拆出 A-D 选项，返回 (题干, options) 或 None。"""
    best = None
    for rx, style in ((OPT_DOT_RE, "dot"), (OPT_PAREN_RE, "paren")):
        matches = list(rx.finditer(stem_raw))
        # 找最早的 A 且后面依次有 B,C,D
        for idx, m in enumerate(matches):
            if m.group(2) != "A":
                continue
            seq = [("A", m)]
            want = ["B", "C", "D"]
            j = idx + 1
            k = 0
            for mm in matches[idx + 1:]:
                if k < 3 and mm.group(2) == want[k]:
                    seq.append((want[k], mm))
                    k += 1
                    j += 1
            if len(seq) == 4:
                best = (style, [(lab, mm, mm.start() + len(mm.group(1))) for lab, mm in seq], m.start() + len(m.group(1)))
                break
        if best:
            break
    if not best:
        return None
    style, seq, pos_a = best
    stem = stem_raw[:pos_a].strip()
    opts = []
    for i, (lab, m, _mstart) in enumerate(seq):
        start = m.end()
        end = seq[i + 1][2] if i + 1 < len(seq) else len(stem_raw)
        content = norm_inline_ws(stem_raw[start:end])
        content = content.strip(" \u3000；;，,")
        opts.append(f"{lab}. {content}")
    if any(not re.sub(r"^[A-D]\.\s*", "", o).strip() for o in opts):
        return None
    return stem, opts


# ---------------------------------------------------------------------------
# 解析单个 Markdown 文件
# ---------------------------------------------------------------------------
def split_frontmatter(text: str):
    fm = {}
    if text.startswith("---"):
        m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
        if m:
            for ln in m.group(1).splitlines():
                if ":" in ln:
                    k, v = ln.split(":", 1)
                    fm[k.strip()] = v.strip()
            text = text[m.end():]
    return fm, text


def paper_info_from_file(fname: str, fm: dict, html_url: str):
    year = int(fm.get("year") or fname[:4])
    # fname: 2016_2016_数学真题_上海文_含解析.md
    m = re.match(r"^\d{4}_\d{4}_数学真题_(.+?)_含解析\.md$", fname)
    if m:
        label = m.group(1)
    elif re.match(r"^\d{4}_\d{4}_数学真题_含解析\.md$", fname):
        label = "新高考1"  # 2021-2026 无卷别名的“数学真题”文件即全国1卷/新高考I卷
    else:
        label = fname
    title = re.sub(r"[（(][^（）()]*(?:解析正文|解析|答案要点)[^（）()]*[）)]\s*$", "", fm.get("title", "")).strip()
    if not title:
        title = f"{year} 年 {label} 高考真题"
    # 去掉标题末尾的“真题”装饰前保留自然
    # 地区口径
    probe = title + " " + label + " " + fm.get("卷种", "") + " " + fm.get("卷别", "")
    region = "全国"
    if "春季" in probe and "上海" in probe:
        region = "上海"
    elif "新高考" in probe and ("II" in probe or "Ⅱ" in probe or "2" in probe):
        region = "新高考Ⅱ卷"
    elif "新高考" in probe and ("I" in probe or "Ⅰ" in probe or "1" in probe):
        region = "新高考Ⅰ卷"
    elif "甲" in probe:
        region = "全国甲卷"
    elif "乙" in probe:
        region = "全国乙卷"
    elif "全国" in probe and ("Ⅲ" in probe or "III" in probe or "全国3" in probe or "全国 3" in probe):
        region = "全国Ⅲ卷"
    elif "全国" in probe and ("Ⅱ" in probe or "II" in probe or "全国2" in probe or "全国 2" in probe):
        region = "全国Ⅱ卷"
    elif "全国" in probe and ("Ⅰ" in probe or "全国1" in probe or "全国 1" in probe):
        region = "全国Ⅰ卷"
    elif "北京" in probe:
        region = "北京"
    elif "上海" in probe:
        region = "上海"
    elif "天津" in probe:
        region = "天津"
    elif "浙江" in probe:
        region = "浙江"
    elif "江苏" in probe:
        region = "江苏"
    elif "山东" in probe:
        region = "山东"
    elif "四川" in probe:
        region = "四川"
    # 若标题只写“全国卷”而文件名是 _文/_理，按全国Ⅰ卷处理（该批文件为全国Ⅰ卷）
    if region == "全国" and label in {"文", "理"}:
        region = "全国Ⅰ卷"
    if region == "全国" and label.startswith("全国"):
        region = label
    if label == "新高考1" and year >= 2023:
        region = "新课标Ⅰ卷"
    if "回忆版" in label:
        region = "北京"
    # 考试名称：避免“高考高考数学真题”
    if "高考" not in title:
        exam = title.replace("数学真题", "高考数学真题")
        if "高考" not in exam:
            exam = exam + "（高考真题）"
    else:
        exam = title
    exam = exam.replace("高考数学真题·", "高考数学真题·")
    return year, label, region, exam


SLUG_MAP = {
    "全国1理": "n1l", "全国1文": "n1w", "全国2理": "n2l", "全国2文": "n2w",
    "全国3理": "n3l", "全国3文": "n3w", "全国Ⅰ卷理": "n1l", "全国Ⅰ卷文": "n1w",
    "全国甲理": "jial", "全国甲文": "jiaw", "全国乙理": "yil", "全国乙文": "yiw",
    "北京理": "bjl", "北京文": "bjw", "北京卷理": "bjl", "北京卷文": "bjw", "北京": "bj",
    "上海理": "shl", "上海文": "shw", "上海": "sh", "春季上海": "shspring",
    "天津理": "tjl", "天津文": "tjw", "天津卷理": "tjl", "天津卷文": "tjw", "天津": "tj",
    "浙江理": "zjl", "浙江文": "zjw", "浙江": "zj", "江苏": "js",
    "山东理": "sdl", "山东文": "sdw", "四川理": "scl", "四川文": "scw",
    "新高考1": "xg1", "新高考I": "xg1", "新高考Ⅰ": "xg1", "新高考Ⅱ": "xg2", "新高考2": "xg2",
    "文": "n1w", "理": "n1l", "全国1": "xg1", "北京回忆版": "bj",
}


def paper_slug(label: str) -> str:
    if label in SLUG_MAP:
        return SLUG_MAP[label]
    # 兜底：逐字符映射常用字
    cmap = {"全国": "n", "新高考": "xg", "北京": "bj", "上海": "sh", "天津": "tj",
            "浙江": "zj", "江苏": "js", "山东": "sd", "四川": "sc", "春季": "spring",
            "文": "w", "理": "l", "甲": "jia", "乙": "yi", "Ⅰ": "1", "Ⅱ": "2", "Ⅲ": "3",
            "1": "1", "2": "2", "3": "3"}
    out = label
    for k in sorted(cmap, key=len, reverse=True):
        out = out.replace(k, cmap[k])
    out = re.sub(r"[^A-Za-z0-9]+", "", out)
    return out.lower() or "paper"


def classify_section(sec: str):
    if "选考" in sec:
        return "skip"
    if "多选" in sec:
        return "多选"
    if "单选" in sec:
        return "单选"
    if "填空" in sec:
        return "填空"
    if "解答" in sec:
        return "解答"
    if "选择" in sec:
        return "choice_or_multi"
    return ""


FILL_RE = re.compile(r"\\underline\{(?:\\q?quad|\\hspace\{[^{}]*\}|_|\s)*\}|_{3,}|（\s*）\s*$|\(\s*\)\s*$")


def extract_answer_lines(block: str):
    return re.findall(r"^\s*\*\*(答案[^*\n]*?)\*\*\s*$", block, flags=re.M)


def parse_block(block: str, sec: str, number: int):
    stats = Counter()
    m = re.search(r"\*\*题目\*\*[：:]?\s*(.*?)\s*\*\*解析\*\*\s*(.*?)(?=\n\s*\*\*答案|\Z)", block, flags=re.S)
    if not m:
        return None, Counter({"no_pattern": 1})
    stem_raw = m.group(1).strip()
    stem_raw = re.sub(r"^\s*[（(\[]\s*(?:源\s*PDF\s*)?第\s*\d+\s*页\s*[）)\]]\s*[：:]?\s*", "", stem_raw)
    stem_raw = re.sub(r"^\s*[（(]\s*\d+\s*分\s*[）)]\s*[：:]?\s*", "", stem_raw)
    sol_raw = m.group(2).strip()
    ans_lines = extract_answer_lines(block)
    if not stem_raw:
        stats["no_stem"] += 1; return None, stats
    if not sol_raw:
        stats["no_sol"] += 1; return None, stats
    if not ans_lines:
        stats["no_ans"] += 1; return None, stats
    if re.search(r"选修\s*[45]|选考|坐标系与参数方程|不等式选讲", stem_raw[:160]):
        stats["skip_elective"] += 1; return None, stats
    if re.search(r"!\[|\[(?:题图|第\s*\d+\s*题[^\]]*)\]\(|figures/", stem_raw):
        stats["figure_ref"] += 1; return None, stats
    if re.search(r"如图|见图|图所示|图\s*[123１-９]|图中|题图|图形选项|函数图象选项|图象大致|图像大致|大致为|大致是|函数图象的选项|函数图像的选项", stem_raw):
        stats["needs_figure"] += 1; return None, stats

    sec_type = classify_section(sec)
    if sec_type == "skip":
        stats["skip_elective"] += 1; return None, stats

    # 先清洗题干（保持换行以便解析选项）
    stem_clean_raw = clean_markdown(stem_raw)
    parsed_opts = parse_options(stem_clean_raw)

    # 判定题型
    if parsed_opts:
        stem_body, options = parsed_opts
        qtype = "多选" if sec_type == "多选" else "单选"
    else:
        stem_body = norm_inline_ws(stem_clean_raw)
        options = []
        if sec_type in ("填空", "解答"):
            qtype = sec_type
        elif sec_type in ("单选", "多选"):
            stats["choice_no_opts"] += 1; return None, stats
        else:
            # 无章节标题：按题干判断填空/解答
            if FILL_RE.search(stem_clean_raw):
                qtype = "填空"
            else:
                qtype = "解答"

    # 答案
    answer_raw_lines = []
    for ln in ans_lines:
        answer_raw_lines.append(ln.strip())
    if qtype in ("单选", "多选"):
        first = re.sub(r"^答案\s*[：:]\s*", "", answer_raw_lines[0]).strip()
        # 提取首段选项字母
        mm = re.match(r"^[（(]?([A-D](?:\s*[、,，]?\s*[A-D])*)[）)]?", first)
        if not mm:
            stats["choice_ans_parse"] += 1; return None, stats
        letters = re.findall(r"[A-D]", mm.group(1))
        uniq = []
        for c in letters:
            if c not in uniq:
                uniq.append(c)
        uniq.sort()
        answer = "".join(uniq)
        if len(uniq) >= 2 and qtype == "单选":
            qtype = "多选"
    else:
        parts = []
        for ln in answer_raw_lines:
            mm = re.match(r"^答案\s*(（[^）]*）)?\s*[：:]\s*(.*)$", ln)
            if mm:
                sub = (mm.group(1) or "").strip()
                val = mm.group(2).strip()
                if sub:
                    parts.append(f"{sub}{val}")
                else:
                    parts.append(val)
        answer = "；".join(p for p in parts if p).strip()
        # 纯“见解析版”保留但改成可读
        answer = answer.replace("见解析版", "见解析")
    if not answer:
        stats["empty_answer"] += 1; return None, stats
    if qtype in ("单选", "多选"):
        if len(options) < 4:
            stats["options_lt4"] += 1; return None, stats

    # 解析清洗
    sol_clean = clean_markdown(sol_raw)
    if len(sol_clean) < 30:
        stats["sol_too_short"] += 1; return None, stats
    if "](" in sol_clean or "![" in sol_clean:
        stats["md_link_leftover"] += 1; return None, stats
    # 删除解析里残留的“答案：”重复行（有些解析正文开头也写了答案）
    sol_clean = re.sub(r"^\s*答案[：:].*$\n?", lambda mm: mm.group(0) if len(mm.group(0)) > 40 else "", sol_clean, flags=re.M).strip()
    if not sol_clean:
        stats["sol_empty_after_clean"] += 1; return None, stats

    # 易错点/提醒提取
    pitfalls = []
    for para in re.split(r"\n{2,}", sol_clean):
        p = para.strip()
        if re.match(r"^(?:【)?(?:易错点|易错提醒|注意|提醒|误区|坑点|关键提醒|常见错误|【警示】)", p):
            txt = re.sub(r"\s+", " ", p)
            if len(txt) > 220:
                txt = txt[:217] + "…"
            pitfalls.append(txt)
    if len(pitfalls) > 4:
        pitfalls = pitfalls[:4]

    steps = split_steps(sol_clean)
    return {
        "number": number,
        "type": qtype,
        "stem": stem_body.strip(),
        "options": options,
        "answer": answer,
        "solution": sol_clean,
        "steps": steps,
        "pitfalls": pitfalls,
        "sec": sec,
        "raw_len": len(block),
    }, stats


def split_steps(sol: str, max_steps: int = 7):
    blocks = [b.strip() for b in re.split(r"\n{2,}", sol) if b.strip()]
    if not blocks:
        return []
    # 过滤纯分隔/装饰块
    blocks = [b for b in blocks if not re.fullmatch(r"[-—=*_~·\s]{2,}", b)]
    if len(blocks) <= max_steps:
        return blocks
    # 合并相邻短块，使块数约 <= max_steps
    target = max_steps
    total = sum(len(b) for b in blocks)
    limit = max(160, total / target * 1.35)
    out, cur = [], ""
    for b in blocks:
        if not cur:
            cur = b
        elif len(cur) + len(b) + 2 <= limit and len(out) < target - 1:
            cur = cur + "\n\n" + b
        else:
            out.append(cur)
            cur = b
    if cur:
        out.append(cur)
    if len(out) > max_steps:
        # 超长则后半部分合并
        head = out[:max_steps - 1]
        tail = "\n\n".join(out[max_steps - 1:])
        out = head + [tail]
    return out


def _score_text(text: str):
    scores = Counter()

    def add(tag, pattern, weight=1.0, count_all=True):
        hits = re.findall(pattern, text or "", flags=re.I)
        if hits:
            n = min(len(hits), 5) if count_all else 1
            scores[tag] += weight * n

    add("复数", r"复数|虚部|实部|共轭复数|虚数单位|\\mathrm\{\s*i\s*\}|\\mathrm\s+i|z\s*=\s*[^，。；\n]{0,24}(?:\\mathrm\{?\s*i|i\b)|z\s*=\s*\\", 4.0)
    add("集合与逻辑", r"集合|交集|并集|补集|全集|充分不必要|必要不充分|充要条件|充分条件|必要条件|全称量词|存在量词|命题的否定|常用逻辑|逻辑用语|子集|真子集", 3.5)
    add("平面向量", r"向量|\\vec\{|\\overrightarrow\{|数量积|投影向量|共线向量|向量共线|基底", 3.5)
    add("数列", r"数列|等差|等比|前\s*\$?n\$?\s*项和|S_\{?n\}?|a_\{?n\}?|a_\{?n(?:\+|\-|·|,|\})|递推|通项公式|公差|公比|裂项|错位相减", 3.0)
    add("三角与解三角形", r"三角函数|解三角形|△\s*ABC|\\triangle\s*ABC|三角形\s*\$?ABC|\\sin|\\cos|\\tan|正弦定理|余弦定理|最小正周期|图象变换|辅助角|内角\s*\$?[ABC]", 2.6)
    add("立体几何", r"棱柱|棱锥|棱台|圆柱|圆锥|圆台|外接球|内切球|三视图|直观图|二面角|异面直线|线面角|面面角|几何体|体积|表面积|侧面积|母线|展开图|球体|球的|平面\s*\$?[αβγABC]", 3.0)
    add("解析几何", r"椭圆|双曲线|抛物线|离心率|准线|渐近线|焦点|圆的方程|弦长|中点弦|韦达定理|轨迹方程|轨迹\s*[CE]?|斜率|坐标原点|直角坐标系|曲线\s*\$?[CE]?\s*[:：]|直线\s*\$?[lL]\s*[:：]|与圆|圆的切线|圆上|圆心", 2.6)
    add("概率与统计", r"概率|随机变量|分布列|数学期望|方差|均值|中位数|众数|样本|频率|回归方程|独立性检验|列联表|二项分布|正态分布|超几何分布|成对数据|抽样|平均数|标准差|统计", 3.0)
    add("函数与导数", r"函数|导数|单调递增|单调递减|单调区间|极大值|极小值|极值点|极值|切线|零点|定义域|值域|奇函数|偶函数|周期|\\ln|\\log|e\^|f\s*'\s*\(|f\^\{?\\prime|对勾函数|幂函数|指数函数|对数函数", 2.4)
    add("不等式", r"不等式|基本不等式|均值不等式|柯西不等式|解集|恒成立|能成立|取值范围|最小值|最大值", 1.4)

    if re.search(r"f\s*\(\s*x\s*\)|f\s*'\s*\(\s*x\s*\)|函数\s*\$?f", text or ""):
        scores["函数与导数"] += 3.0
    if re.search(r"椭圆|双曲线|抛物线", text or ""):
        scores["解析几何"] += 3.0
    if re.search(r"数列\s*\$?\\?\{?a_|数列\s*\$?\\?\{?b_|等差|等比", text or ""):
        scores["数列"] += 3.0
    if re.search(r"△\s*ABC|\\triangle\s*ABC|三角形\s*\$?ABC", text or ""):
        scores["三角与解三角形"] += 3.5
    if re.search(r"棱柱|棱锥|圆柱|圆锥|球|二面角|异面直线|线面角|空间", text or ""):
        scores["立体几何"] += 2.5
    if re.search(r"集合\s*\$?[A-Z]|A\s*[∩∪]\s*B|M\s*[∩∪]\s*N|∁|\\complement", text or ""):
        scores["集合与逻辑"] += 3.5
    return scores


def classify_knowledge(stem: str, sol: str = ""):
    stem_scores = _score_text(stem or "")
    sol_scores = _score_text((sol or "")[:1500])
    scores = Counter(stem_scores)
    for k, v in sol_scores.items():
        scores[k] += v * 0.12
    if not any(v > 0.5 for v in stem_scores.values()) and sol_scores:
        scores = Counter({k: v * 0.2 for k, v in sol_scores.items()})
    if not scores:
        return ["函数与导数"]
    ranked = [k for k, _ in scores.most_common()]
    top = ranked[0]
    chosen = [top]
    for k in ranked[1:3]:
        if scores[k] >= max(2.0, scores[top] * 0.55) and len(chosen) < 2:
            chosen.append(k)
    return [k for k in chosen if k in KNOWLEDGE] or ["函数与导数"]


def parse_paper(fname: str, html_url: str):
    text = (MD_DIR / fname).read_text(encoding="utf-8")
    fm, body = split_frontmatter(text)
    year, label, region, exam = paper_info_from_file(fname, fm, html_url)
    slug = paper_slug(label)
    # 按 ## 切章节
    parts = re.split(r"(^##\s+.*$)", body, flags=re.M)
    sec = ""
    questions = []
    stats = Counter()
    for part in parts:
        if part.startswith("## "):
            sec = part.strip("# ").strip()
            continue
        pieces = re.split(r"(^###\s+第\s*(\d+)\s*题[^\n]*$)", part, flags=re.M)
        for i in range(1, len(pieces), 3):
            num = int(pieces[i + 1])
            block = pieces[i + 2].strip()
            q, st = parse_block(block, sec, num)
            stats.update(st)
            if q:
                q.update({
                    "id": f"gk-{year}-{slug}-{num:02d}",
                    "year": year,
                    "region": region,
                    "exam": exam,
                    "paper_label": label,
                    "paper_file": fname,
                    "source_url": html_url,
                    "section": sec,
                })
                questions.append(q)
    return questions, stats, {"file": fname, "year": year, "label": label, "region": region, "exam": exam, "slug": slug}


def main():
    idx = json.loads((REPO_ROOT / "files_index.json").read_text(encoding="utf-8"))
    by_local = {}
    for x in idx:
        fname = f"{x['year']}_{x['name']}"
        by_local[fname] = x.get("html_url") or ""
    all_q = []
    all_stats = Counter()
    papers = []
    for f in sorted(MD_DIR.iterdir()):
        qs, st, info = parse_paper(f.name, by_local.get(f.name, ""))
        all_stats.update(st)
        all_q.extend(qs)
        info["parsed"] = len(qs)
        papers.append(info)
    print("papers", len(papers), "parsed questions", len(all_q))
    print("skip stats", all_stats)
    print("types", Counter(q["type"] for q in all_q))
    print("years", sorted(Counter(q["year"] for q in all_q).items()))
    print("regions", Counter(q["region"] for q in all_q).most_common())
    print("knowledge", Counter(k for q in all_q for k in classify_knowledge(q["stem"], q["solution"])).most_common())
    # 保存全部解析结果（含知识标签）
    for q in all_q:
        q["knowledge"] = classify_knowledge(q["stem"], q["solution"])
    out = Path(r"D:\math-idea-trainer-test\gaokao_all_parsed.json")
    out.write_text(json.dumps({"papers": papers, "stats": dict(all_stats), "questions": all_q}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("written", out, out.stat().st_size)
    # 简短打印失败样例/各卷统计
    for p in papers:
        if p["parsed"] < 5:
            print("LOW", p)
    # 抽样打印
    for q in all_q[:3] + [x for x in all_q if x["type"] == "多选"][:2] + [x for x in all_q if x["type"] == "解答"][-2:]:
        print("\n---", q["id"], q["type"], q["knowledge"], q["exam"], "第", q["number"], "题")
        print("STEM:", q["stem"][:260].replace("\n", " "))
        print("OPTS:", [o[:70] for o in q["options"]])
        print("ANS:", q["answer"][:160])
        print("STEPS:", len(q["steps"]), "first:", (q["steps"][0][:160].replace("\n", " ") if q["steps"] else ""))


if __name__ == "__main__":
    main()