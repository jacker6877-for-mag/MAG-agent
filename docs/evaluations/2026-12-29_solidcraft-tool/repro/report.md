# 실제 케이스(interview-test C2) SolidCraft 재현 결과 — 2026-12-29

## 1. 결론
**재현됨.** Fusion으로 만든 컴포넌트 16개를 SolidCraft로 다시 만들었고, 조립 STEP 비교에서 16개 모두 "같음"(허용 0.01 mm), 검사 판정도 L1 0건·L2 16건으로 항목과 값이 같다. 빠뜨린 형상은 없다.

단, 절차대로만 하면 **조립 STEP을 다시 읽을 때 부품 12개가 빠진 채 종료 코드 0으로 끝나는 문제**가 있었다(4절 ①). 형상 스크립트에서 피했지만 도구와 문서는 고치지 않았다.

이 문서의 상대 경로는 이 폴더 기준이고, `ref/…`는 주 체크아웃의 같은 작업 폴더(읽기 전용)다.

## 2. 컴포넌트별 비교

| 컴포넌트 | 판정 | 몸체 수 F/S | Fusion 부피 mm³ | 부피 차 mm³ (%) | 겉넓이 차 mm² | 경계 상자 차 mm | 무게중심 차 mm |
|---|---|---|---|---|---|---|---|
| CASE_TRAY | 같음 | 1/1 | 13538.5200 | −0.001239 (−0.000009) | −0.0046 | < 1e-6 | 3.1e-6 |
| CASE_TOPCAP | 같음 | 1/1 | 7473.5554 | +0.000002 (0) | −0.0216 | < 1e-6 | < 1e-6 |
| MOVE_DIAL | 같음 | 1/1 | 4094.4072 | 0 | +0.0001 | < 1e-6 | < 1e-6 |
| MOVE_BUTTON | 같음 | 1/1 | 779.8941 | 0 | 0 | < 1e-6 | < 1e-6 |
| PART_LEDRING | 같음 | 1/1 | 1553.5337 | 0 | 0 | < 1e-6 | < 1e-6 |
| PART_SPEAKER | 같음 | 1/1 | 412.5000 | 0 | 0 | < 1e-6 | < 1e-6 |
| PART_MAGNET | 같음 | 2/2 | 201.0619 | 0 | 0 | < 1e-6 | < 1e-6 |
| PART_BATTERY | 같음 | 1/1 | 5400.0000 | 0 | 0 | < 1e-6 | < 1e-6 |
| PART_WIRE | 같음 | 2/2 | 11.6239 | 0 | 0 | < 1e-6 | < 1e-6 |
| PART_J4_PLUG | 같음 | 1/1 | 13.6000 | 0 | 0 | < 1e-6 | < 1e-6 |
| PART_ANT_RESERVE | 같음 | 1/1 | 361.2832 | 0 | 0 | < 1e-6 | < 1e-6 |
| PART_CABLE_RESERVE | 같음 | 1/1 | 1694.4180 | 0 | 0 | < 1e-6 | < 1e-6 |
| BOLT_M2x12_ISO10642 | 같음 | 3/3 | 103.3421 | 0 | 0 | < 1e-6 | < 1e-6 |
| PART_BUMPON | 같음 | 3/3 | 313.6755 | 0 | 0 | < 1e-6 | < 1e-6 |
| PCB_MAIN | 부품별 비교 "다름", 조립 비교 "같음" | 59/59 | 7111.8944 | 0 | −0.0001 | < 1e-6 | < 1e-6 |
| PCB_POGO | 부품별 비교 "다름", 조립 비교 "같음" | 5/5 | 233.6153 | 0 | 0 | < 1e-6 | < 1e-6 |

- 근거: `cad.py compare <ref/steps/이름.step> <model/case_parts/이름.step>` → `check/compare_<이름>.json`. 차이 값은 같은 `cad.py`의 `groups`·`merge`로 구했다 → `check/compare_table.json`. 표의 0은 1e-6 미만.
- 조립 비교: `cad.py compare ref/images/case.step model/case.step` → 종료 코드 0, "같음: 컴포넌트 16개" (`check/compare_ASSEMBLY.json`).
- **PCB 두 개의 "다름"은 형상 차이가 아니라 이름 차이다.** `case_parts`의 STEP에는 하위 컴포넌트 이름이 없어 `compare`가 부품을 짝짓지 못한다. 몸체 수·부피·경계 상자·무게중심의 합은 같다.
- **CASE_TRAY의 남은 차이**: SolidCraft 쪽에서 Fusion 쪽을 빼면 3.4e-5 mm³ 조각이 USB 구멍 바깥 모서리 R0.3 필렛 자리(x −33.85~−33.55, y 3.19~4.63, z 13.44~14.31)에만 남는다. 반대 방향 빼기는 SolidCraft가 실패해서 부피 차 0.0012 mm³ 전부가 필렛 때문인지는 확인하지 못했다.
- **CASE_TOPCAP의 겉넓이 차 0.022 mm²**: 원인 형상을 찾지 못했다. 허용값(약 3.8 mm²)보다 훨씬 작다.
- **MOVE_BUTTON, PART_LEDRING**: 양쪽 방향으로 빼도 남는 조각이 없다. 서로 다른 부품끼리 뺀 대조에서는 버튼 부피 779.894가 그대로 남아 이 검사가 동작함을 확인했다.
- 단면 비교: y = 0(USB)과 x = −8.1(리드선 홈)에서 두 조립 단면의 선 사이 거리가 최대 0.025 mm다(CASE_TOPCAP 돔 곡선). 직선 부분은 0이고, 곡선 구간의 차이는 점열로 바꾸는 오차로 추정한다. Fusion이 보관한 x = −8.1 단면 JSON과도 최대 0.022 mm다.

## 3. 측정 판정 대조

| 항목 | Fusion (보관) | SolidCraft |
|---|---|---|
| 통과 여부 | pass | pass |
| L1 | 0 | 0 |
| L2 (모두 MECH-S07) | 16 | 16 (대상·값 모두 같음) |
| 겹침 | 0 | 0 |
| 1 mm 미만 틈 | 41 | 41 (쌍·값 모두 같음, 소수 둘째 자리) |
| 최소 벽 두께 | 트레이 1.0, 탑캡 1.0 | 트레이 1.0, 탑캡 1.0 |
| 전체 항목 수 | 161 | 31 |

- 근거: `ref/model/check.json`·`measure.json`과 `check/check.json`·`measure.json`.
- 항목 수가 다른 이유: Fusion은 경계 상자가 1 mm 안이면 실제 틈이 커도 적고(`scripts/fusion/mech_measure.py` 92행), SolidCraft는 실제 틈이 1 mm 안인 것만 적는다(`scripts/solidcraft/measure.py` 208행). 빠진 것은 모두 1 mm 이상 떨어진 합격 항목이다.
- 최소 벽 두께의 값은 같지만 보고된 위치는 다르다(1.0인 곳이 여러 군데). 표본 간격은 트레이 5 mm, 탑캡 4 mm다.
- `steps.json`의 PCB 항목도 SolidCraft 결과(`case_parts/PCB_*.step`, 기존 부품 STEP을 배치한 것)를 썼다.

## 4. 다르게 만든 것
빼놓은 형상은 없다. 볼 수 있는 차이는 다음과 같다.

1. **랜드 면 삭제를 추가했다.** 첫 빌드에서는 부품 STEP의 두께 0 랜드 면 때문에 몸체가 11,919개가 됐다. SolidCraft는 STEP을 읽을 때 10,000개에서 멈추고 나머지를 버린다. 그래서 조립 STEP에서 `PART_*`·`MOVE_*`·`BOLT_*` 12개 컴포넌트가 사라졌고, `cad.py section`은 7개 대신 3개만 그리고도 종료 코드 0을 냈다. STEP 파일 자체에는 84개 솔리드가 다 있었다. Fusion 스크립트의 `strip_surfaces`처럼 부품을 넣은 직후 `component.delete`로 `LAND_<품번>`을 지워 해결했다(몸체 84개, 빌드 257초 → 80초).
2. **색**은 Fusion 재질 대신 비슷한 단색을 썼다.
3. **`params.json`**은 경로만 바꿨다. 원본이 비어 있는 옛 폴더 `00. Claude Agents`를 가리켜서 `00. MAG-agent`로 고쳤다.
4. **하위 컴포넌트 이름**은 `U1_ESP32-…`처럼 참조번호를 붙였다.

그림에서 보이는 차이(`check/compare_iso.png`, `check/compare_views.png`): 배경 격자, 화면 배율, 색감과 반사뿐이다. 그릴 구멍 배치, C자 링의 끊긴 곳, USB 구멍, 범폰과 포고핀 위치는 같아 보인다.

## 5. 절차 문서만으로 막힌 곳 (10곳)

| # | 문서에 없던 것 | 알아낸 방법과 결과 |
|---|---|---|
| 1 | STEP 읽기의 몸체 10,000개 한도와 랜드 면 삭제 | 단면의 부품 수가 달라 추적. `eval`의 timeline 경고 "more than 10000 bodies: the rest are left out". `component.delete`로 해결 |
| 2 | 회전이 든 `insert_step` 행렬(문서에 "미확인") | 직접 실행. 45° 등 임의 각도와 아랫면 뒤집기 모두 정상 |
| 3 | 직접 만든 컴포넌트를 `explode`·`stepN`에서 띄우는 법(문서는 `insert_step` 행렬만 설명하고 `occurrence.move`는 금지) | 빌드마다 새 문서라 컴포넌트당 한 번이면 쌓이지 않음. `occurrence.move`가 정상 동작 |
| 4 | 원뿔 | `commands solid.cone` |
| 5 | `solid.combine`의 `intersect` | `commands solid.combine` |
| 6 | X·Y축 원기둥 | `commands solid.cylinder`의 `axis` |
| 7 | 원형 모서리와 이어진 모서리의 필렛 지정 | `commands solid.fillet`. 원 위의 점 하나, `body` 지정, 접한 모서리는 자동으로 함께 처리 |
| 8 | 몸체 색 | `commands appearance.assign` |
| 9 | 부품이 여럿인 컴포넌트(PCB)는 `case_parts`끼리 비교하면 늘 "다름" | `cad.py` 코드를 읽고 확인. 조립 STEP끼리 비교해야 함 |
| 10 | 옛 `params.json`의 절대 경로가 깨져 있을 때 | 폴더를 확인하고 사본에서 경로만 교체 |

고치면 좋을 것(이번에는 고치지 않음):
- `section.py`·`cad.py compare`·`measure.py`가 "the rest are left out" 경고를 보면 실패로 끝내기. **가장 급하다.** 지금은 부품이 빠져도 정상으로 보인다.
- `build.py`나 `case_lib`에서 랜드 면을 지우고, 위 1~9번을 `shared/mech/solidcraft.md`에 넣기.

## 6. 걸린 시간

| 일 | 시간 |
|---|---|
| 전체 (문서 읽기부터 보고서 직전까지) | 약 28분 |
| 문서 읽기와 형상 스크립트 작성, 주요 5개 첫 빌드까지 | 약 6분 30초 |
| `build` 1회 (그림 8장 포함) | 80초 (랜드 면을 지우기 전 257초) |
| `explode` / `stepN` 1회 | 61초 / 38~60초 |
| 측정 1회 | 263초 |
| 단면 1장 | 10~31초 |

빌드·측정·단면은 서로 겹쳐 돌린 때가 있어 단독 실행보다 길 수 있다.

## 7. 확인하지 못한 것과 알아 둘 것
- 이미 완성된 Fusion 스크립트를 옮긴 것이다. SolidCraft로 처음부터 설계하는 능력을 시험한 것은 아니다.
- 비교의 SolidCraft 값과 Fusion STEP 값은 모두 SolidCraft로 쟀다. Fusion으로 SolidCraft STEP을 열어 보지는 않았다. 판정 대조의 Fusion 쪽만 Fusion이 잰 값이다.
- CASE_TOPCAP과 MOVE_DIAL은 서로 빼는 검사가 SolidCraft 불리언 실패로 되지 않았다. 부피·겉넓이·경계 상자·무게중심과 단면 두 곳으로만 확인했다.
- 보관 자료에 USB 구멍을 지나는 Fusion 단면은 없었다(x = −8.1 리드선 홈뿐). USB 단면(y = 0)은 Fusion 조립 STEP을 같은 도구로 잘라 비교했다.
- 3D 출력·실물 확인과 Codex 교차 검증은 하지 않았다.
- **저장 위치**: 주 체크아웃의 작업 폴더를 고치려던 Edit가 워크트리 보호 훅에 막혀, 최종 결과는 훅이 알려 준 워크트리 안의 같은 상대 경로(이 폴더, git 무시 대상)에 두었다. 주 체크아웃 쪽 `model/`·`check/`에는 막히기 전에 만든 **첫 빌드(랜드 면이 남은 옛 결과)**가 있으니 쓰지 않는다. 워크트리를 정리하면 이 폴더도 사라지므로 그 전에 옮겨야 한다.
