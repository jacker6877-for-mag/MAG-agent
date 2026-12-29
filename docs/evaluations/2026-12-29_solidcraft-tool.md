# SolidCraft 도구 실제 확인 (2026-12-29)

## 결론
- 측정 판정과 케이스 빌드는 두 도구가 같다. `interview-test` STEP 3개의 `mech_check.py` 결과가 같고(L1 없음, L2 2건), 같은 형상 목록으로 만든 케이스는 `cad.py compare`가 0(같음)이다.
- 단면은 같다(선 사이 거리 0.028 mm 이하). 처음 실측에서 SolidCraft가 USB-C 혀 끝을 반대쪽(오목) 호로 그린 결함은 고쳤다(그림 ①은 고친 뒤).
- SolidCraft 측정은 느리다. 이번 446초(다른 작업과 동시에 실행), 앞선 단독 실측 327초. Fusion은 10초(이미 실행 중인 상태)였다.

## 1. 측정 (`CASE_TRAY`, `CASE_TOPCAP`, `PART_BATTERY`)

| 항목 | Fusion 360 | SolidCraft | 차이 |
|---|---|---|---|
| `mech_check.py` 판정 | 통과, L2 2건 | 통과, L2 2건 | 같음 |
| 겹침 | 0건 | 0건 | 부피 차이는 이 자료로 미확인 |
| 간극 `CASE_TRAY`↔`CASE_TOPCAP` / ↔`PART_BATTERY` | 0.000 / 0.000 mm | 0.000 / 0.000 mm | 0 |
| 벽 두께 최솟값 `CASE_TRAY` / `CASE_TOPCAP` | 1.000 / 1.000 mm | 1.000 / 1.000 mm | 0 |
| 걸린 시간 | 10초 | 446초 | |

- 출처: `python scripts/cad.py measure --tool fusion|solidcraft steps.json <measure.json>` → `python scripts/mech_check.py <measure.json> <check.json>`. 입력은 주 체크아웃 `projects/interview-test/01-Case/02-STEP/`의 `CASE_TRAY.step`, `CASE_TOPCAP.step`, `PART_BATTERY.step`(`steps.json`). 파일: `2026-12-29_solidcraft-tool/measure/`.
- 단독 실측 327초는 작업 3에서 `python scripts/cad.py measure --tool solidcraft`로 잰 값이다.
- 벽 두께 SolidCraft 표본: `CASE_TRAY` rays 6522, skipped 13, edge_mm 5, mesh_tol 0.2 / `CASE_TOPCAP` rays 5416, skipped 0, edge_mm 4, mesh_tol 0.2. 최솟값이 같아도 위치(`at`)는 다르다. 표본 간격보다 좁은 얇은 곳은 놓칠 수 있다. Fusion도 면마다 표본점에서 재므로 같은 한계가 있다(`scripts/fusion/mech_measure.py` `wall_samples()`).
- 겹침이 없는 자료라 겹침 부피는 비교하지 못했다. 겹침 부피 일치는 형식 확인 때 다른 시험 STEP에서 본 것뿐이다(11815.022 mm³, `docs/handoff-archive/HANDOFF-2026-12-26.md`).
- 몸체 이름은 SolidCraft가 STEP 이름(`tray` 등)을, Fusion이 `본체1`을 낸다. 판정은 컴포넌트 이름을 쓴다.

## 2. 단면 (`C2_ASSEMBLY.step`, `--axis y --offset 0`)

![두 도구의 단면](2026-12-29_solidcraft-tool/section_compare.png)

| 컴포넌트 | 좌표 범위 차이(최대) | 한쪽 점에서 다른 쪽 선까지 최대 거리 |
|---|---|---|
| `CASE_TRAY`, `CASE_TOPCAP`, `MOVE_DIAL`, `PCB_MAIN` | 0.011 mm 이하 | 0.028 mm 이하 |
| `PART_LEDRING`, `PART_BATTERY`, `MOVE_BUTTON` | 0.000 mm | 0.000 mm |

- 출처: `python scripts/cad.py section --tool fusion|solidcraft <STEP> sec_<도구>.svg --axis y --offset 0`, STEP은 주 체크아웃 `projects/interview-test/01-Case/02-STEP/C2_ASSEMBLY.step`. 결과 JSON과 그림 합성 `compose.py`: `2026-12-29_solidcraft-tool/section/`(`compose.py`는 위 명령이 함께 낸 `sec_<도구>.png`를 읽는다).
- 두 도구 모두 부품 7개. 걸린 시간 Fusion 10초, SolidCraft 13초.
- ① 두 도구 모두 x = -32.1의 직선(12.08~12.38)과 양 끝 0.2 mm 모따기를 같은 좌표로 그린다.
- 고친 결함의 원인 둘: 평면이 몸체의 면(y = 0의 대칭 분할면)과 겹치면 ⓐ SolidCraft `sketch.intersect`가 한 원 위에 놓인 꼭짓점의 꺾은선(모따기 셋)을 호 하나로 돌려주고, ⓑ `classify_points`는 그 면 위의 모든 점을 경계로 판정해 방향이 거꾸로 골라졌다. 이제 겹치는 몸체만 면 양쪽 ±0.005 mm를 잘라 합치고(같은 선은 하나만), 호는 `sketch.inspect`의 start→end 반시계를 그대로 쓴다(점 판정 없음).
- 남은 한계: 변이 아주 많은 다각형(32각형, 반지름 5 mm)은 면과 겹치지 않아도 원 하나로 나온다(차이 0.024 mm).

## 3. 케이스 빌드 (`example_case.py` ↔ Fusion `case_lib`)

| 조건 | 결과 |
|---|---|
| 외형 60×40×20, R4, 벽 2, boss(거치 리브) + opening + pcb_rib + pocket | `cad.py compare` 0: 컴포넌트 1개, 몸체 수·부피·겉넓이·경계 상자·무게중심 같음(허용 0.01 mm) |

- 출처: `python scripts/cad.py build --tool fusion fu_case.py params.json A build fu.png`, `python scripts/cad.py build --tool solidcraft scripts/solidcraft/example_case.py params.json A build sc.png`, `python scripts/cad.py compare fu.step sc.step --json compare.json`. 치수는 `params.json`, 형상 목록은 `features.json`: `2026-12-29_solidcraft-tool/case/`(`params.json`의 `features_json`은 실행 때의 임시 폴더 절대 경로라 다시 돌릴 때 바꾼다).
- Fusion 형상 스크립트는 `case_lib.apply_features`를 쓰고 외형·안쪽 공간만 돌출과 필렛으로 만들었다(`case/fu_case.py`). STEP·`.sc`·뷰 PNG는 커서 보관하지 않았다.
- `compare`가 보는 값이 모두 같은 다른 형상은 잡지 못한다.

## 확인하지 않은 것
- `cad.py part`(부품 STEP)의 도구 간 비교, `--axis x` 단면, 게시판 `mech` 에이전트 실행.
