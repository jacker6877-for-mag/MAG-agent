"""기구 도구(Fusion 360 / SolidCraft)를 골라 실행기로 넘긴다.
사용: python scripts/cad.py <build|part|measure|section> [--tool fusion|solidcraft] <그 실행기의 인자 그대로>
도구: --tool, 없으면 인자 경로가 든 projects/<이름>/00-Spec/spec.yaml의 mechanical.cad_tool, 그것도 없으면 fusion
비교: python scripts/cad.py compare <a.step> <b.step> [--tol 0.01] [--json out.json]
  두 도구가 낸 STEP을 SolidCraft 명령줄로 재서 최상위 컴포넌트 이름으로 짝지어 비교한다(몸체 이름은 보지 않는다).
  두께 0 랜드 면(LAND_ 컴포넌트)은 뺀다. 범위: 컴포넌트별 몸체 수·부피·겉넓이·경계 상자·무게중심. 이 값이 모두 같은 다른 형상은 잡지 못한다.
  0 같음, 1 다름, 2 실패. 허용: bbox·무게중심 tol, 부피 tol×겉넓이, 겉넓이 4×tol×√겉넓이
종료 코드: 실행기의 것 그대로 (0 통과, 1 크기 검사 불일치(part)·형상 스크립트 오류(build), 2 도구·입력·생성 실패, 3 사용자 문서 열림 — Fusion만)
"""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).parent))
from check_spec_contract import CAD_TOOLS, get, value_of  # noqa: E402
from solidcraft import sc  # noqa: E402

SCRIPTS = {
    "fusion": {"build": "run_fusion.py", "part": "make_part.py", "measure": "measure.py", "section": "section.py"},
    "solidcraft": {"build": "build.py", "part": "make_part.py", "measure": "measure.py", "section": "section.py"},
}


def check(tool, where):
    if tool not in CAD_TOOLS:
        raise ValueError(f"{where}: 모르는 기구 도구 {tool!r} (허용: {', '.join(map(repr, CAD_TOOLS))})")
    return tool


def tool_for(args, override=None):
    if override is not None:
        return check(override, "--tool")
    for a in args:
        parts = Path(a).resolve().parts
        found = [i for i, x in enumerate(parts[:-1]) if x == "projects"]
        if not found:
            continue
        spec = Path(*parts[:found[-1] + 2]) / "00-Spec" / "spec.yaml"
        if spec.is_file():
            node, present = get(yaml.safe_load(spec.read_text(encoding="utf-8")), "mechanical.cad_tool")
            if present:
                return check(value_of(node), f"{spec} mechanical.cad_tool")
        break
    return "fusion"


def merge(items):
    """몸체(또는 묶음) 여럿 → 몸체 수·부피·겉넓이 합, 경계 상자 합집합, 부피 가중 무게중심(값이 없으면 None)."""
    weighted = [(x["volume"], x["com"]) for x in items if x["com"] and x["volume"]]
    total = sum(v for v, _ in weighted)
    return {**{k: sum(x[k] for x in items) for k in ("count", "volume", "area")},
            "bbox": {k: list(map(f, zip(*(x["bbox"][k] for x in items)))) for k, f in (("min", min), ("max", max))},
            "com": [sum(v * c[i] for v, c in weighted) / total for i in range(3)] if total else None}


def groups(step):
    """STEP → (갈래 없는 부품 하나인지, {컴포넌트 이름: merge 결과}). bbox·무게중심은 월드 좌표."""
    from solidcraft.section import owners  # section.py가 sys.path를 바꾸므로 비교할 때만 가져온다

    if not Path(step).is_file():
        raise ValueError(f"STEP 파일 없음: {step}")
    res = sc.run([{"command": "component.list", "params": {"bodies": True}},
                  {"command": "inspect.measure", "params": {"names_only": True}},
                  {"command": "inspect.measure", "params": {}}], inp=Path(step).resolve())
    components = res[0]["components"]
    # Fusion 부품 STEP의 두께 0 랜드 면은 SolidCraft STEP에 없으므로 빼고 본다(section.py와 같은 규칙)
    land = {c["id"] for c in components if c["name"].startswith("LAND_")}
    land_bodies = {d for c in components if c["id"] in land for d in c["bodies"]}
    for c in components:
        c["children"] = [o for o in c["children"] if o["component"] not in land]
    named = [b for b in res[1]["bodies"] if b["definition"] not in land_bodies]
    definition = {b["name"]: b["definition"] for b in named}
    bodies = [b for b in res[2]["bodies"] if b["name"] in definition]
    if not bodies:
        raise ValueError(f"몸체 없음: {step}")
    owner = owners([(b["name"], b["definition"], None) for b in named], components)
    by_id = {c["id"]: c for c in components}
    chain = [by_id[0]]
    while len(chain[-1]["children"]) == 1:
        chain.append(by_id[chain[-1]["children"][0]["component"]])
    single = not chain[-1]["children"]
    # 갈래 옆의 루트 몸체는 이름표가 문서 이름이 되므로 고정 이름으로 묶는다
    root = set() if single else {d for c in chain for d in c["bodies"]}
    out = {}
    for b in bodies:
        name = "(루트)" if definition[b["name"]] in root else owner[b["name"]][0]
        out.setdefault(name, []).append({"count": 1, "volume": b.get("volume_mm3") or 0,  # 열린 면 몸체는 null
                                         "area": b["area_mm2"], "bbox": b["bbox"], "com": b.get("center_of_mass")})
    return single, {k: merge(v) for k, v in out.items()}


def compare(a, b, tol):
    (one_a, ga), (one_b, gb) = groups(a), groups(b)
    if one_a and one_b:  # 부품 하나짜리끼리는 파일·몸체 이름이 달라도 몸체 전체를 짝짓는다
        ga, gb = ({"(전체)": merge(list(g.values()))} for g in (ga, gb))
    diff = []
    for name in sorted(ga.keys() & gb.keys()):
        x, y = ga[name], gb[name]
        area = max(x["area"], y["area"])
        if (x["count"] != y["count"]
                or abs(x["volume"] - y["volume"]) > tol * area + 1e-9
                or abs(x["area"] - y["area"]) > 4 * tol * math.sqrt(area) + 1e-9
                or any(abs(p - q) > tol + 1e-9 for k in ("min", "max") for p, q in zip(x["bbox"][k], y["bbox"][k]))
                or (x["com"] is None) != (y["com"] is None)
                or any(abs(p - q) > tol + 1e-9 for p, q in zip(x["com"] or [], y["com"] or []))):
            diff.append({"comp": name, **{f"{k}_{s}": g[k] for k in ("count", "volume", "area", "bbox", "com")
                                          for s, g in (("a", x), ("b", y))}})
    only_a, only_b = sorted(ga.keys() - gb.keys()), sorted(gb.keys() - ga.keys())
    return {"same": not (only_a or only_b or diff), "tol_mm": tol, "only_a": only_a, "only_b": only_b,
            "diff": diff}, len(ga)


def compare_main(args):
    ap = argparse.ArgumentParser(prog="cad.py compare")
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--tol", type=float, default=0.01)
    ap.add_argument("--json")
    try:
        o = ap.parse_args(args)
        if o.json:
            Path(o.json).unlink(missing_ok=True)  # 실패했을 때 지난 결과가 남지 않게
        if not (math.isfinite(o.tol) and o.tol > 0):
            raise ValueError(f"--tol은 0보다 큰 유한한 값이어야 함: {o.tol}")
        res, count = compare(o.a, o.b, o.tol)
        if o.json:
            Path(o.json).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    except SystemExit as e:
        return e.code
    except Exception as e:  # 추적 오류의 종료 코드 1이 "다름"으로 읽히지 않게
        print(f"STEP 비교 실패: {type(e).__name__} {' '.join(str(e).split())}", file=sys.stderr)
        return 2
    if res["same"]:
        print(f"같음: 컴포넌트 {count}개 (몸체 수·부피·겉넓이·경계 상자·무게중심 비교, 허용 {o.tol} mm)")
        return 0
    print(f"다름: a에만 {res['only_a']}, b에만 {res['only_b']}, 값이 다름 {[d['comp'] for d in res['diff']]}")
    return 1


def main(argv):
    if argv and argv[0] == "compare":
        return compare_main(argv[1:])
    if not argv or argv[0] not in SCRIPTS["fusion"]:
        print(__doc__, file=sys.stderr)
        return 2
    cmd, args = argv[0], list(argv[1:])
    try:
        override = None
        if "--tool" in args:
            i = args.index("--tool")
            override = "".join(args[i + 1:i + 2])
            del args[i:i + 2]
        tool = tool_for(args, override)
        if tool == "solidcraft" and not sc.CLI:
            raise sc.ScError("solidcraft-cli 없음")
    except (ValueError, sc.ScError, yaml.YAMLError) as e:
        print(" ".join(str(e).split()), file=sys.stderr)
        return 2
    print(f"도구: {tool}", flush=True)  # 실행기 출력보다 먼저 나오게
    return subprocess.run([sys.executable, str(Path(__file__).parent / tool / SCRIPTS[tool][cmd]), *args]).returncode


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
