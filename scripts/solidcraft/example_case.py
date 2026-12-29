"""형상 스크립트 본보기: 외형 상자 → 세로 모서리 필렛 → 쉘(위 열림) → 케이스 형상 항목(case_lib).
실행: python scripts/cad.py build --tool solidcraft scripts/solidcraft/example_case.py <params.json> <콘셉트> build <out.png> --views
params.json: features_json(case_features.py 결과 경로), floor_z(바닥 윗면 = 벽 두께), 선택 L·W·H·wall·r.
"""
import json
from pathlib import Path

from scripts.solidcraft import case_lib
from scripts.solidcraft.case_lib import cmd


def commands(P: dict, concept: str, mode: str) -> list[dict]:
    L, W, H = P.get("L", 60), P.get("W", 40), P.get("H", 20)
    wall, r = P.get("wall", 2.0), P.get("r", 4.0)
    features = json.loads(Path(P["features_json"]).read_text(encoding="utf-8")) if P.get("features_json") else []
    return [cmd("component.create", name="CASE_TRAY"),
            cmd("solid.box", length=L, width=W, height=H, corner=[0, 0, 0], body_name="CASE_TRAY"),
            cmd("solid.fillet", edges=[[x, y, H / 2] for x in (0, L) for y in (0, W)], radius=r),
            cmd("solid.shell", faces=[[L / 2, W / 2, H]], thickness=wall),
            *case_lib.feature_commands(features, P.get("floor_z", wall), "CASE_TRAY", wall),
            cmd("component.activate", component="root")]
