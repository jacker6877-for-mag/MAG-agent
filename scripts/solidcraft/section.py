"""SolidCraft 정중앙 단면도. 인자·산출물(<out.svg>, <out>.json)은 fusion/section.py와 같다.
사용: python scripts/solidcraft/section.py <조립 STEP> <out.svg> [--axis y|x] [--offset mm]
         [--note "REF=설명"]... [--mark "x,z,r,설명"]...
단면 선은 평면이 지나는 솔리드를 스케치에 교차(sketch.intersect)해 구한다. 필렛·원뿔·기운 원통은 spline(제어점과 매듭)으로
나와 현 오차 CHORD_MM 이하의 점열로 바꾼다. 그 밖의 곡선이나 닫히지 않은 윤곽이 나오면 틀린 그림 대신 코드 2로 끝낸다.
평면이 몸체의 면과 겹치면 SolidCraft가 꺾은선을 호·원으로 바꿔 돌려주므로 그 몸체만 면에서 ±FACE_OFF_MM 양쪽을 잘라
합친다(같은 선은 하나만). 좌표와 제목의 offset은 요청한 값이다.
종료 코드: 0 = 완료(단면이 없으면 빈 JSON), 2 = SolidCraft/생성 실패(메시지는 stderr)
"""
import argparse
import html
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.solidcraft import measure  # noqa: E402  measure를 먼저: 뒤의 fusion 폴더가 sys.path에서 앞이 되게
from scripts.fusion import section as fusion_section  # noqa: E402  가져오기만으로는 Fusion을 띄우지 않는다

sc, cmd = measure.sc, measure.cmd
CHORD_MM = 0.002
# 이어진 두 곡선의 끝점 사이 최대 거리. 실제 케이스·조립 단면의 끝점 4560개에서 최대 0.0067이었다(0.76.0 실측)
JOIN_MM = 0.01
# 면에서 0.001 mm까지는 호·원으로 바뀌고 0.002부터 직선이었다(0.48.1 실측)
FACE_OFF_MM = 0.005
# 빠진 단면을 확인하려고 양옆을 자르는 거리. 첫 값은 면에서 FACE_OFF_MM 비켜 자른 평면에서도 그 면에 닿지 않는다.
# 그 자리의 윤곽이 열려 있으면 다음 값으로 (CASE_TRAY x=0.5025의 옆 0.505가 그랬다)
SIDES_MM = (0.0025, 0.02)
PROBE_MM = 0.02    # 뺀 선에서 떨어진 확인점까지의 거리. 이보다 좁은 단면이 빠지면 잡지 못한다
RETRY = "SolidCraft가 선을 빠뜨렸거나 평면이 모서리에 닿은 위치다: --offset을 0.02~0.05 옮겨 다시 실행"


def arc_points(center, radius, a0, sweep):
    """각도 a0부터 sweep(라디안, 음수는 시계 방향)까지를 현 오차 CHORD_MM 이하로 나눈 점열."""
    step = 2 * math.acos(max(-1.0, 1 - CHORD_MM / radius))
    n = max(2, math.ceil(abs(sweep) / step))
    return [[center[0] + radius * math.cos(a0 + sweep * i / n), center[1] + radius * math.sin(a0 + sweep * i / n)]
            for i in range(n + 1)]


def arc_from(center, radius, start, end):
    """sketch.inspect의 호: 중심 둘레로 start에서 end까지 반시계(스케치 좌표)."""
    a0, a1 = (math.atan2(p[1] - center[1], p[0] - center[0]) for p in (start, end))
    return arc_points(center, radius, a0, (a1 - a0) % (2 * math.pi))


def spline_points(c):
    """sketch.inspect의 제어점 spline(유리식 아님) → 현 오차 CHORD_MM 이하의 점열. 매듭 구간마다 4등분에서 시작해 반씩 나눈다."""
    k, t, ctrl = c["degree"], c["knots"], c["points_at"]

    def at(u, i):  # de Boor. t[i] <= u <= t[i+1]
        d = [ctrl[j] for j in range(i - k, i + 1)]
        for r in range(1, k + 1):
            for j in range(k, r - 1, -1):
                lo, hi = t[j + i - k], t[j + 1 + i - r]
                a = (u - lo) / (hi - lo)
                d[j] = [(1 - a) * p + a * q for p, q in zip(d[j - 1], d[j])]
        return d[k]

    def halves(i, u0, u1, p0, p1):
        um = (u0 + u1) / 2
        pm = at(um, i)
        # 가운데만 보면 변곡점이 가운데에 온 S자를 직선으로 본다
        if all(math.dist(p, [a + s * (b - a) for a, b in zip(p0, p1)]) <= CHORD_MM
               for s, p in ((0.5, pm), (0.25, at((u0 + um) / 2, i)), (0.75, at((um + u1) / 2, i)))):
            return [p1]
        return halves(i, u0, um, p0, pm) + halves(i, um, u1, pm, p1)

    out = [at(t[k], k)]
    for i in range(k, len(ctrl)):
        if t[i + 1] > t[i]:
            us = [t[i] + (t[i + 1] - t[i]) * n / 4 for n in range(5)]
            for u0, u1 in zip(us, us[1:]):
                out += halves(i, u0, u1, out[-1], at(u1, i))
    return out


def names(design):
    """평면과 만날 수 있는 솔리드를 고를 정보: [(몸체 이름, 정의 이름, bbox)], component.list의 components"""
    res = sc.run([cmd("component.list", bodies=True), cmd("inspect.measure", names_only=True), cmd("inspect.measure")],
                 inp=design)
    info = {b["name"]: b for b in res[2]["bodies"]}
    return [(b["name"], b["definition"], info[b["name"]]["bbox"]) for b in res[1]["bodies"]
            if info[b["name"]].get("closed")], res[0]["components"]


def owners(bodies, components):
    """몸체 이름 → (이름표, 컴포넌트 이름). 이름표는 fusion처럼 래퍼(자식이 하나뿐인 단계)를 지난 첫 컴포넌트."""
    by_id = {c["id"]: c for c in components}
    occ = {o["id"]: o for c in components for o in c["children"]}
    skip, comp = 0, by_id[0]
    while len(comp["children"]) == 1:
        skip, comp = skip + 1, by_id[comp["children"][0]["component"]]
    placed = measure.placements(components)
    out = {}
    for name, definition, _ in bodies:
        # 두 번째부터의 배치는 "pin (rep:1/PIN:2)"처럼 배치 이름 경로가 붙는다
        want = name[len(definition) + 2:-1] if name != definition else None
        hit = next(((path, c) for _, path, c, _ in placed
                    if definition in c["bodies"] and (want is None or "/".join(occ[i]["name"] for i in path) == want)), None)
        if hit is None:  # 루트에 바로 있는 몸체
            out[name] = (name, by_id[0]["name"])
            continue
        path, c = hit
        top = by_id[occ[path[min(skip, len(path) - 1)]]["component"]]
        out[name] = (top["name"], c["name"])
    return out


def drop_contact(curves):
    """[(종류, 점열)] (한 몸체의 곡선 전부)에서 평면이 몸체에 닿기만 한 곳(원기둥의 접선, 모서리)을 뺀다: 끝점이 이어진 묶음이
    직선으로만 되어 있고 한 줄 위에 놓이면 넓이가 없어 단면이 아니다."""
    groups = []
    for c in curves:
        ends = (c[1][0], c[1][-1])
        linked = [g for g in groups if any(math.dist(p, q) <= JOIN_MM for _, pts in g for p in (pts[0], pts[-1]) for q in ends)]
        groups = [g for g in groups if g not in linked] + [[c] + [x for g in linked for x in g]]

    def contact(group):
        pts = [p for _, line in group for p in line]
        a = max(pts, key=lambda p: math.dist(p, pts[0]))
        b = max(pts, key=lambda p: math.dist(p, a))
        area = max(abs((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) for p in pts)
        return all(kind == "line" for kind, _ in group) and area <= 1e-4 * math.dist(a, b)

    return [c for g in groups if not contact(g) for c in g]


def open_ends(curves):
    """[(종류, 점열)]에서 짝이 없는 끝점. 닫힌 윤곽이면 JOIN_MM 안에 모인 끝점이 늘 짝수 개다."""
    clusters = []
    for p in (p for _, pts in curves for p in (pts[0], pts[-1])):
        near = [c for c in clusters if any(math.dist(p, q) <= JOIN_MM for q in c)]
        clusters = [c for c in clusters if c not in near] + [sum(near, [p])]
    return [c[0] for c in clusters if len(c) % 2]


def intersect(design, plane, offset, bodies):
    """→ [(몸체별 만든 곡선 id, sketch.inspect 결과)] — 스케치마다 하나.
    접하기만 해 교선이 없는 몸체는 뺀다. 단면 윤곽이 앞 몸체와 똑같은 몸체(y=0에서 맞닿은 대칭 몸체 등)는
    SolidCraft가 같은 스케치에 거절하므로 다음 스케치로 미룬다."""
    sketches = []
    todo = list(bodies)
    while todo:
        later = []
        while todo:
            try:
                res = sc.run([cmd("sketch.create", plane=plane, offset=f"{offset:.6f}")]
                             + [cmd("sketch.intersect", refs=[{"body": b}]) for b in todo]
                             + [cmd("sketch.inspect"), cmd("sketch.finish")], inp=design)
            except sc.ScError as e:
                failed = re.search(r"단계 (\d+) \(sketch\.intersect\).*(projects to nothing|already intersected)", str(e))
                if not failed:
                    raise
                body = todo.pop(int(failed[1]) - 2)  # 1단계는 sketch.create
                if failed[2] == "already intersected":
                    later.append(body)
                continue
            sketches.append(({b: r["created"]["curves"] for b, r in zip(todo, res[1:])}, res[-2]))
            break
        todo = later
    return sketches


def unique(lines):
    """같은 선(두 끝점과 가운데 점이 0.01 mm 안, 방향 무관)은 처음 것만 남긴다."""
    def mid(p):
        return p[len(p) // 2] if len(p) > 2 else [(a + b) / 2 for a, b in zip(p[0], p[-1])]

    def near(a, b):
        return math.dist(a, b) <= 0.01 + 1e-9

    out = []
    for p in lines:
        if not any(near(mid(p), mid(q)) and (near(p[0], q[0]) and near(p[-1], q[-1])
                                             or near(p[0], q[-1]) and near(p[-1], q[0])) for q in out):
            out.append(p)
    return out


def cut_offsets(design, axis_index, offset, bodies):
    """bodies: [(이름, bbox)] → {자를 위치: [이름]}. 평면과 겹치는 평면 면이 있는 몸체는 면 양쪽 두 위치에 넣는다
    (몸체 경계 상자 밖인 쪽은 재료가 없으므로 뺀다)."""
    faces = sc.run([cmd("model.faces", body=name) for name, _ in bodies], inp=design) if bodies else []
    out = {}
    for (name, bbox), res in zip(bodies, faces):
        cuts = [offset]
        for f in res["faces"]:
            n = f.get("plane_normal")
            if n and abs(n[axis_index]) > 1 - 1e-6 and abs(f["point"][axis_index] - offset) < FACE_OFF_MM:
                face = f["point"][axis_index]
                cuts = [at for at in (face - FACE_OFF_MM, face + FACE_OFF_MM)
                        if bbox["min"][axis_index] < at < bbox["max"][axis_index]]
                break
        for at in cuts:
            out.setdefault(at, []).append(name)
    return out


class BodyError(ValueError):
    """(몸체 이름, 이유). section()이 부품 이름을 붙여 다시 올린다."""


def inside(p, curves):
    """점이 닫힌 윤곽들 안(재료)인지: 오른쪽으로 쏜 반직선이 선을 홀수 번 지나면 안이다."""
    hits = 0
    for _, pts in curves:
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            if (y0 > p[1]) != (y1 > p[1]) and x0 + (p[1] - y0) * (x1 - x0) / (y1 - y0) > p[0]:
                hits += 1
    return hits % 2 == 1


def outlines(step, axis, at, bodies):
    """→ {몸체: [(종류, (u, z) 점열)]}. 교선이 없는 몸체는 빈 목록."""
    u = 1 if axis == "x" else 0
    out = {b: [] for b in bodies}
    for created, sketch in intersect(step, "YZ" if axis == "x" else "XZ", at, bodies):
        frame = sketch["plane"]
        curves = {c["id"]: c for c in sketch["curves"]}
        for body, ids in created.items():
            for c in (curves[i] for i in ids):
                if c["type"] == "line":
                    pts = [c["start_at"], c["end_at"]]
                elif c["type"] == "circle":
                    pts = arc_points(c["center_at"], c["radius"], 0.0, 2 * math.pi)
                elif c["type"] == "arc":
                    pts = arc_from(c["center_at"], c["radius"], c["start_at"], c["end_at"])
                elif (c["type"] == "spline" and c.get("control") and not c.get("periodic") and "weights" not in c
                        and len(c["knots"]) == len(c["points_at"]) + c["degree"] + 1):
                    pts = spline_points(c)
                else:
                    raise BodyError(body, f"그릴 수 없는 단면 곡선 {c['type']}"
                                    f" (유리식 {'weights' in c}, 주기 {bool(c.get('periodic'))})")
                out[body].append((c["type"], [[frame["origin"][k] + p[0] * frame["x_dir"][k] + p[1] * frame["y_dir"][k]
                                               for k in (u, 2)] for p in pts]))
    return out


def closed(body, at, curves):
    """접촉을 뺀 윤곽. 닫히지 않으면 BodyError."""
    kept = drop_contact(curves)
    if ends := [[round(v, 3) for v in p] for p in open_ends(kept)]:
        raise BodyError(body, f"{at:.4f}에서 단면 윤곽이 닫히지 않음, 끊긴 끝점 {len(ends)}개 {ends[:4]}. " + RETRY)
    return kept


def check_lost(step, axis, at, suspects):
    """suspects: {몸체: (평면이 낸 곡선, 남긴 윤곽)}. 평면이 모서리를 지나면 SolidCraft가 네 변 중 둘만 주어 진짜 단면이
    접촉처럼 빠질 수 있다. 바로 양옆을 잘라 둘 다 재료인데 이 평면에만 없으면 BodyError. 진짜 접촉은 한쪽에만 재료가 있다."""
    def side(body, sign):
        for i, d in enumerate(SIDES_MM, 1):
            o = at + sign * d
            if (o, body) not in cuts:  # 첫 거리는 한 번에 자른다
                cuts.update({(o, b): c for b, c in outlines(step, axis, o, list(suspects) if i == 1 else [body]).items()})
            try:
                return closed(body, o, cuts[o, body])
            except BodyError:
                if i == len(SIDES_MM):
                    raise

    cuts = {}
    for body, (raw, kept) in suspects.items():
        near = [side(body, -1), side(body, 1)]
        lost = not kept and all(near)
        for _, pts in (c for c in raw if c not in kept):
            (x0, y0), (x1, y1) = pts[0], pts[-1]
            size = math.dist(pts[0], pts[-1])
            for s in (PROBE_MM, -PROBE_MM) if size else ():  # 뺀 선 가운데에서 양옆으로 조금 떨어진 점
                p = [(x0 + x1) / 2 - s * (y1 - y0) / size, (y0 + y1) / 2 + s * (x1 - x0) / size]
                lost = lost or all(inside(p, n) for n in near) and not inside(p, kept)
        if lost:
            raise BodyError(body, f"{at:.4f}에서 SolidCraft가 단면 선을 빠뜨림 (바로 양옆에는 단면이 있음). " + RETRY)


def section(step, axis, offset):
    """→ {이름표: {comp, lines}}. u는 axis y면 x, x면 y."""
    bodies, components = names(step)
    normal = 0 if axis == "x" else 1
    owner = owners(bodies, components)
    crossing = [(name, bbox) for name, _, bbox in bodies if not owner[name][1].startswith("LAND_")
                and bbox["min"][normal] - 1e-6 <= offset <= bbox["max"][normal] + 1e-6]
    by_body = {}
    try:
        for at, group in cut_offsets(step, normal, offset, crossing).items():
            suspects = {}
            for body, raw in outlines(step, axis, at, group).items():
                kept = closed(body, at, raw)
                if len(kept) < len(raw) or not raw:
                    suspects[body] = raw, kept
                if kept:
                    by_body.setdefault(body, []).extend([[round(v, 3) + 0 for v in p] for p in pts] for _, pts in kept)
            check_lost(step, axis, at, suspects)
    except BodyError as e:
        body, why = e.args
        raise ValueError(f"{owner[body][0]}의 {body}: {why}") from e
    out = {}
    for body, got in by_body.items():
        name, comp = owner[body]
        out.setdefault(name, {"comp": comp, "lines": []})["lines"] += unique(got)
    return out


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("step")
    ap.add_argument("out")
    ap.add_argument("--axis", choices=("x", "y"), default="y")
    ap.add_argument("--offset", type=float, default=0.0)
    ap.add_argument("--note", action="append", default=[])
    ap.add_argument("--mark", action="append", default=[], type=fusion_section._mark)
    ap.add_argument("--title", default="")
    a = ap.parse_args(argv)
    step, out = Path(a.step).resolve(), Path(a.out).resolve()
    js = out.with_suffix(".json")
    title = a.title or f"{'XZ' if a.axis == 'y' else 'YZ'} 단면 ({a.axis} = {a.offset} mm) — {step.name}"
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        js.unlink(missing_ok=True)
        if not step.is_file():
            raise ValueError(f"STEP 파일 없음: {step}")
        sec = section(step, a.axis, a.offset)
        js.write_text(json.dumps(sec), encoding="utf-8")
        if sec:
            svg = fusion_section.build_svg(sec, dict(n.split("=", 1) for n in a.note), a.mark, title)
        else:  # build_svg는 빈 단면에서 실패한다. 지난 그림이 남지 않게 빈 그림을 쓴다
            svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="700" height="60"><text x="10" y="35" '
                   f'font-size="14">{html.escape(title)}: 단면 선 없음</text></svg>')
        out.write_text(svg, encoding="utf-8")
        png = fusion_section.mech_dxf.to_png(out)
    except (sc.ScError, OSError, KeyError, ValueError) as e:
        print(f"SolidCraft 단면 실패: {e}", file=sys.stderr)
        return 2
    print(f"{out} (부품 {len(sec)}개){' / ' + str(png) if png else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
