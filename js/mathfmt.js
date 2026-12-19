// mathfmt.js —— 题目 / 解析文本的 TeX 自动识别与 KaTeX 渲染
// 设计目标：
//   1) 题库原始文本是「中文 + 纯文本数学式」（如 f'(x)=3x^2-27、x∈(-∞,-3)），
//      在浏览器展示时自动切分数学片段、转换为 LaTeX，并用 KaTeX 排版；
//   2) 已带 $...$ / $$...$$ / \(...\) / \[...\] 定界符的文本按标准 LaTeX 直接排版；
//   3) 无法解析的片段安全回退，绝不破坏 XSS 转义。

const escHtml = (s) => String(s ?? '')
  .replace(/&/g, '&amp;')
  .replace(/</g, '&lt;')
  .replace(/>/g, '&gt;')
  .replace(/"/g, '&quot;')
  .replace(/'/g, '&#39;');

// 内部占位符：避免花括号 / 中文下标在切分和转义阶段被误伤
const LB = '\uE100';
const RB = '\uE101';
const TOK_A = '\uE200';
const TOK_B = '\uE201';
const BLANK = '\uE300';

const SUP_MAP = {
  '⁰': '0', '¹': '1', '²': '2', '³': '3', '⁴': '4', '⁵': '5', '⁶': '6', '⁷': '7', '⁸': '8', '⁹': '9',
  '⁻': '-', '⁺': '+', 'ⁿ': 'n', 'ⁱ': 'i',
};
const SUB_MAP = {
  '₀': '0', '₁': '1', '₂': '2', '₃': '3', '₄': '4', '₅': '5', '₆': '6', '₇': '7', '₈': '8', '₉': '9',
  '₋': '-', '₊': '+', 'ₐ': 'a', 'ₑ': 'e', 'ₒ': 'o', 'ₓ': 'x', 'ₕ': 'h', 'ₖ': 'k', 'ₗ': 'l', 'ₘ': 'm',
  'ₙ': 'n', 'ₚ': 'p', 'ₛ': 's', 'ₜ': 't',
};

const SYMBOL_TEX = {
  'π': '\\pi ', 'θ': '\\theta ', 'φ': '\\varphi ', 'ω': '\\omega ', 'α': '\\alpha ', 'β': '\\beta ',
  'λ': '\\lambda ', 'ρ': '\\rho ', 'Δ': '\\Delta ', 'Σ': '\\sum ', '∑': '\\sum ', 'ξ': '\\xi ', 'η': '\\eta ',
  '·': '\\cdot ', '×': '\\times ', '÷': '\\div ', '±': '\\pm ', '∓': '\\mp ',
  '°': `^${LB}\\circ${RB}`, '−': '-', '′': "'",
  '∞': '\\infty ', '≥': '\\ge ', '≤': '\\le ', '≠': '\\ne ', '≈': '\\approx ', '∼': '\\sim ',
  '∽': '\\sim ', '≡': '\\equiv ', '∝': '\\propto ',
  '∈': '\\in ', '∉': '\\notin ', '⊆': '\\subseteq ', '⊊': '\\subsetneq ', '⊂': '\\subset ',
  '⊃': '\\supset ', '⊇': '\\supseteq ', '⊄': '\\not\\subset ', '∪': '\\cup ', '∩': '\\cap ',
  '∅': '\\varnothing ', '∁': '\\complement ',
  '⊥': '\\perp ', '∥': '\\parallel ', '∠': '\\angle ', '△': '\\triangle ',
  '→': '\\to ', '⇒': '\\Rightarrow ', '⇔': '\\Leftrightarrow ', '↔': '\\leftrightarrow ',
  '∵': '\\because ', '∴': '\\therefore ', '…': '\\cdots ', '\uE301': '\\setminus ',
};

const FUNCS = ['arcsin', 'arccos', 'arctan', 'sin', 'cos', 'tan', 'cot', 'sec', 'csc', 'ln', 'lg', 'log', 'exp', 'max', 'min', 'lim'];

const MATH_CHAR_RE = /[A-Za-z0-9+\-*/=^_'()[\]|<>.,:!\\ \uE100\uE101\uE200-\uE2FF\u00B0\u00B1\u00B2\u00B3\u00D7\u00D7\u00F7\u0370-\u03FF\u2013\u2026\u2032\u2070-\u209F\u2190-\u21FF\u2200-\u22FF\u25B3\u00B7\u02D9\u0304]/u;

function isMathChar(ch) {
  return !!ch && MATH_CHAR_RE.test(ch);
}

function replaceSupSubRun(s) {
  s = s.replace(/[⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺ⁿⁱ]+/g, (m) => `^${LB}${[...m].map((c) => SUP_MAP[c] || '').join('')}${RB}`);
  s = s.replace(/[₀₁₂₃₄₅₆₇₈₉₋₊ₐₑₒₓₕₖₗₘₙₚₛₜ]+/g, (m) => {
    const chars = [...m];
    if (chars.every((c) => /[0-9+\-]/.test(SUB_MAP[c] || ''))) {
      return `_${LB}${chars.map((c) => SUB_MAP[c] || '').join('')}${RB}`;
    }
    return chars.map((c) => `_${LB}${SUB_MAP[c] || c}${RB}`).join('');
  });
  return s;
}

/** 把 x^(n-1) / a_(k+1) 这类圆括号上下标改成标准 TeX 花括号分组 */
function fixParenScripts(s) {
  let out = '';
  for (let i = 0; i < s.length; i++) {
    const ch = s[i];
    if ((ch === '^' || ch === '_') && s[i + 1] === '(') {
      let depth = 0;
      let j = i + 1;
      let closed = false;
      for (; j < s.length; j++) {
        if (s[j] === '(') depth++;
        else if (s[j] === ')') {
          depth--;
          if (depth === 0) { closed = true; break; }
        }
      }
      if (closed) {
        const inner = fixParenScripts(s.slice(i + 2, j));
        out += `${ch}${LB}${inner}${RB}`;
        i = j;
        continue;
      }
    }
    out += ch;
  }
  return out;
}

/** 处理 √(...) / √3 / √{...}，支持嵌套根号 */
function fixSqrt(s) {
  let out = '';
  for (let i = 0; i < s.length; i++) {
    if (s[i] !== '√') { out += s[i]; continue; }
    let j = i + 1;
    // 跳过空白
    while (j < s.length && s[j] === ' ') j++;
    if (s[j] === '(') {
      let depth = 0;
      let k = j;
      let closed = false;
      for (; k < s.length; k++) {
        if (s[k] === '(') depth++;
        else if (s[k] === ')') {
          depth--;
          if (depth === 0) { closed = true; break; }
        }
      }
      if (closed) {
        const inner = fixSqrt(s.slice(j + 1, k));
        out += `\\sqrt${LB}${inner}${RB}`;
        i = k;
        continue;
      }
    }
    if (s[j] === '{') {
      let depth = 0;
      let k = j;
      let closed = false;
      for (; k < s.length; k++) {
        if (s[k] === '{') depth++;
        else if (s[k] === '}') {
          depth--;
          if (depth === 0) { closed = true; break; }
        }
      }
      if (closed) {
        const inner = fixSqrt(s.slice(j + 1, k));
        out += `\\sqrt${LB}${inner}${RB}`;
        i = k;
        continue;
      }
    }
    const m = /^(\d+(?:\.\d+)?|[A-Za-z]|\\[A-Za-z]+)/.exec(s.slice(j));
    const tok = m ? m[0] : (s[j] || '');
    out += `\\sqrt${LB}${tok}${RB}`;
    i += (j - i - 1) + tok.length;
  }
  return out;
}

/** 纯文本数学片段 → LaTeX（内部使用 LB/RB 作为花括号占位） */
function mathPlainToTex(raw, subTexts) {
  let s = String(raw || '').trim();
  // 恢复中文下标占位符
  s = s.replace(new RegExp(`${TOK_A}(\\d+)${TOK_B}`, 'g'), (m, idx) => `\\text${LB}${subTexts[Number(idx)] || ''}${RB}`);
  // Unicode 上下标
  s = replaceSupSubRun(s);
  // 圆括号上下标
  s = fixParenScripts(s);
  // 根号
  s = fixSqrt(s);
  // 符号 → TeX 命令
  let t = '';
  for (const ch of s) {
    if (Object.prototype.hasOwnProperty.call(SYMBOL_TEX, ch)) t += SYMBOL_TEX[ch];
    else t += ch;
  }
  s = t;
  // 函数名 → \sin 等（避免命中已生成的 \min / \max 等命令）
  const funcRe = new RegExp(`(?<![A-Za-z\\\\])(${FUNCS.join('|')})(?![A-Za-z])`, 'g');
  s = s.replace(funcRe, (m, name) => `\\${name} `);
  // 原文本中的 TeX 特殊字符（花括号只可能是集合记号，因为内部结构均用 LB/RB）
  s = s.replace(/%/g, '\\%').replace(/#/g, '\\#').replace(/&/g, '\\&');
  s = s.replace(/\{/g, '\\{').replace(/\}/g, '\\}').replace(/~/g, '\\sim ');
  // 常见数值分式：1/2、21/20 → \frac{1}{2}、\frac{21}{20}
  s = s.replace(/(?<![\d.])(\d+)\s*\/\s*(\d+)(?![\d.])/g, (m, a, b) => `\\frac${LB}${a}${RB}${LB}${b}${RB}`);
  s = s.replace(new RegExp(`\\\\sqrt${LB}([^{}]*?)${RB}\\s*/\\s*(\\d+)`, 'g'), (m, a, b) => `\\frac${LB}\\sqrt${LB}${a}${RB}${RB}${LB}${b}${RB}`);
  s = s.replace(new RegExp(`\\\\pi\\s*\\/\\s*(\\d+)`, 'g'), (m, b) => `\\frac${LB}\\pi${RB}${LB}${b}${RB}`);
  // 还原花括号
  s = s.replace(new RegExp(LB, 'g'), '{').replace(new RegExp(RB, 'g'), '}');
  return s.trim();
}

/** 预处理一行：保护中文下标、三角形下标、上划线等，返回占位后的文本 */
function preprocessLine(line) {
  const subTexts = [];
  const cjkToken = (w) => {
    const idx = subTexts.length;
    subTexts.push(w);
    return `\\text${LB}${TOK_A}${idx}${TOK_B}${RB}`;
  };
  const protectCjk = (str) => str.replace(/[\u4e00-\u9fff]+/g, (w) => cjkToken(w));
  // 保护紧跟 _ / ^ 的花括号分组：改为内部花括号占位，避免后续被当作集合括号转义
  const protectScriptBraces = (str, depth = 0) => {
    if (depth > 6) return str;
    let out = '';
    for (let i = 0; i < str.length; i++) {
      const ch = str[i];
      if ((ch === '_' || ch === '^') && str[i + 1] === '{') {
        let lv = 0;
        let j = i + 1;
        let closed = false;
        for (; j < str.length; j++) {
          if (str[j] === '{') lv++;
          else if (str[j] === '}') {
            lv--;
            if (lv === 0) { closed = true; break; }
          }
        }
        if (closed) {
          const innerRaw = str.slice(i + 2, j);
          const inner = protectCjk(protectScriptBraces(innerRaw, depth + 1));
          out += `${ch}${LB}${inner}${RB}`;
          i = j;
          continue;
        }
      }
      out += ch;
    }
    return out;
  };

  let s = String(line ?? '');
  // 填空横线 ______ 先换成非数学占位符，避免被当成 TeX 下标
  s = s.replace(/_{2,}/g, BLANK);
  // 原始文本中的反斜杠是集合差记号（如 B\A、R\{0}），先转义为占位符
  s = s.replace(/\\/g, '\uE301');
  // 已有 _ { ... } / ^ { ... } 分组先保护起来
  s = protectScriptBraces(s);
  // x̄（组合上划线）、ȳ、ŷ
  s = s.replace(/([A-Za-z])\u0304/g, (m, c) => `\\bar${LB}${c}${RB}`);
  s = s.replace(/ȳ/g, `\\bar${LB}y${RB}`).replace(/ŷ/g, `\\hat${LB}y${RB}`);
  // 多字母上下标（min / max / in 用正体文本）
  s = s.replace(/_min\b/g, (m) => `_${LB}\\min${RB}`);
  s = s.replace(/_max\b/g, (m) => `_${LB}\\max${RB}`);
  s = s.replace(/_in\b/g, (m) => `_${LB}\\text${LB}in${RB}${RB}`);
  s = s.replace(/_([A-Za-z]{2,})/g, (m, w) => `_${LB}${w}${RB}`);
  // 三角形下标：S_△PCD → S_{\triangle PCD}
  s = s.replace(/_△([A-Za-z0-9]+)/g, (m, w) => `_${LB}\\triangle ${w}${RB}`);
  // 中文下标：S_表 → S_{\text{表}}
  s = s.replace(/_([\u4e00-\u9fff]+)/g, (m, w) => `_${LB}${cjkToken(w)}${RB}`);
  return { text: s, subTexts };
}

/** 判断一个候选片段是否值得交给 KaTeX（过滤孤立标点/空白） */
function worthMath(s) {
  const t = s.trim();
  if (!t) return false;
  if (/^[.,:;!|]+$/.test(t)) return false;
  return /[A-Za-z0-9\u0370-\u03FF\uE200-\uE2FF]/.test(t) || /[=<>^_√±∞≤≥≠∈∉⊆⊊⊂∪∩⊥∥∠△°×÷·/]/.test(t);
}

/** 把一行纯文本切成 text / math 片段 */
function splitPlainLine(line) {
  const { text, subTexts } = preprocessLine(line);
  const out = [];
  let buf = '';
  let textBuf = '';
  const flushText = () => {
    if (textBuf) { out.push({ type: 'text', value: textBuf }); textBuf = ''; }
  };
  const flushMath = () => {
    const rawBuf = buf;
    buf = '';
    if (!rawBuf) return;
    const trimmed = rawBuf.replace(/\s+$/, '');
    const trail = rawBuf.slice(trimmed.length);
    if (trimmed && worthMath(trimmed)) {
      flushText();
      out.push({ type: 'math', value: trimmed, subTexts });
      if (trail) textBuf += trail;
    } else {
      textBuf += rawBuf;
    }
  };
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (isMathChar(ch)) {
      if (ch === ' ') {
        // 空格只有在前后都是数学字符时才保留在公式内
        if (buf) {
          let j = i + 1;
          while (j < text.length && text[j] === ' ') j++;
          if (j < text.length && isMathChar(text[j]) && text[j] !== ' ') {
            buf += ' ';
            continue;
          }
          flushMath();
          textBuf += ch;
        } else {
          textBuf += ch;
        }
      } else {
        if (!buf) flushText();
        buf += ch;
      }
    } else {
      if (buf) flushMath();
      textBuf += ch;
    }
  }
  if (buf) flushMath();
  flushText();
  return out;
}

/** 备用：极简 LaTeX → HTML（无 KaTeX 时的安全回退） */
function fallbackTexToHtml(tex) {
  let s = escHtml(tex);
  s = s.replace(/\\(?:frac|dfrac|tfrac)\s*\{([^{}]*)\}\s*\{([^{}]*)\}/g, '($1)/($2)');
  s = s.replace(/\\sqrt\s*\{([^{}]*)\}/g, '√($1)');
  for (let i = 0; i < 3; i++) {
    const before = s;
    s = s.replace(/\^\{([^{}]*)\}/g, '<sup>$1</sup>');
    s = s.replace(/_\{([^{}]*)\}/g, '<sub>$1</sub>');
    if (s === before) break;
  }
  s = s.replace(/\^([A-Za-z0-9′+\-])/g, '<sup>$1</sup>');
  s = s.replace(/_([A-Za-z0-9])/g, '<sub>$1</sub>');
  s = s.replace(/\\([a-zA-Z]+)/g, (m, name) => {
    const MAP = {
      pi: 'π', theta: 'θ', varphi: 'φ', omega: 'ω', alpha: 'α', beta: 'β', lambda: 'λ', rho: 'ρ',
      Delta: 'Δ', sum: 'Σ', cdot: '·', times: '×', div: '÷', pm: '±', mp: '∓', circ: '°', infty: '∞',
      ge: '≥', le: '≤', ne: '≠', approx: '≈', sim: '∼', equiv: '≡', propto: '∝', in: '∈', notin: '∉',
      subseteq: '⊆', subsetneq: '⊊', subset: '⊂', supset: '⊃', supseteq: '⊇', cup: '∪', cap: '∩',
      varnothing: '∅', complement: '∁', perp: '⊥', parallel: '∥', angle: '∠', triangle: '△', to: '→',
      Rightarrow: '⇒', Leftrightarrow: '⇔', leftrightarrow: '↔', because: '∵', therefore: '∴', cdots: '…',
      sin: 'sin', cos: 'cos', tan: 'tan', ln: 'ln', lg: 'lg', log: 'log', max: 'max', min: 'min', bar: '', text: '',
    };
    return Object.prototype.hasOwnProperty.call(MAP, name) ? MAP[name] : '';
  });
  s = s.replace(/[{}]/g, '');
  return s;
}

let katexErrorSink = null;
export function setMathErrorSink(fn) { katexErrorSink = typeof fn === 'function' ? fn : null; }

function renderTex(tex, displayMode = false) {
  const katex = typeof globalThis !== 'undefined' ? globalThis.katex : null;
  if (katex && typeof katex.renderToString === 'function') {
    try {
      return `<span class="katex-wrap">${katex.renderToString(tex, {
        displayMode,
        throwOnError: true,
        strict: 'ignore',
        output: 'html',
      })}</span>`;
    } catch (err) {
      if (katexErrorSink) katexErrorSink({ tex, error: String(err && err.message || err) });
    }
  }
  return `<span class="math math-fallback">${fallbackTexToHtml(tex)}</span>`;
}

function renderPlainSegment(segment) {
  if (!segment) return '';
  const lines = String(segment).split(/\r?\n/);
  return lines.map((line) => {
    if (!line) return '';
    const parts = splitPlainLine(line);
    return parts.map((p) => {
      if (p.type === 'text') return escHtml(p.value).split(BLANK).join('<span class="math-blank">______</span>');
      return renderTex(mathPlainToTex(p.value, p.subTexts), false);
    }).join('');
  }).join('<br>');
}

/**
 * 渲染题目 / 选项 / 解析文本为安全 HTML：
 * - 支持显式 $...$、$$...$$、\(...\)、\[...\] 标准 LaTeX；
 * - 对其余纯文本自动识别数学片段，转成 LaTeX 后用 KaTeX 排版；
 * - 选择题选项前缀「A. 」单独保留为标签样式。
 */
export function renderMathText(input) {
  let raw = String(input ?? '');
  if (!raw) return '';
  let optionPrefix = '';
  const opt = /^([A-D])\.\s+([\s\S]+)$/.exec(raw);
  if (opt) {
    optionPrefix = `<span class="opt-label">${escHtml(opt[1])}.</span> `;
    raw = opt[2];
  }
  const re = /(\$\$[\s\S]+?\$\$|\\\[[\s\S]+?\\\]|\\\([\s\S]+?\\\)|\$[^$\n]+?\$)/g;
  let out = '';
  let last = 0;
  let m;
  while ((m = re.exec(raw)) !== null) {
    out += renderPlainSegment(raw.slice(last, m.index));
    let seg = m[0];
    let display = false;
    if (seg.startsWith('$$')) { seg = seg.slice(2, -2); display = true; }
    else if (seg.startsWith('\\[')) { seg = seg.slice(2, -2); display = true; }
    else if (seg.startsWith('\\(')) { seg = seg.slice(2, -2); }
    else if (seg.startsWith('$')) { seg = seg.slice(1, -1); }
    out += renderTex(seg.trim(), display);
    last = re.lastIndex;
  }
  out += renderPlainSegment(raw.slice(last));
  return optionPrefix + out;
}

export default renderMathText;

/** 调试/自检用：返回纯文本自动转换出的 TeX 片段 */
export function debugTexChunks(input) {
  const raw = String(input ?? '');
  const res = [];
  for (const line of raw.split(/\r?\n/)) {
    for (const p of splitPlainLine(line)) {
      if (p.type === 'math') res.push(mathPlainToTex(p.value, p.subTexts));
    }
  }
  return res;
}