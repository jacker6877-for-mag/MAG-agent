// STEP 3D 보기 (보기 전용). 서버가 삼각형으로 바꿔 준 본문(data.py _step_mesh)을 WebGL2로 그린다.
// 끌기 = 돌리기, Shift+끌기·오른쪽 끌기·두 손가락 = 옮기기, 휠·두 손가락 벌리기 = 확대.
const COLORS3D = [[.62, .68, .76], [.86, .62, .36], [.45, .70, .52], [.80, .50, .55], [.55, .55, .80], [.78, .76, .45], [.42, .68, .74], [.72, .56, .76]];

async function view3d(canvas, src) {
  const r = await fetch(src, { credentials: 'same-origin' });
  if (!r.ok) throw new Error('변환 실패 (' + r.status + ')');
  const buf = await r.arrayBuffer();
  const [nb, nv, ni] = new Uint32Array(buf, 0, 3);
  const counts = new Uint32Array(buf, 12, nb), pos = new Float32Array(buf, 12 + 4 * nb, nv * 3);
  const idx = new Uint32Array(buf, 12 + 4 * nb + 12 * nv, ni);
  const gl = canvas.getContext('webgl2');
  if (!gl) throw new Error('이 브라우저는 3D 보기(WebGL2)를 지원하지 않습니다.');

  const lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < pos.length; i++) { const k = i % 3; if (pos[i] < lo[k]) lo[k] = pos[i]; if (pos[i] > hi[k]) hi[k] = pos[i]; }
  const c = lo.map((v, k) => (v + hi[k]) / 2), rad = Math.hypot(...lo.map((v, k) => hi[k] - v)) / 2 || 1;

  const sh = (type, text) => { const s = gl.createShader(type); gl.shaderSource(s, text); gl.compileShader(s); return s; };
  const prog = gl.createProgram();
  gl.attachShader(prog, sh(gl.VERTEX_SHADER, `#version 300 es
    in vec3 p; uniform mat3 R; uniform vec4 c; uniform vec4 s; out vec3 v;
    void main() { v = R * (p - c.xyz) / c.w; gl_Position = vec4(v.xy * s.xy + s.zw, -v.z, 1.); }`));
  // 면의 방향은 화면 미분으로 구한다 → 법선 자료를 보내지 않아도 된다
  gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, `#version 300 es
    precision highp float; in vec3 v; uniform vec3 col; out vec4 o;
    void main() { vec3 n = normalize(cross(dFdx(v), dFdy(v))); o = vec4(col * (.3 + .7 * abs(n.z)), 1.); }`));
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
  gl.clearColor(1, 1, 1, 1);
  const U = n => gl.getUniformLocation(prog, n);

  const cam = { yaw: -.6, pitch: .45, zoom: .9, x: 0, y: 0 };
  let queued = false;
  const draw = () => {
    queued = false;
    const w = canvas.clientWidth * devicePixelRatio | 0, hgt = canvas.clientHeight * devicePixelRatio | 0;
    if (canvas.width !== w || canvas.height !== hgt) { canvas.width = w; canvas.height = hgt; }
    gl.viewport(0, 0, w, hgt);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    // Z가 위. 보는 방향 = Rx(pitch − 90°) · Rz(yaw), 열 우선으로 넣는다
    const ca = Math.cos(cam.yaw), sa = Math.sin(cam.yaw), b = cam.pitch - Math.PI / 2, cb = Math.cos(b), sb = Math.sin(b);
    gl.uniformMatrix3fv(U('R'), false, [ca, cb * sa, sb * sa, -sa, cb * ca, sb * ca, 0, -sb, cb]);
    gl.uniform4f(U('c'), c[0], c[1], c[2], rad);
    gl.uniform4f(U('s'), cam.zoom * Math.min(1, hgt / w), cam.zoom * Math.min(1, w / hgt), cam.x, cam.y);
    let at = 0;
    counts.forEach((n, k) => { gl.uniform3fv(U('col'), COLORS3D[k % COLORS3D.length]); gl.drawElements(gl.TRIANGLES, n, gl.UNSIGNED_INT, at * 4); at += n; });
  };
  const redraw = () => { if (!queued) { queued = true; requestAnimationFrame(draw); } };

  const pts = new Map();
  const spread = () => { const [a, b] = [...pts.values()]; return { d: Math.hypot(a.x - b.x, a.y - b.y), x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }; };
  const pan = (dx, dy) => { cam.x += 2 * dx / canvas.clientWidth; cam.y -= 2 * dy / canvas.clientHeight; };
  canvas.addEventListener('pointerdown', e => { canvas.setPointerCapture(e.pointerId); pts.set(e.pointerId, { x: e.clientX, y: e.clientY }); });
  canvas.addEventListener('pointermove', e => {
    const p = pts.get(e.pointerId);
    if (!p) return;
    const before = pts.size === 2 ? spread() : null, dx = e.clientX - p.x, dy = e.clientY - p.y;
    p.x = e.clientX; p.y = e.clientY;
    if (before) { const now = spread(); cam.zoom *= now.d / (before.d || 1); pan(now.x - before.x, now.y - before.y); }
    else if (e.shiftKey || e.buttons === 2) pan(dx, dy);
    else { cam.yaw += dx * .01; cam.pitch = Math.max(-Math.PI / 2, Math.min(Math.PI / 2, cam.pitch + dy * .01)); }
    redraw();
  });
  for (const t of ['pointerup', 'pointercancel']) canvas.addEventListener(t, e => pts.delete(e.pointerId));
  canvas.addEventListener('wheel', e => { e.preventDefault(); cam.zoom *= Math.exp(-e.deltaY * .001); redraw(); }, { passive: false });
  canvas.addEventListener('contextmenu', e => e.preventDefault());
  new ResizeObserver(redraw).observe(canvas);
  redraw();
  return nb;
}
