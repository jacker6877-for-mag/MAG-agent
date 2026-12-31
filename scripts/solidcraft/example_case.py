"""형상 스크립트 본보기: 외형 상자 → 세로 모서리 필렛 → 쉘(위 열림) → 케이스 형상 항목(case_lib) → 부품 STEP 배치.
실행: python scripts/cad.py build --tool solidcraft scripts/solidcraft/example_case.py <params.json> <콘셉트> build <out.png> --views
params.json: features_json(case_features.py 결과 경로), floor_z(바닥 윗면 = 벽 두께), 선택 L·W·H·wall·r,
part_step(PCB·부품 STEP 절대 경로)·part_name·part_at[x, y, z](STEP 원점이 놓일 자리).
mode: build = 조립 상태, explode = 부품을 위로 explode_z(기본 H + 20)만큼 띄움, step1 = 케이스만, step2 = 부품까지.
"""
import json
from pathlib import Path

from scripts.solidcraft import case_lib
from scripts.solidcraft.case_lib import cmd


def commands(P: dict, concept: str, mode: str) -> list[dict]:
    L, W, H = P.get("L", 60), P.get("W", 40), P.get("H", 20)
    wall, r = P.get("wall", 2.0), P.get("r", 4.0)
    features = json.loads(Path(P["features_json"]).read_text(encoding="utf-8")) if P.get("features_json") else []
    part = []
    if P.get("part_step") and mode != "step1":
        x, y, z = P["part_at"]
        z += P.get("explode_z", H + 20) if mode == "explode" else 0
        part = [cmd("file.insert_step", path=P["part_step"], name=P["part_name"],
                    matrix=[[1, 0, 0, x], [0, 1, 0, y], [0, 0, 1, z]]),
                *case_lib.drop_land(P["part_step"])]
    elif mode == "explode":
        raise ValueError("explode: 띄울 부품이 없음 (params에 part_step)")
    return [cmd("component.create", name="CASE_TRAY"),
            cmd("solid.box", length=L, width=W, height=H, corner=[0, 0, 0], body_name="CASE_TRAY"),
            cmd("solid.fillet", edges=[[x, y, H / 2] for x in (0, L) for y in (0, W)], radius=r),
            cmd("solid.shell", faces=[[L / 2, W / 2, H]], thickness=wall),
            *case_lib.feature_commands(features, P.get("floor_z", wall), "CASE_TRAY", wall),
            cmd("component.activate", component="root"), *part]
