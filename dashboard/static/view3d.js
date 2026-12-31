// STEP 3D 보기 (보기 전용). 서버가 삼각형으로 바꿔 준 본문(data.py _step_mesh)을 WebGL2로 그린다.
// PC: 왼쪽 끌기 = 옮기기, 오른쪽 끌기 = 모델 중심으로 돌리기, 휠 = 확대. 휴대폰: 한 손가락 = 옮기기, 두 손가락 = 확대·축소, 세 손가락 = 돌리기.
// 파츠를 누르면 옆 칸의 트리에서 그 파츠가 표시된다. 옆 칸: 파츠 트리(보이기·숨기기)와 X·Y·Z 단면.
const COLORS3D = [[.62, .68, .76], [.86, .62, .36], [.45, .70, .52], [.80, .50, .55], [.55, .55, .80], [.78, .76, .45], [.42, .68, .74], [.72, .56, .76]];

async function view3d(canvas, panel, src, progress = () => {}) {  // progress(받은 비율 0~1): 서버가 변환하는 동안은 불리지 않는다
  const r = await fetch(src, { credentials: 'same-origin' });
  if (!r.ok) throw new Error('변환 실패 (' + r.status + ')');
  const total = +r.headers.get('Content-Length'), all = new Uint8Array(total || 0);
  let buf;
  if (total && r.body) {  // 조각으로 받아 진행률을 알린다
    let got = 0;
    for (const rd = r.body.getReader(); ;) {
      const { done, value } = await rd.read();
      if (done) break;
      all.set(value, got); got += value.length; progress(got / total);
    }
    buf = all.buffer;
  } else buf = await r.arrayBuffer();
  const hn = new Uint32Array(buf, 0, 1)[0], meta = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, hn)));
  const pos = new Float32Array(buf, 4 + hn, meta.nv * 3), idx = new Uint32Array(buf, 4 + hn + 12 * meta.nv, meta.ni);
  const parts = meta.parts, shown = parts.map(() => true);
  const gl = canvas.getContext('webgl2');
  if (!gl) throw new Error('이 브라우저는 3D 보기(WebGL2)를 지원하지 않습니다.');

  const lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < pos.length; i++) { const k = i % 3; if (pos[i] < lo[k]) lo[k] = pos[i]; if (pos[i] > hi[k]) hi[k] = pos[i]; }
  const c = lo.map((v, k) => (v + hi[k]) / 2), rad = Math.hypot(...lo.map((v, k) => hi[k] - v)) / 2 || 1;

  const sh = (type, text) => { const s = gl.createShader(type); gl.shaderSource(s, text); gl.compileShader(s); return s; };
  const prog = gl.createProgram();
  gl.attachShader(prog, sh(gl.VERTEX_SHADER, `#version 300 es
    in vec3 p; uniform mat3 R; uniform vec4 c; uniform vec4 s; out vec3 v; out vec3 m;
    void main() { m = p; v = R * (p - c.xyz) / c.w; gl_Position = vec4(v.xy * s.xy + s.zw, -v.z, 1.); }`));
  // 면의 방향은 화면 미분으로 구한다 → 법선 자료를 보내지 않아도 된다.
  // 단면: cs가 0이 아닌 축은 cp 너머를 버린다. 잘려서 보이는 안쪽 면은 어두운 단색으로 칠해 잘린 면처럼 보이게 한다.
  gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, `#version 300 es
    precision highp float; in vec3 v; in vec3 m; uniform vec3 col; uniform vec3 cp; uniform vec3 cs; uniform float pk; out vec4 o;
    void main() {
      vec3 d = (m - cp) * cs;
      if (d.x > 0. || d.y > 0. || d.z > 0.) discard;
      vec3 n = normalize(cross(dFdx(v), dFdy(v)));
      o = pk > 0. ? vec4(col, 1.) : vec4(gl_FrontFacing ? col * (.3 + .7 * abs(n.z)) : col * .45, 1.);  // pk: 누른 파츠 찾기용, 색 = 파츠 번호
    }`));
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error('3D 보기 준비 실패');
  gl.useProgram(prog);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, pos, gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);  // p는 하나뿐인 입력이라 0번
  gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, idx, gl.STATIC_DRAW);
  gl.enable(gl.DEPTH_TEST);
  const bg = getComputedStyle(canvas).getPropertyValue('--canvas').trim();  // 작업 영역 바탕 (#rrggbb). 파랑이 0이 아니어야 누른 자리 찾기가 빈 곳을 구분한다
  gl.clearColor(...[1, 3, 5].map(i => parseInt(bg.slice(i, i + 2), 16) / 255), 1);
  const U = n => gl.getUniformLocation(prog, n);

  // 보는 방향 R (행 우선 3×3). 처음: Z가 위, 앞 위쪽에서 비스듬히
  const rot = (ax, a) => { const co = Math.cos(a), si = Math.sin(a); return ax === 'x' ? [1, 0, 0, 0, co, -si, 0, si, co] : ax === 'y' ? [co, 0, si, 0, 1, 0, -si, 0, co] : [co, -si, 0, si, co, 0, 0, 0, 1]; };
  const mul = (a, b) => a.map((_, i) => a[3 * (i / 3 | 0)] * b[i % 3] + a[3 * (i / 3 | 0) + 1] * b[3 + i % 3] + a[3 * (i / 3 | 0) + 2] * b[6 + i % 3]);
  const cam = { R: mul(rot('x', .45 - Math.PI / 2), rot('z', -.6)), zoom: .9, x: 0, y: 0 };
  const cut = { on: [false, false, false], at: [.5, .5, .5], flip: [1, 1, 1] };
  let queued = false, picked = -1;
  const draw = pick => {
    queued = false;
    const w = canvas.clientWidth * devicePixelRatio | 0, hgt = canvas.clientHeight * devicePixelRatio | 0;
    if (canvas.width !== w || canvas.height !== hgt) { canvas.width = w; canvas.height = hgt; }
    gl.viewport(0, 0, w, hgt);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.uniformMatrix3fv(U('R'), true, cam.R);
    gl.uniform4f(U('c'), c[0], c[1], c[2], rad);
    gl.uniform4f(U('s'), cam.zoom * Math.min(1, hgt / w), cam.zoom * Math.min(1, w / hgt), cam.x, cam.y);
    gl.uniform3fv(U('cp'), cut.at.map((t, k) => lo[k] + (hi[k] - lo[k]) * t));
    gl.uniform3fv(U('cs'), cut.on.map((on, k) => on ? cut.flip[k] : 0));
    gl.uniform1f(U('pk'), pick ? 1 : 0);
    let at = 0;
    parts.forEach((p, k) => {
      if (shown[k]) { gl.uniform3fv(U('col'), pick ? [(k + 1 & 255) / 255, (k + 1 >> 8) / 255, 0] : k === picked ? [1, .5, 0] : COLORS3D[k % COLORS3D.length]); gl.drawElements(gl.TRIANGLES, p.n, gl.UNSIGNED_INT, at * 4); }
      at += p.n;
    });
  };
  const redraw = () => { if (!queued) { queued = true; requestAnimationFrame(() => draw()); } };

  /* 조작 */
  const pts = new Map();
  let moved = 0;
  const spread = () => { const [a, b] = [...pts.values()]; return { d: Math.hypot(a.x - b.x, a.y - b.y), x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }; };
  const pan = (dx, dy) => { cam.x += 2 * dx / canvas.clientWidth; cam.y -= 2 * dy / canvas.clientHeight; };
  const turn = (dx, dy) => { cam.R = mul(rot('y', dx * .01), mul(rot('x', dy * .01), cam.R)); };
  canvas.addEventListener('pointerdown', e => { e.preventDefault(); canvas.setPointerCapture(e.pointerId); pts.set(e.pointerId, { x: e.clientX, y: e.clientY }); if (pts.size === 1) moved = 0; });
  canvas.addEventListener('pointermove', e => {
    const p = pts.get(e.pointerId);
    if (!p) return;
    const before = pts.size === 2 ? spread() : null, dx = e.clientX - p.x, dy = e.clientY - p.y;
    p.x = e.clientX; p.y = e.clientY;
    moved += Math.abs(dx) + Math.abs(dy);
    if (before) cam.zoom *= spread().d / (before.d || 1);          // 두 손가락: 확대·축소만
    else if (pts.size >= 3) turn(dx / pts.size, dy / pts.size);    // 세 손가락: 돌리기
    else if (e.buttons & 2) turn(dx, dy);                          // 오른쪽 단추: 모델 중심으로 돌리기
    else pan(dx, dy);                                              // 왼쪽 단추·한 손가락: 옮기기
    redraw();
  });
  canvas.addEventListener('pointerup', e => {
    if (pts.size === 1 && moved <= 6 && e.button === 0) {  // 끌지 않고 뗐으면 그 자리의 파츠를 찾는다: 파츠 번호를 색으로 그려 한 점을 읽는다
      const q = canvas.getBoundingClientRect(), px = new Uint8Array(4);
      draw(true);
      gl.readPixels((e.clientX - q.left) * devicePixelRatio | 0, canvas.height - 1 - ((e.clientY - q.top) * devicePixelRatio | 0), 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
      choose(px[2] ? -1 : px[0] + px[1] * 256 - 1);
    }
    pts.delete(e.pointerId);
  });
  canvas.addEventListener('pointercancel', e => pts.delete(e.pointerId));
  canvas.addEventListener('mousedown', e => { if (e.button === 1) e.preventDefault(); });  // 가운데 단추의 자동 스크롤 막기
  canvas.addEventListener('wheel', e => { e.preventDefault(); cam.zoom *= Math.exp(-e.deltaY * .001); redraw(); }, { passive: false });
  canvas.addEventListener('contextmenu', e => e.preventDefault());
  new ResizeObserver(redraw).observe(canvas);

  /* 옆 칸: 트리와 단면 */
  const el = (tag, attrs, ...kids) => { const n = Object.assign(document.createElement(tag), attrs); n.append(...kids.filter(k => k)); return n; };
  const root = { kids: new Map(), all: [] }, nodes = [], leafOf = [];
  parts.forEach((p, k) => {
    let n = root;
    for (const name of p.path) {
      if (!n.kids.has(name)) n.kids.set(name, { name, kids: new Map(), all: [], up: n });
      n = n.kids.get(name);
      n.all.push(k);
    }
    leafOf[k] = n;
  });
  const sync = () => {
    for (const n of nodes) { const on = n.all.filter(k => shown[k]).length; n.box.checked = on > 0; n.box.indeterminate = on > 0 && on < n.all.length; }
    redraw();
  };
  const row = (n, depth) => {
    n.box = el('input', { type: 'checkbox', onchange: () => { for (const k of n.all) shown[k] = n.box.checked; sync(); } });
    nodes.push(n);
    const label = n.label = el('label', {}, n.box, ' ' + n.name);
    if (!n.kids.size) return n.el = el('div', { className: 'leaf' }, label);
    return n.el = el('details', { open: depth < 1 }, el('summary', {}, label), ...[...n.kids.values()].map(k => row(k, depth + 1)));
  };
  const cutRow = (name, k) => el('div', { className: 'cut' },
    el('label', {}, el('input', { type: 'checkbox', onchange: e => { cut.on[k] = e.target.checked; redraw(); } }), ' ' + name),
    el('input', { type: 'range', min: 0, max: 1, step: .002, value: .5, 'ariaLabel': name + ' 단면 위치', oninput: e => { cut.at[k] = +e.target.value; redraw(); } }),
    el('button', { type: 'button', className: 'line', textContent: '뒤집기', onclick: () => { cut.flip[k] = -cut.flip[k]; redraw(); } }));
  panel.replaceChildren(
    el('strong', {}, '단면'), cutRow('X', 0), cutRow('Y', 1), cutRow('Z', 2),
    el('strong', {}, `파츠 ${parts.length}개`), ...[...root.kids.values()].map(k => row(k, 0)));
  function choose(k) {  // 누른 파츠를 3D에서 주황으로, 트리에서 펼쳐서 표시
    picked = k;
    for (const n of nodes) n.label.classList.remove('sel');
    if (k >= 0) {
      for (let n = leafOf[k].up; n && n.el; n = n.up) n.el.open = true;
      leafOf[k].label.classList.add('sel');
      leafOf[k].label.scrollIntoView({ block: 'nearest' });
    }
    redraw();
  }
  sync();
}
