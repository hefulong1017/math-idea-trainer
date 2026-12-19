// app.js —— 压轴思路 · 高中数学限时思路训练（主应用：路由、页面渲染、计时、语音、判分流程）

import {
  KNOWLEDGE_TAGS, QUESTION_TYPES, SCORE_BUCKETS,
  getSettings, saveSettings, resetSettings, calcTimeLimit, describeTimeRule,
  getHistory, addHistory, clearHistory, getSeenIds, getQuestionHistory,
  getWrongbook, addWrong, removeWrong, isInWrongbook, exportWrongbook, importWrongbook,
  saveLastResult, getLastResult, getStats, levelKeyFromScore, exportSettings,
} from './store.js';

import {
  esc, escAttr, fmtMath, icon, fmtMMSS, fmtDuration, fmtDateTime, fmtShortDate,
  starsHtml, levelChipClass, levelKey, originInfo, originBadge, typeChip, questionSnapshot,
  toast, openModal, closeModal, confirmDialog, downloadJson, downloadText, stamp, safeUrl, plainPreview,
} from './ui.js';

import { MathCorrector, FALLBACK_LEXICON } from './corrector.js';

import {
  SpeechController, BackendRecorder, isWebSpeechSupported, isRecorderSupported,
  isSecureForMic, speechErrorMessage,
} from './speech.js';

import {
  getHealth, getConfig, getLexicon, getBankIndex, listQuestions, randomQuestion,
  getQuestion, getSolution, uploadQuestions, judgeAnswer, correctText, chatCompletion,
  demoSolution, supplementMethods, transcribeAudio, credsFromSettings,
} from './ai.js';

// ---------------------------------------------------------------------------
// 全局状态
// ---------------------------------------------------------------------------
const app = {
  ready: false,
  backendOk: false,
  config: null,
  index: null,
  lexicon: null,
  corrector: null,
  settings: getSettings(),
  filters: { type: '', knowledge: '', year: '', region: '', origin: '', preferUnseen: true },
  page: 1,
  pageSize: 8,
  listLoading: false,
  route: 'home',
  practice: null,
  result: null,
  timerHandle: null,
  speech: null,
  recorder: null,
  loadToken: 0,
  lastHash: '',
  speechUiRaf: 0,
  recentHistoryShown: 12,
};

const RING_CIRCUMFERENCE = 2 * Math.PI * 70; // 439.82

const METER_WEIGHTS = [0.28, 0.48, 0.68, 0.86, 1.0, 0.9, 0.74, 0.58, 0.52, 0.68, 0.88, 1.0, 0.84, 0.64, 0.44, 0.28];
const BANNER_QUESTION_TOTAL_TARGET = 10000;

const appEl = () => document.getElementById('app');

function setAppHtml(html) {
  const el = appEl();
  if (el) el.innerHTML = html;
}

function safeText(v) {
  return typeof v === 'string' ? v : (v === null || v === undefined ? '' : String(v));
}

function clamp(n, min, max) {
  return Math.min(max, Math.max(min, n));
}

function pct(part, total) {
  if (!total) return 0;
  return Math.round((part / total) * 1000) / 10;
}

// ---------------------------------------------------------------------------
// 初始化与路由
// ---------------------------------------------------------------------------
function applyTheme() {
  const dark = !!app.settings.darkMode;
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  const btn = document.getElementById('themeToggle');
  if (btn) {
    btn.innerHTML = icon(dark ? 'sun' : 'moon');
    btn.title = dark ? '切换到浅色模式' : '切换到深色模式';
  }
}

function setupHeader() {
  document.querySelectorAll('.nav-ico').forEach((el) => {
    const name = el.dataset.icon || 'home';
    el.innerHTML = icon(name);
  });
  const btn = document.getElementById('themeToggle');
  if (btn && !btn.dataset.bound) {
    btn.dataset.bound = '1';
    btn.addEventListener('click', () => {
      app.settings = saveSettings({ darkMode: !app.settings.darkMode });
      applyTheme();
      const cb = document.getElementById('setDarkMode');
      if (cb) cb.checked = !!app.settings.darkMode;
    });
  }
}

function parseRoute() {
  const raw = (location.hash || '#/home').replace(/^#\/?/, '');
  const [path, qs] = raw.split('?');
  const name = (path || 'home').trim() || 'home';
  const params = new URLSearchParams(qs || '');
  return { name, params };
}

function updateNavActive(name) {
  document.querySelectorAll('#mainNav a').forEach((a) => {
    a.classList.toggle('active', a.dataset.nav === name);
  });
}

function navigate(hash) {
  if (location.hash === hash) {
    renderRoute();
    return;
  }
  // 离开做题页时暂停计时与语音（不丢状态）
  if (app.route === 'practice' && !hash.startsWith('#/practice')) {
    leavePracticeTemporarily();
  }
  location.hash = hash;
}

function onHashChange() {
  if (!app.ready) return;
  const prevRoute = app.route;
  if (prevRoute === 'practice') {
    const nxt = parseRoute();
    if (nxt.name !== 'practice') leavePracticeTemporarily();
  }
  closeModal(null);
  renderRoute();
}

function leavePracticeTemporarily() {
  const p = app.practice;
  if (!p) return;
  if (p.phase === 'running' && !p.paused && !p.timedOut) {
    pausePracticeTimer();
  }
  if (p.speechActive || p.speechStarting || (app.speech && app.speech.isActive())) {
    // 临时离开：结束本次识别并保留已识别文字
    if (app.speech && app.speech.isActive()) stopSpeech();
  }
  if (app.recorder && app.recorder.isRecording()) {
    try { app.recorder.cancel(); } catch (e) { /* ignore */ }
    app.recorder = null;
    p.speechActive = false; p.speechStarting = false; p.speechBusy = false;
  }
}

function renderRoute() {
  const { name, params } = parseRoute();
  app.route = name;
  updateNavActive(name);
  window.scrollTo({ top: 0, behavior: 'auto' });
  switch (name) {
    case 'home': renderHome(); break;
    case 'practice': renderPractice(params); break;
    case 'result': renderResult(); break;
    case 'wrong': renderWrong(); break;
    case 'stats': renderStats(); break;
    case 'settings': renderSettings(); break;
    default: navigate('#/home'); break;
  }
}

async function init() {
  setupHeader();
  applyTheme();
  setAppHtml(`<div class="loading-screen"><div class="spinner"></div><p>正在连接后端并加载题库…</p></div>`);
  try {
    await getHealth();
    app.backendOk = true;
  } catch (err) {
    app.backendOk = false;
    renderOffline(err);
    return;
  }
  const [lexRes, idxRes, cfgRes] = await Promise.allSettled([getLexicon(), getBankIndex(), getConfig()]);
  if (lexRes.status === 'fulfilled' && lexRes.value) {
    app.lexicon = lexRes.value;
  } else {
    app.lexicon = FALLBACK_LEXICON;
    toast('数学词表加载失败，已使用内置精简词表（离线纠错仍可用）', 'warn', 3600);
  }
  app.corrector = new MathCorrector(app.lexicon);
  if (idxRes.status === 'fulfilled' && idxRes.value) {
    app.index = idxRes.value;
  } else {
    try { app.index = await getBankIndex(); } catch (e) { app.index = null; }
  }
  app.config = cfgRes.status === 'fulfilled' ? cfgRes.value : null;
  app.settings = getSettings();
  app.ready = true;
  if (!location.hash || location.hash === '#') {
    try { history.replaceState(null, '', '#/home'); } catch (e) { location.hash = '#/home'; }
  }
  if (!app.hashListenerBound) {
    app.hashListenerBound = true;
    window.addEventListener('hashchange', onHashChange);
  }
  renderRoute();
}

function renderOffline(err) {
  setAppHtml(`
    <div class="card lg" style="max-width:720px;margin:32px auto">
      <div class="empty" style="padding:18px 6px">
        <div class="e-ico" style="color:var(--danger)">${icon('alert')}</div>
        <h3>无法连接后端服务</h3>
        <p style="max-width:560px;margin:0 auto;line-height:1.75">${esc(err && err.message ? err.message : '请确认后端已启动。')}</p>
      </div>
      <div class="callout info" style="margin-top:6px">
        <span class="c-ico">${icon('info')}</span>
        <div>
          <strong>正确启动方式</strong>
          <ol style="margin:6px 0 0;padding-left:20px;line-height:1.85">
            <li>在项目根目录双击 <code>start.bat</code>（等价于 <code>uvicorn backend.app:app --port 8000</code>）；</li>
            <li>浏览器打开 <a href="http://127.0.0.1:8000" target="_blank" rel="noopener">http://127.0.0.1:8000</a>（localhost 下麦克风可用）；</li>
            <li>只用 <code>python -m http.server</code> 打开前端时没有 <code>/api</code>，判分、纠错、导入与题库接口都不可用。</li>
          </ol>
        </div>
      </div>
      <div class="center mt-16"><button class="btn btn-primary" id="retryInitBtn">${icon('refresh')} 重试连接</button></div>
    </div>`);
  const btn = document.getElementById('retryInitBtn');
  if (btn) btn.addEventListener('click', () => init());
}

async function refreshBankIndex() {
  try {
    const idx = await getBankIndex();
    if (idx) app.index = idx;
  } catch (e) { /* 保留旧索引 */ }
  return app.index;
}

// ---------------------------------------------------------------------------
// 通用小组件
// ---------------------------------------------------------------------------
function apiKeyWarningHtml() {
  const envOk = !!(app.config && app.config.env_ai_configured);
  const localOk = !!(app.settings.apiKey && app.settings.apiKey.trim());
  if (envOk || localOk) return '';
  return `<div class="callout warn mt-12">
    <span class="c-ico">${icon('alert')}</span>
    <div><strong>尚未配置 AI API Key：</strong>AI 判分、LLM 纠错与演示不可用；本地纠错和语音识别输入仍可使用。
    请到 <a href="#/settings">设置页</a> 填写 API Key，或在项目根目录 <code>.env</code> 中配置 <code>AI_API_KEY</code> 后重启后端。</div>
  </div>`;
}

function changesListHtml(changes, limit = 14) {
  if (!changes || !changes.length) return '';
  const shown = changes.slice(0, limit);
  return `<ul class="diff-list">${shown.map((c) => {
    const typeLabel = c.type === 'llm' ? 'LLM' : c.type === 'context' ? '语境' : '本地';
    const reason = c.reason ? `（${esc(c.reason)}）` : '';
    return `<li><span class="chip sm">${esc(typeLabel)}</span><span class="from">${esc(c.from)}</span><span>→</span><span class="to">${esc(c.to)}</span><span class="muted">${reason}</span></li>`;
  }).join('')}${changes.length > limit ? `<li class="muted">…另有 ${changes.length - limit} 条纠错记录</li>` : ''}</ul>`;
}

function changesTableHtml(changes) {
  if (!changes || !changes.length) return '';
  return `<div class="table-wrap mt-12"><table class="change-table">
    <thead><tr><th style="width:76px">方式</th><th>识别/原文</th><th>纠正后</th><th>说明</th></tr></thead>
    <tbody>${changes.map((c) => {
      const label = c.type === 'llm' ? 'LLM 纠错' : c.type === 'context' ? '语境纠错' : '本地规则';
      return `<tr><td><span class="chip sm">${esc(label)}</span></td><td class="from">${esc(safeText(c.from))}</td><td class="to">${esc(safeText(c.to))}</td><td class="muted">${esc(safeText(c.reason))}</td></tr>`;
    }).join('')}</tbody>
  </table></div>`;
}

function setBtnLoading(btn, loading, loadingText = '处理中…') {
  if (!btn) return;
  if (loading) {
    if (!btn.dataset.origHtml) btn.dataset.origHtml = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = `<span class="spinner sm"></span> ${esc(loadingText)}`;
  } else {
    btn.disabled = false;
    if (btn.dataset.origHtml) { btn.innerHTML = btn.dataset.origHtml; delete btn.dataset.origHtml; }
  }
}

function buildRandomPayload() {
  const f = app.filters;
  const payload = {
    type: f.type || null,
    knowledge: f.knowledge || null,
    year: f.year ? Number(f.year) : null,
    region: f.region || null,
    origin: f.origin || null,
    include_ai: true,
    prefer_unseen: !!f.preferUnseen,
  };
  if (f.preferUnseen) payload.seen_ids = getSeenIds().slice(0, 1000);
  return payload;
}

function buildListQuery() {
  const f = app.filters;
  const params = {
    page: app.page,
    page_size: app.pageSize,
    include_ai: true,
  };
  if (f.type) params.type = f.type;
  if (f.knowledge) params.knowledge = f.knowledge;
  if (f.year) params.year = Number(f.year);
  if (f.region) params.region = f.region;
  if (f.origin) params.origin = f.origin;
  return params;
}

// ---------------------------------------------------------------------------
// 首页
// ---------------------------------------------------------------------------
async function renderHome() {
  await refreshBankIndex();
  const idx = app.index || { total: 0, by_type: {}, by_knowledge: {}, by_origin: {}, years: [], regions: [] };
  const seen = getSeenIds();
  const history = getHistory();
  const stats = getStats(history);
  const total = Number(idx.total) || 0;
  const originMap = idx.by_origin || {};
  const realCount = Number(originMap.real_exam || 0) + Number(originMap.real || 0);
  const mockCount = Number(originMap.mock_exam || 0);
  const f = app.filters;
  const years = Array.isArray(idx.years) ? idx.years : [];
  const regions = Array.isArray(idx.regions) ? idx.regions : [];
  const knowledgeMap = idx.by_knowledge || {};

  const knowledgeOptions = ['<option value="">全部知识点</option>']
    .concat(KNOWLEDGE_TAGS.map((k) => `<option value="${escAttr(k)}" ${f.knowledge === k ? 'selected' : ''}>${esc(k)}（${Number(knowledgeMap[k] || 0)}）</option>`))
    .join('');
  const typeOptions = ['<option value="">全部题型</option>']
    .concat(QUESTION_TYPES.map((t) => `<option value="${escAttr(t)}" ${f.type === t ? 'selected' : ''}>${esc(t)}</option>`))
    .join('');
  const yearOptions = ['<option value="">全部年份</option>']
    .concat(years.map((y) => `<option value="${escAttr(y)}" ${String(f.year) === String(y) ? 'selected' : ''}>${esc(y)} 年</option>`))
    .join('');
  const regionOptions = ['<option value="">全部地区</option>']
    .concat(regions.map((r) => `<option value="${escAttr(r)}" ${f.region === r ? 'selected' : ''}>${esc(r)}</option>`))
    .join('');
  const originOptions = [
    ['', '全部来源'],
    ['real_exam', '高考真题（公开来源）'],
    ['mock_exam', '模拟压轴题（公开来源）'],
    ['real', '用户导入题'],
  ].map(([v, label]) => `<option value="${escAttr(v)}" ${f.origin === v ? 'selected' : ''}>${esc(label)}</option>`).join('');

  const sourceCallout = `
    <div class="callout success mt-16">
      <span class="c-ico">${icon('check')}</span>
      <div>
        当前题库共 <strong>${total}</strong> 道，全部为公开来源可追溯试题：高考真题 <strong>${realCount}</strong> 道
        （2016–2026 年，来源为开源项目 LightYourJourney/gaokao-math-latex，CC BY 4.0）、
        各地新高考模拟卷压轴题 <strong>${mockCount}</strong> 道（近十年各地一模/二模/联考/调研/质检末两题，据高考直通车公开文章与公开整理仓库整理）。
        已移除全部 AI 生成题，不再用 AI 凑数；每道题均附公开来源链接与整理说明。
      </div>
    </div>`;

  const staticCallout = (app.config && app.config.static_mode) ? `
    <div class="callout info mt-16">
      <span class="c-ico">${icon('info')}</span>
      <div>
        <strong>GitHub Pages 公共静态版：</strong>题库、倒计时、语音识别（Chrome/Edge）、本地纠错、错题本与统计可直接使用。
        AI 判分 / LLM 纠错 / 演示模式已默认接入<strong>火山方舟（豆包）API</strong>，调用 <strong>DeepSeek V4.1 Flash</strong>（<code>deepseek-v4-1-flash-261214</code>，最高推理强度 <code>max</code>）；你只需到「设置」填写<strong>自己的火山方舟 API Key</strong>（只保存在本机浏览器，由浏览器直接请求）。
        网页内导入题库与后端 ASR 在静态版不可用，本地完整版（FastAPI）仍保留全部功能。
      </div>
    </div>` : '';

  setAppHtml(`
    <section class="hero">
      <div class="hero-kicker">${icon('zap')} 高考压轴 · 限时思路训练</div>
      <h1>看到压轴题，30 秒内说出你的思路</h1>
      <p>随机抽取压轴题 → 按题目难度自适应倒计时 → 语音说出解题思路 → AI 按阅卷标准打分并指出命中点与缺失点 → 判分后才展示参考答案与详细解析（全部为公开来源试题：高考真题附开源作者完整解析，各地模拟压轴题附公开参考答案与解析）。</p>
      <div class="hero-actions">
        <button type="button" class="btn btn-white btn-lg" id="startPracticeBtn">${icon('play')} 开始练习</button>
        <button type="button" class="btn btn-ghost-light" id="importBankBtn">${icon('upload')} 导入题库</button>
        <a class="btn btn-ghost-light" href="#/settings">${icon('settings')} 设置 / API Key</a>
      </div>
    </section>

    <section class="stat-grid">
      <div class="stat-card accent"><div class="s-label">${icon('book')} 题库总量</div><div class="s-value">${total}</div><div class="s-sub">高考真题 + 模拟压轴题 · 10 个知识点</div></div>
      <div class="stat-card"><div class="s-label">${icon('flag')} 高考真题</div><div class="s-value">${realCount}</div><div class="s-sub">2016–2026 · 附来源链接</div></div>
      <div class="stat-card"><div class="s-label">${icon('zap')} 模拟压轴题</div><div class="s-value">${mockCount}</div><div class="s-sub">各地新高考模拟卷 · 附公开解析</div></div>
      <div class="stat-card"><div class="s-label">${icon('target')} 已做 / 平均分</div><div class="s-value">${seen.length}</div><div class="s-sub">${stats.count ? `有效判分 ${stats.count} 次 · 平均 ${stats.avgScore} 分` : '还没有练习记录'}</div></div>
    </section>
    ${sourceCallout}
    ${staticCallout}

    <div class="home-layout mt-16">
      <div class="card">
        <div class="card-title"><span class="ico">${icon('search')}</span>筛选题目</div>
        <div class="filters-grid">
          <div class="field"><label for="fType">题型</label><select class="select" id="fType" data-filter="type">${typeOptions}</select></div>
          <div class="field"><label for="fKnowledge">知识点</label><select class="select" id="fKnowledge" data-filter="knowledge">${knowledgeOptions}</select></div>
          <div class="field"><label for="fYear">年份</label><select class="select" id="fYear" data-filter="year">${yearOptions}</select></div>
          <div class="field"><label for="fRegion">地区</label><select class="select" id="fRegion" data-filter="region">${regionOptions}</select></div>
          <div class="field"><label for="fOrigin">来源</label><select class="select" id="fOrigin" data-filter="origin">${originOptions}</select></div>
        </div>
        <div class="filter-actions">
          <label class="check-row" style="padding:0;margin-right:6px">
            <input type="checkbox" id="fPreferUnseen" ${f.preferUnseen ? 'checked' : ''} />
            <span class="cr-text"><strong>优先做没做过的</strong></span>
          </label>
          <span class="grow"></span>
          <button type="button" class="btn btn-ghost btn-sm" id="resetFiltersBtn">${icon('refresh')} 清空筛选</button>
          <button type="button" class="btn btn-primary" id="startPracticeBtn2">${icon('play')} 按当前条件随机抽题</button>
        </div>
        <div id="homeErrorBox"></div>
      </div>

      <div class="card">
        <div class="flex items-center justify-between wrap gap-8" style="margin-bottom:12px">
          <div class="card-title" style="margin-bottom:0"><span class="ico">${icon('list')}</span>题目列表</div>
          <span class="small muted" id="homeListSummary">加载中…</span>
        </div>
        <div id="homeListBox"><div class="inline-loading"><span class="spinner sm"></span> 正在加载题目列表…</div></div>
        <div id="homePager"></div>
      </div>
    </div>
  `);

  // 绑定：首屏事件
  const bindStart = (btn) => {
    if (!btn) return;
    btn.addEventListener('click', () => startRandomPractice(btn));
  };
  bindStart(document.getElementById('startPracticeBtn'));
  bindStart(document.getElementById('startPracticeBtn2'));

  document.getElementById('importBankBtn').addEventListener('click', openImportModal);

  document.querySelectorAll('[data-filter]').forEach((sel) => {
    sel.addEventListener('change', () => {
      const key = sel.dataset.filter;
      app.filters[key] = sel.value;
      app.page = 1;
      loadHomeList();
    });
  });
  const preferUnseenEl = document.getElementById('fPreferUnseen');
  if (preferUnseenEl) {
    preferUnseenEl.addEventListener('change', () => {
      app.filters.preferUnseen = preferUnseenEl.checked;
    });
  }
  document.getElementById('resetFiltersBtn').addEventListener('click', () => {
    app.filters = { type: '', knowledge: '', year: '', region: '', origin: '', preferUnseen: true };
    app.page = 1;
    renderHome();
  });

  await loadHomeList();
}

let homeListToken = 0;
async function loadHomeList() {
  const box = document.getElementById('homeListBox');
  const pager = document.getElementById('homePager');
  const summary = document.getElementById('homeListSummary');
  if (!box) return;
  const token = ++homeListToken;
  box.innerHTML = `<div class="inline-loading"><span class="spinner sm"></span> 正在加载题目列表…</div>`;
  if (pager) pager.innerHTML = '';
  try {
    const res = await listQuestions(buildListQuery());
    if (token !== homeListToken) return;
    if (summary) summary.textContent = `共 ${res.total} 道 · 第 ${res.page} / ${Math.max(1, res.total_pages)} 页`;
    if (!res.total) {
      box.innerHTML = `<div class="empty">
        <div class="e-ico">${icon('search')}</div>
        <h3>没有符合条件的题目</h3>
        <p>当前筛选条件下没有结果。建议：清空“知识点”或“地区”，或把“来源”改为“全部来源”，也可以切换题型/年份再试。</p>
        <div class="mt-12"><button type="button" class="btn btn-primary" id="emptyClearFiltersBtn">${icon('refresh')} 清空筛选条件</button></div>
      </div>`;
      const b = document.getElementById('emptyClearFiltersBtn');
      if (b) b.addEventListener('click', () => {
        app.filters = { type: '', knowledge: '', year: '', region: '', origin: '', preferUnseen: true };
        app.page = 1;
        renderHome();
      });
      return;
    }
    box.innerHTML = `<div class="q-list">${res.items.map((q) => {
      const oi = originInfo(q);
      return `<div class="q-item">
        <div class="q-main">
          <div class="q-meta">
            ${typeChip(q.type)} ${starsHtml(q.difficulty_stars)}
            <span class="chip ${oi.cls}">${esc(oi.text)}</span>
            ${(q.knowledge || []).map((k) => `<span class="chip">${esc(k)}</span>`).join('')}
          </div>
          <div class="small muted">${esc(q.year)} 年 · ${esc(q.region)} · ${esc(q.exam)} · 第 ${esc(q.number)} 题</div>
          <div class="q-stem mt-4">${fmtMath(q.stem || '')}</div>
        </div>
        <div class="q-side">
          <button type="button" class="btn btn-soft btn-sm" data-practice-qid="${escAttr(q.id)}">${icon('play')} 练这题</button>
        </div>
      </div>`;
    }).join('')}</div>`;
    box.querySelectorAll('[data-practice-qid]').forEach((btn) => {
      btn.addEventListener('click', () => startSpecificPractice(btn.dataset.practiceQid));
    });
    if (pager) {
      pager.innerHTML = `<div class="pager">
        <button type="button" class="btn btn-sm btn-ghost" id="pgPrev" ${res.page <= 1 ? 'disabled' : ''}>${icon('arrowLeft')} 上一页</button>
        <span class="pg-info">第 ${res.page} / ${res.total_pages} 页 · 共 ${res.total} 道</span>
        <button type="button" class="btn btn-sm btn-ghost" id="pgNext" ${res.page >= res.total_pages ? 'disabled' : ''}>下一页 ${icon('arrowRight')}</button>
      </div>`;
      const prev = document.getElementById('pgPrev');
      const next = document.getElementById('pgNext');
      if (prev) prev.addEventListener('click', () => { if (app.page > 1) { app.page -= 1; loadHomeList(); window.scrollTo({ top: document.getElementById('homeListBox').offsetTop - 120, behavior: 'smooth' }); } });
      if (next) next.addEventListener('click', () => { if (app.page < res.total_pages) { app.page += 1; loadHomeList(); window.scrollTo({ top: document.getElementById('homeListBox').offsetTop - 120, behavior: 'smooth' }); } });
    }
  } catch (err) {
    if (token !== homeListToken) return;
    if (summary) summary.textContent = '加载失败';
    box.innerHTML = `<div class="callout danger"><span class="c-ico">${icon('alert')}</span><div class="grow"><strong>题目列表加载失败：</strong>${esc(err.message || '未知错误')}<div class="mt-8"><button type="button" class="btn btn-sm btn-primary" id="retryHomeListBtn">${icon('refresh')} 重试</button></div></div></div>`;
    const rb = document.getElementById('retryHomeListBtn');
    if (rb) rb.addEventListener('click', loadHomeList);
  }
}

function showHomeError(err) {
  const box = document.getElementById('homeErrorBox');
  const msg = err && err.message ? err.message : '抽题失败，请重试。';
  const html = `<div class="callout danger mt-12"><span class="c-ico">${icon('alert')}</span><div class="grow"><strong>抽题失败：</strong>${esc(msg)}<div class="small muted mt-4">如果提示“没有题目”，请放宽筛选条件（清空知识点/地区，或切换题型/年份）。</div><div class="mt-8"><button type="button" class="btn btn-sm btn-primary" id="retryRandomBtn">${icon('refresh')} 重试</button></div></div></div>`;
  if (box) {
    box.innerHTML = html;
    const rb = document.getElementById('retryRandomBtn');
    if (rb) rb.addEventListener('click', () => startRandomPractice(rb));
  }
  toast(msg, 'error', 3600);
}

async function startRandomPractice(triggerBtn) {
  if (triggerBtn) setBtnLoading(triggerBtn, true, '抽题中…');
  try {
    const q = await randomQuestion(buildRandomPayload());
    stopPracticeSession();
    app.practice = null;
    navigate(`#/practice?qid=${encodeURIComponent(q.id)}&t=${Date.now()}`);
  } catch (err) {
    showHomeError(err);
  } finally {
    if (triggerBtn) setBtnLoading(triggerBtn, false);
  }
}

async function startSpecificPractice(qid) {
  stopPracticeSession();
  app.practice = null;
  navigate(`#/practice?qid=${encodeURIComponent(qid)}&fresh=1&t=${Date.now()}`);
}

// ---------------------------------------------------------------------------
// 导入题库
// ---------------------------------------------------------------------------
function importReportHtml(rep, dryRun) {
  const errors = Array.isArray(rep.errors) ? rep.errors : [];
  return `<div class="import-report">
    <div class="callout ${rep.invalid ? 'warn' : 'success'}">
      <span class="c-ico">${icon(rep.invalid ? 'alert' : 'check')}</span>
      <div><strong>${dryRun ? '校验完成（DRY-RUN，未写入）' : (rep.imported + rep.updated > 0 ? '导入完成' : '未写入新题目')}</strong>
      ${rep.fatal ? `<div class="mt-4">${esc(rep.fatal)}</div>` : ''}</div>
    </div>
    <div class="rep-grid">
      <div class="rep-cell"><b>${rep.total_rows ?? 0}</b><span>总行数</span></div>
      <div class="rep-cell"><b>${rep.valid ?? 0}</b><span>校验通过</span></div>
      <div class="rep-cell"><b>${rep.invalid ?? 0}</b><span>校验失败</span></div>
      <div class="rep-cell"><b>${rep.duplicates ?? 0}</b><span>重复跳过</span></div>
      ${dryRun ? '' : `<div class="rep-cell"><b>${rep.imported ?? 0}</b><span>新写入</span></div>
      <div class="rep-cell"><b>${rep.updated ?? 0}</b><span>覆盖更新</span></div>
      <div class="rep-cell"><b>${(rep.index && rep.index.total) ?? '—'}</b><span>题库总量</span></div>
      <div class="rep-cell"><b>${rep.index && rep.index.by_origin ? (rep.index.by_origin.real_exam || 0) : '—'}</b><span>可追溯真题</span></div>`}
    </div>
    ${errors.length ? `<div class="small muted">错误明细（最多显示 20 条，共 ${errors.length} 条）：</div><ul class="err-list">${errors.slice(0, 20).map((e) => `<li>第 ${esc(e.row)} 行${e.id ? `（id=${esc(e.id)}）` : ''}：${esc((e.errors || []).join('；'))}</li>`).join('')}</ul>` : ''}
  </div>`;
}

function openImportModal() {
  const bodyHtml = `
    <div class="field">
      <label for="importFile">选择题库文件（.json / .csv / .xlsx，最大 5MB）</label>
      <input type="file" id="importFile" class="input" accept=".json,.csv,.xlsx,application/json,text/csv" />
      <span class="hint">JSON 可为题目数组或 <code>{"questions":[...]}</code>；CSV/Excel 表头需包含 id、type、stem、answer、methods 等字段（<code>methods</code> 为 JSON 字符串）。</span>
    </div>
    <label class="check-row mt-8">
      <input type="checkbox" id="importReplace" />
      <span class="cr-text"><strong>覆盖同 id 的已有题目</strong><small>不勾选时，库内已存在的 id 会被当作重复跳过。</small></span>
    </label>
    <div class="callout info mt-8">
      <span class="c-ico">${icon('info')}</span>
      <div>建议先点“仅校验（dry-run）”查看校验报告，再执行导入。导入不会绕过校验：<code>methods</code> 至少 3 种（或标 <code>methods_limited: true</code>）、知识点必须属于 10 个固定标签。</div>
    </div>
    <div id="importReportBox" class="mt-12"></div>`;

  openModal({
    title: '导入题库',
    bodyHtml,
    wide: true,
    buttons: [
      { label: '关闭', value: 'close', cls: 'btn-ghost' },
      {
        label: '仅校验（dry-run）',
        cls: 'btn-soft',
        onClick: async (btn) => {
          await doImportUpload(btn, true);
          return false;
        },
      },
      {
        label: '导入题库',
        cls: 'btn-primary',
        onClick: async (btn) => {
          await doImportUpload(btn, false);
          return false;
        },
      },
    ],
  }).then(() => {
    if (app.route === 'home') renderHome();
  });
}

async function doImportUpload(btn, dryRun) {
  const fileEl = document.getElementById('importFile');
  const box = document.getElementById('importReportBox');
  const file = fileEl && fileEl.files && fileEl.files[0];
  if (!file) {
    toast('请先选择一个 .json / .csv / .xlsx 文件', 'warn');
    return;
  }
  if (file.size > 5 * 1024 * 1024) {
    toast('文件超过 5MB 上限，请拆分后再导入', 'warn');
    return;
  }
  const replaceEl = document.getElementById('importReplace');
  const replaceExisting = !!(replaceEl && replaceEl.checked);
  const orig = btn.innerHTML;
  btn.disabled = true;
  btn.innerHTML = `<span class="spinner sm"></span> 处理中…`;
  try {
    const rep = await uploadQuestions(file, { dryRun, replaceExisting });
    if (box) box.innerHTML = importReportHtml(rep, dryRun);
    if (dryRun) {
      toast(rep.invalid ? `校验完成：${rep.valid} 条通过，${rep.invalid} 条有误` : `校验通过：${rep.valid} 条可导入`, rep.invalid ? 'warn' : 'success');
    } else {
      await refreshBankIndex();
      toast(`导入完成：新增 ${rep.imported ?? 0} 道，覆盖更新 ${rep.updated ?? 0} 道`, 'success');
    }
  } catch (err) {
    if (box) box.innerHTML = `<div class="callout danger"><span class="c-ico">${icon('alert')}</span><div>${esc(err.message || '导入失败')}</div></div>`;
    toast(err.message || '导入失败', 'error', 4200);
  } finally {
    btn.disabled = false;
    btn.innerHTML = orig;
  }
}

// ---------------------------------------------------------------------------
// 计时器（练习 / 演示通用）
// ---------------------------------------------------------------------------
function getElapsedMs(p) {
  if (!p) return 0;
  let ms = p.elapsedAccum || 0;
  if (p.phase === 'running' && !p.paused && p.runStartedAt) {
    ms += Date.now() - p.runStartedAt;
  }
  if (p.timedOut) ms = Math.min(ms, p.totalSeconds * 1000);
  return Math.max(0, ms);
}

function clearPracticeTimer() {
  if (app.timerHandle) {
    clearInterval(app.timerHandle);
    app.timerHandle = null;
  }
}

function pausePracticeTimer() {
  const p = app.practice;
  if (!p || p.phase !== 'running' || p.paused) return;
  const now = Date.now();
  if (p.runStartedAt) p.elapsedAccum = (p.elapsedAccum || 0) + (now - p.runStartedAt);
  p.remainingMs = Math.max(0, (p.endAt || now) - now);
  p.paused = true;
  clearPracticeTimer();
}

function resumePracticeTimer() {
  const p = app.practice;
  if (!p || p.phase !== 'running' || !p.paused || p.timedOut || p.remainingMs <= 0) return;
  clearPracticeTimer();
  p.paused = false;
  p.runStartedAt = Date.now();
  p.endAt = p.runStartedAt + p.remainingMs;
  app.timerHandle = setInterval(tickPracticeTimer, 200);
  tickPracticeTimer();
}

function startPracticeTimer() {
  const p = app.practice;
  if (!p) return;
  clearPracticeTimer();
  p.paused = false;
  p.runStartedAt = Date.now();
  p.endAt = p.runStartedAt + p.remainingMs;
  app.timerHandle = setInterval(tickPracticeTimer, 200);
  tickPracticeTimer();
}

function tickPracticeTimer() {
  const p = app.practice;
  if (!p || p.phase !== 'running' || p.paused) return;
  const now = Date.now();
  const rem = p.endAt - now;
  if (rem <= 0) {
    const runMs = now - p.runStartedAt;
    p.elapsedAccum = (p.elapsedAccum || 0) + Math.max(0, runMs);
    p.remainingMs = 0;
    p.paused = true;
    p.timedOut = true;
    clearPracticeTimer();
    updateTimerDom();
    handleTimeUp();
    return;
  }
  p.remainingMs = rem;
  updateTimerDom();
}

function timerControlsHtml(p) {
  if (p.phase === 'setup') {
    return `<div class="timer-adjust">
        <button type="button" class="btn btn-sm btn-ghost" id="adjustMinus" title="减少 30 秒">−30 秒</button>
        <input type="number" class="input" id="adjustInput" min="10" max="1800" step="5" value="${p.totalSeconds}" aria-label="本题时长（秒）" />
        <button type="button" class="btn btn-sm btn-ghost" id="adjustPlus" title="增加 30 秒">+30 秒</button>
      </div>
      <div class="center" style="margin-top:8px"><button type="button" class="btn btn-ghost btn-sm" id="adjustReset">恢复建议时长（${p.suggestedSeconds} 秒）</button></div>
      <div class="tiny muted center" style="margin-top:6px">开始前可手动调整本题时长（10–1800 秒，不计入加时次数）</div>`;
  }
  if (p.phase === 'running') {
    if (p.mode === 'demo') {
      return `<div class="timer-rule" style="margin-top:4px">演示模式：AI 在限时内组织思路示范，不提供加时</div>`;
    }
    return `<button type="button" class="btn btn-soft btn-block" id="extendBtn">${icon('plus')} 加时</button>
      <div class="tiny muted center" style="margin-top:6px">最多加时 ${app.settings.extraTimeCount} 次，每次 +${app.settings.extraTimeSeconds} 秒</div>`;
  }
  return '';
}

function timerRuleText(p) {
  if (p.phase !== 'setup') return '';
  if (p.totalSeconds !== p.suggestedSeconds) {
    return `已手动调整：${p.totalSeconds} 秒（建议时长 ${p.suggestedSeconds} 秒；${p.ruleText}）`;
  }
  return p.ruleText;
}

function updateTimerDom() {
  const p = app.practice;
  if (!p) return;
  const wrap = document.getElementById('timerRingWrap');
  const ring = document.getElementById('ringFg');
  const timeEl = document.getElementById('timerTime');
  const labelEl = document.getElementById('timerLabel');
  const metaEl = document.getElementById('timerMeta');
  const ruleEl = document.getElementById('timerRule');
  const adjustInput = document.getElementById('adjustInput');

  const isSetup = p.phase === 'setup';
  const remSec = isSetup ? p.totalSeconds : Math.max(0, p.remainingMs / 1000);
  const totalSec = Math.max(1, p.totalSeconds);
  const ratio = clamp(remSec / totalSec, 0, 1);
  if (ring) ring.style.strokeDashoffset = String(RING_CIRCUMFERENCE * (1 - ratio));
  if (wrap) {
    wrap.classList.toggle('warn', !isSetup && remSec > 0 && remSec <= totalSec * 0.5 && remSec > totalSec * 0.2);
    wrap.classList.toggle('danger', !isSetup && remSec > 0 && remSec <= totalSec * 0.2);
    wrap.classList.toggle('done', !isSetup && remSec <= 0);
  }
  if (timeEl) {
    if (p.phase === 'done') timeEl.textContent = '00:00';
    else if (isSetup) timeEl.textContent = fmtMMSS(p.totalSeconds);
    else timeEl.textContent = fmtMMSS(remSec > 0.05 ? Math.ceil(remSec) : 0);
  }
  if (labelEl) {
    let label = '剩余时间';
    if (isSetup) label = '本题时长';
    else if (p.timedOut) label = '时间到';
    else if (p.mode === 'demo' && p.demoDone && p.phase === 'running') label = '演示完成';
    else if (p.phase === 'done') label = '已结束';
    else if (p.paused) label = '已暂停';
    labelEl.textContent = label;
  }
  if (metaEl) {
    if (isSetup) {
      const srcLabel = p.ruleSource === 'question' ? '题库建议' : p.ruleSource === 'fixed' ? '固定时长模式' : '规则推算';
      metaEl.innerHTML = `<span class="chip">${esc(p.question.type || '未知题型')}</span>${starsHtml(p.question.difficulty_stars)}<span class="chip outline">${esc(srcLabel)}</span>`;
    } else {
      const elapsedSec = Math.round(getElapsedMs(p) / 1000);
      const extLeft = Math.max(0, app.settings.extraTimeCount - p.extendedCount);
      const chips = [
        `<span class="chip" id="elapsedChip">${icon('clock')} 用时 ${fmtMMSS(elapsedSec)}</span>`,
        `<span class="chip ${p.extendedCount ? 'violet' : 'outline'}">加时 ${p.extendedCount} 次${p.extendedCount ? `（+${p.extraSecondsUsed} 秒）` : ''}</span>`,
      ];
      if (p.timedOut) chips.push(`<span class="chip danger">已超时</span>`);
      else chips.push(`<span class="chip outline">限时 ${fmtMMSS(p.totalSeconds)} · 剩余加时 ${extLeft} 次</span>`);
      metaEl.innerHTML = chips.join('');
    }
  }
  if (ruleEl) ruleEl.textContent = timerRuleText(p);
  if (adjustInput && document.activeElement !== adjustInput) adjustInput.value = String(p.totalSeconds);

  const extBtn = document.getElementById('extendBtn');
  if (extBtn) {
    const left = Math.max(0, app.settings.extraTimeCount - p.extendedCount);
    const disabled = left <= 0 || p.timedOut || p.submitting || !!p.busyText || p.phase !== 'running' || p.paused;
    extBtn.disabled = disabled;
    extBtn.innerHTML = `${icon('plus')} 加时 ${app.settings.extraTimeSeconds} 秒（剩余 ${left} 次）`;
    extBtn.title = p.timedOut ? '时间已到，不能再加时' : (left <= 0 ? '加时次数已用完（可在设置中调整）' : '延长本题作答时间');
  }
}

function extendTime() {
  const p = app.practice;
  if (!p || p.phase !== 'running' || p.mode !== 'practice') return;
  if (p.timedOut) { toast('时间已到，不能再加时；请直接提交或等待自动提交。', 'warn'); return; }
  if (p.submitting || p.busyText) return;
  const maxCount = app.settings.extraTimeCount;
  if (p.extendedCount >= maxCount) {
    toast(`本题加时次数已用完（最多 ${maxCount} 次，可在设置中调整）`, 'warn');
    return;
  }
  const add = app.settings.extraTimeSeconds;
  p.extendedCount += 1;
  p.extraSecondsUsed += add;
  p.totalSeconds += add;
  p.remainingMs += add * 1000;
  if (!p.paused && p.phase === 'running') p.endAt = (p.endAt || Date.now()) + add * 1000;
  updateTimerDom();
  toast(`已加时 ${add} 秒（已用 ${p.extendedCount}/${maxCount} 次）`, 'success');
}

function bindTimerAdjust() {
  const p = app.practice;
  if (!p || p.phase !== 'setup') return;
  const setTime = (sec) => {
    const v = clamp(Math.round(Number(sec) || p.suggestedSeconds), 10, 1800);
    p.totalSeconds = v;
    p.remainingMs = v * 1000;
    updateTimerDom();
    const info = document.getElementById('setupTimeInfo');
    if (info) info.textContent = `限时 ${p.totalSeconds} 秒 · ${timerRuleText(p)}`;
  };
  const minus = document.getElementById('adjustMinus');
  const plus = document.getElementById('adjustPlus');
  const input = document.getElementById('adjustInput');
  const reset = document.getElementById('adjustReset');
  if (minus) minus.addEventListener('click', () => setTime(p.totalSeconds - 30));
  if (plus) plus.addEventListener('click', () => setTime(p.totalSeconds + 30));
  if (input) input.addEventListener('change', () => setTime(input.value));
  if (reset) reset.addEventListener('click', () => setTime(p.suggestedSeconds));
  const ext = document.getElementById('extendBtn');
  if (ext) ext.addEventListener('click', extendTime);
}

// ---------------------------------------------------------------------------
// 练习会话初始化 / 生命周期
// ---------------------------------------------------------------------------
function stopPracticeSession() {
  clearPracticeTimer();
  if (app.speech) {
    try { app.speech.cancel(); } catch (e) { /* ignore */ }
    app.speech = null;
  }
  if (app.recorder) {
    try { app.recorder.cancel(); } catch (e) { /* ignore */ }
    app.recorder = null;
  }
}

function createPracticeRecord(q) {
  const t = calcTimeLimit(q, app.settings);
  return {
    qid: q.id,
    question: q,
    phase: 'setup', // setup | running | done
    mode: app.settings.demoMode ? 'demo' : 'practice',
    suggestedSeconds: t.seconds,
    totalSeconds: t.seconds,
    remainingMs: t.seconds * 1000,
    elapsedAccum: 0,
    runStartedAt: 0,
    endAt: 0,
    paused: false,
    timedOut: false,
    autoSubmitted: false,
    ruleSource: t.source,
    ruleText: describeTimeRule(q, app.settings),
    extendedCount: 0,
    extraSecondsUsed: 0,

    text: '',
    speechPrefix: '',
    speechFinalText: '',
    speechInterimText: '',
    speechActive: false,
    speechStarting: false,
    speechBusy: false,
    speechTranscribing: false,
    speechError: null,
    speechErrorCode: null,
    holdWanted: false,
    meterLevel: 0,
    secureForMic: isSecureForMic(),
    webSpeechSupported: isWebSpeechSupported(),
    recorderSupported: isRecorderSupported(),
    backendAsr: !!app.settings.useBackendAsr,

    submitting: false,
    busyText: '',
    submitStage: '',
    submitError: null,
    pending: null,

    demoLoading: false,
    demoError: null,
    demoText: '',
    demoDone: false,
    demoElapsedMs: 0,
    demoJudging: false,
    demoFeedbackHtml: '',
    demoSaved: false,
    selfScore: 85,
    selfComment: '',
    demoSolution: null,
    demoSolutionLoading: false,
    demoSolutionError: null,
  };
}

function resetTimerFields(p, keepTime = false) {
  p.phase = 'running';
  if (!keepTime) p.totalSeconds = p.suggestedSeconds;
  p.totalSeconds = clamp(Math.round(Number(p.totalSeconds) || p.suggestedSeconds), 10, 1800);
  p.remainingMs = p.totalSeconds * 1000;
  p.elapsedAccum = 0;
  p.runStartedAt = 0;
  p.endAt = 0;
  p.paused = false;
  p.timedOut = false;
  p.autoSubmitted = false;
  p.extendedCount = 0;
  p.extraSecondsUsed = 0;
}

async function renderPractice(params) {
  const qid = params.get('qid') || '';
  const fresh = params.get('fresh') === '1';
  if (!qid) { navigate('#/home'); return; }
  if (!fresh && app.practice && app.practice.qid === qid && app.practice.phase !== 'closed') {
    renderPracticeView();
    return;
  }
  stopPracticeSession();
  app.practice = null;
  const token = ++app.loadToken;
  setAppHtml(`<div class="loading-screen"><div class="spinner"></div><p>正在加载题目…</p></div>`);
  let q;
  try {
    q = await getQuestion(qid);
  } catch (err) {
    if (token !== app.loadToken) return;
    renderPracticeLoadError(err.message || '题目加载失败，请重试。', qid);
    return;
  }
  if (token !== app.loadToken) return;
  app.practice = createPracticeRecord(q);
  renderPracticeView();
}

function renderPracticeLoadError(message, qid) {
  setAppHtml(`
    <div class="card lg" style="max-width:680px;margin:24px auto">
      <div class="empty">
        <div class="e-ico" style="color:var(--danger)">${icon('alert')}</div>
        <h3>题目加载失败</h3>
        <p>${esc(message)}</p>
        <p class="small muted mt-8">题目 ID：<code>${esc(qid)}</code></p>
        <div class="flex gap-8 mt-16 wrap" style="justify-content:center">
          <button type="button" class="btn btn-primary" id="retryPracticeLoadBtn">${icon('refresh')} 重试</button>
          <a class="btn btn-ghost" href="#/home">${icon('home')} 返回首页</a>
        </div>
      </div>
    </div>`);
  const btn = document.getElementById('retryPracticeLoadBtn');
  if (btn) btn.addEventListener('click', () => {
    if (!app.practice || app.practice.qid !== qid) {
      // 重新触发加载：去掉 fresh 标记后强制重新请求
      const token = ++app.loadToken;
      setAppHtml(`<div class="loading-screen"><div class="spinner"></div><p>正在重新加载题目…</p></div>`);
      getQuestion(qid).then((q) => {
        if (token !== app.loadToken) return;
        app.practice = createPracticeRecord(q);
        renderPracticeView();
      }).catch((err) => {
        if (token !== app.loadToken) return;
        renderPracticeLoadError(err.message || '题目加载失败，请重试。', qid);
      });
    } else {
      renderPracticeView();
    }
  });
}

// ---------------------------------------------------------------------------
// 做题页渲染
// ---------------------------------------------------------------------------
function questionCardHtml(q) {
  const opts = Array.isArray(q.options) && q.options.length
    ? `<div class="q-options">${q.options.map((o) => `<div class="q-option">${fmtMath(o)}</div>`).join('')}</div>` : '';
  const srcUrl = safeUrl(q.source_url);
  const oi = originInfo(q);
  const knowledge = (q.knowledge || []).map((k) => `<span class="chip">${esc(k)}</span>`).join('');
  const noteHtml = q.figure_note ? `<div class="callout info q-note"><span class="c-ico">${icon('info')}</span><div><strong>图形说明：</strong>${esc(q.figure_note)}</div></div>` : '';
  let originNote = '';
  if (q.origin === 'ai_example' || q.ai_generated) {
    originNote = `<div class="callout warn q-note"><span class="c-ico">${icon('sparkles')}</span><div><strong>AI 生成题（非真题）：</strong>${esc(q.generation_note || '本题由 AI 原创生成，仅用于思路训练，不是各地模考/联考真题，请勿当作真题引用。')}</div></div>`;
  } else if (q.origin === 'real_exam') {
    originNote = `<div class="callout success q-note"><span class="c-ico">${icon('check')}</span><div><strong>真实高考真题：</strong>题干、答案与解析整理自公开可追溯来源${srcUrl ? `（<a href="${escAttr(srcUrl)}" target="_blank" rel="noopener noreferrer">查看公开来源 ↗</a>）` : ''}。来源署名、整理说明与存疑之处见下方折叠说明。</div></div>`;
  } else if (q.origin === 'mock_exam') {
    originNote = `<div class="callout success q-note"><span class="c-ico">${icon('check')}</span><div><strong>真实模拟压轴题（非 AI 生成）：</strong>取自各地新高考模拟卷（一模 / 二模 / 联考 / 调研 / 质检等）压轴题，据公开来源整理为 Markdown + LaTeX${srcUrl ? `（<a href="${escAttr(srcUrl)}" target="_blank" rel="noopener noreferrer">查看公开来源 ↗</a>）` : ''}。来源与整理说明见下方折叠说明。</div></div>`;
  }
  const curation = q.curation_note ? `<details class="mt-12"><summary class="small muted" style="cursor:pointer">整理 / 来源说明（含人工校正与存疑标注）</summary><div class="small muted mt-8" style="line-height:1.75">${esc(q.curation_note)}</div></details>` : '';
  const metaCount = Number(q.methods_count) || 0;
  return `<div class="card lg q-card">
    <div class="q-meta">
      ${typeChip(q.type)} ${starsHtml(q.difficulty_stars)}
      <span class="chip ${oi.cls}">${esc(oi.text)}</span>
      ${knowledge}
    </div>
    <div class="q-source">
      <span>${esc(safeText(q.year))} 年</span>
      <span>${esc(safeText(q.region))}</span>
      <span>${esc(safeText(q.exam))}</span>
      <span>第 ${esc(safeText(q.number))} 题</span>
      ${srcUrl ? `<a href="${escAttr(srcUrl)}" target="_blank" rel="noopener noreferrer">查看公开来源 ↗</a>` : ''}
      ${metaCount ? `<span class="muted">· 判分后展示 ${metaCount} 种${(q.origin === 'real_exam' || q.origin === 'mock_exam' || q.methods_limited) ? '参考解析' : '思路'}</span>` : ''}
    </div>
    <div class="q-stem">${fmtMath(q.stem || '')}</div>
    ${opts}
    ${noteHtml}
    ${originNote}
    ${curation}
  </div>`;
}

function timerCardHtml() {
  const p = app.practice;
  return `<div class="card timer-card" id="timerCard">
    <div class="timer-ring-wrap" id="timerRingWrap">
      <svg viewBox="0 0 160 160" aria-hidden="true">
        <circle class="ring-bg" cx="80" cy="80" r="70"></circle>
        <circle class="ring-fg" id="ringFg" cx="80" cy="80" r="70" stroke-dasharray="${RING_CIRCUMFERENCE.toFixed(2)}" stroke-dashoffset="0" transform="rotate(-90 80 80)"></circle>
      </svg>
      <div class="timer-center">
        <div class="t-time" id="timerTime">--:--</div>
        <div class="t-label" id="timerLabel">本题时长</div>
      </div>
    </div>
    <div class="timer-meta" id="timerMeta"></div>
    <div id="timerControls" style="width:100%">${timerControlsHtml(p)}</div>
    <div class="timer-rule" id="timerRule"></div>
  </div>`;
}

function sideInfoHtml(q) {
  return `<div class="card">
    <div class="card-title"><span class="ico">${icon('brain')}</span>思路口述小贴士</div>
    <ul class="point-list" style="gap:8px">
      <li><span class="p-ico" style="background:var(--primary)">1</span><span><strong>先定大方向：</strong>这是函数导数、解析几何、数列还是概率统计？题目要你“求什么、证什么”。</span></li>
      <li><span class="p-ico" style="background:var(--primary)">2</span><span><strong>说出突破口：</strong>同构 / 分离参数 / 切线放缩 / 韦达定理 / 建系 / 递推构造……关键转化是什么。</span></li>
      <li><span class="p-ico" style="background:var(--primary)">3</span><span><strong>按小问串逻辑：</strong>第（1）问结论如何服务第（2）（3）问，关键依据不能只说“显然”。</span></li>
      <li><span class="p-ico" style="background:var(--primary)">4</span><span><strong>最后补检验：</strong>定义域、判别式、取等条件、斜率不存在、分类讨论是否遗漏。</span></li>
    </ul>
    <div class="small muted mt-12" style="line-height:1.7">语音识别后会自动做本地纠错（可在设置关闭）；提交前可确认 LLM 纠错结果。判分完成前页面不会出现答案与正确思路。</div>
  </div>`;
}

function renderPracticeView() {
  const p = app.practice;
  if (!p) return;
  const q = p.question;
  setAppHtml(`
    <div class="practice-top">
      <div class="flex items-center gap-8 wrap">
        <a class="btn btn-ghost btn-sm" href="#/home">${icon('arrowLeft')} 返回首页</a>
        <h2 style="font-size:19px">${p.mode === 'demo' ? '演示模式' : '限时思路训练'}</h2>
        <span class="chip ${p.mode === 'demo' ? 'violet' : 'primary'}" id="practiceModeChip">${p.mode === 'demo' ? 'AI 示范中' : '练习模式'}</span>
      </div>
      <span class="small muted">先口述思路，再对照参考解析</span>
    </div>
    <div class="practice-layout">
      <div class="practice-main">
        ${questionCardHtml(q)}
        <div id="demoPanel"></div>
        <div id="answerPanel"></div>
      </div>
      <aside class="practice-side">
        ${timerCardHtml()}
        ${sideInfoHtml(q)}
      </aside>
    </div>`);
  bindTimerAdjust();
  const extBtn = document.getElementById('extendBtn');
  if (extBtn) extBtn.addEventListener('click', extendTime);
  renderDynamicPanels();
  updateTimerDom();
}

function modeSegHtml(mode) {
  return `<div class="seg" id="modeSeg" role="tablist" aria-label="作答模式">
    <button type="button" data-mode="practice" class="${mode === 'practice' ? 'active' : ''}">练习模式</button>
    <button type="button" data-mode="demo" class="${mode === 'demo' ? 'active' : ''}">演示模式</button>
  </div>`;
}

function renderDynamicPanels() {
  const p = app.practice;
  if (!p) return;
  const chip = document.getElementById('practiceModeChip');
  if (chip) {
    chip.textContent = p.mode === 'demo' ? 'AI 示范中' : '练习模式';
    chip.className = `chip ${p.mode === 'demo' ? 'violet' : 'primary'}`;
  }
  renderDemoPanel();
  renderAnswerPanel();
}

function renderDemoPanel() {
  const el = document.getElementById('demoPanel');
  const p = app.practice;
  if (!el || !p) return;
  if (p.mode !== 'demo' || p.phase === 'setup') { el.innerHTML = ''; return; }

  let html = `<div class="card lg">
    <div class="card-title"><span class="ico">${icon('sparkles')}</span>演示模式 · AI 限时思路示范</div>`;
  if (p.demoLoading) {
    html += `<div class="inline-loading"><span class="spinner sm"></span> AI 正在组织限时思路示范…（倒计时仍在继续）</div>
      <p class="small muted mt-8">AI 会示范：看到题目先想什么、突破口在哪里、各小问如何串联、哪里容易丢分。</p>`;
  } else if (p.demoError) {
    html += `<div class="callout danger"><span class="c-ico">${icon('alert')}</span><div class="grow"><strong>演示生成失败：</strong>${esc(p.demoError)}<div class="mt-8 flex gap-8 wrap"><button type="button" class="btn btn-sm btn-primary" id="demoRetryBtn">${icon('refresh')} 重试演示</button><button type="button" class="btn btn-sm btn-ghost" id="demoToPracticeBtn">改为自己作答</button></div></div></div>`;
  } else if (p.demoDone) {
    html += `<div class="demo-box"><div class="demo-text">${esc(p.demoText)}</div></div>
      <div class="eval-panel">
        <div class="flex items-center justify-between wrap gap-8">
          <strong>自评或让 AI 互评</strong>
          <span class="small muted">AI 示范用时 ${fmtDuration(Math.round(p.demoElapsedMs / 1000))} / 限时 ${p.totalSeconds} 秒${p.timedOut ? ' · 已到时限' : ''}</span>
        </div>
        <div class="form-grid mt-12">
          <div class="field"><label for="selfScoreInput">自评分（0–100）</label><input class="input" type="number" id="selfScoreInput" min="0" max="100" step="1" value="${Number(p.selfScore) || 85}" ${p.demoSaved ? 'disabled' : ''} /></div>
          <div class="field"><label for="selfCommentInput">自评备注（可选）</label><input class="input" type="text" id="selfCommentInput" maxlength="200" placeholder="例如：突破口讲清楚了，但检验漏了" value="${escAttr(p.selfComment || '')}" ${p.demoSaved ? 'disabled' : ''} /></div>
        </div>
        <div class="submit-row">
          <button type="button" class="btn btn-soft" id="demoSelfBtn" ${p.demoSaved || p.demoJudging ? 'disabled' : ''}>提交自评</button>
          <button type="button" class="btn btn-primary" id="demoAiJudgeBtn" ${p.demoSaved || p.demoJudging ? 'disabled' : ''}>${icon('sparkles')} 让 AI 互评</button>
          <button type="button" class="btn btn-ghost" id="demoSolutionBtn">${icon('target')} 查看正确思路（多种方法）</button>
          <button type="button" class="btn btn-ghost" id="demoRestartBtn">${icon('refresh')} 重新演示</button>
        </div>
        <div id="demoFeedback" class="small">${p.demoFeedbackHtml || ''}</div>
      </div>`;
  } else {
    html += `<p class="small muted">AI 正在准备示范…</p>`;
  }
  html += `<div id="demoSolutionBox" class="mt-16">${p.demoSolutionLoading || p.demoSolution || p.demoSolutionError ? solutionHtml(p.demoSolution, p.demoSolutionLoading, p.demoSolutionError, 'demoSolRetryBtn') : ''}</div>`;
  html += `</div>`;
  el.innerHTML = html;

  const retry = document.getElementById('demoRetryBtn');
  if (retry) retry.addEventListener('click', () => runDemoRequest());
  const toPractice = document.getElementById('demoToPracticeBtn');
  if (toPractice) toPractice.addEventListener('click', () => {
    stopPracticeSession();
    p.mode = 'practice';
    p.phase = 'setup';
    p.demoLoading = false; p.demoError = null; p.demoDone = false;
    resetTimerFields(p);
    p.phase = 'setup';
    p.totalSeconds = p.suggestedSeconds;
    p.remainingMs = p.totalSeconds * 1000;
    p.paused = false;
    renderPracticeView();
  });
  const selfBtn = document.getElementById('demoSelfBtn');
  if (selfBtn) selfBtn.addEventListener('click', submitDemoSelf);
  const aiBtn = document.getElementById('demoAiJudgeBtn');
  if (aiBtn) aiBtn.addEventListener('click', submitDemoAiJudge);
  const solBtn = document.getElementById('demoSolutionBtn');
  if (solBtn) solBtn.addEventListener('click', loadDemoSolution);
  const restartBtn = document.getElementById('demoRestartBtn');
  if (restartBtn) restartBtn.addEventListener('click', () => {
    stopPracticeSession();
    resetTimerFields(p);
    p.phase = 'running';
    p.demoLoading = false; p.demoError = null; p.demoDone = false; p.demoText = '';
    p.demoFeedbackHtml = ''; p.demoSaved = false; p.demoJudging = false; p.demoElapsedMs = 0;
    p.demoSolution = null; p.demoSolutionError = null; p.demoSolutionLoading = false;
    renderPracticeView();
    startPracticeTimer();
    runDemoRequest();
  });
  const solRetry = document.getElementById('demoSolRetryBtn');
  if (solRetry) solRetry.addEventListener('click', loadDemoSolution);
}

function renderAnswerPanel() {
  const el = document.getElementById('answerPanel');
  const p = app.practice;
  if (!el || !p) return;
  if (p.mode === 'demo') {
    if (p.phase === 'setup') {
      el.innerHTML = setupPanelHtml(p);
      bindSetupPanel(el);
    } else {
      el.innerHTML = '';
    }
    return;
  }
  if (p.phase === 'setup') {
    el.innerHTML = setupPanelHtml(p);
    bindSetupPanel(el);
    return;
  }
  if (p.phase === 'done') {
    el.innerHTML = `<div class="card lg"><div class="inline-loading"><span class="spinner sm"></span> 正在跳转判分结果…</div></div>`;
    return;
  }
  // running · practice
  if (p.submitting) {
    const txt = p.submitStage === 'solution' ? '判分完成，正在获取参考答案与解析…' : 'AI 老师正在判分…（约 3–10 秒，请稍候）';
    el.innerHTML = `<div class="card lg"><div class="inline-loading"><span class="spinner sm"></span> ${esc(txt)}</div>
      <p class="small muted mt-8">请保持页面打开；若网络超时，会给出中文提示并保留你的作答，可点击重试。</p></div>`;
    return;
  }
  if (p.paused && !p.timedOut && !p.submitError && p.remainingMs > 0) {
    el.innerHTML = `<div class="card lg"><div class="paused-mask">
      <div class="e-ico" style="width:44px;height:44px;margin:0 auto 8px;color:var(--muted)">${icon('clock')}</div>
      <h3 style="font-size:17px">计时已暂停</h3>
      <p class="small muted mt-8">你刚刚离开了做题页，剩余时间 <strong>${fmtMMSS(Math.ceil(p.remainingMs / 1000))}</strong> 秒已为你保留，语音也已停止。</p>
      <div class="mt-16"><button type="button" class="btn btn-primary" id="resumeTimerBtn">${icon('play')} 继续计时并作答</button></div>
    </div></div>`;
    const rb = document.getElementById('resumeTimerBtn');
    if (rb) rb.addEventListener('click', () => {
      resumePracticeTimer();
      renderDynamicPanels();
      updateTimerDom();
    });
    return;
  }

  const banner = p.timedOut ? `<div class="callout warn timeup-banner"><span class="c-ico">${icon('clock')}</span><div>${p.autoSubmitted && app.settings.timeUpAutoSubmit ? '时间到，正在自动提交当前已识别的思路…' : '时间到！已停止计时与语音识别。当前设置为“提示但不强制提交”，你可以继续修改文字后手动提交。'}</div></div>` : '';
  const errBox = p.submitError ? `<div class="callout danger submit-error">
      <span class="c-ico">${icon('alert')}</span>
      <div class="grow"><strong>判分失败：</strong>${esc(p.submitError)}
        <div class="small muted mt-4">失败不会记为 0 分，你的作答已保留。可重试判分，或返回修改后再次提交。</div>
        <div class="flex gap-8 mt-8 wrap">
          <button type="button" class="btn btn-primary btn-sm" id="retryJudgeBtn">${icon('refresh')} 重试判分</button>
          <button type="button" class="btn btn-ghost btn-sm" id="editAfterErrorBtn">返回修改</button>
        </div>
      </div>
    </div>` : '';

  el.innerHTML = `<div class="card lg" id="answerPanelCard">
    ${banner}
    <div class="voice-panel">
      <div class="answer-box-head">
        <div class="a-title"><span style="width:18px;height:18px;display:inline-flex">${icon('mic')}</span> 说出你的思路</div>
        <span class="speech-status" id="speechStatus"><span class="dot"></span><span id="speechStatusText">未开始</span></span>
      </div>
      <div class="voice-head">
        <button type="button" class="mic-btn" id="micBtn">${icon('mic')}<span id="micLabel">点击开始说话</span></button>
        <div class="mic-hint" id="micHint"></div>
      </div>
      <div class="meter-row">
        <div class="meter" id="meter">${METER_WEIGHTS.map(() => '<i></i>').join('')}</div>
        <span class="tiny muted">拾音音量</span>
      </div>
      <div class="live-transcript" id="liveTranscript"></div>
      <div id="speechErrorBox"></div>
      <div class="answer-box-head" style="margin-top:2px">
        <label class="a-title" for="answerTextarea"><span style="width:18px;height:18px;display:inline-flex">${icon('edit')}</span> 我的思路（识别结果可编辑）</label>
        <span class="char-count" id="charCount">${(p.text || '').length} / 3000</span>
      </div>
      <textarea class="textarea" id="answerTextarea" maxlength="3000" placeholder="点击上方麦克风说出思路；也可以直接在这里输入，例如：先求导，导数等于零得到极值点，再构造原函数证明单调性……">${esc(p.text || '')}</textarea>
      <div class="submit-row">
        <button type="button" class="btn btn-ghost btn-sm" id="clearTextBtn">${icon('trash')} 清空</button>
        <button type="button" class="btn btn-ghost btn-sm" id="redoSpeechBtn">${icon('refresh')} 重新说一遍</button>
        <span class="grow"></span>
        <button type="button" class="btn btn-ghost" id="skipBtn">跳过本题</button>
        <button type="button" class="btn btn-primary btn-lg" id="submitBtn">${icon('send')} 提交判分</button>
      </div>
      <div id="submitErrorBox">${errBox}</div>
      <div id="submitBusyBox"></div>
      ${p.busyText ? `<div class="inline-loading" style="margin-top:10px"><span class="spinner sm"></span> ${esc(p.busyText)}</div>` : ''}
    </div>
  </div>`;

  bindPracticeAnswerPanel(el);
  updateSpeechUi();
  updateCharCount();
  setMeter(p.meterLevel || 0);
  if (p.busyText) showSubmitBusy(p.busyText);
}

function setupPanelHtml(p) {
  const isDemo = p.mode === 'demo';
  return `<div class="card lg">
    <div class="card-title"><span class="ico">${icon(isDemo ? 'sparkles' : 'play')}</span>${isDemo ? '演示模式' : '开始作答'}</div>
    ${modeSegHtml(p.mode)}
    <p class="section-desc mt-12">${isDemo
      ? '演示模式下，AI 会在限时内示范解题思路（点明突破口、关键步骤与易错点）；你可以自评，也可以让 AI 互评。演示记录单独统计，不计入练习平均分。'
      : '点击“开始作答”后倒计时立即启动。请在限时内用语音（或文字）说出解题思路：大方向 → 突破口 → 关键步骤 → 检验。判分完成前不会展示答案与正确思路。'}</p>
    ${isDemo ? '' : apiKeyWarningHtml()}
    <div class="submit-row">
      <button type="button" class="btn btn-primary btn-lg" id="startBtn">${icon('play')} ${isDemo ? '开始演示（AI 限时示范）' : '开始作答'}</button>
    </div>
    <p class="small muted mt-8" id="setupTimeInfo">限时 ${p.totalSeconds} 秒 · ${esc(timerRuleText(p))}</p>
    <p class="small muted mt-4">提示：开始前可在右侧时长卡片中手动调整本题时长；开始后可用“加时”（最多 ${app.settings.extraTimeCount} 次，每次 +${app.settings.extraTimeSeconds} 秒）。</p>
  </div>`;
}

function bindSetupPanel(el) {
  const p = app.practice;
  if (!p) return;
  el.querySelectorAll('#modeSeg button').forEach((btn) => {
    btn.addEventListener('click', () => {
      const m = btn.dataset.mode === 'demo' ? 'demo' : 'practice';
      if (m === p.mode) return;
      p.mode = m;
      renderDynamicPanels();
      updateTimerDom();
    });
  });
  const start = document.getElementById('startBtn');
  if (start) start.addEventListener('click', () => {
    if (p.mode === 'demo') startDemoRun();
    else startPracticeRun();
  });
}

function startPracticeRun() {
  const p = app.practice;
  if (!p || p.phase !== 'setup') return;
  p.mode = 'practice';
  resetTimerFields(p, true); // 保留开始前手动调整的本题时长
  p.submitError = null; p.pending = null; p.busyText = ''; p.submitting = false;
  renderPracticeView();
  startPracticeTimer();
}

async function runDemoRequest() {
  const p = app.practice;
  if (!p || p.mode !== 'demo') return;
  p.demoLoading = true;
  p.demoError = null;
  renderDemoPanel();
  updateTimerDom();
  try {
    const res = await demoSolution({ questionId: p.qid, timeLimit: p.totalSeconds, creds: credsFromSettings(app.settings) });
    if (app.practice !== p) return;
    p.demoText = (res && res.demo) ? String(res.demo).trim() : '';
    if (!p.demoText) throw new Error('AI 返回的演示内容为空，请重试。');
    p.demoElapsedMs = getElapsedMs(p);
    if (p.phase === 'running' && !p.paused && !p.timedOut) pausePracticeTimer();
    p.demoLoading = false;
    p.demoDone = true;
    p.demoSaved = false;
    p.demoFeedbackHtml = '';
    renderDemoPanel();
    updateTimerDom();
  } catch (err) {
    if (app.practice !== p) return;
    p.demoLoading = false;
    p.demoError = err && err.message ? err.message : '演示生成失败，请重试。';
    if (p.phase === 'running' && !p.paused) pausePracticeTimer();
    renderDemoPanel();
    updateTimerDom();
  }
}

function startDemoRun() {
  const p = app.practice;
  if (!p || p.phase !== 'setup') return;
  p.mode = 'demo';
  resetTimerFields(p, true); // 保留开始前手动调整的本题时长
  p.phase = 'running';
  p.demoLoading = true; p.demoError = null; p.demoDone = false; p.demoText = '';
  p.demoElapsedMs = 0; p.demoJudging = false; p.demoFeedbackHtml = ''; p.demoSaved = false;
  p.demoSolution = null; p.demoSolutionError = null; p.demoSolutionLoading = false;
  renderPracticeView();
  startPracticeTimer();
  runDemoRequest();
}

function buildDemoRecord(p, extra) {
  const elapsed = Math.round((p.demoElapsedMs || getElapsedMs(p)) / 1000);
  return {
    questionId: p.qid,
    question: questionSnapshot(p.question),
    mode: 'demo',
    raw_text: p.demoText || '',
    text: p.demoText || '',
    changes: [],
    elapsed_seconds: elapsed,
    time_limit: p.totalSeconds,
    extended_count: p.extendedCount || 0,
    extra_seconds: p.extraSecondsUsed || 0,
    timed_out: !!p.timedOut,
    is_overtime: !!p.timedOut || elapsed > p.totalSeconds,
    demo_text: p.demoText || '',
    ...extra,
  };
}

function submitDemoSelf() {
  const p = app.practice;
  if (!p || !p.demoDone || p.demoSaved || p.demoJudging) return;
  const scoreEl = document.getElementById('selfScoreInput');
  const commentEl = document.getElementById('selfCommentInput');
  let score = Math.round(Number(scoreEl ? scoreEl.value : p.selfScore));
  if (!Number.isFinite(score)) score = 85;
  score = clamp(score, 0, 100);
  const comment = (commentEl ? commentEl.value : '').trim().slice(0, 200);
  p.selfScore = score;
  p.selfComment = comment;
  const level = score >= 85 ? '正确' : score >= 60 ? '基本正确' : score >= 30 ? '部分正确' : '方向错误';
  const rec = buildDemoRecord(p, {
    judge_mode: 'self', self_score: score, score, level,
    comment: comment || '演示模式：用户自评', suggestion: '', matched: [], missing: [], matched_method: '',
  });
  addHistory(rec);
  p.demoSaved = true;
  p.demoFeedbackHtml = `<div class="callout success mt-12"><span class="c-ico">${icon('check')}</span><div><strong>已保存自评：${score} 分 · ${esc(level)}</strong>${comment ? `<div class="mt-4">${esc(comment)}</div>` : ''}<div class="small muted mt-4">演示记录单独统计，不计入练习平均分。</div></div></div>`;
  renderDemoPanel();
}

async function submitDemoAiJudge() {
  const p = app.practice;
  if (!p || !p.demoDone || p.demoSaved || p.demoJudging) return;
  if (!p.demoText || p.demoText.length < 10) { toast('演示文本过短，无法互评。', 'warn'); return; }
  p.demoJudging = true;
  p.demoFeedbackHtml = `<div class="inline-loading mt-12"><span class="spinner sm"></span> AI 老师正在评价这份示范思路…</div>`;
  renderDemoPanel();
  try {
    const elapsed = Math.round((p.demoElapsedMs || getElapsedMs(p)) / 1000);
    const res = await judgeAnswer({
      questionId: p.qid, text: p.demoText, elapsedSeconds: elapsed, timeLimit: p.totalSeconds,
      creds: credsFromSettings(app.settings),
    });
    if (app.practice !== p) return;
    const rec = buildDemoRecord(p, {
      judge_mode: 'ai', score: res.score, level: res.level, comment: res.comment || '',
      suggestion: res.suggestion || '', matched: res.matched || [], missing: res.missing || [],
      matched_method: res.matched_method || '', model: res.model || '',
    });
    addHistory(rec);
    p.demoJudging = false;
    p.demoSaved = true;
    p.demoFeedbackHtml = `<div class="callout success mt-12"><span class="c-ico">${icon('sparkles')}</span><div><strong>AI 互评：${res.score} 分 · ${esc(res.level)}</strong><div class="mt-4">${esc(res.comment || '')}</div>${res.suggestion ? `<div class="small muted mt-4">改进建议：${esc(res.suggestion)}</div>` : ''}<div class="small muted mt-4">演示记录单独统计，不计入练习平均分。</div></div></div>`;
    renderDemoPanel();
  } catch (err) {
    if (app.practice !== p) return;
    p.demoJudging = false;
    p.demoFeedbackHtml = `<div class="callout danger mt-12"><span class="c-ico">${icon('alert')}</span><div class="grow"><strong>AI 互评失败：</strong>${esc(err.message || '请重试')}<div class="mt-8"><button type="button" class="btn btn-sm btn-primary" id="demoAiRetryBtn">${icon('refresh')} 重试互评</button></div></div></div>`;
    renderDemoPanel();
    const rb = document.getElementById('demoAiRetryBtn');
    if (rb) rb.addEventListener('click', () => {
      if (!app.practice || app.practice !== p) return;
      p.demoFeedbackHtml = '';
      p.demoJudging = false;
      submitDemoAiJudge();
    });
  }
}

async function loadDemoSolution() {
  const p = app.practice;
  if (!p) return;
  if (p.demoSolutionLoading) return;
  p.demoSolutionLoading = true;
  p.demoSolutionError = null;
  renderDemoPanel();
  try {
    let sol = await getSolution(p.qid);
    if (sol && Array.isArray(sol.methods) && sol.methods.length < 3 && !sol.methods_limited) {
      try {
        const extra = await supplementMethods({ questionId: p.qid, creds: credsFromSettings(app.settings) });
        if (extra && Array.isArray(extra.methods)) {
          sol.methods = extra.methods;
          if (extra.ai_supplemented) sol.methods_ai_supplemented = true;
        }
      } catch (e) {
        sol.methodsError = e.message || 'AI 补充方法失败';
      }
    }
    if (app.practice !== p) return;
    p.demoSolution = sol;
    p.demoSolutionLoading = false;
    p.demoSolutionError = null;
  } catch (err) {
    if (app.practice !== p) return;
    p.demoSolutionLoading = false;
    p.demoSolutionError = err.message || '获取正确思路失败，请重试。';
  }
  renderDemoPanel();
}

// ---------------------------------------------------------------------------
// 作答面板绑定 & 语音
// ---------------------------------------------------------------------------
function bindPracticeAnswerPanel(el) {
  const p = app.practice;
  if (!p) return;
  const ta = document.getElementById('answerTextarea');
  if (ta) {
    ta.addEventListener('input', () => {
      p.text = ta.value;
      updateCharCount();
    });
  }
  const clearBtn = document.getElementById('clearTextBtn');
  if (clearBtn) clearBtn.addEventListener('click', () => {
    if (p.speechActive || p.speechStarting || p.speechBusy) stopSpeechOrRecorder();
    p.text = '';
    if (ta) ta.value = '';
    updateCharCount();
    updateSpeechUi();
  });
  const redoBtn = document.getElementById('redoSpeechBtn');
  if (redoBtn) redoBtn.addEventListener('click', async () => {
    if (p.submitting || p.busyText) return;
    if (p.speechActive || p.speechStarting || p.speechBusy) stopSpeechOrRecorder();
    p.text = '';
    if (ta) ta.value = '';
    updateCharCount();
    p.speechError = null;
    await startSpeech();
  });
  const submitBtn = document.getElementById('submitBtn');
  if (submitBtn) submitBtn.addEventListener('click', () => submitAnswer({ auto: false }));
  const skipBtn = document.getElementById('skipBtn');
  if (skipBtn) skipBtn.addEventListener('click', skipQuestion);
  const retryJudge = document.getElementById('retryJudgeBtn');
  if (retryJudge) retryJudge.addEventListener('click', retryPendingJudge);
  const editBtn = document.getElementById('editAfterErrorBtn');
  if (editBtn) editBtn.addEventListener('click', editAfterJudgeError);
  const micBtn = document.getElementById('micBtn');
  if (micBtn) bindSpeechButton(micBtn);
}

function bindSpeechButton(btn) {
  const p = app.practice;
  if (!p) return;
  const hold = !!app.settings.holdToTalk;
  if (hold) {
    btn.title = '按住说话，松开结束';
    btn.addEventListener('pointerdown', (e) => {
      if (btn.disabled) return;
      e.preventDefault();
      const pr = app.practice;
      if (!pr) return;
      pr.holdWanted = true;
      if (pr.speechActive || pr.speechStarting) return;
      startSpeech();
      try { btn.setPointerCapture(e.pointerId); } catch (err) { /* ignore */ }
    });
    const endHold = () => {
      const pr = app.practice;
      if (!pr) return;
      pr.holdWanted = false;
      if (pr.speechActive || pr.speechStarting || pr.speechBusy || (app.recorder && app.recorder.isRecording())) {
        stopSpeechOrRecorder();
      }
    };
    btn.addEventListener('pointerup', endHold);
    btn.addEventListener('pointercancel', endHold);
    btn.addEventListener('lostpointercapture', endHold);
    btn.addEventListener('contextmenu', (e) => e.preventDefault());
  } else {
    btn.title = '点击开始说话，再点一次结束';
    btn.addEventListener('click', () => {
      if (btn.disabled) return;
      const pr = app.practice;
      if (!pr) return;
      if (pr.speechActive || pr.speechStarting || (app.speech && app.speech.isActive())) {
        stopSpeechOrRecorder();
      } else if (app.recorder && app.recorder.isRecording()) {
        stopSpeechOrRecorder();
      } else {
        pr.holdWanted = true;
        startSpeech();
      }
    });
  }
}

function ensureSpeech() {
  if (app.speech) {
    app.speech.setLang(app.settings.asrLang);
    return app.speech;
  }
  app.speech = new SpeechController({
    lang: app.settings.asrLang,
    onState: (st) => {
      const pr = app.practice;
      if (!pr) return;
      pr.speechActive = st === 'recording';
      pr.speechStarting = st === 'starting';
      if (st === 'recording') pr.speechError = null;
      updateSpeechUi();
    },
    onUpdate: ({ finalText, interimText }) => {
      const pr = app.practice;
      if (!pr) return;
      pr.speechFinalText = finalText || '';
      pr.speechInterimText = interimText || '';
      syncSpeechTextToTextarea();
    },
    onError: ({ code, message }) => {
      const pr = app.practice;
      if (!pr) return;
      // 保留已经识别到的部分，不因报错丢字
      const partial = (pr.speechFinalText || '') + (pr.speechInterimText || '');
      if (partial) {
        pr.text = joinSpeechParts(pr.speechPrefix || '', partial);
        const ta = document.getElementById('answerTextarea');
        if (ta) ta.value = pr.text;
      }
      pr.speechPrefix = '';
      pr.speechFinalText = '';
      pr.speechInterimText = '';
      pr.speechActive = false;
      pr.speechStarting = false;
      pr.speechBusy = false;
      pr.speechError = message || speechErrorMessage(code || 'unknown');
      pr.speechErrorCode = code || '';
      updateCharCount();
      updateSpeechUi();
    },
    onVolume: (v) => {
      const pr = app.practice;
      if (!pr) return;
      pr.meterLevel = v;
      setMeter(v);
    },
  });
  return app.speech;
}

function joinSpeechParts(prefix, addition) {
  const a = (prefix || '').trim();
  const b = (addition || '').trim();
  if (!a) return b;
  if (!b) return a;
  const sep = /[，。；、,.;:：!！?？\s\n]$/.test(a) ? '' : '，';
  return a + sep + b;
}

function syncSpeechTextToTextarea() {
  const p = app.practice;
  if (!p) return;
  const partial = (p.speechFinalText || '') + (p.speechInterimText || '');
  p.text = joinSpeechParts(p.speechPrefix || '', partial);
  const ta = document.getElementById('answerTextarea');
  if (ta) ta.value = p.text;
  updateCharCount();
  const live = document.getElementById('liveTranscript');
  if (live) live.innerHTML = p.speechInterimText ? `<b>${esc(p.speechInterimText)}</b>` : '';
}

function updateCharCount() {
  const p = app.practice;
  const el = document.getElementById('charCount');
  if (!p || !el) return;
  el.textContent = `${(p.text || '').length} / 3000`;
}

function setMeter(level) {
  const meter = document.getElementById('meter');
  if (!meter) return;
  const bars = meter.children;
  const active = !!(app.practice && app.practice.speechActive);
  meter.classList.toggle('active', active);
  const base = active ? 0.12 + 0.88 * clamp(Number(level) || 0, 0, 1) : 0;
  for (let i = 0; i < bars.length; i++) {
    const w = METER_WEIGHTS[i] || 0.5;
    const h = active ? Math.max(4, Math.round(4 + base * w * 24)) : 6;
    bars[i].style.height = `${h}px`;
  }
}

function isAnySpeechRunning() {
  const p = app.practice;
  if (!p) return false;
  if (p.speechActive || p.speechStarting || p.speechBusy) return true;
  if (app.speech && app.speech.isActive()) return true;
  if (app.recorder && app.recorder.isRecording()) return true;
  return false;
}

async function startSpeech() {
  const p = app.practice;
  if (!p || p.phase !== 'running' || p.mode !== 'practice') return;
  if (p.submitting || p.busyText || p.timedOut) return;
  if (isAnySpeechRunning()) return;
  p.speechError = null;
  p.speechErrorCode = null;
  if (p.backendAsr) { await startBackendRecording(); return; }
  if (!p.secureForMic) {
    p.speechError = speechErrorMessage('insecure');
    p.speechErrorCode = 'insecure';
    updateSpeechUi();
    return;
  }
  if (!isWebSpeechSupported()) {
    p.speechError = speechErrorMessage('unsupported');
    p.speechErrorCode = 'unsupported';
    updateSpeechUi();
    return;
  }
  const ctrl = ensureSpeech();
  p.speechBusy = true;
  p.speechStarting = true;
  p.speechActive = false;
  p.speechPrefix = (p.text || '').trim();
  p.speechFinalText = '';
  p.speechInterimText = '';
  p.holdWanted = true;
  updateSpeechUi();
  try {
    const ok = await ctrl.start();
    if (app.practice !== p) return;
    p.speechBusy = false;
    if (!ok) {
      p.speechStarting = false;
      p.speechActive = false;
      if (!p.speechError) { p.speechError = '语音启动失败，请重试或直接输入。'; p.speechErrorCode = 'unknown'; }
      updateSpeechUi();
      return;
    }
    if (app.settings.holdToTalk && p.holdWanted === false) {
      stopSpeech();
      return;
    }
    updateSpeechUi();
  } catch (err) {
    if (app.practice !== p) return;
    p.speechBusy = false;
    p.speechStarting = false;
    p.speechActive = false;
    p.speechError = err && err.message ? err.message : '语音启动失败，请重试或直接输入。';
    p.speechErrorCode = 'unknown';
    updateSpeechUi();
  }
}

function stopSpeech() {
  const p = app.practice;
  const ctrl = app.speech;
  if (!ctrl) {
    if (p) { p.speechActive = false; p.speechStarting = false; updateSpeechUi(); }
    return;
  }
  const res = ctrl.stop(); // 触发 onUpdate 同步 textarea
  if (app.practice !== p || !p) return;
  const chunk = res && res.text ? res.text : '';
  if (chunk) {
    p.text = joinSpeechParts(p.speechPrefix || '', chunk);
    const ta = document.getElementById('answerTextarea');
    if (ta) ta.value = p.text;
  }
  p.speechPrefix = '';
  p.speechFinalText = '';
  p.speechInterimText = '';
  p.speechActive = false;
  p.speechStarting = false;
  p.speechBusy = false;
  updateCharCount();
  updateSpeechUi();
}

function stopSpeechOrRecorder() {
  const p = app.practice;
  if (!p) return;
  if (p.backendAsr || (app.recorder && app.recorder.isRecording())) {
    stopBackendRecording();
    return;
  }
  stopSpeech();
}

async function startBackendRecording() {
  const p = app.practice;
  if (!p || p.speechBusy) return;
  if (!p.recorderSupported) {
    p.speechError = speechErrorMessage('recorder-unsupported');
    p.speechErrorCode = 'recorder-unsupported';
    updateSpeechUi();
    return;
  }
  if (!p.secureForMic) {
    p.speechError = speechErrorMessage('insecure');
    p.speechErrorCode = 'insecure';
    updateSpeechUi();
    return;
  }
  p.speechError = null;
  p.speechErrorCode = null;
  p.speechBusy = true;
  p.speechStarting = true;
  p.holdWanted = true;
  updateSpeechUi();
  const rec = new BackendRecorder({
    onVolume: (v) => {
      if (app.practice !== p) return;
      p.meterLevel = v;
      setMeter(v);
    },
    onState: (st) => {
      if (app.practice !== p) return;
      p.speechActive = st === 'recording';
      p.speechStarting = st === 'starting';
      updateSpeechUi();
    },
  });
  try {
    await rec.start();
    if (app.practice !== p) { rec.cancel(); return; }
    app.recorder = rec;
    p.speechBusy = false;
    if (app.settings.holdToTalk && p.holdWanted === false) {
      stopBackendRecording();
      return;
    }
    updateSpeechUi();
  } catch (err) {
    if (app.practice !== p) return;
    p.speechBusy = false;
    p.speechStarting = false;
    p.speechActive = false;
    p.speechError = err && err.message ? err.message : '录音启动失败，请重试或直接输入。';
    p.speechErrorCode = err && err.code ? err.code : 'recorder';
    updateSpeechUi();
  }
}

async function stopBackendRecording() {
  const p = app.practice;
  const rec = app.recorder;
  if (!p || !rec) return;
  p.speechBusy = true;
  p.speechActive = false;
  p.speechStarting = false;
  updateSpeechUi();
  let blob;
  try {
    blob = await rec.stop();
  } catch (err) {
    app.recorder = null;
    if (app.practice === p) {
      p.speechBusy = false;
      p.speechError = err && err.message ? err.message : '录音失败，请重试。';
      p.speechErrorCode = 'recorder';
      updateSpeechUi();
    }
    return;
  }
  app.recorder = null;
  if (app.practice !== p) return;
  p.speechTranscribing = true;
  updateSpeechUi();
  try {
    const res = await transcribeAudio(blob, app.settings.asrLang);
    if (app.practice !== p) return;
    const txt = (res && res.text ? String(res.text) : '').trim();
    if (txt) {
      p.text = joinSpeechParts((p.text || '').trim(), txt);
      const ta = document.getElementById('answerTextarea');
      if (ta) ta.value = p.text;
      updateCharCount();
    } else {
      p.speechError = '没有识别到有效内容，请靠近麦克风再说一遍。';
      p.speechErrorCode = 'empty';
    }
  } catch (err) {
    if (app.practice !== p) return;
    p.speechError = err && err.message ? err.message : '语音转写失败，请重试或直接输入。';
    p.speechErrorCode = 'asr';
  } finally {
    if (app.practice === p) {
      p.speechBusy = false;
      p.speechTranscribing = false;
      updateSpeechUi();
    }
  }
}

function updateSpeechUi() {
  const p = app.practice;
  const btn = document.getElementById('micBtn');
  if (!p || !btn) return;
  const disabled = p.submitting || !!p.busyText || p.timedOut || p.phase !== 'running' || p.mode !== 'practice';
  btn.disabled = disabled || p.speechBusy;
  btn.classList.toggle('recording', !!p.speechActive);
  const labelEl = document.getElementById('micLabel');
  const hold = !!app.settings.holdToTalk;
  let label = hold ? '按住说话' : '点击开始说话';
  if (p.backendAsr) label = hold ? '按住录音' : '点击开始录音';
  if (p.speechTranscribing) label = '正在转写…';
  else if (p.speechBusy) label = '正在启动…';
  else if (p.speechActive) {
    if (p.backendAsr) label = hold ? '松开结束录音' : '点击结束录音';
    else label = hold ? '松开结束说话' : '点击结束说话';
  }
  if (labelEl) labelEl.textContent = label;

  const statusEl = document.getElementById('speechStatus');
  const statusText = document.getElementById('speechStatusText');
  if (statusEl && statusText) {
    statusEl.classList.toggle('recording', !!p.speechActive);
    statusEl.classList.toggle('starting', !!(p.speechStarting || p.speechBusy));
    if (p.speechTranscribing) statusText.textContent = '后端转写中…';
    else if (p.speechActive) statusText.textContent = '正在听…';
    else if (p.speechStarting || p.speechBusy) statusText.textContent = '启动中…';
    else if (p.speechError) statusText.textContent = '未在识别';
    else statusText.textContent = '未开始';
  }

  const hint = document.getElementById('micHint');
  if (hint) {
    let text = '';
    if (!p.secureForMic) text = '当前页面不是 https / localhost，浏览器不允许使用麦克风。请改用 http://127.0.0.1:8000 或 localhost 访问。';
    else if (p.backendAsr) text = `当前使用“后端 ASR 录音上传”识别（语言 ${app.settings.asrLang}）。${hold ? '按住麦克风录音，松开后自动上传转写。' : '点击开始录音，再点一次结束并上传转写。'} 录音期间倒计时继续。`;
    else if (!p.webSpeechSupported) text = '当前浏览器不支持 Web Speech API，请改用电脑或安卓版 Chrome / Edge；也可以直接键盘输入，或在设置中开启“后端 ASR 录音上传”。';
    else text = `识别语言 ${app.settings.asrLang}。${hold ? '按住麦克风说话，松开结束。' : '点击麦克风开始说话，再点一次结束。'} 说话期间倒计时继续走；识别结果会实时填入下方文本框，可修改后再提交。`;
    hint.textContent = text;
  }

  const ta = document.getElementById('answerTextarea');
  if (ta) ta.readOnly = !!(p.speechActive || p.speechStarting || p.submitting || p.busyText);

  const live = document.getElementById('liveTranscript');
  if (live) {
    if (p.speechTranscribing) live.textContent = '正在上传录音并转写，请稍候…';
    else if (p.speechInterimText) live.innerHTML = `<b>${esc(p.speechInterimText)}</b>`;
    else if (p.speechActive) live.textContent = '正在聆听，请说出你的思路…';
    else live.textContent = '';
  }

  const errBox = document.getElementById('speechErrorBox');
  if (errBox) {
    if (p.speechError) {
      const canRetry = !disabled;
      errBox.innerHTML = `<div class="callout danger" style="margin-top:2px">
        <span class="c-ico">${icon('alert')}</span>
        <div class="grow">${esc(p.speechError)}
          <div class="flex gap-8 mt-8 wrap">
            ${canRetry ? `<button type="button" class="btn btn-sm btn-primary" id="retrySpeechBtn">${icon('refresh')} 重试</button>` : ''}
            <a class="btn btn-sm btn-ghost" href="#/settings">语音设置</a>
          </div>
        </div>
      </div>`;
      const rb = document.getElementById('retrySpeechBtn');
      if (rb) rb.addEventListener('click', () => {
        p.speechError = null;
        p.speechErrorCode = null;
        startSpeech();
      });
    } else {
      errBox.innerHTML = '';
    }
  }
  if (p.speechActive) setMeter(p.meterLevel || 0);
  else if (document.getElementById('meter')) {
    const meter = document.getElementById('meter');
    meter.classList.remove('active');
    Array.from(meter.children).forEach((b) => { b.style.height = '6px'; });
  }
}

// ---------------------------------------------------------------------------
// 提交、纠错确认、判分
// ---------------------------------------------------------------------------
function showSubmitBusy(text) {
  const p = app.practice;
  if (!p) return;
  p.busyText = text || '处理中…';
  const box = document.getElementById('submitBusyBox');
  if (box) box.innerHTML = `<div class="inline-loading" style="margin-top:10px"><span class="spinner sm"></span> ${esc(p.busyText)}</div>`;
  const submitBtn = document.getElementById('submitBtn');
  if (submitBtn) submitBtn.disabled = true;
  const skipBtn = document.getElementById('skipBtn');
  if (skipBtn) skipBtn.disabled = true;
  const clearBtn = document.getElementById('clearTextBtn');
  if (clearBtn) clearBtn.disabled = true;
  const redoBtn = document.getElementById('redoSpeechBtn');
  if (redoBtn) redoBtn.disabled = true;
  const ta = document.getElementById('answerTextarea');
  if (ta) ta.readOnly = true;
  updateSpeechUi();
  updateTimerDom();
}

function hideSubmitBusy() {
  const p = app.practice;
  if (!p) return;
  p.busyText = '';
  const box = document.getElementById('submitBusyBox');
  if (box) box.innerHTML = '';
  const submitBtn = document.getElementById('submitBtn');
  if (submitBtn) submitBtn.disabled = false;
  const skipBtn = document.getElementById('skipBtn');
  if (skipBtn) skipBtn.disabled = false;
  const clearBtn = document.getElementById('clearTextBtn');
  if (clearBtn) clearBtn.disabled = false;
  const redoBtn = document.getElementById('redoSpeechBtn');
  if (redoBtn) redoBtn.disabled = false;
  updateSpeechUi();
  updateTimerDom();
}

function promptCorrectionChoice({ raw, localText, localChanges, llmText, llmChanges }) {
  const changes = Array.isArray(llmChanges) ? llmChanges : [];
  const bodyHtml = `
    <div class="callout info mb-12">
      <span class="c-ico">${icon('info')}</span>
      <div>LLM 纠错只按高中数学语境修正识别错别字、符号与公式读法：<strong>不改原意、不补充思路、不评价对错</strong>。请确认用哪段文本提交判分（判分前不会展示答案）。</div>
    </div>
    <div class="compare-box mb-12">
      <h4>① 原始识别文本</h4>
      <div class="c-text">${esc(raw)}</div>
    </div>
    <div class="compare-box mb-12">
      <h4>② 本地规则纠错${localText !== raw ? '' : '（与原文一致）'}</h4>
      <div class="c-text">${esc(localText)}</div>
      ${changesListHtml(localChanges)}
    </div>
    <div class="compare-box">
      <h4>③ LLM 纠错${llmText !== localText ? '' : '（与本地纠错一致）'}</h4>
      <div class="c-text ${llmText !== localText ? 'diff-add' : ''}">${esc(llmText)}</div>
      ${changes.length ? `<ul class="diff-list">${changes.slice(0, 16).map((c) => `<li><span class="chip sm">LLM</span><span class="from">${esc(safeText(c.from))}</span><span>→</span><span class="to">${esc(safeText(c.to))}</span>${c.reason ? `<span class="muted">（${esc(safeText(c.reason))}）</span>` : ''}</li>`).join('')}</ul>` : '<div class="small muted mt-8">LLM 未列出具体改动</div>'}
    </div>`;
  return openModal({
    title: '请确认纠错结果（提交前）',
    bodyHtml,
    wide: true,
    buttons: [
      { label: '保留识别原文', value: 'raw', cls: 'btn-ghost' },
      { label: '仅用本地纠错', value: 'local', cls: 'btn-soft' },
      { label: '采用 LLM 纠正', value: 'llm', cls: 'btn-primary' },
    ],
  });
}

async function submitAnswer({ auto = false } = {}) {
  const p = app.practice;
  if (!p || p.phase !== 'running' || p.mode !== 'practice') return;
  if (p.submitting || p.busyText) return;
  p.submitError = null;

  // 1) 若正在语音识别，先结束并拿到最终文本
  if (p.backendAsr && app.recorder && app.recorder.isRecording()) {
    await stopBackendRecording();
    if (app.practice !== p) return;
  } else if (p.speechActive || p.speechStarting || (app.speech && app.speech.isActive())) {
    if (!p.backendAsr) stopSpeech();
  }

  const raw = (p.text || '').trim();
  if (!raw) {
    toast('还没有内容：请先点击麦克风说出思路，或在文本框输入。', 'warn');
    const ta = document.getElementById('answerTextarea');
    if (ta) ta.focus();
    return;
  }
  if (raw.length < 10) {
    toast('请说具体一些（至少 10 个字），再提交判分。', 'warn');
    const ta = document.getElementById('answerTextarea');
    if (ta) ta.focus();
    return;
  }
  if (!app.corrector) app.corrector = new MathCorrector(app.lexicon || FALLBACK_LEXICON);

  // 2) 暂停计时并记录用时
  pausePracticeTimer();
  const elapsed = Math.round(getElapsedMs(p) / 1000);
  const timedOut = !!p.timedOut;
  const isOvertime = timedOut || elapsed > p.totalSeconds;
  updateTimerDom();

  // 3) 本地规则纠错（离线可用）
  const local = app.corrector.correct(raw, { removeFillers: app.settings.removeFillers });
  let localText = (local.text || raw).trim();
  let finalText = localText;
  let judgeRawText = raw;
  let finalChanges = (local.changes || []).slice();
  const localShown = localText;

  // 4) LLM 纠错（手动提交时弹窗确认；时间到自动提交时直接用本地纠错，避免弹窗阻塞）
  if (!auto && app.settings.llmCorrect) {
    showSubmitBusy('AI 正在按数学语境纠正识别文本…');
    try {
      const res = await correctText({ text: localText, creds: credsFromSettings(app.settings) });
      const llmText = (res && typeof res.corrected === 'string' && res.corrected.trim()) ? res.corrected.trim() : localText;
      const llmChanges = Array.isArray(res && res.changes) ? res.changes : [];
      if (llmText !== localText || llmChanges.length) {
        hideSubmitBusy();
        const choice = await promptCorrectionChoice({ raw, localText: localShown, localChanges: local.changes || [], llmText, llmChanges });
        if (app.practice !== p) return;
        if (choice === null) {
          // 用户关闭弹窗 → 取消本次提交，恢复计时
          p.submitError = null;
          if (!p.timedOut && p.remainingMs > 0) {
            resumePracticeTimer();
            renderDynamicPanels();
            updateTimerDom();
          } else {
            updateSpeechUi();
          }
          return;
        }
        if (choice === 'llm') {
          judgeRawText = raw;
          finalText = llmText;
          finalChanges = (local.changes || []).map((c) => ({ ...c })).concat(llmChanges.map((c) => ({
            from: safeText(c.from), to: safeText(c.to), reason: safeText(c.reason), type: c.type || 'llm',
          })));
        } else if (choice === 'raw') {
          judgeRawText = raw;
          finalText = raw;
          finalChanges = [];
        } else {
          judgeRawText = raw;
          finalText = localShown;
          finalChanges = (local.changes || []).slice();
        }
      }
    } catch (err) {
      hideSubmitBusy();
      toast('AI 纠错失败，已使用本地纠错结果继续：' + (err && err.message ? err.message : '网络异常'), 'warn', 3600);
    }
  }
  if (app.practice !== p) return;
  hideSubmitBusy();

  finalText = (finalText || '').trim();
  if (!finalText) finalText = raw;
  if (finalText.length < 10) {
    toast('纠错后的内容不足 10 个字，请补充你的思路后再提交。', 'warn');
    if (!p.timedOut && p.remainingMs > 0 && p.paused) {
      resumePracticeTimer();
      renderDynamicPanels();
      updateTimerDom();
    }
    return;
  }

  p.pending = {
    rawOriginal: raw,
    rawText: judgeRawText,
    localText: localShown,
    text: finalText,
    changes: finalChanges,
    elapsed,
    timedOut,
    isOvertime,
  };
  p.submitting = true;
  p.submitStage = 'judging';
  p.submitError = null;
  renderDynamicPanels();
  await judgeAndFinish();
}

async function retryPendingJudge() {
  const p = app.practice;
  if (!p || !p.pending || p.submitting) return;
  p.submitting = true;
  p.submitStage = 'judging';
  p.submitError = null;
  renderDynamicPanels();
  await judgeAndFinish();
}

function editAfterJudgeError() {
  const p = app.practice;
  if (!p) return;
  p.submitError = null;
  p.pending = null;
  p.submitting = false;
  if (p.phase === 'running' && !p.timedOut && p.paused && p.remainingMs > 0) {
    resumePracticeTimer();
  }
  renderDynamicPanels();
  updateTimerDom();
}

async function judgeAndFinish() {
  const p = app.practice;
  if (!p || !p.pending) return;
  const pending = p.pending;
  p.submitting = true;
  p.submitStage = 'judging';
  p.submitError = null;
  const stageEl = () => document.querySelector('#answerPanel .inline-loading');
  try {
    const result = await judgeAnswer({
      questionId: p.qid,
      text: pending.text,
      elapsedSeconds: pending.elapsed,
      timeLimit: p.totalSeconds,
      creds: credsFromSettings(app.settings),
    });
    if (app.practice !== p) return;
    p.submitStage = 'solution';
    const se = stageEl();
    if (se) se.innerHTML = `<span class="spinner sm"></span> 判分完成，正在获取参考答案与解析…`;

    let solution = null;
    let solutionError = null;
    try {
      solution = await getSolution(p.qid);
    } catch (e) {
      solutionError = (e && e.message) ? e.message : '获取参考答案失败，可在结果页重试。';
    }
    if (app.practice !== p) return;
    if (solution && Array.isArray(solution.methods) && solution.methods.length < 3 && !solution.methods_limited) {
      try {
        const extra = await supplementMethods({ questionId: p.qid, creds: credsFromSettings(app.settings) });
        if (extra && Array.isArray(extra.methods)) {
          solution.methods = extra.methods;
          if (extra.ai_supplemented) solution.methods_ai_supplemented = true;
        }
      } catch (e) {
        solution.methodsError = (e && e.message) ? e.message : 'AI 补充方法失败，可稍后在结果页重试。';
      }
    }
    if (solution) {
      solution.loading = false;
      solution.error = solutionError;
    }
    const record = {
      questionId: p.qid,
      question: questionSnapshot(p.question),
      mode: 'practice',
      raw_text: pending.rawText,
      text: pending.text,
      changes: pending.changes,
      score: result.score,
      level: result.level,
      comment: result.comment,
      suggestion: result.suggestion,
      matched: result.matched,
      missing: result.missing,
      matched_method: result.matched_method,
      elapsed_seconds: pending.elapsed,
      time_limit: p.totalSeconds,
      extended_count: p.extendedCount,
      extra_seconds: p.extraSecondsUsed,
      timed_out: pending.timedOut,
      is_overtime: pending.isOvertime,
      auto_submitted: !!p.autoSubmitted,
      model: result.model || '',
      judge_mode: 'ai',
    };
    const saved = addHistory(record);
    p.phase = 'done';
    p.submitting = false;
    app.result = {
      record: saved || record,
      solution: solution,
      solutionError: solutionError,
      solutionLoading: false,
      fromQuestion: p.question,
    };
    saveLastResult(app.result);
    navigate('#/result');
  } catch (err) {
    if (app.practice !== p) return;
    p.submitting = false;
    p.submitStage = '';
    p.submitError = (err && err.message) ? err.message : 'AI 判分失败，请重试。';
    renderDynamicPanels();
    updateTimerDom();
  }
}

async function finishEmptyTimeout() {
  const p = app.practice;
  if (!p) return;
  const elapsed = Math.round(getElapsedMs(p) / 1000);
  const record = {
    questionId: p.qid,
    question: questionSnapshot(p.question),
    mode: 'practice',
    raw_text: '',
    text: '',
    changes: [],
    score: null,
    level: '未作答',
    comment: '时间到，未作答',
    suggestion: '',
    matched: [],
    missing: [],
    matched_method: '',
    elapsed_seconds: elapsed,
    time_limit: p.totalSeconds,
    extended_count: p.extendedCount,
    extra_seconds: p.extraSecondsUsed,
    timed_out: true,
    is_overtime: true,
    auto_submitted: true,
    judge_mode: 'none',
  };
  const saved = addHistory(record);
  p.phase = 'done';
  p.submitting = false;
  app.result = { record: saved || record, solution: null, solutionError: '', solutionLoading: false, noAnswer: true, fromQuestion: p.question };
  saveLastResult(app.result);
  navigate('#/result');
}

async function handleTimeUp() {
  const p = app.practice;
  if (!p || p.phase !== 'running') return;

  if (p.mode === 'demo') {
    p.demoElapsedMs = getElapsedMs(p);
    if (p.demoDone) { renderDemoPanel(); updateTimerDom(); }
    // 若演示请求仍在加载：等它返回后再展示（计时已停在 0）
    return;
  }

  // 时间到：停止语音识别并保留已识别文本
  if (p.backendAsr && app.recorder) {
    try { app.recorder.cancel(); } catch (e) { /* ignore */ }
    app.recorder = null;
    p.speechActive = false; p.speechStarting = false; p.speechBusy = false;
  } else if (p.speechActive || p.speechStarting || (app.speech && app.speech.isActive())) {
    stopSpeech();
  }
  updateTimerDom();

  if (app.settings.timeUpAutoSubmit) {
    p.autoSubmitted = true;
    const text = (p.text || '').trim();
    if (!text) {
      await finishEmptyTimeout();
      return;
    }
    if (text.length < 10) {
      // 时间到但内容太短：按“请说具体”的规则不调用 AI，给出提示，允许在提示下补充后手动提交
      p.autoSubmitted = false;
      toast('时间到！已识别的内容不足 10 个字，请补充具体思路后点击“提交判分”。', 'warn', 4200);
      renderDynamicPanels();
      updateTimerDom();
      return;
    }
    renderDynamicPanels();
    updateTimerDom();
    await submitAnswer({ auto: true });
  } else {
    toast('时间到！已停止计时与语音识别，可继续修改文字后手动提交。', 'warn', 4200);
    renderDynamicPanels();
    updateTimerDom();
  }
}

async function skipQuestion() {
  const p = app.practice;
  if (!p || p.submitting) return;
  const ok = await confirmDialog('跳过本题？', '跳过后本题不计入成绩，系统会按当前筛选条件为你换一道题。', { okText: '跳过并换一题', cancelText: '继续作答' });
  if (!ok) return;
  stopPracticeSession();
  app.practice = null;
  try {
    const q = await randomQuestion(buildRandomPayload());
    navigate(`#/practice?qid=${encodeURIComponent(q.id)}&t=${Date.now()}`);
  } catch (err) {
    toast('换题失败：' + (err.message || '请返回首页重试'), 'error', 3600);
    navigate('#/home');
  }
}

// ---------------------------------------------------------------------------
// 结果页
// ---------------------------------------------------------------------------
function methodCardHtml(m, i) {
  const name = safeText(m && m.name) || `方法 ${i + 1}`;
  const idea = safeText(m && m.idea);
  const steps = Array.isArray(m && m.steps) ? m.steps : (m && m.steps ? [String(m.steps)] : []);
  const pitfalls = Array.isArray(m && m.pitfalls) ? m.pitfalls : (m && m.pitfalls ? [String(m.pitfalls)] : []);
  const condition = safeText(m && m.condition);
  const isAI = !!(m && (m.ai_supplemented || m.source === 'AI 补充'));
  const sourceChip = isAI
    ? `<span class="chip badge-ai">AI 补充</span>`
    : (m && m.source ? `<span class="chip">${esc(safeText(m.source))}</span>` : '');
  return `<details class="method-card" ${i === 0 ? 'open' : ''}>
    <summary>
      <span class="m-idx">${i + 1}</span>
      <span class="m-name">${esc(name)}</span>
      ${sourceChip}
      <span class="m-chevron">${icon('chevronDown')}</span>
    </summary>
    <div class="m-body">
      <div class="m-row"><span class="m-label">核心思想</span>${fmtMath(idea || '—')}</div>
      <div class="m-row"><span class="m-label">关键步骤</span>${steps.length ? `<ol>${steps.map((s) => `<li>${fmtMath(safeText(s))}</li>`).join('')}</ol>` : '—'}</div>
      <div class="m-row"><span class="m-label">易错点</span>${pitfalls.length ? `<ul>${pitfalls.map((s) => `<li>${fmtMath(safeText(s))}</li>`).join('')}</ul>` : '—'}</div>
      <div class="m-row"><span class="m-label">适用条件</span>${fmtMath(condition || '—')}</div>
    </div>
  </details>`;
}

function solutionHtml(sol, loading, error, retryBtnId) {
  if (loading) {
    return `<div class="card lg"><div class="inline-loading"><span class="spinner sm"></span> 正在获取参考答案与解析…</div></div>`;
  }
  if (!sol) {
    if (!error) return '';
    return `<div class="card lg"><div class="callout danger"><span class="c-ico">${icon('alert')}</span><div class="grow"><strong>参考答案加载失败：</strong>${esc(error)}<div class="mt-8"><button type="button" class="btn btn-sm btn-primary" id="${escAttr(retryBtnId)}">${icon('refresh')} 重试加载</button></div></div></div></div>`;
  }
  const methods = Array.isArray(sol.methods) ? sol.methods : [];
  const hasAI = methods.some((m) => m && (m.ai_supplemented || m.source === 'AI 补充')) || sol.methods_ai_supplemented;
  const limitedReal = !!sol.methods_limited;
  const solLabel = limitedReal ? '参考解析' : '正确思路';
  let html = `<div class="card lg">
    <div class="card-title"><span class="ico">${icon('target')}</span>${solLabel} <span class="chip primary">${methods.length} 种${limitedReal ? '解析' : '方法'}</span>${hasAI ? '<span class="chip badge-ai">含 AI 补充方法</span>' : ''}</div>`;
  if (error) {
    html += `<div class="callout warn mb-12"><span class="c-ico">${icon('alert')}</span><div class="grow">${esc(error)}<div class="mt-8"><button type="button" class="btn btn-sm btn-primary" id="${escAttr(retryBtnId)}">${icon('refresh')} 重试加载 / 补充方法</button></div></div></div>`;
  }
  if (sol.methodsError) {
    html += `<div class="callout warn mb-12"><span class="c-ico">${icon('alert')}</span><div>AI 补充方法失败：${esc(sol.methodsError)}（已展示题库中现有的 ${methods.length} 种方法）</div></div>`;
  }
  if (!methods.length) {
    html += `<div class="empty"><p>暂无参考思路。</p></div>`;
  } else {
    html += `<div class="methods-list">${methods.map((m, i) => methodCardHtml(m, i)).join('')}</div>`;
  }
  if (methods.length < 3) {
    if (limitedReal) {
      const isMock = sol.origin === 'mock_exam';
      const limitNote = isMock
        ? `本题为各地新高考模拟卷压轴题（公开来源）：题库仅收录 ${methods.length} 种公开参考答案与解析，不自动用 AI 补写“多种思路”，以免混淆来源；如需更多解法，可结合解析进一步思考。`
        : `本题为 2016–2026 高考真题精选：题库仅收录 ${methods.length} 种来自公开来源的完整解析（由开源作者独立推导，非官方标准答案），不自动用 AI 补写“多种思路”，以免混淆来源；如需更多解法，可结合解析进一步思考。`;
      html += `<div class="callout info mt-12"><span class="c-ico">${icon('info')}</span><div>${limitNote}</div></div>`;
    } else {
      html += `<div class="callout warn mt-12"><span class="c-ico">${icon('info')}</span><div>本题目前只有 ${methods.length} 种方法。${hasAI ? '' : '可点击上方“重试加载 / 补充方法”尝试让 AI 补充（补充的方法会标“AI 补充”）。'}</div></div>`;
    }
  }
  html += `</div>`;
  return html;
}

function renderResult() {
  let r = app.result || getLastResult();
  if (!r || !r.record) {
    setAppHtml(`<div class="card lg"><div class="empty">
      <div class="e-ico">${icon('award')}</div>
      <h3>暂无判分结果</h3>
      <p>完成一道题的限时思路训练后，结果会显示在这里。</p>
      <div class="mt-12"><a class="btn btn-primary" href="#/home">${icon('play')} 去练习</a></div>
    </div></div>`);
    return;
  }
  app.result = r;
  const rec = r.record;
  const q = rec.question || r.fromQuestion || {};
  const hasScore = typeof rec.score === 'number';
  const lvKey = hasScore ? levelKeyFromScore(rec.score) : 'none';
  const oi = q && q.id ? originInfo(q) : null;
  const inWrong = isInWrongbook(rec.questionId);

  const metaChips = [];
  metaChips.push(`<span class="chip">${icon('clock')} 用时 ${fmtDuration(rec.elapsed_seconds)}</span>`);
  metaChips.push(`<span class="chip outline">本题限时 ${rec.time_limit} 秒${rec.extended_count ? `（含加时 ${rec.extended_count} 次 +${rec.extra_seconds} 秒）` : ''}</span>`);
  if (rec.timed_out) metaChips.push(`<span class="chip danger">超时</span>`);
  else if (rec.is_overtime) metaChips.push(`<span class="chip warn">超时提交</span>`);
  else if (hasScore) metaChips.push(`<span class="chip success">按时完成</span>`);
  if (rec.extended_count > 0) metaChips.push(`<span class="chip violet">使用加时 ${rec.extended_count} 次</span>`);
  if (rec.auto_submitted) metaChips.push(`<span class="chip warn">时间到自动提交</span>`);
  if (rec.cached) metaChips.push(`<span class="chip outline">命中判分缓存</span>`);
  if (q.type) metaChips.push(typeChip(q.type));
  if (q.difficulty_stars) metaChips.push(starsHtml(q.difficulty_stars));

  const rawShown = rec.raw_text || '';
  const textShown = rec.text || '';
  const identical = rawShown === textShown;

  let html = `
    <div class="practice-top">
      <div class="flex items-center gap-8 wrap">
        <a class="btn btn-ghost btn-sm" href="#/home">${icon('arrowLeft')} 返回首页</a>
        <h2 style="font-size:20px">${hasScore ? '判分结果' : '本次结果'}</h2>
        ${oi ? `<span class="chip ${oi.cls}">${esc(oi.text)}</span>` : ''}
      </div>
      <span class="small muted">判分完成，现已解锁参考答案与正确思路</span>
    </div>

    <div class="card lg">
      <div class="result-hero">
        <div class="score-badge lv-${lvKey}">
          <div class="sc">${hasScore ? rec.score : '—'}</div>
          <div class="sc-unit">${hasScore ? '分 / 100' : '未作答'}</div>
        </div>
        <div class="result-summary">
          <div class="r-level">${esc(rec.level || (hasScore ? '' : '时间到，未作答'))}
            ${hasScore && rec.matched_method ? `<span class="chip primary">最接近：${esc(rec.matched_method)}</span>` : ''}
          </div>
          <div class="r-comment">${esc(rec.comment || (hasScore ? '' : '时间到，未作答。'))}</div>
          <div class="result-meta">${metaChips.join('')}</div>
        </div>
      </div>
      ${q && q.stem ? `<details class="mt-16"><summary class="small muted" style="cursor:pointer">查看题目（${esc(plainPreview(q.stem, 48))}）</summary>
        <div class="mt-12"><div class="small muted">${esc(safeText(q.year))} 年 · ${esc(safeText(q.region))} · ${esc(safeText(q.exam))} · 第 ${esc(safeText(q.number))} 题</div>
        <div class="q-stem mt-8" style="font-size:15.5px;line-height:1.85">${fmtMath(q.stem)}</div>
        ${Array.isArray(q.options) && q.options.length ? `<div class="q-options">${q.options.map((o) => `<div class="q-option">${fmtMath(o)}</div>`).join('')}</div>` : ''}
        </div>
      </details>` : ''}
    </div>`;

  if (!hasScore) {
    html += `<div class="card lg mt-16"><div class="empty" style="padding:24px 10px">
      <div class="e-ico" style="color:var(--warn)">${icon('clock')}</div>
      <h3>时间到，未作答</h3>
      <p>本题未提交任何思路，未调用 AI 判分；按照“判分后才展示正确思路”的规则，本题暂不展示答案与参考方法。可以重做本题，或换一道题继续训练。</p>
      <div class="flex gap-8 mt-16 wrap" style="justify-content:center">
        <button type="button" class="btn btn-primary" id="redoBtn">${icon('refresh')} 重做本题</button>
        <button type="button" class="btn btn-soft" id="againBtn">${icon('play')} 再来一题</button>
        <a class="btn btn-ghost" href="#/home">${icon('home')} 返回首页</a>
      </div>
    </div></div>`;
    html += resultActionBindHtml();
    setAppHtml(html);
    bindResultActions({ rec, hasScore, inWrong });
    return;
  }

  // 点评：命中 / 缺失
  const matched = Array.isArray(rec.matched) ? rec.matched : [];
  const missing = Array.isArray(rec.missing) ? rec.missing : [];
  html += `<div class="result-grid">
    <div class="card">
      <div class="card-title"><span class="ico" style="color:var(--success)">${icon('check')}</span>命中的关键点 <span class="chip success">${matched.length}</span></div>
      ${matched.length ? `<ul class="point-list hit">${matched.map((m) => `<li><span class="p-ico">✓</span><span>${fmtMath(safeText(m))}</span></li>`).join('')}</ul>` : '<p class="small muted">AI 未识别到明确命中的关键点，可对照下方正确思路检查方向。</p>'}
    </div>
    <div class="card">
      <div class="card-title"><span class="ico" style="color:var(--warn)">${icon('alert')}</span>缺失 / 错误点 <span class="chip warn">${missing.length}</span></div>
      ${missing.length ? `<ul class="point-list miss">${missing.map((m) => `<li><span class="p-ico">!</span><span>${fmtMath(safeText(m))}</span></li>`).join('')}</ul>` : '<p class="small muted">没有明显缺失或错误点，继续保持。</p>'}
    </div>
  </div>`;

  if (rec.suggestion) {
    html += `<div class="callout info mt-16"><span class="c-ico">${icon('sparkles')}</span><div><strong>改进建议：</strong>${fmtMath(safeText(rec.suggestion))}</div></div>`;
  }

  // 原话 → 纠错后
  html += `<div class="card lg mt-16">
    <div class="card-title"><span class="ico">${icon('edit')}</span>我的原话（识别）→ 纠错后（用于判分）</div>
    <div class="compare-grid">
      <div class="compare-box"><h4>原始识别文本</h4><div class="c-text">${esc(rawShown || '（空）')}</div></div>
      <div class="compare-box"><h4>纠错后文本（提交判分用）</h4><div class="c-text ${identical ? '' : 'diff-add'}">${esc(textShown || '（空）')}</div></div>
    </div>
    ${rec.changes && rec.changes.length ? `<div class="small muted mt-12">纠错记录（共 ${rec.changes.length} 条）：</div>${changesTableHtml(rec.changes)}` : `<p class="small muted mt-12">${identical ? '未检测到需要纠正的识别错误，原文直接用于判分。' : '文本经过规范化处理，无逐条纠错记录。'}</p>`}
  </div>`;

  // 参考答案
  const sol = r.solution;
  html += `<div class="card lg mt-16">
    <div class="card-title"><span class="ico">${icon('book')}</span>参考答案</div>
    <div class="answer-text">${sol && sol.answer ? fmtMath(sol.answer) : '<span class="muted">参考答案将在下方解析加载成功后显示。</span>'}</div>
    ${sol && sol.answer_source ? `<p class="small muted mt-8">答案来源：${esc(sol.answer_source)}</p>` : ''}
    ${q.figure_note ? `<p class="small muted mt-8">图形说明：${esc(q.figure_note)}</p>` : ''}
    ${q.curation_note ? `<details class="mt-12"><summary class="small muted" style="cursor:pointer">整理 / 来源说明（含存疑标注）</summary><div class="small muted mt-8" style="line-height:1.75">${esc(q.curation_note)}</div></details>` : ''}
    ${q.source_url && safeUrl(q.source_url) ? `<p class="small mt-8"><a href="${escAttr(safeUrl(q.source_url))}" target="_blank" rel="noopener noreferrer">查看公开来源页面 ↗</a></p>` : ''}
  </div>`;

  // 正确思路
  html += `<div class="mt-16" id="solutionSection">${solutionHtml(sol, r.solutionLoading, r.solutionError, 'retrySolutionBtn')}</div>`;

  html += resultActionBindHtml();
  setAppHtml(html);
  bindResultActions({ rec, hasScore, inWrong });

  document.querySelectorAll('#retrySolutionBtn').forEach((btn) => btn.addEventListener('click', retryLoadSolution));
}

function resultActionBindHtml() {
  return `<div class="result-actions">
    <button type="button" class="btn btn-soft" id="wrongbookBtn"></button>
    <button type="button" class="btn btn-primary" id="againBtn">${icon('play')} 再来一题</button>
    <button type="button" class="btn btn-ghost" id="redoBtn">${icon('refresh')} 重做本题</button>
    <a class="btn btn-ghost" href="#/home">${icon('home')} 返回首页</a>
  </div>`;
}

function bindResultActions({ rec, hasScore, inWrong }) {
  const wbBtn = document.getElementById('wrongbookBtn');
  if (wbBtn) {
    const sync = () => {
      const nowIn = isInWrongbook(rec.questionId);
      wbBtn.className = `btn ${nowIn ? 'btn-danger-soft' : 'btn-soft'}`;
      wbBtn.innerHTML = `${icon(nowIn ? 'check' : 'book')} ${nowIn ? '已在错题本 · 点击移出' : '加入错题本'}`;
    };
    sync();
    wbBtn.addEventListener('click', () => {
      if (isInWrongbook(rec.questionId)) {
        removeWrong(rec.questionId);
        toast('已从错题本移出', 'info');
      } else {
        addWrong(rec.questionId, rec);
        toast('已加入错题本，可在“错题本”里重做或导出', 'success');
      }
      sync();
    });
  }
  const againBtn = document.getElementById('againBtn');
  if (againBtn) againBtn.addEventListener('click', async () => {
    setBtnLoading(againBtn, true, '抽题中…');
    try {
      const q = await randomQuestion(buildRandomPayload());
      app.result = null;
      stopPracticeSession();
      app.practice = null;
      navigate(`#/practice?qid=${encodeURIComponent(q.id)}&t=${Date.now()}`);
    } catch (err) {
      toast('抽题失败：' + (err && err.message ? err.message : '请重试'), 'error', 3600);
      setBtnLoading(againBtn, false);
    }
  });
  const redoBtn = document.getElementById('redoBtn');
  if (redoBtn) redoBtn.addEventListener('click', () => {
    const qid = rec.questionId || (rec.question && rec.question.id);
    if (!qid) { toast('缺少题目 ID，无法重做', 'warn'); return; }
    app.result = null;
    stopPracticeSession();
    app.practice = null;
    navigate(`#/practice?qid=${encodeURIComponent(qid)}&fresh=1&t=${Date.now()}`);
  });
}

async function retryLoadSolution() {
  const r = app.result;
  if (!r) return;
  const rec = r.record;
  if (rec.score === null || rec.score === undefined) return;
  r.solutionLoading = true;
  r.solutionError = null;
  renderResult();
  try {
    let sol = await getSolution(rec.questionId);
    if (sol && Array.isArray(sol.methods) && sol.methods.length < 3 && !sol.methods_limited) {
      try {
        const extra = await supplementMethods({ questionId: rec.questionId, creds: credsFromSettings(app.settings) });
        if (extra && Array.isArray(extra.methods)) {
          sol.methods = extra.methods;
          if (extra.ai_supplemented) sol.methods_ai_supplemented = true;
        }
      } catch (e) {
        sol.methodsError = (e && e.message) ? e.message : 'AI 补充方法失败，请稍后重试。';
      }
    }
    r.solution = sol;
    r.solutionLoading = false;
    r.solutionError = null;
  } catch (err) {
    r.solutionLoading = false;
    r.solutionError = (err && err.message) ? err.message : '获取参考答案失败，请重试。';
  }
  saveLastResult(r);
  renderResult();
}

// ---------------------------------------------------------------------------
// 错题本
// ---------------------------------------------------------------------------
let wrongImportBound = false;
function renderWrong() {
  const list = getWrongbook();
  let html = `
    <div class="practice-top">
      <div class="flex items-center gap-8 wrap">
        <h2 style="font-size:21px">错题本</h2>
        <span class="chip primary">${list.length} 道</span>
      </div>
      <div class="flex gap-8 wrap">
        <button type="button" class="btn btn-soft btn-sm" id="exportWrongBtn" ${list.length ? '' : 'disabled'}>${icon('download')} 导出 JSON</button>
        <button type="button" class="btn btn-ghost btn-sm" id="importWrongBtn">${icon('upload')} 导入 JSON</button>
        <input type="file" id="wrongImportFile" accept=".json,application/json" class="hidden" />
      </div>
    </div>`;

  if (!list.length) {
    html += `<div class="card lg"><div class="empty">
      <div class="e-ico">${icon('book')}</div>
      <h3>错题本还是空的</h3>
      <p>在判分结果页点击“加入错题本”，做错的、思路不完整的题都会收在这里，方便重做和导出复习。</p>
      <div class="mt-12"><a class="btn btn-primary" href="#/home">${icon('play')} 去练习</a></div>
    </div></div>`;
    setAppHtml(html);
    bindWrongPage();
    return;
  }

  html += `<div class="wb-list">${list.map((w) => {
    const rec = w.record || {};
    const q = rec.question || {};
    const lvChip = rec.level ? `<span class="chip ${levelChipClass(rec.level)}">${esc(rec.level)}</span>` : '';
    const oi = q && q.id ? originInfo(q) : null;
    const stemPreview = q.stem ? fmtMath(q.stem) : '<span class="muted">（题目内容未保存，可点击“重做”重新加载）</span>';
    const raw = rec.raw_text || '';
    const corrected = rec.text || '';
    const showRaw = raw && raw !== corrected;
    const statusChips = [];
    if (rec.timed_out) statusChips.push('<span class="chip danger">超时</span>');
    if (rec.extended_count > 0) statusChips.push(`<span class="chip violet">加时 ${rec.extended_count} 次</span>`);
    if (rec.auto_submitted) statusChips.push('<span class="chip warn">自动提交</span>');
    return `<div class="wb-item" data-qid="${escAttr(w.questionId)}">
      <div class="wb-head">
        ${q.type ? typeChip(q.type) : ''} ${q.difficulty_stars ? starsHtml(q.difficulty_stars) : ''}
        ${oi ? `<span class="chip ${oi.cls}">${esc(oi.text)}</span>` : ''}
        ${(q.knowledge || []).map((k) => `<span class="chip">${esc(k)}</span>`).join('')}
        <span class="grow"></span>
        <span class="small muted">加入时间：${esc(fmtDateTime(w.addedAt))}</span>
      </div>
      ${q.exam ? `<div class="small muted mb-8">${esc(safeText(q.year))} 年 · ${esc(safeText(q.region))} · ${esc(safeText(q.exam))} · 第 ${esc(safeText(q.number))} 题</div>` : ''}
      <div class="wb-stem">${stemPreview}</div>
      <div class="wb-idea">
        <div><strong>我的思路（纠错后）：</strong>${corrected ? fmtMath(corrected) : '<span class="muted">（无）</span>'}</div>
        ${showRaw ? `<div class="wb-raw">原始识别：${esc(raw)}</div>` : ''}
      </div>
      <div class="wb-foot">
        <span class="wb-score">${typeof rec.score === 'number' ? rec.score + ' 分' : '未作答'}</span>
        ${lvChip}
        <span class="chip outline">用时 ${fmtDuration(rec.elapsed_seconds || 0)} / 限时 ${rec.time_limit || 0} 秒</span>
        ${statusChips.join('')}
        <span class="grow"></span>
        <button type="button" class="btn btn-primary btn-sm" data-redo="${escAttr(w.questionId)}">${icon('refresh')} 重做</button>
        <button type="button" class="btn btn-danger-soft btn-sm" data-del="${escAttr(w.questionId)}">${icon('trash')} 删除</button>
      </div>
      ${rec.comment ? `<div class="small muted mt-8">评语：${esc(rec.comment)}</div>` : ''}
    </div>`;
  }).join('')}</div>`;

  setAppHtml(html);
  bindWrongPage();
}

function bindWrongPage() {
  const list = getWrongbook();
  const exportBtn = document.getElementById('exportWrongBtn');
  if (exportBtn) exportBtn.addEventListener('click', () => {
    const data = exportWrongbook();
    if (!data.count) { toast('错题本为空，没有可导出的内容', 'warn'); return; }
    downloadJson(`错题本_${stamp()}.json`, data);
    toast(`已导出 ${data.count} 道错题`, 'success');
  });
  const importBtn = document.getElementById('importWrongBtn');
  const fileEl = document.getElementById('wrongImportFile');
  if (importBtn && fileEl) {
    importBtn.addEventListener('click', () => fileEl.click());
    fileEl.addEventListener('change', () => {
      const file = fileEl.files && fileEl.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => {
        try {
          const obj = JSON.parse(String(reader.result || ''));
          const res = importWrongbook(obj);
          toast(`导入完成：新增 ${res.added} 条，更新 ${res.updated} 条，跳过 ${res.skipped} 条，当前共 ${res.total} 条`, 'success', 3600);
          renderWrong();
        } catch (err) {
          toast('导入失败：' + (err && err.message ? err.message : '文件不是合法 JSON'), 'error', 3600);
        }
      };
      reader.onerror = () => toast('读取文件失败，请重试', 'error');
      reader.readAsText(file, 'utf-8');
      fileEl.value = '';
    });
  }
  document.querySelectorAll('[data-redo]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const qid = btn.dataset.redo;
      stopPracticeSession();
      app.practice = null;
      app.result = null;
      navigate(`#/practice?qid=${encodeURIComponent(qid)}&fresh=1&t=${Date.now()}`);
    });
  });
  document.querySelectorAll('[data-del]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const qid = btn.dataset.del;
      const ok = await confirmDialog('移出错题本？', '该题将从错题本中删除（历史记录不受影响）。', { okText: '删除', cancelText: '取消', danger: true });
      if (!ok) return;
      removeWrong(qid);
      toast('已从错题本删除', 'info');
      renderWrong();
    });
  });
}

// ---------------------------------------------------------------------------
// 统计
// ---------------------------------------------------------------------------
function renderStats() {
  const history = getHistory();
  const wrongbook = getWrongbook();
  const st = getStats(history, wrongbook);
  const practiceRecords = history.filter((r) => r.mode !== 'demo');
  const maxBucket = Math.max(1, ...st.buckets.map((b) => b.count));
  const knowledgeWithData = st.byKnowledge.filter((k) => k.count > 0).sort((a, b) => (b.avg ?? -1) - (a.avg ?? -1));
  const shownHistory = practiceRecords.slice(0, app.recentHistoryShown);

  let html = `
    <div class="practice-top">
      <div class="flex items-center gap-8 wrap">
        <h2 style="font-size:21px">统计</h2>
        <span class="chip outline">练习记录 ${st.totalAttempts} 次 · 演示 ${st.demoCount} 次（演示不计入平均分）</span>
      </div>
      <button type="button" class="btn btn-danger-soft btn-sm" id="clearHistoryBtn" ${history.length ? '' : 'disabled'}>${icon('trash')} 清空历史</button>
    </div>`;

  if (!history.length) {
    html += `<div class="card lg"><div class="empty">
      <div class="e-ico">${icon('chart')}</div>
      <h3>还没有练习数据</h3>
      <p>完成几道限时思路训练后，这里会显示做题数、平均分、分数分布、各知识点得分率，以及超时率 / 加时率。</p>
      <div class="mt-12"><a class="btn btn-primary" href="#/home">${icon('play')} 开始第一次练习</a></div>
    </div></div>`;
    setAppHtml(html);
    bindStatsPage();
    return;
  }

  html += `<div class="stats-grid">
    <div class="stat-card accent"><div class="s-label">${icon('target')} 做题数</div><div class="s-value">${st.totalAttempts}</div><div class="s-sub">有效判分 ${st.count} 次${st.autoSubmittedCount ? ` · 自动提交 ${st.autoSubmittedCount} 次` : ''}</div></div>
    <div class="stat-card"><div class="s-label">${icon('award')} 平均分</div><div class="s-value">${st.avgScore === null ? '—' : st.avgScore}</div><div class="s-sub">最高 ${st.bestScore === null ? '—' : st.bestScore} 分 · 覆盖 ${st.uniqueQuestions} 道题</div></div>
    <div class="stat-card"><div class="s-label">${icon('clock')} 超时率</div><div class="s-value">${st.timeoutRate}%</div><div class="s-sub">超时 ${st.timeoutCount} 次 · 平均用时 ${fmtDuration(st.avgElapsed)}</div></div>
    <div class="stat-card"><div class="s-label">${icon('plus')} 加时率</div><div class="s-value">${st.extendRate}%</div><div class="s-sub">使用加时 ${st.extendCount} 次 · 错题本 ${st.wrongCount} 道</div></div>
  </div>

  <div class="chart-grid">
    <div class="card">
      <div class="card-title"><span class="ico">${icon('chart')}</span>分数分布 <span class="chip outline">有效判分 ${st.count} 次</span></div>
      ${st.count ? `<div class="col-chart">
        ${st.buckets.map((b) => `<div class="col-item">
          <div class="col-value">${b.count} 次 · ${b.percent}%</div>
          <div class="col-bar ${b.cls}" style="height:${Math.max(3, Math.round((b.count / maxBucket) * 100))}%"></div>
          <div class="col-name">${esc(b.range)}<br>${esc(b.label)}</div>
        </div>`).join('')}
      </div>` : `<div class="empty" style="padding:28px 8px"><p>暂无有效判分数据（未作答不计入分数分布）。</p></div>`}
    </div>

    <div class="card">
      <div class="card-title"><span class="ico">${icon('brain')}</span>各知识点得分率（平均分）</div>
      ${knowledgeWithData.length ? `<div class="hbar-list">
        ${knowledgeWithData.map((k) => `<div class="hbar-row">
          <span class="hb-label" title="${escAttr(k.tag)}">${esc(k.tag)}</span>
          <div class="hbar-track"><div class="hbar-fill ${k.avg < 60 ? 'warn' : ''}" style="width:${Math.max(2, Math.round(k.avg || 0))}%"></div></div>
          <span class="hb-val">${k.avg} 分 · ${k.count} 次</span>
        </div>`).join('')}
      </div>` : `<div class="empty" style="padding:28px 8px"><p>暂无知识点数据。</p></div>`}
    </div>

    <div class="card">
      <div class="card-title"><span class="ico">${icon('clock')}</span>超时 / 加时 / 自动提交</div>
      <div class="rate-cards">
        <div class="rate-card"><div class="rc-num">${st.timeoutRate}%</div><div class="rc-label">超时率（${st.timeoutCount} / ${st.totalAttempts} 次）</div></div>
        <div class="rate-card"><div class="rc-num">${st.overtimeRate}%</div><div class="rc-label">超时提交率（${st.overtimeCount} / ${st.totalAttempts} 次）</div></div>
        <div class="rate-card"><div class="rc-num">${st.extendRate}%</div><div class="rc-label">加时率（${st.extendCount} / ${st.totalAttempts} 次）</div></div>
        <div class="rate-card"><div class="rc-num">${st.autoSubmitRate}%</div><div class="rc-label">自动提交率（${st.autoSubmittedCount} / ${st.totalAttempts} 次）</div></div>
      </div>
      <p class="small muted mt-12">累计作答用时 ${fmtDuration(st.totalSeconds)}，平均每题 ${fmtDuration(st.avgElapsed)}。演示模式记录 ${st.demoCount} 次单独保存，不计入练习统计。</p>
    </div>

    <div class="card">
      <div class="card-title"><span class="ico">${icon('list')}</span>最近练习记录</div>
      ${shownHistory.length ? `<div class="table-wrap"><table class="data-table">
        <thead><tr><th>时间</th><th>题目</th><th>得分</th><th>用时</th><th>状态</th></tr></thead>
        <tbody>${shownHistory.map((r) => {
          const q = r.question || {};
          const status = [];
          if (r.timed_out) status.push('<span class="chip sm danger">超时</span>');
          if (r.extended_count > 0) status.push(`<span class="chip sm violet">加时×${r.extended_count}</span>`);
          if (r.auto_submitted) status.push('<span class="chip sm warn">自动提交</span>');
          return `<tr>
            <td class="muted" style="white-space:nowrap">${esc(fmtShortDate(r.timestamp))}</td>
            <td class="stem-cell" title="${escAttr(plainPreview(q.stem || '', 120))}">${q.type ? `<span class="chip sm primary">${esc(q.type)}</span> ` : ''}${esc(plainPreview(q.stem || '（题目快照未保存）', 42))}</td>
            <td class="score">${typeof r.score === 'number' ? r.score : '—'}</td>
            <td class="muted" style="white-space:nowrap">${fmtDuration(r.elapsed_seconds || 0)}</td>
            <td>${status.join(' ') || '<span class="chip sm success">按时</span>'}</td>
          </tr>`;
        }).join('')}</tbody>
      </table></div>
      ${practiceRecords.length > shownHistory.length ? `<div class="center mt-12"><button type="button" class="btn btn-ghost btn-sm" id="moreHistoryBtn">显示更多（还有 ${practiceRecords.length - shownHistory.length} 条）</button></div>` : ''}` : `<p class="small muted">暂无练习记录。</p>`}
    </div>
  </div>`;

  setAppHtml(html);
  bindStatsPage(practiceRecords.length);
}

function bindStatsPage() {
  const clearBtn = document.getElementById('clearHistoryBtn');
  if (clearBtn) clearBtn.addEventListener('click', async () => {
    const ok = await confirmDialog('清空全部历史？', '将删除所有练习记录与统计（错题本和设置不受影响），此操作不可撤销。', { okText: '清空历史', cancelText: '取消', danger: true });
    if (!ok) return;
    clearHistory();
    try { sessionStorage.removeItem('math_idea_trainer_v1_last_result'); } catch (e) { /* ignore */ }
    toast('历史记录已清空', 'success');
    renderStats();
  });
  const moreBtn = document.getElementById('moreHistoryBtn');
  if (moreBtn) moreBtn.addEventListener('click', () => {
    app.recentHistoryShown += 20;
    renderStats();
  });
}

// ---------------------------------------------------------------------------
// 设置
// ---------------------------------------------------------------------------
function renderSettings() {
  const s = app.settings;
  const cfg = app.config || {};
  const staticMode = !!cfg.static_mode;
  const allowedHosts = Array.isArray(cfg.allowed_ai_hosts) ? cfg.allowed_ai_hosts.join(', ') : '（后端未提供）';
  const rl = cfg.rate_limits || {};
  const webSpeechOk = isWebSpeechSupported();
  const secureOk = isSecureForMic();
  const typeLabels = QUESTION_TYPES;

  let html = `
    <div class="practice-top">
      <div class="flex items-center gap-8 wrap">
        <h2 style="font-size:21px">设置</h2>
        <span class="chip outline">设置保存在本机浏览器 localStorage</span>
      </div>
      <span class="small muted">${staticMode ? '静态版：API Key 只保存在本机浏览器，由浏览器直接发往 AI 服务' : 'API Key 不会写入代码仓库；只随请求发送给本机后端代理'}</span>
    </div>
    <form class="settings-grid" id="settingsForm" autocomplete="off">`;

  // AI 配置
  const effortOptions = [
    ['max', 'max（最高 · 推荐）'],
    ['high', 'high（深度）'],
    ['low', 'low（快速）'],
    ['none', 'none（关闭思考）'],
    ['', '不传（由服务商默认）'],
  ];
  const currentEffort = (s.reasoningEffort === undefined || s.reasoningEffort === null) ? 'max' : String(s.reasoningEffort);
  const defaultBaseUrl = (cfg.default_base_url) || 'https://ark.cn-beijing.volces.com/api/v3';
  const defaultModel = (cfg.default_model) || 'deepseek-v4-1-flash-261214';
  const defaultEffort = (cfg.default_reasoning_effort === undefined ? 'max' : cfg.default_reasoning_effort) || '(不传)';
  html += `<div class="card lg">
    <div class="card-title"><span class="ico">${icon('sparkles')}</span>AI 接口（火山方舟 / 豆包 · OpenAI 兼容 Chat Completions）</div>
    <p class="section-desc">${staticMode
      ? '当前是 GitHub Pages 公共静态版：AI 请求由浏览器直接发往下面填写的服务，API Key 只保存在本机浏览器 localStorage。默认已接入火山方舟（豆包）API：<code>https://ark.cn-beijing.volces.com/api/v3</code> + <code>deepseek-v4-1-flash-261214</code>（DeepSeek V4.1 Flash 最新推荐版本），并默认使用最高思考强度 <code>reasoning_effort=max</code>。请填写你自己的火山方舟 API Key，否则仅能使用本地纠错与题库功能。'
      : '默认使用火山方舟（豆包）API：<code>https://ark.cn-beijing.volces.com/api/v3</code>，模型 <code>deepseek-v4-1-flash-261214</code>（DeepSeek V4.1 Flash 最新推荐版本），默认最高思考强度 <code>reasoning_effort=max</code>。留空的项目会使用后端 <code>.env</code> 中的配置；后端只允许转发到白名单域名（防 SSRF）。'}</p>
    <div class="form-grid">
      <div class="field"><label for="setBaseUrl">API Base URL</label><input class="input" id="setBaseUrl" type="url" placeholder="${staticMode ? `默认：${escAttr(defaultBaseUrl)}` : `留空使用后端默认：${escAttr(defaultBaseUrl)}`}" value="${escAttr(s.baseUrl)}" /><span class="hint">火山方舟填 https://ark.cn-beijing.volces.com/api/v3；只填到版本路径（/v1、/v2、/v3 或根路径），不要带 /chat/completions</span></div>
      <div class="field"><label for="setModel">模型名</label><input class="input" id="setModel" type="text" placeholder="${staticMode ? `默认：${escAttr(defaultModel)}` : `留空使用后端默认：${escAttr(defaultModel)}`}" value="${escAttr(s.model)}" /><span class="hint">默认 DeepSeek V4.1 Flash 最新推荐版本；也可填你在火山方舟创建的接入点 ID（<code>ep-…</code>）</span></div>
      <div class="field"><label for="setReasoningEffort">推理强度（reasoning_effort）</label>
        <select class="select" id="setReasoningEffort">
          ${effortOptions.map(([val, label]) => `<option value="${val}" ${currentEffort === val ? 'selected' : ''}>${label}</option>`).join('')}
        </select>
        <span class="hint">DeepSeek V4.1 Flash 在火山方舟支持 none / low / high / max，<strong>max 为最高</strong>；思考更充分，但响应更慢、token 消耗更高。</span>
      </div>
      <div class="field" style="grid-column:1/-1"><label for="setApiKey">API Key</label>
        <div class="flex gap-8">
          <input class="input" id="setApiKey" type="password" placeholder="${staticMode ? '填写你的火山方舟 API Key（仅保存在本机浏览器）' : '留空使用后端 .env 中的 AI_API_KEY；填写后仅保存在本机浏览器'}" value="${escAttr(s.apiKey)}" autocomplete="new-password" />
          <button type="button" class="btn btn-ghost" id="toggleApiKeyBtn" title="显示/隐藏 API Key">${icon('eye')}</button>
        </div>
        <span class="hint">${staticMode ? '安全提示：静态版没有后端代理，API Key 保存在当前浏览器 localStorage，并由浏览器直接发送给上方 AI 服务；请勿在公共电脑上保存。' : '安全提示：API Key 只保存在当前浏览器 localStorage，并通过同源后端代理转发；请勿在公共电脑上保存。生产部署建议只在后端 .env 配置。'}</span>
      </div>
    </div>
    <div class="flex gap-8 wrap mt-12">
      <button type="button" class="btn btn-soft btn-sm" id="testAiBtn">${icon('zap')} 测试 AI 连接</button>
    </div>
    <div id="aiTestResult" class="mt-8"></div>
    <div class="kv-list">
      <div class="kv"><span class="k">运行模式：</span><span>${staticMode ? 'GitHub Pages 静态版（浏览器直连 AI，无后端代理）' : '本地 FastAPI 后端代理'}</span></div>
      <div class="kv"><span class="k">${staticMode ? '是否已填写本机 API Key：' : '后端 .env 是否已配置 AI：'}</span><span>${staticMode ? (s.apiKey ? '是' : '否（请在设置页填写火山方舟 API Key 后测试连接）') : (cfg.env_ai_configured ? '是' : '否（可在上方填写本机 Key，或配置 .env 后重启后端）')}</span></div>
      <div class="kv"><span class="k">默认 Base URL / 模型 / 推理强度：</span><span><code>${esc(safeText(defaultBaseUrl))}</code> / <code>${esc(safeText(defaultModel))}</code> / <code>${esc(safeText(defaultEffort))}</code></span></div>
      <div class="kv"><span class="k">允许的 AI 域名白名单：</span><span>${staticMode ? '由 AI 服务自身 CORS 策略决定（火山方舟 ark.cn-beijing.volces.com 支持浏览器直连）' : esc(allowedHosts)}</span></div>
      <div class="kv"><span class="k">限流（次/分钟）：</span><span>${staticMode ? '静态版无后端限流，受 AI 服务商自身限额约束' : `判分 ${esc(safeText(rl.judge_per_min))} · 纠错 ${esc(safeText(rl.correct_per_min))} · 演示 ${esc(safeText(rl.demo_per_min ?? 10))} · 通用对话 ${esc(safeText(rl.chat_per_min))}`}</span></div>
    </div>
  </div>`;

  // 计时
  html += `<div class="card lg">
    <div class="card-title"><span class="ico">${icon('clock')}</span>计时规则</div>
    <p class="section-desc">自适应模式：若题目自带 <code>time_limit</code> 则直接使用；否则按“题型基础时长 × 难度星级系数”计算（单选 60 秒、多选/填空 75 秒、解答 120 秒；3/4/5 星系数 0.8 / 1.0 / 1.3）。固定时长模式：所有题都用同一个时长。</p>
    <div class="form-grid">
      <div class="field"><label for="setTimerMode">计时模式</label>
        <select class="select" id="setTimerMode">
          <option value="adaptive" ${s.timerMode === 'adaptive' ? 'selected' : ''}>自适应（按题给时 / 按规则推算）</option>
          <option value="fixed" ${s.timerMode === 'fixed' ? 'selected' : ''}>固定时长</option>
        </select>
      </div>
      <div class="field"><label for="setFixedDuration">固定时长（秒）</label><input class="input" id="setFixedDuration" type="number" min="10" max="1800" step="5" value="${s.fixedDuration}" /></div>
    </div>
    <div class="field-label mt-16">自适应基础时长（秒 / 每题）</div>
    <div class="form-grid cols-4 mt-8">
      ${typeLabels.map((t) => `<div class="field"><label for="base_${escAttr(t)}">${esc(t)}</label><input class="input" id="base_${escAttr(t)}" data-base-type="${escAttr(t)}" type="number" min="10" max="1200" step="5" value="${s.baseDurations[t]}" /></div>`).join('')}
    </div>
    <div class="field-label mt-16">难度星级系数</div>
    <div class="form-grid cols-3 mt-8">
      ${['3', '4', '5'].map((k) => `<div class="field"><label for="mult_${k}">${k} 星（${'★'.repeat(Number(k))}）</label><input class="input" id="mult_${k}" data-mult-star="${k}" type="number" min="0.2" max="3" step="0.05" value="${s.difficultyMultipliers[k]}" /></div>`).join('')}
    </div>
    <div class="form-grid mt-16">
      <div class="field"><label for="setExtraCount">每题加时次数上限（0–10）</label><input class="input" id="setExtraCount" type="number" min="0" max="10" step="1" value="${s.extraTimeCount}" /></div>
      <div class="field"><label for="setExtraSeconds">每次加时秒数</label><input class="input" id="setExtraSeconds" type="number" min="5" max="300" step="5" value="${s.extraTimeSeconds}" /></div>
    </div>
    <label class="check-row mt-8">
      <input type="checkbox" id="setAutoSubmit" ${s.timeUpAutoSubmit ? 'checked' : ''} />
      <span class="cr-text"><strong>时间到自动提交</strong><small>开启：倒计时归零立即停止语音并自动提交当前文本（文本框为空则提示“时间到，未作答”）；关闭：时间到仅提示，不强制提交，可继续修改后手动提交。</small></span>
    </label>
    <div class="callout info mt-8"><span class="c-ico">${icon('info')}</span><div>示例：自适应模式下，单选 3 星 = 60 × 0.8 = 48 秒；解答 5 星 = 120 × 1.3 = 156 秒；题库中带建议时长（time_limit）的题优先使用题库建议值。固定时长模式与加时次数不影响“开始前手动调整本题时长”。</div></div>
  </div>`;

  // 语音
  html += `<div class="card lg">
    <div class="card-title"><span class="ico">${icon('mic')}</span>语音作答</div>
    <div class="form-grid">
      <div class="field"><label for="setAsrLang">ASR 识别语言</label>
        <select class="select" id="setAsrLang">
          <option value="zh-CN" ${s.asrLang === 'zh-CN' ? 'selected' : ''}>普通话（zh-CN）</option>
          <option value="zh-TW" ${s.asrLang === 'zh-TW' ? 'selected' : ''}>国语（zh-TW）</option>
          <option value="yue-Hant-HK" ${s.asrLang === 'yue-Hant-HK' ? 'selected' : ''}>粤语（yue-Hant-HK）</option>
          <option value="en-US" ${s.asrLang === 'en-US' ? 'selected' : ''}>English（en-US）</option>
        </select>
      </div>
      <div class="field"><label>浏览器能力检测</label>
        <div class="small" style="line-height:1.8">
          <div>Web Speech API：${webSpeechOk ? '<span class="chip success">支持</span>' : '<span class="chip danger">不支持</span>'} ${secureOk ? '<span class="chip success">安全上下文（可录音）</span>' : '<span class="chip warn">非 https/localhost，麦克风不可用</span>'}</div>
          <div class="mt-4">MediaRecorder 录音上传：${isRecorderSupported() ? '<span class="chip success">支持</span>' : '<span class="chip danger">不支持</span>'} · 后端 ASR：${cfg.asr_configured ? '<span class="chip success">已配置</span>' : '<span class="chip outline">未配置</span>'}</div>
        </div>
      </div>
    </div>
    <label class="check-row">
      <input type="checkbox" id="setHoldToTalk" ${s.holdToTalk ? 'checked' : ''} />
      <span class="cr-text"><strong>按住说话模式</strong><small>开启：按住麦克风按钮说话，松开结束；关闭：点击开始说话，再点一次结束。两种模式在所有浏览器均可用。</small></span>
    </label>
    <label class="check-row">
      <input type="checkbox" id="setUseBackendAsr" ${s.useBackendAsr && !staticMode ? 'checked' : ''} ${staticMode ? 'disabled' : ''} />
      <span class="cr-text"><strong>使用后端 ASR 录音上传识别（可选）</strong><small>${staticMode ? 'GitHub Pages 静态版没有后端，录音上传已停用；请使用 Chrome / Edge 浏览器自带语音识别，或在本地完整版使用该功能。' : '开启后录音为 webm 并上传到后端 <code>/api/asr</code>（由 .env 的 ASR_BASE_URL / ASR_API_KEY / ASR_MODEL 配置，如 Whisper）。适合 Firefox / Safari 等不支持 Web Speech API 的浏览器；需要后端已配置 ASR。'}</small></span>
    </label>
    <div class="callout info mt-8"><span class="c-ico">${icon('info')}</span><div>Chrome / Edge 推荐使用浏览器自带 Web Speech API（<code>continuous=true, interimResults=true, lang=zh-CN</code>，支持长时段连续识别与静音后自动重启）。麦克风必须在 <code>https</code> 或 <code>localhost / 127.0.0.1</code> 下才可用；权限被拒、无麦克风时页面会给出中文指引与重试按钮。</div></div>
  </div>`;

  // 纠错 & 模式
  html += `<div class="card lg">
    <div class="card-title"><span class="ico">${icon('edit')}</span>识别纠错与练习模式</div>
    <label class="check-row">
      <input type="checkbox" id="setLlmCorrect" ${s.llmCorrect ? 'checked' : ''} />
      <span class="cr-text"><strong>开启 LLM 纠错（默认开启）</strong><small>提交前调用 ${staticMode ? 'AI 服务（浏览器直连）' : '<code>/api/correct</code>'}，只纠正识别错别字、符号与公式读法，不改变原意、不补充思路、不评价对错；弹窗让你确认“采用 LLM 纠正 / 仅用本地纠错 / 保留识别原文”。LLM 纠错失败不影响提交。</small></span>
    </label>
    <label class="check-row">
      <input type="checkbox" id="setRemoveFillers" ${s.removeFillers ? 'checked' : ''} />
      <span class="cr-text"><strong>去除语气词</strong><small>本地纠错时去掉“呃、嗯、啊、那个、就是这个、然后呢”等口语词（只影响识别文本的整洁度，不改变数学含义）。</small></span>
    </label>
    <label class="check-row">
      <input type="checkbox" id="setDemoMode" ${s.demoMode ? 'checked' : ''} />
      <span class="cr-text"><strong>演示模式（默认进入演示模式）</strong><small>开启后新打开的题目默认选中“演示模式”：AI 在限时内示范思路，你可自评或让 AI 互评；做题页顶部仍可随时切回“练习模式”。</small></span>
    </label>
    <label class="check-row">
      <input type="checkbox" id="setDarkMode" ${s.darkMode ? 'checked' : ''} />
      <span class="cr-text"><strong>深色模式</strong><small>切换整站深色主题（也可点击右上角图标快速切换）。</small></span>
    </label>
    <div class="callout info mt-8"><span class="c-ico">${icon('settings')}</span><div>本地规则纠错完全离线可用（词表 <code>data/math_lexicon.json</code>）：同音错字、语境判断（“求倒数→求导数”，“x的倒数”保持不变）、口语符号（德尔塔→Δ、大于等于→≥、属于→∈）以及公式读法（x的平方→x²、x分之一→1/x、f括号x→f(x)）。</div></div>
  </div>`;

  // 操作
  html += `<div class="card lg">
    <div class="settings-actions">
      <button type="submit" class="btn btn-primary btn-lg" id="saveSettingsBtn">${icon('save')} 保存设置</button>
      <button type="button" class="btn btn-ghost" id="resetSettingsBtn">${icon('refresh')} 恢复默认</button>
      <span class="grow"></span>
      <span class="small muted">保存后立即生效；计时相关设置影响下一道新题。</span>
    </div>
  </div>
  </form>`;

  setAppHtml(html);
  bindSettingsForm();
}

function readNumberInput(id, fallback) {
  const el = document.getElementById(id);
  if (!el) return fallback;
  const n = Number(el.value);
  return Number.isFinite(n) ? n : fallback;
}

function bindSettingsForm() {
  const form = document.getElementById('settingsForm');
  if (!form) return;

  const toggleKeyBtn = document.getElementById('toggleApiKeyBtn');
  const keyInput = document.getElementById('setApiKey');
  if (toggleKeyBtn && keyInput) {
    toggleKeyBtn.addEventListener('click', () => {
      const isPwd = keyInput.type === 'password';
      keyInput.type = isPwd ? 'text' : 'password';
      toggleKeyBtn.innerHTML = icon(isPwd ? 'eyeOff' : 'eye');
    });
  }

  const testBtn = document.getElementById('testAiBtn');
  if (testBtn) testBtn.addEventListener('click', async () => {
    const box = document.getElementById('aiTestResult');
    const baseUrl = (document.getElementById('setBaseUrl') || {}).value || '';
    const apiKey = (document.getElementById('setApiKey') || {}).value || '';
    const model = (document.getElementById('setModel') || {}).value || '';
    const reasoningEffort = (document.getElementById('setReasoningEffort') || {}).value ?? 'max';
    const creds = {};
    if (baseUrl.trim()) creds.base_url = baseUrl.trim();
    if (apiKey.trim()) creds.api_key = apiKey.trim();
    if (model.trim()) creds.model = model.trim();
    creds.reasoning_effort = reasoningEffort;
    const orig = testBtn.innerHTML;
    testBtn.disabled = true;
    testBtn.innerHTML = `<span class="spinner sm"></span> 测试中…（最高推理会稍慢）`;
    if (box) box.innerHTML = '';
    try {
      const res = await chatCompletion({ messages: [{ role: 'user', content: '这是连通性测试，请只回复：OK' }], temperature: 0, maxTokens: 4096, creds });
      const reply = (res && res.content ? String(res.content) : '').trim().slice(0, 80);
      const effortLabel = reasoningEffort ? reasoningEffort : '不传';
      if (box) box.innerHTML = `<div class="callout success"><span class="c-ico">${icon('check')}</span><div><strong>连接成功</strong>（模型：${esc(safeText(res && res.model))} · 推理强度：${esc(safeText(effortLabel))}）：${esc(reply || '（空回复）')}</div></div>`;
    } catch (err) {
      if (box) box.innerHTML = `<div class="callout danger"><span class="c-ico">${icon('alert')}</span><div><strong>连接失败：</strong>${esc(err && err.message ? err.message : '未知错误')}</div></div>`;
    } finally {
      testBtn.disabled = false;
      testBtn.innerHTML = orig;
    }
  });

  form.addEventListener('submit', (e) => {
    e.preventDefault();
    const baseDurations = {};
    document.querySelectorAll('[data-base-type]').forEach((el) => {
      baseDurations[el.dataset.baseType] = Number(el.value);
    });
    const difficultyMultipliers = {};
    document.querySelectorAll('[data-mult-star]').forEach((el) => {
      difficultyMultipliers[el.dataset.multStar] = Number(el.value);
    });
    const patch = {
      baseUrl: (document.getElementById('setBaseUrl') || {}).value || '',
      apiKey: (document.getElementById('setApiKey') || {}).value || '',
      model: (document.getElementById('setModel') || {}).value || '',
      reasoningEffort: (document.getElementById('setReasoningEffort') || {}).value ?? 'max',
      timerMode: (document.getElementById('setTimerMode') || {}).value || 'adaptive',
      fixedDuration: readNumberInput('setFixedDuration', 120),
      baseDurations,
      difficultyMultipliers,
      extraTimeCount: readNumberInput('setExtraCount', 2),
      extraTimeSeconds: readNumberInput('setExtraSeconds', 30),
      timeUpAutoSubmit: !!(document.getElementById('setAutoSubmit') || {}).checked,
      asrLang: (document.getElementById('setAsrLang') || {}).value || 'zh-CN',
      holdToTalk: !!(document.getElementById('setHoldToTalk') || {}).checked,
      useBackendAsr: !!(document.getElementById('setUseBackendAsr') || {}).checked,
      llmCorrect: !!(document.getElementById('setLlmCorrect') || {}).checked,
      removeFillers: !!(document.getElementById('setRemoveFillers') || {}).checked,
      demoMode: !!(document.getElementById('setDemoMode') || {}).checked,
      darkMode: !!(document.getElementById('setDarkMode') || {}).checked,
    };
    app.settings = saveSettings(patch);
    if (app.speech) app.speech.setLang(app.settings.asrLang);
    applyTheme();
    toast('设置已保存，下一道新题起生效', 'success');
    renderSettings();
  });

  const resetBtn = document.getElementById('resetSettingsBtn');
  if (resetBtn) resetBtn.addEventListener('click', async () => {
    const ok = await confirmDialog('恢复默认设置？', '将重置 API 配置、计时规则、语音与纠错开关等全部设置（历史记录、错题本不受影响）。', { okText: '恢复默认', cancelText: '取消', danger: true });
    if (!ok) return;
    app.settings = resetSettings();
    applyTheme();
    toast('已恢复默认设置', 'success');
    renderSettings();
  });
}

// ---------------------------------------------------------------------------
// 启动
// ---------------------------------------------------------------------------
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', init);
} else {
  init();
}

// 暴露到 window 便于调试（不暴露设置/密钥）
window.__mathTrainer = { renderRoute, navigate };