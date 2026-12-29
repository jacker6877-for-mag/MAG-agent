"""solidcraft-cli를 화면 없이 부르는 얇은 감싸개. SolidCraft 실행기들이 import해서 쓴다.
run(명령 목록) → 단계별 결과, snapshot(설계, png) → 그림. 실패는 모두 ScError (종료 코드는 다 1이라 stderr와 결과의 error로 판단).
"""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

DEFAULT = "C:/Program Files/SolidCraft/solidcraft-cli.exe"
TIMEOUT_S = 600


class ScError(Exception):
    pass


class StepError(ScError):
    """명령 단계·타임라인 피처 실패 (시간 초과·실행 실패·깨진 결과는 ScError)."""


def find_cli():
    return shutil.which("solidcraft-cli") or (DEFAULT if os.path.isfile(DEFAULT) else None)


CLI = find_cli()  # 없으면 None


def _exec(args):
    if not CLI:
        raise ScError("solidcraft-cli 없음")
    try:
        return subprocess.run([CLI, *args], capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=TIMEOUT_S)
    except subprocess.TimeoutExpired:
        raise ScError(f"solidcraft-cli {args[0]} 시간 초과 ({TIMEOUT_S}초)")
    except OSError as e:
        raise ScError(f"solidcraft-cli 실행 실패: {e}")


def run(commands, inp=None, out=(), save=None):
    with tempfile.TemporaryDirectory() as tmp:
        script, result = Path(tmp) / "script.json", Path(tmp) / "out.json"
        script.write_text(json.dumps(commands, ensure_ascii=False), encoding="utf-8")
        args = ["run", str(script)]
        if inp:
            args += ["--in", str(inp)]
        for f in out:
            args += ["--out", str(f)]
        if save:
            args += ["--save", str(save)]
        p = _exec(args + ["--results", "--json-out", str(result), "--quiet"])
        # 타임라인 피처 실패는 결과 파일을 쓰지 않고 stderr에만 이유가 나온다
        try:
            data = json.loads(result.read_text(encoding="utf-8")) if result.is_file() else None
        except json.JSONDecodeError as e:
            raise ScError(f"solidcraft-cli 결과 JSON이 깨짐 (종료 코드 {p.returncode}): {e}\n{p.stderr.strip()}")
    if p.returncode == 0 and isinstance(data, list):
        return data
    msg = [f"solidcraft-cli run 실패 (종료 코드 {p.returncode})", p.stderr.strip()]
    e = data.get("error") if isinstance(data, dict) else None
    if e:
        msg.append(f"단계 {e.get('step')} ({e.get('command')}): {e.get('error')}")
    raise (StepError if p.returncode == 1 else ScError)("\n".join(m for m in msg if m))


def snapshot(design, out_png, view=None, camera=None):
    args = ["snapshot", "--in", str(design), "--out", str(out_png)]
    if view:
        args += ["--view", view]
    if camera:
        args += ["--camera", json.dumps(camera)]
    p = _exec(args)
    if p.returncode != 0:
        raise ScError(f"solidcraft-cli snapshot 실패 (종료 코드 {p.returncode})\n{p.stderr.strip()}")
