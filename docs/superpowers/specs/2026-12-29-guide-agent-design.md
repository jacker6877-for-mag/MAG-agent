# 설계 지침 에이전트(guide) 설계

- 날짜: 2026-12-29
- 상태: 초안 (사용자 승인 전)
- 브랜치: `guide-core`

## 1. 왜 만드는가

데이터시트와 제조사 설계 문서의 지침(회로 지침, Layout Guidelines, Layout Example)은 회로·PCB 설계의 기반인데, 지금은 PCB 쪽에 전달되지 않는다.

2026-12-29에 확인한 사실:

| # | 빠지는 곳 | 확인한 사실 |
|---|---|---|
| 1 | PCB 설계·검증이 근거 묶음을 읽지 않음 | BQ25185 레이아웃 지침이 `shared/ds/BQ25185DLHR/ref.yaml`에 있는데 최신 PCB 판정(interview-test `R-20261227-0037`)에 0개. 같은 판정이 ES8311 p4·OPA2320 p28 지침은 다뤘지만(에이전트가 PDF를 직접 찾아 읽음) 그중 둘은 사용자 사유로 닫힘. 어느 부품의 지침을 볼지 정해진 것이 없음 |
| 2 | 지침을 빠짐없이 뽑았는지 확인하는 장치가 없음 | `shared/ds/README.md`가 "도구가 확인하지 못하는 것"에 적어 둠. 레이아웃 지침은 전용 분류가 없고(`rail`·`protection` 등에 섞임) id 이름도 제각각이라 몇 개인지 셀 수도 없음. 배치·배선 문구가 든 지침이 없는 묶음은 SK6812 하나 |
| 3 | Codex 독립 대조가 글로 된 지침을 건너뜀 | `ds_ref.py diff`는 숫자 칸만 대조. 레이아웃 지침은 대부분 글 |
| 4 | 데이터시트 밖 문서 조사가 약함 | 마이크 IM73A135의 응용 노트 AN558은 로그인에 막혀 "사용자 수락" 사유로 닫음 |
| 5 | Layout Example 그림이 저장되지 않음 | 어디에도 없음 |
| 6 | PCB 설계의 지침 지시는 한 줄이고 검사 대상이 아님 | `.claude/agents/pcb.md` 4단계 "있으면 따른다" |

회로 쪽은 이미 연결되어 있다. `sch_verdict.py`가 보드에 있는 부품의 묶음마다 지침 id를 전부 꺼내 판정 또는 건너뛴 사유가 있는지 확인한다. PCB 쪽에는 이 검사가 없다.

## 2. 목표와 목표가 아닌 것

목표
1. 승인된 부품마다 제조사 문서 전부에서 지침을 빠짐없이 뽑고, 독립 판독 둘(guide, Codex)을 대조해 신뢰할 수 있는 지침 목록을 만든다.
2. 지침을 **설계 단계의 제약**으로 넣는다. 설계 에이전트가 부품을 놓기 전에 받고, 블록을 놓을 때마다 자체 검사로 바로 고친다.
3. 검증은 설계자가 통과시킨 것을 독립으로 다시 재는 재확인이 된다. 검증에서 지침 위반이 새로 나오지 않는 것이 정상이다.
4. 면적이 필요한 지침은 보드 크기를 정하는 기구 인터페이스 단계에도 전달한다.

목표가 아닌 것
- 후보 탐색 단계(`parts.select`·`parts.verify`)는 바꾸지 않는다. 지침 추출 대상은 승인된 부품뿐이다.
- 평가 보드의 설계 파일(거버·보드 파일)을 받아 참고 배치로 쓰는 일은 하지 않는다.
- 펌웨어·BOM 에이전트는 다루지 않는다.
- 일반 설계 이론서(EMC 교재 등)는 조사 범위가 아니다. 그것은 `rules/pcb-emc-rules.md`가 맡는다.

피해야 할 결과 (동작해도 실패로 보는 것)
- 지침이 파일로만 쌓이고 설계 에이전트가 읽지 않는 것.
- 배치가 끝난 뒤 검증에서 지침 위반이 처음 드러나 주변 부품까지 다시 옮기는 것.
- 못 구한 문서나 숫자 없는 지침을 사유 한 줄로 조용히 닫는 것.

## 3. 검토한 방식

| 방식 | 내용 | 장단 |
|---|---|---|
| A. 전담 에이전트 `guide` 신설 (선택) | 부품 승인 뒤 한 번 돌아 지침을 확정하고 네 설계·검증 에이전트와 기구가 같은 목록을 씀 | 판독자가 묶음을 쓴 `parts`와 다름. effort를 high로 둘 수 있음. 에이전트·주제가 하나씩 늘어남 |
| B. `parts` 에이전트 확장 | `parts.ref`에 절 단위 판독과 글 지침 대조를 넣음 | 변경이 가장 적음. 같은 에이전트가 자기 결과를 다시 봄. `parts`는 effort medium이고 지시문이 이미 김 |
| C. 검증 에이전트가 매번 재판독 | `sch-verify`·`pcb-verify`가 검증 때마다 문서를 읽음 | 설계와 독립. 설계 단계에 지침이 전달되지 않아 재작업이 가장 큼 |

사용자가 고른 것: **A + 설계 우선 연결**. 사용자 결정 (2026-12-29):
- 조사 범위는 제조사 문서 전부(데이터시트, 응용 노트, 평가 보드 설명서, 하드웨어 설계 지침서).
- 숫자 없는 지침의 판정은 "기본 기준값 + 실측"과 "Layout Example 그림 비교"를 함께 쓴다.
- 추출 대상은 확정(승인)된 부품이어야 한다.
- 지침은 설계 단계에서 처음부터 따르게 한다. 검증에서 수정 요청이 오는 구조는 작업량을 늘린다.
- 면적 지침은 기구 단계에도 전달한다.

## 4. 흐름

```
게이트 1 (부품 승인)
  └ parts_ref   (parts)   표 값·전형 회로·핀                       ← 지침 작성만 뺌
       └ guide  (guide)   문서 조사 → 절 단위 판독 → Codex 독립 판독 → 대조 → 도구 검사
            ├ interface  (mech)  면적 지침 → 금지 영역·보드 크기
            ├ schematic  (sch)   회로 지침 반영 + 레이아웃 지침을 부품 번호에 묶어 배치 제약으로 기록
            │     └ sch-verify   지금과 같음 + 제약 누락 확인
            └ pcb        (pcb)   배치 전: 계획이 제약을 다 다루는지 확인
                                 배치 중: 블록마다 자체 검사가 제약을 잼
                                 배선 전·중: 배선 제약을 같은 방식으로
                  └ pcb-verify   독립 재측정 + Layout Example 그림 비교(Codex와 따로)
```

파이프라인(`shared/bus/pipeline.yaml`) 변경:
- 새 단계 `guide: {owner: guide, needs: [parts_ref], gives: [guide]}`.
- `interface`, `schematic`, `pcb`의 `needs`에 `guide`를 더한다.
- `interface`는 지금 `parts_ref`와 나란히 도는데, 이제 `guide`를 기다린다. 기구 인터페이스 시작이 그만큼 늦어진다(부품 수에 비례). 이 비용은 보드 크기를 지침 없이 정했다가 다시 정하는 비용보다 작다고 본다.

## 5. guide 에이전트

### 5.1 등록
- 게시판 에이전트 `guide`. 모델 opus, effort high.
- 주제 `guide.extract`(파이프라인 단계 `stage.guide`와 같게 처리), `guide.revise`(지침 수정 요청).
- 하위 요청 주제 `codex.guide`(Codex 독립 판독).
- 도구: Read, Write, Grep, Glob, WebSearch, WebFetch, Bash(`ds_figure.py`, `ds_ref.py`, `ds_guide.py`(신설), `agent-browser`, `bus.py stage`).
- 쓰는 곳: `shared/ds/<품번>/`, 프로젝트의 `02-PCB/05-Datasheet/<품번>/`(받은 문서), `02-PCB/_temp/<req_id>/`, 결과 JSON.

### 5.2 대상
- goal에 품번이 있으면 그것. 없으면 `parts_verified_*.yaml`에서 `approval.decision: approved`인 부품 **전부**.
- 지금 `parts.ref`가 건너뛰는 커넥터·스위치·안테나·수동 소자 중 제조사 문서에 배치·배선 지침이 있는 부품도 대상이다(예: 인코더 EC21A의 배선 금지 영역). 2패드 저항·캐패시터·비드는 묶어서 "지침 없음"으로 기록한다.
- `parts.ref`가 묶음을 만들지 않은 부품은 `guide`가 `guide.yaml`만 만든다.

### 5.3 순서
1. **문서 조사.** 제조사 제품 페이지의 기술 문서 목록을 전부 적는다. 문서마다 `{title, url, kind(datasheet|app_note|evm_guide|design_guide|other), status(used|not_relevant|blocked), why}`. `blocked`(로그인·유료·끊긴 링크)는 사유로 닫지 않는다. 사용자에게 파일을 요청하는 질문을 결과에 싣고, 그 부품은 `open_docs`가 남은 채로 다음 단계에 넘긴다(게이트 보고서에 표시).
2. **절 단위 판독.** 문서마다 절 목록을 만들고(새 기능이다 — 지금 `ds_figure.py`의 `sections`는 표준 표 절 8개만 찾고 Layout 절은 찾지 않는다. PDF 책갈피, 목차 쪽, 제목 글꼴 순으로 뽑는다), 처음부터 끝까지 절마다 판정을 적는다: `지침 있음`(지침 id 목록) 또는 `없음`. 키워드 검색으로 대신하지 않는다. 그림 캡션, 핀 기능 표의 설명 칸, 각주도 판독 대상이다.
3. **지침 기록.** 지침 한 줄의 형식은 6절.
4. **Layout Example 그림.** 그림이 있으면 `ds_figure.py crop`으로 잘라 프로젝트의 `02-PCB/05-Datasheet/<품번>/figures/`에 둔다(지금 도구는 이 경로에 쓰지 못하므로 쓰기 허용 경로에 더한다). 묶음에는 `{doc, page, box}`를 적어 다른 프로젝트에서 같은 그림을 다시 만들 수 있게 한다. PDF·그림은 지금처럼 커밋하지 않는다.
5. **도구 검사.** `python scripts/ds_guide.py lint shared/ds/<품번> --pdf …` 종료 0까지.
6. **Codex 독립 판독.** 부품마다 `codex.guide` 하위 요청. Codex는 같은 PDF와 절 목록만 받고(내 지침은 받지 않는다) 절마다 지침을 따로 뽑는다.
7. **대조.** `ds_guide.py diff`가 두 목록을 문서·쪽·인용문 겹침으로 짝짓는다. 한쪽만 찾은 지침, 분류·수치·답할 단계가 다른 지침은 그 쪽을 다시 열어 정한다. Codex 값은 믿지 않는다. 남긴 불일치는 사유와 함께 기록하고 결과에 불일치 표를 싣는다.
8. **출력.** 프로젝트 목록 `02-PCB/05-Datasheet/guide.yaml`(부품마다 지침 수, 불일치 수, `open_docs`), 면적 지침 목록, 결과 JSON.

### 5.4 수정 요청 (`guide.revise`)
설계·검증 에이전트가 지침이 틀렸거나, 모호하거나, 문서에 있는데 목록에 없다고 보면 품번·쪽·문구를 적어 올린다. `guide`는 그 쪽을 다시 읽어 고치고(Codex 재판독 포함), 바뀐 지침 id 목록을 낸다. 지침을 어기고 싶다는 요청은 받지 않는다(그것은 사용자 사유로 닫는다, 7.4절).

## 6. 지침의 형식

지금의 `ref.yaml` `guidelines` 줄(`id, class, text, min|typ|max, unit, source{doc,page,quote}`)에 칸을 더한다.

```yaml
- id: layout_caps_close
  class: layout              # 새 분류. 기존 9가지(rail, setting, …)는 그대로
  text: "IN·SYS·BAT 캐패시터를 소자에 최대한 가깝게"
  source: {doc: ds, page: 23, quote: "the capacitor from BAT to GND must be placed as close as possible to the device"}
  stage: [place]             # 답할 단계: sch | mech | place | route
  check:                     # 재는 방법. 숫자로 못 재면 kind: figure 또는 manual
    kind: near               # near | same_side | order | width | plane | via | keepout | area | figure | manual
    part_role: [CIN, CSYS, CBAT]   # 전형 회로 parts의 이름
    pin: [IN, SYS, BAT]
    limit: {from: default, rule: PCB-G01}   # 문서에 숫자가 있으면 {from: doc, max: 2.0, unit: mm}
  figure: {doc: ds, page: 23, box: [x0, y0, x1, y1]}   # 있을 때만. 그림 파일은 프로젝트 05-Datasheet/<품번>/figures/
```

- `class: layout`은 내용으로 정한다(부품 위치, 배선, 접지면, 비아, 금지 영역을 말하는 지침). 기존 지침을 옮길 때 id 이름으로 고르지 않는다.
- `stage`가 여럿일 수 있다(예: 안테나 금지 영역은 `mech`와 `place`).
- `check.kind: manual`은 마지막 수단이다. 쓰면 `why`가 필요하고, 결과 요약에 개수를 적는다.
- 소유: `guidelines`, `searched`(문서 조사), 전형 회로 부품의 `derive`(지침으로 값을 도출하는 연결)는 `guide`가 쓴다. `parts.ref`는 `extract.yaml`과 `ref.yaml`의 `documents`·`typical`·핀을 쓴다. 두 에이전트는 차례로 돌므로 같은 파일을 동시에 쓰지 않는다.
- 절 판독 기록(문서마다 절 목록과 판정), Codex 대조 결과는 `shared/ds/<품번>/guide.yaml`에 둔다.

### 6.1 기본 기준값 (사용자 규칙 초안 — 승인 필요)

문서에 숫자가 없는 지침은 아래 기본값으로 잰다. 값은 사용자 규칙(L2)이며 `rules/`에 `PCB-G` 계열로 둔다. 아래 숫자는 **초안**이고 사용자가 정한다.

| ID | 지침 유형 | 재는 것 | 초안 |
|---|---|---|---|
| PCB-G01 | 디커플링·입출력 캡을 핀에 가깝게 | 캡 패드–핀 패드 직선거리 | 2.0 mm 이내, 같은 면 (지금 `PL-NEAR`의 `near_max` 2.0과 같음) |
| PCB-G02 | 설정 저항·피드백 부품을 핀에 가깝게 | 부품 패드–핀 패드 직선거리 | 3.0 mm 이내 |
| PCB-G03 | 열 패드·GND 핀을 접지면에 | 열 패드의 GND 비아 수 | 데이터시트 랜드 패턴의 비아 수, 없으면 2개 이상 |
| PCB-G04 | 대전류 경로를 굵게 | 최소 선폭 | 기존 `PCB-S03`(IPC-2221) 값 |
| PCB-G05 | 보호 소자를 커넥터 가까이 | 보호 소자 패드–커넥터 핀 패드 직선거리 | 5.0 mm 이내, 보호 소자가 IC보다 먼저 |
| PCB-G06 | 민감 노드 아래·옆 배선 금지 | 금지 영역 안의 다른 넷 배선 | 0 |
| PCB-G07 | 보드 면적 여유 | 부품·금지 영역 면적 합계 ÷ 보드에서 쓸 수 있는 면적 | 미정 (사용자 결정) |

"가깝게"는 배치·배선·검증 모두 **패드 중심 사이 직선거리**로 잰다(지금 `PL-NEAR`와 같은 방법). 배치 때 통과한 것이 배선 뒤에 떨어지지 않게 하기 위해서다. 실제 배선 길이는 판정하지 않고 값만 적는다.

초안의 3.0·5.0 mm는 출처 없는 제안이다(2.0은 기존 `near_max`). 승인 전에 사용자의 기존 보드(Node ver2.0·IoT Hub·Dock)에서 같은 거리를 재서 근거로 붙인다.

## 7. 네 에이전트·기구와의 연결

원칙: 지침은 **설계자의 입력이자 자체 검사 항목**이다. 검증은 같은 것을 독립으로 다시 잰다.

### 7.1 회로 설계 (`sch`)
- 회로 지침(`stage: sch`)은 지금처럼 시트 계획과 계산에 반영한다.
- 레이아웃 지침(`stage: place|route`)을 **부품 번호에 묶는다.** 회로도에서만 "CBAT = C203, BAT 핀 = U201.5"를 알 수 있기 때문이다. `blocks.yaml`의 블록에 제약을 적는다:
  ```yaml
  constraints:
    - {guideline: BQ25185DLHR/layout_caps_close, kind: near, part: C203, near: U201.5, max_mm: 2.0, side: same}
  ```
  지금의 `place_near`(`{part, near, why}`)는 그대로 두고, 지침에서 온 것은 `constraints`에 근거 id와 숫자를 함께 적는다.
- `sch_check.py`(또는 `sch_verdict.py check`)가 확인: 보드에 있는 부품의 `stage: place|route` 지침마다 `constraints`에 한 줄 이상 있거나 `skip`에 사유가 있다.

### 7.2 기구 인터페이스 (`mech`)
- `guide`가 낸 면적 지침 목록(`check.kind: keepout|area`, 부품 기준 상대 치수)을 `mech.interface`가 읽어 `interface.yaml`의 `keepouts`와 보드 크기에 반영한다.
- 기구가 위치를 고정하는 부품(안테나, 커넥터, 스위치)의 금지 영역은 `keepouts`에 보드 좌표로 옮긴다. 위치가 아직 없는 부품(IC)은 금지 영역·Layout Example이 요구하는 면적을 더해 보드에서 쓸 수 있는 면적과 견준다(`PCB-G07`).
- 반영 여부를 지침 id마다 `interface.yaml`에 적고 `check_interface.py`가 빠진 id와 면적 여유를 잡는다.

### 7.3 PCB 설계 (`pcb`)
- **배치 전.** `placement.yaml`의 덩어리마다 그 블록의 제약 id를 `guides: [...]`로 적는다. `pcb_place.py apply`는 `blocks.yaml`의 `stage: place` 제약 가운데 계획에 없는 id가 있으면 부품을 놓지 않고 멈춘다.
- **배치 중.** `pcb_place.py check`가 제약을 잰다. 새 항목 `PL-GUIDE`(L2). 지금의 적용·검사 반복(최대 8회) 안에서 블록 단위로 고친다. Layout Example 그림이 있는 블록은 `why`를 쓰기 전에 그림을 Read로 보고, 놓은 뒤 7.4의 그림 비교 물음에 스스로 답해 `placement.yaml`에 적는다(검증에서 처음 묻지 않게 한다).
- **배선.** `stage: route` 제약(선폭, 접지면, 비아, 금지 영역)은 `routing.yaml`에 id를 적고, 배선 자체 검사(`pcb_verify.py emc`, `pcb`에 이미 허용됨)가 잰다.
- 못 지키는 제약은 고치는 것이 먼저다. 지침끼리 또는 기구 고정 위치와 부딪혀 못 지키면 `deviations`에 `{id: PCB-LAYOUT-GUIDE, target: <지침 id>, reason}`을 적고 **사용자 승인 질문**을 올린다. 사용자 사유(`사용자 수락`으로 시작) 없이는 통과하지 않는다.

### 7.4 PCB 검증 (`pcb-verify`)
- `pcb_place.py check`와 배선 측정을 독립으로 다시 돌려 `PL-GUIDE`와 배선 제약을 판정 항목으로 낸다(`kind: critical`, 근거는 지침의 문서·쪽).
- **그림 비교.** Layout Example 그림이 있는 블록은 보드의 그 부분을 캡처해 그림과 견준다. 정해진 물음(같은 면인가, 전류 경로 순서가 같은가, 캡이 핀 바로 옆인가, 접지 비아 위치가 같은가)에 `pcb-verify`와 Codex(`codex.layout`)가 따로 답한다. 둘 다 "다르다"면 fail, 둘 다 "같다"면 pass, 둘이 갈리면 `unknown`으로 두고 불일치 표와 그림·캡처를 붙여 사용자에게 묻는다. 숫자 판정이 fail이면 그림 판정과 무관하게 fail.
- `pcb_verify.py check`가 확인: 보드에 있는 부품의 `stage: place|route` 지침 id마다 판정 항목 또는 사용자 사유가 있다. 없으면 실패(회로 쪽 `sch_verdict.py`와 같은 방식).
- 검증에서 지침 위반이 새로 나오면 판정과 별개로 "설계 자체 검사가 놓침"으로 `notes`에 적는다. 이것은 도구 결함 목록이 된다.

### 7.5 회로 검증 (`sch-verify`)
지금과 같다. `constraints` 누락 확인(7.1)이 더해진다.

### 7.6 지침이 뒤늦게 생기거나 바뀔 때
- **회로 설계 중 추가된 부품**(`parts_needed.yaml` → `parts_2`에서 승인): `parts_2` 뒤 메인이 새 품번만 `guide.extract`로 올린다. 새 레이아웃 지침이 나오면 `sch.revise`(범위: `constraints`만)로 `blocks.yaml`에 제약을 더한 뒤 `pcb`가 시작한다. `pcb`의 `needs`는 이 두 번째 `guide`까지 기다린다.
- **`guide.revise`로 지침이 바뀜**: `pcb`는 `blocks.yaml`을 쓸 수 없으므로 같은 길(`sch.revise`, 범위 `constraints`)로 제약을 고친다. 바뀐 제약에 닿는 블록만 다시 배치한다.
- **부품 교체**: 바뀐 품번에 `parts.ref` → `guide.extract` → `sch.revise`.

### 7.7 못 구한 문서
`status: blocked` 문서가 있으면 `guide`는 `needs_approval`로 멈추고 승인 카드를 올린다(게시판에서 질문이 뜨는 길은 이것뿐이다). 카드에는 문서 제목·URL·막힌 사유를 싣고, 사용자는 파일을 주거나 "없이 진행"을 고른다. "없이 진행"은 사용자 사유로 문서 목록에 남는다. 배치 뒤에 문서가 와서 다시 배치하는 일을 막기 위해 설계 전에 멈춘다.

## 8. 도구 검사 (`scripts/ds_guide.py`, 모델 없음)

- `lint`: ① 문서 목록의 모든 문서에 `status`와 사유 ② `used` 문서의 모든 절에 판정 ③ 인용문이 그 쪽 글에 실제로 있음(`ds_ref.py lint`의 기존 방식) ④ 제목에 Layout·PCB·Board가 들어간 절이 `없음`이면 문제 ⑤ `class: layout` 지침마다 `stage`·`check` ⑥ `figure` 파일이 있음 ⑦ `check.kind: manual`에 `why`.
- `diff`: guide와 Codex의 지침 목록 대조(5.3의 7).
- `constraints`: 묶음의 지침과 `blocks.yaml`·`interface.yaml`·`placement.yaml`·판정 파일을 대조해 빠진 id를 낸다. 7절의 각 검사가 이 함수를 부른다.

도구가 확인하지 못하는 것: 절 안에서 지침 문장을 다 뽑았는지(그래서 독립 판독 둘을 대조한다), 인용문의 뜻이 `text`와 맞는지, 그림 비교의 옳고 그름.

## 9. 기존 자료

- 근거 묶음 16개는 `guide.extract`로 다시 돌린다. 기존 `guidelines`는 지우지 않고 `guide`의 판독·Codex 판독과 함께 세 목록으로 대조한다.
- interview-test의 현재 보드에 `pcb_place.py check`의 `PL-GUIDE`를 돌려 지금 어긴 지침 목록을 낸다(기준선). 보드를 고칠지는 사용자가 정한다.

## 10. 성공 기준

1. BQ25185, TPS26621, MAX98357A 세 부품에서 사용자가 데이터시트 Layout 절을 직접 읽어 꼽은 지침이 `guide` 결과에 전부 있다.
2. 묶음에서 지침 하나를 일부러 지우면 `lint` 또는 `diff`가 잡는다. `blocks.yaml`에서 제약 하나를 지우면 배치가 시작되지 않는다.
3. interview-test를 새 흐름으로 다시 배치했을 때, `pcb-verify`가 새로 찾는 지침 위반이 0건이다(사용자 사유로 닫은 것, 그림 비교에서 판독이 갈려 사용자에게 물은 것 제외).
4. 못 구한 문서가 사유로 닫히지 않고 사용자 질문으로 올라온다.

## 11. 한계 (해결되지 않는 것)

1. 숫자로 바꿀 수 없는 지침("아날로그와 디지털을 분리")은 자체 검사가 못 잡는다. 그림 비교에서 검증과 설계의 해석이 다르면 재작업이 생긴다. 기본 기준값 표를 넓혀 줄인다.
2. 지침끼리, 또는 기구 고정 위치와 부딪히는 경우는 배치 중에 드러나지만 조정과 사용자 사유가 필요하다.
3. 부품 교체나 지침 수정(`guide.revise`)이 늦게 일어나면 그 부품 주변은 다시 배치한다.
4. 독립 판독 둘이 같은 문장을 함께 놓치면 잡지 못한다.

## 12. 구현하는 쪽에 맡기는 것

- `guide.yaml`과 `ref.yaml` 사이의 칸 배치 세부, `ds_guide.py`를 새 파일로 둘지 `ds_ref.py`에 넣을지.
- `figures/` 그림의 커밋 여부(지금 규칙은 PDF·그림을 커밋하지 않음). 커밋하지 않으면 필요할 때 `crop` 좌표로 다시 만든다.
- `check.kind`별 측정 구현 순서. 먼저 `near`·`same_side`·`keepout`·`width`, 나머지는 `manual`로 시작해 차례로 옮긴다.
- 그림 비교 물음 목록의 문구, `codex.layout` 입력 형식.
- 만드는 순서(제안): ① 지침 형식·`ds_guide.py lint` ② `guide` 에이전트·`codex.guide`·`diff` ③ 기존 묶음 재실행 ④ `sch`의 `constraints` ⑤ `pcb`의 계획 확인·`PL-GUIDE` ⑥ `pcb-verify` 판정·그림 비교 ⑦ 기구 전달 ⑧ 파이프라인 변경.

## 13. 아직 모르는 것

- 기본 기준값 초안의 숫자(6.1). 사용자 보드 실측 뒤 승인받는다.
- 절 단위 판독의 부품당 시간과 사용량. 첫 세 부품 실행에서 잰다.
- 기존 묶음에서 빠진 지침이 얼마나 되는지. 재실행의 세 목록 대조에서 드러난다.
- 면적 여유 기준(`PCB-G07`)과 Layout Example에서 면적을 읽는 방법.
