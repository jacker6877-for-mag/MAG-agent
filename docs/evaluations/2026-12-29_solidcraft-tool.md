# SolidCraft 도구 실제 확인 (2026-12-29)

## 결론
- 측정 판정과 케이스 빌드는 두 도구가 같다. `interview-test` STEP 3개의 `mech_check.py` 결과가 같고(L1 없음, L2 2건), 같은 형상 목록으로 만든 케이스는 `cad.py compare`가 0(같음)이다.
- 단면은 같다(선 사이 거리 0.028 mm 이하). 처음 실측에서 SolidCraft가 USB-C 혀 끝을 반대쪽(오목) 호로 그린 결함은 고쳤다(그림 ①은 고친 뒤).
- 실제 PCB가 든 전체 조립(STEP 16개, 몸체 6558개)도 끝까지 잰다: 4분 37초, 겹침 0건, `mech_check.py` 통과(L1 없음). `PCB_MAIN`과 기구 사이 1 mm 미만 틈 21건이 앞선 Fusion 측정과 0.0005 mm 안에서 같다(4절).
- 부품 STEP은 dims 22개가 모두 만들어지고, 공용 라이브러리의 Fusion산 STEP과 20개가 같다. 다른 2개는 비교한 입력이 달랐다(5절).
- SolidCraft 측정은 Fusion보다 느리다. STEP 3개에서 Fusion 10초(이미 실행 중인 상태), SolidCraft는 고치기 전 327~446초.

## 1. 측정 (`CASE_TRAY`, `CASE_TOPCAP`, `PART_BATTERY`)

| 항목 | Fusion 360 | SolidCraft | 차이 |
|---|---|---|---|
| `mech_check.py` 판정 | 통과, L2 2건 | 통과, L2 2건 | 같음 |
| 겹침 | 0건 | 0건 | 부피 차이는 이 자료로 미확인 |
| 간극 `CASE_TRAY`↔`CASE_TOPCAP` / ↔`PART_BATTERY` | 0.000 / 0.000 mm | 0.000 / 0.000 mm | 0 |
| 벽 두께 최솟값 `CASE_TRAY` / `CASE_TOPCAP` | 1.000 / 1.000 mm | 1.000 / 1.000 mm | 0 |
| 걸린 시간 | 10초 | 446초(벽 두께 광선을 케이스 STEP만 열고 쏘도록 고치기 전) | |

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

## 4. 실제 PCB가 든 전체 조립 측정 (`mech.fit` 자료, STEP 16개)

| 항목 | 결과 |
|---|---|
| 종료 코드 / 시간 | 0 / 277초(4분 37초). 간섭 검사 11초, 벽 두께 광선 248초, 나머지는 STEP 넣기와 메시 |
| 겹침 | 0건 |
| `mech_check.py` | 종료 코드 0, L1 없음, L2 18건 |
| `PCB_MAIN` ↔ 기구 1 mm 미만 틈 | 21건, Fusion 측정과 짝이 모두 같고 거리 차이 최대 0.0005 mm |
| 벽 두께 최솟값 `CASE_TRAY` / `CASE_TOPCAP` | 1.000 / 1.000 mm (1절과 같음) |

- 출처: `python scripts/solidcraft/measure.py steps.json <measure.json>`(단계별 시간을 적으려고 `sc.run`을 감싸 실행) → `python scripts/mech_check.py`. 입력 `fit/steps.json`(주 체크아웃 `projects/interview-test/01-Case/_temp/R-20261221-0002.1/steps.json`), 결과 `fit/sc_measure_summary.json`(몸체 목록은 개수로 줄임)·`fit/sc_check.json`.
- Fusion 값은 같은 폴더의 `m_board.json`·`m_high.json`·`m_rest.json`(2026-12-21 `mech.fit`, 두께 0 몸체를 빼고 구간을 나눠 잰 것). 짝지은 표: `fit/sc_measure_summary.json`의 `pcb_main_gaps_vs_fusion`. 겹침 부피는 이 자료에도 없어 비교하지 못했다.
- 고친 것 ①: 간섭 검사에서 같은 부품 안의 쌍과 두께 0 랜드 면(`LAND_`)을 뺐다. `PCB_MAIN_fit.step`은 몸체 6533개의 대부분이 랜드 면이라 전에는 결과가 잘려 종료 코드 2였다. `PCB_MAIN`·`MOVE_DIAL`·`PART_BATTERY` 3개로 15초, 종료 코드 0.
- 고친 것 ②: 벽 두께 광선은 그 케이스 STEP만 열고 쏜다. `view.pick` 시간은 설계에 든 몸체 수에 따라 늘어난다: 같은 광선 1024개에 케이스 2개만 열면 37.6초, 16개 조립(몸체 84개)이면 242.6초. `all`을 끄면 30.9 / 212.2초로 차이가 작다(`fit/pick_time.py`, 다른 작업과 동시에 실행).

## 5. 부품 STEP (`cad.py part`, 공용 부품 22개)

| 비교 | 결과 |
|---|---|
| dims 22개를 `make_part.py`로 생성 | 22개 모두 종료 코드 0 (고치기 전 18개, 4개는 길이 0 실크 선 때문에 실패) |
| Fusion산 STEP과 `cad.py compare` | 20개 같음(허용 0.01 mm), 2개 다름 |

- 다른 2개 `EC21A1540401`·`EC28A1520401`은 라이브러리의 STEP이 제조사 원본이고, SolidCraft 쪽은 dims의 외곽으로 만든 것이다. `EC21A1540401`은 원본이 `_vendor/`에 있지만 dims가 `make_part.py`가 읽지 않는 `vendor_step` 키를 써서 쓰이지 않았고(그 원본과 라이브러리 STEP은 `compare` 0), `EC28A1520401`은 `_vendor/`가 없다. 경계 상자는 같고 부피·겉넓이가 다르다. 원본 STEP을 입력으로 한 비교는 미확인.
- 비교는 두께 0 랜드 면(`LAND_`)을 뺀다. SolidCraft 부품 STEP에는 이 면이 없다.
- 출처: `parts/parts_all.py`(생성), `parts/cmp_all.py`(비교), 결과 `parts/compare_parts.json`. Fusion 쪽은 주 체크아웃 `shared/mech/parts/<품번>/<품번>.step`.

## 확인하지 않은 것
- `--axis x` 단면, 게시판 `mech` 에이전트 실행, 실제 자료의 겹침 부피, 회전이 든 `file.insert_step` 행렬.

## 실제 케이스 재현 (2026-12-29 추가)
**결론: 재현됨.** `interview-test` C2 케이스(12-16 Fusion 빌드, `case.py` 611줄)를 같은 `params.json`·`features.json`으로 SolidCraft 형상 스크립트(379줄)로 다시 만들었다. 컴포넌트 16개가 조립 STEP 비교에서 모두 같음(허용 0.01 mm), `mech_check` 판정도 같다(L1 0, L2 16건의 대상·값 같음, 1 mm 미만 틈 41건 같음).

| 항목 | 값 |
|---|---|
| `CASE_TRAY` 부피 차 | −0.0012 mm³ (13538.52 가운데) |
| `CASE_TOPCAP` 부피 차 | +0.000002 mm³ (7473.56 가운데), 겉넓이 차 −0.022 mm² |
| 단면 선 거리 (y=0, x=−8.1) | 최대 0.025 mm |
| 걸린 시간 | 전체 28분, 빌드 80초, 측정 263초 |

- 근거와 자료: `2026-12-29_solidcraft-tool/repro/` (`report.md`, `case_sc.py`, `compare_table.json`, `compare_iso.png`, `section_usb_y0.png`, `check.json`). 제작 부품 2개와 다이얼은 `cad.py compare`로 따로 다시 돌려 같음을 확인했다.
- **찾은 결함(고침)**: SolidCraft는 STEP을 읽을 때 몸체 10,000개에서 멈추고 나머지를 버린다. 부품 STEP의 랜드 면 때문에 첫 빌드가 11,919개가 됐고, `cad.py section`이 부품 7개 중 3개만 그리고도 종료 코드 0을 냈다. 이제 `build`·`section`·`compare`·`measure`는 코드 2와 조치를 내고(`scripts/solidcraft/sc.py`), 랜드 면은 `case_lib.drop_land`로 지운다.
- 절차 문서만으로 막힌 곳 10곳(`repro/report.md` 5절)은 `shared/mech/solidcraft.md`·`detail.md`에 넣었다.
- 범위: 완성된 Fusion 스크립트를 옮긴 것이다. SolidCraft로 처음부터 설계하는 것, 게시판에서 기구 에이전트를 돌리는 것, Codex 교차 검증은 하지 않았다. 비교 수치는 양쪽 STEP을 모두 SolidCraft로 잰 것이다.

## SolidCraft 0.76.0 업그레이드 확인 (2026-12-30)
**결론: 실행기를 고친 뒤 0.48.1 때와 판정이 모두 같고, 틈 거리도 0.0005 mm 안에서 같다.** 고치지 않으면 종료 코드 0으로 틀린 결과가 나왔다: 단면에서 필렛 곡선이 빠졌고, `CASE_TRAY`의 x=0.7 개구부(z 4.302~5.098)가 막혀 그려졌고, 실제 `CASE_TOPCAP`에 0.0057 mm짜리 거짓 얇은 벽 2곳이 나왔고, 0.01 mm보다 얕은 간섭이 접촉으로 나왔다. 형상 스크립트 `case_sc.py`는 고칠 것이 없었다.

| 항목 | 0.48.1 | 0.76.0 | 판정 |
|---|---|---|---|
| a. C2 케이스 재빌드 ↔ Fusion / ↔ 0.48.1 빌드 | 16개 같음 / — | 16개 같음 / 16개 같음 | 같음 |
| b. 그 빌드의 측정: L1 / L2 / 1 mm 미만 틈 | 0 / 16 / 41 | 0 / 16 / 41, 거리 차 0 | 같음 |
| b. 최소 벽 `CASE_TRAY` / `CASE_TOPCAP` | 1.0 / 1.0 mm | 1.0 / 1.0 mm | 같음 |
| c. 실제 PCB 조립(STEP 16개, 몸체 6558개): L1 / L2 / 틈 | 0 / 18 / 49 | 0 / 18 / 49, 거리 차 최대 0.0005 mm | 같음 |
| d. 부품 dims 22개: 종료 코드 0 / Fusion산과 같음 | 22 / 20 | 22 / 20 (다른 2개도 같은 부품) | 같음 |
| e. 단면 선 사이 최대 거리: 0.48.1 단면 / Fusion 단면과 | — | 0.028 / 0.026 mm, 열린 윤곽 0개 | 같음 |
| 시간: 빌드 / 측정 b / 측정 c | 80 / 263 / 277초 | 31 / 58 / 87초 | 빨라짐 |

- a 근거: `cad.py build --tool solidcraft case_sc.py params.json C2 build case.png` → `cad.py compare`. `up76/c2_vs_fusion.json`, `c2_vs_0481.json`.
- b 근거: `cad.py measure` → `mech_check.py`. `up76/c2_measure_summary.json`, `c2_check.json`. 표본(rays / skipped / edge_mm)은 `CASE_TRAY` 6542/15/5 → 6728/12/5, `CASE_TOPCAP` 5672/4/4 → 5586/0/4라 성겨지지 않았다. 최소 벽의 위치는 다르다(1.0인 곳이 여러 군데).
- c 근거: 입력 `fit/steps.json`, 결과 `up76/fit_measure_summary.json`, `fit_check.json`. 표본은 6522/13/5 → 6662/10/5, 5416/0/4 → 5400/0/4. 0.0005 차이는 `CASE_TRAY`↔`PCB_MAIN` 한 곳(0.9432 → 0.9427)이다. 공차를 낮춰 읽기 전에는 0.005~0.01 mm이던 틈 7건이 0으로 나왔다.
- d 근거: `parts/parts_all.py`, `parts/cmp_all.py` → `up76/compare_parts.json`. 다시 읽은 컴포넌트 이름은 22개 모두 `PART_<mpn>`(`up76/parts_names.json`). 다른 2개는 5절과 같은 `EC21A1540401`·`EC28A1520401`이다.
- e 근거: 컴포넌트별 거리와 선 수 `up76/section_line_distance_mm.json`(선을 0.05 mm 간격으로 나눠 양방향으로 잼). 0.48.1과는 C2 조립 y=0 최대 0.013, x=−8.1 최대 0.022, `C2_ASSEMBLY.step` y=0 최대 0.028 mm. Fusion 단면과는 0.011, 0.026, 0.020 mm. Fusion이 낸 기준 조립을 잘라도 Fusion 단면과 0.011, 0.026 mm다. 선 수가 다른 것은 두 도구가 곡선을 나누는 수가 달라서다. `CASE_TRAY.step` x=0.7은 개구부 위아래로 선 두 개(z 2.8~4.302, 5.098~15.05)가 나온다. `CASE_TRAY`·`CASE_TOPCAP`을 x 4 mm, y 6 mm 간격으로 58곳(몸체가 걸린 곳 56곳) 잘라 열린 윤곽이 없었다.

고친 것:

| 0.76.0의 동작 | 고친 곳 |
|---|---|
| 필렛·원뿔·기운 원통의 단면이 제어점 spline으로 나온다. 전에는 끝점이 없는 곡선이라 빠졌다 | `section.py`가 현 오차 0.002 mm 이하의 점열로 바꾼다 |
| STEP이 적은 공차에 비례해 단면 끝점과 틈을 합친다. Fusion STEP(0.01)에서 0.15 mm 이하 리브·홈의 선이 빠지고 0.01 mm보다 얕은 겹침이 접촉이 된다 | `sc.py`가 공차를 `2.E-5`(SolidCraft가 자기 STEP에 적는 값)로 낮춘 임시 사본을 읽는다. 단면·측정·비교·빌드 모두 |
| 선이 빠져도 오류가 없다 | `section.py`가 몸체마다 끝점의 짝을 세어 윤곽이 열려 있으면 코드 2. 그릴 수 없는 곡선(유리식·주기 spline 등)도 코드 2 |
| 평면이 몸체 모서리를 정확히 지나면 네 변 중 마주 보는 둘만 나와, 진짜 단면이 접촉처럼 통째로 빠진다 | `section.py`가 선을 뺀(또는 선이 없는) 몸체만 양옆 0.0025 mm(윤곽이 열려 있으면 0.02 mm)를 더 자른다. 양옆 모두 재료인데 그 평면에만 없으면 코드 2 |
| 껍질이 안 닫힌 솔리드가 `imported as surfaces` 경고만 내고 면으로 떨어진다 | `sc.py`가 형상 손실로 보고 코드 2 |
| 접하기만 한 평면에서 접선이 선으로 나온다 | `section.py`가 한 줄 위에 놓인 직선 묶음을 뺀다(원기둥 접선, 모서리 접촉) |
| 평면 메시의 가는 조각 중심이 몸체 모서리 위에 놓여 거짓 얇은 벽이 난다 | `measure.py`가 모서리·꼭짓점에 맞은 표본을 건너뜀으로 센다 |
| 면 위에서 출발한 광선이 오류 대신 경고와 빈 결과로 온다 | `measure.py`가 반씩 나눠 다시 쏘던 것을 없애고, 다른 이유의 경고면 실패시킨다 |
| 배치 이름이 `R2`처럼 번호 없이 올 수 있다 | `measure.py`·`section.py`가 이름 모양 대신 `definition`과 배치 경로로 짝짓는다 |
| STEP 몸체 한도가 100,000개다(101,000개 파일에서 확인) | `sc.MAX_BODIES` |
| 빠진 면 경고가 한 줄로 묶이고 이유가 붙는다 | `sc.py`가 형상을 잃은 이유만 실패로, 공차 안 정리는 알림으로 다룬다 |
| `run --in`이 가져오기 경고를 stderr에 낸다 | `sc.py`의 STEP 사전 읽기를 없앴다 |
| `_parts` STEP에 하위 컴포넌트 이름이 남는다 | 문서와 시험 |

- 공차를 낮춘 근거: 실제 STEP 57개(`CASE_TRAY`·`CASE_TOPCAP`·`MOVE_DIAL`, Fusion 기준 조립, `C2_ASSEMBLY`, 실제 PCB 조립 16개, 부품 STEP 22개, C2 재빌드와 그 `_parts`)를 원본 공차와 낮춘 공차로 읽어 몸체 수·열린 몸체 수가 모두 같고 부피·겉넓이 차가 0.001 mm³·mm² 이하였다. 형상 손실 경고는 새로 생기지 않았고, `MOVE_DIAL`의 `faces not imported … collapsed within tolerance`는 없어졌다. `EC28A1520401`에 `needs repair` 알림 1건이 새로 났지만 측정·단면 3곳은 코드 0이다.
- 윤곽 검사 허용 0.01 mm의 근거: 실제 케이스·조립·PCB 단면의 끝점 4560개에서 이어진 두 끝점의 거리는 최대 0.0067 mm였다. 폭이 0.01 mm보다 좁은 틈에서 빠진 선은 잡지 못한다.
- 모서리를 지나는 평면의 근거: 다각형 돌출 두 개(x=7, x=5)와 온전한 단면이 옆에 있는 몸체가 코드 2로 멈추고, 원기둥 접선·마름모 모서리·구의 접점은 그대로 조용히 빠진다(시험). `CASE_TRAY`·`CASE_TOPCAP`·Fusion 기준 조립의 꼭짓점 좌표 132곳(축마다 22곳)과 접촉 선이 빠지는 17곳에서 이 검사가 낸 거짓 코드 2는 0건이다. 132곳 중 7곳은 전부터 있던 윤곽 검사가 멈춘 곳이고 0.03 mm 옮기면 풀린다. 접촉이 없는 단면은 더 자르지 않는다.
- `imported as surfaces`를 실패로 본 근거: 위 57개에서 이 경고는 0건이다. 부품 STEP의 랜드 면(`LAND_`)은 처음부터 열린 면이라 경고를 내지 않아 예외를 두지 않았다.
- 배치 이름의 근거: KiCad가 낸 실제 PCB STEP(주 체크아웃 `projects/interview-test/01-Case/03-PCB/interview-test.step`)의 둘째 배치부터 몸체 이름이 `R_0603_1608Metric (interview-test:1/R501)`로 온다. 이 파일이 `measure`(코드 0)와 `compare`(자기 자신과 같음, 컴포넌트 26개)를 통과하고, 단면이 컴포넌트를 못 찾은 몸체는 0개다.
- 사전 읽기를 없앤 근거: 실제 STEP 4개에서 `file.insert_step`의 경고와 `--in`의 stderr 경고가 같았다(1633건짜리 `PCB_MAIN_fit.step` 포함). `needs repair` 한 종류만 `--in`에 없는데 실행기가 실패로 보지 않는 경고다. 면 정의를 지운 STEP은 두 길 모두 실패한다(시험 `test_lost_face_real_cli`).
- 경고 구분의 근거: 상자 STEP의 면·모서리·껍질을 지워 보면 `left out: face #…`이나 `not imported: missing entity …`가 늘 함께 나왔다. 정리 경고가 난 `MOVE_DIAL`은 Fusion STEP과 `compare`가 같음이다. 처음 보는 문구는 알리고 계속하므로 놓칠 수 있다.

남은 한계: 몸체의 한 부분만 사라졌을 때는 뺀 선에서 0.02 mm 떨어진 점으로 확인하므로, 폭이 0.02 mm보다 좁은 부분은 못 잡는다. 다른 단면이 남은 몸체에서 한 부분의 선이 하나도 나오지 않으면 역시 못 잡는다. 틈이 0이면 두 점이 같아 `mech_check.py`가 수직 접촉도 "(수평)" 한도 0.2로 적는다(Fusion 경로와 공유하는 코드라 고치지 않음, 0.48.1 때도 같음). 길이 단위가 m인 STEP은 공차를 낮추지 않는다.

확인하지 않은 것: 릴리스 노트에 있는 필렛·셸 거부 사례 가운데 이 케이스에 없는 형상. (Fusion 360에서 열기와 게시판 실행은 아래 절에서 확인했다.)

## Fusion 360에서 열기와 게시판 실행 (2026-12-30 추가)

결론: 둘 다 된다. 0.76.0이 낸 STEP은 Fusion 360에서 이름·몸체 수·형상이 그대로 열리고, 게시판이 띄운 기구 에이전트는 spec의 `mechanical.cad_tool: solidcraft`를 읽어 SolidCraft만으로 빌드·비교·측정·단면·승인 카드까지 냈다. 그 과정에서 Fusion 측정의 이름 문제 하나를 고쳤다.

### 0.76.0 STEP을 Fusion 360에서 열기

| 항목 | 결과 |
|---|---|
| 조립 STEP (C2 재빌드) | 컴포넌트 16개, 이름 같음, 몸체 수 같음(84개), 경계 상자 차 0 |
| 부피 차 (Fusion이 낸 STEP을 Fusion에서 읽은 값 대비) | 14개는 0, `CASE_TRAY` +0.010 mm³, `CASE_TOPCAP` −0.145 mm³(0.002 %), `PCB_MAIN` +0.005 mm³ |
| 부품별 STEP 16개를 Fusion으로 측정 | 몸체 84, 겹침 0, 틈 181개(쌍 45), 틈 거리 차 0, 최소 벽 1.0/1.0, 검사 ok 145·L2 16 — Fusion 기록과 같음 |

- 근거: `up76/fusion_open_sc076.json`(0.76.0 STEP)·`fusion_open_fusion.json`(Fusion STEP)·`fusion_open_sc076.png`(Fusion 화면)·`fusion_measure_sc076_summary.json`. 여는 스크립트 `up76/fusion_open_step.py`(새 에이전트 문서에 가져와 읽고 저장 없이 닫는다).
- `PRODUCT`의 id 칸이 비어도 Fusion은 이름을 둘째 칸에서 읽는다. PCB 하위 이름은 SolidCraft 쪽이 `U1_ESP32-…`처럼 남고, Fusion이 낸 STEP은 `(저장되지 않음) (N)`이다. 색도 넘어온다.
- **고친 것:** SolidCraft의 부품별 STEP은 문서 뿌리(`case`) 아래에 같은 이름의 컴포넌트가 한 겹 더 있다. `scripts/fusion/mech_measure.py`가 가져온 뿌리에 그 이름을 주면 Fusion이 `CASE_TRAY (1)`로 바꿔, 볼트 이름 검사(`BOLT_M…` 정규식)가 어긋난다. 같은 이름의 하위 한 겹을 먼저 `<이름>_1`로 바꾸게 했다. Fusion이 낸 STEP으로 다시 재도 이름은 그대로다.
- 확인하지 않은 것: Fusion 화면에서 사람이 파일 > 열기로 여는 경로(API의 STEP 가져오기로 확인했다), `.sc`·`.f3d` 히스토리.

### 게시판에서 기구 에이전트를 SolidCraft로 실행

시험용 사본 `projects/sc-bus-test`(주 체크아웃 `interview-test`의 spec·기구 확정 폴더·확정 케이스 작업 자료 복사, spec에 `cad_tool: solidcraft` 추가)에 `mech.detail` 요청 `R-20261230-0001`("도구를 바꿨으니 확정 C2 케이스를 형상 변경 없이 다시 빌드")을 올리고 `bus.py run --agents mech --once`로 돌렸다.

| 항목 | 결과 |
|---|---|
| 흐름 | open → running → `needs_approval`, 12분(08:52~09:04), 실행 1회 |
| 쓴 도구 | `cad.py build`(조립·분해·조립 순서 6장)·`compare`·`measure`·`section`, `mech_check.py`. Fusion 스크립트는 한 번도 부르지 않음 |
| 비교 | Fusion 기준 조립 STEP과 같음(16개). 내가 따로 다시 돌려도 종료 코드 0 |
| 검사 | L1 0, L2 16(모두 MECH-S07), 최소 벽 1.0/1.0 — Fusion 판정과 같음 |
| 결과물 | 결과 JSON(`up76/bus_run_result.json`), 번호 표시 단면 2장(`up76/bus_run_section_x-8p1.png`), 승인 질문 2개 |

- 에이전트는 확정 폴더를 건드리지 않았고, 05-Assembly의 조립 STEP이 이후 PCB가 바뀐 판이라 덮어쓰면 PCB가 되돌아간다는 점을 승인 질문으로 올렸다.
- **형상 스크립트 작성은 둘째 실행으로 확인했다.** 첫 실행에서 에이전트는 저장소의 `repro/case_sc.py`(재현 때 만든 것)를 찾아 그대로 복사했다. 그래서 재현본과 첫 시험 사본을 저장소 밖으로 잠시 옮기고 새 사본 `projects/sc-bus-test2`에서 같은 요청을 다시 돌렸다(09:19~09:34, 15분, 실행 1회). 에이전트는 Fusion 형상 스크립트·형상 목록·값을 읽고 415줄짜리 SolidCraft 스크립트를 직접 썼고(Write 2회, 재현본과 줄 유사도 0.22, 숨긴 폴더·저장소 밖 참조 0건), `cad.py build` 5회·`compare` 2회·`measure` 1회·`section` 5회를 썼다. Fusion 스크립트 호출은 0회다. 결과는 Fusion 기준 조립 STEP과 같음(16개, 내가 따로 돌려도 종료 코드 0), L1 0·L2 16, 최소 벽 1.0/1.0이다. 근거 `up76/bus_run2_case_sc.py`·`bus_run2_result.json`·`bus_run2_section_y0.png`.
- **한계 — 보관 파일을 에이전트가 못 푼다.** 확정 케이스의 형상 목록·값은 `_archive/…zip` 안에 있는데 기구 에이전트 권한에 압축 풀기가 없다. 이 시험에서는 미리 풀어 주었다. 실제 도구 전환 때는 요청자가 풀어 주거나 `backup.py`에 꺼내기 명령이 필요하다.
- 범위: 두 실행 모두 형상을 바꾸지 않는 도구 전환이다. 새 형상을 SolidCraft로 처음 설계하는 요청은 돌리지 않았다.
- 그 밖: 첫 실행 결과 JSON의 `created`가 실제(09:04)와 다른 09:25로 적혔다. Codex 교차 검증은 에이전트 권한에 없어 건너뛰었다. `mech.interface`·`mech.fit`·`mech.revise`는 게시판으로 돌리지 않았다.
