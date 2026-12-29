"""SolidCraft 형상 스크립트를 실행해 STEP·.sc·등각 PNG를 만든다. 인자는 fusion/run_fusion.py와 같다.
사용: python scripts/solidcraft/build.py <script.py> <params.json> <concept> <build|explode|stepN> <out.png> [--history] [--views]
  <script.py>는 def commands(P: dict, concept: str, mode: str) -> list[dict] 를 가진 파일 (본보기: example_case.py).
  <out>.png와 같은 이름의 .step, .sc가 함께 나온다. --history는 받기만 한다(SolidCraft는 늘 히스토리가 있고 .sc가 그 파일).
  build 모드는 <out 이름>_parts/<최상위 컴포넌트 이름>.step도 하나씩 낸다. measure의 steps.json에는 이것을 넣는다
  (조립 STEP 하나로 재면 이름이 하나로 묶여 컴포넌트 사이의 겹침이 빠진다).
  --views : <out 이름>_top|bottom|front|back|left|right|iso.png 7장을 더 저장한다 (MECH-S14).
  stepN 모드는 params steps[N-1].view로 카메라 방향을 고른다(bottom → 아래 등각).
종료 코드: 0 = 완료, 1 = 형상 스크립트 오류(파이썬 예외·명령 단계 실패), 2 = 도구·입력 실패·시간 초과 (메시지는 stderr)
"""
import importlib.util
import json
import math
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.solidcraft import measure, sc  # noqa: E402
sys.path.append(str(Path(__file__).resolve().parents[1] / "fusion"))  # run_fusion의 `import fmcp`용. 뒤에 붙여 같은 이름 모듈을 가리지 않는다
from scripts.fusion import run_fusion  # noqa: E402  가져오기만으로는 Fusion을 띄우지 않는다

VIEWS = ("top", "bottom", "front", "back", "left", "right", "iso")


def bottom_camera(bodies):
    """아래 등각: 모델 bbox 중심을 아래에서 본다."""
    lo = [min(b["bbox"]["min"][i] for b in bodies) for i in range(3)]
    hi = [max(b["bbox"]["max"][i] for b in bodies) for i in range(3)]
    return {"target": [(a + b) / 2 for a, b in zip(lo, hi)], "yaw": 0.785, "pitch": -0.6, "distance": 1.6 * math.dist(lo, hi)}


def export_parts(design, folder):
    """최상위 컴포넌트마다 그 자리의 STEP 하나 (루트에 바로 있는 몸체는 뺀다).
    몸체를 골라 내보내면 하위 컴포넌트 이름이 없어져 measure가 랜드 면을 못 가리므로 LAND_는 여기서 뺀다."""
    res = sc.run([{"command": "component.list", "params": {"bodies": True}},
                  {"command": "inspect.measure", "params": {"names_only": True}}], inp=design)
    components = res[0]["components"]
    names = {c["id"]: c["name"] for c in components}
    top = {b: names[t] for t, _, c, _ in measure.placements(components)
           if not c["name"].startswith("LAND_") for b in c["bodies"]}
    parts = {}
    for b in res[1]["bodies"]:
        if b["definition"] in top:
            parts.setdefault(top[b["definition"]], []).append(b["name"])
    folder.mkdir(exist_ok=True)
    if parts:
        sc.run([{"command": "file.export_step", "params": {"path": str(folder / f"{n}.step"), "bodies": bodies}}
                for n, bodies in parts.items()], inp=design)


def main(script, params, concept, mode, out, views=False):
    png = Path(out).resolve()
    parts = png.with_name(f"{png.stem}_parts")
    step, design = png.with_suffix(".step"), png.with_suffix(".sc")
    try:
        if not sc.CLI:
            raise sc.ScError("solidcraft-cli 없음")
        if not Path(script).is_file():
            raise ValueError(f"형상 스크립트 없음: {script}")
        P = json.loads(Path(params).read_text(encoding="utf-8"))
        view = run_fusion.shot_dir(params, mode)
        png.parent.mkdir(parents=True, exist_ok=True)
        for f in (png, step, design, *parts.glob("*.step")):  # 지난 결과가 이번 결과처럼 남지 않게
            f.unlink(missing_ok=True)
    except (sc.ScError, OSError, KeyError, IndexError, ValueError) as e:
        print(f"SolidCraft 빌드 실패: {e}", file=sys.stderr)
        return 2
    try:
        spec = importlib.util.spec_from_file_location("case_script", Path(script).resolve())
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        if not hasattr(module, "commands"):
            print(f"SolidCraft 빌드 실패: {script}에 commands 함수가 없음", file=sys.stderr)
            return 2
        steps = module.commands(P, concept, mode)
    except Exception:
        traceback.print_exc()
        return 1
    run_fusion.bus_core.report(program="solidcraft", note=mode)
    try:
        res = sc.run([*steps, {"command": "inspect.measure", "params": {}}], out=[step], save=design)
    except sc.StepError as e:
        print(f"형상 스크립트 실패: {e}", file=sys.stderr)
        return 1
    except sc.ScError as e:
        print(f"SolidCraft 빌드 실패: {e}", file=sys.stderr)
        return 2
    count = res[-1].get("body_count") or len(res[-1]["bodies"])
    if count > sc.MAX_BODIES:
        print(f"SolidCraft 빌드 실패: 조립 몸체 {count}개는 {sc.MAX_BODIES}개 한도를 넘어 {step.name}을 뒤 단계에서 "
              f"다 읽을 수 없음\n{sc.LAND_ACTION}\n"
              f"{step.name}·{design.name}은 남겨 둠 (뒤 단계에서 읽을 수 없음)", file=sys.stderr)
        return 2
    try:
        if mode == "build":
            export_parts(design, parts)
        if view == "iso-bottom-right":
            sc.snapshot(design, png, camera=bottom_camera(res[-1]["bodies"]))
        else:
            sc.snapshot(design, png, view="iso" if view == "iso-top-right" else view)
        for name in VIEWS if views else ():
            sc.snapshot(design, png.with_name(f"{png.stem}_{name}.png"), view=name)
    except (sc.ScError, KeyError, ValueError) as e:
        print(f"SolidCraft 부품 STEP·그림 실패: {e}", file=sys.stderr)
        return 2
    run_fusion.bus_core.report(program="solidcraft", note="끝")
    print("saved", png, "| step", step, "exists" if step.is_file() else "MISSING")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    args = [a for a in sys.argv[1:] if a not in ("--history", "--views")]
    if len(args) != 5:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    sys.exit(main(*args, views="--views" in sys.argv))
