# 설계 지침 연결 (guide 1단계) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 근거 묶음에 이미 있는 배치·배선 지침을 부품 번호에 묶인 제약으로 바꿔, PCB 배치 전 계획 확인·배치 중 자체 검사·검증 판정에 연결한다.

**Architecture:** 지침에 `stage`·`check` 칸을 더하고(`ds_ref.py lint`가 검사), 회로 에이전트가 `blocks.yaml`의 `constraints`에 부품 번호로 묶는다. `pcb_place.py`가 계획이 제약을 다 다루는지 보고 `PL-GUIDE`로 재며, `pcb_verify.py check`가 지침 id마다 판정 항목을 요구한다. 새 에이전트·새 스크립트 파일은 이 단계에 없다(guide 에이전트와 독립 판독은 2단계 계획).

**Tech Stack:** Python 3 (`unittest`, `yaml`), KiCad 10 파이썬(`pcbnew`, `pcb_place.py`만), 게시판 설정 YAML, 에이전트 정의 Markdown.

**Spec:** `docs/superpowers/specs/2026-12-29-guide-agent-design.md` (6절 지침 형식, 7절 연결, 12절 만드는 순서 1단계 1~6번)

## Global Constraints

- 브랜치는 `guide-core` 하나. 다른 에이전트 브랜치에 커밋하지 않는다. push·PR·`master` 병합은 하지 않는다.
- 문서·주석·오류 문구는 한국어. 코드·경로·식별자는 원문.
- 파일은 지우지 않는다. `shared/ds/*/ref.yaml`의 기존 지침은 지우거나 `class`를 바꾸지 않고 칸만 더한다.
- 시험 실행: `python -m unittest scripts.test_<이름>` (저장소 루트). `pcbnew`가 필요한 시험은 KiCad 파이썬이 없으면 건너뛴다(기존 방식).
- 실제 프로젝트(`projects/`)의 KiCad 파일·`<K>/agent/*.yaml`은 고치지 않는다. Task 7은 `_temp` 복사본으로만 잰다.
- "가깝게"는 **부품 패드와 대상 핀 패드의 중심 사이 최소 거리**다(`pcb_place.py` `PL-NEAR`와 같은 계산).
- 제약의 `max_mm`: 문서에 숫자가 있으면 그 값, 없으면 `shared/pcb`의 기존 한계 `near_max`(2.0). `PCB-G` 기준값은 Task 8의 조사·승인 뒤에만 바꾼다. 출처 없는 숫자를 새로 넣지 않는다.
- 공유 라이브러리 틀(설계 문서 5.6): `shared/ds/`·`shared/guide/`에는 PDF·그림·3D 모델, 프로젝트 이름·경로, 사용자 보드 실측값을 넣지 않는다. 인용은 한 항목 80자 이내(기존 `QUOTE_MAX`). 새 코드는 두 폴더의 위치를 기존 상수 한 곳에서 읽는다.
- 지침 키는 `"<mpn>/<지침 id>"` 한 가지 표기만 쓴다.
- `stage` 값: `sch | mech | place | route`. `check.kind` 값: `near | same_side | order | width | plane | via | keepout | area | figure | manual`.
- 단일 창구(설계 문서 5.7)의 조회 명령 `ds_ref.py find`는 2단계 계획에 넣는다. 1단계의 지시문(Task 6)은 묶음·제약 경로를 직접 적는다.
- 줄이는 것(명시): 1단계에서 도구가 재는 종류는 `near`·`same_side`뿐이다. 나머지 종류는 `manual`과 같이 에이전트가 캡처로 답한다. 배선 제약 측정 도구, `class: layout` 분류, `ds_guide.py` 새 파일은 만들지 않는다.

## Review Focus

1. 같은 품번이 보드에 여러 개(U201·U202) — 부품마다 제약이 있어야 하고, 하나만 묶으면 빠진 것으로 나와야 한다. (Task 2)
2. 제약이 보드에 없는 부품 번호·핀을 가리킴 — 조용히 건너뛰지 않고 `PL-GUIDE` 실패("부품 없음"/"핀 없음")로 나와야 한다. (Task 4)
3. 묶은 뒤 지침이 바뀜 — 제약의 `hash`가 묶음과 다르면 "낡은 제약"으로 나와야 한다. (Task 2)
4. 보드의 품번에 근거 묶음이 없음 — 실패가 아니라 "묶음 없음" 목록으로 알리고 계속한다. (Task 2)
5. 기구 고정 부품이라 제약을 못 지킴 — `PCB-LAYOUT-GUIDE` 사유가 `사용자 수락`으로 시작할 때만 통과한다. (Task 4, Task 5)

---

### Task 1: 지침의 `stage`·`check` 칸과 lint

**Files:**
- Modify: `scripts/ds_ref.py` (`lint`의 guidelines 반복문, 209행 근처)
- Modify: `shared/ds/README.md` (`ref.yaml` 형식 설명에 두 칸 추가)
- Test: `scripts/test_ds_ref.py`

**Interfaces:**
- Produces: 상수 `ds_ref.STAGES = ("sch", "mech", "place", "route")`, `ds_ref.CHECK_KINDS = ("near", "same_side", "order", "width", "plane", "via", "keepout", "area", "figure", "manual")`. 지침 칸 `stage: [..]`(선택), `check: {kind, part_role?: [..], pin?: [..], max?: 수, unit?: mm, why?: 글}`(선택).

- [ ] **Step 1: 실패하는 시험을 쓴다** — `test_ds_ref.py`의 기존 묶음 만들기 도우미로 지침 한 줄씩 바꿔 `ds_ref.lint(d)`의 문제 목록을 본다.

```python
def test_stage_check_fields(self):
    ok = {"stage": ["place"], "check": {"kind": "near", "part_role": ["CIN"], "pin": ["IN"]}}
    self.assertEqual(self.lint_with(ok), [])
    self.assertIn("stage가 목록 밖", " ".join(self.lint_with({"stage": ["layout"]})))
    self.assertIn("stage가 목록이 아님", " ".join(self.lint_with({"stage": "place"})))
    self.assertIn("check.kind가 목록 밖", " ".join(self.lint_with({"stage": ["place"], "check": {"kind": "close"}})))
    self.assertIn("check 없음", " ".join(self.lint_with({"stage": ["place"]})))          # place·route·mech는 check 필수
    self.assertEqual(self.lint_with({"stage": ["sch"]}), [])                              # sch만이면 check 없어도 됨
    self.assertIn("why 없음", " ".join(self.lint_with({"stage": ["route"], "check": {"kind": "manual"}})))
    self.assertIn("pin 없음", " ".join(self.lint_with({"stage": ["place"], "check": {"kind": "near", "part_role": ["CIN"]}})))
```

`lint_with(extra: dict) -> list[str]`: 통과하는 묶음의 첫 지침에 `extra`를 합쳐 임시 폴더에 쓰고 `lint` 결과에서 그 지침의 문제만 돌려주는 시험 도우미(같은 파일에 추가).

- [ ] **Step 2: 실패 확인** — `python -m unittest scripts.test_ds_ref -k stage_check` → FAIL.
- [ ] **Step 3: `lint`에 검사 추가** — 문제 문구는 `ref: <지침 id>.stage가 목록 밖: …` 형식(기존 `class` 검사와 같은 꼴). 규칙: `stage`는 `STAGES`의 부분집합인 목록, `stage`에 `place|route|mech`가 있으면 `check` 필수, `check.kind`는 `CHECK_KINDS`, `near`·`same_side`는 `part_role`과 `pin` 필수, `manual`은 `why` 필수, `max`가 있으면 숫자.
- [ ] **Step 3b: 라이브러리 규칙 검사** — 같은 `lint`에 세 가지를 더하고 시험 하나씩: (인용 길이는 기존 80자 제한이 있어 더하지 않는다) 묶음 폴더에 `.pdf`·`.png`·`.jpg`·`.step`·`.stp`·`.wrl` 파일이 있으면 `라이브러리에 둘 수 없는 파일`, `--library`를 줬을 때만 `ref.yaml` 글 값의 `projects/`를 `프로젝트 경로가 들어 있음`으로 낸다(부품 에이전트가 쓰는 `--strict`와 따로).
- [ ] **Step 4: 통과 확인** — `python -m unittest scripts.test_ds_ref` → 전부 OK(기존 30개 포함).
- [ ] **Step 5: README 형식 설명 추가 후 커밋** — `git commit -m "ds_ref: 지침에 stage·check 칸과 lint"`.

### Task 2: 빠진 제약·낡은 제약 찾기

**Files:**
- Modify: `scripts/ds_ref.py` (함수 2개 + `main`에 하위 명령 `constraints`)
- Test: `scripts/test_ds_ref.py`

**Interfaces:**
- Consumes: Task 1의 칸.
- Produces:
  - `gl_hash(g: dict) -> str` — 지침의 `text`·`source.quote`·`check`를 `json.dumps(sort_keys=True)`한 것의 sha1 앞 8자.
  - `constraint_problems(blocks: list[dict], fp: list[dict], ds_root: Path, stages=("place", "route")) -> dict` — `{"missing": [str], "stale": [str], "unknown": [str], "no_bundle": [mpn]}`. `fp`는 `sch_verdict.check_calc`가 받는 것과 같은 `[{ref, mpn, …}]`.
  - CLI: `python scripts/ds_ref.py constraints --blocks <blocks.yaml> --fp <footprints.json> [--ds <shared/ds>] [--stage place,route] [--json]`. `missing`·`stale`·`unknown`이 하나라도 있으면 종료 1.
- 규칙: 보드의 부품(`fp`의 `ref`)마다, 그 품번 묶음의 지침 가운데 `stage`가 `stages`와 겹치는 것은 어느 블록의 `constraints`에 `{guideline: "<mpn>/<id>", for: <ref>}`로 있거나 `constraints_skip: [{guideline, for, why}]`(why 필수)에 있어야 한다. 없으면 `missing`에 `"<ref> <mpn>/<id>"`. 제약의 `hash`가 `gl_hash`와 다르면 `stale`. 제약의 `guideline`이 묶음에 없으면 `unknown`. 묶음(`ref.yaml`)이 없는 품번은 `no_bundle`.

- [ ] **Step 1: 실패하는 시험**

```python
def test_constraint_problems(self):
    ds = self.bundle("X1", [{"id": "cap_close", "stage": ["place"], "check": {"kind": "near", "part_role": ["CIN"], "pin": ["IN"]}},
                            {"id": "vin", "stage": ["sch"]}])
    h = ds_ref.gl_hash(self.guideline(ds, "X1", "cap_close"))
    fp = [{"ref": "U1", "mpn": "X1"}, {"ref": "U2", "mpn": "X1"}, {"ref": "U3", "mpn": "NOBUNDLE"}]
    c = lambda ref, **k: {"guideline": "X1/cap_close", "for": ref, "kind": "near", "part": "C1", "near": f"{ref}.1", "max_mm": 2.0, "hash": h, **k}
    r = ds_ref.constraint_problems([{"id": "b", "constraints": [c("U1")]}], fp, ds)
    self.assertEqual(r["missing"], ["U2 X1/cap_close"])            # 같은 품번 둘 중 하나만 묶음
    self.assertEqual(r["no_bundle"], ["NOBUNDLE"])
    r = ds_ref.constraint_problems([{"id": "b", "constraints": [c("U1"), c("U2", hash="00000000")]}], fp, ds)
    self.assertEqual((r["missing"], r["stale"]), ([], ["U2 X1/cap_close"]))
    r = ds_ref.constraint_problems([{"id": "b", "constraints": [c("U1")], "constraints_skip": [{"guideline": "X1/cap_close", "for": "U2", "why": ""}]}], fp, ds)
    self.assertEqual(r["missing"], ["U2 X1/cap_close"])            # 빈 사유는 건너뛰기로 치지 않음
    r = ds_ref.constraint_problems([{"id": "b", "constraints": [c("U1"), c("U2"), {**c("U1"), "guideline": "X1/none"}]}], fp, ds)
    self.assertEqual(r["unknown"], ["U1 X1/none"])
```

- [ ] **Step 2: 실패 확인** — `python -m unittest scripts.test_ds_ref -k constraint_problems` → FAIL.
- [ ] **Step 3: 구현** — 묶음 읽기는 같은 파일의 `_load`·`_dicts`를 쓴다.
- [ ] **Step 4: 통과 확인** — `python -m unittest scripts.test_ds_ref`.
- [ ] **Step 5: 커밋** — `git commit -m "ds_ref: 빠진 제약·낡은 제약 찾기(constraints)"`.

### Task 3: 기존 묶음 16개에 `stage`·`check` 붙이기

코드가 아니라 자료 작업이다. 묶음마다 한 번씩 한다.

**Files:**
- Modify: `shared/ds/<mpn>/ref.yaml` 16개 (지침에 칸 추가만)
- Create: `docs/evaluations/2026-12-29_guideline-stage-tagging.md` (Codex 대조 표)

**Interfaces:**
- Consumes: Task 1의 lint.
- Produces: 배치·배선·면적을 말하는 모든 지침에 `stage`·`check`. 회로 값만 말하는 지침은 건드리지 않는다.

- [ ] **Step 1: 묶음마다 분류** — 지침의 `text`와 `source.quote`를 읽고 **내용으로** 고른다(id 이름으로 고르지 않는다. 예: `TPD4E05U06DQAR`의 `place_near_connector`는 `class: protection`이지만 배치 지침이다). 부품 위치 → `place`, 배선·접지면·비아 → `route`, 금지 영역·면적 → `mech`와 `place`. `check.kind`는 Global Constraints의 목록에서, 재는 대상은 `part_role`(전형 회로 `parts`의 `name`)과 `pin`. 숫자가 인용문에 있으면 `max`·`unit`. 도구로 못 재는 것은 `kind: manual` + `why`.
- [ ] **Step 2: lint** — 묶음마다 `python scripts/ds_ref.py lint shared/ds/<mpn>` → 종료 0. (PDF 없이 형식만. `--pdf`·`--strict`는 PDF가 있는 주 체크아웃에서 돌릴 수 있을 때만.)
- [ ] **Step 3: Codex 독립 분류** — 묶음마다 `codex exec --skip-git-repo-check -s read-only --ephemeral -o <임시>/<mpn>.md -`에 "이 `ref.yaml`의 지침 id마다 배치·배선·면적 지침인지와 stage·check.kind를 판정하라, 다른 파일은 보지 말라"를 주되 **내가 붙인 칸을 뺀 사본**을 읽힌다. 결과와 내 분류가 다른 id를 표로 만든다.
- [ ] **Step 4: 불일치 판정** — 다른 id마다 인용문을 다시 읽어 정하고, 표(`지침 | 내 분류 | Codex | 결정 | 근거`)를 `docs/evaluations/2026-12-29_guideline-stage-tagging.md`에 쓴다. 결론(묶음별 붙인 지침 수, 불일치 수)을 맨 위에.
- [ ] **Step 5: 회로 쪽이 깨지지 않았는지 확인 후 커밋** — `python -m unittest scripts.test_ds_ref scripts.test_sch_verdict` → OK. `git commit -m "근거 묶음 16개: 배치·배선 지침에 stage·check"`.

### Task 4: 배치 도구 — 계획 확인과 `PL-GUIDE`

**Files:**
- Modify: `scripts/pcb_place.py` (`run_check` 550행, `cmd_apply` 419행, `main`의 `apply` 인자)
- Test: `scripts/test_pcb_place.py`

**Interfaces:**
- Consumes: `blocks.yaml` 블록의 `constraints: [{guideline, for, kind: near|same_side|…, part, near: "<ref>.<핀>", max_mm, side?: same, hash}]`.
- Produces:
  - `run_check`가 `kind`가 `near`·`same_side`인 제약마다 항목 `{id: "PL-GUIDE", level: "L2", target: "<guideline> <part>→<near>", value, limit}`를 낸다. `near`: 기존 `place_near`와 같은 거리 계산, 한계는 제약의 `max_mm`. `side: same`이거나 `kind: same_side`면 두 부품의 `top`이 같아야 한다(다르면 value `"다른 면"`). 부품이 없으면 value `"부품 없음"`, 핀이 없으면 `"핀 없음"`, 둘 다 실패.
  - 사유로 통과: `deviations`에 `{id: "PCB-LAYOUT-GUIDE", target: <항목 target>, reason}`이고 `reason`이 `"사용자 수락"`으로 시작할 때만. 다른 사유는 통과시키지 않는다(기존 `add`의 L2 사유 처리보다 엄격).
  - `plan_gaps(plan: dict, blocks: list[dict]) -> list[str]` — 블록의 제약 `guideline` 가운데, 그 제약의 `part`가 속한 덩어리(`groups[].anchor`·`parts`)의 `guides: [..]`에 없는 것. 낱개 `parts`에 놓인 부품은 `plan["guides"]`(최상위 목록)에서 찾는다.
  - `apply <placement.yaml> <pcb> [--blocks <blocks.yaml>]` — `--blocks`가 있고 `plan_gaps`가 비지 않으면 보드를 쓰지 않고 목록을 stderr에 내고 종료 3.

- [ ] **Step 1: 실패하는 시험 (`pcbnew` 없이 도는 순수 함수 시험)** — `test_pcb_place.py`에 `pcb_place`를 직접 import하는 시험 클래스를 더한다. `pcbnew` import가 실패하면 `skipTest`. `parts`는 `run_check`가 받는 꼴(`{ref: {xy, pads: [(이름, x, y, …)], top, locked, hole, rot, value, no_courtyard, …}}`)로 `snapshot`의 반환을 보고 최소 칸만 채운다.

```python
def test_pl_guide(self):
    blocks = [{"id": "chg", "refs": ["U1", "C1"], "constraints": [
        {"guideline": "X1/cap_close", "for": "U1", "kind": "near", "part": "C1", "near": "U1.1", "max_mm": 2.0, "side": "same"}]}]
    items = self.check(blocks, c1_xy=(3.0, 0.0))["PL-GUIDE"]            # U1.1은 (0,0), C1 패드 중심 3.0
    self.assertEqual((items[0]["pass"], items[0]["value"], items[0]["limit"]), (False, 3.0, 2.0))
    self.assertEqual(self.check(blocks, c1_xy=(1.5, 0.0)).get("PL-GUIDE", []), [])   # 통과는 항목 없음(개수만)
    self.assertEqual(self.check(blocks, c1_xy=(1.5, 0.0), c1_top=False)["PL-GUIDE"][0]["value"], "다른 면")
    b2 = [{**blocks[0], "constraints": [{**blocks[0]["constraints"][0], "part": "C9"}]}]
    self.assertEqual(self.check(b2)["PL-GUIDE"][0]["value"], "부품 없음")
    t = "X1/cap_close C1→U1.1"
    dev = lambda reason: [{"id": "PCB-LAYOUT-GUIDE", "target": t, "reason": reason}]
    self.assertFalse(self.check(blocks, c1_xy=(3.0, 0.0), deviations=dev("기구 고정이라 불가"))["PL-GUIDE"][0]["pass"])
    self.assertTrue(self.check(blocks, c1_xy=(3.0, 0.0), deviations=dev("사용자 수락 2026-12-30: 커넥터 고정"))["PL-GUIDE"][0]["pass"])

def test_plan_gaps(self):
    blocks = [{"id": "chg", "constraints": [{"guideline": "X1/cap_close", "part": "C1", "near": "U1.1"}]}]
    plan = {"groups": [{"name": "chg", "anchor": "U1", "parts": {"C1": {"dx": 1, "dy": 0}}}]}
    self.assertEqual(pcb_place.plan_gaps(plan, blocks), ["X1/cap_close (C1)"])
    plan["groups"][0]["guides"] = ["X1/cap_close"]
    self.assertEqual(pcb_place.plan_gaps(plan, blocks), [])
```

`self.check(blocks, c1_xy=(1.5, 0.0), c1_top=True, deviations=())`: U1(패드 "1"이 (0,0))과 C1을 넣어 `run_check`를 부르고 `{id: [items]}`로 묶어 주는 도우미.

- [ ] **Step 2: 실패 확인** — `& "C:\Program Files\KiCad\10.0\bin\python.exe" -m unittest scripts.test_pcb_place -k "pl_guide or plan_gaps"` → FAIL.
- [ ] **Step 3: 구현** — `run_check`의 `place_near` 반복문 뒤에 제약 반복문을 둔다. 거리 계산식은 그 반복문의 것을 그대로 쓴다.
- [ ] **Step 4: `apply --blocks` 통합 시험** — 기존 `test_apply_check`의 흐름(subprocess)에 "제약이 있는 `blocks.yaml` + `guides` 없는 계획 → 종료 3, 보드 파일 수정 시각 그대로"를 더한다.
- [ ] **Step 5: 통과 확인** — KiCad 파이썬으로 `scripts.test_pcb_place` 전체 OK.
- [ ] **Step 6: 커밋** — `git commit -m "pcb_place: 지침 제약 계획 확인(apply --blocks)과 PL-GUIDE"`.

### Task 5: 검증 — 지침 id마다 판정 항목

**Files:**
- Modify: `scripts/pcb_verify.py` (`verdict_problems` 501행, `check` 하위 명령 인자)
- Modify: `shared/contracts/pcb.md` (판정 항목에 `guideline` 칸, 검사 규칙 한 줄)
- Test: `scripts/test_pcb_verify.py`

**Interfaces:**
- Consumes: `blocks.yaml`의 `constraints`·`constraints_skip`.
- Produces: `verdict_problems(v, base, project_dir, blocks=None) -> list[str]`. `blocks`를 주면 제약마다 판정 항목 가운데 `guideline == "<mpn>/<id>"`이고 `target`에 제약의 `for` 부품 번호가 든 것이 하나 이상 있어야 한다. 없으면 `"지침 판정 없음: <for> <guideline>"`. 그 항목이 `result: pass`인데 `waived`가 있으면 `waived`는 `"사용자 수락"`으로 시작해야 한다. CLI: `check <판정 파일> --base <P> --project-dir <K> [--blocks <blocks.yaml>]`.
- **`near`·`same_side`인데 다른 요구가 함께 있는 제약**(제약에 `why`가 있음. 예: "가깝게, 그리고 RTN까지 가장 짧은 배선으로")은 거리만으로 닫지 않는다. 그 제약의 판정 항목이 `result: pass`면 `files`(캡처)가 하나 이상 있어야 하고, 없으면 `"지침 판정에 캡처 없음: <for> <guideline>"`. `kind`가 `near`·`same_side`가 아닌 제약도 같다(도구가 재지 못하므로 캡처가 근거다).

- [ ] **Step 1: 실패하는 시험** — 기존 통과 판정 fixture에 제약 하나짜리 `blocks`를 주어:

```python
def test_guideline_items(self):
    blocks = [{"id": "chg", "constraints": [{"guideline": "X1/cap_close", "for": "U1", "kind": "near", "part": "C1", "near": "U1.1", "max_mm": 2.0}]}]
    v = self.good_verdict()
    self.assertIn("지침 판정 없음: U1 X1/cap_close", pcb_verify.verdict_problems(v, self.base, None, blocks))
    item = self.item(kind="critical", guideline="X1/cap_close", target="U1 C1→U1.1 거리")
    self.assertEqual(pcb_verify.verdict_problems(self.with_item(v, item), self.base, None, blocks), self.baseline_problems)
    bad = self.with_item(v, {**item, "waived": "배치 공간 부족"})
    self.assertTrue(any("사용자 수락" in p for p in pcb_verify.verdict_problems(bad, self.base, None, blocks)))
    self.assertEqual(pcb_verify.verdict_problems(v, self.base, None), self.baseline_problems)   # blocks 없으면 지금과 같음
```

- [ ] **Step 2: 실패 확인** — `python -m unittest scripts.test_pcb_verify -k guideline_items` → FAIL.
- [ ] **Step 3: 구현 + 계약 문서 한 줄.**
- [ ] **Step 4: 통과 확인** — `python -m unittest scripts.test_pcb_verify`.
- [ ] **Step 5: 커밋** — `git commit -m "pcb_verify: 지침 id별 판정 항목 검사(check --blocks)"`.

### Task 6: 제약 묶기 주제·단계와 에이전트 지시문

**Files:**
- Modify: `shared/contracts/sch.md` (2절 `blocks.yaml`에 `constraints`·`constraints_skip` 칸)
- Modify: `shared/bus/topics.yaml` (`sch.constraints: {owner: sch, needs: [netlist]}`), `shared/bus/stages.yaml` (`sch.constraints` 단계 목록: read, bind, check), `shared/bus/pipeline.yaml` (`constraints: {owner: sch, needs: [netlist], gives: [constraints]}`, `pcb`의 `needs`에 `constraints`), `scripts/bus_main.py` (`STAGE_TOPICS["constraints"] = ["sch.constraints"]`), `shared/bus/agents.yaml` (`pcb`·`pcb-verify`·`sch-verify`의 `allowed_tools`에 `"Bash(python scripts/ds_ref.py constraints:*)"`; `sch`는 이미 `ds_ref.py`가 있는지 확인하고 없으면 같은 줄 추가)
- Modify: `.claude/agents/sch.md` (절 "`sch.constraints` — 지침 묶기"), `.claude/agents/sch-verify.md` (확인 한 줄), `.claude/agents/pcb.md` (4·5단계와 배선), `.claude/agents/pcb-verify.md` (새 단계와 `check --blocks`), `shared/bus/bus.md` (주제·단계 설명)
- Test: `scripts/test_bus_main.py`, `scripts/test_bus.py`

**Interfaces:**
- Consumes: Task 2의 CLI, Task 4의 `apply --blocks`·`PL-GUIDE`, Task 5의 `check --blocks`.
- Produces: 게시판 주제 `sch.constraints`, 파이프라인 단계 `constraints`.

- [ ] **Step 1: 실패하는 시험** — `test_bus_main.py`에 "단계 `constraints`가 `netlist` 뒤에 열리고 `pcb`가 `constraints`를 기다린다", `test_bus.py`에 "`sch.constraints`를 `post`할 수 있다"(기존 주제 등록 시험의 꼴을 따른다).
- [ ] **Step 2: 실패 확인** — `python -m unittest scripts.test_bus_main scripts.test_bus` → 새 시험 FAIL.
- [ ] **Step 3: 설정 5곳 수정** (위 Files의 YAML·`bus_main.py`).
- [ ] **Step 4: 통과 확인** — 두 시험 모듈 전체 OK (기존 277개 포함).
- [ ] **Step 5: 계약·지시문 쓰기.** 각 지시문에 넣을 내용:
  - `sch.md` "`sch.constraints`": 입력은 `<K>/agent/blocks.yaml`과 넷리스트. 보드의 부품마다 품번 묶음의 `stage: place|route` 지침을 읽고, `check.part_role`·`pin`을 회로의 부품 번호·핀 번호로 바꿔 블록의 `constraints`에 적는다. `hash`는 `ds_ref.gl_hash` 값(`python scripts/ds_ref.py constraints --json`의 `missing`으로 빠진 것을 확인하고, 값은 같은 출력의 `hashes`에서 가져온다). `hash`는 따옴표로 감싸 적는다. `max_mm`은 Global Constraints의 규칙. 지침의 `check.why`가 있으면 제약에 `why`로 옮겨 적는다(거리 외 요구가 있다는 표시). **역할과 핀이 여럿인 `near`**(예: 역할 CIN·COUT, 핀 IN·OUT·GND)는 전형 회로에서 그 역할의 부품이 실제로 이어지는 핀마다 제약을 하나씩 쓴다(CIN은 IN과 GND 둘 다). 한 핀에만 묶어 나머지 핀에서 멀어도 통과하게 두지 않는다. 문서에 핀·부품 이름이 없는 지침(`part_role`·`pin` 없음)은 `part`·`near` 없이 `for`만 적는다. 지침이 이 회로에 해당하지 않으면 `constraints_skip`에 사유. 끝에 `python scripts/ds_ref.py constraints --blocks … --fp …` 종료 0.
  - `sch-verify.md`: 제약의 `part`·`near`가 그 지침의 `part_role`·`pin`에 해당하는 부품·핀인지 넷리스트로 확인, `ds_ref.py constraints` 종료 0 확인.
  - `pcb.md`: 기존 "IC 데이터시트에 Layout Guidelines…이 있으면 따른다" 줄을 바꾼다 — 계획 전에 `ds_ref.py constraints`로 낡은·빠진 제약이 없는지 확인(있으면 `blocked` + `missing: [{kind: constraints, why}]`), 덩어리마다 `guides`에 제약 id, `apply`에 `--blocks`, `PL-GUIDE`는 고치는 것이 먼저이고 못 지키면 `PCB-LAYOUT-GUIDE` 사유를 적지 말고 **승인 질문**을 올린다(사유 글은 사용자의 답으로만 쓴다). `near`·`same_side`가 아닌 제약은 놓은 뒤 캡처를 보고 `placement.yaml`(배선은 `routing.yaml`)의 `guide_notes: [{guideline, for, how}]`에 어떻게 지켰는지 적는다.
  - `pcb-verify.md`: 새 단계 "지침" — 제약마다 판정 항목 하나(`kind: critical`, `guideline`, `basis`는 묶음의 `source` 문서·쪽). `near`·`same_side`는 4단계에서 다시 돌린 `place_check.json`의 `PL-GUIDE`로, 나머지는 캡처와 `guide_notes`를 견줘 판정하고 근거가 없으면 `unknown`. 11단계 검사에 `--blocks`. 검증에서 새로 나온 위반은 `notes`에 "설계 자체 검사가 놓침".
- [ ] **Step 6: 커밋** — `git commit -m "sch.constraints 주제·단계, 에이전트 지시문에 지침 제약 연결"`.

### Task 7: interview-test 기준선

실제 프로젝트 파일은 고치지 않는다. 주 체크아웃 `C:\Users\Jacker_Desk\Desktop\Project\00. MAG-agent\projects\interview-test`를 읽기만 한다.

**Files:**
- Create: `docs/evaluations/2026-12-29_guideline-baseline-interview-test.md`
- 작업 폴더: `projects/interview-test/02-PCB/_temp/guide-baseline/` (복사본·결과)

- [ ] **Step 1:** `<K>/agent/blocks.yaml`을 작업 폴더에 복사하고, 복사본에 `sch.md` "`sch.constraints`" 절차대로 제약을 적는다.
- [ ] **Step 2:** `python scripts/ds_ref.py constraints --blocks <복사본> --fp <footprints.json>` → `missing`·`stale` 0 확인. `no_bundle` 목록을 기록한다.
- [ ] **Step 3:** KiCad 파이썬으로 `pcb_place.py check <B> --blocks <복사본> --interface … -o <작업 폴더>/check.json` (읽기 전용). KiCad에서 보드가 열려 있어 막히면 멈추고 사용자에게 닫아도 되는지 묻는다.
- [ ] **Step 4:** 보고서를 쓴다. 맨 위에 결론(지침 수, 도구가 잰 수, 어긴 수), 표는 `부품 | 지침 | 실측 mm | 한계 mm | 판정`, 행 아래에 근거(문서·쪽·인용). 어긴 곳은 `pcb_shot.py`로 그 부분을 표시한 캡처를 붙인다. BQ25185의 `layout_caps_close`가 값과 함께 나오는지 확인한다(설계 문서 Day one 첫 줄).
- [ ] **Step 5: 커밋** — 보고서만. `git commit -m "interview-test 지침 기준선"`.

### Task 8: 설계 기준 학습과 기준값 제안 (나란히, 다른 Task를 막지 않음)

사용자는 어떤 기준이 있어야 하는지 다 알지 못한다. 미리 적어 둔 항목의 값만 찾지 말고, 자료를 넓게 읽어 **필요한 기준 자체를 찾아 제안**한다. 신뢰성이 비용보다 우선이다.

**Files:**
- Create: `shared/guide/sources.md`, `notes/<자료>.md`, `criteria.md`, `codex.md`, `crosscheck.md`

- [ ] **Step 0: 틀 만들기.** `shared/guide/library.yaml`(`schema: 1`, `paths: [shared/guide, shared/ds]`, `license: 미정`)과 `shared/guide/README.md`(설계 문서 5.6의 규칙 여섯 가지)를 만든다. 기존 보드 실측 표와 승인 기록은 이 폴더가 아니라 `docs/research/2026-12-29_layout-defaults/`와 `rules/`에 둔다.
- [ ] **Step 1: 이미 있는 것 모으기.** `docs/research/2026-12-18_pcb-emc/`, `rules/pcb-emc-rules.md`, `rules/soft-rules.md`의 PCB 절, `shared/pcb`의 한계 파일에서 이미 정한 기준과 출처를 `criteria.md`의 첫 표로 옮긴다(겹쳐 만들지 않기 위해).
- [ ] **Step 2: 자료 찾기.** 웹에서 PCB 아트워크 설계 가이드, EMI/EMC 설계 대책 자료를 찾는다. 범위: 반도체 제조사의 일반 레이아웃 응용 노트, 수동 부품 제조사의 디커플링·필터 자료, 표준·협회 자료, PCB 제조사 설계 가이드. 주제: 디커플링·벌크 캡 배치, 설정·피드백 부품, 전원 경로와 리턴, 접지면과 분할, 비아(열·스티칭·리턴), 보호 소자(ESD·TVS) 배치, 크리스털·클럭, 차동쌍, 아날로그·오디오·마이크 분리, 안테나·RF 금지 영역, 스위칭 노드, 열 설계, 커넥터 주변. 회로 설계 실무 주제(전원 여유·디레이팅, 보호 회로, 풀업·풀다운과 미사용 핀, 리셋·부트 핀, 디버그·테스트 포인트, 배터리·충전, 오디오·아날로그 입력단, 커넥터 인터페이스, DFM·DFT)도 같은 방식으로 조사한다(설계 문서 5.5). 실무자가 쓴 점검표·사례 글도 읽되 `신뢰도 메모`에 표시하고, 제조사 자료나 표준으로 뒷받침될 때만 근거로 쓴다. `sources.md`에 자료마다 제목·발행처·URL·조회일·종류·다룬 주제·신뢰도 메모를 적고, 읽었지만 쓰지 않은 자료와 이유도 적는다. 웹 조사는 사용자 규칙대로 디버그 Chrome + `agent-browser`로 한다.
- [ ] **Step 3: 자료마다 정리.** `notes/<자료>.md`에 요약과, 기준이 되는 문장의 원문 인용(쪽·절)을 적는다. 숫자가 있는 문장은 전부 옮긴다. 인용은 자료에서 그대로 복사한다.
- [ ] **Step 4: 기준 후보 표.** `criteria.md`에 `기준 | 재는 것 | 자료별 값(출처) | 제안 값 | 지금 도구로 잴 수 있나 | 기존 규칙과의 관계`. 미리 적은 `PCB-G01~07`뿐 아니라 **자료가 공통으로 요구하는데 지금 규칙에 없는 기준을 새 항목으로 더한다.** 자료끼리 값이 다르면 전부 적고 어느 것을 왜 고르는지 쓴다. 배선 길이로 준 값은 그대로 적고 직선거리와의 관계를 따로 적는다. 출처가 없는 값은 제안하지 않는다.
- [ ] **Step 5: Codex 독립 조사.** `codex exec`(웹 검색 켬)에 같은 주제 목록만 주고(내 결과는 주지 않는다) 기준과 출처를 따로 조사시켜 `codex.md`에 둔다. `crosscheck.md`에 불일치 표(`기준 | 내 값 | Codex 값 | 결정 | 근거`). Codex가 든 출처는 직접 열어 확인한 것만 쓴다.
- [ ] **Step 6: 자료에 없는 항목.** 사용자 기존 보드(Node ver2.0·IoT Hub·Dock) 실측 표를 더하고, 실측이 조사 값이나 지금 값과 다르면 웹의 평가 보드 레이아웃에서 같은 것을 재서 더한다(설계 문서 6.1의 순서).
- [ ] **Step 7: 역제안.** 결론을 맨 위에 둔 보고서로 사용자 승인 질문을 올린다: 제안하는 기준 전체, 그중 새로 찾은 것, 값과 근거, 도구로 못 재는 것. 승인된 것만 `rules/`에 `PCB-G` 항목으로 옮기고 근거 폴더를 가리킨다. 승인 전에는 `rules/`와 한계 파일을 바꾸지 않는다.
- [ ] **Step 8: 커밋** — `git commit -m "PCB 레이아웃 기준 조사: 자료·기준 후보·Codex 대조"`.

---

## 끝난 뒤

- `docs/HANDOFF.md` 18번 항목에 한 일과 다음 할 일(2단계 계획: guide 에이전트)을 적는다.
- `master` 병합은 사용자 확인 뒤에 한다.

## 덧붙임 (2026-12-30, 사용자 결정 2026-12-29. 본문은 그대로 두고 아래가 앞선다)

- (a) "가깝게"는 **같은 넷 패드끼리**의 중심 간 최소 거리다. 전역 제약의 "가깝게"(20번째 줄)와 `PL-NEAR` 계산을 대신하며, `PL-NEAR`도 같은 넷 기준으로 바꿨다.
- (b) `sch.constraints`는 묶은 뒤 `sch.verify`를 하위 요청으로 올려 통과해야 끝난다. Task 6의 `sch.constraints` 단계 목록(read, bind, check)을 대신한다.
- (c) 벌크 캡 예외: 지침에 수치가 없고 역할이 벌크 캡이면 `max_mm: 20`, `basis: PCB-G01c`. 그 밖의 한계는 `check.max` 또는 2.0 그대로다.
