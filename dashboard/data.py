"""대시보드 데이터 읽기 (읽기 전용). 게시판·git·세션 기록에서 화면용 dict를 만든다."""
import datetime as dt
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
from array import array
from collections import defaultdict
from pathlib import Path
from xml.etree import ElementTree

import yaml

AGENTS = [("requirements", "요구사항"), ("main", "메인"), ("parts", "부품"), ("guide", "설계 지침"), ("mech", "기구"),
          ("sch", "회로"), ("sch-verify", "회로 검증"), ("pcb", "PCB"), ("pcb-verify", "PCB 검증"),
          ("bom", "BOM"), ("fw", "펌웨어")]
NAMES = dict(AGENTS)
ALIAS = {"sch-pcb": "sch"}  # 옛 이름
BRANCH = {"sch": "sch-pcb-core", "sch-verify": "sch-pcb-core"}  # 나머지는 <에이전트>-core
FOLDERS = ("01-Open", "02-Claimed", "03-Waiting", "04-Closed")
LIVE = {"open", "claimed", "running", "waiting", "needs_approval"}
ID_RE = re.compile(r"[RT]-[A-Za-z0-9.\-]+")  # fullmatch로 쓴다
SHA_RE = re.compile(r"[0-9a-f]{7,40}")

if os.name == "nt":
    # 게시판(bus.py)이 요청 파일을 옮기는 순간에 우리가 열고 있어도 막지 않게 FILE_SHARE_DELETE로 연다.
    import ctypes
    import msvcrt
    from ctypes import wintypes
    _CreateFileW = ctypes.windll.kernel32.CreateFileW
    _CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                             wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    _CreateFileW.restype = wintypes.HANDLE

    def read_bytes(path):
        h = _CreateFileW(str(path), 0x80000000, 7, None, 3, 0x80, None)  # GENERIC_READ, 공유 R|W|D, OPEN_EXISTING
        if h is None or h == ctypes.c_void_p(-1).value:
            raise OSError(f"열 수 없음: {path}")
        with os.fdopen(msvcrt.open_osfhandle(h, os.O_RDONLY), "rb") as f:
            return f.read()
else:
    def read_bytes(path):
        return Path(path).read_bytes()


def read_json(path):
    """깨졌거나(쓰는 중) 없는 파일은 None."""
    try:
        return json.loads(read_bytes(path).decode("utf-8", "replace"))
    except (OSError, ValueError):
        return None


def git(repo, *args):
    try:
        r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, timeout=20)
        return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def alias(name):
    return ALIAS.get(name, name)


def def_path(agent):
    return (".claude/skills/requirements-interview/SKILL.md" if agent == "requirements"
            else f".claude/agents/{agent}.md")


def projects(root):
    try:
        return sorted(p.name for p in (Path(root) / "projects").iterdir()
                      if not p.name.startswith("_") and (p / "98-Bus" / "events.jsonl").is_file())
    except OSError:
        return []


def registry(repo, ref):
    """에이전트 정의 유무·주제 담당·허용 도구 수. 주 체크아웃이 다른 브랜치일 수 있어 git ref에서 읽는다."""
    files = set(git(repo, "ls-tree", "-r", "--name-only", ref, ".claude/agents",
                    ".claude/skills/requirements-interview").split("\n"))

    def y(path):
        try:
            v = yaml.safe_load(git(repo, "show", f"{ref}:{path}"))
        except yaml.YAMLError:
            v = None
        return v if isinstance(v, dict) else {}

    topics = {k: (v or {}).get("owner") for k, v in (y("shared/bus/topics.yaml").get("topics") or {}).items()}
    tools = {alias(k): len((v or {}).get("allowed_tools") or [])
             for k, v in (y("shared/bus/agents.yaml").get("agents") or {}).items()}
    return {"defs": {a: def_path(a) in files for a, _ in AGENTS}, "topics": topics, "tools": tools}


def load_bus(pdir):
    bus = Path(pdir) / "98-Bus"
    reqs, events = [], []
    for folder in FOLDERS:
        for p in sorted((bus / folder).glob("*.json")):
            r = read_json(p)
            if isinstance(r, dict) and r.get("req_id"):
                reqs.append(r)
    try:
        lines = read_bytes(bus / "events.jsonl").decode("utf-8", "replace").splitlines()
    except OSError:
        lines = []
    for line in lines:
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if isinstance(e, dict) and e.get("req_id"):
            events.append(e)
    return reqs, events


def _owner(topic, topics):
    return alias(topics.get(topic) or str(topic).split(".")[0])


def _run_state(mine):
    st = {i["status"] for i in mine}
    if st & {"running", "claimed"}:
        return "running"
    if "needs_approval" in st:
        return "approval"
    if st & {"waiting", "open"}:
        return "waiting"
    if mine and max(mine, key=lambda i: i["updated"] or "")["status"] in ("blocked", "failed", "unhandled"):
        return "stuck"
    return "idle"


WATCH_STALE_SECS = 120  # status.json이 이보다 오래되면 감시가 꺼진 것


def watch(pdir, now):
    """watch.py가 쓴 98-Bus/watch/status.json을 읽는다. 없거나 깨졌거나 오래됐으면 {"stale": True}만 (진행 값은 숨긴다)."""
    j = read_json(Path(pdir) / "98-Bus" / "watch" / "status.json")
    try:
        at = dt.datetime.fromisoformat(j["at"])
        if at.tzinfo is None:
            at = at.astimezone()
        if (now - at).total_seconds() > WATCH_STALE_SECS:
            return {"stale": True}
    except (TypeError, KeyError, ValueError):
        return {"stale": True}
    reqs = j.get("requests")
    progs = j.get("programs")
    table = j.get("stage_table")
    return {**j, "stale": False,
            "requests": [r for r in reqs if isinstance(r, dict)] if isinstance(reqs, list) else [],
            "programs": [g for g in progs if isinstance(g, dict)] if isinstance(progs, list) else [],
            "stage_table": table if isinstance(table, dict) else {}}


def state(root, project, reg, sessions=None, now=None):
    """sessions: session_index()의 결과. 주면 요청·에이전트마다 토큰 [입력, 출력, 캐시 쓰기, 캐시 읽기]를 붙인다."""
    sessions, counted = sessions or {}, set()
    pdir = Path(root) / "projects" / project
    reqs, events = load_bus(pdir)
    cost, last = defaultdict(float), {}
    for e in events:
        if isinstance(e.get("cost_usd"), (int, float)):
            cost[e["req_id"]] += e["cost_usd"]
        last[e["req_id"]] = e.get("at")
    items = []
    for r in reqs:
        res = read_json(pdir / "99-Agent" / Path(str(r["result"])).name) if r.get("result") else None
        summary = (res.get("summary") if isinstance(res, dict) else None) or r.get("detail") or ""
        sid = r.get("session_id")
        tok = tokens_of(sessions.get(sid, [])) if sid and sid not in counted else [0, 0, 0, 0]
        counted.add(sid)
        items.append({
            "id": r["req_id"], "topic": r.get("topic"), "from": alias(r.get("from") or "?"),
            "owner": _owner(r.get("topic"), reg["topics"]), "status": str(r.get("status") or "?"),
            "parent": r.get("parent"), "root": r.get("root"), "created": r.get("created"),
            "updated": last.get(r["req_id"]) or r.get("created"), "cost": round(cost[r["req_id"]], 2),
            "runs": r.get("runs"), "goal": str(r.get("goal") or "")[:200], "summary": str(summary)[:300], "tok": tok})
    items.sort(key=lambda i: i["updated"] or "", reverse=True)

    solo = []  # 게시판 요청에 속하지 않는 결과 (요구사항 인터뷰 등)
    for p in sorted((pdir / "99-Agent").glob("*.json")):
        if not p.name.startswith("R-"):
            j = read_json(p)
            if isinstance(j, dict):
                solo.append({"id": p.stem, "agent": alias(str(j.get("agent"))), "status": str(j.get("status") or ""),
                             "created": str(j.get("created") or ""), "summary": str(j.get("summary") or "")[:300]})
    solo.sort(key=lambda x: x["created"])

    w = watch(pdir, now or dt.datetime.now().astimezone())
    running = {}  # 에이전트 → 실행 중 요청 진행 (없으면 None)
    for r in w.get("requests", []):
        running.setdefault(alias(str(r.get("agent"))), r)
    agents = []
    for key, name in AGENTS:
        pr = running.get(key)
        mine = [i for i in items if i["owner"] == key]
        own = [s for s in solo if s["agent"] == key]
        used = any(i["status"] == "done" for i in mine) or bool(own)
        latest = next((i for i in mine if i["summary"]), None) or (own[-1] if own else None)
        agents.append({
            "key": key, "name": name,
            "dev": "실사용" if used else "개발 중" if reg["defs"].get(key) else "미개발",
            "run": _run_state(mine), "requests": len(mine),
            "live": sum(i["status"] in LIVE for i in mine),
            "cost": round(sum(i["cost"] for i in mine), 2),
            "tok": [sum(i["tok"][n] for i in mine) for n in range(4)],
            "summary": latest["summary"] if latest else "",
            "last_id": latest["id"] if latest else None,
            "updated": mine[0]["updated"] if mine else None,
            "progress": {k: pr.get(k) for k in ("req_id", "stage_name", "stage_no", "stage_total", "pct", "eta", "delayed")}
            if pr else None})

    pairs = {}
    for i in items:
        p = pairs.setdefault((i["from"], i["owner"]),
                             {"src": i["from"], "dst": i["owner"], "count": 0, "live": 0, "topics": []})
        p["count"] += 1
        p["live"] += i["status"] in LIVE
        if i["topic"] not in p["topics"]:
            p["topics"].append(i["topic"])

    recent = [{"at": e.get("at"), "id": e["req_id"], "topic": e.get("topic"), "agent": alias(str(e.get("agent"))),
               "from": e.get("from_status"), "to": e.get("to_status"), "detail": str(e.get("detail") or "")[:160]}
              for e in events if e.get("to_status") != "claimed"][-50:][::-1]
    return {"project": project, "agents": agents, "pairs": list(pairs.values()), "events": recent,
            "requests": items, "solo": solo, "watch": w}


def request_detail(root, project, rid):
    """rid는 호출 쪽에서 ID_RE로 검사한 값이어야 한다."""
    pdir = Path(root) / "projects" / project
    reqs, events = load_bus(pdir)
    req = next((r for r in reqs if r["req_id"] == rid), None)

    def run_no(p):
        tail = p.stem[len(rid) + 1:]
        return int(tail) if tail.isdigit() else 0

    files = sorted((pdir / "99-Agent").glob(f"{rid}.*.json"), key=run_no) if req else []
    if not req and (pdir / "99-Agent" / f"{rid}.json").is_file():
        files = [pdir / "99-Agent" / f"{rid}.json"]
    results = [j for j in (read_json(p) for p in files) if isinstance(j, dict)]
    if not req and not results:
        return None
    if req:
        req = {k: v for k, v in req.items() if k not in ("launch", "session_id")}
    for a in (results[-1].get("artifacts") or []) if results else []:  # 마지막 결과물 중 화면에서 볼 수 있는 것 표시
        if isinstance(a, dict):
            f = _art_file(root, project, a.get("path"))
            a["view"] = VIEWABLE[f.suffix.lower()][0] if f else None
    return {"request": req, "results": results,
            "events": [e for e in events if e["req_id"] == rid]}


# 화면에서 바로 볼 수 있는 산출물: 확장자 → (보는 방식, Content-Type)
VIEWABLE = {".png": ("img", "image/png"), ".jpg": ("img", "image/jpeg"), ".jpeg": ("img", "image/jpeg"),
            ".svg": ("img", "image/svg+xml"), ".html": ("frame", "text/html; charset=utf-8"),
            ".pdf": ("pdf", "application/pdf")}
VIEWABLE.update({e: ("frame", "text/plain; charset=utf-8")
                 for e in (".yaml", ".yml", ".json", ".md", ".txt", ".csv", ".xml", ".py", ".rpt", ".cir")})
ART_MAX = 20 * 1024 * 1024
# KiCad 회로도·PCB는 kicad-cli로 시트별·층별 SVG를 만들고 부품 위치·넷 형상을 뽑아 화면의 동시 보기(vieweda.js)에 보낸다
KICAD = (".kicad_sch", ".kicad_pcb")
VIEWABLE.update({e: ("eda", "application/json") for e in KICAD})
PCB_EXTRA = ("F.SilkS", "B.SilkS", "F.CrtYd", "B.CrtYd", "Edge.Cuts")  # 구리 층 말고 보여 줄 층
PART_TYPE = {".svg": "image/svg+xml", ".json": "application/json; charset=utf-8", ".bin": "application/octet-stream"}
PART_RE = re.compile(r"[A-Za-z0-9._-]{1,60}")
KICAD_CLI = shutil.which("kicad-cli") or r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"
# STEP은 solidcraft-cli로 삼각형으로 바꿔 화면의 3D 보기(view3d.js)에 보낸다. 그 프로그램이 없는 PC에서는 "미리보기 없음"
STEP_CLI = shutil.which("solidcraft-cli")
if STEP_CLI:
    VIEWABLE.update({e: ("3d", "application/octet-stream") for e in (".step", ".stp")})
VIEW_CACHE = Path(tempfile.gettempdir()) / "dashboard-view"  # shortcut: 지우지 않고 쌓인다, 커지면 오래된 것부터 지우기


def _sexp(text):
    """KiCad S-식 → 중첩 리스트. 따옴표 글자와 낱말 모두 str로 둔다."""
    stack = [[]]
    for m in re.finditer(r'\(|\)|"((?:[^"\\]|\\.)*)"|[^\s()]+', text):
        if m[0] == "(":
            stack.append([])
        elif m[0] == ")":
            done = stack.pop()
            stack[-1].append(done)
        else:
            stack[-1].append(m[1] if m[1] is not None else m[0])
    return stack[0][0]


def _kids(node, name):
    return [c for c in node if isinstance(c, list) and c and c[0] == name]


def _one(node, name):
    return next(iter(_kids(node, name)), None)


def _xy(node, name="at"):
    c = _one(node, name)
    return (float(c[1]), float(c[2])) if c else (0.0, 0.0)


def _prop(node, name):
    return next((c[2] for c in _kids(node, "property") if c[1] == name), "")


def _pcb_meta(tree):
    """PCB → 층 이름, 풋프린트 상자, 넷별 배선·비아·패드(넷 강조), 풋프린트별 패드 모양(부품 강조). 좌표는 mm, SVG와 같은 틀."""
    table = {c[1]: c[2] for c in _kids(tree, "net") if len(c) > 2}  # 옛 형식: (net 5 "GND")

    def net(node):
        c = _one(node, "net")
        name = (table.get(c[1], "") if len(c) == 2 and c[1] in table else c[-1]) if c and len(c) > 1 else ""
        return name.replace("{slash}", "/")  # PCB 파일은 이름 속 /를 이렇게 적는다. 넷리스트와 맞춘다
    nets = defaultdict(lambda: {"l": [], "c": [], "p": []})  # 배선 토막, 비아, 패드([부품, 그 부품 패드 목록의 몇 번째])
    r3 = lambda v: round(v, 3)  # noqa: E731
    for seg in _kids(tree, "segment") + _kids(tree, "arc"):
        pts = [_xy(seg, k) for k in ("start", "mid", "end") if _one(seg, k)]
        w = float((_one(seg, "width") or [0, 0.2])[1])
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):  # 호는 두 토막 직선으로 그린다
            nets[net(seg)]["l"].append([r3(x1), r3(y1), r3(x2), r3(y2), w, (_one(seg, "layer") or [0, ""])[1]])
    for via in _kids(tree, "via"):
        x, y = _xy(via)
        nets[net(via)]["c"].append([r3(x), r3(y), float((_one(via, "size") or [0, 0.6])[1]) / 2])
    fps, pads = {}, {}
    for fp in _kids(tree, "footprint"):
        at = _one(fp, "at") or ["at", 0, 0]
        x, y, a = float(at[1]), float(at[2]), math.radians(float(at[3]) if len(at) > 3 else 0)
        box, land = [x - .5, y - .5, x + .5, y + .5], []
        ref = _prop(fp, "Reference")
        for pad in _kids(fp, "pad"):
            px, py = _xy(pad)
            sx, sy = _xy(pad, "size")
            ax, ay = x + px * math.cos(a) + py * math.sin(a), y - px * math.sin(a) + py * math.cos(a)
            h = max(sx, sy) / 2
            box = [min(box[0], ax - h), min(box[1], ay - h), max(box[2], ax + h), max(box[3], ay + h)]
            if net(pad) and ref:
                nets[net(pad)]["p"].append([ref, len(land)])  # 넷 강조가 패드 모양 그대로 그리도록
            elif net(pad):
                nets[net(pad)]["c"].append([r3(ax), r3(ay), min(sx, sy) / 2])
            # 패드 모양: 가운데, 크기, 각도(파일의 패드 각도는 풋프린트 회전이 이미 든 값), 모서리 반지름
            shape, pat = (pad[3] if len(pad) > 3 else ""), _one(pad, "at") or []
            rr = min(sx, sy) * (.5 if shape in ("circle", "oval") else float((_one(pad, "roundrect_rratio") or [0, .25])[1]) if shape == "roundrect" else 0)
            lay = (_one(pad, "layers") or [0, ""])[1]  # 끝 둘: 핀 번호, 층(F.Cu·B.Cu, 관통은 *)
            land.append([r3(ax), r3(ay), sx, sy, float(pat[3]) if len(pat) > 3 else 0, r3(rr), pad[1], lay if lay in ("F.Cu", "B.Cu") else "*"])
            if shape == "custom":  # 모양이 도형으로 따로 적힌 패드(모서리 깎은 패드, 고리 패드): 도형을 패드 각도로 돌려 보드 좌표로
                pa = math.radians(float(pat[3]) if len(pat) > 3 else 0)
                spot = lambda qx, qy: (r3(ax + qx * math.cos(pa) + qy * math.sin(pa)), r3(ay - qx * math.sin(pa) + qy * math.cos(pa)))  # noqa: E731
                for prim in (_one(pad, "primitives") or [])[1:]:
                    if not isinstance(prim, list):
                        continue
                    if prim[0] == "gr_poly":
                        land[-1].append(["p", *[v for c in _kids(_one(prim, "pts") or [], "xy") for v in spot(float(c[1]), float(c[2]))]])
                    elif prim[0] == "gr_circle" and _one(prim, "center") and _one(prim, "end"):
                        (qx, qy), (ex, ey) = _xy(prim, "center"), _xy(prim, "end")
                        land[-1].append(["c", *spot(qx, qy), r3(math.hypot(ex - qx, ey - qy)), float((_one(prim, "width") or [0, 0])[1])])
        if ref:
            fps[ref] = [r3(v) for v in box]
            pads[ref] = land
    nets.pop("", None)
    layers = [(c[1], c[3] if len(c) > 3 else c[1]) for c in (_one(tree, "layers") or [])[1:]
              if isinstance(c, list) and len(c) > 2 and (c[1].endswith(".Cu") or c[1] in PCB_EXTRA)]
    return layers, fps, dict(nets), pads


def _arc(a, m, b, n=8):
    """세 점(시작·중간·끝)을 지나는 호 → 꺾은선 점들."""
    (ax, ay), (bx, by), (cx, cy) = a, m, b
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-9:
        return [a, b]
    sa, sb, sc = ax * ax + ay * ay, bx * bx + by * by, cx * cx + cy * cy
    ux, uy = (sa * (by - cy) + sb * (cy - ay) + sc * (ay - by)) / d, (sa * (cx - bx) + sb * (ax - cx) + sc * (bx - ax)) / d
    r, t0 = math.hypot(ax - ux, ay - uy), math.atan2(ay - uy, ax - ux)
    d1, d2 = (math.atan2(by - uy, bx - ux) - t0) % math.tau, (math.atan2(cy - uy, cx - ux) - t0) % math.tau
    sweep = d2 if d1 <= d2 else d2 - math.tau  # 중간 점을 지나는 쪽으로 돈다
    return [(ux + r * math.cos(t0 + sweep * i / n), uy + r * math.sin(t0 + sweep * i / n)) for i in range(n + 1)]


def _hull(pts):
    """점들을 감싸는 볼록 윤곽 (Andrew monotone chain)."""
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts

    def half(seq):
        out = []
        for p in seq:
            while len(out) >= 2 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    return half(pts) + half(pts[::-1])


# 심벌 방향 → 화면 좌표 행렬 (x1, y1, x2, y2). 라이브러리 좌표는 Y가 위, 시트는 Y가 아래
SYM_ROT = {0: (1, 0, 0, -1), 90: (0, -1, -1, 0), 180: (-1, 0, 0, 1), 270: (0, 1, 1, 0)}


def _sheet_meta(tree, pin_net, net_names):
    """회로도 한 장 → 누를 수 있는 부품 상자, 넷이 붙은 선, 넷 이름표(라벨·전원 심벌) 상자. pin_net: (부품 번호, 핀 번호) → 넷 이름."""
    libs = {}
    for lib in _kids(_one(tree, "lib_symbols") or [], "symbol"):
        pins, pts, draw = [], [], []  # draw: 심벌 그림 (unit, 닫힘, 점들) 또는 (unit, 'c', cx, cy, r)
        for sub in _kids(lib, "symbol"):
            unit = int(sub[1].rsplit("_", 2)[-2]) if sub[1].rsplit("_", 2)[-2:-1] and sub[1].rsplit("_", 2)[-2].isdigit() else 0
            for pin in _kids(sub, "pin"):
                pins.append((unit, (_one(pin, "number") or [0, ""])[1], *_xy(pin)))
                pts.append((unit, *_xy(pin)))
                pat, plen = _one(pin, "at") or [], float((_one(pin, "length") or [0, 0])[1])
                pa = math.radians(float(pat[3]) if len(pat) > 3 else 0)
                draw.append((unit, 0, [_xy(pin), (_xy(pin)[0] + plen * math.cos(pa), _xy(pin)[1] + plen * math.sin(pa))]))
            for shape in sub:
                if isinstance(shape, list) and shape[0] in ("rectangle", "polyline", "circle", "arc", "bezier"):
                    for k in ("start", "end", "center", "mid"):
                        if _one(shape, k):
                            pts.append((unit, *_xy(shape, k)))
                    if shape[0] == "rectangle" and _one(shape, "start") and _one(shape, "end"):  # 나머지 두 모서리
                        (ax, ay), (bx, by) = _xy(shape, "start"), _xy(shape, "end")
                        pts += [(unit, ax, by), (unit, bx, ay)]
                        draw.append((unit, 1, [(ax, ay), (bx, ay), (bx, by), (ax, by)]))
                    line = [(float(c[1]), float(c[2])) for c in _kids(_one(shape, "pts") or [], "xy")]
                    if shape[0] == "arc" and all(_one(shape, k) for k in ("start", "mid", "end")):
                        line = _arc(_xy(shape, "start"), _xy(shape, "mid"), _xy(shape, "end"))
                    if len(line) > 1:  # 채운 도형이나 처음과 끝이 같은 꺾은선은 닫힌 것
                        fill = (_one(_one(shape, "fill") or [], "type") or [0, "none"])[1]
                        draw.append((unit, int(shape[0] != "arc" and (fill != "none" or line[0] == line[-1])), line))
                    if shape[0] == "circle" and _one(shape, "center") and _one(shape, "radius"):
                        (cx, cy), rad = _xy(shape, "center"), float(_one(shape, "radius")[1])
                        pts += [(unit, cx + rad * math.cos(t * math.pi / 4), cy + rad * math.sin(t * math.pi / 4)) for t in range(8)]
                        draw.append((unit, "c", cx, cy, rad))
                    pts += [(unit, float(c[1]), float(c[2])) for c in _kids(_one(shape, "pts") or [], "xy")]
        libs[lib[1]] = (pins, pts, draw)
    key = lambda x, y: (round(x, 2), round(y, 2))  # noqa: E731
    syms, pin_at, marks = [], {}, []  # marks: (상자, 닿는 점, 선이 없을 때 쓸 넷 이름)
    for sym in _kids(tree, "symbol"):
        lib = libs.get((_one(sym, "lib_name") or _one(sym, "lib_id") or [0, ""])[1])
        if not lib:
            continue
        at = _one(sym, "at") or ["at", 0, 0, 0]
        x, y = float(at[1]), float(at[2])
        x1, y1, x2, y2 = SYM_ROT.get(int(float(at[3])) % 360 if len(at) > 3 else 0, SYM_ROT[0])
        mirror = (_one(sym, "mirror") or [0, ""])[1]
        if mirror == "x":
            x2, y2 = -x2, -y2
        elif mirror == "y":
            x1, y1 = -x1, -y1
        unit = int((_one(sym, "unit") or [0, 1])[1])
        inst = _one(_one(_one(sym, "instances") or [], "project") or [], "path")  # shortcut: 여러 번 쓰인 시트는 첫 번째 것의 번호
        ref = (_one(inst, "reference") or [0, ""])[1] if inst else _prop(sym, "Reference")
        place = lambda lx, ly: (x + x1 * lx + y1 * ly, y + x2 * lx + y2 * ly)  # noqa: E731
        for u, num, lx, ly in lib[0]:
            if u in (0, unit):
                # 전원 심벌(#PWR…)은 넷리스트에 없다 → 값이 곧 넷 이름
                pin_at[key(*place(lx, ly))] = _prop(sym, "Value") if ref.startswith("#") else pin_net.get((ref, num), "")
        pts = [place(lx, ly) for u, lx, ly in lib[1] if u in (0, unit)]
        box = [round(min(p[0] for p in pts) - .6, 2), round(min(p[1] for p in pts) - .6, 2),
               round(max(p[0] for p in pts) + .6, 2), round(max(p[1] for p in pts) + .6, 2)] if pts else None
        shapes = []  # 심벌 그림 그대로 (강조용): ["c", cx, cy, r] 또는 [닫힘, x, y, …]
        for d in lib[2]:
            if d[0] not in (0, unit):
                continue
            if d[1] == "c":
                shapes.append(["c", *[round(v, 2) for v in place(d[2], d[3])], d[4]])
            else:
                shapes.append([d[1], *[round(v, 2) for q in d[2] for v in place(*q)]])
        if box and ref.startswith("#"):  # 전원 심벌·PWR_FLAG: 핀이 닿은 넷의 이름표로 누를 수 있게. 값 글자(GND 등)까지 덮는다
            val = next((q for q in _kids(sym, "property") if q[1] == "Value"), None)
            if val and _one(val, "at"):
                vx, vy = _xy(val)
                half = len(str(val[2])) * .7
                box = [round(min(box[0], vx - half), 2), round(min(box[1], vy - 1.1), 2), round(max(box[2], vx + half), 2), round(max(box[3], vy + 1.1), 2)]
            marks += [(box, key(*place(lx, ly)), _prop(sym, "Value") if ref.startswith("#PWR") else "", shapes) for u, _, lx, ly in lib[0] if u in (0, unit)][:1]
        elif box:
            syms.append([ref, *box, [round(v, 2) for p in _hull(pts) for v in p], shapes])  # 윤곽은 누를 곳
    wires = [[key(float(c[1]), float(c[2])) for c in _kids(_one(w, "pts") or [], "xy")][:2] for w in _kids(tree, "wire")]
    wires = [w for w in wires if len(w) == 2]
    up = {}

    def find(p):
        up.setdefault(p, p)
        while up[p] != p:
            up[p] = up[up[p]]
            p = up[p]
        return p

    def on(p, w):  # 점이 선 위에 있나
        (ax, ay), (bx, by) = w
        return (abs((bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax)) < 1e-6
                and min(ax, bx) - .01 <= p[0] <= max(ax, bx) + .01 and min(ay, by) - .01 <= p[1] <= max(ay, by) + .01)

    def group(p):  # 점이 닿는 선 묶음. 없으면 None
        if p in up:
            return find(p)
        return next((find(w[0]) for w in wires if on(p, w)), None)
    for a, b in wires:
        up[find(a)] = find(b)
    for j in _kids(tree, "junction"):  # 접점은 지나가는 선을 모두 잇는다
        hit = [find(w[0]) for w in wires if on(key(*_xy(j)), w)]
        for h in hit[1:]:
            up[find(h)] = find(hit[0])
    named = {}
    for p, name in pin_at.items():
        g = group(p)
        if g is not None and name:
            named[g] = name
    for kind in ("label", "global_label", "hierarchical_label"):
        for lab in _kids(tree, kind):
            g = group(key(*_xy(lab)))
            hits = [n for n in net_names if n == lab[1] or n.endswith("/" + lab[1])]
            if g is not None and g not in named and len(hits) == 1:
                named[g] = hits[0]
            # 글자 상자는 어림: 글자 수 × 크기. shortcut: 글꼴 폭을 재지 않는다, 상자가 눈에 띄게 어긋나면 SVG의 글자 위치를 읽는다
            x, y = _xy(lab)
            at = _one(lab, "at") or []
            size = float((_one(_one(_one(lab, "effects") or [], "font") or [], "size") or [0, 1.27])[1])
            w, hh = len(lab[1]) * size * 1.05 + (0 if kind == "label" else size * 2.5), size * (1.7 if kind == "label" else 1)
            ang = int(float(at[3])) % 360 if len(at) > 3 else 0
            box = {0: (x, y - hh, x + w, y + hh), 180: (x - w, y - hh, x, y + hh),
                   90: (x - hh, y - w, x + hh, y), 270: (x - hh, y, x + hh, y + w)}.get(ang, (x, y - hh, x + w, y + hh))
            if kind == "label":  # 글자가 선 위쪽(돌린 것은 왼쪽)에만 있다
                box = (box[0], box[1], box[2], y + .3) if ang in (0, 180) else (box[0], box[1], x + .3, box[3])
            marks.append(([round(v, 2) for v in box], key(x, y), hits[0] if len(hits) == 1 else "", []))
    tags = []
    for box, p, fallback, shapes in marks:
        g = group(p)
        name = named.get(g, "") if g is not None else ""
        if name or fallback:
            tags.append([name or fallback, *box, *([shapes] if shapes else [])])  # 전원 심벌은 그림도 (강조용)
    return {"syms": syms, "wires": [[named.get(find(a), ""), a[0], a[1], b[0], b[1]] for a, b in wires], "tags": tags}


def _kicad_view(f, tmp):
    """KiCad 프로젝트 → 동시 보기 자료 폴더: meta.json, 시트별 sch-<n>.svg, 층별 pcb-<n>.svg."""
    # kicad-cli가 원본 폴더에 잠금 파일을 잠깐 만들어 작업 중인 에이전트와 부딪칠 수 있다 → 사본에서 변환
    # shortcut: 같은 폴더의 하위 시트만 복사한다, 하위 폴더에 시트를 두는 프로젝트가 생기면 폴더째 복사로 바꾼다
    src, out = tmp / "src", tmp / "out"
    src.mkdir()
    out.mkdir()
    for g in f.parent.iterdir():
        if g.suffix.lower() in (*KICAD, ".kicad_pro") or g.name.endswith("-lib-table"):
            shutil.copy2(g, src)
    name = next((g.stem for g in src.glob("*.kicad_pro")), f.stem)
    sch = src / f"{name}.kicad_sch" if (src / f"{name}.kicad_sch").is_file() else (src / f.name if f.suffix.lower() == ".kicad_sch" else None)
    pcb = src / f"{name}.kicad_pcb" if (src / f"{name}.kicad_pcb").is_file() else (src / f.name if f.suffix.lower() == ".kicad_pcb" else None)

    def cli(*args):
        subprocess.run([KICAD_CLI, *args], capture_output=True, timeout=60, check=True)

    def box(svg):
        m = re.search(r'viewBox="([^"]+)"', svg.read_text("utf-8", errors="replace")[:2000])
        return [float(v) for v in m[1].split()] if m else [0, 0, 297, 210]
    meta = {"sheets": [], "parts": {}, "pins": {}}
    if sch:
        cli("sch", "export", "svg", "-e", "-o", str(tmp / "s"), str(sch))
        cli("sch", "export", "netlist", "--format", "kicadxml", "-o", str(tmp / "net.xml"), str(sch))
        xml = ElementTree.parse(tmp / "net.xml").getroot()
        meta["parts"] = {c.get("ref"): [c.findtext("value") or "", c.findtext("footprint") or ""] for c in xml.iter("comp")}
        pin_net = {(n.get("ref"), n.get("pin")): net.get("name") for net in xml.iter("net") for n in net.iter("node")}
        meta["pins"] = {net.get("name"): len(list(net.iter("node"))) for net in xml.iter("net")}
        meta["pinfn"] = {}  # 부품 번호 → 핀 번호 → 핀 이름 (PCB 패드에 쓴다)
        for n in xml.iter("node"):
            if n.get("pinfunction"):
                meta["pinfn"].setdefault(n.get("ref"), {})[n.get("pin")] = n.get("pinfunction")

        def sheets(path, title, stem):  # 시트를 위에서부터. SVG 이름은 <루트>-<시트 이름>-<하위 시트 이름>.svg
            tree = _sexp(path.read_text("utf-8", errors="replace"))
            svg = tmp / "s" / f"{stem}.svg"
            if svg.is_file():
                n = len(meta["sheets"])
                shutil.copy2(svg, out / f"sch-{n}.svg")
                meta["sheets"].append({"name": title, "file": f"sch-{n}.svg", "box": box(svg), **_sheet_meta(tree, pin_net, meta["pins"])})
            for sub in _kids(tree, "sheet"):
                child = path.parent / _prop(sub, "Sheetfile")
                if child.is_file() and len(meta["sheets"]) < 50:
                    sheets(child, _prop(sub, "Sheetname"), f"{stem}-{_prop(sub, 'Sheetname')}")
        sheets(sch, sch.stem, sch.stem)
    if pcb:
        layers, fps, nets, pads = _pcb_meta(_sexp(pcb.read_text("utf-8", errors="replace")))
        cli("pcb", "export", "svg", "--mode-multi", "--page-size-mode", "0", "--exclude-drawing-sheet",
            "-l", ",".join(n for n, _ in layers), "-o", str(tmp / "p"), str(pcb))
        shown = []
        for n, (layer, user) in enumerate(layers):
            svg = tmp / "p" / f"{pcb.stem}-{user.replace('.', '_')}.svg"
            if svg.is_file():
                shutil.copy2(svg, out / f"pcb-{n}.svg")
                shown.append({"name": layer, "file": f"pcb-{n}.svg"})
        if shown:
            xs = [v for b in fps.values() for v in b[0::2]] or [0, 297]
            ys = [v for b in fps.values() for v in b[1::2]] or [0, 210]
            meta["pcb"] = {"layers": shown, "box": box(out / shown[0]["file"]), "fit": [min(xs), min(ys), max(xs), max(ys)],
                           "fps": fps, "nets": nets, "pads": pads}
    if not meta["sheets"] and "pcb" not in meta:
        raise ValueError("회로도도 PCB도 변환하지 못함")
    (out / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")), "utf-8")
    return out


def _step_tree(f):
    """STEP의 조립 트리 → {바디 이름: 트리 경로}. 바디 이름은 solidcraft-cli가 붙이는 것과 같게 만든다:
    트리를 위에서부터(자기 솔리드 먼저, 그다음 하위 부품) 돌며 같은 이름의 n번째에 " (n)"을 붙인다
    (2026-12-29 interview-test 조립품 84개를 면 개수로 대조해 확인)."""
    # shortcut: 이름에 작은따옴표가 든 STEP은 이름이 잘린다, 그런 파일이 나오면 STEP 문자열 파서를 쓴다
    text = f.read_text("utf-8", errors="replace")
    ent = {int(m[1]): (m[2], m[3]) for m in re.finditer(r"#(\d+)\s*=\s*([A-Z_0-9]*)\s*\((.*?)\)\s*;", text, re.S)}

    def refs(i):
        return [int(x) for x in re.findall(r"#(\d+)", ent[i][1])]

    def text_of(i, n):  # n번째 따옴표 글자. \X2\…\X0\ 는 UTF-16 글자
        raw = (ent[i][1].split("'") + [""] * 4)[2 * n + 1]
        return re.sub(r"\\X2\\([0-9A-F]+)\\X0\\", lambda m: bytes.fromhex(m[1]).decode("utf-16-be"), raw)

    def of(kind):
        return [i for i in sorted(ent) if ent[i][0] == kind]
    rep, link, kids, child = {}, defaultdict(list), defaultdict(list), set()
    for i in of("SHAPE_DEFINITION_REPRESENTATION"):
        shape, r = refs(i)[:2]
        pd = refs(shape)[-1]
        if ent[pd][0] == "PRODUCT_DEFINITION":
            rep[pd] = r
    for i in of("SHAPE_REPRESENTATION_RELATIONSHIP"):
        x, y = refs(i)[-2:]
        link[x].append(y)
        link[y].append(x)
    for i in of("NEXT_ASSEMBLY_USAGE_OCCURRENCE"):
        parent, c = refs(i)[:2]
        kids[parent].append((text_of(i, 1), c))
        child.add(c)

    def product(pd):
        return text_of(pd, 1) or text_of(refs(refs(pd)[0])[0], 1) or "부품"
    seen, paths = defaultdict(int), {}

    def walk(pd, path):
        solids = [x for r in [rep.get(pd)] + link[rep.get(pd)] if r in ent
                  for x in refs(r) if x in ent and ent[x][0] == "MANIFOLD_SOLID_BREP"]
        for x in solids:
            name = text_of(x, 0)
            seen[name] += 1
            key = name if seen[name] == 1 else f"{name} ({seen[name]})"
            paths[key] = path if len(solids) == 1 and not kids[pd] else path + [key]  # 바디 하나짜리 부품은 부품 이름만
        for name, c in kids[pd]:
            walk(c, path + [name or product(c)])
    for pd in rep:
        if pd not in child:
            walk(pd, [product(pd)])
    return paths


def _step_mesh(f, tmp):
    """STEP → 3D 보기용 본문: uint32 머리말 길이 + 머리말 JSON(4바이트 맞춤) + float32 좌표 + uint32 색인.
    머리말: {"nv": 꼭짓점 수, "ni": 색인 수, "parts": [{"path": 트리 경로, "n": 색인 수}, …]}"""
    subprocess.run([STEP_CLI, "run", "--in", str(f), "--out", str(tmp / "m.obj"), "--quiet"],
                   capture_output=True, timeout=25, check=True)
    pos, idx, names, starts = array("f"), array("I"), [], []
    with open(tmp / "m.obj", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if line.startswith("v "):
                pos.extend(map(float, line.split()[1:4]))
            elif line.startswith("f "):
                v = [int(t.split("/")[0]) - 1 for t in line.split()[1:]]
                for k in range(1, len(v) - 1):  # 삼각형이 아니면 부채꼴로 나눈다
                    idx.extend((v[0], v[k], v[k + 1]))
            elif line.startswith("o "):
                names.append(line[2:].strip())
                starts.append(len(idx))
    if not idx or max(idx) >= len(pos) // 3:
        raise ValueError("빈 모델이거나 색인이 맞지 않음")
    names, starts = names or ["모델"], starts or [0]
    try:
        tree = _step_tree(f)
    except Exception:  # 트리를 못 읽어도 모델은 보여 준다
        tree = {}
    if set(tree) != set(names):  # 이름이 하나라도 안 맞으면 트리를 믿지 않고 바디 이름만 늘어놓는다
        tree = {}
    parts = [{"path": tree.get(n, [n]), "n": b - a} for n, a, b in zip(names, starts, starts[1:] + [len(idx)])]
    head = json.dumps({"nv": len(pos) // 3, "ni": len(idx), "parts": parts}, ensure_ascii=False).encode("utf-8")
    head += b" " * (-len(head) % 4)
    out = tmp / "out"
    out.mkdir()
    (out / "view.bin").write_bytes(array("I", [len(head)]).tobytes() + head + pos.tobytes() + idx.tobytes())
    return out


# 확장자 → (변환 함수, 조각 이름을 안 주면 보낼 조각). 변환 결과는 조각 파일이 든 폴더
CONVERT = {".kicad_sch": (_kicad_view, "meta.json"), ".kicad_pcb": (_kicad_view, "meta.json"),
           ".step": (_step_mesh, "view.bin"), ".stp": (_step_mesh, "view.bin")}


def _converted(f, part=""):
    """바꿔서 보여 주는 파일의 조각 → (본문, Content-Type). 실패하면 None. 같은 내용이면 전에 만든 것을 다시 쓴다."""
    make, first = CONVERT[f.suffix.lower()]
    part = part or first
    if not PART_RE.fullmatch(part) or Path(part).suffix not in PART_TYPE:
        return None
    # KiCad는 폴더의 회로도·PCB를 함께 보여 주므로 어느 파일을 눌러도 같은 보관본을 쓴다
    files = sorted(g for g in f.parent.iterdir() if g.suffix.lower() in KICAD) if f.suffix.lower() in KICAD else [f]
    sig = "|".join(f"{g}|{g.stat().st_mtime_ns}|{g.stat().st_size}" for g in files)
    out = VIEW_CACHE / hashlib.sha1(f"12|{sig}".encode()).hexdigest()
    if not out.is_dir():
        with tempfile.TemporaryDirectory() as tmp:
            try:
                made = make(f, Path(tmp))
                VIEW_CACHE.mkdir(exist_ok=True)
                shutil.move(made, out)  # 다 만든 것만 보관함에 넣는다
            except (OSError, ValueError, subprocess.SubprocessError, ElementTree.ParseError):
                return None
    return (read_bytes(out / part), PART_TYPE[Path(part).suffix]) if (out / part).is_file() else None


def _art_file(root, project, path):
    """산출물 경로(프로젝트 기준 또는 저장소 기준) → 프로젝트 폴더 안에 있고 볼 수 있는 파일. 아니면 None."""
    pdir = (Path(root) / "projects" / project).resolve()
    for base in (pdir, Path(root).resolve()):
        try:
            f = (base / str(path)).resolve()
            if (f.is_relative_to(pdir) and f.suffix.lower() in VIEWABLE and f.is_file()
                    and f.stat().st_size <= ART_MAX):
                return f
        except (OSError, ValueError):
            pass
    return None


def artifact(root, project, rid, n, part=""):
    """마지막 결과의 n번째 산출물 → (본문, Content-Type). 볼 수 없으면 None. rid는 ID_RE로 검사한 값이어야 한다.
    결과 JSON에 적힌 경로만 열기 때문에 임의 경로를 받지 않는다. part는 바꿔서 보여 주는 파일의 조각 이름."""
    d = request_detail(root, project, rid)
    arts = d["results"][-1].get("artifacts") if d and d["results"] else None
    if not isinstance(arts, list) or not 0 <= n < len(arts) or not isinstance(arts[n], dict):
        return None
    f = _art_file(root, project, arts[n].get("path"))
    if not f:
        return None
    if f.suffix.lower() in CONVERT:
        return _converted(f, part)
    return (read_bytes(f), VIEWABLE[f.suffix.lower()][1])


def agent_detail(repo, ref, name, reg):
    branch = BRANCH.get(name, f"{name}-core")
    fmt = ["-20", "--date=short", "--format=%h%x1f%ad%x1f%s"]
    log = git(repo, "log", *fmt, branch) or git(repo, "log", *fmt, f"origin/{branch}")
    if not log:
        branch, log = None, git(repo, "log", *fmt, ref, "--", def_path(name))
    commits = [dict(zip(("h", "at", "s"), line.split("\x1f"))) for line in log.splitlines() if "\x1f" in line]
    return {"key": name, "name": NAMES[name], "def": def_path(name), "has_def": bool(reg["defs"].get(name)),
            "tools": reg["tools"].get(name, 0), "branch": branch, "commits": commits}


def lanes(commits):
    """commits: 최신순 [(해시, [부모…])]. 돌려주는 것: {해시: 줄 번호}. 첫 부모가 같은 줄을 잇는다."""
    slots, out = [], {}
    for h, parents in commits:
        if h in slots:
            lane = slots.index(h)
            slots = [None if s == h else s for s in slots]
        elif None in slots:
            lane = slots.index(None)
        else:
            lane = len(slots)
            slots.append(None)
        out[h] = lane
        for n, p in enumerate(parents):
            if n == 0 and p not in slots:
                slots[lane] = p
            elif p not in slots:
                if None in slots:
                    slots[slots.index(None)] = p
                else:
                    slots.append(p)
        while slots and slots[-1] is None:
            slots.pop()
    return out


def git_graph(repo, limit=300):
    rows = [line.split("\x1f") for line in git(
        repo, "log", "--branches", "--remotes", "--date-order", f"-n{limit}",
        "--format=%H%x1f%P%x1f%D%x1f%at%x1f%s").splitlines()]
    rows = [r for r in rows if len(r) == 5]
    lane = lanes([(r[0], r[1].split()) for r in rows])
    n = len(rows)
    commits = [{"h": r[0], "p": r[1].split(), "at": int(r[3] or 0), "s": r[4][:200],
                "refs": [x.strip().replace("HEAD -> ", "") for x in r[2].split(",")
                         if x.strip() and "HEAD" != x.strip() and not x.strip().endswith("/HEAD")],
                "lane": lane[r[0]], "x": n - 1 - k} for k, r in enumerate(rows)]
    return {"commits": commits, "lanes": max(lane.values(), default=-1) + 1}


def commit_detail(repo, sha):
    """sha는 호출 쪽에서 SHA_RE로 검사한 값. docs/HANDOFF.md는 뺀다(기록 문서가 아니라 작업 결과만 본다)."""
    head = git(repo, "show", "-s", "--date=iso-strict", "--format=%H%x1f%P%x1f%an%x1f%ad%x1f%s%x1f%b", sha)
    f = head.rstrip("\n").split("\x1f")
    if len(f) != 6:
        return None
    parents = f[1].split()
    base = ["-c", "core.quotepath=off"]
    stat = (git(repo, *base, "diff", "--numstat", parents[0], f[0]) if parents
            else git(repo, *base, "show", "--numstat", "--format=", f[0]))
    files, groups, handoff = [], {}, False
    for line in stat.splitlines():
        p = line.split("\t")
        if len(p) != 3:
            continue
        if p[2] == "docs/HANDOFF.md":
            handoff = True
            continue
        add, rem = (int(x) if x.isdigit() else 0 for x in p[:2])
        files.append({"path": p[2], "add": add, "del": rem})
        top = "/".join(p[2].split("/")[:2]) if p[2].startswith(("docs/", "shared/", ".claude/")) else p[2].split("/")[0]
        g = groups.setdefault(top, {"dir": top, "files": 0, "add": 0, "del": 0})
        g["files"] += 1
        g["add"] += add
        g["del"] += rem
    return {"h": f[0], "parents": parents, "author": f[2], "at": f[3], "subject": f[4],
            "body": "\n".join(x for x in f[5].splitlines() if not x.startswith("Co-Authored-By:")).strip()[:4000],
            "files": files[:200], "file_count": len(files), "handoff": handoff,
            "groups": sorted(groups.values(), key=lambda g: -(g["add"] + g["del"]))}


_tok_cache = {}  # {경로: (mtime, size, {날짜: [입력, 출력, 캐시 쓰기, 캐시 읽기]})}


def _session_tokens(path):
    st = path.stat()
    hit = _tok_cache.get(path)
    if hit and hit[:2] == (st.st_mtime, st.st_size):
        return hit[2]
    days, seen = defaultdict(lambda: [0, 0, 0, 0]), set()
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            if '"usage"' not in line:
                continue
            try:
                j = json.loads(line)
                msg = j["message"]
                u = msg["usage"]
                key = (msg.get("id"), j.get("requestId"))
                if key != (None, None):
                    if key in seen:  # 같은 응답이 여러 줄로 기록된다
                        continue
                    seen.add(key)
                day = dt.datetime.fromisoformat(j["timestamp"].replace("Z", "+00:00")).astimezone().date().isoformat()
                d = days[day]
                for n, k in enumerate(("input_tokens", "output_tokens", "cache_creation_input_tokens",
                                       "cache_read_input_tokens")):
                    d[n] += int(u.get(k) or 0)
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
    _tok_cache[path] = (st.st_mtime, st.st_size, dict(days))
    return _tok_cache[path][2]


def session_index(root, claude_home):
    """{세션 ID: [기록 파일…]}. 하위 에이전트 기록(<세션>/subagents/*.jsonl)은 그 세션에 붙인다."""
    prefix = re.sub(r"[^A-Za-z0-9]", "-", str(Path(root)))
    idx = {}
    try:
        dirs = [d for d in (Path(claude_home) / "projects").iterdir() if d.name.startswith(prefix)]
    except OSError:
        return idx
    for d in dirs:
        for f in d.rglob("*.jsonl"):
            parts = f.relative_to(d).parts
            idx.setdefault(parts[0][:-6] if len(parts) == 1 else parts[0], []).append(f)
    return idx


def tokens_of(paths, days=None):
    """기록 파일들의 토큰 합 [입력, 출력, 캐시 쓰기, 캐시 읽기]. days를 주면 그 날짜만."""
    tot = [0, 0, 0, 0]
    for p in paths:
        try:
            by_day = _session_tokens(p)
        except OSError:
            continue
        for day, v in by_day.items():
            if days is None or day in days:
                for n in range(4):
                    tot[n] += v[n]
    return tot


def usage(root, claude_home, today, reg=None):
    """게시판 비용(모든 프로젝트)과 이 저장소 세션의 토큰. today: datetime.date."""
    week = {(today - dt.timedelta(days=n)).isoformat() for n in range(7)}
    t = today.isoformat()
    topics = (reg or {}).get("topics", {})
    sessions = session_index(root, claude_home)
    cost = {"today": 0.0, "week": 0.0, "total": 0.0}
    by_agent, by_day, tok_agent, counted = defaultdict(float), defaultdict(float), defaultdict(int), set()
    for p in projects(root):
        reqs, events = load_bus(Path(root) / "projects" / p)
        for e in events:
            c = e.get("cost_usd")
            if not isinstance(c, (int, float)):
                continue
            day = str(e.get("at"))[:10]
            cost["total"] += c
            by_agent[alias(str(e.get("agent")))] += c
            if day in week:
                cost["week"] += c
                by_day[day] += c
            if day == t:
                cost["today"] += c
        for r in reqs:
            sid = r.get("session_id")
            if sid and sid not in counted:
                counted.add(sid)
                tok_agent[_owner(r.get("topic"), topics)] += sum(tokens_of(sessions.get(sid, [])))
    every = [f for fs in sessions.values() for f in fs]
    total = tokens_of(every)
    agents = sorted(([k, v] for k, v in tok_agent.items() if v), key=lambda x: -x[1])
    direct = sum(total) - sum(v for _, v in agents)  # 게시판 요청이 아닌 대화 세션
    return {"cost": {k: round(v, 2) for k, v in cost.items()},
            "by_agent": sorted(([k, round(v, 2)] for k, v in by_agent.items()), key=lambda x: -x[1]),
            "by_day": sorted([k, round(v, 2)] for k, v in by_day.items()),
            "tokens": {"today": tokens_of(every, {t}), "week": tokens_of(every, week), "total": total},
            "tok_agents": agents + ([["direct", direct]] if direct > 0 else [])}
