"""기구 도구(Fusion 360 / SolidCraft)를 골라 실행기로 넘긴다.
사용: python scripts/cad.py <build|part|measure|section> [--tool fusion|solidcraft] <그 실행기의 인자 그대로>
도구: --tool, 없으면 인자 경로가 든 projects/<이름>/00-Spec/spec.yaml의 mechanical.cad_tool, 그것도 없으면 fusion
종료 코드: 실행기의 것 그대로 (0 통과, 1 검사 불일치, 2 도구·생성 실패, 3 사용자 문서 열림 — Fusion만)
"""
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


def main(argv):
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
