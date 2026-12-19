// ai.js —— 后端 API 封装（同源 /api），统一超时、中文错误与可重试标记
// 注意：前端只与自己的后端通信；API Key 由后端 .env 或设置页在请求中传给后端代理，不会直接发给第三方。
// 当页面以纯静态方式托管（GitHub Pages，window.__MATH_STATIC_MODE__=true）时，自动切换到 static_backend.js：
// 题库读取站点 data/ 下的静态 JSON，AI 请求由浏览器直接发往用户在设置页填写的服务（需服务支持 CORS）。

import * as staticBackend from './static_backend.js';

export const isStaticMode = staticBackend.isStaticMode;
export { StaticApiError } from './static_backend.js';

export class ApiError extends Error {
  constructor(message, status = 0, retryable = true, code = '') {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.retryable = !!retryable;
    this.code = code;
  }
}

function friendlyNetworkMessage() {
  return '无法连接后端服务。请确认已通过 start.bat 或 uvicorn backend.app:app --port 8000 启动后端，并通过 http://127.0.0.1:8000 打开本页面。';
}

export async function apiRequest(path, { method = 'GET', body, formData, timeout = 20000 } = {}) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeout);
  let resp;
  try {
    const opts = { method, signal: ctrl.signal, headers: {} };
    if (formData) {
      opts.body = formData;
    } else if (body !== undefined) {
      opts.headers['Content-Type'] = 'application/json';
      opts.body = JSON.stringify(body);
    }
    resp = await fetch(path, opts);
  } catch (err) {
    clearTimeout(timer);
    if (err && err.name === 'AbortError') {
      throw new ApiError('请求超时：AI 服务响应较慢，请稍后点击重试。', 0, true, 'timeout');
    }
    throw new ApiError(friendlyNetworkMessage(), 0, true, 'network');
  }
  clearTimeout(timer);
  const raw = await resp.text().catch(() => '');
  let data = null;
  if (raw) {
    try { data = JSON.parse(raw); } catch (e) { data = null; }
  }
  if (!resp.ok) {
    let msg = '';
    const detail = data ? data.detail : null;
    if (typeof detail === 'string' && detail.trim()) msg = detail.trim();
    else if (Array.isArray(detail)) msg = detail.map((d) => (d && (d.msg || d.message)) || JSON.stringify(d)).join('；');
    else if (detail && typeof detail === 'object') msg = JSON.stringify(detail);
    if (!msg) msg = raw && !raw.startsWith('<') ? raw.slice(0, 200) : `请求失败（HTTP ${resp.status}）。`;
    const retryable = data && typeof data.retryable === 'boolean' ? data.retryable : (resp.status >= 500 || resp.status === 429 || resp.status === 408);
    throw new ApiError(msg, resp.status, retryable, data && data.error_code ? data.error_code : '');
  }
  if (raw && data === null) {
    throw new ApiError('后端返回了非 JSON 内容，请检查后端是否正常运行。', resp.status, true, 'parse');
  }
  return data;
}

// ---------------------------------------------------------------------------
// 凭据：设置页留空则不带该字段，由后端 .env 提供
// ---------------------------------------------------------------------------
export function credsFromSettings(settings) {
  const s = settings || {};
  const creds = {};
  if (s.baseUrl && String(s.baseUrl).trim()) creds.base_url = String(s.baseUrl).trim();
  if (s.apiKey && String(s.apiKey).trim()) creds.api_key = String(s.apiKey).trim();
  if (s.model && String(s.model).trim()) creds.model = String(s.model).trim();
  if (s.reasoningEffort !== undefined && s.reasoningEffort !== null && String(s.reasoningEffort).trim()) {
    creds.reasoning_effort = String(s.reasoningEffort).trim().toLowerCase();
  }
  return creds;
}

function buildQuery(params) {
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(params || {})) {
    if (v === undefined || v === null || v === '' || v === false) continue;
    sp.set(k, String(v));
  }
  const q = sp.toString();
  return q ? `?${q}` : '';
}

// ---------------------------------------------------------------------------
// 基础 / 配置
// ---------------------------------------------------------------------------
export const getHealth = () => staticBackend.isStaticMode() ? staticBackend.staticHealth() : apiRequest('/api/health', { timeout: 8000 });
export const getConfig = () => staticBackend.isStaticMode() ? staticBackend.staticConfig() : apiRequest('/api/config', { timeout: 8000 });
export const getLexicon = () => staticBackend.isStaticMode() ? staticBackend.staticGetLexicon() : apiRequest('/api/lexicon', { timeout: 10000 });

// ---------------------------------------------------------------------------
// 题库
// ---------------------------------------------------------------------------
export const getBankIndex = () => staticBackend.isStaticMode() ? staticBackend.staticGetBankIndex() : apiRequest('/api/questions/index', { timeout: 10000 });

export function listQuestions(params) {
  if (staticBackend.isStaticMode()) return staticBackend.staticListQuestions(params);
  return apiRequest('/api/questions' + buildQuery(params), { timeout: 15000 });
}

export function randomQuestion(payload) {
  if (staticBackend.isStaticMode()) return staticBackend.staticRandomQuestion(payload);
  return apiRequest('/api/questions/random', { method: 'POST', body: payload, timeout: 15000 });
}

export function getQuestion(qid) {
  if (staticBackend.isStaticMode()) return staticBackend.staticGetQuestion(qid);
  return apiRequest(`/api/questions/${encodeURIComponent(qid)}`, { timeout: 12000 });
}

export function getSolution(qid) {
  if (staticBackend.isStaticMode()) return staticBackend.staticGetSolution(qid);
  return apiRequest(`/api/questions/${encodeURIComponent(qid)}/solution`, { timeout: 12000 });
}

export function uploadQuestions(file, { dryRun = false, replaceExisting = false } = {}) {
  if (staticBackend.isStaticMode()) return staticBackend.staticUploadQuestions(file, { dryRun, replaceExisting });
  const fd = new FormData();
  fd.append('file', file);
  fd.append('dry_run', dryRun ? 'true' : 'false');
  fd.append('replace_existing', replaceExisting ? 'true' : 'false');
  return apiRequest('/api/questions/import', { method: 'POST', formData: fd, timeout: 90000 });
}

// ---------------------------------------------------------------------------
// AI 能力（全部经后端代理；静态版由浏览器直连用户配置的 AI 服务）
// ---------------------------------------------------------------------------
export function judgeAnswer({ questionId, text, elapsedSeconds, timeLimit, creds }) {
  if (staticBackend.isStaticMode()) {
    return staticBackend.staticJudge({ questionId, text, elapsedSeconds, timeLimit, creds });
  }
  return apiRequest('/api/judge', {
    method: 'POST',
    timeout: 380000, // 后端单次 180s 超时 × 最多 2 次调用（修复 JSON 重试）+ 余量
    body: {
      ...(creds || {}),
      question_id: questionId,
      text,
      elapsed_seconds: Math.max(0, Math.round(Number(elapsedSeconds) || 0)),
      time_limit: timeLimit ? Math.max(10, Math.round(Number(timeLimit))) : null,
    },
  });
}

export function correctText({ text, creds }) {
  if (staticBackend.isStaticMode()) return staticBackend.staticCorrect({ text, creds });
  return apiRequest('/api/correct', {
    method: 'POST',
    timeout: 380000,
    body: { ...(creds || {}), text },
  });
}

export function chatCompletion({ messages, temperature = 0.2, maxTokens = 512, creds }) {
  if (staticBackend.isStaticMode()) {
    return staticBackend.staticChat({ messages, temperature, maxTokens, creds });
  }
  return apiRequest('/api/chat', {
    method: 'POST',
    timeout: 190000,
    body: { ...(creds || {}), messages, temperature, max_tokens: maxTokens },
  });
}

export function demoSolution({ questionId, timeLimit, creds }) {
  if (staticBackend.isStaticMode()) return staticBackend.staticDemo({ questionId, timeLimit, creds });
  return apiRequest('/api/demo', {
    method: 'POST',
    timeout: 190000,
    body: { ...(creds || {}), question_id: questionId, time_limit: Math.max(20, Math.round(Number(timeLimit) || 120)) },
  });
}

export function supplementMethods({ questionId, creds }) {
  if (staticBackend.isStaticMode()) return staticBackend.staticSupplementMethods({ questionId, creds });
  return apiRequest('/api/methods', {
    method: 'POST',
    timeout: 380000,
    body: { ...(creds || {}), question_id: questionId },
  });
}

export function transcribeAudio(blob, language = 'zh-CN') {
  if (staticBackend.isStaticMode()) return staticBackend.staticTranscribeAudio(blob, language);
  const fd = new FormData();
  const ext = (blob.type && blob.type.includes('mp4')) ? 'mp4' : (blob.type && blob.type.includes('ogg')) ? 'ogg' : 'webm';
  fd.append('audio', blob, `speech.${ext}`);
  fd.append('language', language || 'zh-CN');
  return apiRequest('/api/asr', { method: 'POST', formData: fd, timeout: 70000 });
}