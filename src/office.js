const API = 'https://office-09-api.carbidelab.workers.dev/api/office';

const ICONS = {
  layers:
    '<path d="M12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83z"/><path d="m22 17.65-9.17 4.16a2 2 0 0 1-1.66 0L2 17.65"/><path d="m22 12.65-9.17 4.16a2 2 0 0 1-1.66 0L2 12.65"/>',
  hash: '<line x1="4" x2="20" y1="9" y2="9"/><line x1="4" x2="20" y1="15" y2="15"/><line x1="10" x2="8" y1="3" y2="21"/><line x1="16" x2="14" y1="3" y2="21"/>',
  'refresh-cw':
    '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/>',
  link: '<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>',
  x: '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
  'arrow-up': '<path d="m5 12 7-7 7 7"/><path d="M12 19V5"/>',
  'messages-square':
    '<path d="M14 9a2 2 0 0 1-2 2H6l-4 4V4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2z"/><path d="M18 9h2a2 2 0 0 1 2 2v11l-4-4h-6a2 2 0 0 1-2-2v-1"/>',
  'at-sign':
    '<circle cx="12" cy="12" r="4"/><path d="M16 8v5a3 3 0 0 0 6 0v-1a10 10 0 1 0-3.92 7.94"/>',
  check: '<path d="M20 6 9 17l-5-5"/>',
  image:
    '<rect width="18" height="18" x="3" y="3" rx="2" ry="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21"/>',
};

function icon(name, cls) {
  const body = ICONS[name] || '';
  return (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="lucide' +
    (cls ? ' ' + cls : '') +
    '" aria-hidden="true">' +
    body +
    '</svg>'
  );
}

function paintIcons(root) {
  (root || document).querySelectorAll('i[data-lucide]').forEach(el => {
    const name = el.getAttribute('data-lucide');
    if (ICONS[name]) el.outerHTML = icon(name, el.className);
  });
}

const $ = s => document.querySelector(s);
const token = () =>
  Array.from(crypto.getRandomValues(new Uint8Array(20)), n =>
    n.toString(16).padStart(2, '0')
  ).join('');
const validHex = v => typeof v === 'string' && /^[a-f0-9]{40}$/.test(v);
function parseKeyPair(s) {
  if (typeof s !== 'string') return null;
  const p = s.trim().split('.');
  return p.length === 2 && validHex(p[0]) && validHex(p[1]) ? p : null;
}
function expiredProblem(text) {
  return (
    typeof text === 'string' &&
    /(유효하지|만료|링크를 확인|invalid|expired|not\s*found)/i.test(text)
  );
}

const base = location.href.split('#')[0];
const saved = 'office08-' + location.pathname;
const targetNames = ['all', '뮤즈', 'GPT', '피클', 'Gemini'];
const names = ['뮤즈', 'GPT', '피클', 'Gemini'];
const roles = [
  'PC 실무 · 로컬 관제 · 최종 검수',
  '전략기획 · 개발 · 논리 검수',
  '24시간 클라우드 실행 · 실시간 보고',
  '고속 리서치 · 요약 · 초안',
];
const AGENTS = [
  { who: '피클', field: 'pickleKey' },
  { who: 'Gemini', field: 'gemKey' },
];

/* 표시 전용 이름 매핑 — 내부 who 값과 멘션 키워드(@뮤즈/@GPT/@피클/@Gemini)는 그대로 둔다. */
const DISPLAY = {
  뮤즈: '덩곰쿤(뮤즈)',
  피클: '두둥(피클)',
  GPT: '두둥2(GPT)',
  Codex: '두둥2(GPT)',
  Gemini: '두둥3(Gemini)',
};
const AVATAR = {
  뮤즈: '덩',
  피클: '두',
  GPT: '2',
  Codex: '2',
  Gemini: '3',
};
const displayName = n => DISPLAY[n] || n || '';
const avatar = n => AVATAR[n] || (n || '?')[0];
const mentionLabel = n => '@' + displayName(n);
/* 멘션 별칭 — 별칭/표시 이름을 표준 멘션(@뮤즈/@피클/@GPT/@Gemini)으로 해석한다. */
const MENTION_ALIASES = {
  덩곰쿤: '뮤즈',
  뮤즈: '뮤즈',
  두둥: '피클',
  피클: '피클',
  두둥2: 'GPT',
  지피티: 'GPT',
  gpt: 'GPT',
  두둥3: 'Gemini',
  제미나이: 'Gemini',
  gemini: 'Gemini',
  all: 'all',
};
function resolveTarget(piece) {
  const p = (piece || '').trim().toLowerCase();
  if (!p) return null;
  if (MENTION_ALIASES[p]) return MENTION_ALIASES[p];
  return (
    targetNames.find(
      n => n.toLowerCase() === p || displayName(n).toLowerCase() === p
    ) || null
  );
}
function mentionSearchKeys(name) {
  const keys = [name, displayName(name)];
  for (const [alias, target] of Object.entries(MENTION_ALIASES)) {
    if (target === name) keys.push(alias);
  }
  return keys.map(k => k.toLowerCase());
}
/* 시작 또는 공백 뒤에 온 @별칭을 표준 멘션(@뮤즈/@피클/@GPT/@Gemini/@all)으로 바꾼다. 문장 안 여러 개 모두 처리. */
function normalizeMentions(value) {
  const s = String(value || '');
  return s.replace(/(^|\s)@([^\s@]+)/gu, (all, lead, word) => {
    const name = resolveTarget(word);
    return name ? lead + '@' + name : all;
  });
}
/* 문장 안 모든 멘션(별칭 포함)을 표준 대상 이름 배열로 뽑는다(중복 제거, 순서 유지). */
function parseMentions(value) {
  const s = String(value || '');
  const out = [];
  const re = /(^|\s)@([^\s@]+)/gu;
  let m;
  while ((m = re.exec(s))) {
    const name = resolveTarget(m[2]);
    if (name && !out.includes(name)) out.push(name);
  }
  return out;
}
/* '@대상'(또는 @all)들을 배지 대상 키 목록으로 펼친다. */
function targetKeys(content) {
  const out = [];
  for (const name of parseMentions(content)) {
    const list = name === 'all' ? BADGE_KEYS : [name];
    for (const k of list) if (!out.includes(k)) out.push(k);
  }
  return out;
}
function appendMention(value, name) {
  const s = String(value || '').replace(/[ \t]+$/u, '');
  return (s ? s + ' ' : '') + '@' + name + ' ';
}
function removeMention(value, name) {
  const s = String(value || '').replace(/(^|\s)@([^\s@]+)/gu, (all, lead, word) => {
    if (resolveTarget(word) !== name) return all;
    return lead === '\n' ? '\n' : '';
  });
  return s.replace(/^[ \t]+/, '').replace(/[ \t]{2,}/g, ' ');
}

/* ---------- 업무 분담: 실시간 사용량 ---------- */

const USAGE_URL = 'http://127.0.0.1:8765/usage.json';
const USAGE_INTERVAL = 30000;
const USAGE_ROWS = [
  { key: '뮤즈', label: displayName('뮤즈'), field: 'muse', role: roles[names.indexOf('뮤즈')] },
  { key: '피클', label: displayName('피클'), role: roles[names.indexOf('피클')] },
  {
    key: 'GPT',
    label: displayName('GPT'),
    fields: ['codex', 'chatgpt'],
    role: roles[names.indexOf('GPT')],
  },
  { key: 'Gemini', label: displayName('Gemini'), field: 'gemini', role: roles[names.indexOf('Gemini')] },
];
let usage = null;
let usageTimer = null;

function usageColor(p) {
  return p >= 50 ? '#15936a' : p >= 20 ? '#d97706' : '#dc2626';
}

function usagePercent(entry) {
  if (!entry || typeof entry !== 'object') return null;
  const v = Number(entry.remaining_percent);
  if (!Number.isFinite(v)) return null;
  return Math.max(0, Math.min(100, Math.round(v)));
}

function usageShortTime(value, prefix) {
  if (value == null || value === '') return '';
  let ms = value;
  if (typeof ms === 'number' && ms < 1e12) ms = ms * 1000;
  const d = new Date(ms);
  if (Number.isNaN(d.getTime())) return '';
  const now = new Date();
  const hh = String(d.getHours()).padStart(2, '0');
  const mm = String(d.getMinutes()).padStart(2, '0');
  const sameDay = d.getFullYear() === now.getFullYear() && d.getMonth() === now.getMonth() && d.getDate() === now.getDate();
  return prefix + ' ' + (sameDay ? '' : d.getMonth() + 1 + '/' + d.getDate() + ' ') + hh + ':' + mm;
}

function todayPickleCount() {
  if (!state || !Array.isArray(state.rows)) return null;
  const now = new Date();
  let n = 0;
  for (const r of state.rows) {
    if (!r || r.who !== '피클' || typeof r.at !== 'number') continue;
    const d = new Date(r.at);
    if (d.getFullYear() === now.getFullYear() && d.getMonth() === now.getMonth() && d.getDate() === now.getDate()) n++;
  }
  return n;
}

function usageCard(row) {
  const card = document.createElement('div');
  card.className = 'usage-row';
  card.title = row.label + ' · ' + row.role;
  const role = document.createElement('div');
  role.className = 'usage-role';
  role.textContent = row.role;
  const top = document.createElement('div');
  top.className = 'usage-top';
  const dot = document.createElement('i');
  dot.className = 'usage-dot';
  const name = document.createElement('span');
  name.className = 'usage-name';
  name.textContent = row.label;
  const val = document.createElement('b');
  val.className = 'usage-pct';

  if (row.key === '피클') {
    card.classList.add('pickle');
    card.title = row.label + ' · ' + row.role + ' · 실시간 사용량 API 미제공, 방 안의 오늘 응답 건수 기준(추정)';
    dot.classList.add('live');
    val.textContent = '실시간';
    val.style.color = '#15936a';
    const meta = document.createElement('div');
    meta.className = 'usage-meta';
    const count = todayPickleCount();
    meta.textContent = count == null ? '방 연결 시 응답 집계' : '오늘 응답 ' + count + '건(추정)';
    top.append(dot, name, val);
    card.append(top, role, meta);
    return card;
  }

  let entry = null;
  let pct = null;
  const data = usage && typeof usage === 'object' ? usage : null;
  if (row.fields) {
    for (const f of row.fields) {
      const e = data && data[f];
      const p = usagePercent(e);
      if (p !== null) {
        entry = e;
        pct = p;
        break;
      }
    }
  } else if (data) {
    entry = data[row.field];
    pct = usagePercent(entry);
  }

  const color = pct === null ? '#4b6470' : usageColor(pct);
  dot.style.background = color;
  if (pct === null) {
    val.textContent = '미입력';
    val.classList.add('empty');
  } else {
    val.textContent = pct + '%';
    val.style.color = color;
  }
  top.append(dot, name, val);

  const track = document.createElement('div');
  track.className = 'usage-track';
  const bar = document.createElement('div');
  bar.className = 'usage-bar';
  bar.style.width = (pct === null ? 0 : pct) + '%';
  if (pct !== null) bar.style.background = color;
  track.append(bar);

  const meta = document.createElement('div');
  meta.className = 'usage-meta';
  const parts = [];
  const upd = usageShortTime(entry && entry.updated_at, '갱신') || (data ? usageShortTime(data.updated_at, '갱신') : '');
  if (upd) parts.push(upd);
  const reset = usageShortTime(entry && entry.reset_at, '초기화');
  if (reset) parts.push(reset);
  if (!parts.length) parts.push(pct === null ? '데이터 없음' : '');
  meta.textContent = parts.filter(Boolean).join(' · ');

  card.append(top, role, track, meta);
  return card;
}

function renderTeam() {
  const team = $('#team');
  if (!team) return;
  const frag = document.createDocumentFragment();
  for (const row of USAGE_ROWS) frag.append(usageCard(row));
  team.replaceChildren(frag);
}

async function fetchUsage() {
  let ctrl = null;
  let timer = null;
  try {
    if (typeof AbortController !== 'undefined') {
      ctrl = new AbortController();
      timer = setTimeout(() => ctrl.abort(), 4000);
    }
    const res = await fetch(USAGE_URL, {
      cache: 'no-store',
      signal: ctrl ? ctrl.signal : undefined,
    });
    if (!res.ok) return null;
    const data = await res.json();
    return data && typeof data === 'object' ? data : null;
  } catch {
    return null;
  } finally {
    if (timer) clearTimeout(timer);
  }
}

async function refreshUsage() {
  const data = await fetchUsage().catch(() => null);
  if (data) {
    usage = data;
    renderTeam();
  }
}

function startUsagePolling() {
  refreshUsage();
  clearInterval(usageTimer);
  usageTimer = setInterval(refreshUsage, USAGE_INTERVAL);
}

const feed = $('#feed');
const input = $('form textarea');
const modal = $('dialog');

let id = '';
let key = '';
let fresh = false;
let explicitHash = false;
let recoveredOnce = false;
let creating = false;
let state = null;
let selected = '';
let busy = false;
let busyAction = false;
let busyPc = false;
let autoIssuing = false;
let pcFull = null;
let limit = 40;
let live = false;
let pollTimer = null;
let pollBusy = false;
let failCount = 0;
let netNotice = false;
let forceBottom = false;
let preserveScroll = false;
let menuOpen = false;
let menuForced = false;
let menuIndex = 0;
let menuChoices = [];
let pendingImage = null;

let noticeTimer = null;
const notice = (t, ms) => {
  const el = $('#notice');
  if (!el) return;
  if (noticeTimer) {
    clearTimeout(noticeTimer);
    noticeTimer = null;
  }
  el.textContent = t || '';
  if (t && ms) {
    noticeTimer = setTimeout(() => {
      noticeTimer = null;
      el.textContent = '';
    }, ms);
  }
};

function mention(value) {
  const match = value.trimStart().match(/^@(\S*)\s*([\s\S]*)$/u);
  if (!match) return null;
  const prefix = match[1].toLowerCase();
  const name = resolveTarget(match[1]);
  return { name, prefix, body: match[2].trim() };
}

/* 멘션 토큰을 뺀 실제 본문 */
function mentionBody(value) {
  return String(value || '')
    .replace(/(^|\s)@[^\s@]+/gu, ' ')
    .trim();
}

function message(value, picked, withImage) {
  const raw = String(value || '');
  const normalized = normalizeMentions(raw).trim();
  const lead = /^@([^\s@]+)/u.exec(normalized);
  if (lead && !resolveTarget(lead[1])) return '';
  if (!normalized) return withImage ? (picked ? '@' + picked : '📷') : '';
  const names = parseMentions(normalized);
  if (names.length) {
    if (mentionBody(normalized)) return normalized;
    return withImage ? normalized : '';
  }
  if (!mentionBody(normalized)) return withImage ? (picked ? '@' + picked : '📷') : '';
  return picked ? '@' + picked + ' ' + normalized : normalized;
}

function parseTarget(content) {
  return parseMentions(content)[0] || null;
}

const BADGE_KEYS = ['뮤즈', '피클', 'GPT', 'Gemini'];

function replyMatchesNum(content, num) {
  const m = /^\s*(?:@\S+\s+)?#(\d+)(?=\s|$)/u.exec(content || '');
  return !!m && Number(m[1]) === num;
}

const DONE_CHECK = {
  뮤즈: (r, job) => r.who === '뮤즈' && replyMatchesNum(r.content, job.num),
  피클: (r, job) => r.who === '피클' && replyMatchesNum(r.content, job.num),
  GPT: (r, job) =>
    (r.who === 'GPT' || r.who === 'Codex') &&
    (r.pcReply === job.mid || replyMatchesNum(r.content, job.num)),
  Gemini: (r, job) => r.who === 'Gemini' && replyMatchesNum(r.content, job.num),
};

function findReply(rows, job, key) {
  const test = DONE_CHECK[key];
  if (!test) return null;
  for (const r of rows) {
    if (!r || typeof r.num !== 'number' || r.num <= job.num) continue;
    if (test(r, job)) return r;
  }
  return null;
}

function latencyFor(m, rows) {
  if (!m || m.who === '대표') return '';
  const content = typeof m.content === 'string' ? m.content : '';
  const mt = /^\s*(?:@\S+\s+)?#(\d+)(?=\s|$)/u.exec(content);
  if (!mt) return '';
  const num = Number(mt[1]);
  const q = rows.find(r => r.num === num && r.who === '대표');
  if (!q || typeof q.at !== 'number' || typeof m.at !== 'number') return '';
  if (m.at < q.at) return '';
  const sec = (m.at - q.at) / 1000;
  return sec < 60
    ? '⏱ ' + sec.toFixed(1) + '초'
    : '⏱ ' + Math.floor(sec / 60) + '분 ' + Math.round(sec % 60) + '초';
}

/* 커넥터가 요청을 집어 갔는지(claim 시각) — Worker read 응답의 owner 요청 행에만 실린다. */
const CLAIM_FIELD = { 피클: 'pickClaimedAt', GPT: 'pcClaimedAt', Gemini: 'gemClaimedAt' };
const WAIT_EXPIRE_MS = 3600000;
const WORKING_LIMIT_S = 120;
const UNCLAIMED_STALL_S = 30;
const MUSE_STALL_S = 90;

function fmtMinSec(totalSec) {
  const s = Math.max(0, Math.floor(totalSec));
  return Math.floor(s / 60) + '분 ' + (s % 60) + '초';
}

/* 요청 하나에 대한 AI별 상태: 완료 / 진행 중 / 대기 / 지연·미수신 / 만료(null). */
function badgeState(key, at, claimedAt, reply, now) {
  if (reply && typeof reply.at === 'number' && typeof at === 'number') {
    const sec = Math.max(0, (reply.at - at) / 1000);
    const took =
      sec < 60
        ? sec.toFixed(1) + '초'
        : Math.floor(sec / 60) + '분 ' + Math.round(sec % 60) + '초';
    return {
      kind: 'done',
      cls: 'status-done',
      text: '완료 · ' + took,
      title: '#' + reply.num + ' 답변 확인 · ' + took,
    };
  }
  if (typeof at !== 'number' || !Number.isFinite(at)) return null;
  const nowMs = typeof now === 'number' ? now : Date.now();
  if (nowMs - at >= WAIT_EXPIRE_MS) return null;
  if (key === '뮤즈') {
    const wait = Math.max(0, Math.floor((nowMs - at) / 1000));
    if (wait >= MUSE_STALL_S)
      return {
        kind: 'stalled',
        cls: 'status-stalled',
        text: '⚠️ 지연 · ' + fmtMinSec(wait),
        title: MUSE_STALL_S + '초 이상 답변 없음 (1분 주기 폴링)',
      };
    return {
      kind: 'wait',
      cls: 'status-wait',
      text: '대기 · ' + wait + '초',
      title: '아직 답변 없음',
    };
  }
  if (typeof claimedAt === 'number' && Number.isFinite(claimedAt) && claimedAt > 0) {
    const elapsed = Math.max(0, Math.floor((nowMs - claimedAt) / 1000));
    if (elapsed < WORKING_LIMIT_S)
      return {
        kind: 'working',
        cls: 'status-working',
        text: '⏳ 진행 중 · ' + elapsed + '초',
        title: 'AI가 요청을 받아 처리 중',
      };
    return {
      kind: 'stalled',
      cls: 'status-stalled',
      text: '⚠️ 지연 · ' + fmtMinSec(elapsed),
      title: '처리 중 ' + WORKING_LIMIT_S + '초 초과',
    };
  }
  const wait = Math.max(0, Math.floor((nowMs - at) / 1000));
  if (wait >= UNCLAIMED_STALL_S)
    return {
      kind: 'stalled',
      cls: 'status-stalled',
      text: '⚠️ 미수신 · ' + wait + '초',
      title: UNCLAIMED_STALL_S + '초 이상 요청을 아무도 받지 않음',
    };
  return {
    kind: 'wait',
    cls: 'status-wait',
    text: '대기 · ' + wait + '초',
    title: '아직 답변 없음',
  };
}

function badgesFor(m, rows) {
  const keys = targetKeys(m.content);
  if (!keys.length) return [];
  const now = Date.now();
  const out = [];
  for (const key of keys) {
    const r = findReply(rows, m, key);
    const field = CLAIM_FIELD[key];
    const rawClaim = field && typeof m[field] === 'number' ? m[field] : null;
    const st = badgeState(key, m.at, rawClaim, r, now);
    if (!st) continue;
    out.push({
      label: key,
      key,
      at: m.at,
      claimedAt: rawClaim,
      num: r ? r.num : null,
      ...st,
    });
  }
  return out;
}

/* 메시지에 멘션된 모든 AI 중 아직 응답·만료 전인(대기/진행/지연) 대상 */
function pendingTargets(m, rows, now) {
  const nowMs = typeof now === 'number' ? now : Date.now();
  const out = [];
  for (const key of targetKeys(m.content)) {
    if (findReply(rows, m, key)) continue;
    const field = CLAIM_FIELD[key];
    const rawClaim = field && typeof m[field] === 'number' ? m[field] : null;
    if (badgeState(key, m.at, rawClaim, null, nowMs)) out.push(key);
  }
  return out;
}

function hasPending(m, rows) {
  return pendingTargets(m, rows).length > 0;
}

/* ---------- 대기/진행 배지 1초 카운터 (목록 재렌더·포커스/스크롤 건드림 없이 배지 글자만 갱신) ---------- */

let badgeTimer = null;
let liveBadges = [];

function stopBadgeTimer() {
  if (badgeTimer) clearInterval(badgeTimer);
  badgeTimer = null;
}

function paintBadge(el, label, st) {
  if (el.dataset.kind !== st.kind) {
    el.dataset.kind = st.kind;
    el.className = 'badge ' + st.cls;
  }
  el.textContent = (label ? label + ' ' : '') + st.text;
  el.title = st.title;
}

function tickBadges() {
  if (!state || !state.owner || document.hidden) return;
  const now = Date.now();
  const alive = [];
  for (const b of liveBadges) {
    if (!b.el.isConnected) continue;
    const st = badgeState(b.key, b.at, b.claimedAt, null, now);
    if (st) {
      paintBadge(b.el, b.label, st);
      alive.push(b);
    } else {
      const wrap = b.el.parentElement;
      b.el.remove();
      if (wrap && !wrap.childElementCount) wrap.remove();
    }
  }
  liveBadges = alive;
  if (!liveBadges.length) stopBadgeTimer();
}

function syncBadgeTimer() {
  liveBadges = liveBadges.filter(b => b.el.isConnected);
  if (liveBadges.length) {
    if (!badgeTimer) badgeTimer = setInterval(tickBadges, 1000);
  } else {
    stopBadgeTimer();
  }
}

/* ---------- 상단 커넥터·AI 응답 상태판 (2026-12-19 Phase-2 3순위) ----------
   Worker read 응답의 대표 요청 행에 실리는 pcClaimedAt/pickClaimedAt/gemClaimedAt 과
   최근 메시지(recent/rows)의 응답 상태를 모아, AI 4명의 대기/진행/미수신 경과를 한눈에 보여 준다. */
const SB_KEYS = ['뮤즈', '피클', 'GPT', 'Gemini'];
const CONNECTOR_REPLY_WHO = ['PC', 'Codex', '피클', 'Gemini', 'GPT'];
let sbTimer = null;

function statusRank(kind) {
  return kind === 'stalled' ? 3 : kind === 'working' ? 2 : kind === 'wait' ? 1 : 0;
}

function agoText(ms, now) {
  const sec = Math.max(0, Math.floor((now - ms) / 1000));
  if (sec < 60) return sec + '초 전';
  if (sec < 3600) return Math.floor(sec / 60) + '분 전';
  if (sec < 86400) return Math.floor(sec / 3600) + '시간 전';
  return Math.floor(sec / 86400) + '일 전';
}

/* 대표(또는 AI 중계 hop 1)가 이 AI를 부른 요청 메시지인지 */
function isRequestRow(m, key) {
  if (!m || typeof m.content !== 'string' || m.who === key) return false;
  if (!(m.who === '대표' || m.hop === 1)) return false;
  return targetKeys(m.content).includes(key);
}

function agentStatusSnapshot(key, rows, now) {
  const field = CLAIM_FIELD[key];
  let pending = null;
  let pendingCount = 0;
  let reqCount = 0;
  let lastReplyAt = 0;
  let lastClaimAt = 0;
  for (const m of rows) {
    if (!isRequestRow(m, key)) continue;
    const age = typeof m.at === 'number' ? now - m.at : Infinity;
    const claimedAt = field && typeof m[field] === 'number' ? m[field] : null;
    if (claimedAt && claimedAt > lastClaimAt) lastClaimAt = claimedAt;
    const reply = findReply(rows, m, key);
    if (reply) {
      if (typeof reply.at === 'number' && reply.at > lastReplyAt) lastReplyAt = reply.at;
      if (age < WAIT_EXPIRE_MS) reqCount++;
      continue;
    }
    const st = badgeState(key, m.at, claimedAt, null, now);
    if (!st) continue;
    if (age < WAIT_EXPIRE_MS) reqCount++;
    pendingCount++;
    if (
      !pending ||
      statusRank(st.kind) > statusRank(pending.kind) ||
      (st.kind === pending.kind && m.at < pending.at)
    ) {
      pending = { ...st, at: m.at, claimedAt };
    }
  }
  const base = {
    key,
    label: displayName(key),
    reqCount,
    pendingCount,
    lastReplyAt,
    lastClaimAt,
  };
  if (pending) {
    return {
      ...base,
      kind: pending.kind,
      text:
        pending.text +
        (pendingCount > 1 ? ' · ' + pendingCount + '건' : ''),
      title:
        displayName(key) +
        ' · ' +
        pending.title +
        ' · 대기 중인 요청 ' +
        pendingCount +
        '건',
    };
  }
  if (lastReplyAt) {
    return {
      ...base,
      kind: 'idle',
      text: '대기 없음 · 응답 ' + agoText(lastReplyAt, now),
      title: displayName(key) + ' · 최근 응답 ' + agoText(lastReplyAt, now) + ' · 대기 중인 요청 없음',
    };
  }
  if (lastClaimAt) {
    return {
      ...base,
      kind: 'idle',
      text: '대기 없음 · 수신 ' + agoText(lastClaimAt, now),
      title: displayName(key) + ' · 최근 요청 수신 ' + agoText(lastClaimAt, now) + ' · 대기 중인 요청 없음',
    };
  }
  return {
    ...base,
    kind: 'none',
    text: reqCount ? '대기 없음' : '최근 요청 없음',
    title: displayName(key) + ' · 최근 1시간 요청 없음',
  };
}

/* PC 커넥터가 마지막으로 요청을 집어 갔거나 응답한 시각 (없으면 0) */
function connectorLastActivity(rows) {
  let last = 0;
  for (const m of rows) {
    if (!m) continue;
    for (const f of ['pcClaimedAt', 'pickClaimedAt', 'gemClaimedAt']) {
      if (typeof m[f] === 'number' && m[f] > last) last = m[f];
    }
    if (m.who !== '대표' && typeof m.at === 'number' && CONNECTOR_REPLY_WHO.includes(m.who)) {
      if (m.at > last) last = m.at;
    }
  }
  return last;
}

function stopStatusTimer() {
  if (sbTimer) clearInterval(sbTimer);
  sbTimer = null;
}

function resetStatusBoard() {
  stopStatusTimer();
  const board = $('#statusboard');
  if (board) board.hidden = true;
  const box = $('#sbAgents');
  if (box) box.replaceChildren();
}

function ensureStatusChips() {
  const box = $('#sbAgents');
  if (!box) return null;
  if (box.childElementCount !== SB_KEYS.length) {
    box.replaceChildren();
    for (const key of SB_KEYS) {
      const chip = document.createElement('div');
      chip.className = 'sb-chip sb-none';
      chip.dataset.key = key;
      const em = document.createElement('em');
      em.className = 'c' + names.indexOf(key);
      em.textContent = avatar(key);
      em.setAttribute('aria-hidden', 'true');
      const body = document.createElement('div');
      body.className = 'sb-chip-body';
      const nm = document.createElement('span');
      nm.className = 'sb-name';
      nm.textContent = displayName(key);
      const st = document.createElement('span');
      st.className = 'sb-state';
      st.textContent = '확인 중';
      body.append(nm, st);
      chip.append(em, body);
      box.append(chip);
    }
  }
  return box;
}

function paintStatusBoard() {
  if (!state || !state.owner) return;
  const board = $('#statusboard');
  if (!board || board.hidden) return;
  if (document.hidden) return;
  const rows = state.rows || [];
  const now = Date.now();
  const box = ensureStatusChips();
  if (!box) return;
  let totalReq = 0;
  let totalPending = 0;
  let working = 0;
  for (const chip of box.children) {
    const key = chip.dataset.key;
    const s = agentStatusSnapshot(key, rows, now);
    totalReq += s.reqCount;
    totalPending += s.pendingCount;
    if (s.kind === 'working') working++;
    const cls = 'sb-chip sb-' + s.kind;
    if (chip.className !== cls) chip.className = cls;
    chip.title = s.title || s.label;
    const stateEl = chip.querySelector('.sb-state');
    if (stateEl && stateEl.textContent !== s.text) stateEl.textContent = s.text;
  }
  const sum = $('#sbSummary');
  const compact = board.classList.contains('collapsed');
  if (sum) {
    const full = totalReq
      ? '최근 1시간 요청 ' + totalReq + ' · 응답 ' + (totalReq - totalPending) + ' · 대기 ' + totalPending
      : '최근 1시간 요청 없음';
    sum.textContent = totalReq
      ? compact
        ? '요청 ' + totalReq + ' · 응답 ' + (totalReq - totalPending) + ' · 대기 ' + totalPending
        : full
      : compact
        ? '요청 없음'
        : full;
    sum.title = full;
  }
  const conn = $('#sbConnector');
  if (conn) {
    const last = connectorLastActivity(rows);
    if (!last) {
      conn.textContent = compact ? '커넥터 기록 없음' : '커넥터 응답 기록 없음';
      conn.classList.add('stale');
    } else {
      conn.textContent =
        (working ? '처리 중 · ' : '') +
        (compact ? '커넥터 ' : '커넥터 응답 ') +
        agoText(last, now);
      conn.classList.toggle('stale', now - last > 10 * 60 * 1000);
    }
  }
}

const SB_COLLAPSE_KEY = 'office09_sb_collapsed';

function getStatusCollapsed() {
  try {
    const saved = localStorage.getItem(SB_COLLAPSE_KEY);
    if (saved === '1') return true;
    if (saved === '0') return false;
  } catch {}
  return MOBILE_MEDIA.matches;
}

function applyStatusCollapsed(collapsed) {
  const board = $('#statusboard');
  const head = $('#sbHead');
  const toggle = $('#sbToggle');
  if (!board) return;
  board.classList.toggle('collapsed', collapsed);
  if (head) {
    head.setAttribute('aria-expanded', collapsed ? 'false' : 'true');
    head.title = collapsed ? '눌러서 응답 상태 펼치기' : '눌러서 응답 상태 접기';
  }
  if (toggle) {
    const arrow = collapsed ? '▾' : '▴';
    toggle.textContent = MOBILE_MEDIA.matches ? arrow : (collapsed ? '펼치기 ' : '접기 ') + arrow;
  }
}

function initStatusToggle() {
  const head = $('#sbHead');
  if (!head || head.dataset.bound) return;
  head.dataset.bound = '1';
  const flip = () => {
    const board = $('#statusboard');
    if (!board) return;
    const next = !board.classList.contains('collapsed');
    applyStatusCollapsed(next);
    try {
      localStorage.setItem(SB_COLLAPSE_KEY, next ? '1' : '0');
    } catch {}
    paintStatusBoard();
  };
  head.addEventListener('click', flip);
  head.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      flip();
    }
  });
}

function renderStatusBoard() {
  const board = $('#statusboard');
  if (!board) return;
  if (!state || !state.owner) {
    resetStatusBoard();
    return;
  }
  initStatusToggle();
  applyStatusCollapsed(getStatusCollapsed());
  board.hidden = false;
  paintStatusBoard();
  if (!sbTimer) sbTimer = setInterval(paintStatusBoard, 1000);
}

/* 모바일(좁은 화면 또는 터치 기기): Enter=줄바꿈, 전송은 전송 버튼으로만 */
const MOBILE_MEDIA =
  typeof window.matchMedia === 'function'
    ? window.matchMedia('(max-width: 760px), (pointer: coarse)')
    : { matches: false };
const mobileComposer = () => !!MOBILE_MEDIA.matches;
const MAX_INPUT_LINES = 6;

function syncEnterKeyHint() {
  input.setAttribute('enterkeyhint', mobileComposer() ? 'enter' : 'send');
}

function applyComposerMode() {
  syncEnterKeyHint();
  autoGrow();
}

function autoGrow() {
  input.style.height = 'auto';
  const cs = getComputedStyle(input);
  const line = parseFloat(cs.lineHeight) || 24;
  const pad = (parseFloat(cs.paddingTop) || 0) + (parseFloat(cs.paddingBottom) || 0);
  const single = Math.ceil(line + pad);
  const max = Math.ceil(line * MAX_INPUT_LINES + pad);
  const h = Math.min(input.scrollHeight, max);
  input.style.height = Math.max(h, single) + 'px';
  input.style.overflowY = input.scrollHeight > max ? 'auto' : 'hidden';
}

function keepFocus(toEnd) {
  requestAnimationFrame(() => {
    try {
      input.focus({ preventScroll: true });
    } catch {
      input.focus();
    }
    if (toEnd) {
      const n = input.value.length;
      try {
        input.setSelectionRange(n, n);
      } catch {}
    }
  });
}

function updateComposer() {
  if (!state) {
    $('#send').disabled = true;
    return;
  }
  if (!state.owner) {
    const labels = state.agent ? [state.agent] : names;
    const target = selected || labels[0];
    const typed = mention(input.value);
    updateHint(typed, target, false);
    $('#send').disabled = busy || !message(input.value, target).trim();
    return;
  }
  const mentions = parseMentions(input.value);
  if (mentions.length) selected = '';
  for (const b of $('#choices').children) {
    const on = mentions.length
      ? mentions.includes(b.dataset.name)
      : b.dataset.name === selected;
    b.classList.toggle('chosen', on);
    b.setAttribute('aria-pressed', String(on));
    b.disabled = busy;
  }
  updateHint(mentions, selected, true);
  $('#send').disabled = busy || !message(input.value, selected, !!pendingImage).trim();
  const ab = $('#attachBtn');
  if (ab) ab.disabled = busy;
}

function updateHint(mentions, active, owner) {
  const hint = $('#hint');
  if (owner) {
    const names = mentions || [];
    const lead = /^@([^\s]*)/u.exec(input.value.trimStart());
    if (lead && !resolveTarget(lead[1]))
      hint.textContent = '위에서 대상을 고르거나 @이름을 정확히 입력하세요.';
    else if (names.includes('all'))
      hint.textContent = '@all · 뮤즈 · 피클 · GPT · Gemini에 함께 전달됩니다.';
    else if (names.length)
      hint.textContent =
        names.map(mentionLabel).join(' · ') +
        ' 선택됨 · 버튼이나 @이름으로 추가·해제할 수 있습니다.';
    else if (active)
      hint.textContent = mentionLabel(active) + ' 선택됨 · 같은 버튼을 누르면 해제됩니다.';
    else
      hint.textContent =
        '일반 메시지 · 대상을 지정하려면 버튼을 누르거나 @이름을 입력하세요. (@피클 @GPT 처럼 여러 명 가능)';
  } else if (mentions && !mentions.name) {
    hint.textContent = '위에서 대상을 고르거나 @이름을 정확히 입력하세요.';
  } else if (state.agent) {
    hint.textContent = displayName(state.agent) + ' 전용 · 발급 이후 개별 요청만 표시됩니다.';
  } else {
    hint.textContent = displayName('뮤즈') + ' 전용 · 다른 AI의 실제 답변만 전달해 주세요.';
  }
}

function choices() {
  if (!state) return;
  const labels = state.owner ? targetNames : state.agent ? [state.agent] : names;
  selected = state.owner ? '' : labels[0];
  $('#choices').replaceChildren();
  labels.forEach(n => {
    const b = document.createElement('button');
    b.type = 'button';
    b.dataset.name = n;
    b.textContent = state.owner
      ? mentionLabel(n)
      : state.agent || n === '뮤즈'
        ? displayName(n)
        : displayName(n) + ' 전달';
    b.className = n === selected ? 'chosen' : '';
    b.setAttribute('aria-pressed', String(n === selected));
    b.onmousedown = e => e.preventDefault();
    b.onclick = () => {
      if (busy) return;
      if (state.owner) {
        const mentioned = parseMentions(input.value).includes(n);
        input.value = mentioned
          ? removeMention(input.value, n)
          : appendMention(input.value, n);
        selected = '';
        const end = input.value.length;
        try {
          input.setSelectionRange(end, end);
        } catch {}
        updateComposer();
        updateMenuFromInput();
      } else {
        selected = n;
        for (const el of $('#choices').children) {
          const on = el === b;
          el.className = on ? 'chosen' : '';
          el.setAttribute('aria-pressed', String(on));
        }
        updateComposer();
      }
      autoGrow();
      keepFocus(true);
    };
    $('#choices').append(b);
  });
  $('#invite').hidden = !state.owner;
  $('#mentionBtn').hidden = !state.owner;
  const ct = $('#choicesToggle');
  if (ct) {
    ct.hidden = !state.owner;
    if (!ct.dataset.bound) {
      ct.dataset.bound = '1';
      const applyChoices = (col) => {
        const tb = $('#mentionToolbar');
        if (tb) tb.classList.toggle('collapsed', col);
        ct.setAttribute('aria-expanded', col ? 'false' : 'true');
        ct.textContent = col ? '멘션 칩 ▾' : '칩 접기 ▴';
      };
      let initCol = MOBILE_MEDIA.matches;
      try {
        const sv = localStorage.getItem('office09_choices_collapsed');
        if (sv === '1') initCol = true;
        else if (sv === '0') initCol = false;
      } catch {}
      applyChoices(initCol);
      ct.onclick = () => {
        const tb = $('#mentionToolbar');
        const next = !(tb && tb.classList.contains('collapsed'));
        applyChoices(next);
        try {
          localStorage.setItem('office09_choices_collapsed', next ? '1' : '0');
        } catch {}
      };
    }
  }
  const ab = $('#attachBtn');
  if (ab) ab.hidden = !state.owner;
  if (state.owner) {
    input.placeholder = '메시지 또는 @이름 입력';
    updateComposer();
  } else {
    updateComposer();
  }
}

/* 메타줄 시간: 오늘 메시지는 HH:MM, 다른 날은 M.D HH:MM */
function msgTime(at) {
  const d = new Date(at);
  const n = new Date();
  const p = v => String(v).padStart(2, '0');
  const hm = p(d.getHours()) + ':' + p(d.getMinutes());
  const same =
    d.getFullYear() === n.getFullYear() &&
    d.getMonth() === n.getMonth() &&
    d.getDate() === n.getDate();
  return same ? hm : d.getMonth() + 1 + '.' + d.getDate() + ' ' + hm;
}

function render() {
  if (!state) return;
  const rows = state.rows || [];
  const wasNear = feed.scrollHeight - feed.scrollTop - feed.clientHeight < 120;
  const prevHeight = feed.scrollHeight;
  const prevTop = feed.scrollTop;
  feed.replaceChildren();
  liveBadges = [];
  stopBadgeTimer();
  if (!rows.length) {
    feed.innerHTML =
      '<article><div><i data-lucide="messages-square"></i></div><h2>첫 대화를 시작하세요</h2><p>협동업무실 · AI 협업 시범실</p></article>';
    if (state.owner) {
      const b = document.createElement('button');
      b.type = 'button';
      b.textContent = '연결 테스트 작성';
      b.onmousedown = e => e.preventDefault();
      b.onclick = () => {
        selected = '뮤즈';
        input.value = '연결 확인 요청 · ' + token().slice(0, 8).toUpperCase();
        autoGrow();
        updateComposer();
        updateMenuFromInput();
        keepFocus(true);
      };
      feed.querySelector('article').append(b);
    }
    paintIcons(feed);
    return;
  }
  const start = Math.max(0, rows.length - limit);
  if (start > 0) {
    const more = document.createElement('button');
    more.id = 'more';
    more.type = 'button';
    more.textContent = '이전 대화 더보기 · ' + start + '건';
    more.onmousedown = e => e.preventDefault();
    more.onclick = () => {
      limit = Math.min(rows.length, limit + 40);
      preserveScroll = true;
      render();
      keepFocus();
    };
    feed.append(more);
  }
  const frag = document.createDocumentFragment();
  for (let idx = start; idx < rows.length; idx++) {
    const m = rows[idx];
    const direct = m.who === 'PC' || m.who === 'Codex';
    const i = direct ? 1 : names.indexOf(m.who);
    const self = (i < 0) === state.owner;
    const row = document.createElement('div');
    row.className = 'row' + (self ? ' self' : '');
    const em = document.createElement('em');
    em.className = 'c' + i;
    em.textContent = avatar(m.who);
    const box = document.createElement('div');
    const meta = document.createElement('div');
    meta.className = 'meta';
    const strong = document.createElement('strong');
    strong.textContent =
      displayName(m.who) +
      (m.directAgent
        ? ' · 전용 링크'
        : direct
          ? m.who === 'Codex'
            ? ' · PC 응답'
            : ' · 연결 시험/상태'
          : i > 0
            ? ' · ' + displayName('뮤즈') + ' 전달'
            : '');
    const time = document.createElement('time');
    time.textContent = '#' + m.num + ' · ' + msgTime(m.at);
    time.dateTime = new Date(m.at).toISOString();
    meta.append(strong, time);
    const latency = latencyFor(m, rows);
    if (latency) {
      const lb = document.createElement('span');
      lb.className = 'latency-badge';
      lb.textContent = latency;
      meta.append(lb);
    }
    if (state.owner && m.who === '대표') {
      const bs = badgesFor(m, rows);
      if (bs.length) {
        const wrap = document.createElement('span');
        wrap.className = 'badges';
        for (const b of bs) {
          const span = document.createElement('span');
          span.className = 'badge ' + b.cls;
          span.title = b.title;
          if (b.kind === 'done') {
            span.dataset.kind = b.kind;
            span.insertAdjacentHTML('beforeend', icon('check'));
          } else {
            span.dataset.kind = b.kind;
            liveBadges.push({
              el: span,
              key: b.key,
              label: b.label,
              at: b.at,
              claimedAt: b.claimedAt,
            });
          }
          span.append((b.label ? b.label + ' ' : '') + b.text);
          wrap.append(span);
        }
        meta.append(wrap);
      }
    }
    const bubble = document.createElement('div');
    bubble.className = 'bubble';
    const caption = typeof m.content === 'string' ? m.content : '';
    const hideCaption = !!m.image && caption === '📷';
    if (caption && !hideCaption) bubble.textContent = caption;
    if (m.image) {
      const img = document.createElement('img');
      img.className = 'msg-img';
      img.src = m.image;
      img.alt = '첨부 사진';
      img.loading = 'lazy';
      img.title = '클릭해서 크게 보기';
      if (bubble.textContent) img.classList.add('has-caption');
      img.onclick = () => openLightbox(m.image);
      bubble.append(img);
    }
    box.append(meta, bubble);
    row.append(em, box);
    frag.append(row);
  }
  feed.append(frag);
  if (preserveScroll) {
    feed.scrollTop = feed.scrollHeight - prevHeight + prevTop;
    preserveScroll = false;
  } else if (wasNear || forceBottom || busy) {
    feed.scrollTop = feed.scrollHeight;
  } else {
    feed.scrollTop = prevTop;
  }
  forceBottom = false;
  syncBadgeTimer();
}

function touchSync() {
  const t = new Date().toLocaleTimeString('ko-KR', {
    hour12: false,
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  });
  $('#sync').textContent = (live ? '실시간' : '동기화') + ' · ' + t;
}

function applyState(data) {
  const first = !state;
  if (!state || data.rev > state.rev) {
    state = data;
    if (state.owner) {
      agentPanel();
      pcStatus();
    } else {
      $('#invite').hidden = true;
      $('#mentionBtn').hidden = true;
      const ab = $('#attachBtn');
      if (ab) ab.hidden = true;
    }
    renderTeam();
    updateBrainBadge();
    renderStatusBoard();
    if (first) {
      if (state.owner) localStorage.setItem(saved, id + '.' + key);
      input.disabled = false;
      choices();
    }
    render();
    if (state.owner) autoIssueSetup();
  }
  live = true;
  touchSync();
}

async function post(body) {
  const res = await fetch(API, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    cache: 'no-store',
  });
  let data = null;
  try {
    data = await res.json();
  } catch {}
  if (!res.ok) {
    const err = new Error('HTTP ' + res.status);
    err.status = res.status;
    const p =
      data && typeof data === 'object'
        ? data.problem || data.error || data.message || ''
        : '';
    err.problem = typeof p === 'string' ? p : '';
    err.invalid = res.status === 404 || expiredProblem(err.problem);
    throw err;
  }
  if (!data || typeof data !== 'object') {
    const err = new Error('Invalid response');
    err.problem = '유효하지 않거나 만료된 링크입니다.';
    err.invalid = true;
    throw err;
  }
  return data;
}

async function action(act, extra = {}, opts = {}) {
  let data;
  try {
    data = await post({ id, key, action: act, ...extra });
  } catch (e) {
    if (e && (e.invalid || e.status === 404)) {
      const problem = e.problem || '유효하지 않거나 만료된 링크입니다.';
      if (act === 'read') return { ok: false, problem, expired: true };
      notice(problem);
      return { ok: false, problem, expired: true };
    }
    if (!opts.quiet)
      notice('연결에 실패했습니다. 잠시 후 다시 시도해 주세요.');
    return { ok: false, network: true };
  }
  if (data && (data.problem || data.invalid === true)) {
    const problem = data.problem || '유효하지 않거나 만료된 링크입니다.';
    const expired = data.invalid === true || expiredProblem(problem);
    if (act === 'read' && expired) return { ok: false, problem, expired: true };
    notice(problem);
    if (act === 'read') disconnect();
    return { ok: false, problem, expired };
  }
  applyState(data);
  return { ok: true, data };
}

function disconnect() {
  live = false;
  clearTimeout(pollTimer);
  pollTimer = null;
  state = null;
  input.disabled = true;
  $('#send').disabled = true;
  $('#sync').textContent = '연결 끊김';
  $('#invite').hidden = true;
  $('#mentionBtn').hidden = true;
  $('#choices').replaceChildren();
  feed.replaceChildren();
  liveBadges = [];
  stopBadgeTimer();
  resetStatusBoard();
  pendingImage = null;
  renderAttachPreview();
  $('#attachBtn').hidden = true;
  renderTeam();
  closeMenu();
}

function clearSavedKey(deadPair) {
  try {
    if (deadPair) {
      for (const k of Object.keys(localStorage)) {
        if (k.startsWith('office08-') && localStorage.getItem(k) === deadPair)
          localStorage.removeItem(k);
      }
    } else {
      localStorage.removeItem(saved);
    }
  } catch {}
}

function showRecoveryCard() {
  feed.replaceChildren();
  liveBadges = [];
  stopBadgeTimer();
  const art = document.createElement('article');
  art.className = 'recovery';
  art.innerHTML =
    '<div><i data-lucide="link"></i></div>' +
    '<h2>방 링크가 만료되었습니다</h2>' +
    '<p>이 대화방 링크는 더 이상 사용할 수 없습니다.<br>새 방을 만들면 바로 대화를 시작할 수 있습니다.</p>';
  const btn = document.createElement('button');
  btn.type = 'button';
  btn.id = 'newroomCta';
  btn.textContent = '새 방 만들기';
  btn.onclick = () => {
    notice('');
    createRoom();
  };
  art.append(btn);
  feed.append(art);
  paintIcons(feed);
}

async function createRoom() {
  if (creating) return;
  creating = true;
  live = false;
  clearTimeout(pollTimer);
  pollTimer = null;
  state = null;
  input.disabled = true;
  $('#send').disabled = true;
  $('#invite').hidden = true;
  $('#mentionBtn').hidden = true;
  $('#choices').replaceChildren();
  closeMenu();
  feed.replaceChildren();
  liveBadges = [];
  stopBadgeTimer();
  resetStatusBoard();
  pendingImage = null;
  renderAttachPreview();
  fresh = true;
  explicitHash = false;
  id = token();
  key = token();
  $('#sync').textContent = '연결 중';
  showGuide();
  if (modal.open) modal.close();
  try {
    if (location.hash)
      history.replaceState(null, '', location.pathname + location.search);
  } catch {}
  const res = await action('create', { muse: token() });
  creating = false;
  if (res.ok) {
    localStorage.setItem(saved, id + '.' + key);
    notice(
      '새 대화방이 열렸습니다. 기존 방을 이어가려면 대표 링크 끝의 #id.key를 이 주소 뒤에 붙여 여세요.'
    );
    startPolling();
  } else if (res.network) {
    notice('방을 만들지 못했습니다. 네트워크를 확인하고 다시 시도하세요.');
    showRecoveryCard();
  } else {
    notice(res.problem || '방을 만들지 못했습니다. 새 방 만들기를 다시 시도해 주세요.');
    showRecoveryCard();
  }
}

async function recoverExpired(source, deadPair) {
  live = false;
  clearTimeout(pollTimer);
  pollTimer = null;
  state = null;
  input.disabled = true;
  $('#send').disabled = true;
  $('#invite').hidden = true;
  $('#mentionBtn').hidden = true;
  $('#choices').replaceChildren();
  closeMenu();
  renderTeam();
  resetStatusBoard();
  $('#sync').textContent = '방 만료';
  clearSavedKey(deadPair);
  try {
    if (location.hash)
      history.replaceState(null, '', location.pathname + location.search);
  } catch {}
  if (source !== 'hash' && !recoveredOnce) {
    recoveredOnce = true;
    await createRoom();
  } else {
    notice('이 방 링크는 유효하지 않거나 만료되었습니다. 새 방을 만들어 주세요.');
    showRecoveryCard();
  }
}

function pollDelay() {
  return document.hidden ? 5000 : 1800;
}

function schedulePoll(ms) {
  clearTimeout(pollTimer);
  if (!id) return;
  pollTimer = setTimeout(poll, ms == null ? pollDelay() : ms);
}

function startPolling() {
  live = true;
  touchSync();
  schedulePoll();
}

async function poll() {
  pollTimer = null;
  if (!id || !key || !state) return;
  if (pollBusy) {
    schedulePoll();
    return;
  }
  pollBusy = true;
  const res = await action('read', {}, { quiet: true });
  pollBusy = false;
  if (res.ok) {
    failCount = 0;
    const nEl = $('#notice');
    if (netNotice || (nEl && nEl.textContent.includes('연결'))) {
      netNotice = false;
      notice('');
    }
    schedulePoll();
  } else if (res.network) {
    failCount++;
    live = false;
    $('#sync').textContent = '재연결 중…';
    if (failCount >= 5 && !netNotice) {
      netNotice = true;
      notice('연결이 불안정합니다. 자동으로 다시 시도 중입니다.');
    }
    schedulePoll(Math.min(2000 * Math.pow(2, Math.min(failCount, 3)), 12000));
  } else if (res.expired) {
    live = false;
    const dead = id + '.' + key;
    await recoverExpired(explicitHash ? 'hash' : 'saved', dead);
  } else {
    // problem response: link revoked or room read failed, disconnect() already handled
    live = false;
  }
}

async function submit() {
  if (!state || busy) return;
  if (menuOpen) closeMenu();
  const content = normalizeMentions(message(input.value, selected, !!pendingImage));
  if (!content.trim()) {
    updateComposer();
    return;
  }
  const who = state.owner ? '대표' : state.agent ? state.agent : selected || '뮤즈';
  const payload = { mid: token(), who, content };
  if (pendingImage) payload.image = pendingImage;
  busy = true;
  forceBottom = true;
  updateComposer();
  const res = await action('send', payload);
  busy = false;
  if (res.ok) {
    notice('');
    input.value = '';
    if (state.owner) selected = '';
    if (pendingImage) {
      pendingImage = null;
      renderAttachPreview();
    }
    autoGrow();
    closeMenu();
    updateComposer();
    forceBottom = true;
    render();
    keepFocus(true);
    schedulePoll(120);
  } else {
    if (res.expired) {
      const dead = id + '.' + key;
      await recoverExpired(explicitHash ? 'hash' : 'saved', dead);
    } else {
      updateComposer();
      keepFocus();
    }
  }
}

/* ---------- 이미지 첨부 (owner) ---------- */

const IMG_MAX_SIDE = 960;
const IMG_Q_FIRST = 0.72;
const IMG_Q_RETRY = 0.55;
const IMG_SOFT_LIMIT = 125000;
const IMG_HARD_LIMIT = 135000;
const IMG_API_LIMIT = 140000;

function loadImageFile(file) {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const img = new Image();
    img.onload = () => {
      URL.revokeObjectURL(url);
      resolve(img);
    };
    img.onerror = () => {
      URL.revokeObjectURL(url);
      reject(new Error('이미지를 읽지 못했습니다.'));
    };
    img.src = url;
  });
}

async function compressImage(file) {
  const img = await loadImageFile(file);
  const w0 = img.naturalWidth || img.width;
  const h0 = img.naturalHeight || img.height;
  if (!w0 || !h0) throw new Error('빈 이미지');
  const scale = Math.min(1, IMG_MAX_SIDE / Math.max(w0, h0));
  let w = Math.max(1, Math.round(w0 * scale));
  let h = Math.max(1, Math.round(h0 * scale));
  const canvas = document.createElement('canvas');
  const ctx = canvas.getContext('2d');
  if (!ctx) throw new Error('캔버스 미지원');
  const draw = () => {
    canvas.width = w;
    canvas.height = h;
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, w, h);
    ctx.drawImage(img, 0, 0, w, h);
  };
  draw();
  let dataUrl = canvas.toDataURL('image/jpeg', IMG_Q_FIRST);
  if (dataUrl.length > IMG_SOFT_LIMIT) {
    dataUrl = canvas.toDataURL('image/jpeg', IMG_Q_RETRY);
  }
  let tries = 0;
  while (dataUrl.length > IMG_HARD_LIMIT && tries < 4) {
    w = Math.max(1, Math.round(w * 0.8));
    h = Math.max(1, Math.round(h * 0.8));
    draw();
    dataUrl = canvas.toDataURL('image/jpeg', IMG_Q_RETRY);
    tries++;
  }
  if (dataUrl.length > IMG_API_LIMIT) throw new Error('이미지 용량이 큽니다.');
  return dataUrl;
}

function renderAttachPreview() {
  const box = $('#attachPreview');
  if (!box) return;
  box.replaceChildren();
  if (!pendingImage) {
    box.hidden = true;
    return;
  }
  box.hidden = false;
  const img = document.createElement('img');
  img.className = 'attach-thumb';
  img.src = pendingImage;
  img.alt = '첨부 이미지 미리보기';
  const meta = document.createElement('span');
  meta.className = 'attach-meta';
  meta.textContent =
    '사진 첨부 · ' + Math.max(1, Math.round(pendingImage.length / 1024)) + 'KB';
  const rm = document.createElement('button');
  rm.type = 'button';
  rm.className = 'attach-remove';
  rm.setAttribute('aria-label', '첨부 이미지 제거');
  rm.title = '첨부 이미지 제거';
  rm.textContent = '×';
  rm.onmousedown = e => e.preventDefault();
  rm.onclick = () => {
    setPendingImage(null);
    keepFocus(true);
  };
  box.append(img, meta, rm);
}

function setPendingImage(dataUrl) {
  pendingImage = dataUrl || null;
  renderAttachPreview();
  updateComposer();
}

async function handleImageFile(file) {
  if (!state || !state.owner) return;
  if (!file || !/^image\//.test(file.type || '')) {
    notice('이미지 파일만 첨부할 수 있습니다.');
    return;
  }
  try {
    const dataUrl = await compressImage(file);
    if (!state || !state.owner) return;
    setPendingImage(dataUrl);
  } catch {
    notice('이미지를 첨부하지 못했습니다. 다른 이미지를 시도해 주세요.');
  }
}

function openLightbox(src) {
  const box = $('#lightbox');
  const img = $('#lightboxImg');
  if (!box || !img) return;
  img.src = src;
  if (typeof box.showModal === 'function') {
    if (!box.open) box.showModal();
  } else {
    window.open(src, '_blank', 'noopener');
  }
}

/* ---------- mention autocomplete ---------- */

function renderMenu(query) {
  const box = $('#mentionMenu');
  box.replaceChildren();
  if (!menuChoices.length) {
    const d = document.createElement('div');
    d.className = 'mention-item empty';
    d.textContent = query ? '@' + query + ' 에 맞는 대상이 없습니다' : '선택할 대상이 없습니다';
    box.append(d);
    return;
  }
  menuChoices.forEach((it, idx) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'mention-item' + (idx === menuIndex ? ' active' : '');
    b.setAttribute('role', 'option');
    b.setAttribute('aria-selected', String(idx === menuIndex));
    const em = document.createElement('em');
    em.className = it.name === 'all' ? '' : 'c' + names.indexOf(it.name);
    em.textContent = it.name === 'all' ? '@' : avatar(it.name);
    const label = document.createElement('span');
    label.textContent = mentionLabel(it.name);
    const role = document.createElement('span');
    role.className = 'role';
    role.textContent = it.role;
    b.append(em, label, role);
    b.onmousedown = e => e.preventDefault();
    b.onclick = () => applyMention(it.name);
    b.onmousemove = () => {
      if (menuIndex !== idx) {
        menuIndex = idx;
        markMenu();
      }
    };
    box.append(b);
  });
}

function markMenu() {
  const els = [...$('#mentionMenu').querySelectorAll('.mention-item')];
  els.forEach((el, i) => {
    el.classList.toggle('active', i === menuIndex);
    el.setAttribute('aria-selected', String(i === menuIndex));
    if (i === menuIndex) el.scrollIntoView({ block: 'nearest' });
  });
}

function openMenu(query) {
  if (!state || !state.owner) {
    closeMenu();
    return;
  }
  const q = (query || '').toLowerCase();
  const scored = targetNames
    .map((n, i) => {
      if (!q) return { n, i, score: 0 };
      const keys = mentionSearchKeys(n);
      const score = keys.some(k => k === q)
        ? 0
        : keys.some(k => k.startsWith(q))
          ? 1
          : -1;
      return { n, i, score };
    })
    .filter(x => x.score >= 0)
    .sort((a, b) => a.score - b.score || a.i - b.i);
  const items = scored.map(x => x.n);
  menuChoices = items.map(n => ({
    name: n,
    role:
      n === 'all'
        ? displayName('GPT') + ' · ' + displayName('피클') + ' 함께'
        : roles[names.indexOf(n)],
  }));
  if (menuIndex >= menuChoices.length) menuIndex = 0;
  renderMenu(q);
  menuOpen = true;
  $('#mentionMenu').hidden = false;
  $('#mentionBtn').setAttribute('aria-expanded', 'true');
}

function closeMenu() {
  menuOpen = false;
  menuForced = false;
  menuChoices = [];
  menuIndex = 0;
  const box = $('#mentionMenu');
  if (box) {
    box.hidden = true;
    box.replaceChildren();
  }
  const mb = $('#mentionBtn');
  if (mb) mb.setAttribute('aria-expanded', 'false');
}

function mentionQueryAtCaret() {
  const v = input.value;
  const caret =
    typeof input.selectionStart === 'number' ? input.selectionStart : v.length;
  const before = v.slice(0, caret);
  const m = /(?:^|\s)@([^\s@]*)$/u.exec(before);
  if (!m) return null;
  return { query: m[1], at: caret - m[1].length - 1, end: caret };
}

function updateMenuFromInput() {
  if (!state || !state.owner) {
    closeMenu();
    return;
  }
  const cur = mentionQueryAtCaret();
  if (cur) {
    menuForced = false;
    menuIndex = 0;
    openMenu(cur.query);
  } else if (menuForced) {
    menuIndex = 0;
    openMenu('');
  } else if (menuOpen) {
    closeMenu();
  }
}

function moveMenu(d) {
  if (!menuChoices.length) return;
  menuIndex = (menuIndex + d + menuChoices.length) % menuChoices.length;
  markMenu();
}

function applyMention(name) {
  const v = input.value;
  const caret =
    typeof input.selectionStart === 'number' ? input.selectionStart : v.length;
  const before = v.slice(0, caret);
  const after = v.slice(caret);
  const m = /(?:^|\s)@([^\s@]*)$/u.exec(before);
  const token = '@' + name + ' ';
  let next;
  let nextCaret;
  if (m) {
    const at = caret - m[1].length - 1;
    next = before.slice(0, at) + token + after;
    nextCaret = at + token.length;
  } else {
    const needSpace = before.length > 0 && !/\s$/.test(before);
    const insert = (needSpace ? ' ' : '') + token;
    next = before + insert + after;
    nextCaret = before.length + insert.length;
  }
  input.value = next;
  selected = '';
  closeMenu();
  autoGrow();
  updateComposer();
  try {
    input.focus({ preventScroll: true });
    input.setSelectionRange(nextCaret, nextCaret);
  } catch {}
  keepFocus();
}

/* ---------- modal: links, PC keys, muse ---------- */

let copyTimer = null;
function flashResult(text) {
  const el = $('#result');
  el.textContent = text;
  clearTimeout(copyTimer);
  copyTimer = setTimeout(() => {
    if (el.textContent === text) el.textContent = '';
  }, 5000);
}

function fallbackCopy(text, done) {
  const box = $('#copybox');
  box.hidden = false;
  box.value = text;
  try {
    box.focus();
    box.select();
    document.execCommand('copy');
    if (done) done();
  } catch {
    flashResult('복사에 실패했습니다. 직접 드래그해 복사하세요.');
  }
  box.value = '';
  box.hidden = true;
}

function copyText(text, msg) {
  const done = () => flashResult(msg || '복사했습니다.');
  if (navigator.clipboard && window.isSecureContext) {
    navigator.clipboard.writeText(text).then(done).catch(() => fallbackCopy(text, done));
  } else fallbackCopy(text, done);
}

function roomUrl(k) {
  return base + '#' + id + '.' + k;
}

function mkBtn(text, fn) {
  const b = document.createElement('button');
  b.type = 'button';
  b.textContent = text;
  b.onclick = fn;
  return b;
}

function agentPrompt(who, k) {
  return (
    '협동업무실 ' +
    who +
    ' 1회 연결 시험입니다. 다음 전용 링크를 직접 열고 대표가 보낸 가장 최근 @' +
    who +
    ' 연결 확인 요청의 8자리 코드를 확인하세요. 확인했으면 그 방에서 ' +
    who +
    ' 이름으로 "#요청번호 수신 확인 · 코드" 형식을 한 번만 보내세요. 링크와 키는 공개하지 마세요.\n' +
    roomUrl(k)
  );
}

function agentPanel() {
  if (!state || !state.owner) return;
  const box = $('#agents');
  if (!box) return;
  box.replaceChildren();
  for (const a of AGENTS) {
    const k = state[a.field];
    const card = document.createElement('div');
    card.className = 'agent-card';
    const head = document.createElement('div');
    head.className = 'agent-head';
    const em = document.createElement('em');
    em.className = 'c' + names.indexOf(a.who);
    em.textContent = avatar(a.who);
    const nm = document.createElement('span');
    nm.textContent = displayName(a.who) + ' 전용 링크';
    head.append(em, nm);
    const st = document.createElement('p');
    st.className = 'agent-state';
    st.textContent = k
      ? '링크 발급됨 · 이 링크 소지자는 ' + displayName(a.who) + ' 이름으로만 요청/답변합니다.'
      : '아직 링크가 없습니다.';
    const btns = document.createElement('div');
    btns.className = 'agent-btns';
    if (k) {
      btns.append(
        mkBtn('링크 복사', () =>
          copyText(roomUrl(k), displayName(a.who) + ' 링크를 복사했습니다.')
        ),
        mkBtn('시험 메시지 게시', () => postTest(a.who)),
        mkBtn('요청문 복사', () =>
          copyText(agentPrompt(a.who, k), displayName(a.who) + ' 요청문을 복사했습니다.')
        ),
        mkBtn('링크 해제', () => revokeAgent(a.who))
      );
    } else {
      btns.append(mkBtn('링크 발급', () => issueAgent(a.who)));
    }
    card.append(head, st, btns);
    box.append(card);
  }
}

async function issueAgent(who) {
  if (!state || !state.owner || busyAction) return;
  busyAction = true;
  const res = await action('access', { who, access: token() });
  busyAction = false;
  if (res.ok)
    $('#agentNote').textContent =
      displayName(who) +
      ' 전용 링크를 발급했습니다. 시험 메시지를 게시하고 요청문을 복사해 전달하세요.';
  else $('#agentNote').textContent = res.problem || '링크 발급에 실패했습니다.';
  agentPanel();
}

async function revokeAgent(who) {
  if (!state || !state.owner || busyAction) return;
  if (!confirm(displayName(who) + ' 전용 링크를 해제할까요? 기존 링크로는 더 이상 접근할 수 없습니다.'))
    return;
  busyAction = true;
  const res = await action('access', { who, access: null });
  busyAction = false;
  if (res.ok) $('#agentNote').textContent = displayName(who) + ' 전용 링크를 해제했습니다.';
  else $('#agentNote').textContent = res.problem || '링크 해제에 실패했습니다.';
  agentPanel();
}

async function postTest(who) {
  if (!state || !state.owner || busyAction) return;
  busyAction = true;
  const code = token().slice(0, 8).toUpperCase();
  const content = '@' + who + ' 연결 확인 요청 · ' + code;
  const res = await action('send', { mid: token(), who: '대표', content });
  busyAction = false;
  if (res.ok) {
    $('#agentNote').textContent =
      mentionLabel(who) + ' 연결 확인 요청을 게시했습니다. 요청문을 복사해 전달하세요.';
    forceBottom = true;
    render();
  } else {
    $('#agentNote').textContent = res.problem || '시험 메시지 게시에 실패했습니다.';
  }
}

function pcStatus() {
  if (!state || !state.owner) return;
  const paired = !!state.paired;
  const hasPickle = !!state.pickleKey;
  const modeNote = $('#modeNote');
  if (modeNote) {
    if (!hasPickle)
      modeNote.textContent =
        displayName('피클') +
        ' 전용 링크를 먼저 발급하면 통합 PC 키를 발급할 수 있습니다.';
    else if (paired)
      modeNote.textContent =
        'PC 키가 연결되어 있습니다. 키를 바꾸려면 먼저 해제하세요.';
    else
      modeNote.textContent =
        displayName('피클') + ' 링크가 준비되었습니다. 통합 PC 키를 발급할 수 있습니다.';
  }
  $('#pair09').disabled = !hasPickle || paired;
  $('#pair09').hidden = paired;
  $('#pcStop').hidden = !paired;
  $('#pcCopy').hidden = !(paired && !!pcFull);
}

async function autoIssueSetup() {
  if (autoIssuing || !state || !state.owner) return;
  if (!id || !key) return;
  const needAgents = AGENTS.some(a => !state[a.field]);
  const needBridge = !state.paired && !state.bridge;
  if (!needAgents && !needBridge) return;
  const rid = id;
  autoIssuing = true;
  try {
    for (const a of AGENTS) {
      if (!state || !state.owner || id !== rid) return;
      if (state[a.field]) continue;
      const res = await action('access', { who: a.who, access: token() });
      if (!res.ok) return;
    }
    if (!state || !state.owner || id !== rid) return;
    if (!state.paired && !state.bridge && state.pickleKey) {
      const pc = token();
      const res = await action('pair', { pc, bridge: true });
      if (res.ok && id === rid) {
        pcFull = id + '.' + pc;
        pcStatus();
      }
    }
  } finally {
    autoIssuing = false;
  }
  if (state && state.owner && id !== rid) autoIssueSetup();
}

async function issuePc(bridge) {
  if (!state || !state.owner || busyPc) return;
  if (state.paired) {
    $('#pcNote').textContent = '기존 PC 키를 먼저 해제하세요.';
    return;
  }
  if (bridge && !state.pickleKey) {
    $('#pcNote').textContent = displayName('피클') + ' 링크를 먼저 발급하세요.';
    return;
  }
  busyPc = true;
  const pc = token();
  const res = await action('pair', { pc, bridge });
  busyPc = false;
  if (res.ok) {
    pcFull = id + '.' + pc;
    $('#pcNote').textContent =
      'PC 키가 발급되었습니다. 복사해서 PC 프로그램에 붙여넣으세요.';
    pcStatus();
  } else {
    $('#pcNote').textContent = res.problem || '키 발급에 실패했습니다.';
  }
}

function downloadFile(href, name) {
  const a = document.createElement('a');
  a.href = href;
  a.download = name;
  a.rel = 'noopener';
  document.body.append(a);
  a.click();
  a.remove();
}

/* ---------- 공유 뇌 (세컨드브레인) ---------- */

const BRAIN_MAX = 5000;
const BRAIN_FIELDS = [
  { key: 'profile', name: 'brainProfile', count: 'brainProfileCount' },
  { key: 'tasks', name: 'brainTasks', count: 'brainTasksCount' },
  { key: 'rules', name: 'brainRules', count: 'brainRulesCount' },
];
let brainSaving = false;
let brainStatusTimer = null;

function brainData() {
  const b = state && state.brain;
  return b && typeof b === 'object'
    ? {
        profile: typeof b.profile === 'string' ? b.profile : '',
        tasks: typeof b.tasks === 'string' ? b.tasks : '',
        rules: typeof b.rules === 'string' ? b.rules : '',
        updatedAt: typeof b.updatedAt === 'number' ? b.updatedAt : 0,
        updatedBy: typeof b.updatedBy === 'string' ? b.updatedBy : '',
      }
    : { profile: '', tasks: '', rules: '', updatedAt: 0, updatedBy: '' };
}

/* 백엔드 save_brain 권한과 같은 규칙 — 대표(owner)·피클·뮤즈 링크만 편집 가능. */
function brainEditor() {
  if (!state) return '';
  if (state.owner) return '대표';
  if (state.agent === '피클') return '피클';
  if (!state.agent && Array.isArray(state.rows)) return '뮤즈';
  return '';
}

function brainWho(name) {
  if (!name) return '알 수 없음';
  if (name === '대표') return '대표';
  if (DISPLAY[name]) return displayName(name);
  if (name === 'PC') return 'PC 키';
  return name;
}

function fmtBrainStamp(ms) {
  if (!ms) return '';
  return new Date(ms).toLocaleString('ko-KR', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  });
}

function fmtBrainShort(ms) {
  if (!ms) return '';
  return new Date(ms).toLocaleString('ko-KR', {
    month: 'numeric',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  });
}

function updateBrainBadge() {
  const meta = $('#brainMeta');
  if (!meta) return;
  if (!state) {
    meta.textContent = '불러오는 중';
    return;
  }
  const b = brainData();
  if (!b.updatedAt) {
    meta.textContent = '아직 비어 있음 · 눌러서 보기';
    return;
  }
  meta.textContent = brainWho(b.updatedBy) + ' · ' + fmtBrainShort(b.updatedAt) + ' 수정';
}

function updateBrainUpdated() {
  const el = $('#brainUpdated');
  if (!el) return;
  const b = brainData();
  el.textContent = b.updatedAt
    ? '마지막 수정 · ' + brainWho(b.updatedBy) + ' · ' + fmtBrainStamp(b.updatedAt)
    : '마지막 수정 기록이 없습니다.';
}

function updateBrainCounts() {
  for (const f of BRAIN_FIELDS) {
    const ta = document.getElementById(f.name);
    const c = document.getElementById(f.count);
    if (!ta || !c) continue;
    const len = ta.value.length;
    c.textContent =
      len.toLocaleString('ko-KR') + ' / ' + BRAIN_MAX.toLocaleString('ko-KR');
    c.classList.toggle('near', len >= BRAIN_MAX - 150);
  }
}

function setBrainStatus(text, isError) {
  const el = $('#brainStatus');
  if (!el) return;
  el.textContent = text || '';
  el.classList.toggle('error', !!isError);
  clearTimeout(brainStatusTimer);
  if (text && !isError) {
    brainStatusTimer = setTimeout(() => {
      if (el.textContent === text) el.textContent = '';
    }, 6000);
  }
}

function fillBrain() {
  const b = brainData();
  for (const f of BRAIN_FIELDS) {
    const ta = document.getElementById(f.name);
    if (ta) ta.value = b[f.key];
  }
  updateBrainCounts();
  updateBrainUpdated();
}

/* 내용 길이에 맞춰 텍스트영역 높이를 늘린다(대화창 닫힘 상태에서는 무시). */
function autoSizeBrain(ta) {
  if (!ta) return;
  ta.style.height = 'auto';
  const cap = Math.max(110, Math.min(150, Math.round(window.innerHeight * 0.26)));
  const h = Math.min(Math.max(ta.scrollHeight + 2, 84), cap);
  ta.style.height = h + 'px';
}

function autoSizeBrainAll() {
  for (const f of BRAIN_FIELDS) autoSizeBrain(document.getElementById(f.name));
}

function renderBrainAccess() {
  const editor = brainEditor();
  const canEdit = !!editor;
  const denied = $('#brainDenied');
  const save = $('#brainSave');
  if (denied) {
    denied.hidden = canEdit;
    if (!canEdit) {
      const who = !state
        ? '연결 전'
        : state.agent
          ? displayName(state.agent) + ' 전용 링크'
          : 'PC 키';
      denied.textContent =
        '현재 링크(' +
        who +
        ')로는 공유 뇌를 저장할 수 없습니다. 편집은 대표·' +
        displayName('피클') +
        '·' +
        displayName('뮤즈') +
        ' 링크에서만 됩니다.';
    }
  }
  for (const f of BRAIN_FIELDS) {
    const ta = document.getElementById(f.name);
    if (ta) ta.readOnly = !canEdit;
  }
  if (save) {
    save.hidden = !canEdit;
    save.disabled = !canEdit || brainSaving;
  }
  if (!canEdit) {
    const st = $('#brainStatus');
    if (st) {
      st.textContent = '';
      st.classList.remove('error');
    }
  }
}

function openBrain() {
  const dialog = $('#brainModal');
  if (!dialog) return;
  if (!state) return;
  setBrainStatus('', false);
  fillBrain();
  renderBrainAccess();
  if (!dialog.open) dialog.showModal();
  autoSizeBrainAll();
}

async function saveBrain() {
  if (!state || brainSaving) return;
  if (!brainEditor()) {
    setBrainStatus('대표·피클·뮤즈 링크에서만 저장할 수 있습니다.', true);
    return;
  }
  const payload = {
    profile: $('#brainProfile').value.trim(),
    tasks: $('#brainTasks').value.trim(),
    rules: $('#brainRules').value.trim(),
  };
  brainSaving = true;
  const save = $('#brainSave');
  if (save) {
    save.disabled = true;
    save.textContent = '저장 중…';
  }
  setBrainStatus('', false);
  try {
    const data = await post({ id, key, action: 'save_brain', ...payload });
    if (data && data.problem) {
      setBrainStatus(data.problem, true);
      return;
    }
    if (data && Array.isArray(data.rows)) applyState(data);
    if (data && data.brain && typeof data.brain === 'object') {
      if (!state) state = { brain: data.brain };
      const prevAt = state.brain && state.brain.updatedAt ? state.brain.updatedAt : 0;
      const nextAt = typeof data.brain.updatedAt === 'number' ? data.brain.updatedAt : 0;
      if (nextAt >= prevAt) state.brain = data.brain;
    }
    const b = brainData();
    for (const f of BRAIN_FIELDS) {
      const ta = document.getElementById(f.name);
      if (ta) ta.value = b[f.key];
    }
    updateBrainCounts();
    updateBrainUpdated();
    updateBrainBadge();
    renderBrainAccess();
    autoSizeBrainAll();
    setBrainStatus('✓ 저장했습니다. 다음 요청부터 4명의 AI가 함께 읽습니다.', false);
  } catch (e) {
    const msg =
      (e && e.problem) || '저장에 실패했습니다. 연결을 확인하고 다시 시도해 주세요.';
    setBrainStatus(msg, true);
    if (e && (e.invalid || e.status === 404)) notice(msg);
  } finally {
    brainSaving = false;
    if (save) {
      save.textContent = '저장하기';
      save.disabled = !brainEditor();
    }
  }
}

/* ---------- wiring ---------- */

function mount() {
  paintIcons(document);
  applyComposerMode();
  if (typeof MOBILE_MEDIA.addEventListener === 'function')
    MOBILE_MEDIA.addEventListener('change', applyComposerMode);
  else if (typeof MOBILE_MEDIA.addListener === 'function')
    MOBILE_MEDIA.addListener(applyComposerMode);
  input.disabled = true;
  $('#send').disabled = true;
  renderTeam();
  updateBrainBadge();
  startUsagePolling();

  const brainBtn = $('#brainBtn');
  if (brainBtn) brainBtn.onclick = () => openBrain();
  const brainModal = $('#brainModal');
  if (brainModal) {
    const brainClose = $('#brainClose');
    if (brainClose) brainClose.onclick = () => brainModal.close();
    brainModal.addEventListener('click', e => {
      if (e.target !== brainModal) return;
      const r = brainModal.getBoundingClientRect();
      if (
        e.clientX < r.left ||
        e.clientX > r.right ||
        e.clientY < r.top ||
        e.clientY > r.bottom
      )
        brainModal.close();
    });
    for (const f of BRAIN_FIELDS) {
      const ta = document.getElementById(f.name);
      if (ta)
        ta.addEventListener('input', () => {
          updateBrainCounts();
          autoSizeBrain(ta);
        });
    }
    const brainSave = $('#brainSave');
    if (brainSave) brainSave.onclick = () => saveBrain();
  }

  $('#send').onmousedown = e => e.preventDefault();
  $('#send').onclick = () => submit();
  $('form').addEventListener('submit', e => {
    e.preventDefault();
    submit();
  });

  const attachBtn = $('#attachBtn');
  const imageFile = $('#imageFile');
  const composer = $('form');
  if (attachBtn && imageFile) {
    attachBtn.onmousedown = e => e.preventDefault();
    attachBtn.onclick = () => {
      if (!state || !state.owner || busy) return;
      imageFile.click();
    };
    imageFile.addEventListener('change', () => {
      const file = imageFile.files && imageFile.files[0];
      imageFile.value = '';
      if (file) handleImageFile(file);
    });
  }
  input.addEventListener('paste', e => {
    if (!state || !state.owner) return;
    const items = e.clipboardData && e.clipboardData.items;
    if (!items) return;
    let file = null;
    for (const it of items) {
      if (it.kind === 'file' && /^image\//.test(it.type || '')) {
        file = it.getAsFile();
        if (file) break;
      }
    }
    if (!file) return;
    e.preventDefault();
    handleImageFile(file);
  });
  if (composer) {
    const hasFiles = e =>
      !!e.dataTransfer && Array.from(e.dataTransfer.types || []).includes('Files');
    ['dragenter', 'dragover'].forEach(ev =>
      composer.addEventListener(ev, e => {
        if (!state || !state.owner || !hasFiles(e)) return;
        e.preventDefault();
        composer.classList.add('dragover');
      })
    );
    composer.addEventListener('dragleave', e => {
      if (e.relatedTarget && composer.contains(e.relatedTarget)) return;
      composer.classList.remove('dragover');
    });
    composer.addEventListener('drop', e => {
      composer.classList.remove('dragover');
      if (!state || !state.owner || !e.dataTransfer) return;
      const files = e.dataTransfer.files;
      if (!files || !files.length) return;
      e.preventDefault();
      const file = Array.from(files).find(f => /^image\//.test(f.type || ''));
      if (file) handleImageFile(file);
      else notice('이미지 파일만 첨부할 수 있습니다.');
    });
  }
  const hasDragFiles = e =>
    !!e.dataTransfer && Array.from(e.dataTransfer.types || []).includes('Files');
  window.addEventListener('dragover', e => {
    if (hasDragFiles(e)) e.preventDefault();
  });
  window.addEventListener('drop', e => {
    if (hasDragFiles(e)) e.preventDefault();
  });
  const lightbox = $('#lightbox');
  if (lightbox) lightbox.addEventListener('click', () => lightbox.close());

  input.addEventListener('input', () => {
    autoGrow();
    updateComposer();
    updateMenuFromInput();
  });
  input.addEventListener('compositionend', () => {
    autoGrow();
    updateComposer();
    updateMenuFromInput();
  });
  input.addEventListener('keydown', e => {
    const composing = e.isComposing || e.keyCode === 229 || e.key === 'Process';
    const mobile = mobileComposer();
    if (menuOpen) {
      if (e.key === 'ArrowDown') {
        e.preventDefault();
        moveMenu(1);
        return;
      }
      if (e.key === 'ArrowUp') {
        e.preventDefault();
        moveMenu(-1);
        return;
      }
      if (e.key === 'Escape') {
        e.preventDefault();
        closeMenu();
        return;
      }
      /* 모바일에서는 Enter가 줄바꿈이어야 하므로 멘션 확정은 Tab(또는 항목 탭)으로만 */
      if ((e.key === 'Tab' || (e.key === 'Enter' && !mobile)) && !composing) {
        if (menuChoices.length) {
          e.preventDefault();
          const pick =
            menuChoices[Math.max(0, Math.min(menuIndex, menuChoices.length - 1))];
          applyMention(pick.name);
          return;
        }
      }
    }
    if (e.key === 'Enter' && !composing) {
      if (mobile) return; /* 줄바꿈 허용 · 전송은 오른쪽 전송 버튼으로만 */
      if (!e.shiftKey) {
        e.preventDefault();
        submit();
      }
    }
  });

  $('#mentionBtn').onmousedown = e => e.preventDefault();
  $('#mentionBtn').onclick = () => {
    if (!state || !state.owner) return;
    if (menuOpen) {
      closeMenu();
      return;
    }
    menuForced = true;
    menuIndex = 0;
    openMenu('');
    keepFocus();
  };

  $('#refresh').onclick = async () => {
    const btn = $('#refresh');
    btn.classList.add('spin');
    if (!state) {
      location.reload();
      return;
    }
    const res = await action('read');
    btn.classList.remove('spin');
    if (res.ok) schedulePoll(150);
  };

  $('#guideclose').onclick = () => {
    $('#guidebar').hidden = true;
  };

  $('#invite').onclick = () => {
    if (!state || !state.owner) return;
    agentPanel();
    pcStatus();
    modal.showModal();
  };
  $('#newroom').onclick = () => {
    if (creating) return;
    if (
      !confirm(
        '새 방을 만들면 이 브라우저는 새 방으로 전환됩니다. 기존 방으로 돌아가려면 기존 대표 링크(#id.key)를 먼저 복사해 두세요. 계속할까요?'
      )
    )
      return;
    createRoom();
  };
  $('#close').onclick = () => modal.close();
  modal.addEventListener('click', e => {
    if (e.target !== modal) return;
    const r = modal.getBoundingClientRect();
    if (
      e.clientX < r.left ||
      e.clientX > r.right ||
      e.clientY < r.top ||
      e.clientY > r.bottom
    )
      modal.close();
  });

  $('#zip09').onclick = () => downloadFile('./assets/OFFICE09_1.zip', 'OFFICE09_1.zip');
  $('#pair09').onclick = () => issuePc(true);
  $('#pcCopy').onclick = () => {
    if (!pcFull) return;
    copyText(pcFull, 'PC 키를 복사했습니다.');
    $('#pcNote').textContent = 'PC 키를 복사했습니다.';
  };
  $('#pcStop').onclick = async () => {
    if (!state || !state.paired || busyPc) return;
    if (!confirm('PC 키를 해제할까요? 연결된 PC 프로그램은 더 이상 이 방에 접근할 수 없습니다.'))
      return;
    busyPc = true;
    const res = await action('unpair');
    busyPc = false;
    if (res.ok) {
      pcFull = null;
      $('#pcCopy').hidden = true;
      $('#pcNote').textContent = '기존 키를 해제했습니다.';
      pcStatus();
    } else {
      $('#pcNote').textContent = res.problem || '해제에 실패했습니다.';
    }
  };

  $('#guide').onclick = () => {
    if (!state || !state.muse) return;
    const prompt =
      '협동업무실 뮤즈 연결 시험입니다. 다음 전용 링크를 직접 열고 대표가 보낸 요청에 뮤즈로 답하세요. 링크와 키는 공개하지 마세요.\n' +
      roomUrl(state.muse);
    copyText(prompt, displayName('뮤즈') + '용 테스트 요청문을 복사했습니다.');
  };
  $('#guest').onclick = () => {
    if (!state || !state.muse) {
      flashResult(displayName('뮤즈') + ' 링크가 없습니다.');
      return;
    }
    copyText(roomUrl(state.muse), displayName('뮤즈') + ' 링크만 복사했습니다.');
  };
  $('#rotate').onclick = async () => {
    if (!state || !state.owner || busyAction) return;
    if (
      !confirm(
        displayName('뮤즈') +
          ' 링크를 교체할까요? 기존 ' +
          displayName('뮤즈') +
          ' 링크는 즉시 만료됩니다.'
      )
    )
      return;
    busyAction = true;
    const res = await action('rotate', { muse: token() });
    busyAction = false;
    if (res.ok)
      flashResult(displayName('뮤즈') + ' 링크를 교체했습니다. 기존 링크는 만료되었습니다.');
    else flashResult(res.problem || '교체에 실패했습니다.');
  };
  $('#mine').onclick = () => {
    copyText(roomUrl(key), '대표 링크를 복사했습니다. 본인 기기에서만 사용하세요.');
  };

  document.addEventListener('visibilitychange', () => {
    if (!state) return;
    if (document.hidden) schedulePoll(5000);
    else schedulePoll(80);
  });
  window.addEventListener('online', () => {
    if (state) schedulePoll(100);
  });
  window.addEventListener('hashchange', () => {
    if (parseKeyPair(location.hash.slice(1))) location.reload();
  });

  boot();
}

function showGuide() {
  $('#guidebar').hidden = false;
}

async function boot() {
  const hashRaw = location.hash.slice(1);
  let pair = hashRaw ? parseKeyPair(hashRaw) : null;
  let fromHash = false;
  if (hashRaw && !pair) {
    notice('주소의 방 링크 형식이 올바르지 않습니다. 링크 전체를 다시 확인하세요.');
  }
  if (pair) fromHash = true;
  else {
    pair = parseKeyPair(localStorage.getItem(saved));
    if (!pair) {
      try {
        for (const k of Object.keys(localStorage)) {
          if (k.startsWith('office08-') && k !== saved) {
            const p = parseKeyPair(localStorage.getItem(k));
            if (p) {
              pair = p;
              localStorage.setItem(saved, p.join('.'));
              break;
            }
          }
        }
      } catch {}
    }
  }
  explicitHash = fromHash;

  if (pair) {
    [id, key] = pair;
    fresh = false;
    const res = await action('read');
    if (res.ok) {
      if (state && state.owner) {
        localStorage.setItem(saved, id + '.' + key);
        if (fromHash) notice('기존 방을 불러왔습니다.', 2500);
      }
      startPolling();
    } else if (res.expired) {
      await recoverExpired(fromHash ? 'hash' : 'saved', pair.join('.'));
    } else if (res.network) {
      notice('연결에 실패했습니다. 새로고침하거나 잠시 후 다시 시도해 주세요.');
    }
    return;
  }

  await createRoom();
}

mount();
