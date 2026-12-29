"""부품 dims.yaml → SolidCraft에서 STEP 생성. 사용: python scripts/solidcraft/make_part.py <dims.yaml> <out.step>
원본 STEP·크기 검사 규칙은 fusion/make_part.py와 같다. 랜드 패턴은 스케치 LAND_<mpn>로 <out>.sc에만 남는다
(SolidCraft는 스케치를 STEP에 쓰지 않고, Fusion 실행기의 두께 0 랜드 면은 만들지 않는다 — 랜드는 부품 DXF에 있다).
종료 코드: 0 = 통과, 1 = 바운딩 박스가 dims body 합집합과 다름, 2 = SolidCraft/생성 실패(메시지는 stderr)
"""
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.solidcraft import case_lib, sc  # noqa: E402
from scripts.fusion.make_part import MODEL_TOL, TOL, expected_bbox, mech_dxf, model_path  # noqa: E402  가져오기만으로는 Fusion을 띄우지 않는다

cmd = case_lib.cmd


def body_commands(dims):
    """dims body를 합친 몸체 PART_<mpn> (openings는 뺀다)."""
    name = "PART_" + dims["mpn"]
    out, pieces = [], []
    for i, it in enumerate(dims["body"]):
        n = f"{name}_{i}" if i else name
        if "box" in it:
            b = it["box"]
            (x0, x1), (y0, y1), (z0, z1) = b["x"], b["y"], b["z"]
            out.append(case_lib.box(x0, y0, z0, x1, y1, z1, n))
        else:
            c = it["cyl"]
            out.append(case_lib.cyl(c["x"], c["y"], *c["z"], 2 * c["r"], n))
        pieces.append(n)
    if len(pieces) > 1:
        out.append(case_lib.combine(name, pieces[1:], "join"))
    zs = [z for it in dims["body"] for z in (it.get("box") or it.get("cyl"))["z"]]
    for i, o in enumerate(dims.get("openings") or []):  # 부품 안 빈 관통 구멍 (링 엔코더 가운데 등)
        out += [case_lib.cyl(o["x"], o["y"], min(zs) - 1, max(zs) + 1, o["dia"], f"{name}_hole{i}"),
                case_lib.combine(name, [f"{name}_hole{i}"], "cut")]
    return [cmd("component.create", name=name), *out, cmd("component.activate", component="root")]


def land_commands(dims):
    prims = mech_dxf.land_prims(dims)
    out = [cmd("sketch.create", plane="XY", name="LAND_" + dims["mpn"])]
    for kind in ("pads", "drill", "holes", "silk"):
        g = prims[kind]
        out += [cmd("sketch.line", points=[[x1, y1], [x2, y2]]) for x1, y1, x2, y2 in g["lines"]
                if (x1, y1) != (x2, y2)]  # 실크의 길이 0 선(1번 핀 표시)은 sketch.line이 거절한다
        out += [cmd("sketch.arc.three_point", start=[x1, y1], through=[xm, ym], end=[x2, y2])
                for x1, y1, xm, ym, x2, y2 in g["arcs"]]
        out += [cmd("sketch.circle.center", center=[x, y], radius=r) for x, y, r in g["circles"]]
    return out + [cmd("sketch.finish")]


def build(dims_path, step_out):
    dims = yaml.safe_load(Path(dims_path).read_text(encoding="utf-8"))
    step = Path(step_out).resolve()
    step.parent.mkdir(parents=True, exist_ok=True)
    design = step.with_suffix(".sc")
    step.unlink(missing_ok=True)
    design.unlink(missing_ok=True)
    model = model_path(dims, Path(dims_path).resolve().parent)
    if model:
        dx, dy = dims.get("origin_shift") or [0, 0]  # 원본 원점 → 랜드 패턴 원점
        steps = [cmd("file.insert_step", path=str(model.resolve()), name="PART_" + dims["mpn"],
                     matrix=[[1, 0, 0, dx], [0, 1, 0, dy], [0, 0, 1, 0]])]
    else:
        steps = body_commands(dims)
    res = sc.run(steps + land_commands(dims) + [cmd("inspect.measure")], out=[step], save=design)
    bodies = res[-1]["bodies"]
    if not bodies or not step.is_file() or step.stat().st_size == 0:
        raise ValueError("몸체 또는 STEP 파일 없음")
    bbox = [[min(b["bbox"]["min"][i] for b in bodies) for i in range(3)],
            [max(b["bbox"]["max"][i] for b in bodies) for i in range(3)]]
    return {"bbox": bbox, "model": model, "want": expected_bbox(dims)}


def main(dims_path, step_out):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        res = build(dims_path, step_out)
    except (sc.ScError, OSError, KeyError, TypeError, ValueError, yaml.YAMLError) as e:
        print(f"SolidCraft/생성 실패: {e}", file=sys.stderr)
        return 2
    got, want, model = res["bbox"], res["want"], res["model"]
    diff = max(abs(g - w) for gr, wr in zip(got, want) for g, w in zip(gr, wr))
    tol = MODEL_TOL if model else TOL
    print(f"{'원본 STEP ' + str(model) if model else 'dims로 제작'} | bbox {got} 기대 {want} 최대차 {diff:.4f}mm (허용 {tol})")
    return 0 if diff <= tol else 1


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    sys.exit(main(*sys.argv[1:]))
