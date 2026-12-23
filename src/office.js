const DEFAULT_API = 'https://office-09-api.carbidelab.workers.dev/api/office';
const TUNNEL_BASE_RE = /^https:\/\/[a-z0-9-]+\.trycloudflare\.com$/i;
let API = DEFAULT_API;
let tunnelApi = '';
let apiResolved = null;
let tunnelCheckedAt = 0;
const TUNNEL_RECHECK_MS = 10000;

/* GitHub Pages 의 ./api-endpoint.json 을 읽어 cloudflared Quick Tunnel 주소를 API 로 쓴다.
   없거나 헬스체크 실패면 기존 Cloudflare Worker 주소로 폴백. */
async function loadTunnelApi() {
  const res = await fetch('./api-endpoint.json?t=' + Date.now(), { cache: 'no-store' });
  if (!res.ok) return '';
  const info = await res.json();
  const base = typeof info.api === 'string' ? info.api.trim().replace(/\/+$/, '') : '';
  if (!TUNNEL_BASE_RE.test(base)) return '';
  const health = await fetch(base + '/api/_healthcheck', { cache: 'no-store' });
  if (!health.ok) return '';
  return base + '/api/office';
}

function resolveApi() {
  if (apiResolved) return apiResolved;
  apiResolved = (async () => {
    try {
      const t = await loadTunnelApi();
      tunnelCheckedAt = Date.now();
      if (t) {
        tunnelApi = t;
        API = t;
      }
    } catch {}
  })();
  return apiResolved;
}

/* 2026-12-20 2회차: PC 재부팅·터널 재발급(구 터널 HTTP 530) 때 같은 페이지 세션에서도
   api-endpoint.json 을 다시 읽어 새 터널 주소로 붙는다. 10초 안의 반복 확인은 건너뛴다. */
async function refreshTunnel() {
  if (Date.now() - tunnelCheckedAt < TUNNEL_RECHECK_MS) return false;
  tunnelCheckedAt = Date.now();
  try {
    const t = await loadTunnelApi();
    if (t && t !== tunnelApi) {
      tunnelApi = t;
      API = t;
      return true;
    }
  } catch {}
  return false;
}

const ICONS = {
  layers:
    '<path d="M12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83z"/><path d="m22 17.65-9.17 4.16a2 2 0 0 1-1.66 0L2 17.65"/><path d="m22 12.65-9.17 4.16a2 2 0 0 1-1.66 0L2 12.65"/>',
  hash: '<line x1="4" x2="20" y1="9" y2="9"/><line x1="4" x2="20" y1="15" y2="15"/><line x1="10" x2="8" y1="3" y2="21"/><line x1="16" x2="14" y1="3" y2="21"/>',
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
  뮤즈: '뮤즈',
  피클: '명곰쿤(피클)',
  GPT: 'GPT',
  Codex: 'GPT',
  Gemini: '제미나이',
};
const AVATAR = {
  뮤즈: '뮤',
  피클: '명',
  GPT: 'G',
  Codex: 'G',
  Gemini: '제',
};
const displayName = n => DISPLAY[n] || n || '';
const avatar = n => AVATAR[n] || (n || '?')[0];
const mentionLabel = n => '@' + displayName(n);
/* 멘션 별칭 — 별칭/표시 이름을 표준 멘션(@뮤즈/@피클/@GPT/@Gemini)으로 해석한다. */
const MENTION_ALIASES = {
  명곰쿤: '피클',
  뮤즈: '뮤즈',
  피클: '피클',
  총괄: '피클',
  지피티: 'GPT',
  gpt: 'GPT',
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

/* ---------- 업무 분담: 담당 역할(접이식 · 기본 접힘) + 작업 상태 ---------- */

const TEAM_ROWS = [
  { key: '뮤즈', label: displayName('뮤즈'), role: roles[names.indexOf('뮤즈')] },
  { key: '피클', label: displayName('피클'), role: roles[names.indexOf('피클')] },
  { key: 'GPT', label: displayName('GPT'), role: roles[names.indexOf('GPT')] },
  { key: 'Gemini', label: displayName('Gemini'), role: roles[names.indexOf('Gemini')] },
];

/* 담당자 카드는 한 번만 만들고(펼침 상태 유지), 1초 티커가 상태 글자만 갱신한다. */
function ensureTeamCards() {
  const team = $('#team');
  if (!team) return null;
  if (team.childElementCount !== TEAM_ROWS.length) {
    team.replaceChildren();
    for (const row of TEAM_ROWS) {
      const card = document.createElement('div');
      card.className = 'team-card sb-none';
      card.dataset.key = row.key;
      const top = document.createElement('div');
      top.className = 'team-top';
      const em = document.createElement('em');
      em.className = 'team-avatar c' + names.indexOf(row.key);
      em.setAttribute('aria-hidden', 'true');
      em.textContent = avatar(row.key);
      const name = document.createElement('span');
      name.className = 'team-name';
      name.textContent = row.label;
      const st = document.createElement('span');
      st.className = 'team-state';
      st.textContent = '대기 중';
      top.append(em, name, st);
      const det = document.createElement('details');
      det.className = 'team-role';
      const sum = document.createElement('summary');
      const openHint = document.createElement('span');
      openHint.className = 'tr-open';
      openHint.textContent = '담당 역할 보기 ▾';
      const closeHint = document.createElement('span');
      closeHint.className = 'tr-close';
      closeHint.textContent = '접기 ▴';
      sum.append(openHint, closeHint);
      const desc = document.createElement('p');
      desc.className = 'team-role-text';
      desc.textContent = row.role;
      det.append(sum, desc);
      det.addEventListener('toggle', () => card.classList.toggle('role-open', det.open));
      card.append(top, det);
      team.append(card);
    }
  }
  return team;
}

function paintTeamStatus() {
  if (document.hidden) return;
  const team = $('#team');
  if (!team || !team.childElementCount) return;
  const hasState = !!(state && Array.isArray(state.rows));
  const rows = hasState ? state.rows : [];
  const now = Date.now();
  for (const card of team.children) {
    const key = card.dataset.key;
    const s = hasState ? agentStatusSnapshot(key, rows, now) : null;
    const kind = s ? s.kind : 'none';
    const cls = 'team-card sb-' + kind + (card.classList.contains('role-open') ? ' role-open' : '');
    if (card.className !== cls) card.className = cls;
    card.title = s ? s.title : displayName(key) + ' · 아직 연결된 방이 없습니다';
    const st = card.querySelector('.team-state');
    const text = s ? s.text : '대기 중';
    if (st && st.textContent !== text) st.textContent = text;
  }
}

function renderTeam() {
  ensureTeamCards();
  paintTeamStatus();
  ensureWorkTicker();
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
/* G3: 터널 장애로 Worker(과거 스냅샷)에 붙어 읽기 전용으로 내려앉은 상태 */
let fallbackMode = false;
let fallbackMeta = null; /* { rev, at } — 폴백 스냅샷의 rev와 마지막 기록 시각 */
const expandedBubbles = new Set(); /* U2: 펼친 긴 답변 키(재렌더에도 유지) */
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
  뮤즈: (r, job) =>
    r.who === '뮤즈' &&
    ((job.mid && r.reply_to === job.mid) || replyMatchesNum(r.content, job.num)),
  피클: (r, job) =>
    r.who === '피클' &&
    ((job.mid && r.reply_to === job.mid) || replyMatchesNum(r.content, job.num)),
  GPT: (r, job) =>
    (r.who === 'GPT' || r.who === 'Codex') &&
    ((job.mid && r.pcReply === job.mid) || replyMatchesNum(r.content, job.num)),
  Gemini: (r, job) =>
    r.who === 'Gemini' &&
    ((job.mid && r.gemReply === job.mid) || replyMatchesNum(r.content, job.num)),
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
/* 응답 직후 5분간은 '✅ 완료 · N초 전'으로 표시하고, 5분이 지나면 '대기 중 · N분 전'으로 전환한다. */
const DONE_FRESH_MS = 5 * 60 * 1000;
const WORKING_LIMIT_S = 120;
const UNCLAIMED_STALL_S = 30;
const MUSE_STALL_S = 90;

function fmtMinSec(totalSec) {
  const s = Math.max(0, Math.floor(totalSec));
  return Math.floor(s / 60) + '분 ' + (s % 60) + '초';
}

/* 작업 경과 실시간 표시용 시계 — 00:14 (분:초) */
function clockText(totalSec) {
  const s = Math.max(0, Math.floor(totalSec));
  const m = Math.floor(s / 60);
  return String(m).padStart(2, '0') + ':' + String(s % 60).padStart(2, '0');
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
  const keys = requestTargetKeys(m);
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
  for (const key of requestTargetKeys(m)) {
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

/* U1: 요청 머리말의 '직접 멘션'만 담당자 판정에 쓴다.
   맨 앞의 #번호·[릴레이]/[총괄] 태그를 건너뛴 뒤 바로 이어지는 @멘션들만 요청 대상으로 본다.
   본문 중간에 인용된 '@뮤즈' 같은 문자열은 요청 대상이 아니다(오탐 제거). */
function headerMentionTargets(content) {
  let rest = String(content || '').replace(/^\s+/, '');
  for (;;) {
    const tag = /^(?:#\d+\s*|\[[^\]\n]{1,80}\]\s*)/u.exec(rest);
    if (!tag) break;
    rest = rest.slice(tag[0].length);
  }
  const out = [];
  for (;;) {
    const mm = /^@([^\s@]+)(?=\s|$)/u.exec(rest);
    if (!mm) break;
    const name = resolveTarget(mm[1]);
    if (!name) break;
    const list = name === 'all' ? BADGE_KEYS : [name];
    for (const k of list) if (!out.includes(k)) out.push(k);
    rest = rest.slice(mm[0].length).replace(/^\s+/, '');
  }
  return out;
}

function requestTargetKeys(m) {
  if (!m || typeof m.content !== 'string') return [];
  return headerMentionTargets(m.content);
}

/* 대표(또는 AI 중계 hop 1)가 이 AI를 부른 요청 메시지인지 — 머리말 직접 멘션만 */
function isRequestRow(m, key) {
  if (!m || typeof m.content !== 'string' || m.who === key) return false;
  if (!(m.who === '대표' || m.hop === 1)) return false;
  return headerMentionTargets(m.content).includes(key);
}

/* U1: state.conn 하트비트로 커넥터 생존 현황 계산 (신선도 기준 180초 — G1과 동일) */
const HEARTBEAT_STALE_MS = 180000;
function connectorHeartbeat(conn, now) {
  if (!conn || typeof conn !== 'object') return null;
  const parts = [];
  let online = 0;
  let latestAt = 0;
  const versions = [];
  for (const key of SB_KEYS) {
    const e = conn[key];
    const at = e ? (typeof e.at === 'number' ? e.at : Number(e.at)) : NaN;
    if (e && e.v && !versions.includes(e.v)) versions.push(e.v);
    if (!Number.isFinite(at) || at <= 0) {
      parts.push(displayName(key) + ' 기록 없음');
      continue;
    }
    const fresh = now - at <= HEARTBEAT_STALE_MS;
    if (fresh) online++;
    if (at > latestAt) latestAt = at;
    parts.push(displayName(key) + ' ' + (fresh ? '' : '⚠ ') + agoText(at, now));
  }
  if (!latestAt) return null;
  return {
    online,
    total: SB_KEYS.length,
    latestAt,
    title: parts.join(' · ') + (versions.length ? ' · v ' + versions.join('/') : ''),
  };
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
    /* 경과 기준: 뮤즈는 요청 도착 시각, 나머지는 커넥터가 집어 간 시각(없으면 요청 시각) */
    const since = key === '뮤즈' || !(claimedAt > 0) ? m.at : claimedAt;
    if (
      !pending ||
      statusRank(st.kind) > statusRank(pending.kind) ||
      (st.kind === pending.kind && m.at < pending.at)
    ) {
      pending = { ...st, at: m.at, claimedAt, since };
    }
  }
  const base = {
    key,
    label: displayName(key),
    reqCount,
    pendingCount,
    lastReplyAt,
    lastClaimAt,
    pendingAt: pending ? pending.since : 0,
  };
  if (pending) {
    const secs = Math.max(0, Math.floor((now - pending.since) / 1000));
    const label =
      pending.kind === 'stalled'
        ? '⚠️ 지연 · ' + clockText(secs)
        : '⏳ 작업 중 · ' + clockText(secs);
    return {
      ...base,
      kind: pending.kind === 'stalled' ? 'stalled' : 'working',
      text: label + (pendingCount > 1 ? ' · ' + pendingCount + '건' : ''),
      title:
        displayName(key) +
        ' · ' +
        pending.title +
        ' · 작업 경과 ' +
        clockText(secs) +
        ' · 대기 중인 요청 ' +
        pendingCount +
        '건',
    };
  }
  if (lastReplyAt) {
    const fresh = now - lastReplyAt < DONE_FRESH_MS;
    if (fresh) {
      return {
        ...base,
        kind: 'done',
        text: '✅ 완료 · ' + agoText(lastReplyAt, now),
        title:
          displayName(key) +
          ' · 응답 완료 ' +
          agoText(lastReplyAt, now) +
          ' · 대기 중인 요청 없음',
      };
    }
    return {
      ...base,
      kind: 'idle',
      text: '대기 중 · ' + agoText(lastReplyAt, now),
      title: displayName(key) + ' · 최근 응답 ' + agoText(lastReplyAt, now) + ' · 대기 중인 요청 없음',
    };
  }
  if (lastClaimAt) {
    return {
      ...base,
      kind: 'idle',
      text: '대기 중 · 수신 ' + agoText(lastClaimAt, now),
      title: displayName(key) + ' · 최근 요청 수신 ' + agoText(lastClaimAt, now) + ' · 대기 중인 요청 없음',
    };
  }
  return {
    ...base,
    kind: 'none',
    text: '대기 중',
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

/* 1초 틱은 이 단일 인터벌 하나만 쓴다 — 상태판(응답 상태)과 담당자 카드의 작업 경과를 함께 갱신.
   ensureWorkTicker() 는 sbTimer 가 없을 때만 만들므로 재렌더가 반복돼도 중복 생성되지 않는다. */
function tickWork() {
  paintStatusBoard();
  paintTeamStatus();
}

function ensureWorkTicker() {
  if (!sbTimer) sbTimer = setInterval(tickWork, 1000);
}

function resetStatusBoard() {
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
  let workingSince = 0;
  let workingAgents = 0;
  let stalled = false;
  for (const chip of box.children) {
    const key = chip.dataset.key;
    const s = agentStatusSnapshot(key, rows, now);
    totalReq += s.reqCount;
    totalPending += s.pendingCount;
    if (s.kind === 'working' || s.kind === 'stalled') working++;
    if (s.pendingCount > 0) {
      workingAgents++;
      if (s.kind === 'stalled') stalled = true;
      if (s.pendingAt && (!workingSince || s.pendingAt < workingSince)) workingSince = s.pendingAt;
    }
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
    if (totalPending > 0 && workingSince) {
      /* 명령 후 응답 대기 중 — 1초마다 경과 시간이 올라간다. 접힌 상태(모바일)에서도 보이게 요약에 표시. */
      const secs = Math.max(0, Math.floor((now - workingSince) / 1000));
      const workText =
        (stalled ? '⚠️ 지연 · ' : '⏳ 작업 중 · ') +
        clockText(secs) +
        (workingAgents > 1 ? ' · ' + workingAgents + '명' : '');
      sum.textContent = compact ? workText : full + ' · ' + workText;
      sum.classList.add('working');
      sum.title = full + ' · ' + workText;
    } else {
      sum.textContent = totalReq
        ? compact
          ? '요청 ' + totalReq + ' · 응답 ' + (totalReq - totalPending) + ' · 대기 ' + totalPending
          : full
        : compact
          ? '요청 없음'
          : full;
      sum.classList.remove('working');
      sum.title = full;
    }
  }
  const conn = $('#sbConnector');
  if (conn) {
    /* U1: state.conn(커넥터 하트비트)을 실제로 읽어 4/4 생존·신선도를 표시.
       conn 기록이 없을 때만 예전의 마지막 요청/응답 시각으로 대체한다. */
    const hb = connectorHeartbeat(state.conn, now);
    if (hb) {
      conn.textContent = compact
        ? '커넥터 ' + hb.online + '/' + hb.total + ' · ' + agoText(hb.latestAt, now)
        : '커넥터 ' + hb.online + '/' + hb.total + ' 온라인 · 하트비트 ' + agoText(hb.latestAt, now);
      conn.title = '커넥터 하트비트 ┃ ' + hb.title;
      conn.classList.toggle(
        'stale',
        hb.online < hb.total || now - hb.latestAt > HEARTBEAT_STALE_MS
      );
    } else {
      const last = connectorLastActivity(rows);
      if (!last) {
        conn.textContent = compact ? '커넥터 기록 없음' : '커넥터 응답 기록 없음';
        conn.title = '커넥터 하트비트 기록이 없습니다.';
        conn.classList.add('stale');
      } else {
        conn.textContent =
          (working ? '처리 중 · ' : '') +
          (compact ? '커넥터 ' : '커넥터 응답 ') +
          agoText(last, now);
        conn.title = '마지막 커넥터 요청/응답 ' + agoText(last, now);
        conn.classList.toggle('stale', now - last > 10 * 60 * 1000);
      }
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
  ensureWorkTicker();
}

/* 화면 레이아웃용 협폭·터치 기준(상태판 접기 등 UI에 사용) */
const MOBILE_MEDIA =
  typeof window.matchMedia === 'function'
    ? window.matchMedia('(max-width: 760px), (pointer: coarse)')
    : { matches: false };
const MAX_INPUT_LINES = 6;
/* 입력창 Enter 규칙: 실제 모바일 기기(모바일 UA 또는 터치 전용 포인터)만 모바일로 판정.
   PC(Windows/macOS)는 창 폭이 650px처럼 좁아져도, 터치 노트북이어도 Enter=전송·Shift+Enter=줄바꿈 유지 */
const isMobileUA = () =>
  !!(navigator.userAgentData && navigator.userAgentData.mobile) ||
  /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent || '');
const mobileComposer = () =>
  isMobileUA() ||
  (typeof window.matchMedia === 'function' &&
    window.matchMedia('(hover: none) and (pointer: coarse)').matches);
/* 한글 IME 조합 키 판별:
   - e.key === 'Process' 또는 실제 Enter가 아닌 keyCode 229: 일반 조합 키 → 무시
   - e.key === 'Enter' + e.isComposing: 조합 확정용 Enter → 전송하지 않고 1회 확정만(줄바꿈 차단)
   - Windows Chrome/Whale에서 조합 직후 Enter(e.key === 'Enter', isComposing false, keyCode 229)는 실제 Enter로 처리 */
const isImeProcessKey = e =>
  e.key === 'Process' || (e.keyCode === 229 && e.key !== 'Enter');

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
  if (fallbackMode) {
    /* G3: 폴백 중에는 쓰기 불가(입력 중인 문안은 그대로 보존) */
    input.disabled = true;
    $('#send').disabled = true;
    const abF = $('#attachBtn');
    if (abF) abF.disabled = true;
    const mbF = $('#mentionBtn');
    if (mbF) mbF.disabled = true;
    const obF = $('#orchBtn');
    if (obF) obF.disabled = true;
    const lpbF = $('#loopBtn');
    if (lpbF) lpbF.disabled = true;
    for (const b of $('#choices').children) b.disabled = true;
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
  showLoopBox(!!state.owner);
  const ob = $('#orchBtn');
  if (ob) ob.hidden = !state.owner;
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

/* ---------- U3: 프로젝트 머리표 분리 · U2: 긴 AI 답변 접기 ---------- */

/* '#N [프로젝트: … | 세션: …]' 머리표를 본문에서 떼어 메타 배지로 옮긴다.
   원문(state.content)은 그대로 두고 화면에 그릴 때만 분리한다. */
const PROJECT_HDR_RE = /^\s*#(\d+)\s*\[프로젝트:\s*([^\]\n]+)\]\s*\n?/u;
function parseProjectHeader(content) {
  const m = PROJECT_HDR_RE.exec(String(content || ''));
  if (!m) return null;
  let project = '';
  let session = '';
  for (const part of m[2].split('|')) {
    const p = part.trim();
    if (/^세션\s*:/.test(p)) session = p.replace(/^세션\s*:\s*/, '').trim();
    else if (/^프로젝트\s*:/.test(p)) project = p.replace(/^프로젝트\s*:\s*/, '').trim();
    else if (!project) project = p;
  }
  return { ref: m[1], project, session, body: String(content).slice(m[0].length) };
}

const LONG_AI_MIN_LINES = 12; /* 표시 줄 수가 이 값 이상인 AI 답변은 기본 접기 */
const LONG_AI_KEY_MAX = 3;
const LONG_AI_KEY_PATTERNS = [
  /^\s*(?:\*\*)?(?:핵심|결론|최종\s*판정|판정)\s*┃/u,
  /^\s*\[(?:통과|수정필요|보류|승인|반려|승인요청|막힘|완료|실패|최종\s*판정|최종\s*검수[^\]\n]*)\]/u,
  /^\s*(?:승인\s*요청|승인\s*필요|막힘|진행\s*불가|중단|보류)\s*[:：┃]/u,
  /\[승인요청\]/u,
];
function isKeyLine(line) {
  return LONG_AI_KEY_PATTERNS.some(re => re.test(line));
}

/* 현재 화면 폭 기준 한 줄에 들어가는 글자 수로 줄바꿈(표시 줄)을 추정한다. */
function visualLineBudget() {
  const feedEl = $('#feed');
  const w = feedEl && feedEl.clientWidth ? feedEl.clientWidth : 360;
  const mobile = MOBILE_MEDIA.matches;
  const bubbleW = Math.max(160, Math.min(720, w * (mobile ? 0.86 : 0.78)) - 28);
  const fs = mobile ? 16 : 15;
  return Math.max(8, Math.floor(bubbleW / (fs * 0.92)));
}
function visualLineCount(text, perLine) {
  let n = 0;
  for (const l of String(text || '').split('\n')) {
    n += Math.max(1, Math.ceil(l.length / perLine));
  }
  return n;
}

function attachBubbleBody(bubble, caption, m) {
  const perLine = visualLineBudget();
  const lines = caption.split('\n');
  const totalVisual = visualLineCount(caption, perLine);
  const longAi = m.who !== '대표' && totalVisual >= LONG_AI_MIN_LINES;
  if (!longAi) {
    bubble.textContent = caption;
    return;
  }
  /* 접힌 12줄 영역 밖으로 밀린 결론·승인·막힘 핵심 줄을 찾아 접힌 상태에서도 노출한다. */
  let used = 0;
  let cut = lines.length;
  for (let i = 0; i < lines.length; i++) {
    const lv = Math.max(1, Math.ceil(lines[i].length / perLine));
    if (used + lv > LONG_AI_MIN_LINES) {
      cut = i;
      break;
    }
    used += lv;
  }
  const keyTexts = [];
  for (let i = cut; i < lines.length && keyTexts.length < LONG_AI_KEY_MAX; i++) {
    const t = lines[i].trim();
    if (t && isKeyLine(t)) keyTexts.push(t);
  }
  const clampLines = Math.max(6, LONG_AI_MIN_LINES - keyTexts.length);
  const clipEl = document.createElement('div');
  clipEl.className = 'bubble-clip';
  clipEl.textContent = caption;
  clipEl.style.setProperty('-webkit-line-clamp', String(clampLines));
  bubble.append(clipEl);
  let keyEl = null;
  if (keyTexts.length) {
    keyEl = document.createElement('div');
    keyEl.className = 'bubble-key';
    const tag = document.createElement('span');
    tag.className = 'bubble-key-tag';
    tag.textContent = '핵심 줄';
    keyEl.append(tag);
    for (const t of keyTexts) {
      const ln = document.createElement('div');
      ln.className = 'bubble-key-line';
      ln.textContent = t;
      keyEl.append(ln);
    }
    bubble.append(keyEl);
  }
  const btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'bubble-toggle';
  bubble.append(btn);
  const key = m.mid || 'n' + m.num;
  const apply = () => {
    const exp = expandedBubbles.has(key);
    bubble.classList.toggle('expanded', exp);
    clipEl.style.setProperty('-webkit-line-clamp', exp ? 'unset' : String(clampLines));
    if (keyEl) keyEl.hidden = exp;
    btn.setAttribute('aria-expanded', String(exp));
    btn.textContent = exp
      ? '접기 ▴'
      : '원문 펼치기 · ' + String(caption.length).toLocaleString('ko-KR') + '자 ▾';
  };
  btn.onmousedown = e => e.preventDefault();
  btn.onclick = e => {
    e.preventDefault();
    e.stopPropagation();
    if (expandedBubbles.has(key)) expandedBubbles.delete(key);
    else expandedBubbles.add(key);
    apply();
  };
  bubble.classList.add('long-ai');
  apply();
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
    const rawContent = typeof m.content === 'string' ? m.content : '';
    const hdr = parseProjectHeader(rawContent);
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
    /* U3: 본문의 '#N [프로젝트: … | 세션: …]' 머리표를 메타 배지로 오린다. */
    if (hdr) {
      const rc = document.createElement('span');
      rc.className = 'hdr-chip hdr-ref';
      rc.textContent = '↩ 업무 #' + hdr.ref;
      rc.title =
        '답변 대상 업무 #' +
        hdr.ref +
        (hdr.project ? ' · 프로젝트: ' + hdr.project : '') +
        (hdr.session ? ' · 세션: ' + hdr.session : '');
      meta.append(rc);
      if (hdr.session) {
        const sc = document.createElement('span');
        sc.className = 'hdr-chip hdr-sess';
        sc.textContent = '세션 ' + hdr.session;
        sc.title = '프로젝트: ' + (hdr.project || '-') + ' · 세션: ' + hdr.session;
        meta.append(sc);
      }
    }
    const latency = latencyFor(m, rows);
    if (latency) {
      const lb = document.createElement('span');
      lb.className = 'latency-badge';
      lb.textContent = latency;
      meta.append(lb);
    }
    if (typeof m.hop === 'number' && m.hop >= 1) {
      const hb = document.createElement('span');
      hb.className = 'hop-badge' + (m.hop > 4 ? ' over' : '');
      hb.textContent = m.hop > 4 ? '릴레이 끝' : '릴레이 ' + m.hop + '/4';
      hb.title =
        m.hop > 4
          ? '릴레이 상한(hop 4)을 넘어 더 이상 다른 AI로 전달되지 않습니다.'
          : 'AI 협업 릴레이 ' + m.hop + '단계 (최대 4단계, [통과]/[DONE]이면 종료)';
      meta.append(hb);
    }
    if (m.orchestrator) {
      const ob = document.createElement('span');
      ob.className = 'orch-badge';
      ob.textContent = '🎯 총괄';
      ob.title = '총괄(명곰쿤·피클)이 역할별로 나눠 위임하는 지시입니다.';
      meta.append(ob);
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
    if (
      state.owner &&
      m.who !== '대표' &&
      typeof m.content === 'string' &&
      m.content.trim().length >= 40
    ) {
      const pinned = (state.artifacts || []).some(a => a.num === m.num);
      const pb = document.createElement('button');
      pb.type = 'button';
      pb.className = 'pin-btn' + (pinned ? ' pinned' : '');
      pb.disabled = pinned || fallbackMode;
      pb.title = pinned ? '결과물함에 담김' : '결과물함에 담기';
      pb.setAttribute('aria-label', pb.title);
      pb.textContent = pinned ? '📌 담김' : '📌 담기';
      pb.onmousedown = e => e.preventDefault();
      pb.onclick = e => {
        e.preventDefault();
        e.stopPropagation();
        pinMessage(m);
      };
      meta.append(pb);
    }
    /* 서버 린터가 AI 답변에 부착한 guardWarn 배열 — 빨간/주황 경고 배지 */
    if (Array.isArray(m.guardWarn) && m.guardWarn.length) {
      const warns = m.guardWarn.map(w => String(w || '').trim()).filter(Boolean);
      if (warns.length) {
        const gw = document.createElement('div');
        gw.className = 'guard-warn';
        gw.setAttribute('role', 'note');
        if (warns.some(w => /010-|\[승인요청\]|금지|위반/.test(w))) gw.classList.add('severe');
        gw.title = '서버 린터가 이 AI 답변에서 규칙 위반 소지를 감지했습니다.';
        const head = document.createElement('span');
        head.className = 'guard-warn-head';
        head.textContent = '⚠️ 규칙 경고';
        const body = document.createElement('span');
        body.className = 'guard-warn-body';
        body.textContent = warns.join(' · ');
        gw.append(head, body);
        box.append(gw);
      }
    }
    const bubble = document.createElement('div');
    bubble.className = 'bubble';
    /* U3: 머리표를 뺀 본문부터 버블이 시작한다. */
    const caption = hdr ? hdr.body : rawContent;
    const hideCaption = !!m.image && caption === '📷';
    if (caption && !hideCaption) attachBubbleBody(bubble, caption, m);
    if (m.image) {
      const img = document.createElement('img');
      img.className = 'msg-img';
      img.src = m.image;
      img.alt = '첨부 사진';
      img.loading = 'lazy';
      img.title = '클릭해서 크게 보기';
      if (caption && !hideCaption) img.classList.add('has-caption');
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
  $('#sync').textContent = (fallbackMode ? '과거 열람(폴백)' : live ? '실시간' : '동기화') + ' · ' + t;
}

/* ---------- G3: 터널 장애 폴백(Worker 과거 스냅샷) 읽기 전용 모드 ---------- */

function snapshotAtOf(data) {
  let at = 0;
  for (const r of (data && data.rows) || []) {
    const t = r && typeof r.at === 'number' ? r.at : Number(r && r.at);
    if (Number.isFinite(t) && t > at) at = t;
  }
  return at || 0;
}

function paintFallbackBanner() {
  const el = $('#fallbackBanner');
  if (!el) return;
  el.hidden = !fallbackMode;
  if (!fallbackMode) return;
  const meta = $('#fallbackMeta');
  if (!meta) return;
  const parts = [];
  if (fallbackMeta && typeof fallbackMeta.rev === 'number') parts.push('스냅샷 rev ' + fallbackMeta.rev);
  if (fallbackMeta && fallbackMeta.at) parts.push('기준 ' + msgTime(fallbackMeta.at));
  parts.push('읽기 전용 · 터널 복구 시 자동 해제');
  meta.textContent = '┃ ' + parts.join(' · ');
}

function applyFallbackUi() {
  const on = fallbackMode;
  document.body.classList.toggle('fallback-on', on);
  paintFallbackBanner();
  if (!state) return;
  if (on) {
    input.disabled = true;
    $('#send').disabled = true;
    const ab = $('#attachBtn');
    if (ab) ab.disabled = true;
    const mb = $('#mentionBtn');
    if (mb) mb.disabled = true;
    const ob = $('#orchBtn');
    if (ob) ob.disabled = true;
    const lpb = $('#loopBtn');
    if (lpb) lpb.disabled = true;
    for (const b of $('#choices').children) b.disabled = true;
    for (const b of document.querySelectorAll('#feed .pin-btn:not(.pinned)')) b.disabled = true;
    const hint = $('#hint');
    if (hint) hint.textContent = '연결 장애 ┃ 과거 데이터 열람 중 · 읽기 전용 (터널 복구 후 쓰기·승인 재개)';
    if ($('#approvalModal') && $('#approvalModal').open) renderApprovals();
  } else {
    input.disabled = false;
    const ab = $('#attachBtn');
    if (ab) ab.disabled = false;
    const mb = $('#mentionBtn');
    if (mb) mb.disabled = false;
    const ob = $('#orchBtn');
    if (ob) ob.disabled = false;
    const lpb = $('#loopBtn');
    if (lpb) lpb.disabled = false;
    for (const b of document.querySelectorAll('#feed .pin-btn:not(.pinned)')) b.disabled = false;
    if ($('#approvalModal') && $('#approvalModal').open) renderApprovals();
    updateComposer();
  }
}

function enterFallback(data) {
  const was = fallbackMode;
  fallbackMode = true;
  if (data && !data.unchanged && typeof data.rev === 'number') {
    fallbackMeta = { rev: data.rev, at: snapshotAtOf(data) };
  }
  if (!was) notice('연결 장애 ┃ 과거 데이터 열람 중 (읽기 전용)', 3500);
  applyFallbackUi();
  if (was) paintFallbackBanner();
}

function exitFallback() {
  if (!fallbackMode) return;
  fallbackMode = false;
  fallbackMeta = null;
  applyFallbackUi();
  notice('터널 연결이 복구되었습니다. 최신 상태로 다시 동기화합니다.', 3000);
}

function resetFallback() {
  fallbackMode = false;
  fallbackMeta = null;
  document.body.classList.remove('fallback-on');
  const el = $('#fallbackBanner');
  if (el) el.hidden = true;
}

function applyState(data) {
  if (data && data.unchanged) {
    live = true;
    touchSync();
    return;
  }
  const first = !state;
  /* G3: 폴백(Worker 스냅샷)으로 내려앉을 땐 rev가 더 낮아도 그 스냅샷을 화면에 보여 준다. */
  const acceptOlder = fallbackMode && !!state && typeof data.rev === 'number' && data.rev < state.rev;
  if (!state || data.rev > state.rev || acceptOlder) {
    state = data;
    if (state.owner) {
      agentPanel();
      pcStatus();
      showLoopBox(true);
    } else {
      $('#invite').hidden = true;
      $('#mentionBtn').hidden = true;
      showLoopBox(false);
      const ab = $('#attachBtn');
      if (ab) ab.hidden = true;
    }
    renderTeam();
    updateBrainBadge();
    updateArtBadge();
    updateApprBadge();
    renderStatusBoard();
    if (first) {
      if (state.owner) localStorage.setItem(saved, id + '.' + key);
      input.disabled = false;
      choices();
    }
    render();
    if (state.owner) autoIssueSetup();
    if (fallbackMode) applyFallbackUi();
  }
  live = true;
  touchSync();
}

async function post(body) {
  await resolveApi();
  const sendTo = target =>
    fetch(target, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
      cache: 'no-store',
    });
  const attempt = async target => {
    try {
      const r = await sendTo(target);
      const t = await r.text();
      return { r, t, target };
    } catch (e) {
      return null;
    }
  };
  const unusable = o =>
    !o || !o.r.ok || !(o.r.headers.get('content-type') || '').toLowerCase().includes('application/json');
  const tryUsable = async target => {
    const o = await attempt(target);
    return unusable(o) ? null : o;
  };

  let out = null;
  if (fallbackMode) {
    /* G3: 폴백 중엔 10초 스로틀로 터널 복구를 먼저 시도하고, 안 되면 Worker 스냅샷으로 읽기만 한다. */
    if (Date.now() - tunnelCheckedAt >= TUNNEL_RECHECK_MS) {
      tunnelCheckedAt = Date.now();
      let t = '';
      try {
        t = await loadTunnelApi();
      } catch {}
      if (t) {
        const ok = await tryUsable(t);
        if (ok) {
          tunnelApi = t;
          API = t;
          out = ok;
        }
      }
    }
    if (!out) out = await attempt(DEFAULT_API);
  } else {
    out = await tryUsable(API);
    if (!out) {
      if (tunnelApi && API === tunnelApi) {
        if (await refreshTunnel()) out = await tryUsable(tunnelApi);
        if (!out) {
          API = DEFAULT_API;
          tunnelApi = '';
          out = await attempt(API);
        }
      } else if (await refreshTunnel()) {
        out = await tryUsable(tunnelApi);
      }
    }
  }
  if (!out) throw new Error('network');
  const res = out.r;
  let data = null;
  try {
    data = JSON.parse(out.t);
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
  /* G3: 응답 출처가 Worker(과거 스냅샷)면 읽기 전용 폴백, 터널이면 자동 해제 */
  if (out.target === DEFAULT_API) enterFallback(data);
  else if (fallbackMode) exitFallback();
  return data;
}

const READ_ONLY_ACTS = new Set(['read', 'artifacts', 'wiki']);

async function action(act, extra = {}, opts = {}) {
  /* G3: 폴백(과거 데이터 열람 중) 중에는 쓰기·승인·재실행을 서버로 보내지 않는다. */
  if (fallbackMode && !READ_ONLY_ACTS.has(act)) {
    notice('연결 장애 ┃ 과거 데이터 열람 중에는 실행할 수 없습니다. 터널 복구 후 다시 시도해 주세요.', 3500);
    return { ok: false, blocked: true };
  }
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
  resetFallback();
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
  const artBtnOff = $('#artBtn');
  if (artBtnOff) artBtnOff.hidden = true;
  const apprBtnOff = $('#apprBtn');
  if (apprBtnOff) apprBtnOff.hidden = true;
  const orchBtnOff = $('#orchBtn');
  if (orchBtnOff) orchBtnOff.hidden = true;
  showLoopBox(false);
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
  resetFallback();
  clearTimeout(pollTimer);
  pollTimer = null;
  state = null;
  input.disabled = true;
  $('#send').disabled = true;
  $('#invite').hidden = true;
  $('#mentionBtn').hidden = true;
  const abC = $('#artBtn');
  if (abC) abC.hidden = true;
  const obC = $('#orchBtn');
  if (obC) obC.hidden = true;
  showLoopBox(false);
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
  resetFallback();
  clearTimeout(pollTimer);
  pollTimer = null;
  state = null;
  input.disabled = true;
  $('#send').disabled = true;
  $('#invite').hidden = true;
  $('#mentionBtn').hidden = true;
  const abR = $('#artBtn');
  if (abR) abR.hidden = true;
  const obR = $('#orchBtn');
  if (obR) obR.hidden = true;
  showLoopBox(false);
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
  return document.hidden ? 15000 : 3000;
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
  const res = await action(
    'read',
    state && typeof state.rev === 'number' ? { since: state.rev } : {},
    { quiet: true }
  );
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
    $('#sync').textContent = fallbackMode ? '과거 열람 · 재연결 중…' : '재연결 중…';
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
  if (!state || busy) return false;
  if (fallbackMode) {
    notice('연결 장애 ┃ 과거 데이터 열람 중에는 전송할 수 없습니다. 터널 복구 후 다시 시도해 주세요.', 3500);
    return false;
  }
  if (menuOpen) closeMenu();
  const hadOrch = /(^|\s)@총괄(?=\s|$)/u.test(input.value);
  const content = withOrchTag(
    normalizeMentions(message(input.value, selected, !!pendingImage)),
    hadOrch
  );
  if (!content.trim()) {
    updateComposer();
    return false;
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
    return true;
  }
  if (res.expired) {
    const dead = id + '.' + key;
    await recoverExpired(explicitHash ? 'hash' : 'saved', dead);
  } else {
    updateComposer();
    keepFocus();
  }
  return false;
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

/* ---------- 📘 작업 사용설명서 (사이드바 접기/펼치기 · 원클릭 복사, 2026-12-22) ---------- */
function copyManual(text) {
  if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text);
  return new Promise((resolve, reject) => {
    const ta = document.createElement('textarea');
    ta.value = text;
    ta.setAttribute('readonly', '');
    ta.style.cssText = 'position:fixed;top:0;left:0;opacity:0;pointer-events:none';
    document.body.appendChild(ta);
    ta.select();
    let ok = false;
    try {
      ok = document.execCommand('copy');
    } catch {}
    ta.remove();
    if (ok) resolve();
    else reject(new Error('copy failed'));
  });
}

function wireWorkManual() {
  const manual = $('#workManual');
  if (!manual) return;
  manual.addEventListener('click', e => {
    const btn = e.target.closest('.wm-copy-btn');
    if (!btn || !manual.contains(btn)) return;
    const text = btn.dataset.copy || '';
    if (!text) return;
    const label = btn.dataset.label || btn.textContent.trim() || '복사';
    btn.dataset.label = label;
    const restore = (cls, msg) => {
      btn.textContent = msg;
      btn.classList.add(cls);
      clearTimeout(btn._wmTimer);
      btn._wmTimer = setTimeout(() => {
        btn.textContent = label;
        btn.classList.remove(cls);
      }, 1600);
    };
    copyManual(text)
      .then(() => restore('done', '복사됨 ✓'))
      .catch(() => restore('fail', '복사 실패'));
  });
}

/* ---------- ⚡ 정기 고도화 루프 (사이드바 원클릭 전송, 2026-12-23) ---------- */
const LOOP_PROMPT = `@피클 [정기 고도화 루프]
전원(GPT·제미나이·뮤즈·가족 피클 2명) 1:1 분리 발제로 아래 2개만 심도 있게 토론해.

1) 업무방 고도화·최적화·속도 향상 (이미 적용된 건 재제안 금지, 실측 로그 근거로 병목 TOP 3만)
2) 당근카페 1·2호점 수익 향상 (인정 멤버 50명·Lv.3·28일 5만 원 방어선 기준, 어뷰징 금지선 준수·현실 가능한 안만)

규칙:
- 추정은 '추정', 확인 안 된 건 '미확인'으로 구분
- 명곰쿤이 종합안 만들고 GPT가 최종 검수([통과]/[조건부 통과]/[보류])
- GPT [통과] 항목 중 되돌리기 쉬운·코드 안전·리스크 낮은 실용안만 명곰쿤이 즉시 실행하고 테스트 후 보고
- 삭제·결제·계정 변경·외부 발송은 실행하지 말고 승인만 요청`;
const LOOP_COOLDOWN_MS = 3000;
let loopGuardUntil = 0;
let loopBusy = false;

function paintLoopBtn(mode) {
  const btn = $('#loopBtn');
  if (!btn) return;
  const ico = btn.querySelector('.loop-ico');
  const txt = btn.querySelector('.loop-txt');
  btn.classList.toggle('busy', mode === 'busy');
  btn.classList.toggle('done', mode === 'done' || mode === 'cool');
  btn.classList.toggle('cool', mode === 'cool');
  if (!ico || !txt) return;
  if (mode === 'busy') {
    ico.textContent = '⏳';
    txt.textContent = '전송 중…';
  } else if (mode === 'done' || mode === 'cool') {
    ico.textContent = '✅';
    txt.textContent = '전송됨';
  } else {
    ico.textContent = '⚡';
    const full = document.createElement('span');
    full.className = 'loop-full';
    full.textContent = '정기 ';
    txt.replaceChildren(full, document.createTextNode('고도화 루프'));
  }
}

async function runLoop() {
  if (!state || !state.owner || loopBusy) return;
  const btn = $('#loopBtn');
  if (!btn) return;
  if (fallbackMode) {
    notice('연결 장애 ┃ 과거 데이터 열람 중에는 전송할 수 없습니다. 터널 복구 후 다시 시도해 주세요.', 3000);
    return;
  }
  const now = Date.now();
  if (now < loopGuardUntil) {
    notice(
      '정기 고도화 루프는 방금 전송했습니다. ' +
        Math.ceil((loopGuardUntil - now) / 1000) +
        '초 후 다시 누를 수 있습니다.',
      1800
    );
    return;
  }
  if (busy) {
    notice('전송 중입니다. 잠시 후 다시 시도해 주세요.', 1800);
    return;
  }
  /* 3초 중복 클릭 쿨다운 가드: 첫 클릭 시각 기준으로 잠그고, 실패하면 즉시 해제한다. */
  loopGuardUntil = now + LOOP_COOLDOWN_MS;
  loopBusy = true;
  clearTimeout(btn._loopTimer);
  paintLoopBtn('busy');
  if (menuOpen) closeMenu();
  input.value = LOOP_PROMPT;
  selected = '';
  autoGrow();
  updateComposer();
  updateMenuFromInput();
  const ok = await submit();
  loopBusy = false;
  if (ok) {
    paintLoopBtn('done');
    notice('⚡ 정기 고도화 루프 지시문을 전송했습니다.', 2500);
    const restore = () => {
      const left = loopGuardUntil - Date.now();
      if (left > 0) {
        paintLoopBtn('cool');
        btn._loopTimer = setTimeout(restore, left);
      } else if (!loopBusy) {
        paintLoopBtn('idle');
      }
    };
    btn._loopTimer = setTimeout(restore, 1200);
  } else {
    loopGuardUntil = 0;
    paintLoopBtn('idle');
  }
}

function wireLoop() {
  const btn = $('#loopBtn');
  const cp = $('#loopCopy');
  if (btn) btn.onclick = () => runLoop();
  if (cp)
    cp.onclick = () => {
      if (!state || !state.owner) return;
      copyManual(LOOP_PROMPT)
        .then(() => {
          cp.textContent = '✓';
          cp.classList.add('done');
          notice('⚡ 정기 고도화 루프 지시문을 복사했습니다.', 2000);
          clearTimeout(cp._loopTimer);
          cp._loopTimer = setTimeout(() => {
            cp.textContent = '📋';
            cp.classList.remove('done');
          }, 1500);
        })
        .catch(() => notice('복사에 실패했습니다. 직접 드래그해 복사하세요.', 2000));
    };
}

function showLoopBox(on) {
  const box = $('#loopBox');
  if (box) box.hidden = !on;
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
  setModalTab('brain');
  const dd = $('#decDate');
  if (dd && !dd.value) dd.value = todayStr();
  renderDecisions();
  updateModalBadges();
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

/* ---------- 결과물함(Artifacts) ---------- */

let artFull = [];
let artSeq = 0;
let artStatusTimer = null;
let decStatusTimer = null;
let wikiStatusTimer = null;
let wikiFull = [];
let wikiSelId = null;
let wikiDraftTopic = '';
let wikiLoading = false;

function updateModalBadges() {
  const dc = $('#decCount');
  const wc = $('#wikiCount');
  if (dc) dc.textContent = String((state && state.decisions && state.decisions.length) || 0);
  if (wc) wc.textContent = String((state && state.wiki && state.wiki.length) || 0);
}

function updateArtBadge() {
  const btn = $('#artBtn');
  const cnt = $('#artCount');
  if (btn) btn.hidden = !state;
  if (cnt) cnt.textContent = String((state && state.artifacts && state.artifacts.length) || 0);
  updateModalBadges();
  updateApprBadge();
}

function withOrchTag(content, hadOrch) {
  if (!hadOrch || /\[총괄\]/.test(content)) return content;
  const m = /^(@\S+\s+)/u.exec(content);
  return m ? m[1] + '[총괄] ' + content.slice(m[1].length) : '[총괄] ' + content;
}

function setModalStatus(selector, timerKey, text, isError) {
  const el = $(selector);
  if (!el) return;
  el.textContent = text || '';
  el.classList.toggle('error', !!isError);
  const key = '__st_' + timerKey;
  if (setModalStatus[key]) clearTimeout(setModalStatus[key]);
  if (text && !isError) {
    setModalStatus[key] = setTimeout(() => {
      if (el.textContent === text) el.textContent = '';
    }, 3500);
  }
}
const setArtStatus = (t, e) => setModalStatus('#artStatus', 'art', t, e);
const setDecStatus = (t, e) => setModalStatus('#decStatus', 'dec', t, e);
const setWikiStatus = (t, e) => setModalStatus('#wikiStatus', 'wiki', t, e);

function artifactTitleOf(text) {
  const clean = String(text || '')
    .replace(/^#\d+\s+/, '')
    .replace(/\[산출물\]|#결과물/gi, '')
    .replace(/^#+\s*/gm, '')
    .trim();
  const first = clean.split(/\r?\n/).map(s => s.trim()).find(Boolean) || '결과물';
  return first.replace(/\s+/g, ' ').slice(0, 70);
}

function isArtifactCandidate(m) {
  if (!m || typeof m.content !== 'string') return false;
  const c = m.content;
  if (c.trim().length < 120) return false;
  if (/^\s*(?:#\d+\s+)?\[(?:검수요청|검수|통과|반려|수정필요)\]/.test(c)) return false;
  if (/```/.test(c)) return true;
  if (/^\s*(?:#\d+\s+)?\[(?:완성|최종|요약|보고서|초안)\]/.test(c)) return true;
  if (m.who === '대표') return false;
  return c.length >= 400;
}

function artWhoLabel(who) {
  return who === '대표' ? '대표' : displayName(who) || who || '';
}

function renderArtifactList() {
  const list = $('#artList');
  const cand = $('#artCand');
  if (!list || !cand) return;
  const metas = (state && state.artifacts) || [];
  const fullById = {};
  for (const a of artFull) fullById[a.id] = a;
  list.replaceChildren();
  const items = [...metas].sort((a, b) => (b.at || 0) - (a.at || 0));
  if (!items.length) {
    const e = document.createElement('p');
    e.className = 'art-empty';
    e.textContent =
      '아직 저장된 결과물이 없습니다. AI 답변에 [산출물] 태그를 붙이면 자동 저장되고, 메시지의 📌 담기로 직접 담을 수 있습니다.';
    list.append(e);
  }
  for (const meta of items) {
    const full = fullById[meta.id];
    const card = document.createElement('div');
    card.className = 'art-card';
    card.dataset.id = meta.id;
    const head = document.createElement('div');
    head.className = 'art-head';
    const title = document.createElement('b');
    title.className = 'art-title';
    title.textContent = meta.title || '결과물';
    const who = document.createElement('span');
    who.className = 'art-who';
    who.textContent = artWhoLabel(meta.who);
    head.append(title, who);
    const mline = document.createElement('div');
    mline.className = 'art-meta';
    mline.textContent =
      (meta.num ? '#' + meta.num + ' · ' : '') +
      (meta.at ? msgTime(meta.at) : '') +
      ' · ' +
      Number(meta.chars || 0).toLocaleString('ko-KR') +
      '자';
    const body = document.createElement('pre');
    body.className = 'art-body collapsed';
    body.textContent = full ? full.content : '불러오는 중…';
    const actions = document.createElement('div');
    actions.className = 'art-actions';
    const copy = document.createElement('button');
    copy.type = 'button';
    copy.textContent = '복사';
    copy.onclick = () => copyArtifact(full ? full.content : '', meta);
    const toggle = document.createElement('button');
    toggle.type = 'button';
    toggle.textContent = '펼치기';
    toggle.onclick = () => {
      const col = body.classList.toggle('collapsed');
      toggle.textContent = col ? '펼치기' : '접기';
    };
    if (state && state.owner) {
      const reuse = document.createElement('button');
      reuse.type = 'button';
      reuse.className = 'reuse';
      reuse.textContent = '✏️ 수정 지시';
      reuse.title = '이 결과물의 수정 지시를 입력창에 채웁니다';
      reuse.onclick = () => reuseArtifact(meta);
      actions.append(reuse);
    }
    actions.append(copy, toggle);
    if (state && state.owner) {
      const del = document.createElement('button');
      del.type = 'button';
      del.className = 'danger';
      del.textContent = '삭제';
      del.onclick = () => deleteArtifact(meta.id);
      actions.append(del);
    }
    card.append(head, mline, body, actions);
    list.append(card);
  }
  cand.replaceChildren();
  const savedNums = new Set(metas.map(a => a.num).filter(n => typeof n === 'number'));
  const rows = (state && state.rows) || [];
  const cands = rows
    .filter(m => !savedNums.has(m.num) && isArtifactCandidate(m))
    .sort((a, b) => b.num - a.num);
  if (!cands.length) {
    const e = document.createElement('p');
    e.className = 'art-empty';
    e.textContent = '감지된 후보가 없습니다.';
    cand.append(e);
  }
  for (const m of cands) {
    const card = document.createElement('div');
    card.className = 'art-card cand';
    const head = document.createElement('div');
    head.className = 'art-head';
    const title = document.createElement('b');
    title.className = 'art-title';
    title.textContent = artifactTitleOf(m.content);
    const who = document.createElement('span');
    who.className = 'art-who';
    who.textContent = artWhoLabel(m.who);
    head.append(title, who);
    const mline = document.createElement('div');
    mline.className = 'art-meta';
    mline.textContent =
      '#' + m.num + ' · ' + msgTime(m.at) + ' · ' + Number((m.content || '').length).toLocaleString('ko-KR') + '자';
    const prev = document.createElement('pre');
    prev.className = 'art-body collapsed';
    prev.textContent = m.content;
    const actions = document.createElement('div');
    actions.className = 'art-actions';
    const add = document.createElement('button');
    add.type = 'button';
    add.textContent = '📌 결과물함에 담기';
    add.onclick = () => pinMessage(m);
    const toggle = document.createElement('button');
    toggle.type = 'button';
    toggle.textContent = '펼치기';
    toggle.onclick = () => {
      const col = prev.classList.toggle('collapsed');
      toggle.textContent = col ? '펼치기' : '접기';
    };
    actions.append(add, toggle);
    card.append(head, mline, prev, actions);
    cand.append(card);
  }
}

function copyArtifact(text, meta) {
  if (!text) return;
  const done = () => setArtStatus('복사했습니다 · ' + (meta.title || '결과물'));
  if (navigator.clipboard && window.isSecureContext) {
    navigator.clipboard.writeText(text).then(done).catch(() => fallbackCopy(text, done));
  } else fallbackCopy(text, done);
}

function reuseArtifact(meta) {
  if (!state || !state.owner || !meta) return;
  const dlg = $('#artifactModal');
  if (dlg && dlg.open) dlg.close();
  const title = String(meta.title || '결과물').replace(/\s+/g, ' ').slice(0, 40);
  const ref = meta.num ? '#' + meta.num + ' ' : '';
  input.value = '@피클 ' + ref + '결과물 「' + title + '」 수정 지시: ';
  autoGrow();
  updateComposer();
  updateMenuFromInput();
  keepFocus(true);
  notice('수정 지시를 입력창에 채웠습니다. 이어서 요청을 쓰세요.', 3000);
}

async function loadArtifacts() {
  if (!state) return;
  renderArtifactList();
  const seq = ++artSeq;
  const res = await action('artifacts', {}, { quiet: true });
  if (seq === artSeq && res.ok && res.data && Array.isArray(res.data.artifacts)) {
    artFull = res.data.artifacts;
    renderArtifactList();
  }
}

function openArtifacts() {
  if (!state) return;
  const dlg = $('#artifactModal');
  if (!dlg) return;
  artFull = [];
  if (!dlg.open) dlg.showModal();
  setArtStatus('');
  loadArtifacts();
}

async function pinMessage(m) {
  if (!state || !state.owner || busy) return;
  if (fallbackMode) {
    notice('연결 장애 ┃ 과거 데이터 열람 중에는 결과물함에 담을 수 없습니다.', 3000);
    return;
  }
  if (!m || typeof m.content !== 'string' || !m.content.trim()) return;
  busy = true;
  const res = await action('artifact', {
    aid: 'm-' + m.mid,
    title: artifactTitleOf(m.content),
    content: m.content,
    num: m.num,
    who: m.who,
  });
  busy = false;
  if (res.ok) {
    setArtStatus('📌 결과물함에 담았습니다.');
    notice('결과물함에 담았습니다.', 2500);
    if ($('#artifactModal') && $('#artifactModal').open) loadArtifacts();
    render();
  }
  updateComposer();
}

async function deleteArtifact(aid) {
  if (!state || !state.owner || !aid) return;
  if (!confirm('이 결과물을 결과물함에서 삭제할까요?')) return;
  const res = await action('delete_artifact', { aid });
  if (res.ok) {
    setArtStatus('삭제했습니다.');
    await loadArtifacts();
  }
}

/* ---------- 승인 게이트함(Approval Gate) ---------- */

function pendingApprovals() {
  return ((state && state.approvals) || []).filter(a => a.status === 'pending');
}

function updateApprBadge() {
  const btn = $('#apprBtn');
  const cnt = $('#apprCount');
  const list = (state && state.approvals) || [];
  if (btn) btn.hidden = !state || !state.owner || !list.length;
  if (cnt) cnt.textContent = String(pendingApprovals().length);
}

function approvalMention(who) {
  if (who === 'Codex' || who === 'PC' || who === 'GPT') return '@GPT';
  if (who === 'Gemini') return '@Gemini';
  if (who === '뮤즈') return '@뮤즈';
  return '@피클';
}

function approvalWhoLabel(who) {
  return who === 'Codex' || who === 'PC' ? displayName('GPT') : displayName(who) || who || '';
}

function renderApprovals() {
  const box = $('#apprList');
  if (!box) return;
  const items = ((state && state.approvals) || [])
    .slice()
    .sort((a, b) => {
      const pa = a.status === 'pending' ? 0 : 1;
      const pb = b.status === 'pending' ? 0 : 1;
      return pa - pb || (b.createdAt || 0) - (a.createdAt || 0);
    });
  box.replaceChildren();
  if (!items.length) {
    const e = document.createElement('p');
    e.className = 'art-empty';
    e.textContent =
      '대기 중인 승인 요청이 없습니다. AI가 [승인요청] 태그로 메시지를 올리면 여기에 쌓입니다.';
    box.append(e);
    return;
  }
  const label = { pending: '대기', approved: '승인됨', rejected: '반려됨' };
  for (const a of items) {
    const card = document.createElement('div');
    card.className = 'art-card appr-card';
    const head = document.createElement('div');
    head.className = 'art-head';
    const title = document.createElement('b');
    title.className = 'art-title';
    title.textContent = a.title || '(제목 없음)';
    const who = document.createElement('span');
    who.className = 'art-who';
    who.textContent = approvalWhoLabel(a.who);
    const st = document.createElement('span');
    st.className = 'appr-state ' + (a.status || 'pending');
    st.textContent = label[a.status] || a.status || '대기';
    head.append(title, who, st);
    const mline = document.createElement('div');
    mline.className = 'art-meta';
    mline.textContent =
      (a.num ? '#' + a.num + ' · ' : '') +
      (a.createdAt ? msgTime(a.createdAt) : '') +
      (a.decidedAt ? ' · 결정 ' + msgTime(a.decidedAt) : '');
    card.append(head, mline);
    if (state && state.owner && a.status === 'pending') {
      const acts = document.createElement('div');
      acts.className = 'appr-actions';
      const ok = document.createElement('button');
      ok.type = 'button';
      ok.className = 'approve';
      ok.textContent = '승인';
      ok.disabled = fallbackMode;
      ok.title = fallbackMode ? '연결 장애 중에는 승인할 수 없습니다.' : '';
      ok.onclick = () => decideApproval(a, 'approved');
      const no = document.createElement('button');
      no.type = 'button';
      no.className = 'reject';
      no.textContent = '반려';
      no.disabled = fallbackMode;
      no.title = fallbackMode ? '연결 장애 중에는 반려할 수 없습니다.' : '';
      no.onclick = () => decideApproval(a, 'rejected');
      acts.append(ok, no);
      card.append(acts);
    }
    box.append(card);
  }
}

function openApprovals() {
  if (!state || !state.owner) return;
  const dlg = $('#approvalModal');
  if (!dlg) return;
  const st = $('#apprStatus');
  if (st) st.textContent = '';
  renderApprovals();
  if (!dlg.open) dlg.showModal();
}

async function decideApproval(a, decision) {
  if (!state || !state.owner || !a || busy) return;
  if (fallbackMode) {
    notice('연결 장애 ┃ 과거 데이터 열람 중에는 승인·반려할 수 없습니다. 터널 복구 후 다시 시도해 주세요.', 3500);
    return;
  }
  let reason = '';
  if (decision === 'rejected') {
    const r = prompt('반려 사유를 입력하세요. (선택)', '추가 확인 필요');
    if (r === null) return;
    reason = r.trim().slice(0, 200);
  }
  busy = true;
  const res = await action('approval_decide', { aid: a.id, decision });
  if (res.ok) {
    const mention = approvalMention(a.who);
    const tag = decision === 'approved' ? '[승인]' : '[반려]';
    const text =
      mention + ' ' + tag + ' #' + a.num + ' ' +
      (decision === 'approved'
        ? '승인합니다. 진행해 주세요.'
        : '반려합니다. 사유: ' + (reason || '추가 확인 필요'));
    const sent = await action('send', { mid: token(), who: '대표', content: text.slice(0, 3000) });
    busy = false;
    if (sent.ok) {
      const st = $('#apprStatus');
      if (st) {
        st.textContent =
          (decision === 'approved' ? '✓ 승인했습니다.' : '✓ 반려했습니다.') + ' ' + mention + '에게 알렸습니다.';
        st.classList.remove('error');
      }
      notice(
        (decision === 'approved' ? '승인' : '반려') + ' 처리했습니다. ' + mention + '에게 전달합니다.',
        3000
      );
      renderApprovals();
      forceBottom = true;
      render();
      schedulePoll(120);
    }
  } else {
    busy = false;
    const st = $('#apprStatus');
    if (st) {
      st.textContent = res.problem || '승인 처리에 실패했습니다.';
      st.classList.add('error');
    }
  }
  updateComposer();
}

/* ---------- 공유 뇌 모달 탭: 결정 기록 · 분야별 위키 ---------- */

function todayStr() {
  const d = new Date();
  const p = n => String(n).padStart(2, '0');
  return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate());
}

function setModalTab(tab) {
  for (const b of document.querySelectorAll('#brainModal .modal-tab')) {
    const on = b.dataset.tab === tab;
    b.classList.toggle('active', on);
    b.setAttribute('aria-selected', String(on));
  }
  const map = { brain: '#brainPane', decision: '#decisionPane', wiki: '#wikiPane' };
  for (const [k, sel] of Object.entries(map)) {
    const el = $(sel);
    if (el) el.hidden = k !== tab;
  }
  if (tab === 'decision') renderDecisions();
  if (tab === 'wiki') {
    wikiFull = [];
    wikiSelId = null;
    wikiDraftTopic = '';
    loadWiki();
  }
  const bm = $('#brainModal');
  if (bm) bm.scrollTop = 0;
}

function renderDecisions() {
  const box = $('#decList');
  if (!box) return;
  const canEdit = !!brainEditor();
  const list = ((state && state.decisions) || [])
    .slice()
    .sort((a, b) => (b.date || '').localeCompare(a.date || '') || (b.at || 0) - (a.at || 0));
  box.replaceChildren();
  if (!list.length) {
    const e = document.createElement('p');
    e.className = 'art-empty';
    e.textContent = '아직 기록된 결정이 없습니다. 날짜·결정·이유를 함께 남겨 보세요.';
    box.append(e);
  }
  for (const d of list) {
    const card = document.createElement('div');
    card.className = 'dec-card';
    const top = document.createElement('div');
    top.className = 'dec-top';
    const dt = document.createElement('span');
    dt.className = 'dec-date';
    dt.textContent = d.date || '';
    const t = document.createElement('b');
    t.className = 'dec-title';
    t.textContent = d.decision || '';
    top.append(dt, t);
    card.append(top);
    if (d.reason) {
      const r = document.createElement('p');
      r.className = 'dec-reason';
      r.textContent = '이유 · ' + d.reason;
      card.append(r);
    }
    const foot = document.createElement('div');
    foot.className = 'dec-foot';
    const by = document.createElement('span');
    by.textContent = brainWho(d.by) + (d.at ? ' · ' + fmtBrainShort(d.at) : '');
    foot.append(by);
    if (canEdit) {
      const del = document.createElement('button');
      del.type = 'button';
      del.className = 'danger';
      del.textContent = '삭제';
      del.onclick = () => deleteDecision(d.id);
      foot.append(del);
    }
    card.append(foot);
    box.append(card);
  }
  const add = $('#decAdd');
  if (add) add.disabled = !canEdit;
  for (const id of ['decDate', 'decDecision', 'decReason']) {
    const el = document.getElementById(id);
    if (el) el.disabled = !canEdit;
  }
}

async function addDecision() {
  if (!state || !brainEditor()) return;
  const decision = ($('#decDecision').value || '').trim();
  const reason = ($('#decReason').value || '').trim();
  const date = ($('#decDate').value || '').trim() || todayStr();
  if (!decision) {
    setDecStatus('결정 내용을 입력하세요.', true);
    return;
  }
  const res = await action('save_decision', { date, decision, reason });
  if (res.ok) {
    $('#decDecision').value = '';
    $('#decReason').value = '';
    setDecStatus('✓ 결정을 기록했습니다.');
    renderDecisions();
    updateModalBadges();
  } else {
    setDecStatus(res.problem || '기록에 실패했습니다.', true);
  }
}

async function deleteDecision(did) {
  if (!state || !brainEditor() || !did) return;
  if (!confirm('이 결정 기록을 삭제할까요?')) return;
  const res = await action('delete_decision', { did });
  if (res.ok) {
    setDecStatus('삭제했습니다.');
    renderDecisions();
    updateModalBadges();
  } else {
    setDecStatus(res.problem || '삭제에 실패했습니다.', true);
  }
}

async function loadWiki(keepSel) {
  if (!state) return;
  if (!keepSel) renderWiki();
  if (wikiLoading) return;
  wikiLoading = true;
  try {
    const res = await action('wiki', {}, { quiet: true });
    if (res.ok && res.data && Array.isArray(res.data.wiki)) {
      wikiFull = res.data.wiki;
      if (wikiSelId && !wikiFull.some(w => w.id === wikiSelId)) wikiSelId = null;
      if (!wikiSelId && wikiFull.length && !wikiDraftTopic) wikiSelId = wikiFull[0].id;
      renderWiki();
    }
  } finally {
    wikiLoading = false;
  }
}

function updateWikiCount() {
  const ta = $('#wikiContent');
  const c = $('#wikiCharCount');
  if (!ta || !c) return;
  const len = ta.value.length;
  c.textContent = len.toLocaleString('ko-KR') + ' / 20,000';
  c.classList.toggle('near', len >= 19800);
}

function renderWiki() {
  const tabs = $('#wikiTabs');
  if (!tabs) return;
  const canEdit = !!brainEditor();
  tabs.replaceChildren();
  for (const w of wikiFull) {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'wiki-chip' + (w.id === wikiSelId ? ' active' : '');
    b.textContent = w.topic;
    b.title = w.topic + ' · ' + Number((w.content || '').length).toLocaleString('ko-KR') + '자';
    b.onclick = () => {
      wikiSelId = w.id;
      wikiDraftTopic = '';
      const ni = $('#wikiNewTopic');
      if (ni) ni.value = '';
      setWikiStatus('');
      renderWiki();
    };
    tabs.append(b);
  }
  if (wikiDraftTopic) {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'wiki-chip active draft';
    b.textContent = '＋ ' + wikiDraftTopic;
    tabs.append(b);
  }
  const sel = wikiFull.find(w => w.id === wikiSelId) || null;
  const ta = $('#wikiContent');
  if (ta) {
    ta.value = sel ? sel.content : '';
    ta.disabled = !canEdit;
  }
  const meta = $('#wikiMeta');
  if (meta) {
    meta.textContent = sel
      ? sel.topic +
        ' · ' +
        brainWho(sel.updatedBy) +
        (sel.updatedAt ? ' · ' + fmtBrainShort(sel.updatedAt) + ' 수정' : '')
      : wikiDraftTopic
        ? '새 분야 · ' + wikiDraftTopic + ' (내용을 쓰고 저장하세요)'
        : canEdit
          ? '분야를 선택하거나 새 분야를 추가하세요.'
          : '현재 링크로는 위키를 편집할 수 없습니다.';
  }
  const del = $('#wikiDelete');
  if (del) del.hidden = !(canEdit && sel);
  const save = $('#wikiSave');
  if (save) save.disabled = !canEdit || (!sel && !wikiDraftTopic);
  const nb = $('#wikiNewBtn');
  if (nb) nb.disabled = !canEdit;
  const nt = $('#wikiNewTopic');
  if (nt) nt.disabled = !canEdit;
  updateWikiCount();
}

function startNewWikiTopic() {
  if (!state || !brainEditor()) return;
  const name = ($('#wikiNewTopic').value || '').trim();
  if (!name) {
    setWikiStatus('새 분야 이름을 입력하세요.', true);
    return;
  }
  const existing = wikiFull.find(w => w.topic.toLowerCase() === name.toLowerCase());
  if (existing) {
    wikiSelId = existing.id;
    wikiDraftTopic = '';
    $('#wikiNewTopic').value = '';
    setWikiStatus(name + ' 분야를 열었습니다.');
    renderWiki();
    return;
  }
  wikiSelId = null;
  wikiDraftTopic = name.slice(0, 30);
  $('#wikiNewTopic').value = '';
  setWikiStatus('');
  renderWiki();
  const ta = $('#wikiContent');
  if (ta) {
    ta.value = '';
    ta.focus();
    updateWikiCount();
  }
}

async function saveWikiPage() {
  if (!state || !brainEditor()) return;
  const sel = wikiFull.find(w => w.id === wikiSelId) || null;
  const topic = sel ? sel.topic : wikiDraftTopic;
  const content = ($('#wikiContent').value || '').trim();
  if (!topic) {
    setWikiStatus('분야를 선택하거나 새 분야를 추가하세요.', true);
    return;
  }
  if (!content) {
    setWikiStatus('내용을 입력하세요.', true);
    return;
  }
  const payload = sel ? { wid: sel.id, topic, content } : { topic, content };
  const res = await action('save_wiki', payload);
  if (res.ok) {
    wikiDraftTopic = '';
    setWikiStatus('✓ 저장했습니다.');
    const meta = ((state && state.wiki) || []).find(w => w.topic === topic);
    if (meta) wikiSelId = meta.id;
    await loadWiki(true);
    updateModalBadges();
  } else {
    setWikiStatus(res.problem || '저장에 실패했습니다.', true);
  }
}

async function deleteWikiPage() {
  if (!state || !brainEditor()) return;
  const sel = wikiFull.find(w => w.id === wikiSelId);
  if (!sel) return;
  if (!confirm('"' + sel.topic + '" 분야 위키를 삭제할까요?')) return;
  const res = await action('delete_wiki', { wid: sel.id });
  if (res.ok) {
    wikiSelId = null;
    setWikiStatus('삭제했습니다.');
    await loadWiki(true);
    updateModalBadges();
  } else {
    setWikiStatus(res.problem || '삭제에 실패했습니다.', true);
  }
}

/* ---------- 총괄 실행(Orchestrator) ---------- */

function openOrch() {
  if (!state || !state.owner) return;
  if (fallbackMode) {
    notice('연결 장애 ┃ 과거 데이터 열람 중에는 총괄 실행을 보낼 수 없습니다.', 3000);
    return;
  }
  const dlg = $('#orchDialog');
  if (!dlg) return;
  const st = $('#orchStatus');
  if (st) st.textContent = '';
  if (!dlg.open) dlg.showModal();
  const ta = $('#orchInput');
  if (ta) setTimeout(() => ta.focus(), 60);
}

async function sendOrch() {
  if (!state || !state.owner) return;
  if (fallbackMode) {
    notice('연결 장애 ┃ 과거 데이터 열람 중에는 총괄 실행을 보낼 수 없습니다.', 3000);
    return;
  }
  const st = $('#orchStatus');
  const raw = ($('#orchInput').value || '').replace(/\s+/g, ' ').trim();
  if (raw === '') {
    if (st) st.textContent = '한 줄 지시를 입력하세요.';
    return;
  }
  if (busy) return;
  const content = '@피클 [총괄] ' + raw.replace(/^@\S+\s*/u, '');
  busy = true;
  forceBottom = true;
  updateComposer();
  const res = await action('send', { mid: token(), who: '대표', content });
  busy = false;
  if (res.ok) {
    const dlg = $('#orchDialog');
    if (dlg && dlg.open) dlg.close();
    const oi = $('#orchInput');
    if (oi) oi.value = '';
    if (st) st.textContent = '';
    notice('총괄 분배를 시작했습니다. ' + displayName('피클') + '이 역할별로 위임합니다.', 4000);
    forceBottom = true;
    render();
    schedulePoll(120);
  } else if (st) {
    st.textContent = res.problem || '전송에 실패했습니다.';
  }
  updateComposer();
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
  ensureWorkTicker();

  wireWorkManual();
  wireLoop();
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
    for (const tabBtn of brainModal.querySelectorAll('.modal-tab')) {
      tabBtn.onclick = () => setModalTab(tabBtn.dataset.tab || 'brain');
    }
  }

  const decAdd = $('#decAdd');
  if (decAdd) decAdd.onclick = () => addDecision();
  const wikiSave = $('#wikiSave');
  if (wikiSave) wikiSave.onclick = () => saveWikiPage();
  const wikiDelete = $('#wikiDelete');
  if (wikiDelete) wikiDelete.onclick = () => deleteWikiPage();
  const wikiNewBtn = $('#wikiNewBtn');
  if (wikiNewBtn) wikiNewBtn.onclick = () => startNewWikiTopic();
  const wikiNewTopic = $('#wikiNewTopic');
  if (wikiNewTopic)
    wikiNewTopic.addEventListener('keydown', e => {
      if (e.key === 'Enter' && !e.isComposing) {
        e.preventDefault();
        startNewWikiTopic();
      }
    });
  const wikiContent = $('#wikiContent');
  if (wikiContent) wikiContent.addEventListener('input', () => updateWikiCount());

  const artBtn = $('#artBtn');
  if (artBtn) artBtn.onclick = () => openArtifacts();
  const artModal = $('#artifactModal');
  if (artModal) {
    const ac = $('#artClose');
    if (ac) ac.onclick = () => artModal.close();
    artModal.addEventListener('click', e => {
      if (e.target !== artModal) return;
      const r = artModal.getBoundingClientRect();
      if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)
        artModal.close();
    });
  }

  const apprBtn = $('#apprBtn');
  if (apprBtn) apprBtn.onclick = () => openApprovals();
  const apprModal = $('#approvalModal');
  if (apprModal) {
    const apc = $('#apprClose');
    if (apc) apc.onclick = () => apprModal.close();
    apprModal.addEventListener('click', e => {
      if (e.target !== apprModal) return;
      const r = apprModal.getBoundingClientRect();
      if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)
        apprModal.close();
    });
  }

  const orchBtn = $('#orchBtn');
  if (orchBtn) orchBtn.onclick = () => openOrch();
  const orchModal = $('#orchDialog');
  if (orchModal) {
    const oc = $('#orchClose');
    if (oc) oc.onclick = () => orchModal.close();
    orchModal.addEventListener('click', e => {
      if (e.target !== orchModal) return;
      const r = orchModal.getBoundingClientRect();
      if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)
        orchModal.close();
    });
    for (const ex of orchModal.querySelectorAll('#orchExamples button')) {
      ex.onclick = () => {
        const ta = $('#orchInput');
        if (ta) {
          ta.value = ex.dataset.example || '';
          ta.focus();
        }
      };
    }
    const orchRun = $('#orchRun');
    if (orchRun) orchRun.onclick = () => sendOrch();
    const orchInput = $('#orchInput');
    if (orchInput)
      orchInput.addEventListener('keydown', e => {
        if (isImeProcessKey(e)) return;
        if (e.key === 'Enter') {
          if (e.isComposing) {
            if (!mobileComposer() && !e.shiftKey) e.preventDefault();
            return;
          }
          if (!e.shiftKey && !mobileComposer()) {
            e.preventDefault();
            sendOrch();
          }
        }
      });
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
    /* 한글 IME 일반 조합 키(Process · 실제 Enter가 아닌 keyCode 229)는 무시.
       조합 직후 실제 Enter(e.key === 'Enter', isComposing false)는 keyCode 229여도 아래에서 처리한다 */
    if (isImeProcessKey(e)) return;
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
      if ((e.key === 'Tab' || (e.key === 'Enter' && !mobile)) && menuChoices.length) {
        if (e.key === 'Enter' && e.isComposing) {
          /* 한글 조합 확정용 Enter로 멘션을 확정하지 않고, 줄바꿈도 막는다 */
          if (!e.shiftKey) e.preventDefault();
          return;
        }
        e.preventDefault();
        const pick =
          menuChoices[Math.max(0, Math.min(menuIndex, menuChoices.length - 1))];
        applyMention(pick.name);
        return;
      }
    }
    /* PC: Enter = 전송 / Shift+Enter = 줄바꿈(기본 동작 유지). 실제 모바일 기기만 Enter = 줄바꿈 유지 */
    if (e.key === 'Enter') {
      if (e.isComposing) {
        /* 한글 조합 확정용 Enter — 절대 전송하지 않는다. PC에서는 줄바꿈으로 새지 않게 차단 */
        if (!mobile && !e.shiftKey) e.preventDefault();
        return;
      }
      if (mobile) return;
      if (e.shiftKey) return;
      e.preventDefault();
      submit();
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
    if (document.hidden) schedulePoll(15000);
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
