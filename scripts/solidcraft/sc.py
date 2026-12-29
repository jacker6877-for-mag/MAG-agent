"""solidcraft-cli를 화면 없이 부르는 얇은 감싸개. SolidCraft 실행기들이 import해서 쓴다.
run(명령 목록) → 단계별 결과, snapshot(설계, png) → 그림. 실패는 모두 ScError (종료 코드는 다 1이라 stderr와 결과의 error로 판단).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

DEFAULT = "C:/Program Files/SolidCraft/solidcraft-cli.exe"
TIMEOUT_S = 600
# STEP 하나의 몸체가 이보다 많으면 SolidCraft는 나머지를 버리고 읽는다(0.48.1 실측)
MAX_BODIES = 10000
LAND_ACTION = "조치: 부품 STEP의 LAND_ 랜드 면을 지우고 다시 빌드 (case_lib.drop_land, shared/mech/solidcraft.md)"
# 면·몸체·컴포넌트를 버리고 읽었다는 STEP 가져오기 경고. "left out"만으로는 안 된다:
# 넓이 0 슬릿·선 모서리 같은 정리 경고에도 그 문구가 있다
DROPPED = re.compile(r"the rest (is|are|was) left out|components were left out|could not be copied and were left out"
                     r"|: left out: |: not imported: ")
BODY_LIMIT = "bodies: the rest are left out"
_checked, _told = set(), set()  # 읽기 확인을 마친 STEP, 이미 알린 경고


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


def _import_warnings(path, warnings):
    """file.insert_step의 경고: 형상을 버렸으면 ScError, 그 밖에는 종류마다 하나씩 stderr에 알리고 계속."""
    name = Path(path).name
    lost = [w for w in warnings if DROPPED.search(w)]
    if lost:
        limit = next((w for w in lost if BODY_LIMIT in w), None)
        if not limit:
            more = f" (외 {len(lost) - 1}건)" if len(lost) > 1 else ""
            raise ScError(f"{name}: SolidCraft가 STEP을 다 읽지 못함: {lost[0]}{more}")
        try:
            n = len(re.findall(rb"(?:MANIFOLD_SOLID_BREP|SHELL_BASED_SURFACE_MODEL)\s*\(", Path(path).read_bytes()))
        except OSError:
            n = 0
        count = f", 파일의 솔리드·면 모델 {n}개" if n else ""
        raise ScError(f"{name}: SolidCraft가 STEP을 다 읽지 못함 (몸체 {MAX_BODIES}개 한도{count}): {limit}\n{LAND_ACTION}")
    kinds = {}
    for w in warnings:
        kinds.setdefault(re.sub(r"'[^']*'|[\d.]+(e-?\d+)?", "#", w), []).append(w)
    for same in kinds.values():
        line = f"STEP 경고 {name}: {same[0]}" + (f" (같은 종류 {len(same)}건)" if len(same) > 1 else "")
        if line not in _told:
            _told.add(line)
            print(line, file=sys.stderr)


def _check_step(path):
    """--in으로 연 STEP은 결과에 가져오기 경고가 실리지 않아, 파일마다 한 번 file.insert_step으로 읽어 확인한다."""
    path = Path(path).resolve()
    if not path.is_file():
        return  # 없는 파일은 본 실행이 알린다
    st = path.stat()
    key = (str(path), st.st_mtime_ns, st.st_size)
    if key not in _checked:
        run([{"command": "file.insert_step", "params": {"path": str(path)}}])
        _checked.add(key)


def run(commands, inp=None, out=(), save=None):
    if inp and Path(inp).suffix.lower() in (".step", ".stp"):
        _check_step(inp)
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
        try:
            for c, r in zip(commands, data):
                if c["command"] == "file.insert_step":
                    _import_warnings(c["params"]["path"], r.get("warnings") or [])
        except ScError:
            for f in (*out, save):  # 몸체가 빠진 결과는 멀쩡한 파일처럼 보이므로 남기지 않는다
                if f:
                    Path(f).unlink(missing_ok=True)
            raise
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
