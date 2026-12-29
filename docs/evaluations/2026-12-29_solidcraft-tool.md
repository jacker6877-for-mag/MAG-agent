# SolidCraft 도구 실제 확인 (2026-12-29)

## 결론
- 측정 판정과 케이스 빌드는 두 도구가 같다. `interview-test` STEP 3개의 `mech_check.py` 결과가 같고(L1 없음, L2 2건), 같은 형상 목록으로 만든 케이스는 `cad.py compare`가 0(같음)이다.
- 단면은 한 곳이 다르다. SolidCraft가 USB-C 혀 끝의 호를 반대쪽(오목)으로 그린다(그림 ①). 고치지 않았다. SolidCraft 단면의 작은 호는 판정 근거로 바로 쓰지 않는다.
- SolidCraft 측정은 느리다. 이번 446초(다른 작업과 동시에 실행), 앞선 단독 실측 327초. Fusion은 10초(이미 실행 중인 상태)였다.

## 1. 측정 (`CASE_TRAY`, `CASE_TOPCAP`, `PART_BATTERY`)

| 항목 | Fusion 360 | SolidCraft | 차이 |
|---|---|---|---|
| `mech_check.py` 판정 | 통과, L2 2건 | 통과, L2 2건 | 같음 |
| 겹침 | 0건 | 0건 | 부피 차이는 이 자료로 미확인 |
| 간극 `CASE_TRAY`↔`CASE_TOPCAP` / ↔`PART_BATTERY` | 0.000 / 0.000 mm | 0.000 / 0.000 mm | 0 |
| 벽 두께 최솟값 `CASE_TRAY` / `CASE_TOPCAP` | 1.000 / 1.000 mm | 1.000 / 1.000 mm | 0 |
| 걸린 시간 | 10초 | 446초 | |

- 벽 두께 SolidCraft 표본: `CASE_TRAY` rays 6522, skipped 13, edge_mm 5, mesh_tol 0.2 / `CASE_TOPCAP` rays 5416, skipped 0, edge_mm 4, mesh_tol 0.2. 최솟값이 같아도 위치(`at`)는 다르다. 표본 간격보다 좁은 얇은 곳은 놓칠 수 있다.
- 겹침이 없는 자료라 겹침 부피는 비교하지 못했다. 겹침 부피 일치는 형식 확인 때 다른 시험 STEP에서 본 것뿐이다(11815.022 mm³, `docs/handoff-archive/HANDOFF-2026-12-26.md`).
- 몸체 이름은 SolidCraft가 STEP 이름(`tray` 등)을, Fusion이 `본체1`을 낸다. 판정은 컴포넌트 이름을 쓴다.

## 2. 단면 (`C2_ASSEMBLY.step`, `--axis y --offset 0`)

![두 도구의 단면](2026-12-29_solidcraft-tool/section_compare.png)

| 컴포넌트 | 좌표 범위 차이(최대) | 한쪽 점에서 다른 쪽 선까지 최대 거리 |
|---|---|---|
| `CASE_TRAY`, `CASE_TOPCAP`, `MOVE_DIAL` | 0.000 mm | 0.028 mm 이하 |
| `PART_LEDRING`, `PART_BATTERY`, `MOVE_BUTTON` | 0.000 mm | 0.000 mm |
| `PCB_MAIN` | 0.011 mm | 0.350 mm (그림 ①) |

- 두 도구 모두 부품 7개. 걸린 시간 Fusion 10초, SolidCraft 13초.
- ① Fusion은 x = -32.1의 직선과 양 끝 모서리 호(R0.2)를 그린다. SolidCraft는 `(-31.9, 11.88)`~`(-31.9, 12.58)`를 호 하나로 내고, 중간점을 -32.13이 아니라 -31.37로 그린다.
- 원인(확인한 것): `scripts/solidcraft/section.py`의 호 방향 판정에서 반시계 중간점은 몸체 경계가 아니고 시계 중간점은 경계로 나와 시계를 골랐다(`본체9`, `본체27`). 실제 단면에 가까운 쪽은 반시계다. 시계 중간점이 경계로 나오는 이유와, 호 하나로 합쳐 나오는 이유는 미확인.
- 좌표 범위 비교만으로는 이 차이가 드러나지 않는다(범위 차이 0.011 mm).

## 3. 케이스 빌드 (`example_case.py` ↔ Fusion `case_lib`)

| 조건 | 결과 |
|---|---|
| 외형 60×40×20, R4, 벽 2, boss(거치 리브) + opening + pcb_rib + pocket | `cad.py compare` 0: 컴포넌트 1개, 몸체 수·부피·겉넓이·경계 상자·무게중심 같음(허용 0.01 mm) |

- Fusion 형상 스크립트는 `case_lib.apply_features`를 쓰고 외형·안쪽 공간만 돌출과 필렛으로 만들었다(임시 스크립트, 보관하지 않음).
- `compare`가 보는 값이 모두 같은 다른 형상은 잡지 못한다.

## 확인하지 않은 것
- `cad.py part`(부품 STEP)의 도구 간 비교, `--axis x` 단면, 게시판 `mech` 에이전트 실행.
