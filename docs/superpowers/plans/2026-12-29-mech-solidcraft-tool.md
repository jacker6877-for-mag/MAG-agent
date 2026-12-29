# 기구 도구 SolidCraft 추가 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 기구 에이전트가 프로젝트 spec의 `mechanical.cad_tool` 값에 따라 Fusion 360 또는 SolidCraft로 빌드·부품 STEP·측정·단면을 하고, 두 도구가 낸 STEP이 같은 형상인지 수치로 비교한다.

**Architecture:** 기구 에이전트는 `python scripts/cad.py <build|part|measure|section|compare> …` 하나만 부른다. `cad.py`가 인자 경로에서 프로젝트 spec을 찾아 도구를 정하고, 같은 인자로 `scripts/fusion/*.py`(지금 것, 고치지 않음) 또는 새 `scripts/solidcraft/*.py`를 실행해 종료 코드를 그대로 돌려준다. SolidCraft 실행기는 `solidcraft-cli run`을 화면 없이 부르고, 결과 파일 형식(`measure.json`, 단면 JSON·SVG, 부품 STEP)은 Fusion 실행기와 같게 낸다.

**Tech Stack:** Python 3.13 표준 라이브러리 + PyYAML(이미 사용), `solidcraft-cli` 0.48.1(`C:\Program Files\SolidCraft\`, PATH에 있음), unittest(`python -m unittest scripts.<모듈>` 형식으로 실행).

**Spec:** 설계 문서는 따로 없다. 근거는 `docs/handoff-archive/HANDOFF-2026-12-26.md`의 "2026-12-29 SolidCraft 형식 확인"과 사용자 결정 두 가지(2026-12-29): ① 히스토리는 중립 원본에서 각 도구가 다시 만든다 ② 도구 옵션은 프로젝트 spec 항목. 기구 설계 원문은 `docs/superpowers/specs/2026-12-04-mech-agent-design.md`.

## Global Constraints

- 기본 도구는 `fusion`이다. `mechanical.cad_tool`이 없는 기존 spec과 기존 `scripts/fusion/*.py` 직접 호출은 전과 똑같이 동작한다. spec 계약 버전(6)은 올리지 않는다.
- `scripts/fusion/` 아래 파일은 고치지 않는다.
- 종료 코드는 Fusion 실행기와 같다: 0 통과, 1 검사 불일치(부품 bbox), 2 도구·생성 실패(메시지는 stderr), 3 사용자 문서 열림(Fusion 전용, SolidCraft는 내지 않는다).
- 단위는 mm. SolidCraft 몸체·컴포넌트 이름은 Fusion 실행기와 같은 규칙(`CASE_*`, `PART_<mpn>`, `BOLT_*`).
- `solidcraft-cli`는 실패를 모두 종료 코드 1로 낸다. 실행기는 `--json-out` 결과의 `error`와 stderr로 판단하고, `--allow-errors`는 쓰지 않는다.
- 문서·주석·메시지는 한국어. 커밋은 `mech-core`에 올린다(다른 워크트리에 열려 있으면 작업 브랜치에서 커밋 뒤 `git merge --ff-only`). push는 하지 않는다.
- 새 파일을 지우지 않는다. 버릴 파일은 `_trash/`로 옮긴다.

## Review Focus

1. `mechanical.cad_tool`에 오타(`Fusion360`, `solid craft`)가 있을 때: 조용히 Fusion으로 가지 않고 계약 검사가 block으로 잡고 `cad.py`도 종료 코드 2로 멈춰야 한다. (Task 1)
2. `solidcraft-cli`가 설치되지 않은 PC에서 `cad_tool: solidcraft`: 추적 오류가 아니라 "solidcraft-cli 없음" 한 줄과 종료 코드 2. (Task 2)
3. 벽 두께는 광선 표본으로 재므로 표본 사이의 얇은 곳을 놓칠 수 있다: `measure.json`에 표본 수(`wall_samples`)를 남기고, 같은 STEP을 Fusion 실행기로 잰 값과 비교한 결과를 문서에 적는다. (Task 3, Task 7)
4. 면 위에서 출발한 광선은 SolidCraft가 단계 전체를 실패시킨다: 출발점을 0.001 mm 안쪽으로 옮기고, 그래도 실패한 광선 묶음은 건너뛰되 건너뛴 수를 결과에 남긴다. (Task 3)
5. 단면의 호·원을 점열로 바꿀 때 호의 방향을 잘못 잡으면 반대쪽 호가 그려진다: 호의 중간점이 몸체 경계 위에 있는지 한 번 검사하는 시험을 둔다. (Task 4)

---

### Task 1: spec 옵션 `mechanical.cad_tool`

**Files:**
- Modify: `scripts/check_spec_contract.py` (`check()` 끝, `check_functions` 호출 앞)
- Modify: `shared/contracts/spec.md` (2절 끝에 한 줄), `shared/contracts/spec.contract.yaml`은 고치지 않는다(필수 필드가 아니다)
- Modify: `.claude/skills/requirements-interview/checklist.yaml` (`mechanical` 항목 `manufacturing` 다음 줄)
- Test: `scripts/test_check_spec_contract.py`

**Interfaces:**
- Produces: `check_spec_contract.CAD_TOOLS = ("fusion", "solidcraft")`. spec 값은 `mechanical.cad_tool`, 문자열 또는 `{value: …}` 노드(`value_of`로 읽음), 없으면 `fusion`.

- [ ] **Step 1: 실패하는 시험 쓰기** — 기존 시험의 통과 spec을 복사해 세 경우를 더한다.

```python
def test_cad_tool_absent_ok(self):          # 키 없음 → block에 mechanical.cad_tool 없음
def test_cad_tool_solidcraft_ok(self):      # "solidcraft" → block에 없음
def test_cad_tool_unknown_blocks(self):     # "Fusion360" → block에 {"path": "mechanical.cad_tool", "owner": "requirements"}, why에 'fusion', 'solidcraft' 포함
```

- [ ] **Step 2: 실패 확인** — `python -m unittest scripts.test_check_spec_contract -v` → 세 번째만 FAIL.
- [ ] **Step 3: 구현** — `check()`에서 `get(spec, "mechanical.cad_tool")`가 있고 `value_of` 값이 `CAD_TOOLS`에 없으면 `r["block"]`에 추가한다.
- [ ] **Step 4: 문서** — `spec.md`에 "`mechanical.cad_tool`(선택): `fusion` 또는 `solidcraft`, 없으면 `fusion`. 다른 값은 block. 소비자 mech(`scripts/cad.py`)". 체크리스트에 `{id: cad_tool, required: false, q: "기구 설계 도구는?", options: [Fusion 360, SolidCraft], note: "spec에는 fusion / solidcraft로 적는다. 묻지 않았으면 키를 쓰지 않는다(기본 fusion)"}`.
- [ ] **Step 5: 통과 확인 후 커밋** — `python -m unittest scripts.test_check_spec_contract` 전부 통과. 커밋 메시지 "spec: mechanical.cad_tool 선택 항목(fusion|solidcraft)".

### Task 2: `scripts/cad.py` 도구 선택과 넘기기

**Files:**
- Create: `scripts/cad.py`, `scripts/solidcraft/__init__.py`(빈 파일), `scripts/solidcraft/sc.py`
- Test: `scripts/test_cad.py`

**Interfaces:**
- Consumes: `check_spec_contract.CAD_TOOLS`, `value_of`.
- Produces:
  - `cad.tool_for(args: list[str], override: str | None = None) -> str` — `override`가 있으면 그것, 없으면 `args` 가운데 절대 경로로 바꿨을 때 `…/projects/<이름>/…`에 드는 첫 인자의 `projects/<이름>/00-Spec/spec.yaml`에서 `mechanical.cad_tool`, 프로젝트를 못 찾거나 키가 없으면 `"fusion"`. 모르는 값이면 `ValueError`.
  - `cad.SCRIPTS = {"build": "run_fusion.py|build.py", "part": "make_part.py", "measure": "measure.py", "section": "section.py"}` — `scripts/<tool>/<파일>`. `build`만 파일 이름이 다르다(fusion `run_fusion.py`, solidcraft `build.py`).
  - 명령줄: `python scripts/cad.py <build|part|measure|section> [--tool fusion|solidcraft] <그 실행기의 인자 그대로>` → 같은 인터프리터로 실행기를 `subprocess.run`하고 종료 코드를 돌려준다. 첫 줄에 `도구: <tool>`을 stdout에 쓴다. `compare`는 Task 6.
  - `sc.run(commands: list[dict], inp: str | None = None, out: list[str] = (), save: str | None = None) -> list` — 명령 목록을 임시 JSON으로 쓰고 `solidcraft-cli run <json> [--in inp] [--out f]… [--save f] --results --json-out <tmp> --quiet`. 성공이면 단계별 결과 목록. 실패면 `sc.ScError(메시지)`(stderr와 결과의 `error.step`·`error.command`를 담는다).
  - `sc.snapshot(design: str, out_png: str, view: str | None = None, camera: dict | None = None) -> None`.
  - `sc.CLI` — `shutil.which("solidcraft-cli")`, 없으면 `C:/Program Files/SolidCraft/solidcraft-cli.exe`가 있는지 보고, 둘 다 없으면 `ScError("solidcraft-cli 없음")`.

- [ ] **Step 1: 실패하는 시험 쓰기**

```python
def test_default_fusion(self):            # tool_for(["a.step"]) == "fusion"
def test_reads_project_spec(self):        # tmp/projects/p/00-Spec/spec.yaml에 cad_tool: solidcraft → tool_for([tmp/projects/p/01-Case/_temp/T/steps.json]) == "solidcraft"
def test_override_wins(self):             # 위 프로젝트에서 override="fusion" → "fusion"
def test_unknown_value_raises(self):      # cad_tool: Fusion360 → ValueError, main()은 2를 돌려주고 stderr에 허용 값 두 개
def test_dispatch_passes_args_and_code(self):  # subprocess.run을 mock: main(["measure", "s.json", "o.json"]) → 실행 파일 인자 끝이 [".../scripts/fusion/measure.py", "s.json", "o.json"], 돌려준 코드 3이 그대로 나옴
def test_solidcraft_build_script(self):   # --tool solidcraft build … → ".../scripts/solidcraft/build.py"
def test_sc_run_error_has_step(self):     # sc.run에서 subprocess가 코드 1, json-out에 {"results": [], "error": {"step": 2, "command": "x.y", "error": "boom"}} → ScError 문자열에 "2", "x.y", "boom"
def test_cli_missing(self):               # which와 기본 경로 모두 없음 → ScError("solidcraft-cli 없음")
```

- [ ] **Step 2: 실패 확인** — `python -m unittest scripts.test_cad -v` → 모듈 없음으로 FAIL.
- [ ] **Step 3: 구현** — 위 인터페이스대로. `cad.py`의 `main(argv) -> int`는 `ValueError`·`ScError`를 stderr 한 줄과 코드 2로 바꾼다.
- [ ] **Step 4: 통과 확인** — `python -m unittest scripts.test_cad` 통과, 실제로 `python scripts/cad.py measure --tool fusion` 인자 없이 → Fusion 실행기의 사용법 출력이 그대로 나온다.
- [ ] **Step 5: 커밋** — "cad.py: spec의 기구 도구에 따라 Fusion·SolidCraft 실행기로 넘김".

### Task 3: SolidCraft 측정 실행기

**Files:**
- Create: `scripts/solidcraft/measure.py`
- Test: `scripts/solidcraft/test_measure.py`, 시험 입력 `scripts/solidcraft/testdata/`(Task 3이 `sc.run`으로 만드는 상자 STEP 2개: 40×30×10 판, 벽 2 mm 쉘 상자)

**Interfaces:**
- Consumes: `sc.run`.
- Produces: `python scripts/solidcraft/measure.py <steps.json> <out measure.json>` — `steps.json`은 Fusion 실행기와 같은 `[{"name", "step"}]`. 결과는 `scripts/mech_check.py`가 읽는 같은 형식에 표본 수만 더한다:

```json
{"bodies": [{"comp": "CASE_TOP", "name": "…"}],
 "overlaps": [{"a": "CASE_TOP", "b": "PCB_MAIN", "volume_mm3": 1.2345}],
 "gaps": [{"a": "…", "b": "…", "d": 0.2, "p1": [x, y, z], "p2": [x, y, z]}],
 "walls": [{"comp": "CASE_TOP", "min_mm": 0.8, "at": [x, y, z]}],
 "std_parts": ["BOLT_M2x12_ISO10642"],
 "wall_samples": {"CASE_TOP": {"rays": 512, "skipped": 0}}}
```

  - `--open`(열린 문서 측정)은 SolidCraft에 해당이 없다 → 사용법과 코드 2.
  - 명령 순서: STEP마다 `file.insert_step {path, name}` → `component.list`(몸체 이름 → 컴포넌트 이름 표) → `inspect.clearance {"clearance": 1.0}`. `overlaps[]`는 그대로 `overlaps`, `near[]`의 `distance_mm`·`from`·`to`가 `gaps`의 `d`·`p1`·`p2`. 겹치는 쌍은 `d: 0`으로 `gaps`에도 넣는다(Fusion 실행기와 같음). 같은 컴포넌트 안의 쌍은 뺀다. 1.0은 Fusion 실행기의 `NEAR_MM`.
  - 벽 두께(`CASE_`로 시작하는 컴포넌트만): `model.mesh {"body", "tolerance": 0.5}`의 삼각형 중심과 법선(세 꼭짓점 외적)으로 표본을 만들고, 중심에서 법선 반대 방향으로 0.001 mm 옮긴 점에서 `view.pick {"rays": […]}`(한 번에 최대 1024개)을 쏜다. 두께 = `depth` + 0.001. 맞은 몸체가 자기 자신인 것만 쓴다. 바깥 방향 확인: 중심에서 법선 쪽으로 0.001 옮긴 점을 `inspect.classify_points`로 한 번에 분류해 `inside`면 법선을 뒤집는다. 몸체마다 최솟값 하나와 1.0 미만인 표본 전부를 `walls`에 넣는다(Fusion 실행기와 같은 규칙). 광선 묶음이 실패하면 반으로 나눠 다시 쏘고, 하나짜리가 실패하면 `skipped`에 센다.

- [ ] **Step 1: 실패하는 시험 쓰기**

```python
def test_overlap_and_gap(self):     # 판 2개를 x로 38 옮겨 겹침 → overlaps 1건, volume_mm3 ≈ 2*30*10 (±1%), gaps에 d == 0
def test_gap_points(self):          # 판 2개를 z로 19 띄움(판 10 + 틈 9) → gaps 1건 d == 9.0 (±0.001), p1[2] == 10, p2[2] == 19
def test_far_pair_omitted(self):    # z로 50 띄움 → gaps 0건
def test_wall_shell(self):          # 쉘 상자를 name "CASE_T"로 → walls 최솟값 2.0 (±0.01), wall_samples["CASE_T"]["rays"] > 0
def test_wall_only_case(self):      # 같은 상자를 name "PART_X"로 → walls == []
def test_std_parts(self):           # name "BOLT_M2" → std_parts == ["BOLT_M2"]
def test_missing_step_exit2(self):  # 없는 STEP → main() == 2, stderr에 파일 이름
def test_open_flag_exit2(self):     # main("--open", out) == 2
def test_feeds_mech_check(self):    # 결과를 scripts/mech_check.py의 검사 함수에 넣어 예외 없이 돈다
```

  시험은 실제 `solidcraft-cli`를 부른다. `sc.CLI`를 못 찾으면 `unittest.skip("solidcraft-cli 없음")`.

- [ ] **Step 2: 실패 확인** — `python -m unittest scripts.solidcraft.test_measure -v`.
- [ ] **Step 3: 구현**.
- [ ] **Step 4: 통과 확인** — 위 시험 전부 통과.
- [ ] **Step 5: 커밋** — "solidcraft: 측정 실행기(겹침·간극·벽 두께)".

### Task 4: SolidCraft 단면 실행기

**Files:**
- Create: `scripts/solidcraft/section.py`
- Test: `scripts/solidcraft/test_section.py`

**Interfaces:**
- Consumes: `sc.run`, `scripts/fusion/section.py`의 그리기 함수(SVG를 만드는 부분, `import`로 재사용하고 복사하지 않는다. 그 모듈이 가져오기만으로 Fusion을 띄우지 않는지 먼저 확인하고, 띄우면 그리기 함수만 `scripts/section_svg.py`로 옮겨 두 실행기가 같이 쓰게 한다 — 이 경우에만 `scripts/fusion/section.py`의 import 줄을 고친다).
- Produces: `python scripts/solidcraft/section.py <조립 STEP> <out.svg> [--axis y|x] [--offset mm] [--note …]… [--mark …]…` — 인자와 산출물(`<out.svg>`, `<out>.json`)이 Fusion 실행기와 같다. `<out>.json` 형식: `{"<루트 아래 컴포넌트 이름>": {"comp": "…", "lines": [[[u, z], …], …]}}`, u는 `--axis y`면 x, `--axis x`면 y.
  - 명령 순서: `--in <STEP>`로 열고 `sketch.create {"plane": "XZ"|"YZ", "offset": "<mm>"}` → 솔리드 몸체마다 `sketch.intersect {"refs": [{"body": …}]}` → `sketch.inspect` → `sketch.finish`. 좌표는 `points[].world`에서 뽑는다(스케치 좌표는 축이 뒤집혀 있다).
  - `line`은 두 점, `arc`·`circle`은 0.002 mm 현 오차 이하로 나눈 점열. 호는 `start`→`end` 두 방향 가운데 중간점이 `inspect.classify_points`에서 `on`인 쪽을 고른다.
  - `LAND_`로 시작하는 컴포넌트는 뺀다. 평면이 지나지 않는 몸체는 `sketch.intersect`가 실패해도 건너뛴다(몸체마다 따로 `sc.run`하지 말고, 먼저 몸체 경계 상자로 평면이 지나는 것만 고른다).

- [ ] **Step 1: 실패하는 시험 쓰기**

```python
def test_plate_rectangle(self):   # 40×30×10 판, --axis y --offset 15 → 컴포넌트 1개, 점들의 u 범위 [0, 40], z 범위 [0, 10]
def test_axis_x(self):            # --axis x --offset 20 → u 범위 [0, 30]
def test_fillet_arc_side(self): # 세로 모서리 4개에 필렛 R3을 준 상자를 --axis y가 아닌 z 방향 모서리가 보이게 YZ 대신 XY로 자를 수 없으므로, 위 모서리(가로 방향)에 필렛 R3을 준 상자를 --axis y로 자른다 → 호 위 모든 점이 필렛 중심에서 3.0 (±0.01)
def test_plane_misses_body(self): # --offset 100 → json == {}, 종료 코드 0
def test_svg_written(self):       # out.svg 존재, "<svg" 포함, --note "A=설명" 문자열 포함
```

- [ ] **Step 2~4: 실패 확인 → 구현 → 통과 확인** — `python -m unittest scripts.solidcraft.test_section -v`.
- [ ] **Step 5: 커밋** — "solidcraft: 단면 실행기".

### Task 5: SolidCraft 부품 STEP·케이스 빌드 실행기

**Files:**
- Create: `scripts/solidcraft/make_part.py`, `scripts/solidcraft/build.py`, `scripts/solidcraft/case_lib.py`, `scripts/solidcraft/example_case.py`
- Test: `scripts/solidcraft/test_make_part.py`, `scripts/solidcraft/test_build.py`

**Interfaces:**
- Consumes: `sc.run`, `sc.snapshot`, `scripts/fusion/make_part.py`의 `model_path`·`expected_bbox`·`TOL`·`MODEL_TOL`(import로 재사용).
- Produces:
  - `python scripts/solidcraft/make_part.py <dims.yaml> <out.step>` — 종료 코드와 마지막 출력 줄이 Fusion 실행기와 같다. 원본 STEP이 있으면 `file.insert_step {path, name: "PART_<mpn>", matrix: [[1,0,0,dx],[0,1,0,dy],[0,0,1,0]]}`(`origin_shift`), 없으면 `component.create {name: "PART_<mpn>"}` 안에 dims `body`의 box·cylinder를 `solid.box`·`solid.cylinder`로 만든다. bbox는 `inspect.measure`의 몸체 `bbox` 합집합.
  - 랜드 패턴: SolidCraft는 스케치를 STEP에 쓰지 않는다. 스케치 `LAND_<mpn>`은 넣되 STEP에는 나가지 않으며, 같은 이름의 `<out>.sc`를 함께 저장한다. Fusion 실행기가 STEP에 넣는 두께 0 면(`LAND_<mpn>` 컴포넌트)은 만들지 않는다 — 랜드는 부품 DXF에 있다(`shared/contracts/pcb_part.md`에 이 차이를 한 줄 적는다).
  - `python scripts/solidcraft/build.py <script.py> <params.json> <concept> <build|explode|stepN> <out.png> [--history] [--views]` — `<script.py>`는 `def commands(P: dict, concept: str, mode: str) -> list[dict]`를 가진 Python 파일. `build.py`가 불러와 명령 목록을 받고 `sc.run(…, out=[<out>.step], save=<out>.sc)` 뒤 `sc.snapshot`으로 등각 PNG를 낸다. `--views`는 `<out 이름>_top|bottom|front|back|left|right|iso.png` 7장. `--history`는 받되 아무것도 바꾸지 않는다(SolidCraft는 늘 히스토리가 있고 `.sc`가 그 파일이다). 아래 등각은 `camera`의 `pitch` 음수.
  - `case_lib.feature_commands(features: list[dict], floor_z: float, body: str, wall: float = 1.0) -> list[dict]` — `shared/contracts/interface.md` "케이스 형상 항목"의 boss·pcb_rib·opening·pocket을 그 순서대로 명령 목록으로 바꾼다. 도구 몸체를 `solid.box`·`solid.cylinder`(`operation: new`)로 만들고 `solid.combine {target: body, tools: […], operation: cut|join}`. 치수와 적용 규칙은 `scripts/fusion/case_lib.py`의 `apply_features`와 같아야 한다(그 파일을 읽고 같은 값으로 옮긴다).
  - `example_case.py` — `commands()`의 본보기: 외형 상자 → 모서리 필렛 → 쉘 → `feature_commands`. `shared/mech/detail.md`가 가리킨다.

- [ ] **Step 1: 실패하는 시험 쓰기**

```python
# test_make_part.py — 입력은 scripts/fusion/test_make_part.py가 쓰는 dims 본보기를 그대로 쓴다
def test_from_dims_bbox(self):      # body만 있는 dims → 코드 0, STEP 존재, PRODUCT에 "PART_<mpn>"
def test_bbox_mismatch_exit1(self): # expected_bbox를 0.5 크게 mock → 코드 1
def test_origin_shift(self):        # step_source + origin_shift [5, 6] → STEP을 다시 열어 bbox 최소점이 원본보다 (5, 6, 0) 옮겨짐
def test_missing_dims_exit2(self):

# test_build.py
def test_example_builds(self):      # example_case.py + features 1개씩 든 params → 코드 0, .step·.sc·.png 생성, .step을 eval한 몸체 이름이 "CASE_TRAY"
def test_feature_volumes(self):     # 60×40×20 벽 2 쉘 상자에 boss 1개(od 6, hole 1.8) → 부피가 쉘 부피 + 보스 − 구멍 손계산과 ±1 mm³
def test_opening_cuts_wall(self):   # opening 1개 → 부피 감소 == rect 넓이 × 벽 두께 (±1 mm³)
def test_views(self):               # --views → 7장
def test_script_error_exit(self):   # commands()가 없는 명령을 내면 코드 1(run_fusion.py의 스크립트 오류와 같음), stderr에 단계 번호와 명령 이름
```

- [ ] **Step 2~4: 실패 확인 → 구현 → 통과 확인** — `python -m unittest scripts.solidcraft.test_make_part scripts.solidcraft.test_build -v`.
- [ ] **Step 5: 커밋** — "solidcraft: 부품 STEP·케이스 빌드 실행기, 케이스 형상 목록 변환".

### Task 6: 두 도구의 STEP 비교 (`cad.py compare`)

**Files:**
- Modify: `scripts/cad.py`
- Test: `scripts/test_cad.py`

**Interfaces:**
- Consumes: `sc.run`(`--in <step>`에 `component.list`, `inspect.measure`).
- Produces: `python scripts/cad.py compare <a.step> <b.step> [--tol 0.01] [--json out.json]` → 컴포넌트 이름으로 짝을 지어 몸체 수, 부피 합, 경계 상자를 비교한다. 출력 한 줄 요약과 `{"same": bool, "tol_mm": 0.01, "only_a": […], "only_b": […], "diff": [{"comp", "volume_a", "volume_b", "bbox_a", "bbox_b"}]}`. 종료 코드 0 같음, 1 다름, 2 실패. 부피 허용은 `tol × 겉넓이`, 경계 상자는 `tol`. 비교는 도구와 무관하게 SolidCraft 명령줄로 한다(화면 없이 수 초, Fusion을 띄우지 않는다).

- [ ] **Step 1: 실패하는 시험 쓰기**

```python
def test_same_file(self):        # compare(a, a) → 0, same True
def test_moved_body(self):       # 같은 판을 x로 0.5 옮긴 STEP → 1, diff에 그 컴포넌트
def test_missing_component(self):# b에 컴포넌트 하나 없음 → 1, only_a에 이름
def test_within_tol(self):       # 0.005 옮김, --tol 0.01 → 0
```

- [ ] **Step 2~4: 실패 확인 → 구현 → 통과 확인**. 끝으로 실제 파일로 한 번: 주 체크아웃의 `projects/interview-test/01-Case/02-STEP/C2_ASSEMBLY.step`을 자기 자신과 비교해 0이 나오는지(몸체 84개).
- [ ] **Step 5: 커밋** — "cad.py compare: 두 STEP의 컴포넌트별 부피·경계 상자 비교".

### Task 7: 기구 에이전트 연결과 실제 확인

**Files:**
- Modify: `.claude/agents/mech.md`(tools 줄, "Fusion 안전" 절, 공통 규칙의 `section.py` 명령), `shared/bus/agents.yaml`(mech `allowed_tools`), `shared/mech/interface.md`·`detail.md`·`fit.md`·`revise.md`·`concept.md`(명령 줄), `rules/soft-rules.md` MECH-S26의 명령, `shared/bus/topics.yaml`(`groups`), `README.md`·`CLAUDE.md`의 도구 줄, `docs/HANDOFF.md`
- Create: `docs/evaluations/2026-12-29_solidcraft-tool.md`

**Interfaces:**
- Consumes: Task 1~6 전부.

- [ ] **Step 1: 권한** — mech의 도구 목록 두 곳에 `Bash(python scripts/cad.py:*)`를 더한다. 기존 `scripts/fusion/*` 권한은 남긴다.
- [ ] **Step 2: 절차 문서** — 명령을 `python scripts/cad.py build|part|measure|section …`로 바꾼다. 도구에 따라 달라지는 것만 표로 적는다: 형상 스크립트(Fusion은 `case.py` + `case_lib`, SolidCraft는 `commands()` + `scripts/solidcraft/case_lib.py`, 본보기 `example_case.py`), 히스토리 파일(Fusion `--history`, SolidCraft는 늘 `.sc`), 종료 코드 3과 문서 보호(D23)는 Fusion일 때만.
- [ ] **Step 3: 도구 바꾸기 절차** — `shared/mech/detail.md`에 한 절: spec의 `cad_tool`을 바꾸면 같은 `interface.yaml`·형상 목록·`params.json`으로 새 도구의 형상 스크립트를 써서 빌드하고, `python scripts/cad.py compare <이전 STEP> <새 STEP>`이 0이어야 넘긴다. 사용자가 한쪽 도구에서 손으로 고친 히스토리 모델은 STEP으로만 넘어간다고 적는다.
- [ ] **Step 4: 동시 실행 묶음** — `topics.yaml`의 `groups: {…, fusion: [mech]}`는 그대로 둔다(mech는 어느 도구든 한 번에 하나).
- [ ] **Step 5: 실제 확인** — `interview-test` 사본으로 세 가지를 돌리고 결과를 `docs/evaluations/2026-12-29_solidcraft-tool.md`에 적는다(결론 맨 위, 표는 핵심 수치만).
  1. 같은 `steps.json`을 `cad.py measure --tool fusion`과 `--tool solidcraft`로 재어 `mech_check.py` 판정이 같은지, 겹침 부피·간극·벽 두께 최솟값 차이.
  2. 같은 조립 STEP의 단면 SVG 두 장을 나란히 붙인 그림.
  3. `example_case.py`로 만든 케이스와 같은 형상 목록을 Fusion `case_lib`로 만든 케이스의 `cad.py compare`.
- [ ] **Step 6: 전체 시험** — `python -m unittest discover -s scripts -p "test_*.py"`가 전과 같은 수 + 새 시험으로 통과.
- [ ] **Step 7: HANDOFF** — 5번의 17을 지우고 5-1에 한 줄, 남은 한계(벽 두께 표본, 랜드 면 없음, 형상 스크립트는 도구별)를 적는다. 커밋 "mech: 기구 도구 선택(cad.py) 연결, SolidCraft 실제 확인 기록".

## 이 계획에 넣지 않은 것

- 케이스 껍데기까지 도구와 무관하게 적는 공통 형상 기술. 지금은 형상 스크립트를 도구마다 쓴다.
- SolidCraft 히스토리 JSON을 Fusion 스크립트로 바꾸는 변환기, `.f3d` 읽기.
- `model_review.py`(사용자가 열어 둔 Fusion 모델 검토)와 콘셉트 시안(`example_concepts.py`)의 SolidCraft판.
- MAG-flow 코어 API 연결. `cad.py`가 나중에 세 번째 실행기로 넘길 자리다.
