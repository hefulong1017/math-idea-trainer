// corrector.js —— 本地离线识别纠错（不依赖 LLM）
// 依据 data/math_lexicon.json：术语/易混词映射 + 语境规则 + 口语符号/公式读法 + 可选去语气词。
// 设计原则：只纠正“识别错误/口语写法”，不改变数学原意，不补充思路，不评价对错。

const EXTRA_FILLERS = ['就是说', '然后呢', '怎么说呢', '那个', '这个这个', '就是', '对吧', '呃呃', '嗯嗯'];

// 口语符号白名单：只转换明确的口语数学读法，避免误伤“并集/交集/自然对数”等正常书面词
const SPOKEN_SYMBOL_WHITELIST = new Set([
  '德尔塔', '得尔塔', '阿尔法', '贝塔', '伽马', '西塔', '拉姆达', '兰姆达', '欧米伽', '缪', '派',
  '赛因', '赛恩', '考赛因', '抠赛因', '科赛因', '坦金特', '坦键特',
  '阿克赛因', '阿克考赛因', '阿克坦金特',
  '大于等于', '大于或等于', '不小于', '小于等于', '小于或等于', '不大于', '不等于',
  '趋于', '趋近于', '趋向于', '真包含于', '包含于', '无穷大', '恒等于', '相似于', '全等于',
]);

const FULLWIDTH_MAP = {
  '＋': '+', '－': '-', '＝': '=', '／': '/', '（': '(', '）': ')', '％': '%', '．': '.',
  '＜': '<', '＞': '>', '：': ':', '；': ';', '，': ',', '？': '?', '！': '!', '　': ' ',
  '﹣': '-', '−': '-', '–': '-', '—': '-', '×': '×', '÷': '÷',
};

function normalizeWidth(input) {
  let out = '';
  for (const ch of String(input ?? '')) {
    const code = ch.codePointAt(0);
    if (code >= 0xFF10 && code <= 0xFF19) out += String.fromCharCode(code - 0xFEE0);
    else if (code >= 0xFF21 && code <= 0xFF3A) out += String.fromCharCode(code - 0xFEE0);
    else if (code >= 0xFF41 && code <= 0xFF5A) out += String.fromCharCode(code - 0xFEE0);
    else if (Object.prototype.hasOwnProperty.call(FULLWIDTH_MAP, ch)) out += FULLWIDTH_MAP[ch];
    else out += ch;
  }
  out = out.replace(/\r\n?/g, '\n').replace(/[ \t\u00A0]+/g, ' ');
  out = out.replace(/,/g, '，').replace(/;/g, '；').replace(/:/g, '：').replace(/\?/g, '？').replace(/!/g, '！');
  out = out.replace(/，{2,}/g, '，').replace(/。{2,}/g, '。').replace(/、{2,}/g, '、');
  return out.trim();
}

function escapeRegExp(s) {
  return String(s).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

export class MathCorrector {
  constructor(lexicon) {
    this.lexicon = lexicon || {};
    const auto = Array.isArray(this.lexicon.auto_fixes) ? this.lexicon.auto_fixes.slice() : [];
    this.autoFixes = auto
      .filter((x) => x && x.wrong && x.right && x.wrong !== x.right)
      .sort((a, b) => String(b.wrong).length - String(a.wrong).length);

    const spoken = this.lexicon.spoken_symbols || {};
    this.spokenSymbols = Object.keys(spoken)
      .filter((k) => SPOKEN_SYMBOL_WHITELIST.has(k))
      .sort((a, b) => b.length - a.length)
      .map((k) => ({ spoken: k, symbol: spoken[k] }));

    const rules = Array.isArray(this.lexicon.context_rules) ? this.lexicon.context_rules : [];
    this.contextRules = rules.map((r) => ({
      ...r,
      triggers: (r.triggers || []).map((p) => { try { return new RegExp(p); } catch (e) { return null; } }).filter(Boolean),
      excludes: (r.exclude_patterns || []).map((p) => { try { return new RegExp(p); } catch (e) { return null; } }).filter(Boolean),
    }));

    const fillers = new Set([...(Array.isArray(this.lexicon.filler_words) ? this.lexicon.filler_words : []), ...EXTRA_FILLERS]);
    this.fillers = Array.from(fillers).filter(Boolean).sort((a, b) => b.length - a.length);
  }

  /**
   * 纠错入口。
   * @param {string} raw 原始识别/输入文本
   * @param {{removeFillers?: boolean, maxChanges?: number}} opts
   * @returns {{raw: string, text: string, corrected: string, changes: Array<{from:string,to:string,reason:string,type:string}>}}
   */
  correct(raw, opts = {}) {
    const removeFillers = opts.removeFillers !== false;
    const maxChanges = Number(opts.maxChanges) || 60;
    const original = String(raw ?? '');
    let text = original;
    const changes = [];
    const add = (from, to, reason, type = 'local') => {
      const f = String(from ?? '').trim();
      const t = String(to ?? '').trim();
      if (!f || f === t) return;
      if (changes.length >= maxChanges) return;
      // 避免完全重复的变更记录
      if (changes.some((c) => c.from === f && c.to === t && c.reason === reason)) return;
      changes.push({ from: f.length > 120 ? f.slice(0, 120) + '…' : f, to: t.length > 120 ? t.slice(0, 120) + '…' : t, reason, type });
    };

    // 0. 全半角与空白统一
    const norm = normalizeWidth(text);
    if (norm !== text) {
      if (norm.replace(/\s+/g, '') !== text.replace(/\s+/g, '') || norm !== text.trim()) {
        add('（全角字符/多余空白）', '（半角与规范标点）', '统一全半角字符、标点与空白');
      }
      text = norm;
    }

    // 1. 易混词/同音错字固定映射（如 领点→零点、判别试→判别式、伟大定理→韦达定理）
    for (const fix of this.autoFixes) {
      if (text.includes(fix.wrong)) {
        text = text.split(fix.wrong).join(fix.right);
        add(fix.wrong, fix.right, fix.reason || '同音/形近错字纠正');
      }
    }

    // 2. 口语符号（德尔塔→Δ、大于等于→≥、派→π、赛因→sin …）
    for (const { spoken, symbol } of this.spokenSymbols) {
      if (!text.includes(spoken)) continue;
      if (spoken === '派') {
        // “派”仅在其前后不是常见词语时转换，降低误伤
        const re = /派(?!对|别|出|头|生)/g;
        const beforePai = text;
        text = text.replace(re, symbol);
        if (text !== beforePai) add('派', symbol, '符号读法：派→π');
        continue;
      }
      text = text.split(spoken).join(symbol);
      add(spoken, symbol, '符号读法：口语→数学符号');
    }
    // “属于”仅在数学语境（前面是量/变量/括号，后面紧跟集合或变量）下转换，避免误伤“这属于函数问题”
    {
      const reNot = /([A-Za-z0-9α-ωΑ-Ω\)\]）])不属于(?=[A-Za-z0-9α-ωΑ-Ω\(\[（ℝℕℤℚℂ])/g;
      const reIn = /([A-Za-z0-9α-ωΑ-Ω\)\]）])属于(?=[A-Za-z0-9α-ωΑ-Ω\(\[（ℝℕℤℚℂ])/g;
      const beforeIn = text;
      text = text.replace(reNot, '$1∉').replace(reIn, '$1∈');
      if (text !== beforeIn) add('属于', '∈', '符号读法：属于→∈（仅数学语境）');
    }

    // 3. 公式口语写法
    const formulaRules = [
      // 函数记号
      [/\b([fgFhG])\s*括号\s*([a-zA-Z0-9]+)\s*(?:括号)?/g, '$1($2)', '公式读法：……括号……→函数记号 f(x)'],
      [/\b([a-zA-Z])\s*括号\s*([a-zA-Z0-9+\-*/^²³]+)\s*(?:括号)?/g, '$1($2)', '公式读法：……括号……→函数记号'],
      [/\bf\s+x\b/gi, 'f(x)', '公式读法：f x→f(x)'],
      // 下标
      [/([a-zA-Z])\s*下标\s*([a-zA-Z0-9]+)/g, '$1_$2', '公式读法：下标→下划线'],
      [/\b([a-zA-Z])\s+n\b/g, '$1_n', '公式读法：a n→a_n'],
      [/\b([a-zA-Z])([0-9])(?![0-9a-zA-Z])/g, '$1_$2', '公式读法：x1→x_1'],
      // 负一次方 / 次方
      [/([a-zA-Z0-9])\s*的\s*负一次方/g, '$1^(-1)', '公式读法：……的负一次方→^(-1)'],
      [/([a-zA-Z0-9])\s*的\s*平方/g, '$1²', '公式读法：……的平方→上标 ²'],
      [/([a-zA-Z0-9])\s*平方(?![和差根])/g, '$1²', '公式读法：x平方→x²'],
      [/([a-zA-Z0-9])\s*的\s*立方/g, '$1³', '公式读法：……的立方→上标 ³'],
      [/([a-zA-Z0-9])\s*立方(?![和差根])/g, '$1³', '公式读法：x立方→x³'],
      [/([a-zA-Z])\s*方(?![程法向面])/g, '$1²', '公式读法：x方→x²'],
      [/([a-zA-Z0-9])\s*的\s*([a-zA-Z0-9])\s*次方/g, '$1^$2', '公式读法：……的 n 次方→^n'],
      [/([a-zA-Z0-9])\s*的\s*([0-9]+)\s*次方/g, '$1^$2', '公式读法：……的 2 次方→^2'],
      // 根号
      [/根号下?\s*([a-zA-Z0-9]+)/g, '√$1', '公式读法：根号 x→√x'],
      // 分数（“x分之一”→1/x，“a分之b”→b/a）
      [/([a-zA-Z0-9²³]+)\s*分之一/g, '1/$1', '公式读法：x分之一→1/x'],
      [/([a-zA-Z0-9²³]+)\s*分之\s*([a-zA-Z0-9²³]+)/g, '$2/$1', '公式读法：a分之b→b/a'],
      // 中文数字简单分数（二分之一、三分之二）
      [/([一二三四五六七八九十]+)分之([一二三四五六七八九十]+)/g, (m, a, b) => {
        const cn = { '一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9, '十': 10 };
        const num = cn[a]; const den = cn[b];
        return (num && den) ? `${den}/${num}` : m; // 二分之一 = 1/2（分母在后、分子在前）
      }, '公式读法：中文分数→数字分数'],
      // 运算符口语
      [/([a-zA-Z0-9²³\)])\s*加\s*([a-zA-Z0-9√\(])/g, '$1 + $2', '公式读法：运算词“加”→+'],
      [/([a-zA-Z0-9²³\)])\s*减去?\s*([a-zA-Z0-9√\(])/g, '$1 - $2', '公式读法：运算词“减”→-'],
      [/([a-zA-Z0-9²³\)])\s*乘以\s*([a-zA-Z0-9√\(])/g, '$1×$2', '公式读法：运算词“乘以”→×'],
      [/([a-zA-Z0-9²³\)])\s*除以\s*([a-zA-Z0-9√\(])/g, '$1÷$2', '公式读法：运算词“除以”→÷'],
    ];
    for (const [re, rep, reason] of formulaRules) {
      const m = text.match(re);
      if (!m) continue;
      const firstFrom = m[0];
      const firstTo = firstFrom.replace(re, rep);
      text = text.replace(re, rep);
      if (firstFrom !== firstTo) add(firstFrom, firstTo, reason);
    }

    // 4. 语境规则（Lexicon context_rules，如 倒数→导数、希望→期望、同项→通项）
    for (const rule of this.contextRules) {
      if (!rule.wrong || !rule.right) continue;
      if (rule.id === 'daoshu') {
        text = this._applyDaoshu(text, rule, add);
      } else {
        const triggered = rule.triggers.some((re) => { re.lastIndex = 0; return re.test(text); });
        if (!triggered || !text.includes(rule.wrong)) continue;
        if (rule.id === 'tongxiang') {
          const re = /(^|[^相])同项/g;
          if (re.test(text)) {
            const before = text;
            text = text.replace(re, '$1通项');
            add('同项', '通项', rule.reason || '数列语境：同项→通项');
          }
        } else {
          const before = text;
          text = text.split(rule.wrong).join(rule.right);
          add(rule.wrong, rule.right, rule.reason || '数学语境纠正', 'context');
        }
      }
    }

    // 5. 去语气词（可选）
    if (removeFillers) {
      const removed = [];
      for (const w of this.fillers) {
        if (w && text.includes(w)) {
          text = text.split(w).join('');
          removed.push(w);
        }
      }
      if (removed.length) {
        add(removed.join('、'), '（删除）', '去除口语语气词（可在设置中关闭）');
      }
    }

    // 6. 收尾：清理标点与空白
    text = text
      .replace(/[ \t]+/g, ' ')
      .replace(/\s+([，。；、：？！）])/g, '$1')
      .replace(/([，。；、：？！（])\s+/g, '$1')
      .replace(/^[，。；、：\s]+/g, '')
      .replace(/，{2,}/g, '，')
      .replace(/。{2,}/g, '。')
      .replace(/、{2,}/g, '、')
      .replace(/ +/g, ' ')
      .trim();

    if (!text) text = original.trim();

    return { raw: original, text, corrected: text, changes };
  }

  _applyDaoshu(text, rule, add) {
    const wrong = rule.wrong; // 倒数
    if (!text.includes(wrong)) return text;
    let triggered = rule.triggers.some((re) => { re.lastIndex = 0; return re.test(text); });
    if (!triggered) return text;
    let out = '';
    let cursor = 0;
    let replaced = 0;
    let skipped = 0;
    while (true) {
      const idx = text.indexOf(wrong, cursor);
      if (idx < 0) { out += text.slice(cursor); break; }
      const prev = idx > 0 ? text[idx - 1] : '';
      const next = text.slice(idx + wrong.length, idx + wrong.length + 6);
      const before5 = text.slice(Math.max(0, idx - 5), idx);
      let excluded = false;
      // 真正的“倒数”：a的倒数、x的倒数、倒数是 2、1除以x的倒数
      if (prev === '的') excluded = true;
      if (/^是\s*[0-9a-zA-Z]/.test(next)) excluded = true;
      if (/求\s*[0-9a-zA-Z]\s*的\s*$/.test(before5)) excluded = true;
      if (!excluded && rule.excludes && rule.excludes.length) {
        const local = text.slice(Math.max(0, idx - 2), idx + wrong.length + 2);
        if (rule.excludes.some((re) => { re.lastIndex = 0; return re.test(local); })) excluded = true;
      }
      out += text.slice(cursor, idx);
      if (excluded) {
        out += wrong;
        skipped += 1;
      } else {
        out += rule.right;
        replaced += 1;
      }
      cursor = idx + wrong.length;
    }
    if (replaced > 0) {
      add('倒数', '导数', `数学语境判断：${replaced} 处“倒数”应为“导数”${skipped ? `（保留 ${skipped} 处真正的倒数）` : ''}`, 'context');
      return out;
    }
    return text;
  }
}

/** 便捷函数：无状态地纠错一段文本 */
export function localCorrect(raw, lexicon, opts = {}) {
  const corrector = new MathCorrector(lexicon);
  return corrector.correct(raw, opts);
}

// 供测试/文档使用的最小内置词表（接口未加载成功时的兜底，与 data/math_lexicon.json 保持同步的常用子集）
export const FALLBACK_LEXICON = {
  auto_fixes: [
    { wrong: '领点', right: '零点', reason: '同音错字：领点→零点' },
    { wrong: '判别试', right: '判别式', reason: '同音错字：判别试→判别式' },
    { wrong: '伟大定理', right: '韦达定理', reason: '同音错字：伟大定理→韦达定理' },
    { wrong: '正旋', right: '正弦', reason: '同音错字：正旋→正弦' },
    { wrong: '鱼弦', right: '余弦', reason: '同音错字：鱼弦→余弦' },
    { wrong: '托圆', right: '椭圆', reason: '同音错字：托圆→椭圆' },
    { wrong: '抛屋线', right: '抛物线', reason: '同音错字：抛屋线→抛物线' },
    { wrong: '离心律', right: '离心率', reason: '同音错字：离心律→离心率' },
    { wrong: '分布例', right: '分布列', reason: '同音错字：分布例→分布列' },
    { wrong: '二面脚', right: '二面角', reason: '同音错字：二面脚→二面角' },
  ],
  spoken_symbols: {
    '德尔塔': 'Δ', '阿尔法': 'α', '贝塔': 'β', '派': 'π', '赛因': 'sin', '考赛因': 'cos', '坦金特': 'tan',
    '大于等于': '≥', '小于等于': '≤', '不等于': '≠', '趋于': '→', '属于': '∈', '无穷大': '∞',
  },
  context_rules: [
    {
      id: 'daoshu', wrong: '倒数', right: '导数',
      triggers: ['求[^。；;\\n]{0,6}倒数', '倒数(?:等于|为|大于|小于|不小于|不大于|不存在|存在|零点|变号|正负|符号|公式|定义|几何意义|图像|图象|恒)'],
      exclude_patterns: ['的倒数', '倒数是[0-9a-zA-Z]'],
      reason: '数学语境判断：求导数/导数等于零，而非“倒数”',
    },
    {
      id: 'qiwang', wrong: '希望', right: '期望',
      triggers: ['期望', '分布列', '随机变量', '数学期望', '均值', '方差', '二项分布', '超几何分布', '概率', 'E\\s*\\(', 'E[X]', 'E（'],
      exclude_patterns: [], reason: '概率统计语境：希望→期望',
    },
  ],
  filler_words: ['呃', '嗯', '啊', '额', '那个', '这个这个', '就是说', '然后呢', '怎么说呢', '怎么说', '对吧'],
};