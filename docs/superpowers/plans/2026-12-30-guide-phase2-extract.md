# 설계 지침 추출 (guide 2단계) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 지침을 전담 에이전트 `guide`가 제조사 문서 전부를 절 단위로 읽어 뽑고 Codex 독립 판독과 대조해 확정하며, 네 설계·검증 에이전트가 조회 명령 하나로 그 지식을 찾게 한다.

**Architecture:** 절 목록은 `ds_figure.py outline`이 만들고, 문서 목록·절 판정은 묶음의 `guide.yaml`에 적어 새 도구 `scripts/ds_guide.py`(`lint`·`diff`)가 검사한다. 지침 자체는 지금처럼 `ref.yaml`의 `guidelines`에 두어 1단계의 제약·검사 코드를 그대로 쓴다. 게시판에는 에이전트 `guide`와 주제 `guide.extract`·`guide.revise`·`guide.learn`·`codex.guide`·`codex.layout`, 단계 `guide`·`guide_2`를 더한다. 조회는 `ds_ref.py find`가 원본 파일에서 바로 만든다(저장한 색인 없음).

**Tech Stack:** Python 3 (`unittest`, `yaml`, `pymupdf`), 게시판 설정 YAML, 에이전트 정의 Markdown, Codex CLI(`scripts/codex_agent.py`).

**Spec:** `docs/superpowers/specs/2026-12-29-guide-agent-design.md` (5절 guide 에이전트, 7.7 못 구한 문서, 8절 도구 검사, 12절 만드는 순서 2단계 7~10번, 덧붙임)

## Global Constraints

- 브랜치는 `guide-core` 하나. push·PR은 하지 않는다. `master` 병합은 사용자 확인 뒤.
- 문서·주석·오류 문구는 한국어. 코드·경로·식별자는 원문.
- 파일은 지우지 않는다. `shared/ds/*/ref.yaml`의 기존 지침은 지우거나 id를 바꾸지 않는다(1단계 제약이 id와 해시로 묶여 있다). 고칠 때는 `guide.yaml`의 `changes`에 `{id, before_hash, after_hash, why}`를 적는다.
- 시험 실행: `cd scripts && python -m unittest test_<이름>`. 게시판 전체는 `test_bus test_bus_main`(약 5분).
- 실제 프로젝트(`projects/`)의 KiCad 파일은 고치지 않는다. Task 9의 실제 실행은 게시판 요청으로만 한다.
- 공유 라이브러리 틀(설계 5.6): `shared/ds/`·`shared/guide/`에 PDF·그림·3D 모델, 프로젝트 이름·경로, 사용자 보드 실측값을 넣지 않는다. 인용은 `shared/ds` 80자(`QUOTE_MAX`), `shared/guide/notes` 300자 이내. 두 폴더의 위치는 `ds_ref.py`의 기존 상수 한 곳에서 읽는다.
- 지침 키는 `"<mpn>/<지침 id>"`. `stage`: `sch | mech | place | route`. `check.kind`: `near | same_side | order | width | plane | via | keepout | area | figure | manual`.
- 못 구한 문서(7.7): 로그인·결제·계정 만들기를 우회하지 않는다. 공개 경로만 찾고, 없으면 `needs_approval` 카드.
- 에이전트 모델은 opus(`guide`는 effort high). 웹 조사에 사용자 이름·이메일·프로젝트 이름·보드 정보를 넣지 않는다.
- 검증 예외를 늘리지 않는다(사용자 2026-12-30). 자료가 없으면 `unknown`·카드로 올리고, 통과시키는 예외 경로를 새로 만들지 않는다.
- 줄이는 것(명시): 저장한 색인 파일, `guide.ask` 주제, 정해진 주기의 `guide.learn` 예약 실행, `parts.ref`의 지침 작성 부분 삭제는 이 계획에 없다(삭제는 Task 9의 세 목록 대조 결과를 사용자가 본 뒤 따로 정한다).

## Review Focus

1. 글자가 없는 스캔 PDF — `outline`이 빈 목록과 `source: none`을 내고, `lint`가 실패가 아니라 "절 목록 없음" 경고로 남긴다(쪽 단위 판독으로 진행). (Task 1, Task 2)
2. 한 문장에 요구가 둘이거나 한 지침이 상대의 여럿과 겹침 — `diff`가 조용히 하나로 짝짓지 않고 `multi`로 따로 낸다. (Task 3)
3. `ref.yaml`이 없는 품번(커넥터·스위치) — 지침이 `guide.yaml`에만 있어도 `ds_ref.py constraints`가 빠진 제약으로 센다. (Task 2)
4. `blocked` 문서를 사유만 적고 닫음 — `lint`가 `tried`가 비었거나 `user` 답이 없는 `blocked` 문서를 문제로 낸다. (Task 2)
5. 단계 `guide`가 카드에서 멈춘 동안 `schematic`이 시작됨 — 카드가 닫히기 전에는 `guide`의 gives가 생기지 않아 다음 단계가 준비되지 않는다. 옛 프로젝트(단계 `guide` 산출물 없음)는 `constraints`가 영영 준비되지 않으므로 `bus.py provide` 안내가 문서에 있다. (Task 8)

---

### Task 1: 절 목록 `ds_figure.py outline`

**Files:**
- Modify: `scripts/ds_figure.py` (새 함수 `outline`, 명령 `outline`)
- Test: `scripts/test_ds_figure.py`

**Interfaces:**
- Produces: `outline(pdf) -> {"source": "bookmarks"|"toc"|"font"|"none", "sections": [{"title": str, "level": int, "page": int, "end": int}]}`. `page`·`end`는 1부터 세는 쪽 번호(끝 포함). 명령 `python scripts/ds_figure.py outline <pdf>`는 YAML로 출력.
- 기존 `sections()`(표준 표 절 8개)는 그대로 둔다.

- [ ] **Step 1: 실패하는 시험.** `pymupdf`로 시험용 PDF를 만들어(기존 시험의 PDF 만드는 도우미를 쓴다) 셋을 본다: ① 책갈피(`set_toc`)가 있으면 `source == "bookmarks"`이고 제목·쪽이 그대로, `end`는 다음 절 시작 전 쪽(마지막 절은 문서 끝) ② 책갈피가 없고 큰 글꼴 제목 줄("10 Layout", "10.1 Layout Guidelines")이 있으면 `source == "font"`이고 그 제목이 나온다 ③ 글자가 하나도 없는 쪽뿐이면 `{"source": "none", "sections": []}`.
- [ ] **Step 2: 실행해 실패 확인.** `cd scripts && python -m unittest test_ds_figure -k outline` → `outline` 없음.
- [ ] **Step 3: 구현.** 순서는 책갈피(`doc.get_toc()`) → 목차 쪽(앞 5쪽에서 "제목 …… 쪽번호" 줄이 5개 이상) → 제목 글꼴(본문 글꼴 크기의 최빈값보다 크고, 줄이 번호 `^\d+(\.\d+)*\s`로 시작). 첫 번째로 2개 이상 나온 방법을 쓴다.
- [ ] **Step 4: 통과 확인.** 같은 명령 → OK. 그리고 `python scripts/ds_figure.py outline <BQ25185 PDF>` 출력에 "Layout" 절이 있는지 눈으로 확인해 보고서에 적는다(PDF는 `projects/interview-test/02-PCB/05-Datasheet/BQ25185DLHR/`).
- [ ] **Step 5: 커밋.**

### Task 2: `guide.yaml` 형식과 `ds_guide.py lint`

**Files:**
- Create: `scripts/ds_guide.py`, `scripts/test_ds_guide.py`
- Modify: `scripts/ds_ref.py` (`guidelines(ds_dir)` 로더, `constraint_problems`·`lint`가 그것을 쓰게), `shared/ds/README.md` (`guide.yaml` 형식)
- Test: `scripts/test_ds_guide.py`, `scripts/test_ds_ref.py`

**Interfaces:**
- `shared/ds/<mpn>/guide.yaml`:
  ```yaml
  mpn: <품번>
  date: "YYYY-MM-DD"
  documents:   # 제조사 제품 페이지의 기술 문서 전부
    - {id, title, url, kind: datasheet|app_note|evm_guide|design_guide|other, status: used|not_relevant|blocked, why,
       sha256,                       # used일 때
       tried: [{where, result}],     # blocked일 때 필수(1개 이상)
       user: "<날짜> 사용자: 없이 진행"}  # blocked를 닫는 유일한 길
  sections:    # used 문서의 절마다 한 줄
    - {doc, title, page, end, verdict: guidelines|none, ids: [<지침 id>]}
  outline: {<doc id>: bookmarks|toc|font|none}
  guidelines: []   # ref.yaml이 없는 품번만. 형식은 ref.yaml의 guidelines와 같다
  figures: [{id, doc, page, box: [x0, y0, x1, y1], guideline}]
  changes: [{id, before_hash, after_hash, why}]
  codex: {status: done|failed|pending, req_id, date, only_guide, only_codex, multi, kept}
  ```
- `ds_ref.guidelines(ds_dir) -> list[dict]`: `ref.yaml`의 `guidelines`, 없으면 `guide.yaml`의 `guidelines`. 둘 다 있으면 `ref.yaml`만(`guide.yaml`에 `guidelines`가 함께 있으면 `lint` 문제).
- `ds_guide.lint(ds_dir, pdfs=None) -> (problems: list[str], warnings: list[str])`. 명령 `python scripts/ds_guide.py lint shared/ds/<mpn> [--pdf <문서 id>=<pdf> …]`, 문제가 있으면 종료 1.

- [ ] **Step 1: 실패하는 시험.** 임시 폴더에 묶음을 만들어 `lint` 문제를 하나씩 본다(문구에 들어갈 낱말로 `assertIn`):
  - 문서에 `status` 없음 / `why` 없음 → "status", "why"
  - `blocked`인데 `tried`가 비었음 → "tried". `tried`는 있는데 `user`가 없음 → "사용자 답 없음"
  - `used` 문서인데 `sections`에 그 문서 줄이 없음 → "절 판정 없음". `outline`이 `none`이면 문제가 아니라 `warnings`에 "절 목록 없음"
  - `--pdf`를 줬을 때 `outline(pdf)`의 절 가운데 `sections`에 없는 제목 → "판정 빠진 절"
  - 제목에 `layout`·`pcb`·`board`(대소문자 무시)가 든 절이 `verdict: none` → "Layout 절이 없음 판정"
  - `verdict: guidelines`인데 `ids`가 비었거나 `ids`의 id가 지침 목록에 없음 → "없는 지침 id"
  - `stage`가 `place`·`route`인 지침에 `check` 없음, `check.kind: manual`에 `why` 없음 (1단계 `_stage_problems`를 불러 쓴다)
  - `figures`의 `box`가 숫자 4개가 아님 → "box"
  - `ref.yaml`과 `guide.yaml`에 `guidelines`가 함께 있음 → "지침이 두 곳"
  - 정상 묶음은 `([], [])`.
  - `test_ds_ref`: `ref.yaml` 없이 `guide.yaml`의 `guidelines`만 있는 품번이 보드에 있으면 `constraint_problems`의 `missing`에 나온다.
- [ ] **Step 2: 실행해 실패 확인.**
- [ ] **Step 3: 구현.** 인용문 대조는 `ds_ref.lint`의 기존 것을 그대로 부른다(다시 만들지 않는다).
- [ ] **Step 4: 통과 확인.** `python -m unittest test_ds_guide test_ds_ref`.
- [ ] **Step 5: 커밋.**

### Task 3: `ds_guide.py diff` — 원문 위치로 짝짓기

**Files:**
- Modify: `scripts/ds_guide.py`
- Test: `scripts/test_ds_guide.py`

**Interfaces:**
- `ds_guide.diff(mine: list[dict], codex: list[dict], page_text: Callable[[str, int], str]) -> dict`
  - 입력 지침: `{id, text, source: {doc, page, quote}, stage?, check?, class?}`. `page_text(doc, page)`는 그 쪽 글(`ds_figure.py text`와 같은 글).
  - 반환: `{"pairs": [{"mine", "codex", "differ": [<칸 이름>]}], "multi": [{"mine": [...], "codex": [...]}], "only_mine": [id], "only_codex": [id], "unlocated": [{"side", "id"}]}`.
  - 위치 = `_squash`(기존 `ds_ref._squash`)한 쪽 글에서 인용문이 차지하는 `[시작, 끝)`. 같은 문서·쪽에서 구간이 겹치면 짝. 한쪽 지침이 상대 둘 이상과 겹치거나 한 구간에 같은 쪽 지침이 둘 이상이면 `multi`. `differ`는 `stage`, `check.kind`, `check.max`, `class` 가운데 다른 칸.
- 명령: `python scripts/ds_guide.py diff shared/ds/<mpn> <codex_guide.yaml> --pdf <문서 id>=<pdf> … [-o <out.json>]`. `only_*`·`multi`·`differ`·`unlocated`가 하나라도 있으면 종료 1.

- [ ] **Step 1: 실패하는 시험.** 쪽 글을 문자열로 주는 `page_text`로: ① 같은 문장을 다른 길이로 인용 → `pairs` 1, `differ` 빔 ② 한쪽만 뽑은 문장 → `only_mine`/`only_codex` ③ 내 지침 하나가 Codex 지침 둘과 겹침 → `multi` 1, `pairs` 0 ④ 같은 위치인데 `check.max` 2.0 대 5.0 → `differ == ["check.max"]` ⑤ 인용문이 그 쪽에 없음 → `unlocated` ⑥ 문서나 쪽이 다르면 글이 같아도 짝이 아님.
- [ ] **Step 2~4:** 실패 확인 → 구현 → 통과.
- [ ] **Step 5: 커밋.**

### Task 4: 게시판 등록과 `codex.guide`

**Files:**
- Modify: `shared/bus/agents.yaml`, `shared/bus/topics.yaml`, `shared/bus/stages.yaml`, `shared/bus/artifacts.yaml`, `scripts/codex_agent.py`, `shared/bus/bus.md`
- Test: `scripts/test_bus.py`, `scripts/test_codex_agent.py`(있으면 거기, 없으면 `test_bus.py`의 Codex 시험 옆)

**Interfaces:**
- 에이전트 `guide`: `model: opus`, `effort: high`, `tools: [Read, Write, Grep, Glob, WebSearch, WebFetch, Bash]`, `allowed_tools: [WebSearch, WebFetch, "Bash(python scripts/ds_figure.py:*)", "Bash(python scripts/ds_ref.py:*)", "Bash(python scripts/ds_guide.py:*)", "Bash(agent-browser:*)", "Bash(python scripts/bus.py stage:*)"]`.
- 주제: `guide.extract {owner: guide, needs: [], returns: guide}`, `guide.revise {owner: guide, needs: [], returns: guide}`, `guide.learn {owner: guide, needs: [], returns: guide_learn}`, `codex.guide {owner: codex, needs: [guide_in], returns: guide_diff_json}`.
- 산출물 type: `guide` = `02-PCB/05-Datasheet/guide.yaml`(writer `guide`), `guide_learn` = `02-PCB/_temp/<req_id>/learn.md`, `guide_diff_json`.
- `codex.guide` 입력 `kind: guide_in` = `02-PCB/_temp/<부모 req_id>/guide/<mpn>.yaml` `{mpn, pdfs: {<문서 id>: <P 기준 경로>}, sections: [{doc, title, page, end}]}`. `codex_agent.py`가 Codex에게 PDF와 절 목록만 주고(내 지침은 주지 않는다) `<mpn>.codex_guide.yaml`(`guidelines` 목록)을 받게 한 뒤 `ds_guide.diff`를 돌려 `<mpn>.guide_diff.json`을 입력 파일 옆에 쓴다. 기존 `_parts_ref`와 같은 틀(실패하면 `failed`, 한 번 재시도).
- `stages.yaml`의 `guide.extract`: `docs`(문서 조사) → `outline`(절 목록) → `read`(절 단위 판독) → `figures` → `lint` → `codex` → `diff`(대조·재확인) → `finish`.

- [ ] **Step 1: 실패하는 시험.** 레지스트리에 위 주제·에이전트·산출물이 있고, `guide`의 `allowed_tools`에 `ds_guide.py`가 있다. `guide.extract`가 `needs_approval`(문서 카드)로 멈추면 요청이 닫히지 않고, `bus.answer`로 답하면 재개되어 `done`이 된다(가짜 실행기). `codex.guide`는 가짜 Codex 출력(`codex_guide.yaml`)으로 `guide_diff.json`을 만들고 `only_codex` 수가 맞다. Codex 실패 뒤 재시도 한 번.
- [ ] **Step 2~4:** 실패 확인 → 구현 → `python -m unittest test_bus test_bus_main` 전체 통과.
- [ ] **Step 5: 커밋.**

### Task 5: 에이전트 지시문 `.claude/agents/guide.md`

**Files:**
- Create: `.claude/agents/guide.md`
- Modify: `shared/bus/bus.md`("guide" 운영법 한 절), `CLAUDE.md`(구조 줄에 `guide`)
- Test: `scripts/test_bus.py`(지시문 파일이 있고 머리말의 `tools`가 `agents.yaml`과 같다 — 기존 에이전트 시험 방식)

지시문에 반드시 들어갈 것(설계 5.2~5.4, 7.7을 그대로 옮긴다. 값·순서를 바꾸지 않는다):
- **대상**: goal의 품번, 없으면 `parts_verified_*.yaml`에서 승인된 부품 전부. 2패드 저항·캐패시터·비드는 묶어서 "지침 없음".
- **순서 1~8**(5.3): 문서 조사(제품 페이지의 문서 전부, `blocked`는 7.7) → `ds_figure.py outline` → 절마다 판정(키워드 검색으로 대신하지 않는다. 그림 캡션·핀 기능 표 설명 칸·각주 포함) → 지침 기록(`ref.yaml`, 없으면 `guide.yaml`. `stage`·`check`) → 그림 `crop`을 `<P>/02-PCB/05-Datasheet/<품번>/figures/`에, 묶음에는 `{doc, page, box}`만 → `ds_guide.py lint` 종료 0 → 부품마다 `codex.guide` → `guide_diff.json`의 `only_*`·`multi`·`differ`마다 그 쪽을 다시 열어 정함(Codex 값은 믿지 않는다. 남긴 불일치는 `kept`와 사유) → 프로젝트 목록 `02-PCB/05-Datasheet/guide.yaml`.
- **기존 지침**: id와 글을 바꾸지 않는다. 틀렸으면 고치고 `changes`에 적는다. 빠진 지침은 새 id로 더한다.
- **못 구한 문서**(7.7): 유통사 문서 링크, 제조사 다른 지역 사이트, 문서 번호·제목 검색, 평가 보드 설명서를 찾고 `tried`에 적는다. 그래도 없으면 `needs_approval`(질문 하나, 선택지 "파일을 넣었다" / "없이 진행", 문서 제목·URL·막힌 사유·찾아본 경로 전부). 로그인·결제·계정 만들기는 하지 않는다.
- **`guide.revise`**(5.4): 품번·쪽·문구를 받아 그 쪽을 다시 읽고 고친 뒤 `codex.guide`를 다시 올린다. 바뀐 지침 id 목록을 `summary`에. 지침을 어기고 싶다는 요청은 `blocked`.
- **쓰는 곳**: `shared/ds/<품번>/`, `<P>/02-PCB/05-Datasheet/<품번>/`, `<P>/02-PCB/_temp/<req_id>/`, 결과 JSON.

- [ ] **Step 1: 시험 추가 → 실패 확인.**
- [ ] **Step 2: 지시문 작성.** 기존 `parts.md` "근거 묶음" 절의 문체·형식(번호 순서, 결과 JSON 칸)을 따른다.
- [ ] **Step 3: 통과 확인, 커밋.**

### Task 6: 단일 창구 `ds_ref.py find`

**Files:**
- Modify: `scripts/ds_ref.py`, `.claude/agents/sch.md`, `.claude/agents/sch-verify.md`, `.claude/agents/pcb.md`, `.claude/agents/pcb-verify.md`, `shared/bus/agents.yaml`(네 에이전트의 `allowed_tools`에 `Bash(python scripts/ds_ref.py find:*)`가 없으면 더한다)
- Test: `scripts/test_ds_ref.py`, `scripts/test_bus.py`(허용 도구)

**Interfaces:**
- `ds_ref.find(query, stage=None, roots=None) -> list[dict]`. 항목 `{kind: bundle_table|typical|guideline|criteria|note|lesson|rule|process|none, summary, file, line, id?}`. 명령 `python scripts/ds_ref.py find <품번 또는 주제> [--stage sch|mech|place|route]`는 항목마다 한 줄 `<kind>\t<id>\t<summary>\t<file>:<line>`.
- 찾는 곳: `shared/ds/<mpn>/`(품번은 대소문자 무시·앞부분 일치), `shared/guide/criteria.md`·`notes/`·`lessons.md`, `rules/*.md`의 규칙 id 줄, `shared/pcb`의 공정 한계. 주제어는 지침의 `check.kind`·`class`, `criteria.md`의 주제 칸, 규칙 id 머리글자로 잇는다.
- "없음"도 돌려준다: 묶음이 없는 품번 → `none` "근거 묶음 없음", `--stage`를 줬는데 그 단계 지침이 0개 → `none` "<stage> 지침 0개", `check.kind: manual`뿐인 종류 → `none` "기준 없음(manual)". 값은 복사하지 않고 위치와 한 줄 요약만.

- [ ] **Step 1: 실패하는 시험.** 임시 `roots`(묶음 하나, `criteria.md`, 규칙 파일)로: 품번 조회에 지침 id·`stage`가 나온다 / `--stage route`에 배선 지침이 없으면 `none` 한 줄 / 없는 품번은 `none` "근거 묶음 없음" / 주제 "near" 조회에 지침과 `criteria.md` 줄이 함께 나온다 / 결과의 `file:line`이 실제 그 줄을 가리킨다.
- [ ] **Step 2~4:** 실패 확인 → 구현 → 통과.
- [ ] **Step 5: 지시문.** 네 에이전트의 "시작할 때" 단계에 "보드의 부품마다, 그리고 막히는 주제마다 `ds_ref.py find`로 찾는다. 조회는 길잡이이고 판정 근거는 원본(묶음의 출처 쪽, 규칙 id)"을 넣는다. 계약·검사 도구가 읽는 경로를 적은 문장은 그대로 둔다.
- [ ] **Step 6: 커밋.**

### Task 7: 계속 학습 `guide.learn`

**Files:**
- Modify: `.claude/agents/guide.md`("계속 학습" 절), `.claude/agents/main.md`(`watch.review` 끝에 `guide.learn` 요청 한 번), `shared/guide/README.md`
- Create: `shared/guide/lessons.md`, `shared/guide/changelog.md`(머리말과 표 머리만)
- Modify: `scripts/ds_ref.py`(`lint --library`가 `shared/guide/notes`의 인용 300자와 글 안의 `projects/` 경로를 본다 — 이미 보면 시험만 더한다)
- Test: `scripts/test_ds_ref.py`, `scripts/test_bus_main.py`

지시문에 들어갈 것(설계 5.5): 때 ①사용자 요청 ②프로젝트 완료 뒤(`watch.review` 뒤 한 번, 입력: 검증에서 자체 검사가 놓친 위반·`guide.revise` 요청·사용자 사유로 닫은 지침·사용자 피드백) ③`manual`로 둔 종류. 조사 범위(PCB 아트워크·EMI/EMC + 회로 설계 실무 목록 그대로). 결과는 전부 **역제안**: `criteria.md`에 근거와 함께 올리고 `needs_approval`로 묻는다. `rules/`·자기 지시문·도구는 승인 없이 고치지 않는다. 출처 없는 값은 제안하지 않는다. 승인된 기준과 새 자료가 어긋나면 두 근거를 나란히 보여 다시 묻는다. Codex 독립 조사와 대조(`shared/guide/crosscheck.md`의 기존 형식). `lessons.md`에는 일반화한 내용만(프로젝트 이름·경로 금지).

- [ ] **Step 1: 실패하는 시험.** `notes/`에 301자 인용이 있으면 `lint --library` 문제 / `lessons.md`에 `projects/` 경로가 있으면 문제 / 가짜 실행기에서 `watch.review`가 `done`이 될 때 `guide.learn` 요청이 한 번 올라간다(두 번 올라가지 않는다).
- [ ] **Step 2~4:** 실패 확인 → 구현 → 통과. **Step 5: 커밋.**

### Task 8: 파이프라인 단계 `guide`·`guide_2`

**Files:**
- Modify: `shared/bus/pipeline.yaml`, `shared/bus/stages.yaml`, `shared/bus/artifacts.yaml`, `shared/bus/bus.md`, `.claude/agents/mech.md`(`mech` 단계 지침을 `interface.yaml`에 싣는 문장), `.claude/agents/main.md`(단계 설명)
- Test: `scripts/test_bus.py`(파이프라인 준비 시험 옆)

**Interfaces:**
- `guide: {owner: guide, needs: [gate_1], gives: [guide]}` — `parts_ref`와 나란히.
- `schematic`의 `needs`에 `guide`, `interface`의 `needs`에 `guide`(기구가 `stage: mech` 지침을 받는다).
- `guide_2: {owner: guide, needs: [parts_verified], gives: [guide_final]}` — 회로 설계 중 더해진 부품을 마저 읽는다. 더할 부품이 없으면 `guide.yaml`을 그대로 `guide_final`로 낸다.
- `constraints`의 `needs`: `[netlist, guide_final]`.
- 단계 주제 `stage.guide`·`stage.guide_2`는 `guide.extract`와 같게 처리(지시문에 한 줄).

- [ ] **Step 1: 실패하는 시험.** `guide`가 `needs_approval`인 동안 `schematic`·`interface`가 준비되지 않는다 / `guide` 산출물이 생기면 준비된다 / `constraints`는 `netlist`만 있으면 준비되지 않고 `guide_final`까지 있어야 준비된다 / 순환 의존이 없다(기존 위상 정렬 시험이 통과).
- [ ] **Step 2~4:** 실패 확인 → 구현 → 게시판 시험 전체 통과.
- [ ] **Step 5: 문서.** `bus.md`에 "옛 프로젝트는 `bus.py provide`로 `guide`·`guide_final`을 넣는다" 한 줄. **Step 6: 커밋.**

### Task 9: 실제 실행 — 세 부품, 그다음 나머지 묶음

**Files:**
- 실행만 한다(게시판 요청). 결과: `shared/ds/<mpn>/guide.yaml`·`ref.yaml`(커밋), `projects/interview-test/02-PCB/05-Datasheet/guide.yaml`·`figures/`(git 제외)
- Create: `docs/evaluations/_private/2026-12-30_guide-extract-first3.md`(보드 정보가 들어가므로 비공개 위치)

- [ ] **Step 1:** `master`에 Task 1~8이 있어야 에이전트가 새 지시문으로 돈다 — 사용자에게 병합 확인을 받는다.
- [ ] **Step 2:** `bus.py post --project interview-test --topic guide.extract --from user --goal "BQ25185DLHR, TPS26621DRCR, MAX98357AETE+T"` 뒤 `bus.py run --agents guide`(Codex 포함). 부품당 시간과 사용량을 잰다(설계 13절).
- [ ] **Step 3: 세 목록 대조.** 부품마다 기존 지침 수 / guide가 더한 수 / Codex만 찾은 수 / `multi` / 남긴 불일치, 그리고 `blocked` 문서 카드가 떴는지. 표로 보고서에 적는다.
- [ ] **Step 4:** `ds_guide.py lint` 종료 0, `ds_ref.py constraints`가 새 지침을 빠진 제약으로 내는지 확인(성공 기준 2). 지침 하나를 복사본에서 지워 `diff`가 `only_codex`로 잡는지 확인.
- [ ] **Step 5:** 사용자에게 보고하고(성공 기준 1은 사용자가 꼽은 지침과 대조), 나머지 13개 묶음 실행 여부를 묻는다. 실행하면 같은 표를 더한다.

### Task 10: 그림 비교 `codex.layout`

**Files:**
- Modify: `shared/bus/topics.yaml`, `scripts/codex_agent.py`, `.claude/agents/pcb-verify.md`, `shared/bus/bus.md`
- Test: `scripts/test_bus.py`

**Interfaces:**
- `codex.layout {owner: codex, needs: [layout_in], returns: layout_cmp_json}`. 입력 `kind: layout_in` = `02-PCB/_temp/<부모>/layout/<mpn>_<ref>.yaml` `{mpn, ref, figure: <figures/ 그림 경로>, shot: <pcb_shot.py 캡처 경로>, questions: [{id, text}]}`. 출력 `{answers: [{id, answer: yes|no|unclear, why}]}`.
- `pcb-verify`: `check.kind: figure` 지침마다 Layout Example 그림과 보드 캡처를 나란히 보고 물음 목록에 답하고, `codex.layout`의 답과 다르면 그 지침을 `unknown`으로 두어 사용자에게 올린다(통과시키지 않는다).
- 물음 목록(기본 넷): 입력 캡이 그림과 같은 쪽·같은 순서인가 / 열 패드 비아가 그림처럼 있는가 / 큰 전류 경로가 그림처럼 짧고 넓은가 / 민감 넷이 스위칭 넷과 떨어져 있는가. 지침의 `check.questions`가 있으면 그것을 쓴다.

- [ ] **Step 1: 실패하는 시험.** 가짜 Codex 답으로 `layout_cmp.json`이 생기고, 답이 갈리면 판정 검사(`pcb_verify.py check`)가 그 지침의 `pass`를 받지 않는다.
- [ ] **Step 2~4:** 실패 확인 → 구현 → 통과. **Step 5: 커밋.**

---

## 실행 순서와 멈추는 곳

Task 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8(여기까지 코드·지시문) → 전체 브랜치 검토 → **사용자 확인 뒤 `master` 병합** → Task 9(실제 실행, 사용자 보고) → Task 10.
Task 6·7은 Task 1~5와 파일이 거의 겹치지 않지만 `ds_ref.py`·`guide.md`를 함께 고치므로 차례로 한다.
