'use strict';
// 화면에 넣는 글은 전부 텍스트 노드로 넣는다 (요약·goal·커밋 제목은 에이전트가 쓴 글이라 믿지 않는다).
const $ = id => document.getElementById(id);
const SVG = 'http://www.w3.org/2000/svg';

function make(el, attrs, kids) {
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === 'class') el.setAttribute('class', v);
    else if (k === 'style') el.style.cssText = v;  // style 속성은 CSP가 막는다
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? '' : v);
  }
  for (const k of kids.flat(3)) if (k !== null && k !== undefined && k !== false) el.append(k.nodeType ? k : String(k));
  return el;
}
const h = (tag, attrs, ...kids) => make(document.createElement(tag), attrs, kids);
const s = (tag, attrs, ...kids) => make(document.createElementNS(SVG, tag), attrs, kids);
const fill = (el, ...kids) => { el.replaceChildren(...kids.flat(3).filter(k => k)); return el; };

const RUN = { running: '실행 중', approval: '승인 대기', waiting: '대기', stuck: '막힘', idle: '한가함' };
const STATUS = { open: '열림', claimed: '배정됨', running: '실행 중', waiting: '하위 요청 대기', needs_approval: '승인 대기',
  done: '완료', blocked: '막힘', failed: '실패', cancelled: '취소', unhandled: '담당 없음' };
const EXTRA = { user: '사용자', codex: 'Codex', main: '메인', hub: '게시판', direct: '직접 작업(대화 세션)' };
const SPOKES = ['user', 'main', 'requirements', 'parts', 'mech', 'sch', 'pcb', 'bom', 'fw', 'codex'];
// 결합식에 놓는 차례. 메인은 명세를 넘겨받아 나누므로 요구사항에, 검증은 담당에 붙는다
const FORMULA = ['requirements', 'parts', 'sch', 'pcb', 'mech', 'bom', 'fw'];
const CHILD = { 'sch-verify': 'sch', 'pcb-verify': 'pcb' };  // 한 에이전트 전용인 에이전트는 그 아래에 단다
const LOADFAIL = '서버에서 내용을 받지 못했습니다. 연결을 확인하고 다시 여세요.';
const LIVE = ['open', 'claimed', 'running', 'waiting', 'needs_approval'];
const REDUCED = matchMedia('(prefers-reduced-motion: reduce)').matches;
const NARROW = matchMedia('(max-width: 599px)');  // 휴대폰·접은 폴드. style.css의 좁은 화면 기준과 같은 값
NARROW.addEventListener('change', () => S.state && renderFlow());  // 폴드를 펴고 접을 때 그림 배치를 바꾼다

// 어두운 화면이 기본. 밝은 화면은 고른 사람에게만
function theme(t) {
  document.documentElement.dataset.theme = t;
  $('theme').textContent = t === 'light' ? '어둡게 보기' : '밝게 보기';
}
theme(localStorage.getItem('theme') === 'light' ? 'light' : 'dark');

const S = { project: null, state: null, raw: {}, agent: null, task: null, branch: '', paused: false };

const at = t => t ? String(t).slice(5, 16).replace('T', ' ') : '';
const usd = n => '$' + Number(n || 0).toFixed(2);
const sum = a => a.reduce((x, y) => x + y, 0);
const tok = n => n >= 1e9 ? (n / 1e9).toFixed(2) + 'B' : n >= 1e6 ? (n / 1e6).toFixed(1) + 'M' : n >= 1e3 ? (n / 1e3).toFixed(0) + 'K' : String(n);
const badge = (cls, text) => h('span', { class: 'badge ' + cls }, text);
const alias = k => ({ 'sch-pcb': 'sch' })[k] || k;  // 옛 이름
const nameOf = k => (S.state && (S.state.agents.find(a => a.key === k) || {}).name) || EXTRA[k] || k;

async function api(path) {
  const r = await fetch(path, { credentials: 'same-origin' });
  if (r.status === 401) { location.href = '/login'; throw new Error('login'); }
  if (r.status === 429) { location.href = '/login?e=3'; throw new Error('busy'); }  // 동시에 보는 IP 수 초과
  if (!r.ok) throw new Error(path + ' ' + r.status);
  return r.text();
}
// 내용이 그대로면 다시 그리지 않는다 (스크롤·포커스·애니메이션 유지).
async function load(key, path) {
  const text = await api(path);
  if (S.raw[key] === text) return null;
  S.raw[key] = text;
  return JSON.parse(text);
}

const tokLine = t => `입력 ${tok(t[0])} · 출력 ${tok(t[1])} · 캐시 쓰기 ${tok(t[2])} · 캐시 읽기 ${tok(t[3])}`;

/* ── 에이전트 표 ─────────────────────────────────── */
function pickAgent(k, task) {
  S.agent = k; S.task = task || null;
  renderAgents(); renderFlow(); renderWork();
  if (location.hash !== '#/' && location.hash) location.hash = '#/';  // 흐름 화면에서 골랐으면 작업 화면으로
  route();
  $('work').scrollIntoView({ block: NARROW.matches ? 'start' : 'nearest' });
}

/* ── 감시(watch) 진행 표시: 값은 status.json 그대로, 계산은 watch.py가 한다 ─ */
const DELAY = { stage_over: '단계 지연', request_over: '요청 지연', silent: '무응답' };
const num = v => typeof v === 'number' && isFinite(v);
const mins = sec => Math.max(1, Math.round(sec / 60));
const watchOn = () => S.state && S.state.watch && !S.state.watch.stale;

function progressLine(p) {
  if (!p || !watchOn()) return null;
  const d = (Array.isArray(p.delayed) ? p.delayed : []).map(x => DELAY[x] || String(x));
  return h('span', { class: 'prog' },
    p.req_id ? h('span', { class: 'num' }, String(p.req_id)) : null,  // 옆 목표 글과 다른 요청일 수 있다
    h('span', { class: 'pname' }, `${p.stage_name || '단계 보고 없음'}${num(p.stage_no) && num(p.stage_total) && p.stage_total ? ` ${p.stage_no}/${p.stage_total}` : ''}`),
    num(p.pct) ? h('span', { class: 'bar', role: 'progressbar', 'aria-valuemin': 0, 'aria-valuemax': 100, 'aria-valuenow': p.pct, 'aria-label': '진행률' },
      h('span', { style: `width:${Math.max(0, Math.min(100, p.pct))}%` })) : null,
    num(p.pct) ? h('span', { class: 'num' }, p.pct + '%') : null,
    h('span', { class: 'muted' }, num(p.eta) ? `남은 약 ${mins(p.eta)}분` : '예상 없음'),
    d.length ? badge('s-stuck', d.join(' · ')) : null);
}

function renderWatch() {
  const w = S.state.watch || { stale: true };
  const progs = watchOn() && Array.isArray(w.programs) ? w.programs : [];
  fill($('watch'),
    w.stale ? badge('s-idle', '감시 꺼짐') : null,
    !w.stale && w.watch_off ? badge('s-approval', 'watch 에이전트 꺼짐') : null,
    !w.stale && w.runner_off ? badge('s-approval', '실행기 꺼짐') : null,
    progs.map(g => h('span', { class: 'prog-ext' }, !g.alive ? badge('s-stuck', '비정상 종료') : null,
      `${g.program} · ${num(g.elapsed) ? mins(g.elapsed) + '분' : '-'} · ${g.note || '보고 없음'}`)));
}

// 결합식: 에이전트 + 에이전트 + … = 프로젝트. 조각을 누르면 아래 작업 칸이 그 에이전트로 바뀐다.
// 조각마다 이름·동작·개발, 그 아래에 작업 요약(진행 중이면 그 작업, 아니면 가장 최근 결과).
function renderAgents() {
  const live = k => S.state.requests.find(r => r.owner === k && LIVE.includes(r.status));  // 요청은 최신순
  const by = Object.fromEntries(S.state.agents.map(a => [a.key, a])), under = { main: 'requirements', ...CHILD };
  const piece = (a, plus) => {
    const w = live(a.key), none = a.dev === '미개발', on = a.key === S.agent;
    const txt = w ? '진행 중 · ' + w.goal : a.summary || (none ? '아직 만들지 않은 에이전트입니다.' : '아직 결과가 없습니다.');
    return h('button', { class: 'piece' + (none ? ' off' : ''), title: txt, 'aria-pressed': String(on), onclick: () => pickAgent(a.key, w ? w.id : a.last_id) },
      h('span', { class: 'nm' }, plus ? h('span', { class: 'op' }, '+ ') : null, a.name),
      h('span', { class: 'st' }, none ? null : badge('s-' + a.run, RUN[a.run]), h('span', { class: 'muted' }, a.dev)),
      h('span', { class: 'txt' }, txt), progressLine(a.progress));
  };
  const heads = [...FORMULA, ...S.state.agents.map(a => a.key).filter(k => !FORMULA.includes(k) && !by[under[k]])].filter(k => by[k]);
  fill($('agents'), heads.map((k, i) => h('div', { class: 'stack' }, piece(by[k], i > 0), S.state.agents.filter(a => under[a.key] === k).map(a => piece(a, true)))), resultPiece());
}

// 결합식의 오른쪽 끝: 지금까지 붙은 것이 어디까지 됐는지
function resultPiece() {
  const rs = S.state.requests, n = (...st) => rs.filter(r => st.includes(r.status)).length;
  const wait = rs.find(r => r.status === 'needs_approval'), last = S.state.events[0];
  const line = (cls, text, v) => h('li', null, badge(cls, text), h('span', { class: 'num' }, v));
  return h('div', { class: 'sum' },
    h('p', { class: 'nm' }, h('span', { class: 'op' }, '= '), S.project),
    h('p', { class: 'done' }, h('span', { class: 'stat' }, n('done')), h('span', { class: 'muted' }, ` / ${rs.length}건 완료`)),
    h('ul', { class: 'counts' }, line('s-needs_approval', '승인 대기', n('needs_approval')), line('s-running', '진행 중', n('open', 'claimed', 'running', 'waiting')), line('s-blocked', '막힘·실패', n('blocked', 'failed', 'unhandled'))),
    wait ? h('button', { class: 'primary', onclick: () => S.state.agents.some(a => a.key === wait.owner) ? pickAgent(wait.owner, wait.id) : openReq(wait.id) }, '승인 카드 보기') : null,
    last ? h('button', { class: 'last', onclick: () => openReq(last.id) }, h('span', { class: 'muted' }, '마지막 사건 '), h('span', { class: 'num' }, at(last.at))) : null);
}

/* ── 에이전트 작업: 왼쪽 목록, 오른쪽 상세 ─────────── */
function renderWork() {
  const a = S.state.agents.find(x => x.key === S.agent);
  $('h-work').textContent = a ? `${a.name} 작업` : '에이전트 작업'; $('work-n').textContent = '';
  if (!a) { S.raw.task = null; fill($('task')); return fill($('tasks'), h('p', { class: 'muted' }, '위에서 에이전트를 누르면 작업 목록이 나옵니다.')); }
  const items = [...S.state.requests.filter(r => r.owner === a.key),
    ...S.state.solo.filter(x => x.agent === a.key).map(x => ({ id: x.id, updated: x.created, status: x.status, goal: x.summary }))]
    .sort((p, q) => String(q.updated).localeCompare(String(p.updated)));
  fill($('work-n'), h('span', { class: 'num' }, items.length), '건');
  if (!items.some(r => r.id === S.task)) S.task = items.length ? items[0].id : null;
  fill($('tasks'), items.length ? items.map(r => h('button', { class: 'row trow', 'aria-pressed': String(r.id === S.task), onclick: () => { S.task = r.id; renderWork(); if (NARROW.matches) $('task').scrollIntoView({ block: 'start' }); } },
    badge('s-' + r.status, STATUS[r.status] || r.status), h('span', { class: 'num' }, at(r.updated)), h('span', { class: 'txt' }, r.goal || r.summary || r.id)))
    : h('p', { class: 'muted' }, '작업이 없습니다.'));
  renderTask().catch(console.error);
}

// 글을 줄바꿈과 문장 끝("다.")에서 문단으로 나눈다.
const paras = t => String(t || '').split(/\n+|(?<=다\.)\s+/).map(x => x.trim()).filter(Boolean).map(x => h('p', null, x));

// 실행 중인 요청의 단계별 소요: 이번 | 평소(중앙값). 감시가 꺼졌으면 안 보인다.
function stageTable(id) {
  const rows = watchOn() && S.state.watch.stage_table ? S.state.watch.stage_table[id] : null;
  if (!Array.isArray(rows) || !rows.length) return null;
  const t = v => num(v) ? mins(v) + '분' : '-';
  return [h('h3', null, '단계별 시간'), h('table', { class: 't' },
    h('tr', null, h('th', null, '단계'), h('th', null, '이번'), h('th', null, '평소(중앙값)')),
    rows.filter(r => r && typeof r === 'object').map(r => h('tr', null, h('td', null, r.name || r.stage), h('td', null, num(r.secs) && r.secs > 0 ? t(r.secs) : '-'), h('td', null, t(r.median)))))];
}

async function renderTask() {
  const id = S.task, box = $('task');
  if (!id) { S.raw.task = null; return fill(box, h('div', { class: 'pane body' }, h('p', { class: 'muted' }, '이 에이전트에 올라온 작업이 없습니다.'))); }
  let text;
  try { text = await api(`/api/request?project=${encodeURIComponent(S.project)}&id=${encodeURIComponent(id)}`); }
  catch (e) { return fill(box, h('div', { class: 'pane body' }, h('p', { class: 'fail' }, LOADFAIL))); }
  const key = id + text + JSON.stringify(watchOn() ? S.state.watch.stage_table[id] || null : null);  // 단계표도 바뀌면 다시 그린다
  if (id !== S.task || S.raw.task === key) return;  // 그사이 다른 작업을 골랐거나 내용이 그대로
  S.raw.task = key;
  const d = JSON.parse(text), r = d.request, last = d.results[d.results.length - 1];
  const cost = sum(d.events.map(e => typeof e.cost_usd === 'number' ? e.cost_usd : 0));
  // 사용자가 게시판에 남긴 답·수정 요청. 재시도의 뒷글은 직전 실패 보고라 뺀다.
  const fb = d.events.filter(e => e.agent === 'user' && e.from_status).map(e => {
    const m = String(e.detail || '').match(/^사용자 (답|수정 요청|재시도):\s*([\s\S]*)$/);
    return { at: e.at, kind: m ? m[1] : (e.detail || STATUS[e.to_status] || ''), body: m && m[1] !== '재시도' ? m[2] : '' };
  });
  const ask = r && r.status === 'needs_approval' && r.card && typeof r.card.question === 'string' ? r.card.question : '';
  const checks = last && Array.isArray(last.checks) ? last.checks : [];
  const arts = (last && Array.isArray(last.artifacts) ? last.artifacts : []).map((x, n) => ({ ...x, n })).filter(x => x.path)
    .sort((p, q) => !!q.view - !!p.view);  // 볼 수 있는 것 먼저
  const n = v => checks.filter(c => c.result === v).length;
  const card = x => {
    const kids = [h('strong', { class: 'code' }, String(x.path).split(/[\\/]/).pop()), h('span', { class: 'go' }, x.view ? '열기' : '미리보기 없음'),
      h('span', { class: 'txt' }, (x.type || '파일') + (x.summary ? ' · ' + x.summary : ''))];
    return x.view ? h('button', { class: 'art', title: x.path, onclick: () => openArt(id, x) }, kids) : h('div', { class: 'art off', title: x.path }, kids);
  };
  const fact = (k, v, cls = 'num') => h('div', null, h('dt', null, k), h('dd', { class: cls }, v));
  fill(box,
    h('div', { class: 'pane body' },
      r ? h('dl', { class: 'facts' }, fact('요청', id), r.topic ? fact('주제', r.topic) : null, fact('올린 쪽', nameOf(alias(r.from)), 'ui'), fact('만든 때', at(r.created)), fact('실행 횟수', r.runs || 0), fact('비용', usd(cost)))
        : h('dl', { class: 'facts' }, fact('작업', id)),
      ask ? h('div', { class: 'fb wait' }, h('h3', null, badge('s-needs_approval', '답을 기다리는 질문')), paras(ask)) : null,
      r ? [h('h3', null, '작업명'), paras(r.goal)] : null,
      h('h3', null, '에이전트 작업 내용'),
      last || (r && r.detail) ? paras(last ? last.summary : r.detail) : h('p', { class: 'muted' }, '아직 결과가 없습니다.'),
      stageTable(id),
      h('h3', null, '나의 피드백'),
      fb.length ? fb.map(f => h('div', { class: 'fb' }, h('p', { class: 'muted' }, h('span', { class: 'num' }, at(f.at)), ' ' + f.kind), paras(f.body))) : h('p', { class: 'muted' }, '남긴 피드백이 없습니다.')),
    h('div', { class: 'pane out' },
      h('div', { class: 'head' }, h('h2', null, '최종 결과물'), h('span', { class: 'count' }, h('span', { class: 'num' }, arts.length), '개')),
      arts.length ? h('div', { class: 'arts' }, arts.map(card)) : h('p', { class: 'muted none' }, '결과물이 없습니다.'),
      h('div', { class: 'foot' },
        checks.length ? h('p', { class: 'checks' }, badge('s-done', '검사 통과 ' + n('pass')), badge(n('fail') ? 's-failed' : 's-idle', '실패 ' + n('fail')), h('span', { class: 'muted' }, '전체 ' + checks.length)) : null,
        h('button', { class: 'line', onclick: () => openReq(id) }, '검사·산출물·이력 보기'))));
  box.scrollTop = 0;
}

const MARK = { running: 'M4 0L8 4L4 8L0 4Z', waiting: 'M4 0L8 4L4 8L0 4Z', approval: 'M4 0L8 8L0 8Z', stuck: 'M0 0H8V8H0Z' };  // 상태는 색과 모양을 함께
/* ── 데이터 흐름: 스타 토폴로지 ─────────────────────── */
function renderFlow() {
  const narrow = NARROW.matches, pos = { hub: null }, ang = {};
  let W = 720, H = 680;
  if (narrow) {  // 좁은 화면: 게시판을 가운데 두고 양쪽 세로 두 줄. 검증 에이전트는 담당 에이전트 바로 아래
    const order = SPOKES.flatMap(k => [k, ...Object.keys(CHILD).filter(c => CHILD[c] === k)]);
    let n = Math.ceil(order.length / 2);
    if (CHILD[order[n]]) n++;  // 담당과 검증이 서로 다른 줄로 갈리지 않게
    W = 340; H = Math.max(n, order.length - n) * 58 + 14;
    order.forEach((k, i) => { pos[k] = i < n ? [54, 36 + i * 58] : [W - 54, 36 + (i - n) * 58]; });
  } else {
    const R1 = 178, R2 = 292;
    SPOKES.forEach((k, i) => { ang[k] = -Math.PI / 2 + i * 2 * Math.PI / SPOKES.length; pos[k] = [W / 2 + R1 * Math.cos(ang[k]), H / 2 + R1 * Math.sin(ang[k])]; });
    for (const [c, p] of Object.entries(CHILD)) pos[c] = [W / 2 + R2 * Math.cos(ang[p]), H / 2 + R2 * Math.sin(ang[p])];
  }
  pos.hub = [W / 2, H / 2];
  // 배선처럼 45도로 꺾는다: 곧게 가다가 비스듬히. 옆에서 오는 선은 게시판의 위·아래로 조금 비켜 붙여 서로 겹치지 않게 한다
  const trace = (a, b) => {
    const [x, y] = a, dx = b[0] - x, dy = b[1] - y, ax = Math.abs(dx), ay = Math.abs(dy);
    if (narrow || ax < 1 || ay < 1) return [a, b];
    if (ax <= ay) return [a, [x, b[1] - Math.sign(dy) * ax], b];
    const y1 = b[1] - Math.sign(dy) * 20;
    return [a, [x + Math.sign(dx) * Math.abs(y1 - y), y1], [b[0], y1], b];
  };
  const up = k => CHILD[k] ? [...trace(pos[k], pos[CHILD[k]]), ...trace(pos[CHILD[k]], pos.hub).slice(1)] : trace(pos[k], pos.hub);  // 노드에서 게시판까지
  const route = p => CHILD[p.src] === p.dst ? trace(pos[p.src], pos[p.dst]) : CHILD[p.dst] === p.src ? trace(pos[p.dst], pos[p.src]).reverse()
    : [...up(p.src), ...up(p.dst).reverse().slice(1)];
  const pairs = S.state.pairs.filter(p => pos[p.src] && pos[p.dst]);
  const inn = {}, out = {};
  for (const p of pairs) { out[p.src] = (out[p.src] || 0) + p.count; inn[p.dst] = (inn[p.dst] || 0) + p.count; }
  const agent = k => S.state.agents.find(a => a.key === k);

  const svg = s('svg', { id: 'flow-svg', class: narrow ? 'narrow' : null, viewBox: narrow ? `0 0 ${W} ${H}` : '116 130 488 534', width: narrow ? W : 488, height: narrow ? H : 534, role: 'img', 'aria-label': '게시판을 가운데 둔 에이전트 요청 흐름' });
  for (const k of Object.keys(pos)) {
    if (k === 'hub') continue;
    const to = pos[CHILD[k] || 'hub'], busy = inn[k] || out[k];
    svg.append(s('polyline', { class: 'spoke' + (busy ? ' on' : ''), points: trace(pos[k], to).join(' ') }));
  }
  if (!REDUCED) {
    pairs.slice().sort((p, q) => q.live - p.live || q.count - p.count).slice(0, 16).forEach((p, i) => {
      const pts = route(p), d = 'M' + pts.map(q => q.join(' ')).join('L');
      for (let j = 0; j < (p.live ? 3 : 1); j++) {
        svg.append(s('circle', { class: 'dot' + (p.live ? ' live' : ''), r: p.live ? 5 : 3.5 },
          s('animateMotion', { dur: (1.6 + (narrow ? 0.7 : 0.4) * pts.length).toFixed(1) + 's', begin: (-(i * 0.43 + j * 0.9)).toFixed(2) + 's', repeatCount: 'indefinite', path: d }),
          s('title', null, `${nameOf(p.src)} → ${nameOf(p.dst)} ${p.count}건`)));
      }
    });
  }
  for (const k of Object.keys(pos)) {
    const a = agent(k), [x, y] = pos[k], hub = k === 'hub';
    const cls = 'node' + (hub ? ' hub' : '') + (a ? (a.dev === '미개발' ? ' off' : ' s-' + a.run) : '') + (a && a.key === S.agent ? ' sel' : '');
    svg.append(s('g', { class: cls, tabindex: a ? 0 : null, role: a ? 'button' : null, 'aria-label': a ? `${a.name} 선택` : null,
      onclick: a ? () => pickAgent(k) : null,
      onkeydown: a ? e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pickAgent(k); } } : null },
      hub ? s('circle', { cx: x, cy: y, r: narrow ? 36 : 44 }) : s('rect', { x: x - 50, y: y - 22, width: 100, height: 44, rx: 8 }),
      a && MARK[a.run] ? s('path', { class: 'mark s-' + a.run, d: MARK[a.run], transform: `translate(${x + 38} ${y - 16})` }, s('title', null, RUN[a.run])) : null,
      s('text', { x, y: y - (hub ? 0 : 3), 'text-anchor': 'middle', class: 'nm' }, nameOf(k)),
      hub ? s('text', { x, y: y + 16, 'text-anchor': 'middle', class: 'sub' }, `요청 ${S.state.requests.length}`)
        : s('text', { x, y: y + 13, 'text-anchor': 'middle', class: 'sub' }, a && a.dev === '미개발' ? '미개발' : `받음 ${inn[k] || 0} · 보냄 ${out[k] || 0}`)));
  }
  fill($('flow'), svg);
  if (S.paused) svg.pauseAnimations();
}

function renderList() {
  fill($('list'), S.state.events.length ? S.state.events.map(e => h('button', { class: 'row', onclick: () => openReq(e.id) },
    badge('s-' + e.to, STATUS[e.to] || e.to), h('span', { class: 'num' }, e.id), h('span', { class: 'num hide-s' }, e.topic || ''), h('span', { class: 'num' }, at(e.at)),
    h('span', { class: 'txt' }, e.detail || (e.from ? `${STATUS[e.from] || e.from} → ${STATUS[e.to] || e.to}` : '새 요청'))))
    : h('p', { class: 'muted' }, '사건이 없습니다.'));
}

/* ── 토큰 비중: 큰 순서대로 막대 ─────────────────────── */
function renderTokens(u) {
  const items = [...u.tok_agents].sort((p, q) => q[1] - p[1]), total = sum(items.map(x => x[1])), box = $('tokens');
  if (!total) return fill(box, h('p', { class: 'muted' }, '토큰 기록이 없습니다.'));
  const top = Math.max(...items.map(x => x[1]));
  box.title = `${tokLine(u.tokens.total)}. 이 PC에 남아 있는 이 저장소 세션 기록 기준이며 Codex는 들어 있지 않습니다.`;
  fill(box, h('p', { class: 'total' }, h('span', { class: 'stat' }, tok(total)), h('span', { class: 'muted' }, ' 전체 토큰')),
    h('ul', { class: 'share' }, items.map(([k, v]) => h('li', { title: `${nameOf(k)} ${tok(v)}` },
      h('span', null, k === 'direct' ? '직접 작업' : nameOf(k)), h('span', { class: 'num' }, (v / total * 100).toFixed(1) + '%'),
      h('span', { class: 'len', style: `width:${(v / top * 100).toFixed(1)}%` })))));
}

function renderUsage(u) {
  $('usage-btn').textContent = '비용 보기';
  $('usage-btn').append(h('span', { class: 'muted' }, ' 오늘 ', h('span', { class: 'num' }, usd(u.cost.today)), ' · 7일 ', h('span', { class: 'num' }, usd(u.cost.week))));
  const row = (label, v) => h('tr', null, h('th', null, label), v.map(n => h('td', { class: 'n num' }, n.toLocaleString('ko-KR'))));
  fill($('usage'), h('div', { class: 'cols' },
    h('div', null, h('h3', null, '게시판 실행 비용'),
      h('table', null, [['오늘', u.cost.today], ['최근 7일', u.cost.week], ['누계', u.cost.total]].map(([k, v]) => h('tr', null, h('th', null, k), h('td', { class: 'n num' }, usd(v)))))),
    h('div', null, h('h3', null, '에이전트별 비용 누계'),
      h('table', null, u.by_agent.map(([k, v]) => h('tr', null, h('th', null, nameOf(k)), h('td', { class: 'n num' }, usd(v)))))),
    h('div', null, h('h3', null, '이 저장소 세션 토큰'),
      h('table', null, h('tr', null, h('th'), ['입력', '출력', '캐시 쓰기', '캐시 읽기'].map(t => h('th', null, t))), row('오늘', u.tokens.today), row('최근 7일', u.tokens.week), row('전체', u.tokens.total)))),
    h('p', { class: 'muted' }, '비용은 게시판이 실행한 에이전트(claude -p)만 셉니다. 요금제 한도(5시간·주간)는 표시하지 않습니다.'));
  renderTokens(u);
}

/* ── git: 왼쪽 세로 트리, 오른쪽 날짜별 커밋 ────────── */
function branchNames(commits) {  // 커밋마다 속한 가지 이름 (최신순 입력). 첫 부모로 이름을 물려준다.
  const name = {};
  for (const c of commits) {
    const refs = c.refs.filter(r => !r.startsWith('tag: ')).map(r => r.replace(/^origin\//, ''));
    const main = refs.find(r => r === 'master' || r === 'main');
    if (main || !name[c.h]) name[c.h] = main || refs[0] || '이름 없는 가지';
    c.p.forEach((p, n) => {
      if (name[p]) return;
      const m = c.s.match(/from \S+?\/(\S+)/) || c.s.match(/Merge branch '([^']+)'/);
      name[p] = n === 0 ? name[c.h] : (m ? m[1] : '병합된 가지');
    });
  }
  return name;
}

function renderGit(g) {
  S.git = g;
  if (!g.commits.length) { fill($('git-tree')); return fill($('git-rows'), h('p', { class: 'muted' }, 'git 기록을 읽지 못했습니다.')); }
  const RH = matchMedia('(pointer: coarse)').matches ? 44 : 36, LW = 16, name = branchNames(g.commits), rows = [], rowOf = {};
  let day = '';
  for (const c of g.commits) {
    const d = new Date(c.at * 1000), key = d.toLocaleDateString('ko-KR', { year: 'numeric', month: '2-digit', day: '2-digit', weekday: 'short' });
    if (key !== day) { day = key; rows.push({ date: key }); }
    rowOf[c.h] = rows.length; c.time = d.toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit', hour12: false });
    rows.push(c);
  }
  // 가지마다 색상(hue)을 하나씩: 이름순 번호 × 황금각이라 이웃 번호끼리 색이 멀다. 줄기는 글자색, 고르지 않은 가지는 회색.
  const hueOf = {}; [...new Set(Object.values(name))].sort().forEach((n, i) => { hueOf[n] = Math.round(i * 137.5) % 360; });
  const tone = c => { const n = name[c.h]; return S.branch && n !== S.branch ? 'side' : n === 'master' || n === 'main' ? 'trunk' : 'hue'; };
  const paint = (el, c) => { if (tone(c) === 'hue') el.style.setProperty('--bh', hueOf[name[c.h]]); return el; };
  const X = c => 12 + c.lane * LW, Y = c => rowOf[c.h] * RH + RH / 2;
  const by = new Map(g.commits.map(c => [c.h, c]));
  const svg = s('svg', { width: 24 + g.lanes * LW, height: rows.length * RH, 'aria-hidden': 'true' });
  const dots = [];
  for (const c of g.commits) {
    c.p.forEach((ph, n) => {
      const p = by.get(ph);
      if (!p) return;
      const d = p.lane === c.lane ? `M${X(c)} ${Y(c)}L${X(p)} ${Y(p)}`
        : `M${X(c)} ${Y(c)}C${X(c)} ${Y(c) + RH / 2} ${X(p)} ${Y(c) + RH / 2} ${X(p)} ${Y(c) + RH}L${X(p)} ${Y(p)}`;
      svg.append(paint(s('path', { class: 'link ' + tone(n === 0 ? c : p), d }), n === 0 ? c : p));
    });
    dots.push(paint(s('circle', { class: 'commit ' + tone(c), cx: X(c), cy: Y(c), r: c.p.length > 1 ? 4 : 5.5, onclick: () => openCommit(c.h, name[c.h]) }), c));
  }
  svg.append(...dots);
  fill($('git-tree'), svg);
  const dim = c => S.branch && name[c.h] !== S.branch;
  fill($('git-rows'), rows.map(c => c.date ? h('div', { class: 'gdate' }, c.date)
    : h('button', { class: 'grow' + (dim(c) ? ' dim' : ''), onclick: () => openCommit(c.h, name[c.h]) },
      paint(h('span', { class: 'gb ' + tone(c) }, name[c.h]), c),
      h('span', { class: 'num' }, c.time), h('span', { class: 'num muted hide-s' }, c.h.slice(0, 7)), h('span', { class: 'txt' }, c.s))));
  const names = [...new Set(g.commits.map(c => name[c.h]))];
  fill($('git-branch'), h('option', { value: '' }, '모든 가지'), names.map(n => h('option', { value: n, selected: n === S.branch }, n)));
}

async function openCommit(sha, branch) {
  const dlg = $('req');
  fill(dlg, h('div', { class: 'dh' }, h('strong', null, '커밋 ', h('span', { class: 'code' }, sha.slice(0, 10))), h('button', { onclick: () => dlg.close() }, '닫기')), h('div', { class: 'db' }, h('p', { class: 'muted' }, '불러오는 중…')));
  if (!dlg.open) dlg.showModal();
  let c;
  try { c = JSON.parse(await api('/api/commit?h=' + encodeURIComponent(sha))); }
  catch (e) { return fill(dlg.querySelector('.db'), h('p', { class: 'fail' }, LOADFAIL)); }
  const add = sum(c.groups.map(g => g.add)), del = sum(c.groups.map(g => g.del));
  fill(dlg.querySelector('.db'),
    h('h3', { class: 'ctitle' }, c.subject),
    h('dl', { class: 'kv' },
      h('dt', null, '가지'), h('dd', null, branch || ''),
      h('dt', null, '때'), h('dd', { class: 'num' }, String(c.at).slice(0, 16).replace('T', ' ')),
      h('dt', null, '작성'), h('dd', null, c.author),
      h('dt', null, '종류'), h('dd', null, c.parents.length > 1 ? '병합 커밋 (첫 부모와 비교)' : '일반 커밋')),
    c.body ? h('section', null, h('h3', null, '설명'), h('p', { class: 'pre' }, c.body)) : null,
    h('section', null, h('h3', null, `작업 결과 요약 — 파일 ${c.file_count}개, +${add} −${del}`),
      c.groups.length ? h('table', { class: 't' }, h('tr', null, ['위치', '파일', '추가', '삭제'].map(t => h('th', null, t))),
        c.groups.map(g => h('tr', null, h('td', { class: 'num' }, g.dir), h('td', { class: 'n num' }, g.files), h('td', { class: 'n num' }, '+' + g.add), h('td', { class: 'n num' }, '−' + g.del))))
        : h('p', { class: 'muted' }, c.handoff ? '기록 문서(HANDOFF)만 바뀐 커밋입니다.' : '바뀐 파일이 없습니다.')),
    c.files.length ? h('details', null, h('summary', null, `바뀐 파일 ${c.file_count}개` + (c.file_count > c.files.length ? ` (앞 ${c.files.length}개만)` : '')),
      h('ul', { class: 'plain num' }, c.files.map(f => h('li', null, `+${f.add} −${f.del}  ${f.path}`)))) : null);
}

// 결과물 바로 보기: 그림은 그대로, 문서·글은 틀 안에서, STEP은 3D로, KiCad 회로도·PCB는 나란히 보기로 연다.
function openArt(id, x) {
  const dlg = $('req'), src = `/api/artifact?project=${encodeURIComponent(S.project)}&id=${encodeURIComponent(id)}&n=${x.n}`;
  let view, note = null;
  if (x.view === '3d') {  // STEP: 서버가 바꿔 준 것을 view3d.js가 그린다. 옆 칸에 파츠 트리와 단면
    const canvas = h('canvas', { class: 'artview', 'aria-label': x.path }), panel = h('div', { class: 'v3d-side' });
    view = h('div', { class: 'v3d' }, panel, canvas);
    const bar = h('progress', { max: '100', 'aria-label': '불러오기 진행' }), pct = h('span', {}, '서버에서 변환 중… (처음 여는 파일은 10초쯤)');  // 값이 없는 막대 = 진행률 모름
    note = h('p', { class: 'muted v3d-load' }, bar, pct);
    view3d(canvas, panel, src, f => { bar.value = f * 100; pct.textContent = '내려받는 중 ' + Math.round(f * 100) + '%'; }).then(() => { note.classList.remove('v3d-load'); note.textContent = 'PC: 왼쪽 끌기 옮기기 · 오른쪽 끌기 돌리기 · 휠 확대 / 휴대폰: 한 손가락 옮기기 · 두 손가락 확대 · 세 손가락 돌리기 / 파츠를 누르면 트리에 표시'; },
      e => { note.textContent = '3D로 열지 못했습니다: ' + e.message; });
  }
  if (x.view === 'eda') {  // KiCad 회로도·PCB: vieweda.js가 나란히 보여 준다
    view = h('div', { class: 'eda' });
    note = h('p', { class: 'muted' }, '불러오는 중… (처음 여는 프로젝트는 변환에 5초쯤 걸립니다)');
    viewEda(view, src, String(x.path).replace(/\\/g, '/')).then(() => { note.remove(); }, e => { note.textContent = '열지 못했습니다: ' + e.message; });
  }
  fill(dlg, h('div', { class: 'dh' }, h('strong', { class: 'code' }, x.path), h('button', { onclick: () => dlg.close() }, '닫기')),
    h('div', { class: 'db' }, x.summary ? h('p', { class: 'muted' }, x.summary) : null, note,
      view ? view : x.view === 'img' ? h('img', { class: 'artview', src, alt: x.summary || x.path })
        // 틀에 sandbox 속성을 달면 로그인 쿠키(SameSite=Strict)가 안 실려 빈 화면이 된다. 가두는 것은 서버 응답의 CSP sandbox가 한다.
        : h('iframe', { class: 'artview', 'data-theme': 'light', src, title: x.path })));
  if (!dlg.open) dlg.showModal();
}

/* ── 요청 상세 ─────────────────────────────────────── */
const json = v => h('pre', { class: 'pre' }, JSON.stringify(v, null, 1));
const CHECK = { pass: 's-done', fail: 's-failed', warn: 's-approval', warning: 's-approval' };

function resultBlock(r) {
  const checks = Array.isArray(r.checks) ? r.checks : [], arts = Array.isArray(r.artifacts) ? r.artifacts : [];
  return h('section', { class: 'result' },
    h('div', { class: 'head' }, h('h3', { class: 'code' }, r.task_id || '결과'), r.status ? badge('s-' + r.status, STATUS[r.status] || r.status) : null),
    h('p', { class: 'pre' }, r.summary || ''),
    checks.length ? h('table', { class: 't' }, h('tr', null, ['검사', '등급', '결과', '내용'].map(t => h('th', null, t))),
      checks.map(c => h('tr', null, h('td', null, c.name || c.rule_id || ''), h('td', null, c.level || ''),
        h('td', null, CHECK[c.result] ? badge(CHECK[c.result], c.result) : c.result || ''), h('td', null, c.detail || '')))) : null,
    arts.length ? [h('h3', null, `산출물 ${arts.length}개`), h('ul', { class: 'plain num' }, arts.map(x => h('li', null, `${x.type || ''}  ${x.path || ''}`)))] : null,
    Array.isArray(r.approvals) && r.approvals.length ? [h('h3', null, '승인 요청 (읽기 전용)'), json(r.approvals)] : null);
}

async function openReq(id) {
  const dlg = $('req');
  fill(dlg, h('div', { class: 'dh' }, h('strong', { class: 'code' }, id), h('button', { onclick: () => dlg.close() }, '닫기')), h('div', { class: 'db' }, h('p', { class: 'muted' }, '불러오는 중…')));
  if (!dlg.open) dlg.showModal();
  let d;
  try { d = JSON.parse(await api(`/api/request?project=${encodeURIComponent(S.project)}&id=${encodeURIComponent(id)}`)); }
  catch (e) { return fill(dlg.querySelector('.db'), h('p', { class: 'fail' }, LOADFAIL)); }
  const r = d.request, cost = d.events.reduce((n, e) => n + (typeof e.cost_usd === 'number' ? e.cost_usd : 0), 0);
  const item = S.state.requests.find(x => x.id === id);
  fill(dlg.querySelector('.db'),
    r ? h('dl', { class: 'kv' },
      h('dt', null, '주제'), h('dd', { class: 'num' }, r.topic || ''),
      h('dt', null, '올린 쪽'), h('dd', null, nameOf(r.from)),
      h('dt', null, '상태'), h('dd', null, badge('s-' + r.status, STATUS[r.status] || r.status)),
      h('dt', null, '상위 요청'), h('dd', null, r.parent ? h('button', { class: 'link num', onclick: () => openReq(r.parent) }, r.parent) : '없음'),
      h('dt', null, '만든 때'), h('dd', { class: 'num' }, at(r.created)),
      h('dt', null, '실행 · 비용'), h('dd', null, `${r.runs || 0}회 · ${usd(cost)}` + (item && sum(item.tok) ? ` · ${tok(sum(item.tok))} 토큰` : ''))) : null,
    r && r.goal ? h('section', null, h('h3', null, '요청 내용'), h('p', { class: 'pre' }, r.goal)) : null,
    r && r.card && LIVE.includes(r.status) ? h('section', null, h('h3', null, '승인 대기 질문 (읽기 전용)'), json(r.card)) : null,
    d.results.length ? d.results.slice().reverse().map(resultBlock)
      : (r && r.detail ? h('section', null, h('h3', null, '마지막 보고'), h('p', { class: 'pre' }, r.detail)) : h('p', { class: 'muted' }, '결과 파일이 없습니다.')),
    d.events.length ? h('details', null, h('summary', null, `사건 이력 ${d.events.length}건`),
      h('ul', { class: 'plain' }, d.events.map(e => h('li', null, h('span', { class: 'num muted' }, at(e.at) + ' '),
        e.from_status ? `${STATUS[e.from_status] || e.from_status} → ${STATUS[e.to_status] || e.to_status}` : '새 요청', typeof e.cost_usd === 'number' ? ` · ${usd(e.cost_usd)}` : '')))) : null);
}

/* ── 갱신·이동 ─────────────────────────────────────── */
function route() {
  const v = location.hash.startsWith('#/git') ? 'git' : location.hash.startsWith('#/flow') ? 'flow' : 'main';
  for (const [k, box] of [['main', 'main'], ['flow', 'flowview'], ['git', 'gitview']]) {
    $(box).hidden = k !== v;
    if (k === v) $('tab-' + k).setAttribute('aria-current', 'page'); else $('tab-' + k).removeAttribute('aria-current');
  }
}
// 처음에는 볼 것이 있는 에이전트를 골라 둔다: 승인 대기 → 막힘 → 진행 중 → 가장 최근에 움직인 쪽
function firstAgent() {
  const has = r => S.state.agents.find(a => a.run === r), newest = [...S.state.agents].sort((p, q) => String(q.updated || '').localeCompare(String(p.updated || '')))[0];
  const a = has('approval') || has('stuck') || has('running') || newest;
  return a ? a.key : null;
}

let tick = 0;
async function refresh() {
  if (document.hidden || !S.project) return;
  try {
    const st = await load('state', '/api/state?project=' + encodeURIComponent(S.project));
    if (st) { S.state = st; S.agent ||= firstAgent(); renderWatch(); renderAgents(); renderFlow(); renderList(); renderWork(); }
    if (tick++ % 6 === 0) {
      const [g, u] = await Promise.all([load('git', '/api/git'), load('usage', '/api/usage')]);
      if (g) renderGit(g);
      if (u) renderUsage(u);
    }
    fill($('updated'), '갱신 ', h('span', { class: 'num' }, new Date().toLocaleTimeString('en-GB')));
  } catch (e) { $('updated').textContent = '갱신하지 못했습니다. 10초 뒤 다시 시도합니다.'; }
}

async function start() {
  const p = JSON.parse(await api('/api/projects'));
  S.project = localStorage.getItem('project');
  if (!p.projects.includes(S.project)) S.project = p.default;
  fill($('project'), p.projects.map(n => h('option', { value: n, selected: n === S.project }, n)));
  $('project').addEventListener('change', e => { S.project = e.target.value; localStorage.setItem('project', S.project); S.raw = {}; tick = 0; refresh(); });
  $('usage-btn').addEventListener('click', () => { const u = $('usage'); u.hidden = !u.hidden; $('usage-btn').setAttribute('aria-expanded', String(!u.hidden)); });
  $('git-branch').addEventListener('change', e => { S.branch = e.target.value; if (S.git) renderGit(S.git); });
  $('theme').addEventListener('click', () => { const t = document.documentElement.dataset.theme === 'light' ? 'dark' : 'light'; localStorage.setItem('theme', t); theme(t); });
  if (REDUCED) $('flow-play').hidden = true;
  $('flow-play').addEventListener('click', e => {
    S.paused = !S.paused; e.target.textContent = S.paused ? '흐름 재생하기' : '흐름 멈추기';
    const svg = $('flow-svg'); if (svg) { if (S.paused) svg.pauseAnimations(); else svg.unpauseAnimations(); }
  });
  window.addEventListener('hashchange', route);
  document.addEventListener('visibilitychange', refresh);
  await refresh();
  route();
  setInterval(refresh, 10000);
}
start().catch(e => { $('updated').textContent = '시작 실패: ' + e.message; });
