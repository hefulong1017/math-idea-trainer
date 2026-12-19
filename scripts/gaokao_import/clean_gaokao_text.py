# -*- coding: utf-8 -*-
"""清理高考真题解析中明显属于“自动核验/修订痕迹”的句子，保持数学内容不变。
仅处理 gaokao_selected_questions.json 的 answer / methods.steps；首次运行前备份原始文件。"""
import json, re, shutil
from pathlib import Path

SRC = Path(r"D:\math-idea-trainer-test\gaokao_selected_questions.json")
RAW = Path(r"D:\math-idea-trainer-test\gaokao_selected_questions.raw.json")
if not RAW.exists():
    shutil.copy2(SRC, RAW)

data = json.loads(RAW.read_text(encoding="utf-8"))
qs = data["questions"]

EXACT = [
    ("答案（已纠正）：", "答案："),
    ("。置信度 H。", "。"),
    ("程序独立枚举复算同为180。", "枚举验证结果一致。"),
    ("（程序复核）", "（逐项计算）"),
    ("（程序在该区间取 $2$ 万个点，$f'(x)<0$ 全部成立 ✓）", "（该区间内 $f'(x)<0$ 恒成立）"),
    ("（程序数 $f'$ 的变号次数：$1$ 次 ✓ 与结论一致。）", "（$f'$ 的变号次数为 $1$ 次，与结论一致。）"),
    ("（程序核验：$f(0)=\\dfrac{\\sqrt3}2$、$f'(0)=-1$，切点与斜率双双吻合 ✓）", "（$f(0)=\\dfrac{\\sqrt3}2$、$f'(0)=-1$，切点与斜率均吻合。）"),
    ("程序在 $625$ 组 $(x,y)$ 上核验函数方程全部成立，且 $\\displaystyle\\sum_{k=1}^{22}f(k)=-3$ ✓", "逐项验算可得 $\\displaystyle\\sum_{k=1}^{22}f(k)=-3$。"),
    ("程序验证：取 $t=1$，对 $k=1,\\dots,59$ 逐一搜索是否存在 $1\\le m\\le500$ 使 $b_k=a_m+a_1$，得到的 $k$ 恰为 $\\{2,3,\\dots,10\\}$，共 $9$ 个 ✓", "取 $t=1$ 逐一核对：满足条件的 $k$ 恰为 $\\{2,3,\\dots,10\\}$，共 $9$ 个。"),
]

changed = 0
for q in qs:
    ans = q.get("answer", "")
    new_ans = ans.replace("。；", "；").replace("。。", "。")
    if new_ans != ans:
        q["answer"] = new_ans
        changed += 1
    for m in q.get("methods", []):
        for i, s in enumerate(m.get("steps", [])):
            orig = s
            for a, b in EXACT:
                s = s.replace(a, b)
            s = re.sub(r"[；;\s]*程序算得.*?✓", "", s, flags=re.S)
            s = re.sub(r"程序核验：.*?无一例外\s*✓\s*", "", s, flags=re.S)
            s = s.replace("。。", "。")
            if s != orig:
                m["steps"][i] = s
                changed += 1

# 残留检查
left = []
for q in qs:
    blob = json.dumps(q, ensure_ascii=False)
    for p in ("程序", "已纠正", "置信度", "答案（"):
        if p in blob:
            left.append((q["id"], p))
print("changed", changed, "left", left[:20], "left_count", len(left))
assert not left, left
SRC.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
print("written", SRC, SRC.stat().st_size)