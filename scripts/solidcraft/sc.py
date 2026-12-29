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
# STEP 하나의 몸체가 이보다 많으면 SolidCraft는 나머지를 버리고 읽는다(0.76.0 실측: 101,000개 → 100,000개)
MAX_BODIES = 100000
LAND_ACTION = "조치: 부품 STEP의 LAND_ 랜드 면을 지우고 다시 빌드 (case_lib.drop_land, shared/mech/solidcraft.md)"
# 면·몸체·컴포넌트를 버리고 읽었다는 STEP 가져오기 경고. "left out"·"not imported"만으로는 안 된다:
# 넓이 0 슬릿, 공차 안에서 겹친 모서리의 조각 면("N faces not imported: its coincident boundary edges …") 같은
# 정리 경고에도 그 문구가 있다. 면을 잃으면 "left out: face #…"이나 아래 이유가 붙는다(0.76.0 실측).
# 껍질이 안 닫혀 면으로 떨어진 솔리드("imported as surfaces")도 손실이다. 일부러 둔 면(LAND_ 등)에는 이 경고가 없다(실제 STEP 57개)
DROPPED = re.compile(r"the rest (is|are|was) left out|components were left out|could not be copied and were left out"
                     r"|: left out: |: not imported: |: faces left out|: imported as (surfaces|an open body)"
                     r"|not imported: (excluded while recovering|could not resolve)")
# STEP이 적은 공차(Fusion은 0.01)를 SolidCraft가 그대로 쓰면 0.15 mm 이하 리브·홈의 단면 선이 빠지고 공차보다 얕은
# 겹침이 접촉으로 나온다(0.76.0 실측). SolidCraft가 자기 STEP에 적는 값으로 낮춰 읽는다.
# shortcut: 값을 mm로 본다. 단위가 m인 STEP(적힌 값 1.E-5 = 0.01 mm)은 그대로 읽힌다, 그런 부품을 쓰게 되면 단위를 읽는다
STEP_TOL = b"2.E-5"
UNCERTAINTY = re.compile(rb"(UNCERTAINTY_MEASURE_WITH_UNIT\s*\(\s*LENGTH_MEASURE\s*\(\s*)([-+.\dEe]+)")
BODY_LIMIT = "bodies: the rest are left out"
_told = set()  # 이미 알린 경고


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
    """STEP 가져오기 경고: 형상을 버렸으면 ScError, 그 밖에는 종류마다 하나씩 stderr에 알리고 계속."""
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


def _fine(path, folder):
    """공차를 STEP_TOL로 낮춘 임시 사본의 경로 (이름은 같다). 낮출 것이 없거나 읽을 수 없으면 받은 경로 그대로."""
    try:
        old = Path(path).read_bytes() if Path(path).suffix.lower() in (".step", ".stp") else b""
    except OSError:
        return str(path)  # 없는 파일은 본 실행이 알린다

    def lower(m):
        try:
            return m[1] + STEP_TOL if float(m[2]) > float(STEP_TOL) else m[0]
        except ValueError:  # 깨진 숫자는 SolidCraft의 읽기에 맡긴다
            return m[0]
    new = UNCERTAINTY.sub(lower, old)
    if new == old:
        return str(path)
    copy = Path(tempfile.mkdtemp(dir=folder)) / Path(path).name
    copy.write_bytes(new)
    return str(copy)


def run(commands, inp=None, out=(), save=None):
    with tempfile.TemporaryDirectory() as tmp:
        given = {str(p) for p in [inp, *(c["params"]["path"] for c in commands if c["command"] == "file.insert_step")] if p}
        fine = {p: _fine(p, tmp) for p in given}
        script, result = Path(tmp) / "script.json", Path(tmp) / "out.json"
        script.write_text(json.dumps([{**c, "params": {**c["params"], "path": fine[str(c["params"]["path"])]}}
                                      if c["command"] == "file.insert_step" else c for c in commands],
                                     ensure_ascii=False), encoding="utf-8")
        args = ["run", str(script)]
        if inp:
            args += ["--in", fine[str(inp)]]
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
            if inp:  # --in으로 연 파일의 가져오기 경고는 결과가 아니라 stderr에 "<경로>: warning: …"으로 나온다
                head = f"{fine[str(inp)]}: warning: "
                _import_warnings(inp, [s[len(head):] for s in p.stderr.splitlines() if s.startswith(head)])
            for c, r in zip(commands, data):
                if c["command"] == "file.insert_step":
                    _import_warnings(c["params"]["path"], r.get("warnings") or [])
        except ScError:
            for f in (*out, save):  # 몸체가 빠진 결과는 멀쩡한 파일처럼 보이므로 남기지 않는다
                if f:
                    Path(f).unlink(missing_ok=True)
            raise
        return data
    stderr = p.stderr.strip()
    for path, copy in fine.items():
        stderr = stderr.replace(copy, path)
    msg = [f"solidcraft-cli run 실패 (종료 코드 {p.returncode})", stderr]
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
