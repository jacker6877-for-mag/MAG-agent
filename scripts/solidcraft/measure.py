"""SolidCraft 조립체 측정. 사용: python scripts/solidcraft/measure.py <steps.json> <out measure.json>
(steps.json: [{"name": "CASE_TOP", "step": "<경로>"}, ...]). 결과 형식은 fusion/measure.py와 같고 wall_samples만 더한다.
종료 코드: 0 = 성공, 2 = SolidCraft/측정 실패(메시지는 stderr). 열린 문서 측정(--open)은 없다.

벽 두께: CASE_ 몸체의 메시 삼각형을 변 2 mm 이하로 나눠 조각 중심을 광선으로 실제 면에 투영한 뒤 면 안쪽으로 광선을 쏜다.
표본 사이의 얇은 곳은 놓칠 수 있다. wall_samples에 표본 수·건너뛴 수·쓴 변 한도(edge_mm)·메시 오차(mesh_tol)를 남긴다.
"""
import json
import math
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import sc  # noqa: E402

NEAR_MM = 1.0      # fusion/mech_measure.py의 NEAR_MM
THIN_MM = 1.0      # 이보다 얇은 곳은 전부 남긴다
IN_MM = 0.001      # 면 위에서 출발한 광선은 단계 전체가 실패하므로 안쪽으로 옮기는 거리
# 메시 현 오차(mm). 0.5는 작은 원통의 삼각형이 기울어 모서리로 투영돼 거짓 얇은 벽(0.001)이 났다(2026-12-29 실측).
MESH_TOL = 0.2     # 삼각형 수 한도를 넘으면 두 배씩 키운다
NEAR_OFF = 0.05    # 투영 광선을 처음 띄우는 거리(mm). 좁은 틈 건너편에서 출발하지 않게 작게 잡는다
MAX_RAYS = 1024    # view.pick 한 번의 한도
EDGE_MM = 2        # 표본 조각의 변 한도(mm). 몸체의 표본이 MAX_SAMPLES를 넘으면 1씩 키운다
MAX_SAMPLES = 8192


def cmd(command, **params):
    return {"command": command, "params": params}


def sub(a, b):
    return [x - y for x, y in zip(a, b)]


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def r4(v):
    return [round(c, 4) for c in v]


def base_name(name):
    """두 번째부터의 배치는 "pin (CASE_R:1/PIN:2)"처럼 배치 경로가 붙는다."""
    return re.sub(r" \([^()]*:\d+\)$", "", name)


def placements(components):
    """root부터 배치를 따라간다: [(최상위 컴포넌트 id, 배치 id 경로, 컴포넌트, [안쪽→바깥 변환])]"""
    by_id = {c["id"]: c for c in components}
    out = []

    def walk(comp, top, path, chain):
        for o in comp["children"]:
            child, t, p, m = by_id[o["component"]], top or o["component"], path + [o["id"]], [o["transform"]] + chain
            out.append((t, p, child, m))
            walk(child, t, p, m)

    walk(by_id[0], None, [], [])
    return out


def to_world(p, chain):
    for m in chain:  # 행 벡터 × 4x4, 이동은 마지막 행
        p = [p[0] * m[0][j] + p[1] * m[1][j] + p[2] * m[2][j] + m[3][j] for j in range(3)]
    return p


def centres(tri, edge):
    """가장 긴 변을 반씩 잘라 모든 변이 edge 이하가 되면 조각의 중심."""
    stack = [tri]
    while stack:
        t = stack.pop()
        i = max(range(3), key=lambda i: math.dist(t[i], t[(i + 1) % 3]))
        a, b, c = t[i], t[(i + 1) % 3], t[(i + 2) % 3]
        if math.dist(a, b) <= edge:
            yield [(a[k] + b[k] + c[k]) / 3 for k in range(3)]
        else:
            mid = [(a[k] + b[k]) / 2 for k in range(3)]
            stack += [(a, mid, c), (mid, b, c)]


def samples(mesh, chain, edge):
    """조각마다 (중심, 바깥 법선). 방향은 메시 부호 부피로 한 번에 정한다(닫힌 메시라 모든 삼각형이 같은 감김)."""
    pos = [to_world(p, chain) for p in mesh["positions"]]
    sign = 1 if sum(dot(pos[a], cross(pos[b], pos[c])) for a, b, c in mesh["triangles"]) >= 0 else -1
    out = []
    for a, b, c in mesh["triangles"]:
        n = cross(sub(pos[b], pos[a]), sub(pos[c], pos[a]))
        length = math.sqrt(dot(n, n))
        if length > 1e-12:
            normal = [sign * x / length for x in n]
            out += [(p, normal) for p in centres((pos[a], pos[b], pos[c]), edge)]
    return out


def capped_samples(mesh, chain):
    """(표본, 쓴 변 한도). 더 키워도 삼각형 수 아래로는 줄지 않으므로 거기서 멈춘다."""
    edge = EDGE_MM
    while True:
        out = samples(mesh, chain, edge)
        if len(out) <= MAX_SAMPLES or len(out) <= len(mesh["triangles"]):
            return out, edge
        edge += 1


def pick(design, rays):
    """광선마다 맞은 목록(몸체마다 가장 가까운 것). 실패한 광선은 None — 실패한 묶음만 반으로 나눠 다시 쏜다."""
    if not rays:
        return []
    try:
        res = sc.run([cmd("view.pick", rays=rays[i:i + MAX_RAYS], all=True) for i in range(0, len(rays), MAX_RAYS)],
                     inp=design)
    except sc.ScError as e:
        failed = re.search(r"단계 (\d+) \(view\.pick\)", str(e))
        if not failed or "1001" not in str(e):  # 1001 = 면 위에서 출발한 광선. 다른 오류는 올린다
            raise
        if len(rays) == 1:
            return [None]
        if len(rays) > MAX_RAYS:  # 실패한 묶음을 떼어 낸다
            i = (int(failed[1]) - 1) * MAX_RAYS
            return pick(design, rays[:i]) + pick(design, rays[i:i + MAX_RAYS]) + pick(design, rays[i + MAX_RAYS:])
        half = len(rays) // 2
        return pick(design, rays[:half]) + pick(design, rays[half:])
    return [h for r in res for h in r["hits"]]


def meshes(design, names):
    tol = MESH_TOL
    while True:
        try:
            res = sc.run([cmd("model.mesh", body=n, tolerance=tol) for n in names], inp=design)
            return tol, dict(zip(names, res))
        except sc.ScError as e:
            if "transfer budget" not in str(e) or tol > 1:
                raise
            tol *= 2


def thickness(design, targets, tol):
    """targets: [(몸체, 배치 경로, 표본)] → 표본마다 (두께, 위치) 또는 None."""
    flat = [(body, path, c, n) for body, path, pts in targets for c, n in pts]

    def own(hits, body, path):
        return next((h for h in hits or [] if base_name(h["body"]) == body and h["occurrence"] == path), None)

    # 1차: 바깥에서 되쏘아 실제 면의 점과 법선을 얻는다 (곡면에서는 삼각형 중심이 현 오차만큼 면에서 떠 있다).
    # 가까이서 쏴 보고, 볼록한 곡면이라 재료 안에서 출발한 것만 현 오차만큼 띄워 다시 쏜다.
    surf = [None] * len(flat)
    for off in (NEAR_OFF, tol + IN_MM):
        todo = [i for i, h in enumerate(surf) if not h]
        hits = pick(design, [{"origin": [flat[i][2][k] + off * flat[i][3][k] for k in range(3)],
                              "dir": [-x for x in flat[i][3]]} for i in todo])
        for i, got in zip(todo, hits):
            body, path, _, n = flat[i]
            h = own(got, body, path)
            if h and h["depth"] <= off + tol + IN_MM and dot(h["normal"], n) > 0:
                surf[i] = h
    # 2차: 면 안쪽으로 쏘아 반대쪽 면까지
    second = iter(pick(design, [{"origin": [h["point"][i] - IN_MM * h["normal"][i] for i in range(3)],
                                 "dir": [-x for x in h["normal"]]} for h in surf if h]))
    out = []
    for (body, path, _, _), h in zip(flat, surf):
        back = own(next(second), body, path) if h else None
        out.append((back["depth"] + IN_MM, r4(h["point"])) if back else None)
    return out


def thin_spots(hits):
    """fusion/mech_measure.py의 wall_min과 같은 규칙: 가장 얇은 곳 + 1.0 미만 전부(2mm 안에 붙은 점은 가장 얇은 것만)."""
    hits = sorted(hits)
    out = hits[:1]
    for d, at in hits[1:]:
        if d < THIN_MM - 1e-3 and all(math.dist(at, q[1]) > 2.0 for q in out):
            out.append((d, at))
    return out


def load(steps, design):
    """STEP들을 넣은 설계를 저장한다. → ([(steps 이름, 몸체, 배치 경로, 변환)], 배치된 몸체 이름표, LAND_ 컴포넌트의 몸체들)"""
    res = sc.run([cmd("file.insert_step", path=s["step"], name=s["name"]) for s in steps]
                 + [cmd("component.list", bodies=True), cmd("inspect.measure", names_only=True)], save=design)
    names = {r["component"]: s["name"] for s, r in zip(steps, res)}  # 컴포넌트 id → steps의 이름
    components = res[-2]["components"]
    return ([(names[top], b, path, chain) for top, path, c, chain in placements(components) for b in c["bodies"]],
            res[-1]["bodies"], {b for c in components if c["name"].startswith("LAND_") for b in c["bodies"]})


def measure(steps):
    if not steps:
        raise ValueError("steps가 비어 있음")
    steps = [{"name": s["name"], "step": str(Path(s["step"]).resolve())} for s in steps]
    for s in steps:
        if not Path(s["step"]).is_file():
            raise ValueError(f"STEP 파일 없음: {s['step']}")
    with tempfile.TemporaryDirectory() as tmp:
        design = Path(tmp) / "asm.sc"
        bodies, named, land = load(steps, design)
        comp = {b: c for c, b, _, _ in bodies}
        # 두께 0 랜드 면(LAND_)은 뺀다(section.py와 같은 규칙). 같은 부품 안의 쌍도 뺀다: 실제 PCB는 이 쌍만으로 결과가 잘린다
        solids = [b["name"] for b in named if b["definition"] not in land]
        clear = sc.run([cmd("inspect.clearance", bodies=solids, clearance=NEAR_MM, skip_within="component")],
                       inp=design)[0] if solids else {"overlaps": [], "near": []}
        if clear.get("unchecked") or clear.get("truncated"):
            raise ValueError(f"간섭 검사를 다 하지 못함: {clear.get('unchecked') or '결과 잘림'}")
        out = {"bodies": [{"comp": c, "name": b} for c, b, _, _ in bodies], "overlaps": [], "gaps": [], "walls": [],
               "std_parts": sorted({c for c, _, _, _ in bodies if c.startswith("BOLT_")}), "wall_samples": {}}

        def pair(x):
            a, b = comp[base_name(x["a"])], comp[base_name(x["b"])]
            return None if a == b else {"a": a, "b": b}

        for o in clear["overlaps"]:
            if p := pair(o):
                out["overlaps"].append({**p, "volume_mm3": round(o["volume_mm3"], 4)})
                out["gaps"].append({**p, "d": 0, "p1": r4(o["center"]), "p2": r4(o["center"])})
        for n in clear["near"]:
            if p := pair(n):
                out["gaps"].append({**p, "d": round(n["distance_mm"], 4), "p1": r4(n["from"]), "p2": r4(n["to"])})

        # 벽 두께는 자기 몸체에 맞은 것만 쓰므로 그 STEP만 연다(광선 시간은 설계에 든 몸체 수만큼 늘어난다)
        for i, s in enumerate(steps):
            if not s["name"].startswith("CASE_"):
                continue
            design = Path(tmp) / f"case{i}.sc"
            case, _, _ = load([s], design)
            if not case:
                raise ValueError(f"{s['name']}: 몸체 없음 ({s['step']})")
            tol, mesh = meshes(design, sorted({b for _, b, _, _ in case}))
            for name, body, path, chain in case:  # 몸체마다 따로 쏴서 호출 하나가 시간 제한을 넘지 않게 한다
                pts, edge = capped_samples(mesh[body], chain)
                got = thickness(design, [(body, path, pts)], tol)
                count = out["wall_samples"].setdefault(name, {"rays": 0, "skipped": 0, "edge_mm": edge, "mesh_tol": tol})
                count["edge_mm"] = max(count["edge_mm"], edge)
                count["mesh_tol"] = max(count["mesh_tol"], tol)
                count["rays"] += len(got)
                count["skipped"] += got.count(None)
                out["walls"] += [{"comp": name, "min_mm": round(d, 4), "at": at}
                                 for d, at in thin_spots([g for g in got if g])]
        for name, count in out["wall_samples"].items():
            if count["skipped"] == count["rays"]:
                raise ValueError(f"{name}: 벽 두께 광선이 하나도 성공하지 못함")
        return out


def main(steps_path, out_path):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    if steps_path == "--open":
        print("SolidCraft는 --open(열린 문서 측정)이 없음\n" + __doc__, file=sys.stderr)
        return 2
    try:
        res = measure(json.loads(Path(steps_path).read_text(encoding="utf-8")))
        Path(out_path).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    except (sc.ScError, OSError, KeyError, ValueError) as e:
        print(f"SolidCraft 측정 실패: {e}", file=sys.stderr)
        return 2
    print(f"bodies {len(res['bodies'])} overlaps {len(res['overlaps'])} gaps {len(res['gaps'])} walls {len(res['walls'])}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    sys.exit(main(*sys.argv[1:]))
