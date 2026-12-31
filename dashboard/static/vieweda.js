// 회로도·PCB 동시 보기 (보기 전용). 서버가 만든 시트별·층별 SVG와 부품 위치·넷 형상(data.py _kicad_view)을 쓴다.
// 회로도나 PCB에서 부품이나 선(넷)을 누르면 양쪽에 강조되고 반대쪽이 그 자리로 옮겨 간다. PCB는 층마다 켜고 끈다.
// 끌기 = 옮기기, 휠·두 손가락 벌리기 = 확대(전체 크기보다 작게는 안 줄어든다). PCB 층은 층마다 켜고 끄고 투명도를 정한다.
const SVGNS = 'http://www.w3.org/2000/svg';

async function viewEda(root, src, path) {
  const r = await fetch(src + '&part=meta.json', { credentials: 'same-origin' });
  if (!r.ok) throw new Error('변환 실패 (' + r.status + ')');
  const meta = await r.json(), pcb = meta.pcb, sheets = meta.sheets;
  const el = (tag, attrs, ...kids) => { const n = Object.assign(document.createElement(tag), attrs); n.append(...kids.filter(k => k)); return n; };
  const sv = (tag, attrs) => { const n = document.createElementNS(SVGNS, tag); for (const k in attrs) n.setAttribute(k, attrs[k]); return n; };

  // 한 칸: 그림들과 그 위의 강조 그림을 같은 좌표(mm)로 겹치고, 끌기·확대를 붙인다
  const pane = box => {
    const over = sv('svg', { viewBox: box.join(' '), class: 'eda-over' });
    const inner = el('div', { className: 'eda-inner' }), wrap = el('div', { className: 'eda-pane' }, inner);
    const v = { x: 0, y: 0, k: 1 }, pts = new Map();
    let moved = 0;
    inner.style.width = '1000px';
    inner.style.aspectRatio = box[2] + ' / ' + box[3];
    const apply = () => { inner.style.transform = `translate(${v.x}px,${v.y}px) scale(${v.k})`; if (me.onView) me.onView(v.k); };
    const kFor = (x0, y0, x1, y1) => { const s = 1000 / box[2]; return Math.min((wrap.clientWidth || 600) / ((x1 - x0) * s), (wrap.clientHeight || 400) / ((y1 - y0) * s)) * .92; };
    const zoomAt = (cx, cy, f) => {
      if (me.home && v.k * f <= kFor(...me.home)) return fit(...me.home);  // 전체(회로도 쪽·보드)보다 작게는 줄이지 않는다
      const q = wrap.getBoundingClientRect(); cx -= q.left; cy -= q.top; v.x = cx - (cx - v.x) * f; v.y = cy - (cy - v.y) * f; v.k *= f; apply(); };
    const fit = (x0, y0, x1, y1) => {  // mm 상자가 칸에 꽉 차게
      const s = 1000 / box[2], w = wrap.clientWidth || 600, hgt = wrap.clientHeight || 400;
      v.k = Math.min(w / ((x1 - x0) * s), hgt / ((y1 - y0) * s)) * .92;
      v.x = w / 2 - ((x0 + x1) / 2 - box[0]) * s * v.k; v.y = hgt / 2 - ((y0 + y1) / 2 - box[1]) * s * v.k;
      apply();
    };
    const spread = () => { const [a, b] = [...pts.values()]; return { d: Math.hypot(a.x - b.x, a.y - b.y), x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }; };
    wrap.addEventListener('pointerdown', e => { wrap.setPointerCapture(e.pointerId); pts.set(e.pointerId, { x: e.clientX, y: e.clientY }); if (pts.size === 1) moved = 0; });
    wrap.addEventListener('pointermove', e => {
      const p = pts.get(e.pointerId);
      if (!p) return;
      const before = pts.size === 2 ? spread() : null, dx = e.clientX - p.x, dy = e.clientY - p.y;
      p.x = e.clientX; p.y = e.clientY; moved += Math.abs(dx) + Math.abs(dy);
      if (before) { const now = spread(); zoomAt(now.x, now.y, now.d / (before.d || 1)); v.x += now.x - before.x; v.y += now.y - before.y; }
      else if (pts.size === 1) { v.x += dx; v.y += dy; }
      apply();
    });
    const me = { wrap, inner, over, fit, pick: null, home: null, onView: null };
    let wz = 0, wx = 0, wy = 0;
    wrap.addEventListener('pointerup', e => {  // 끌지 않고 뗐으면 누른 것. 포인터를 붙잡고 있어 click의 대상이 칸이 되므로 좌표로 찾는다
      const hit = pts.size === 1 && moved <= 6 ? document.elementFromPoint(e.clientX, e.clientY) : null;
      pts.delete(e.pointerId);
      if (hit && me.pick) me.pick(hit);
    });
    wrap.addEventListener('pointercancel', e => pts.delete(e.pointerId));
    wrap.addEventListener('wheel', e => {  // 휠 여러 번을 한 화면 갱신에 모아서 한 번만 그린다
      e.preventDefault();
      if (!wz) requestAnimationFrame(() => { zoomAt(wx, wy, Math.exp(-wz * .004)); wz = 0; });
      wz += e.deltaY || 1e-9; wx = e.clientX; wy = e.clientY;
    }, { passive: false });
    return me;
  };
  const img = file => el('img', { src: src + '&part=' + file, alt: '', draggable: false });

  /* 선택 */
  let sel = null, sheet = Math.max(0, sheets.findIndex(s => path.endsWith('/' + s.name + '.kicad_sch') || path === s.name + '.kicad_sch'));
  if (sheet === 0 && sheets.length > 1 && !sheets[0].syms.length) sheet = 1;  // 맨 위 장이 시트 상자뿐이면 첫 하위 시트부터
  const info = el('span', { className: 'muted small' }, '회로도나 PCB에서 부품·선을 누르면 양쪽에 표시됩니다.');
  let P = null, Sp = null, hlG = null, lift = null;

  const select = (kind, name, from) => {
    sel = kind ? { kind, name } : null;
    if (!sel) info.textContent = '선택 없음';
    else if (kind === 'ref') info.textContent = `${name} · ${(meta.parts[name] || []).filter(t => t).join(' · ') || '부품'}` + (pcb && !pcb.fps[name] ? ' · PCB에 없음' : '');
    else info.textContent = `넷 ${name} · 핀 ${meta.pins[name] || 0}개` + (pcb && !pcb.nets[name] ? ' · PCB 배선 없음' : '');
    paintSch();
    if (!pcb) return;
    hlG.replaceChildren();
    if (lift) lift(kind === 'net' ? name : null);
    let b = null;
    const grow = (x0, y0, x1, y1) => { b = b ? [Math.min(b[0], x0), Math.min(b[1], y0), Math.max(b[2], x1), Math.max(b[3], y1)] : [x0, y0, x1, y1]; };
    const tone = lay => lay === 'F.Cu' ? ' top' : lay === 'B.Cu' ? ' bot' : '';  // 넷 강조: 앞면 연녹색, 뒷면 진한 녹색
    const drawPad = ([cx, cy, w, hh, ang, rx, , , ...more], t) => {
      hlG.append(sv('rect', { x: cx - w / 2, y: cy - hh / 2, width: w, height: hh, rx, transform: `rotate(${-ang} ${cx} ${cy})`, class: 'hl pad' + t }));
      for (const [k, ...v] of more) {  // 도형으로 적힌 패드: 다각형, 고리
        if (k === 'p') hlG.append(sv('polygon', { points: v.join(' '), class: 'hl pad' + t }));
        else { const c = sv('circle', { cx: v[0], cy: v[1], r: v[2], class: 'hl' + (v[3] ? '' : ' pad') + t }); if (v[3]) c.style.strokeWidth = v[3]; hlG.append(c); }
      }
    };
    if (sel && kind === 'ref' && pcb.fps[name]) {
      const [x0, y0, x1, y1] = pcb.fps[name];
      const land = pcb.pads[name] || [];
      for (const p of land) drawPad(p, '');
      if (!land.length) hlG.append(sv('rect', { x: x0, y: y0, width: x1 - x0, height: y1 - y0, class: 'hl box' }));  // 패드 없는 부품
      grow(x0, y0, x1, y1);
    }
    if (sel && kind === 'net' && pcb.nets[name]) {
      for (const [x1, y1, x2, y2, w, lay] of [...pcb.nets[name].l].sort((p, q) => (p[5] === 'F.Cu') - (q[5] === 'F.Cu'))) { hlG.append(sv('line', { x1, y1, x2, y2, 'stroke-width': Math.max(w, .15), class: 'hl' + tone(lay) })); grow(Math.min(x1, x2), Math.min(y1, y2), Math.max(x1, x2), Math.max(y1, y2)); }
      for (const [x, y, rad] of pcb.nets[name].c) { hlG.append(sv('circle', { cx: x, cy: y, r: Math.max(rad, .2), class: 'hl dot' })); grow(x - rad, y - rad, x + rad, y + rad); }
      for (const [ref, i] of pcb.nets[name].p || []) {  // 이 넷에 연결된 부품 패드
        const p = (pcb.pads[ref] || [])[i]; if (!p) continue;
        drawPad(p, tone(p[7])); const h = Math.max(p[2], p[3]) / 2; grow(p[0] - h, p[1] - h, p[0] + h, p[1] + h);
      }
    }
    if (b && from !== 'pcb') {  // 선택한 것이 보이게 (PCB에서 눌렀으면 PCB는 그대로 둔다) 옮긴다. 너무 바짝 붙지 않게 둘레를 넉넉히
      const pad = Math.max(8, (b[2] - b[0]) * .3, (b[3] - b[1]) * .3);
      P.fit(b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad);
    }
  };

  /* 회로도 */
  const tabs = el('div', { className: 'eda-tabs eda-sheets' });
  const paintSch = () => {
    if (!Sp) return;
    for (const n of [...Sp.over.children, ...Sp.blend.children]) n.classList.toggle('on', !!sel && n.dataset.kind === sel.kind && n.dataset.name === sel.name);
  };
  const schBox = el('div', { className: 'eda-col sch' });
  const focusSch = () => {  // 선택한 것이 회로도 칸에 보이게
    const s = sheets[sheet], hit = sel.kind === 'ref' ? s.syms.filter(x => x[0] === sel.name).map(x => x.slice(1)) : [...s.tags.filter(x => x[0] === sel.name).map(x => x.slice(1)), ...s.wires.filter(x => x[0] === sel.name).map(x => [Math.min(x[1], x[3]), Math.min(x[2], x[4]), Math.max(x[1], x[3]), Math.max(x[2], x[4])])];
    if (!hit.length) return;
    const b = [Math.min(...hit.map(h => h[0])), Math.min(...hit.map(h => h[1])), Math.max(...hit.map(h => h[2])), Math.max(...hit.map(h => h[3]))];
    const pad = Math.max(25, (b[2] - b[0]) * .3, (b[3] - b[1]) * .3);
    Sp.fit(b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad);
  };
  const gotoSch = () => {  // 선택한 것이 있는 시트로 넘기고 그 자리로
    const k = sheets.findIndex(s => sel.kind === 'ref' ? s.syms.some(x => x[0] === sel.name) : s.wires.some(x => x[0] === sel.name) || s.tags.some(x => x[0] === sel.name));
    if (k < 0) return;
    if (k !== sheet) showSheet(k, true); else focusSch();
  };
  const showSheet = (k, focus) => {
    sheet = k;
    const s = sheets[k];
    Sp = pane(s.box);
    Sp.wrap.dataset.theme = 'light';  // 회로도는 종이 색(밝은 바탕)으로 그려져 있다
    for (const [name, x1, y1, x2, y2] of s.wires) { if (!name) continue; const n = sv('line', { x1, y1, x2, y2, class: 'hit' }); n.dataset.kind = 'net'; n.dataset.name = name; Sp.over.append(n); }
    const symhl = (shapes, kind, name) => {  // 선택하면 심벌 그림 그대로 강조
      const g = sv('g', { class: 'symhl' });
      for (const [k, ...v] of shapes || []) g.append(k === 'c' ? sv('circle', { cx: v[0], cy: v[1], r: v[2], class: 'f' }) : sv(k ? 'polygon' : 'polyline', { points: v.join(' '), class: k ? 'f' : '' }));
      g.dataset.kind = kind; g.dataset.name = name; Sp.over.append(g);
    };
    for (const [ref, x0, y0, x1, y1, hull, shapes] of s.syms) {
      symhl(shapes, 'ref', ref);
      const n = hull && hull.length >= 6 ? sv('polygon', { points: hull.join(' '), class: 'hit sym' }) : sv('rect', { x: x0, y: y0, width: x1 - x0, height: y1 - y0, class: 'hit' }); n.dataset.kind = 'ref'; n.dataset.name = ref; Sp.over.append(n); }
    // 라벨은 글자 자체를 강조한다: 상자를 '밝은 쪽만 남기기'로 섞으면 어두운 글자만 주황으로 바뀌고 종이는 그대로다
    Sp.blend = sv('svg', { viewBox: s.box.join(' '), class: 'eda-over eda-blend' });
    for (const [name, x0, y0, x1, y1, shapes] of s.tags) { if (shapes) symhl(shapes, 'net', name); else { const t = sv('rect', { x: x0, y: y0, width: x1 - x0, height: y1 - y0 }); t.dataset.kind = 'net'; t.dataset.name = name; Sp.blend.append(t); } const n = sv('rect', { x: x0, y: y0, width: x1 - x0, height: y1 - y0, class: 'hit sym' }); n.dataset.kind = 'net'; n.dataset.name = name; Sp.over.append(n); }  // 라벨·전원 심벌
    Sp.pick = hit => select(hit.dataset.kind || null, hit.dataset.name);  // 빈 곳을 누르면 선택이 풀린다
    Sp.inner.append(img(s.file), Sp.blend, Sp.over);
    Sp.wrap.append(el('button', { type: 'button', className: 'eda-focus small', textContent: '쪽 전체 보기', title: '회로도 쪽 전체 보기', onpointerdown: e => e.stopPropagation(), onclick: () => Sp.fit(...Sp.home) }));
    schBox.replaceChildren(tabs, Sp.wrap);
    [...tabs.children].forEach((b, i) => b.classList.toggle('on', i === k));
    Sp.home = [s.box[0], s.box[1], s.box[0] + s.box[2], s.box[1] + s.box[3]];
    requestAnimationFrame(() => { Sp.fit(s.box[0], s.box[1], s.box[0] + s.box[2], s.box[1] + s.box[3]); paintSch(); if (focus && sel) focusSch(); });
  };
  sheets.forEach((s, k) => tabs.append(el('button', { type: 'button', className: 'small', textContent: s.name, onclick: () => showSheet(k) })));

  /* PCB */
  const pcbBox = el('div', { className: 'eda-col pcb' });
  if (pcb) {
    P = pane(pcb.box);
    const imgs = pcb.layers.map(l => img(l.file)), boxes = [];
    const layerRow = el('div', { className: 'eda-layers small' });
    // 층 조절은 접을 수 있게: 좁거나 낮은 화면(휴대폰)에서는 접힌 채로 열어 PCB 그림에 자리를 준다
    const layerBox = el('details', { className: 'eda-layerbox', open: !matchMedia('(max-width: 1000px), (max-height: 700px)').matches }, el('summary', { textContent: '층 조절' }), layerRow);
    // 배선 위 넷 이름과 패드 위 핀 번호·이름: 층마다 묶어 그 층이 보일 때만.
    // 글자는 배선 폭·패드에 들어가는 크기로 쓰고, 확대해서 화면에서 읽을 만해진(7px) 것만 보인다
    const nameG = pcb.layers.map(() => sv('g', { class: 'eda-names' })), pinG = pcb.layers.map(() => sv('g', { class: 'eda-names' })), pinAll = sv('g', { class: 'eda-names' });
    const layerAt = Object.fromEntries(pcb.layers.map((l, i) => [l.name, i])), lod = [], mm = 1000 / pcb.box[2];
    // 글자 상자 둘이 겹치나 (돌아간 사각형끼리: 두 상자의 축 넷에 비춰 틈이 있으면 안 겹친다)
    const clash = (p, q) => {
      for (const r of [p, q]) for (const [ux, uy] of [[r.c, r.s], [-r.s, r.c]]) {
        const ext = o => o.hw * Math.abs(o.c * ux + o.s * uy) + o.hh * Math.abs(o.c * uy - o.s * ux);
        if (Math.abs((q.x - p.x) * ux + (q.y - p.y) * uy) > ext(p) + ext(q)) return false;
      }
      return true;
    };
    const taken = pcb.layers.map(() => []);  // 층마다 이미 놓인 글자 상자
    const label = (into, text, x, y, a, fs, where) => {
      if (fs < .03) return;  // 아무리 확대해도 못 읽는다
      a = ((a % 180) + 180) % 180; if (a > 90) a -= 180;  // 글자가 뒤집히지 않게
      const me = { x, y, c: Math.cos(a * Math.PI / 180), s: Math.sin(a * Math.PI / 180), hw: text.length * .62 * fs / 2 + fs * .35, hh: fs * .6 };  // 둘레에 여유를 둬 바짝 붙지 않게
      if (where.some(i => taken[i].some(o => clash(me, o)))) return;  // 먼저 놓인 글자와 겹치면 넣지 않는다
      for (const i of where) taken[i].push(me);
      const t = sv('text', {}), g = sv('g', { transform: `translate(${x} ${y}) rotate(${a}) scale(${fs / 10})` });  // 글자는 10px로 그리고 줄인다: 1px 아래 글자 크기는 브라우저가 제대로 못 그린다
      // 글자 폭을 어림한 값(글자당 0.62)으로 못박는다 → 넓은 글자가 섞여도 계산한 길이를 넘지 않는다
      // 폭을 못박은 글자는 가운데 맞춤이 어긋난다(브라우저가 원래 폭으로 맞춘다) → 왼쪽 끝을 직접 정해 정중앙에 둔다
      if (text.length > 2) { t.setAttribute('textLength', text.length * 6.2); t.setAttribute('lengthAdjust', 'spacingAndGlyphs'); t.setAttribute('x', -text.length * 3.1); t.style.textAnchor = 'start'; }
      t.setAttribute('y', 3.6);  // 세로 가운데: 10px 글자의 대문자 높이(약 7.2)의 절반만큼 기준선을 내린다
      t.textContent = text; g.append(t); g.style.display = 'none'; into.append(g);
      lod.push({ g, k: 7 / (fs * mm) });
      return g;
    };
    for (const [ref, land] of Object.entries(pcb.pads || {})) {
      const fn = (meta.pinfn || {})[ref] || {}, seen = {};
      for (const p of land) if (p[6] && !(p[6] in seen && seen[p[6]] >= p[2] * p[3])) seen[p[6]] = p[2] * p[3];  // 같은 번호 패드가 여럿이면 가장 큰 것에만
      for (const [cx, cy, w, hh, ang, , num, layer] of land) {
        if (!num || seen[num] !== w * hh) continue;
        seen[num] = -1;
        // 넷리스트의 핀 이름은 끝에 _번호가 붙고(IN_1) 부정은 ~{FLT}로 적힌다 → IN, /FLT
        let name = fn[num] || '';
        if (name.endsWith('_' + num)) name = name.slice(0, -num.length - 1);
        name = name.replace(/~\{([^}]*)\}/g, '/$1');
        const text = name && name !== num && name !== '~' ? num + ' ' + name : num, long = Math.max(w, hh);
        label(layer in layerAt ? pinG[layerAt[layer]] : pinAll, text, cx, cy, -ang + (hh > w ? 90 : 0), Math.min(Math.min(w, hh) * .6, long * .9 / (text.length * .62 + .3)),
          layer in layerAt ? [layerAt[layer]] : pcb.layers.map((_, i) => i));  // 관통 패드는 모든 층에서 자리를 차지한다
      }
    }
    const cand = [];  // 넷 이름 후보. 큰 글자(굵고 긴 토막)부터 놓아 겹치는 작은 것을 뺀다
    for (const [name, g] of Object.entries(pcb.nets)) {
      const short = name.slice(name.lastIndexOf('/') + 1);
      for (const [x1, y1, x2, y2, w, layer] of g.l) {
        if (layer in layerAt) cand.push([Math.min(w * .7, .6, (Math.hypot(x2 - x1, y2 - y1) - w * .3) / (short.length * .62 + .4)),  // 높이는 배선 폭 안, 길이는 토막 안(양 끝 여유)
          short, (x1 + x2) / 2, (y1 + y2) / 2, Math.atan2(y2 - y1, x2 - x1) * 180 / Math.PI, layerAt[layer], name]);
      }
    }
    const byNet = {}, nameTop = sv('g', { class: 'eda-names top' });
    for (const [fs, short, x, y, ang, i, name] of cand.sort((p, q) => q[0] - p[0])) { const g = label(nameG[i], short, x, y, ang, fs, [i]); if (g) (byNet[name] ||= []).push([g, nameG[i]]); }
    let lifted = [];
    lift = name => {  // 강조한 넷의 이름은 강조 도형 위로 올린다 (가려지지 않게), 선택이 바뀌면 제자리로
      for (const [g, home] of lifted) home.append(g);
      lifted = name && byNet[name] || [];
      for (const [g] of lifted) nameTop.append(g);
    };
    lod.sort((p, q) => p.k - q.k);
    let upTo = 0;
    P.onView = k => {  // 배율이 바뀌면 넘어선 것만 켜고 끈다
      while (upTo < lod.length && lod[upTo].k <= k) lod[upTo++].g.style.display = '';
      while (upTo > 0 && lod[upTo - 1].k > k) lod[--upTo].g.style.display = 'none';
    };
    let namesOn = true, pinsOn = true;
    const sync = () => { nameG.forEach((g, i) => { g.style.display = namesOn && !imgs[i].hidden ? '' : 'none'; pinG[i].style.display = pinsOn && !imgs[i].hidden ? '' : 'none'; }); pinAll.style.display = pinsOn ? '' : 'none'; nameTop.style.display = namesOn ? '' : 'none'; };
    const layerCell = (name, ...kids) => { const n = el('span', { className: 'eda-layer' }, ...kids); n.dataset.layer = name; return n; };  // 층 색은 style.css가 이름으로 고른다
    pcb.layers.forEach((l, i) => {
      imgs[i].style.zIndex = l.name.endsWith('.Cu') ? pcb.layers.length - i : pcb.layers.length + i;  // 앞면 구리가 뒷면 구리 위, 실크·외곽은 그 위
      if (l.name === 'Edge.Cuts') return void boxes.push(null);  // 보드 외곽은 늘 보인다
      const first = !/^In/.test(l.name);  // 처음에는 안쪽 층을 끈다
      const b = el('input', { type: 'checkbox', checked: first, onchange: () => { imgs[i].hidden = !b.checked; sync(); } });
      imgs[i].hidden = !first;
      boxes.push(b);
      layerRow.append(layerCell(l.name, el('label', {}, b, ' ' + l.name),
        el('input', { type: 'range', min: 0, max: 1, step: .05, value: 1, title: l.name + ' 투명도', ariaLabel: l.name + ' 투명도', oninput: e => { imgs[i].style.opacity = e.target.value; } })));
    });
    const seg = (label, ...btns) => { const g = el('div', { className: 'eda-seg', ariaLabel: label }, ...btns); g.setAttribute('role', 'group'); return g; };
    // 누를 곳: 풋프린트 상자 위에 배선·비아·패드를 얹는다 → 패드·배선을 누르면 넷, 부품 몸통을 누르면 부품
    const hitG = sv('g', {}), tag = (n, kind, name) => { n.dataset.kind = kind; n.dataset.name = name; hitG.append(n); };
    for (const [ref, [x0, y0, x1, y1]] of Object.entries(pcb.fps)) tag(sv('rect', { x: x0, y: y0, width: x1 - x0, height: y1 - y0, class: 'hit p' }), 'ref', ref);
    for (const [name, g] of Object.entries(pcb.nets)) {
      for (const [x1, y1, x2, y2, w] of g.l) { const n = sv('line', { x1, y1, x2, y2, class: 'hit p' }); n.style.strokeWidth = Math.max(w, .2); tag(n, 'net', name); }
      for (const [x, y, rad] of g.c) tag(sv('circle', { cx: x, cy: y, r: Math.max(rad, .2), class: 'hit p' }), 'net', name);
    }
    hlG = sv('g', {});
    P.over.append(hitG, hlG, nameTop, ...pinG, pinAll);  // 핀 글자는 강조 위에
    // 넷 이름은 그 층 그림 바로 위에 둔다 → 위층 구리에 가려진 배선의 이름이 위층 위에 떠 보이지 않는다
    const nameS = nameG.map((g, i) => { const o = sv('svg', { viewBox: pcb.box.join(' '), class: 'eda-over' }); o.style.zIndex = imgs[i].style.zIndex; o.style.pointerEvents = 'none'; o.append(g); return o; });
    sync();
    const nameBtn = el('button', { type: 'button', className: 'ghost small on', textContent: '넷 이름', ariaPressed: 'true', title: '배선 위에 넷 이름 표시', onclick: () => { namesOn = !namesOn; nameBtn.classList.toggle('on', namesOn); nameBtn.ariaPressed = namesOn; sync(); } });
    const pinBtn = el('button', { type: 'button', className: 'ghost small on', textContent: '핀 이름', ariaPressed: 'true', title: '패드 위에 핀 번호와 핀 이름 표시', onclick: () => { pinsOn = !pinsOn; pinBtn.classList.toggle('on', pinsOn); pinBtn.ariaPressed = pinsOn; sync(); } });
    P.pick = hit => { select(hit.dataset.kind || null, hit.dataset.name, 'pcb'); if (sel && sheets.length) gotoSch(); };
    P.inner.append(...imgs, ...nameS, P.over);
    // 보드 전체 단추는 회로도의 쪽 전체 단추처럼 그림 오른쪽 위에 띄운다
    P.wrap.append(el('button', { type: 'button', className: 'eda-focus small', textContent: '보드 전체 보기', title: '보드 전체 보기', onpointerdown: e => e.stopPropagation(), onclick: () => P.fit(...P.home) }));
    pcbBox.append(el('div', { className: 'eda-tabs' }, seg('표시', nameBtn, pinBtn)), P.wrap, layerBox);
    P.home = [pcb.fit[0] - 3, pcb.fit[1] - 3, pcb.fit[2] + 3, pcb.fit[3] + 3];
    requestAnimationFrame(() => P.fit(...P.home));
  }

  /* 찾기: 부품 번호나 넷 이름 */
  const names = el('datalist', { id: 'eda-names' }, ...[...Object.keys(meta.parts), ...Object.keys(meta.pins)].map(v => el('option', { value: v })));
  const find = el('input', { type: 'search', placeholder: '부품 번호·넷 이름 찾기', 'ariaLabel': '부품 번호나 넷 이름 찾기', onchange: () => {
    const t = find.value.trim();
    if (!t) return select(null);
    if (meta.parts[t] || (pcb && pcb.fps[t])) select('ref', t);
    else if (t in meta.pins || (pcb && pcb.nets[t])) select('net', t);
    else return void (info.textContent = `"${t}"은(는) 부품 번호도 넷 이름도 아닙니다.`);
    if (sheets.length) gotoSch();
  } });
  find.setAttribute('list', 'eda-names');
  // 한쪽만 크게 보기: 화면이 좁으면(휴대폰·폴드) 나란히 둔 두 그림이 모두 작다
  const show = m => {
    root.dataset.show = m;
    for (const b of modeBtns) { b.classList.toggle('on', b.dataset.m === m); b.setAttribute('aria-pressed', b.dataset.m === m); }
    requestAnimationFrame(() => { if (m !== 'pcb' && Sp) Sp.fit(...Sp.home); if (m !== 'sch' && P) P.fit(...P.home); });  // 칸 크기가 바뀌었으니 다시 맞춘다
  };
  const modeBtns = [['sch', '회로'], ['both', '나란히'], ['pcb', 'PCB']].map(([m, t]) => { const b = el('button', { type: 'button', textContent: t, onclick: () => show(m) }); b.dataset.m = m; b.classList.toggle('on', m === 'both'); return b; });
  const modeSeg = sheets.length && pcb ? el('div', { className: 'eda-seg eda-end', ariaLabel: '보기' }, ...modeBtns) : null;
  root.replaceChildren(el('div', { className: 'eda-bar' }, find, names, el('button', { type: 'button', className: 'ghost small', textContent: '선택 풀기', onclick: () => { find.value = ''; select(null); } }), modeSeg, el('i', { className: 'eda-break' }), info),
    el('div', { className: 'eda-split' }, sheets.length ? schBox : null, pcb ? pcbBox : null));
  if (sheets.length) showSheet(sheet);
}
