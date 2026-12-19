// store.js —— 本地持久化（localStorage）：设置、历史记录、错题本、统计
// 所有数据仅保存在当前浏览器；API Key 只存本机 localStorage，不会写入代码仓库。

const PREFIX = 'math_idea_trainer_v1_';
const K_SETTINGS = PREFIX + 'settings';
const K_HISTORY = PREFIX + 'history';
const K_WRONGBOOK = PREFIX + 'wrongbook';
const K_LAST_RESULT = PREFIX + 'last_result';

export const KNOWLEDGE_TAGS = [
  '函数与导数', '数列', '三角与解三角形', '平面向量', '立体几何',
  '解析几何', '概率与统计', '不等式', '复数', '集合与逻辑',
];
export const QUESTION_TYPES = ['单选', '多选', '填空', '解答'];

export const DEFAULT_SETTINGS = {
  // AI 接口（留空表示使用默认配置：火山方舟豆包 API + DeepSeek V4.1 Flash）
  baseUrl: '',
  apiKey: '',
  model: '',
  reasoningEffort: 'max', // max | high | low | none | ''（不传）
  // 计时
  timerMode: 'adaptive', // adaptive | fixed
  fixedDuration: 120,
  baseDurations: { '单选': 60, '多选': 75, '填空': 75, '解答': 120 },
  difficultyMultipliers: { '3': 0.8, '4': 1.0, '5': 1.3 },
  extraTimeCount: 2,
  extraTimeSeconds: 30,
  timeUpAutoSubmit: true,
  // 语音
  asrLang: 'zh-CN',
  holdToTalk: false,
  useBackendAsr: false,
  // 纠错
  llmCorrect: true,
  removeFillers: true,
  // 体验
  demoMode: false,
  darkMode: false,
};

const LEVEL_KEYS = ['正确', '基本正确', '部分正确', '方向错误'];
export const SCORE_BUCKETS = [
  { key: 'wrong', label: '方向错误', range: '0–29', min: 0, max: 29, cls: 'b1' },
  { key: 'partial', label: '部分正确', range: '30–59', min: 30, max: 59, cls: 'b2' },
  { key: 'basic', label: '基本正确', range: '60–84', min: 60, max: 84, cls: 'b3' },
  { key: 'correct', label: '思路正确', range: '85–100', min: 85, max: 100, cls: 'b4' },
];

function readJSON(key, fallback) {
  try {
    const raw = localStorage.getItem(key);
    if (raw === null || raw === '') return fallback;
    const val = JSON.parse(raw);
    return val === null || val === undefined ? fallback : val;
  } catch (e) {
    console.warn('[store] 读取失败', key, e);
    return fallback;
  }
}

function writeJSON(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
    return true;
  } catch (e) {
    console.warn('[store] 写入失败', key, e);
    return false;
  }
}

function clampNum(v, min, max, fallback) {
  const n = Number(v);
  if (!Number.isFinite(n)) return fallback;
  return Math.min(max, Math.max(min, n));
}

function numOr(v, fallback) {
  const n = Number(v);
  return Number.isFinite(n) ? n : fallback;
}

export function normalizeSettings(input) {
  const s = { ...DEFAULT_SETTINGS, ...(input || {}) };
  s.baseUrl = String(s.baseUrl || '').trim().replace(/\/+$/, '');
  s.apiKey = String(s.apiKey || '').trim();
  s.model = String(s.model || '').trim();
  const effort = String(s.reasoningEffort || '').trim().toLowerCase();
  s.reasoningEffort = ['max', 'high', 'low', 'none', ''].includes(effort) ? effort : 'max';
  s.timerMode = s.timerMode === 'fixed' ? 'fixed' : 'adaptive';
  s.fixedDuration = Math.round(clampNum(s.fixedDuration, 10, 1800, 120));
  const bd = { ...DEFAULT_SETTINGS.baseDurations, ...(input && input.baseDurations ? input.baseDurations : {}) };
  s.baseDurations = {};
  for (const t of QUESTION_TYPES) s.baseDurations[t] = Math.round(clampNum(bd[t], 10, 1200, DEFAULT_SETTINGS.baseDurations[t]));
  const dm = { ...DEFAULT_SETTINGS.difficultyMultipliers, ...(input && input.difficultyMultipliers ? input.difficultyMultipliers : {}) };
  s.difficultyMultipliers = {};
  for (const k of ['3', '4', '5']) s.difficultyMultipliers[k] = clampNum(dm[k], 0.2, 3, DEFAULT_SETTINGS.difficultyMultipliers[k]);
  s.extraTimeCount = Math.round(clampNum(s.extraTimeCount, 0, 10, 2));
  s.extraTimeSeconds = Math.round(clampNum(s.extraTimeSeconds, 5, 300, 30));
  s.timeUpAutoSubmit = !!s.timeUpAutoSubmit;
  s.asrLang = ['zh-CN', 'zh-TW', 'yue-Hant-HK', 'en-US'].includes(s.asrLang) ? s.asrLang : 'zh-CN';
  s.holdToTalk = !!s.holdToTalk;
  s.useBackendAsr = !!s.useBackendAsr;
  s.llmCorrect = !!s.llmCorrect;
  s.removeFillers = !!s.removeFillers;
  s.demoMode = !!s.demoMode;
  s.darkMode = !!s.darkMode;
  return s;
}

export function getSettings() {
  return normalizeSettings(readJSON(K_SETTINGS, {}));
}

export function saveSettings(patch) {
  const next = normalizeSettings({ ...getSettings(), ...(patch || {}) });
  writeJSON(K_SETTINGS, next);
  return next;
}

export function resetSettings() {
  const def = normalizeSettings({});
  writeJSON(K_SETTINGS, def);
  return def;
}

// ---------------------------------------------------------------------------
// 计时规则
// ---------------------------------------------------------------------------
export function calcTimeLimit(question, settings) {
  const s = settings || getSettings();
  if (s.timerMode === 'fixed') {
    return { seconds: Math.max(10, Math.round(Number(s.fixedDuration) || 120)), source: 'fixed' };
  }
  const stored = Number(question && question.time_limit);
  if (Number.isFinite(stored) && stored > 0) {
    return { seconds: Math.max(10, Math.round(stored)), source: 'question' };
  }
  const type = (question && question.type) || '解答';
  const base = Number((s.baseDurations || {})[type]) || 120;
  const stars = String((question && question.difficulty_stars) || 4);
  const mult = Number((s.difficultyMultipliers || {})[stars]);
  const m = Number.isFinite(mult) ? mult : 1.0;
  return {
    seconds: Math.max(10, Math.round(base * m)),
    source: 'rule',
    base,
    type,
    stars: Number(stars) || 4,
    multiplier: m,
  };
}

export function describeTimeRule(question, settings) {
  const t = calcTimeLimit(question, settings);
  if (t.source === 'fixed') return `固定时长模式：${t.seconds} 秒`;
  if (t.source === 'question') return `题库建议时长：${t.seconds} 秒`;
  return `按规则推算：${t.type}基础 ${t.base} 秒 × ${t.stars}★系数 ${t.multiplier} = ${t.seconds} 秒`;
}

// ---------------------------------------------------------------------------
// 历史记录
// ---------------------------------------------------------------------------
function normalizeRecord(r) {
  if (!r || typeof r !== 'object') return null;
  return {
    id: r.id || `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    questionId: r.questionId || (r.question && r.question.id) || '',
    question: r.question || null,
    mode: r.mode === 'demo' ? 'demo' : 'practice',
    raw_text: typeof r.raw_text === 'string' ? r.raw_text : '',
    text: typeof r.text === 'string' ? r.text : '',
    changes: Array.isArray(r.changes) ? r.changes : [],
    score: typeof r.score === 'number' && Number.isFinite(r.score) ? Math.max(0, Math.min(100, Math.round(r.score))) : null,
    level: r.level || '未作答',
    comment: r.comment || '',
    suggestion: r.suggestion || '',
    matched: Array.isArray(r.matched) ? r.matched : [],
    missing: Array.isArray(r.missing) ? r.missing : [],
    matched_method: r.matched_method || '',
    elapsed_seconds: Math.max(0, Math.round(Number(r.elapsed_seconds) || 0)),
    time_limit: Math.max(0, Math.round(Number(r.time_limit) || 0)),
    extended_count: Math.max(0, Math.round(Number(r.extended_count) || 0)),
    extra_seconds: Math.max(0, Math.round(Number(r.extra_seconds) || 0)),
    timed_out: !!r.timed_out,
    is_overtime: !!r.is_overtime,
    auto_submitted: !!r.auto_submitted,
    demo_text: r.demo_text || '',
    self_score: typeof r.self_score === 'number' ? r.self_score : null,
    judge_mode: r.judge_mode || '',
    model: r.model || '',
    timestamp: r.timestamp || new Date().toISOString(),
  };
}

export function getHistory() {
  const arr = readJSON(K_HISTORY, []);
  if (!Array.isArray(arr)) return [];
  return arr.map(normalizeRecord).filter(Boolean);
}

export function addHistory(record) {
  const rec = normalizeRecord(record);
  if (!rec) return null;
  const arr = getHistory();
  arr.unshift(rec);
  // 最多保留最近 3000 条，避免 localStorage 无限膨胀
  if (arr.length > 3000) arr.length = 3000;
  writeJSON(K_HISTORY, arr);
  return rec;
}

export function deleteHistory(id) {
  const arr = getHistory().filter((r) => r.id !== id);
  writeJSON(K_HISTORY, arr);
  return arr;
}

export function clearHistory() {
  writeJSON(K_HISTORY, []);
}

export function getSeenIds() {
  const set = new Set();
  for (const r of getHistory()) {
    if (r.questionId) set.add(r.questionId);
  }
  for (const w of getWrongbook()) {
    if (w.questionId) set.add(w.questionId);
  }
  return Array.from(set);
}

export function getQuestionHistory(questionId) {
  return getHistory().filter((r) => r.questionId === questionId);
}

// ---------------------------------------------------------------------------
// 错题本
// ---------------------------------------------------------------------------
function normalizeWrong(w) {
  if (!w || typeof w !== 'object' || !w.questionId) return null;
  const rec = w.record ? normalizeRecord(w.record) : null;
  return {
    questionId: String(w.questionId),
    addedAt: w.addedAt || new Date().toISOString(),
    record: rec,
  };
}

export function getWrongbook() {
  const arr = readJSON(K_WRONGBOOK, []);
  if (!Array.isArray(arr)) return [];
  return arr.map(normalizeWrong).filter(Boolean);
}

export function saveWrongbook(list) {
  writeJSON(K_WRONGBOOK, list.map(normalizeWrong).filter(Boolean));
}

export function isInWrongbook(questionId) {
  return getWrongbook().some((w) => w.questionId === String(questionId));
}

export function addWrong(questionId, record) {
  if (!questionId) return getWrongbook();
  const list = getWrongbook().filter((w) => w.questionId !== String(questionId));
  list.unshift(normalizeWrong({ questionId, addedAt: new Date().toISOString(), record }));
  saveWrongbook(list);
  return getWrongbook();
}

export function removeWrong(questionId) {
  const list = getWrongbook().filter((w) => w.questionId !== String(questionId));
  saveWrongbook(list);
  return getWrongbook();
}

export function clearWrongbook() {
  writeJSON(K_WRONGBOOK, []);
}

export function exportWrongbook() {
  return {
    app: 'math-idea-trainer',
    type: 'wrongbook',
    version: 1,
    exported_at: new Date().toISOString(),
    count: getWrongbook().length,
    items: getWrongbook(),
  };
}

/** 导入错题本（合并去重，同一题以较新的 addedAt 为准）。返回 {added, updated, total, skipped} */
export function importWrongbook(obj) {
  let items = [];
  if (Array.isArray(obj)) items = obj;
  else if (obj && Array.isArray(obj.items)) items = obj.items;
  else if (obj && Array.isArray(obj.wrongbook)) items = obj.wrongbook;
  if (!items.length) throw new Error('文件中没有找到错题本条目（需要 items 数组或直接是数组）');
  const existing = getWrongbook();
  const map = new Map(existing.map((w) => [w.questionId, w]));
  let added = 0;
  let updated = 0;
  let skipped = 0;
  for (const raw of items) {
    const w = normalizeWrong(raw);
    if (!w) { skipped += 1; continue; }
    const old = map.get(w.questionId);
    if (!old) {
      map.set(w.questionId, w);
      added += 1;
    } else if (String(w.addedAt) > String(old.addedAt)) {
      map.set(w.questionId, w);
      updated += 1;
    } else {
      skipped += 1;
    }
  }
  const merged = Array.from(map.values()).sort((a, b) => String(b.addedAt).localeCompare(String(a.addedAt)));
  saveWrongbook(merged);
  return { added, updated, total: merged.length, skipped };
}

// ---------------------------------------------------------------------------
// 最近一次结果（用于结果页刷新后恢复）
// ---------------------------------------------------------------------------
export function saveLastResult(result) {
  try {
    sessionStorage.setItem(K_LAST_RESULT, JSON.stringify(result));
  } catch (e) {
    console.warn('[store] 保存最近结果失败', e);
  }
}

export function getLastResult() {
  try {
    const raw = sessionStorage.getItem(K_LAST_RESULT);
    return raw ? JSON.parse(raw) : null;
  } catch (e) {
    return null;
  }
}

// ---------------------------------------------------------------------------
// 统计
// ---------------------------------------------------------------------------
export function levelKeyFromScore(score) {
  if (score === null || score === undefined) return 'none';
  if (score >= 85) return 'correct';
  if (score >= 60) return 'basic';
  if (score >= 30) return 'partial';
  return 'wrong';
}

export function levelKeyFromLevel(level) {
  if (level === '正确') return 'correct';
  if (level === '基本正确') return 'basic';
  if (level === '部分正确') return 'partial';
  if (level === '方向错误') return 'wrong';
  return 'none';
}

export function getStats(history, wrongbook) {
  const all = Array.isArray(history) ? history : getHistory();
  const validPractice = all.filter((r) => r.mode !== 'demo' && typeof r.score === 'number');
  const practiceAll = all.filter((r) => r.mode !== 'demo');
  const demo = all.filter((r) => r.mode === 'demo');
  const count = validPractice.length;
  const scoreSum = validPractice.reduce((a, r) => a + r.score, 0);
  const avgScore = count ? Math.round((scoreSum / count) * 10) / 10 : null;
  const bestScore = count ? Math.max(...validPractice.map((r) => r.score)) : null;

  const buckets = SCORE_BUCKETS.map((b) => {
    const n = validPractice.filter((r) => r.score >= b.min && r.score <= b.max).length;
    return { ...b, count: n, percent: count ? Math.round((n / count) * 100) : 0 };
  });

  const byKnowledgeMap = new Map();
  for (const tag of KNOWLEDGE_TAGS) byKnowledgeMap.set(tag, { tag, count: 0, sum: 0, avg: null });
  for (const r of validPractice) {
    const tags = (r.question && Array.isArray(r.question.knowledge) && r.question.knowledge.length)
      ? r.question.knowledge
      : ['未标注'];
    for (const tag of tags) {
      if (!byKnowledgeMap.has(tag)) byKnowledgeMap.set(tag, { tag, count: 0, sum: 0, avg: null });
      const cell = byKnowledgeMap.get(tag);
      cell.count += 1;
      cell.sum += r.score;
    }
  }
  const byKnowledge = Array.from(byKnowledgeMap.values())
    .map((c) => ({ tag: c.tag, count: c.count, avg: c.count ? Math.round((c.sum / c.count) * 10) / 10 : null }))
    .sort((a, b) => (b.avg ?? -1) - (a.avg ?? -1));

  const nAll = practiceAll.length;
  const timedOut = practiceAll.filter((r) => r.timed_out).length;
  const overtime = practiceAll.filter((r) => r.is_overtime).length;
  const extended = practiceAll.filter((r) => r.extended_count > 0).length;
  const totalSeconds = practiceAll.reduce((a, r) => a + (r.elapsed_seconds || 0), 0);
  const autoSubmitted = practiceAll.filter((r) => r.auto_submitted).length;

  const uniqueQuestions = new Set(practiceAll.map((r) => r.questionId).filter(Boolean)).size;
  const wrongCount = Array.isArray(wrongbook) ? wrongbook.length : getWrongbook().length;

  return {
    totalAttempts: nAll,
    count,
    avgScore,
    bestScore,
    buckets,
    byKnowledge,
    timeoutCount: timedOut,
    timeoutRate: nAll ? Math.round((timedOut / nAll) * 1000) / 10 : 0,
    overtimeCount: overtime,
    overtimeRate: nAll ? Math.round((overtime / nAll) * 1000) / 10 : 0,
    extendCount: extended,
    extendRate: nAll ? Math.round((extended / nAll) * 1000) / 10 : 0,
    autoSubmittedCount: autoSubmitted,
    autoSubmitRate: nAll ? Math.round((autoSubmitted / nAll) * 1000) / 10 : 0,
    totalSeconds,
    avgElapsed: nAll ? Math.round(totalSeconds / nAll) : 0,
    uniqueQuestions,
    wrongCount,
    demoCount: demo.length,
  };
}

// 导出/导入设置（便捷备份，不含历史）
export function exportSettings() {
  return { app: 'math-idea-trainer', type: 'settings', version: 1, exported_at: new Date().toISOString(), settings: getSettings() };
}

export function clearAllLocalData() {
  for (const k of [K_SETTINGS, K_HISTORY, K_WRONGBOOK, K_LAST_RESULT]) {
    try { localStorage.removeItem(k); } catch (e) { /* ignore */ }
  }
  try { sessionStorage.removeItem(K_LAST_RESULT); } catch (e) { /* ignore */ }
  return DEFAULT_SETTINGS;
}

export { LEVEL_KEYS };