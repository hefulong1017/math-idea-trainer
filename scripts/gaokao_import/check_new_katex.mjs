import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const katexPath = String.raw`C:\Users\Administrator\Doubao\chats\2026-12-19\new-chat-1\math-idea-trainer\frontend\vendor\katex\katex.min.js`;
const katex = require(katexPath);

const data = JSON.parse(fs.readFileSync(String.raw`D:\math-idea-trainer-test\gaokao_selected_questions.json`, 'utf8'));
const qs = data.questions;
const MATH_RE = /\$\$[\s\S]+?\$\$|\\\[[\s\S]+?\\\]|\\\([\s\S]+?\\\)|\$[^$\n]+?\$/g;

function checkField(qid, field, text, errors, envs) {
  if (typeof text !== 'string' || !text) return;
  let m;
  MATH_RE.lastIndex = 0;
  while ((m = MATH_RE.exec(text)) !== null) {
    let seg = m[0];
    let display = false;
    if (seg.startsWith('$$')) { seg = seg.slice(2, -2); display = true; }
    else if (seg.startsWith('\\[')) { seg = seg.slice(2, -2); display = true; }
    else if (seg.startsWith('\\(')) { seg = seg.slice(2, -2); }
    else if (seg.startsWith('$')) { seg = seg.slice(1, -1); }
    const tex = seg.trim();
    if (!tex) { errors.push({ qid, field, tex, error: 'empty math segment' }); continue; }
    for (const em of tex.matchAll(/\\begin\{([^}]+)\}/g)) envs[em[1]] = (envs[em[1]] || 0) + 1;
    try {
      katex.renderToString(tex, { displayMode: display, throwOnError: true, strict: 'ignore', output: 'html' });
    } catch (e) {
      errors.push({ qid, field, tex: tex.slice(0, 220), error: String(e && e.message || e) });
    }
  }
  // 未成对定界符检测
  const stripped = text.replace(MATH_RE, '');
  // 成对定界符只统计数学片段之外，避免把 cases 里换行的 \\[2mm] 误判为 \[ 定界符
  const pairs = [
    ['\\(', '\\)', (s) => (s.match(/\\\(/g) || []).length, (s) => (s.match(/\\\)/g) || []).length],
    ['\\[', '\\]', (s) => (s.match(/\\\[/g) || []).length, (s) => (s.match(/\\\]/g) || []).length],
  ];
  for (const [open, close, cf, cl] of pairs) {
    if (cf(stripped) !== cl(stripped)) errors.push({ qid, field, tex: '', error: `unbalanced ${open}${close}: ${cf(stripped)} vs ${cl(stripped)}` });
  }
  const dd = (stripped.match(/\$\$/g) || []).length;
  if (dd % 2 !== 0) errors.push({ qid, field, tex: '', error: `unbalanced $$ count ${dd}` });
}

const errors = [];
const envs = {};
const artifactHits = [];
for (const q of qs) {
  checkField(q.id, 'stem', q.stem, errors, envs);
  (q.options || []).forEach((o, i) => checkField(q.id, `options[${i}]`, o, errors, envs));
  checkField(q.id, 'answer', q.answer, errors, envs);
  for (const [i, m] of (q.methods || []).entries()) {
    checkField(q.id, `methods[${i}].idea`, m.idea, errors, envs);
    (m.steps || []).forEach((s, j) => checkField(q.id, `methods[${i}].steps[${j}]`, s, errors, envs));
    (m.pitfalls || []).forEach((s, j) => checkField(q.id, `methods[${i}].pitfalls[${j}]`, s, errors, envs));
    checkField(q.id, `methods[${i}].condition`, m.condition, errors, envs);
  }
  const all = [q.stem, ...(q.options || []), q.answer, ...(q.methods || []).flatMap((m) => [...(m.steps || []), ...(m.pitfalls || [])])].join('\n');
  for (const [name, re] of [
    ['bold**', /\*\*/], ['image', /!\[/], ['md-link', /\]\(/], ['blockquote', /^\s*>\s/m],
    ['md-table', /^\s*\|.*\|\s*$/m], ['markdown-heading', /^\s*#{1,4}\s/m],
  ]) {
    if (re.test(all)) artifactHits.push({ id: q.id, name });
  }
}
console.log('questions', qs.length);
console.log('katex errors', errors.length);
const byType = {};
for (const e of errors) {
  const key = e.error.slice(0, 90);
  byType[key] = (byType[key] || 0) + 1;
}
console.log('error groups', Object.entries(byType).sort((a, b) => b[1] - a[1]).slice(0, 25));
console.log('sample errors', errors.slice(0, 15));
console.log('envs', envs);
console.log('artifact hits', artifactHits.length, artifactHits.slice(0, 20));
fs.writeFileSync(String.raw`D:\math-idea-trainer-test\katex_new_errors.json`, JSON.stringify({ errors, envs, artifactHits }, null, 1), 'utf8');