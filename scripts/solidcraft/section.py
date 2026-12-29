"""SolidCraft 정중앙 단면도. 인자·산출물(<out.svg>, <out>.json)은 fusion/section.py와 같다.
사용: python scripts/solidcraft/section.py <조립 STEP> <out.svg> [--axis y|x] [--offset mm]
         [--note "REF=설명"]... [--mark "x,z,r,설명"]...
단면 선은 평면이 지나는 솔리드를 스케치에 교차(sketch.intersect)해 구한다. line·arc·circle 밖의 곡선은
끝점을 잇는 선분으로 그리고(끝점이 없으면 빼고) 종류와 개수를 stderr에 알린다.
종료 코드: 0 = 완료(단면이 없으면 빈 JSON), 2 = SolidCraft/생성 실패(메시지는 stderr)
"""
import argparse
import collections
import html
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.solidcraft import measure  # noqa: E402  순서 유지: fusion 폴더가 sys.path에서 앞이어야 `import section`이 겹치지 않음
from scripts.fusion import section as fusion_section  # noqa: E402  가져오기만으로는 Fusion을 띄우지 않는다

sc, cmd = measure.sc, measure.cmd
CHORD_MM = 0.002
MAX_POINTS = 256  # inspect.classify_points 한 번의 한도


def arc_points(center, radius, a0, sweep):
    """각도 a0부터 sweep(라디안, 음수는 시계 방향)까지를 현 오차 CHORD_MM 이하로 나눈 점열."""
    step = 2 * math.acos(max(-1.0, 1 - CHORD_MM / radius))
    n = max(2, math.ceil(abs(sweep) / step))
    return [[center[0] + radius * math.cos(a0 + sweep * i / n), center[1] + radius * math.sin(a0 + sweep * i / n)]
            for i in range(n + 1)]


def arc_candidates(center, radius, start, end):
    """start→end의 두 호: (반시계, 시계). SolidCraft 스케치의 호는 반시계로 저장되는 것으로 실측했다."""
    a0, a1 = (math.atan2(p[1] - center[1], p[0] - center[0]) for p in (start, end))
    ccw = (a1 - a0) % (2 * math.pi) or 2 * math.pi
    return arc_points(center, radius, a0, ccw), arc_points(center, radius, a0, ccw - 2 * math.pi)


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
        want = name[len(definition) + 2:-1].split("/") if name != definition else None
        hit = next(((path, c) for _, path, c, _ in placed
                    if definition in c["bodies"] and (want is None or [occ[i]["name"] for i in path] == want)), None)
        if hit is None:  # 루트에 바로 있는 몸체
            out[name] = (name, by_id[0]["name"])
            continue
        path, c = hit
        top = by_id[occ[path[min(skip, len(path) - 1)]]["component"]]
        out[name] = (top["name"], c["name"])
    return out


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


def on_boundary(design, asks):
    """asks: [(몸체, 월드 점)] → 점마다 몸체 경계 위인지."""
    by_body = collections.defaultdict(list)
    for i, (body, point) in enumerate(asks):
        by_body[body].append((i, point))
    chunks = [(b, v[i:i + MAX_POINTS]) for b, v in by_body.items() for i in range(0, len(v), MAX_POINTS)]
    out = [False] * len(asks)
    if chunks:
        res = sc.run([cmd("inspect.classify_points", body=b, points=[p for _, p in v]) for b, v in chunks], inp=design)
        for (_, v), r in zip(chunks, res):
            for (i, _), got in zip(v, r["results"]):
                out[i] = got["class"] == "on"
    return out


def section(step, axis, offset):
    """→ {이름표: {comp, lines}}. u는 axis y면 x, x면 y."""
    bodies, components = names(step)
    normal = 0 if axis == "x" else 1
    owner = owners(bodies, components)
    crossing = [name for name, _, bbox in bodies if not owner[name][1].startswith("LAND_")
                and bbox["min"][normal] - 1e-6 <= offset <= bbox["max"][normal] + 1e-6]
    lines, arcs, other = [], [], collections.Counter()  # lines: (몸체, 월드 변환, 스케치 점열), arcs: (lines 번호, 반시계, 시계)
    for created, sketch in intersect(step, "YZ" if axis == "x" else "XZ", offset, crossing):
        frame = sketch["plane"]

        def world(p, f=frame):
            return [o + p[0] * x + p[1] * y for o, x, y in zip(f["origin"], f["x_dir"], f["y_dir"])]

        curves = {c["id"]: c for c in sketch["curves"]}
        for body, ids in created.items():
            for c in (curves[i] for i in ids):
                if c["type"] == "line":
                    pts = [c["start_at"], c["end_at"]]
                elif c["type"] == "circle":
                    pts = arc_points(c["center_at"], c["radius"], 0.0, 2 * math.pi)
                elif c["type"] == "arc":
                    pts, cw = arc_candidates(c["center_at"], c["radius"], c["start_at"], c["end_at"])
                    arcs.append((len(lines), pts, cw))
                else:
                    other[c["type"]] += 1
                    if "start_at" not in c or "end_at" not in c:
                        continue
                    pts = [c["start_at"], c["end_at"]]
                lines.append((body, world, pts))
    # 중간 점이 몸체 경계 위인 쪽. 반원 둘처럼 양쪽 다 경계 위면 반시계가 맞다.
    on = on_boundary(step, [(lines[i][0], lines[i][1](p[len(p) // 2])) for i, ccw, cw in arcs for p in (ccw, cw)])
    for n, (i, _, cw) in enumerate(arcs):
        if not on[2 * n] and on[2 * n + 1]:
            lines[i] = (*lines[i][:2], cw)
    if other:
        print("직선·호·원이 아닌 곡선(선분으로 대신하거나 뺌): "
              + ", ".join(f"{k} {v}개" for k, v in other.items()), file=sys.stderr)
    out = {}
    for body, world, pts in lines:
        name, comp = owner[body]
        out.setdefault(name, {"comp": comp, "lines": []})["lines"].append(
            [[round(w[1 - normal], 3) + 0, round(w[2], 3) + 0] for w in map(world, pts)])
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
