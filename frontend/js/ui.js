// ui.js —— 通用 UI 工具：HTML 转义、轻量数学公式渲染、图标、Toast、Modal、格式化
import { renderMathText } from './mathfmt.js';

// ---------------------------------------------------------------------------
// 转义（防 XSS）：所有动态文本进入 innerHTML 前必须经过 esc / fmtMath
// ---------------------------------------------------------------------------
export function esc(s) {
  return String(s ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}
export const escAttr = esc;

export function safeUrl(url) {
  const u = String(url || '').trim();
  if (!u) return '';
  try {
    const parsed = new URL(u, window.location.origin);
    if (parsed.protocol === 'http:' || parsed.protocol === 'https:') return parsed.href;
  } catch (e) { /* ignore */ }
  return '';
}

// ---------------------------------------------------------------------------
// 轻量 LaTeX → HTML（无需外部库、离线可用；面向高中常见公式）
// ---------------------------------------------------------------------------
const GREEK = {
  alpha: 'α', beta: 'β', gamma: 'γ', delta: 'δ', epsilon: 'ε', varepsilon: 'ε', zeta: 'ζ',
  eta: 'η', theta: 'θ', vartheta: 'ϑ', iota: 'ι', kappa: 'κ', lambda: 'λ', mu: 'μ', nu: 'ν',
  xi: 'ξ', pi: 'π', rho: 'ρ', sigma: 'σ', tau: 'τ', upsilon: 'υ', phi: 'φ', varphi: 'φ',
  chi: 'χ', psi: 'ψ', omega: 'ω', Gamma: 'Γ', Delta: 'Δ', Theta: 'Θ', Lambda: 'Λ', Xi: 'Ξ',
  Pi: 'Π', Sigma: 'Σ', Phi: 'Φ', Psi: 'Ψ', Omega: 'Ω',
};

const SYMBOLS = {
  cdot: '·', times: '×', div: '÷', pm: '±', mp: '∓', ast: '*', star: '⋆',
  le: '≤', leq: '≤', ge: '≥', geq: '≥', ne: '≠', neq: '≠', approx: '≈', equiv: '≡',
  sim: '∽', simeq: '≃', cong: '≌', propto: '∝', ll: '≪', gg: '≫',
  infty: '∞', in: '∈', notin: '∉', ni: '∋', subset: '⊂', subseteq: '⊆', supset: '⊃',
  supseteq: '⊇', cup: '∪', cap: '∩', varnothing: '∅', emptyset: '∅', complement: '∁',
  forall: '∀', exists: '∃', nexists: '∄', neg: '¬', lnot: '¬', land: '∧', wedge: '∧',
  lor: '∨', vee: '∨', to: '→', rightarrow: '→', longrightarrow: '→', Rightarrow: '⇒',
  Longrightarrow: '⇒', leftarrow: '←', leftrightarrow: '↔', Leftrightarrow: '⇔',
  iff: '⇔', implies: '⇒', mapsto: '↦', uparrow: '↑', downarrow: '↓',
  because: '∵', therefore: '∴', angle: '∠', triangle: '△', perp: '⊥', parallel: '∥',
  odot: '⊙', oplus: '⊕', otimes: '⊗', prime: '′', cdots: '⋯', ldots: '…', dots: '…',
  vdots: '⋮', ddots: '⋱', partial: '∂', nabla: '∇', sum: '∑', prod: '∏', int: '∫',
  oint: '∮', circ: '∘', degree: '°', square: '□', blacksquare: '■', checkmark: '✓',
  langle: '⟨', rangle: '⟩', lfloor: '⌊', rfloor: '⌋', lceil: '⌈', rceil: '⌉',
  quad: ' ', qquad: '  ', ' ': ' ', ',': ' ', ';': ' ', ':': ' ', '!': '',
  left: '', right: '', big: '', Big: '', bigg: '', Bigg: '', limits: '', nolimits: '',
  displaystyle: '', textstyle: '', mathstrut: '', phantom: '',
};

const FUNCS = ['arcsin', 'arccos', 'arctan', 'sin', 'cos', 'tan', 'cot', 'sec', 'csc', 'ln', 'lg', 'log', 'exp', 'max', 'min', 'lim', 'sup', 'inf', 'det', 'gcd', 'deg', 'arg', 'dim', 'ker', 'Pr'];

function replaceSymbols(s) {
  // 希腊字母
  s = s.replace(/\\(alpha|beta|gamma|delta|epsilon|varepsilon|zeta|eta|theta|vartheta|iota|kappa|lambda|mu|nu|xi|pi|rho|sigma|tau|upsilon|phi|varphi|chi|psi|omega|Gamma|Delta|Theta|Lambda|Xi|Pi|Sigma|Phi|Psi|Omega)\b/g,
    (m, name) => GREEK[name] || m);
  // 函数名（后面补一个空格避免与变量粘连；已有的空格保留）
  const funcRe = new RegExp('\\\\(' + FUNCS.join('|') + ')(?![A-Za-z])\\s*', 'g');
  s = s.replace(funcRe, (m, name) => name + ' ');
  // 其余符号命令
  s = s.replace(/\\([A-Za-z]+|.)/g, (m, name) => {
    if (Object.prototype.hasOwnProperty.call(SYMBOLS, name)) return SYMBOLS[name];
    return m;
  });
  return s;
}

/**
 * 将一段 LaTeX（不含 $ 定界符）转换为安全 HTML。
 * 输入为原始 LaTeX，函数内部先做 HTML 转义，再插入受控标签。
 */
export function latexToHtml(tex) {
  let s = esc(String(tex ?? '').trim());

  // 环境：\begin{aligned}...\end{aligned} 等
  s = s.replace(/\\begin\{[^}]*\}/g, '').replace(/\\end\{[^}]*\}/g, '');
  // 换行 \\ 与对齐 &
  s = s.replace(/\\\\/g, '<br>');
  // 去掉 \text 等修饰命令（保留内容）；\mathbb 特殊映射
  s = s.replace(/\\mathbb\s*\{([^{}]*)\}/g, (m, x) => {
    const map = { R: 'ℝ', N: 'ℕ', Z: 'ℤ', Q: 'ℚ', C: 'ℂ', P: 'ℙ' };
    return map[x.trim()] || x;
  });
  s = s.replace(/\\(?:text|textrm|textbf|textit|mathrm|mathbf|mathit|mathsf|mathtt|mathcal|mathscr|operatorname|boldsymbol|bm)\s*\{([^{}]*)\}/g, '$1');
  // 向量 / 线段上划线
  s = s.replace(/\\(?:overrightarrow|overleftarrow|vec)\s*\{([^{}]*)\}/g, '<span class="vec">$1</span>');
  s = s.replace(/\\overline\s*\{([^{}]*)\}/g, '<span style="text-decoration:overline">$1</span>');
  s = s.replace(/\\underline\s*\{([^{}]*)\}/g, '<span style="text-decoration:underline">$1</span>');
  s = s.replace(/\\hat\s*\{([^{}]*)\}/g, '$1\u0302');
  s = s.replace(/\\bar\s*\{([^{}]*)\}/g, '$1\u0304');
  s = s.replace(/\\tilde\s*\{([^{}]*)\}/g, '$1\u0303');

  // 分式（循环处理简单嵌套）
  for (let i = 0; i < 6; i++) {
    const before = s;
    s = s.replace(/\\[dt]?frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}/g, (m, a, b) => `(${a})/(${b})`);
    if (s === before) break;
  }
  s = s.replace(/\\[dt]?frac\s*([A-Za-z0-9])\s*([A-Za-z0-9])/g, '($1)/($2)');

  // 根式（循环处理）
  for (let i = 0; i < 6; i++) {
    const before = s;
    s = s.replace(/\\sqrt\s*\[([^\]]*)\]\s*\{([^{}]*)\}/g, (m, n, x) => `<sup>${n}</sup>√(${x})`);
    s = s.replace(/\\sqrt\s*\{([^{}]*)\}/g, (m, x) => {
      const t = x.trim();
      return t.length <= 1 ? `√${t}` : `√(${t})`;
    });
    s = s.replace(/\\sqrt\s+([A-Za-z0-9])/g, '√$1');
    if (s === before) break;
  }

  // 组合数 \binom{n}{k} / \dbinom
  s = s.replace(/\\[dt]?binom\s*\{([^{}]*)\}\s*\{([^{}]*)\}/g, (m, n, k) => `C(${n}, ${k})`);

  // 上标、下标（先处理带花括号，再处理单字符）
  for (let i = 0; i < 4; i++) {
    const before = s;
    s = s.replace(/\^\{([^{}]*)\}/g, '<sup>$1</sup>');
    s = s.replace(/_\{([^{}]*)\}/g, '<sub>$1</sub>');
    if (s === before) break;
  }
  s = s.replace(/\^([A-Za-z0-9′+\-])/g, '<sup>$1</sup>');
  s = s.replace(/_([A-Za-z0-9])/g, '<sub>$1</sub>');

  // 符号命令
  s = replaceSymbols(s);
  // 剩余转义花括号、反斜杠
  s = s.replace(/\\\{/g, '{').replace(/\\\}/g, '}').replace(/\\%/g, '%').replace(/\\\|/g, '‖');
  s = s.replace(/\\ /g, ' ').replace(/\\/g, '');
  // 数学环境里的对齐符 &（转义后为 &amp;）→ 空格
  s = s.replace(/&amp;/g, ' ');
  // 压缩多余空格（保留 <br>）
  s = s.replace(/[ \t]{2,}/g, ' ');
  s = s.replace(/<br>\s+/g, '<br>');
  return s;
}

function plainToHtml(text) {
  let s = esc(String(text ?? ''));
  // 纯文本中也允许 x^2 / a_n 这类写法
  for (let i = 0; i < 3; i++) {
    const before = s;
    s = s.replace(/\^\{([^{}]*)\}/g, '<sup>$1</sup>');
    s = s.replace(/_\{([^{}]*)\}/g, '<sub>$1</sub>');
    if (s === before) break;
  }
  s = s.replace(/\^([A-Za-z0-9′+\-])/g, '<sup>$1</sup>');
  s = s.replace(/_([A-Za-z0-9])/g, '<sub>$1</sub>');
  s = s.replace(/\r?\n/g, '<br>');
  return s;
}

/** 渲染含 $...$ / $$...$$ / \(...\) / \[...\] 或纯文本数学式的题目/解析文本，返回安全 HTML */
export function fmtMath(text) {
  return renderMathText(text);
}

/** 去掉公式定界符的纯文本预览（用于列表摘要） */
export function plainPreview(text, max = 90) {
  let t = String(text ?? '')
    .replace(/\$\$?/g, '')
    .replace(/\\[()[\]]/g, ' ')
    .replace(/\\[a-zA-Z]+/g, ' ')
    .replace(/[{}]/g, '')
    .replace(/\s+/g, ' ')
    .trim();
  if (t.length > max) t = t.slice(0, max) + '…';
  return t;
}

// ---------------------------------------------------------------------------
// 图标（内联 SVG，stroke = currentColor）
// ---------------------------------------------------------------------------
const ICONS = {
  home: '<path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V21h14V9.5"/><path d="M9.5 21v-6h5v6"/>',
  book: '<path d="M4 5a2 2 0 0 1 2-2h13v18H6a2 2 0 0 1-2-2z"/><path d="M4 19a2 2 0 0 1 2-2h13"/><path d="M8 7h7"/>',
  chart: '<path d="M4 20V10"/><path d="M10 20V4"/><path d="M16 20v-7"/><path d="M22 20H2"/>',
  settings: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .34 1.87l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.7 1.7 0 0 0-1.87-.34 1.7 1.7 0 0 0-1 1.55V21a2 2 0 1 1-4 0v-.09a1.7 1.7 0 0 0-1.11-1.55 1.7 1.7 0 0 0-1.87.34l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.7 1.7 0 0 0 .34-1.87 1.7 1.7 0 0 0-1.55-1H3a2 2 0 1 1 0-4h.09a1.7 1.7 0 0 0 1.55-1.11 1.7 1.7 0 0 0-.34-1.87l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.7 1.7 0 0 0 1.87.34H9a1.7 1.7 0 0 0 1-1.55V3a2 2 0 1 1 4 0v.09a1.7 1.7 0 0 0 1 1.55 1.7 1.7 0 0 0 1.87-.34l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.7 1.7 0 0 0-.34 1.87V9a1.7 1.7 0 0 0 1.55 1H21a2 2 0 1 1 0 4h-.09a1.7 1.7 0 0 0-1.51 1z"/>',
  sun: '<circle cx="12" cy="12" r="4.5"/><path d="M12 2v2.5"/><path d="M12 19.5V22"/><path d="M4.2 4.2l1.8 1.8"/><path d="M18 18l1.8 1.8"/><path d="M2 12h2.5"/><path d="M19.5 12H22"/><path d="M4.2 19.8 6 18"/><path d="M18 6l1.8-1.8"/>',
  moon: '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/>',
  mic: '<rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 10a7 7 0 0 0 14 0"/><path d="M12 17v5"/><path d="M8 22h8"/>',
  stop: '<rect x="6" y="6" width="12" height="12" rx="2"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  plus: '<path d="M12 5v14"/><path d="M5 12h14"/>',
  check: '<path d="M20 6 9 17l-5-5"/>',
  x: '<path d="M18 6 6 18"/><path d="M6 6l12 12"/>',
  refresh: '<path d="M21 12a9 9 0 1 1-2.64-6.36"/><path d="M21 4v5h-5"/>',
  send: '<path d="M22 2 11 13"/><path d="M22 2 15 22l-4-9-9-4z"/>',
  trash: '<path d="M3 6h18"/><path d="M8 6V4h8v2"/><path d="M19 6l-1 15H6L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/>',
  download: '<path d="M12 3v12"/><path d="M7 10l5 5 5-5"/><path d="M4 21h16"/>',
  upload: '<path d="M12 21V9"/><path d="M7 14l5-5 5 5"/><path d="M4 3h16"/>',
  play: '<path d="M6 4l14 8-14 8z"/>',
  alert: '<path d="M12 3 2 21h20z"/><path d="M12 9v5"/><path d="M12 17.5v.5"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v6"/><path d="M12 7.5v.5"/>',
  sparkles: '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/><path d="M19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8z"/>',
  chevronDown: '<path d="M6 9l6 6 6-6"/>',
  eye: '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
  eyeOff: '<path d="M3 3l18 18"/><path d="M10.6 5.2A10.7 10.7 0 0 1 12 5c6.4 0 10 7 10 7a17 17 0 0 1-3.1 4.1"/><path d="M6.6 6.7A17 17 0 0 0 2 12s3.6 7 10 7a10 10 0 0 0 4.2-.9"/><path d="M9.9 9.9a3 3 0 0 0 4.2 4.2"/>',
  flag: '<path d="M5 22V4"/><path d="M5 5h12l-2 4 2 4H5"/>',
  target: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.2"/>',
  arrowLeft: '<path d="M19 12H5"/><path d="M11 18l-6-6 6-6"/>',
  arrowRight: '<path d="M5 12h14"/><path d="M13 6l6 6-6 6"/>',
  volume: '<path d="M4 9v6h4l5 4V5L8 9z"/><path d="M16 9a4 4 0 0 1 0 6"/><path d="M18.5 6.5a8 8 0 0 1 0 11"/>',
  edit: '<path d="M4 20h4L20 8l-4-4L4 16z"/><path d="M13.5 5.5l4 4"/>',
  search: '<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/>',
  save: '<path d="M5 3h11l3 3v15H5z"/><path d="M8 3v6h8V3"/><path d="M8 21v-7h8v7"/>',
  zap: '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
  award: '<circle cx="12" cy="9" r="6"/><path d="M8.5 14 7 22l5-3 5 3-1.5-8"/>',
  brain: '<path d="M9.5 4a3 3 0 0 0-3 3 3 3 0 0 0-2 5 3 3 0 0 0 2 5 3 3 0 0 0 6 1V5a3 3 0 0 0-3-1z"/><path d="M14.5 4a3 3 0 0 1 3 3 3 3 0 0 1 2 5 3 3 0 0 1-2 5 3 3 0 0 1-6 1"/>',
};

export function icon(name, cls = '') {
  const body = ICONS[name] || ICONS.info;
  return `<svg class="${esc(cls)}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${body}</svg>`;
}

// ---------------------------------------------------------------------------
// 格式化
// ---------------------------------------------------------------------------
export function fmtMMSS(totalSeconds) {
  const s = Math.max(0, Math.ceil(Number(totalSeconds) || 0));
  const m = Math.floor(s / 60);
  const r = s % 60;
  return `${String(m).padStart(2, '0')}:${String(r).padStart(2, '0')}`;
}

export function fmtDuration(sec) {
  const s = Math.max(0, Math.round(Number(sec) || 0));
  if (s < 60) return `${s} 秒`;
  const m = Math.floor(s / 60);
  const r = s % 60;
  return r ? `${m} 分 ${r} 秒` : `${m} 分钟`;
}

export function fmtDateTime(iso) {
  if (!iso) return '-';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return String(iso);
  const p = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
}

export function fmtShortDate(iso) {
  if (!iso) return '-';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return String(iso);
  const p = (n) => String(n).padStart(2, '0');
  return `${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
}

export function starsHtml(n) {
  const k = Math.max(1, Math.min(5, Math.round(Number(n) || 4)));
  return `<span class="stars" title="难度 ${k} 星">${'★'.repeat(k)}${'☆'.repeat(5 - k)}</span>`;
}

export function levelKey(level) {
  if (level === '正确') return 'correct';
  if (level === '基本正确') return 'basic';
  if (level === '部分正确') return 'partial';
  if (level === '方向错误') return 'wrong';
  return 'none';
}

export function levelChipClass(level) {
  const k = levelKey(level);
  return { correct: 'success', basic: 'primary', partial: 'warn', wrong: 'danger', none: '' }[k] || '';
}

/** 来源标签：明确区分 真题 / AI 生成示例 / AI 生成 / 示例 / 导入 */
export function originInfo(q) {
  const origin = q && q.origin ? q.origin : (q && q.ai_generated ? 'ai_example' : '');
  if (origin === 'real_exam') return { text: '高考真题 · 公开来源', cls: 'badge-real', short: '真题' };
  if (origin === 'mock_exam') return { text: '模拟压轴题 · 公开来源', cls: 'badge-mock', short: '模拟' };
  if ((q && q.ai_generated) || origin === 'ai_example') {
    const isExample = q && q.is_sample;
    return { text: isExample ? 'AI 生成题（非真题）' : 'AI 生成（非真题）', cls: 'badge-ai', short: 'AI 生成' };
  }
  if (origin === 'real') return { text: '导入题（请核对来源）', cls: 'badge-sample', short: '导入' };
  if (q && q.is_sample) return { text: '示例（非真题）', cls: 'badge-sample', short: '示例' };
  return { text: '来源未标注', cls: 'badge-sample', short: '未标注' };
}

export function originBadge(q) {
  const info = originInfo(q);
  return `<span class="chip ${info.cls}">${esc(info.text)}</span>`;
}

export function typeChip(qtype) {
  return `<span class="chip primary">${esc(qtype || '未知题型')}</span>`;
}

/** 题目快照（存历史/错题本用，体积可控） */
export function questionSnapshot(q) {
  if (!q) return null;
  return {
    id: q.id, year: q.year, region: q.region, exam: q.exam, number: q.number, type: q.type,
    difficulty: q.difficulty, difficulty_stars: q.difficulty_stars, time_limit: q.time_limit ?? null,
    knowledge: Array.isArray(q.knowledge) ? q.knowledge : [],
    stem: q.stem || '', options: Array.isArray(q.options) ? q.options : [],
    ai_generated: !!q.ai_generated, source_url: q.source_url || '',
    origin: q.origin || (q.ai_generated ? 'ai_example' : ''),
    is_sample: !!q.is_sample, methods_ai_supplemented: !!q.methods_ai_supplemented,
    methods_limited: !!q.methods_limited, curation_note: q.curation_note || '',
  };
}

// ---------------------------------------------------------------------------
// Toast
// ---------------------------------------------------------------------------
export function toast(message, type = 'info', ms = 2800) {
  const root = document.getElementById('toastRoot');
  if (!root) return;
  const el = document.createElement('div');
  el.className = `toast ${type}`;
  const ico = type === 'success' ? 'check' : type === 'error' ? 'alert' : type === 'warn' ? 'alert' : 'info';
  el.innerHTML = `${icon(ico)}<span></span>`;
  el.querySelector('span').textContent = String(message ?? '');
  root.appendChild(el);
  const remove = () => {
    el.classList.add('out');
    setTimeout(() => el.remove(), 220);
  };
  const timer = setTimeout(remove, Math.max(1200, ms));
  el.addEventListener('click', () => { clearTimeout(timer); remove(); });
}

// ---------------------------------------------------------------------------
// Modal
// ---------------------------------------------------------------------------
let activeModal = null;

export function closeModal(value = null) {
  if (!activeModal) return;
  const m = activeModal;
  activeModal = null;
  document.removeEventListener('keydown', m.onKey);
  m.backdrop.remove();
  m.resolve(value);
}

/**
 * 打开模态框。buttons: [{label, value, cls, onClick}]（onClick 返回 false 可阻止关闭）
 * 返回 Promise，resolve 为被点击按钮的 value；关闭/ESC/点击遮罩 resolve(null)。
 */
export function openModal({ title = '', bodyHtml = '', buttons = [], wide = false, dismissible = true }) {
  if (activeModal) closeModal(null);
  return new Promise((resolve) => {
    const root = document.getElementById('modalRoot');
    const backdrop = document.createElement('div');
    backdrop.className = 'modal-backdrop';
    backdrop.innerHTML = `
      <div class="modal ${wide ? 'wide' : ''}" role="dialog" aria-modal="true">
        <div class="modal-head">
          <h3>${esc(title)}</h3>
          ${dismissible ? '<button type="button" class="modal-close" data-act="close" aria-label="关闭">×</button>' : ''}
        </div>
        <div class="modal-body">${bodyHtml}</div>
        ${buttons.length ? `<div class="modal-foot">${buttons.map((b, i) => `<button type="button" class="btn ${esc(b.cls || 'btn-ghost')}" data-btn="${i}">${esc(b.label)}</button>`).join('')}</div>` : ''}
      </div>`;
    const onKey = (e) => { if (e.key === 'Escape' && dismissible) closeModal(null); };
    document.addEventListener('keydown', onKey);
    backdrop.addEventListener('mousedown', (e) => { if (e.target === backdrop && dismissible) closeModal(null); });
    backdrop.querySelectorAll('[data-act="close"]').forEach((b) => b.addEventListener('click', () => closeModal(null)));
    buttons.forEach((b, i) => {
      const btn = backdrop.querySelector(`[data-btn="${i}"]`);
      if (!btn) return;
      btn.addEventListener('click', async () => {
        if (typeof b.onClick === 'function') {
          try {
            const r = await b.onClick(btn, backdrop);
            if (r === false) return;
          } catch (err) {
            toast(err && err.message ? err.message : '操作失败', 'error');
            return;
          }
        }
        closeModal(b.value !== undefined ? b.value : true);
      });
    });
    activeModal = { backdrop, resolve, onKey };
    root.appendChild(backdrop);
    const focusEl = backdrop.querySelector('.modal-foot .btn-primary') || backdrop.querySelector('.modal-close');
    if (focusEl) setTimeout(() => focusEl.focus(), 30);
  });
}

export async function confirmDialog(title, message, { okText = '确定', cancelText = '取消', danger = false } = {}) {
  const res = await openModal({
    title,
    bodyHtml: `<p style="line-height:1.75;word-break:break-word">${esc(message)}</p>`,
    buttons: [
      { label: cancelText, value: false, cls: 'btn-ghost' },
      { label: okText, value: true, cls: danger ? 'btn-danger' : 'btn-primary' },
    ],
  });
  return res === true;
}

// ---------------------------------------------------------------------------
// 下载
// ---------------------------------------------------------------------------
export function downloadText(filename, content, mime = 'application/json') {
  const blob = new Blob([content], { type: `${mime};charset=utf-8` });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  setTimeout(() => { a.remove(); URL.revokeObjectURL(url); }, 500);
}

export function downloadJson(filename, obj) {
  downloadText(filename, JSON.stringify(obj, null, 2), 'application/json');
}

export function stamp() {
  const d = new Date();
  const p = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}_${p(d.getHours())}${p(d.getMinutes())}`;
}

export function escapeRegExp(s) {
  return String(s).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}