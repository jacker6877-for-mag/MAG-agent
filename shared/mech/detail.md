# mech.detail — 케이스 상세 (설계 5.2, 단계 `mech_detail`)

입력: `interface.yaml`, spec, 콘셉트 스크립트(`00-Spec/01-Concept/`). 하나라도 없으면 `blocked`.

## 기구 도구별 차이
명령은 `python scripts/cad.py <build|part|measure|section> …` 하나다. 도구는 `--tool` → 인자 경로가 드는 프로젝트 spec의 `mechanical.cad_tool` → 없으면 `fusion` 순서로 정해진다(첫 출력 줄 `도구: …`). `<P>` 밖의 파일만 넘기면 spec을 못 찾으니 `--tool`을 붙인다. 다른 문서의 명령도 이 표를 따른다.

| 항목 | fusion | solidcraft |
|---|---|---|
| 형상 스크립트 | `_temp/<task_id>/case.py` + `case_lib`(아래 3번) | `def commands(P, concept, mode) -> list[dict]` + `scripts/solidcraft/case_lib.py`의 `feature_commands(features, floor_z, body, wall=1.0)`. 본보기 `scripts/solidcraft/example_case.py`(부품 STEP 배치·`explode`·`stepN` 포함), **명령 사실은 `shared/mech/solidcraft.md`를 먼저 읽는다** |
| 히스토리 파일 | 빌드에 `--history`를 붙일 때만 | 늘 `.sc`로 함께 저장 |
| 종료 코드 3·문서 보호(D23) | 사용자 문서가 열려 있으면 멈춤 | 없음(화면 없이 명령줄로 돈다) |
| 간섭·틈 | 서로 다른 `steps.json` 항목의 몸체 쌍. 두께 0 랜드 면(`LAND_`)과의 틈도 나온다(겹침 부피는 없음) | 같다. 단 `LAND_` 컴포넌트의 면은 뺀다. STEP이 적은 공차를 2.E-5 mm로 낮춰 읽으므로 0.01 mm보다 얕은 겹침도 간섭으로 나온다 |
| 부품 STEP | PCB 접촉면에 랜드 패턴 스케치 `LAND_<mpn>` | 랜드 면 없음(스케치는 STEP에 나가지 않는다) |
| STEP 몸체 100,000개 한도 | 없음 | 넘으면 실행기가 코드 2(SolidCraft는 나머지를 버린다). 부품 STEP의 `LAND_` 랜드 면을 지운다(`case_lib.drop_land`) |
| 시간 | 측정 10초(앱이 실행 중일 때 실측, 새로 띄우는 시간은 재지 않음) | 측정은 실제 조립(STEP 16개, 몸체 6558개)에 약 1분 30초(0.76.0, 0.48.1에서는 4분 37초)이고, 대부분이 케이스 벽 두께 광선이라 케이스 크기·개수만큼 늘어난다. **명령 시간 제한은 앞단 한도인 10분(600000 ms)으로 주고, 넘으면 `run_in_background`로 돌려 끝날 때까지 기다린다.** 최종 조립 STEP(컴포넌트 16개)에서 단면 6~9초, 비교 약 5초(0.76.0) |
| 단면 | — | 평면이 몸체 면과 겹치면 그 몸체는 ±0.005 mm 비켜 잘라 합친다(좌표는 요청한 offset 그대로 적힘). SolidCraft가 평면으로 보고하지 않는 면이 겹치면 감지하지 못할 수 있다(미확인). 평면이 접하거나 모서리에만 닿는 몸체는 넓이가 없어 그리지 않는다. 윤곽이 닫히지 않으면(끝점이 0.01 mm 안에서 짝이 안 맞으면) 코드 2 |
| 벽 두께 | 광선 표본. 면마다 매개변수 k×k 점(k = max(3, √(200/면 수)), 면 안의 점만, 면이 12개를 넘으면 3×3)에서 안쪽으로 쏜다. 큰 면은 점 간격이 넓어 표본 사이의 얇은 곳은 놓칠 수 있다 | 광선 표본. 몸체당 광선 상한 8192라 실제 케이스의 표본 간격(`wall_samples[<comp>].edge_mm`)이 4~5 mm였고, 그보다 좁은 얇은 곳은 큰 평면에서 놓칠 수 있다. 결과에 `measure.json`의 `wall_samples`(rays, skipped, edge_mm, mesh_tol)를 함께 적는다 |

1. 작업 폴더 `<P>/01-Case/_temp/<task_id>/`를 만들고 `python scripts/check_interface.py <interface.yaml> --root <P>`가 통과하는지 먼저 확인한다 (실패하면 `blocked`, 사유 보고).
2. **형상 계산**: `python scripts/case_features.py <interface.yaml> <_temp/<task_id>/features.json> --root <P>` [D18]. 보스는 PCB 조립 홀(Ø 볼트+3.4)을 지나 PCB 윗면까지 올라오고, 외경 = 홀 − 0.4. PCB는 보스 둘레 십자 리브(홀 반지름+1.5, 폭 1.0) 위에 얹힌다(MECH-S19). 구멍·체결은 MECH-S15·S16·S08·S09(M2 접시머리 하나).
3. **모델링**: 콘셉트 스크립트(`00-Spec/01-Concept/concepts.py`)를 `_temp/<task_id>/case.py`로 복사해 케이스 형상 함수를 쓴다(solidcraft는 `shared/mech/solidcraft.md`를 읽고 `example_case.py`를 복사해 `commands()`를 쓰고, 콘셉트 스크립트는 치수·분할의 참고로 읽는다. 아래의 D23·`__LIB`·돌출 규칙은 fusion 스크립트용이고, 특징 목록·접두사·콘셉트 유지·백업 규칙은 둘 다). 스크립트 규칙:
   - **Fusion 문서 규칙(D23)**: 에이전트가 쓰거나 복사한 모든 Fusion 스크립트는 문서를 `# __LIB:agent_doc__` + `new_agent_doc()`로만 만든다(`app.documents.add` 직접 호출 금지 — 소유 표시가 없으면 guard가 사용자 문서로 보고 이후 모든 실행을 막는다). 내보내기·스크린샷이 끝나면 `try/finally`에서 `doc.close(False)`(저장 안 함)로 닫는다. 뒤따르는 explode·views 단계가 같은 문서를 써야 하면 열어 두고 마지막 단계가 닫는다.
   - 맨 위에 `# __LIB:agent_doc__`(문서는 `new_agent_doc()`로 만든다)와 `# __LIB:case_lib__` 줄 — `run_fusion.py`가 이 줄을 `scripts/fusion/*.py` 내용으로 바꿔 넣는다.
   - 특징 목록은 `params.json`에 경로로 넘긴다: `params.json`에 `"features_json": "<features.json 절대경로>", "floor_z": <바닥 윗면 z mm>`를 쓰고, 스크립트는 `P = json.load(open(PARAMS)); features = json.load(open(P["features_json"]))`로 읽는다 (`PARAMS`는 `__PARAMS__`가 치환됨). `run_fusion.py` 수정은 필요 없다.
   - 케이스 본체는 컴포넌트(occurrence) 이름 `CASE_<이름>` 안에서 벽을 돌출로 만들고(Shell 금지) `apply_features(comp, features, floor_z, wall=1.0)`를 부른다(내부 순서 보스 → pcb_rib → 개구부 → 포켓). 루트 직속 바디는 측정되지 않는다.
   - 접두사: `CASE_`·`PCB_`·`PART_`·`MOVE_`·`BOLT_M<d>x<l>_<규격>`. PCB는 부품 STEP, 모델 없는 영역은 `max_height_*` 상자.
   - 콘셉트의 분할·체결은 유지하고 셸 두께·리브(MECH-S05)·보스(MECH-S03)·숨김 볼트(MECH-S06)만 상세화한다. 수정 전 기존 파일은 `01-Case/01-Backup/YYMMDD_Case.zip`으로 백업한다.
   - 실행: `python scripts/cad.py build <_temp/<task_id>/case.py> <params.json> <콘셉트이름> build <_temp/<task_id>/images/case.png> --views` → 같은 이름 `case.step`이 함께 나온다. (인자 5개 고정 + `--views`, `--history`는 쓰지 않는다.) 종료 코드 3(사용자 문서 열림)은 `blocked`.
4. **검사**: `steps.json`(`[{"name": "CASE_TOP", "step": "..."}, ...]`)을 만들어(**항목은 최상위 컴포넌트마다 STEP 하나.** 조립 STEP 하나를 한 항목으로 넣으면 이름이 하나로 묶여 컴포넌트 사이의 겹침이 두 도구 모두에서 빠지고 통과로 나온다. solidcraft는 `build`가 함께 낸 `images/case_parts/<컴포넌트>.step`을 넣는다)
   `python scripts/cad.py measure <steps.json> <_temp/<task_id>/measure.json>` → `python scripts/mech_check.py <measure.json> <_temp/<task_id>/check.json>`. exit 1(L1 있음)이면 형상을 고쳐 다시 한다. L2는 규칙 ID·사유를 `checks[]`에 남긴다. 종료 코드 3(사용자 문서 열림)은 `blocked`.
5. **이미지 (MECH-S14)**: 3번 빌드 명령 끝에 `--views`를 붙이면 `case.png`(등각)에 더해 `case_top|bottom|front|back|left|right|iso.png` 7장이 `_temp/<task_id>/images/`에 함께 나온다(같은 모델에서 카메라 방향만 바꿔 캡처, 추가 빌드 없음). 분해도가 필요하면 `explode` 모드(`<콘셉트> explode <png>`, 스크립트가 `explode`를 지원할 때)를 따로 실행한다. 7장을 직접 열어 깨짐·가림을 확인한다. Fusion이 멈추거나 닫을 수 없어 중단되면 `fusion_hang_<시각>.png`(Fusion 화면)가 같은 폴더에 저장되므로 `blocked` 보고에 그 경로를 적는다.
6. **승인 카드**: 확정 STEP을 작업 폴더에 먼저 두고 `status: needs_approval`. `approvals` 첫 질문(`id: case-approval`): 이미지(위 5번에서 만든 것) 경로, `check.json`의 L1·L2 요약(L2 규칙 ID와 사유), 선택지 `승인` / `수정 요청`. 수정 요청 내용은 같은 절차로 다시 실행한다. 사용자가 따로 정할 설계 결정이 있으면 질문을 더 붙인다(질문마다 `id`가 달라야 하고 카드에 모두 표시된다).
5-1. **조립도 (MECH-S24)**: 케이스·PCB(부품 STEP 포함)·볼트·범폰 등을 한 조립체로 놓고 기구↔PCB 조립이 가능한지 확인한다(볼트가 들어갈 길, PCB를 넣는 방향·순서에 걸리는 곳). 조립 순서 예시 그림(단계별 `explode` 캡처 또는 단계마다 부품을 더한 `case_step<N>.png`)을 `_temp/<task_id>/images/`에 만들어 승인 카드에 붙인다.
   - **조립 과정 검증 (MECH-S45)**: 부품마다 넣는 동선(비스듬 조립이면 회전 동선 전체)에 걸리는 곳, 고정 근거(나사·스냅·누름·압입), 움직이는 부품의 빠짐 방지, 커넥터 꽂고 뺄 때 힘을 받는 곳을 단면도로 확인해 `checks[]`에 `{name: MECH-S45, ...}`로 남긴다. 고정 근거가 없으면 fail. 옆면 커넥터 개구부는 MECH-S44 방식 1·2 중 하나(분할은 최후 수단).
   - **Codex 교차 검증**: 같은 STEP·단면도·조립 순서를 Codex에게 Claude 판단 없이 독립 검토시켜 대조하고, 다른 항목은 승인 카드에 둘 다 적는다. (자동 게시판 주제는 아직 없음 — 지금은 `codex exec`로 직접 실행)
7. **재개**(사용자 답이 `승인`): 최종 STEP을 `01-Case/05-Assembly/`(부품별 + 조립), 표준 부품(볼트 등) STEP을 `04-Components/`에 두고 `status: done`. `artifacts[]`에 `{type: case_step, path: 01-Case/05-Assembly/..., summary}`와 `check.json`.

## 기구 도구 바꾸기
1. spec의 `mechanical.cad_tool`을 바꾼다(spec 수정은 요구사항 쪽 일이며 사용자 결정).
2. 같은 `interface.yaml`·형상 목록(`features.json`)·`params.json`으로 새 도구의 형상 스크립트를 써서 빌드한다. 지난 STEP은 지우거나 덮어쓰지 않는다.
3. `python scripts/cad.py compare <이전 STEP> <새 STEP>`의 종료 코드가 0이어야 넘긴다. 보는 것은 몸체 수·부피·겉넓이·경계 상자·무게중심이라, 이 값이 모두 같은 다른 형상은 잡지 못한다(이미지·단면도 함께 확인). 비교는 조립 STEP끼리 한다(부품이 여럿인 컴포넌트의 `<out>_parts/` 파일은 도구마다 하위 이름이 달라 "다름").
- 옛 `params.json`의 절대 경로(`features_json`·`parts_dir` 등)가 깨져 있으면 사본에서 경로만 바꾼다.
- 사용자가 한쪽 도구에서 손으로 고친 히스토리 모델은 STEP으로만 넘어간다. Fusion(`.f3d`)과 SolidCraft(`.sc`)의 히스토리 파일은 서로 열리지 않는다.
