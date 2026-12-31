# 근거 묶음 (shared/ds/<주문 품번>/)

회로 검증의 주 근거(정격, 전형 회로, 설계 지침, 계산)를 부품마다 담는다. 데이터시트·응용 노트 PDF와 그림은 커밋하지 않는다.

## 파일
- `extract.yaml` — 표 값(`rows`, `curves`). 형식은 `shared/spice/README.md`와 같다.
- `ref.yaml`·`extract.yaml`의 `mpn`은 묶음 폴더 이름과 같아야 한다. 다르면 문제.
- `ref.yaml` — `mpn`, `documents`(근거 문서, 데이터시트 하나 이상), `searched`(응용 노트를 찾은 방법과 결과), `typical`(전형 회로. 없으면 `[]`와 `typical_none` 사유), `guidelines`(설계 지침: `id`, `class`, `text`, `min|typ|max`+`unit`, `source{doc,page,quote}`).
  - `quote`는 근거를 짚는 짧은 문구(80자 이하). 수치가 있는 항목은 그 숫자가 `quote`에 들어 있어야 한다. 정수 값은 뒤에 `.0`이 붙은 표기에도 맞는다(값 3 ↔ `3.0`). 양수 값은 숫자 경계를 본다(앞이 숫자·소수점이 아니고 뒤가 숫자·`.숫자`가 아님). 단 바로 앞에 `-`가 붙어 있고 그 `-` 앞이 글자·숫자가 아니면(문자열 시작, 공백, `(` 등) 부호로 보고 불일치다(`-5 V`, `(-5 V`, `to -5 V`에 값 5는 안 맞고, `3.3V-5V`, `4.3-5.5`, `2.5 – 5.5 V`의 5·5.5는 맞는다). 음수 값 `-v`는 `-` 다음 공백 0~1개 뒤에 v가 숫자 경계로 있어야 한다(`-5 V`, `(-5 V`, `to -5 V`, `(− 5 V`).
  - `pinmap`(선택): 데이터시트 핀 표 `[{num: "1", name: OUT, page: 3}]`. `num`은 따옴표로 감싼 글자, `num` 중복 금지, `page`는 1 이상 정수(`--pdf`가 있으면 그 PDF 안의 쪽). 패키지 열은 심볼의 패키지와 맞는 것만 옮긴다. `name`에 `/`가 있으면 별칭(`EN/UVLO`)으로 보고 그 가운데 하나와 같으면 일치. 심볼 대조: `python scripts/sch_pin_check.py --symlib <lib.kicad_sym> --symbol <이름> --ref <ref.yaml>` (핀 번호 집합이 같고 번호마다 이름이 같아야 통과).
  - 전형 회로마다 `conditions`(비어 있지 않은 매핑 `{이름: {min?, max?, unit}}`, 숫자, min·max 중 하나 이상) 또는 `conditions_none`(조건이 없는 사유, 글) 중 하나가 필수다. 둘 다 없거나 `conditions: {}`, 글자인 `conditions`는 문제. 조건을 글로 남길 곳은 `conditions_note`(선택).
  - 전형 회로 `pins[]` 항목의 `conditions_apply`(bool, 선택, 기본 `true`). `false`면 조건과 무관한 핀(접지 등)이라 그 핀을 가리키는 R2 항목에 `at`을 요구하지 않고 `outside`도 내지 않는다. bool이 아니면 문제.
  - 전형 회로 `parts[]`의 `derive`(선택): 설정 저항처럼 값을 식·설정 표에서 도출하는 부품에 `{guideline: <지침 id>, expr?}`. 값의 근거는 그 지침(식·표)이고 본문 설계 예·그림 값은 대조용이다. 그림 값이 도출값과 다르면 `value`를 비운다(lint는 `derive`를 검사하지 않는다).
  - `codex`(선택): Codex 독립 대조 기록 `{status: done|failed, date, kept: [{key, note}], note}`. `kept`는 다시 읽어 내 값이 맞다고 확인한 불일치(키는 `ref_diff.json`의 `key`, `note`에 쪽과 근거).
  - 지침의 `stage`(선택): 지침을 쓰는 단계 목록 `sch|mech|place|route`. `mech`·`place`·`route`가 있으면 `check`가 필수다.
  - 지침의 `check`(선택): 확인 방법 `{kind, part_role?: [..], pin?: [..], max?: 수, unit?: mm, why?: 글}`. `kind`는 `near|same_side|order|width|plane|via|keepout|area|figure|manual`. `near`·`same_side`는 `part_role`·`pin`(비어 있지 않은 목록)이, `manual`은 `why`가 필수다.
  - 공유 라이브러리 규칙: 묶음 폴더에 `.pdf`·`.png`·`.jpg`·`.step`·`.stp`·`.wrl` 파일을 두지 않는다(항상 문제). 묶음의 YAML에 프로젝트 경로(`projects/`)를 넣지 않는다(주석 포함, 웹 주소 안의 것은 제외, `--library`에서만 문제).
- `guide.yaml` — 설계 지침을 뽑으며 남기는 문서 목록·절 판정 기록(`guide` 에이전트가 쓴다). `ref.yaml`이 없는 품번(커넥터·스위치 등)은 이 파일만 두고 지침도 여기에 적는다. 검사는 `ds_guide.py lint`.

  ```yaml
  mpn: <품번>                  # 묶음 폴더 이름
  date: "YYYY-MM-DD"
  documents:                   # 제조사 제품 페이지의 기술 문서 전부
    - {id, title, url, kind: datasheet|app_note|evm_guide|design_guide|other, status: used|not_relevant|blocked, why,
       sha256,                              # used일 때
       tried: [{where, result}],            # blocked일 때 필수(1개 이상)
       user: "<날짜> 사용자: 없이 진행"}      # blocked를 닫는 유일한 길
  sections:                    # used 문서의 절마다 한 줄
    - {doc, title, page, end, verdict: guidelines|none, ids: [<지침 id>],
       user: "<날짜> 사용자: 지침 없음 확인"}   # 제목에 layout·pcb·board가 든 절의 none을 닫는 유일한 길 (문구 전체 일치)
  outline: {<doc id>: bookmarks|toc|font|none}   # ds_figure.py outline의 source
  guidelines: []               # ref.yaml이 없는 품번만. 형식은 ref.yaml의 guidelines와 같다
  figures: [{id, doc, page, box: [x0, y0, x1, y1], guideline}]
  changes: [{id, before_hash, after_hash, why}]
  codex: {status: done|failed|pending, req_id, date, only_guide, only_codex, multi, kept: [{guide, codex, note}], note}   # 개수 셋, 남긴 불일치, failed면 note에 사유
  ```
  - `documents`의 `id`는 `ref.yaml`의 `documents` id와 같은 문서면 같게 쓴다. `kind` 목록은 `ref.yaml`의 것과 다른 별도 목록이다.
  - 지침은 한 곳에만 둔다: `ref.yaml`이 있으면 `ref.yaml`의 `guidelines`만 읽고, `guide.yaml`에도 있으면 문제다.
- 회로 쪽 `calc.yaml` — 항목마다 `basis`(`R1` 정격, `R2` 전형 회로, `R3` 설계 지침, `R4` 계산, `R5` 참고 설계)와 `verdict`(`pass|violation|no_basis|info`). `no_basis`(근거 없음)와 `info`(사실 기록)는 통과가 아니며 `note`가 필요하다.
  - `R4`: `names`, `expr`, `compare`(`ge|le`), `limit`, `value`, `limit_value`. `scale`은 10의 거듭제곱(1, 0.001, 1e-9, 1000 …, `log10(scale)`이 정수에 1e-9 안).
    - 이름 없는 식: `expr`·`limit` 각각, 이름마다 값을 1% 키워(0이면 +1) 다시 계산해도 그 식의 결과가 한 번도 안 바뀌면 `unchecked`(문제는 아님). 숫자만 적은 한계(`"10 - 1 - 1 - 1"`, `"1"`, `"0"`), `X*0`, `X - X`가 여기에 걸린다. `max()`·`min()`에서 지는 쪽 이름이나 식에 안 쓴 이름은 걸리지 않는다(2026-12-26, 이름마다 문제를 내던 규칙을 대신함).
    - 식 상수: `expr`·`limit`에 0과 10의 거듭제곱(…, 0.01, 0.1, 1, 10, 100, …)이 아닌 숫자 상수가 하나라도 있으면 `unchecked`(손으로 적은 값이라 근거와 대조되지 않는다. 문제는 아님).
    - `names`의 각 이름은 셋 중 하나:
    - `{mpn, row, col, scale?}` — 추출 줄. `col: typ`이면 `typ`.
    - `{mpn, guideline, field, scale?}` — `ref.yaml` 지침의 `field`(`min|typ|max`) 값. 지침이 없거나 그 칸이 숫자가 아니면 문제. `field: typ`이면 `typ`.
    - `{value, source, kind}` — `kind`는 `circuit|min|max|typ|curve` 필수. `typ`·`curve`면 `typ`과 `unchecked`, `min`·`max`면 `unchecked`, `circuit`은 표시 없음.
    - 이름 가운데 추출 줄·지침 참조가 하나도 없으면 `unchecked`.
  - `R1`: `ref: {mpn, row}` + `observed_source` + 둘 중 하나(숫자가 적힌 R1은 적힌 판정이 무엇이든 다시 판정하며, `verdict`가 `pass|violation`이 아니면 문제). 가리킨 줄의 `table`은 `abs_max`(절대 최대) 또는 `recommended`(권장 동작 조건)여야 한다(숫자·글 모두). 다른 표 줄이면 문제.
    - 숫자: `observed_min`, `observed_max` 중 하나 이상(정격 줄의 단위, `scale` 없음)과 `observed_unit`(필수). `observed_unit`은 줄의 `unit`과 같아야 한다(공백 제거, 대소문자 구분, `µ`·`μ`는 같게). 다르면 문제. 줄의 `min`·`max`가 둘 다 숫자인데 한쪽만 적으면 `unchecked`. 판정을 다시 낸다 — `observed_max`가 있으면 줄의 `max` 칸이 숫자여야 하고 `observed_max <= max`, `observed_min`이 있으면 줄의 `min` 칸이 숫자여야 하고 `observed_min >= min`. 칸이 없으면 문제. 모두 맞으면 `pass`, 아니면 `violation`. 적힌 판정과 다르면 문제. 항목 결과에 `margin`(가장 작은 여유).
    - 글: `observed`(비어 있지 않은 글자) — 다시 판정하지 않고 `unchecked`.
  - `R2`: `ref: {mpn, typical, part|pin}`, `observed`, `observed_source`, `same`(bool 필수). `same: false`이고 `pass`면 `note`.
    - 전형 회로에 `conditions`가 있으면 R2 항목(`no_basis`·`info` 제외)은 `at: {이름: [lo, hi]}`를 그 이름 전부에 대해 적어야 한다(숫자 둘, lo ≤ hi). 빠지면 문제.
    - `at`의 어느 범위든 `conditions`의 min·max를 벗어나면 항목 결과에 `outside: [이름…]`. 그때 `verdict: pass`면 `backed_by: [id…]`(하나 이상) 필수이고, 각 id는 같은 파일에 있는 `basis` R3 또는 R4이면서 도구가 낸 결과 판정이 `pass`인 항목이어야 한다(문제가 있는 항목·자기 자신은 받침이 아니다). 받침 항목들의 `flags`는 받쳐진 R2 항목의 `flags`에 더한다.
  - `R3`: `ref: {mpn, guideline}`, `observed`, `observed_source`.
  - `R5`: `ref`를 생략할 수 있으나 `verdict: pass`면 `ref`나 `note`(참고 설계의 문서·경로)가 있어야 한다. 통과면 항상 `unchecked`.
  - `no_basis`·`info`: `observed` 검사를 건너뛰되 `ref`가 있으면 존재를 확인한다. `info`는 R4에 쓸 수 없다.
  - 항목에 문제가 하나라도 있으면 결과의 `verdict`는 `None`이고 요약의 `검사 실패`에 센다. 항목이 쓰는 묶음(R4 이름의 mpn, `ref.mpn`)에 `lint` 문제가 있어도 그 항목의 문제(`묶음 <mpn>에 문제가 있음`)다.

## 표시 (`flags`, 통과 항목에만 요약에서 센다)
- `typ` — 전형값·곡선 값으로 낸 결과다. 최악 조건이 아니다.
- `unchecked` — 도구가 근거 문서와 대조하지 못한 값(손으로 적은 한계, 글로 적은 관측값, 참고 설계)으로 낸 결과다.

## 명령
```
python scripts/ds_ref.py lint shared/ds/<mpn> [--pdf <문서id>=<pdf>]... [--strict] [--library]
python scripts/ds_ref.py calc <calc.yaml> --ds shared/ds [--json]
python scripts/ds_ref.py calc <calc.yaml> --ds shared/ds --merge <직전 calc.yaml> <calc_delta.yaml>   # 재검증: 직전 판정에 다시 판정한 근거를 얹어 calc.yaml을 쓰고 검사
python scripts/ds_ref.py constraints --blocks <blocks.yaml> --fp <footprints.json> [--ds shared/ds] [--stage place,route] [--json]
python scripts/ds_ref.py diff shared/ds/<mpn> <mpn>.codex_ref.yaml
python scripts/ds_guide.py lint shared/ds/<mpn> [--pdf <문서id>=<pdf>]... [--strict]
```
`ds_guide.py lint`: `guide.yaml`의 문서마다 `status`·`why`, `blocked` 문서의 `tried`와 사용자 답, `used` 문서의 절 판정, 판정한 지침 id의 존재, 제목에 `layout`·`pcb`·`board`가 든 절이 사용자 답(`user`) 없이 `none`인지, `figures`의 `box`를 본다. 지침 형식과 quote는 `ds_ref.py lint`를 그대로 불러 본다. `--pdf`를 주면 sha256, quote, 그 문서의 절(`ds_figure.py outline`)이 모두 `sections`에 있는지도 본다. `used` 문서에 `--pdf`가 없으면 `경고: … PDF 없음`이고 `--strict`면 문제다. 절 목록이 없는 문서(`outline: none`, 글자 없는 스캔 PDF)는 문제가 아니라 `경고: … 절 목록 없음`이고 쪽 단위로 판독한다. 문제가 있으면 종료 1.
`ds_ref.py lint`는 `ref.yaml`·`extract.yaml` 없이 `guide.yaml`만 있는 묶음이면 그 지침과 quote만 본다.
`diff`: Codex가 같은 PDF에서 따로 읽은 값(게시판 주제 `codex.parts_ref`가 쓴 `<mpn>.codex_ref.yaml`)과 묶음을 칸마다 대조한다 — `extract.yaml` 줄의 `min·typ·max·unit`, 지침의 `min·typ·max·unit`, 전형 회로 `conditions`·`parts` 값, `pinmap` 이름. 숫자는 0.1% 안, 단위는 `uF`=`µF`, 핀 이름은 `/` 별칭 중 하나가 같으면 일치. 내 칸이 비었는데 Codex가 값을 낸 것도 불일치다. 종료 1 = 불일치·Codex 미추출 있음. 대조하지 않는 것: quote, 전형 회로 `pins`의 연결, 지침의 글(수치 없는 지침).
`constraints`: 보드 부품(`footprints.json` 묶음의 `refs`)마다 그 품번 묶음의 지침(`ref.yaml`, 없으면 `guide.yaml`) 중 `stage`가 `--stage`와 겹치는 것이 `blocks.yaml`의 블록 `constraints`(`{guideline: "<mpn>/<id>", for: <ref>, hash, …}`)나 `constraints_skip`(`{guideline, for, why}`, why 필수)에 있어야 한다. 없으면 빠진 제약, `hash`(지침의 `text`·`source.quote`·`check` 요약값)가 다르면 낡은 제약, 묶음에 없는 `guideline`은 따로 알린다. 제약의 `kind`가 지침의 `check.kind`와 다르거나, 지침에 `check.why`가 있는데 `why`가 그대로가 아니거나, `near`의 `max_mm`이 허용 값(`check.max`, 없으면 `shared/pcb/place_limits.yaml`의 `near_max` 또는 `basis: PCB-G01c`일 때만 20)이 아니면 어긋난 제약(`mismatch`)이다. 넷 중 하나라도 있으면 종료 1. 묶음 없는 품번은 알리기만 한다. 제약에 적을 `hash`는 `--json`의 `hashes`(`{"<mpn>/<id>": 값}`)나 글 출력의 `missing`·`stale` 줄 끝에서 얻는다.
종료 코드: 0 정상(위반·근거 없음 판정이 있어도 0), 1 형식·대조 문제, 2 사용법·파일 없음.
`calc` 요약 줄: `통과 N (도구 재판정 T, 약한 근거 M: 전형·곡선 a, 대조 안 됨 b), 위반 N, 근거 없음 N, 사실 기록 N, 검사 실패 N`. `도구 재판정`(`pass_tool`)은 통과 가운데 도구가 판정을 다시 낸 것(R4, 숫자 R1)의 수다. 항목 줄 끝의 ` [typ,unchecked]`가 표시다.

## 도구가 확인하는 것
- 필수 키·형·id 유일·목록 값, `--pdf`를 준 문서의 sha256과 quote가 그 쪽에 실제로 있는지, 수치가 quote에 있는지(`--pdf` 없는 문서의 quote는 `미확인 quote N개`로 센다. `--strict`면 그것도 문제).
- quote 대조는 글자를 정규화해서 한다: NFKC(µ/μ 같은 글자), 하이픈류(U+2010, U+2011, U+00AD, U+2013, U+2212)를 `-`로, 글자 바로 뒤 `-`의 뒤 공백 제거(줄 끝 하이픈 `junction-to- ambient`. 숫자·공백 뒤의 `-`는 그대로), 공백 접기, 소문자.
- 식을 다시 계산해 적힌 값·판정과 대조, 추출 줄·지침·전형 회로 `ref`의 존재, 이름이 결과에 영향을 주지 않는 식·식의 손 상수(`unchecked`), `scale`이 10의 거듭제곱인지.
- R1 숫자 관측값을 정격·권장 표 줄의 min·max와 비교해 판정을 다시 낸다(단위 일치, 한쪽만이면 `unchecked`).
- 묶음의 `mpn`이 폴더 이름과 같은지, 전형 회로마다 `conditions` 또는 `conditions_none`이 있는지.
- 전형 회로 조건 밖의 R2 통과에 같은 파일의 R3·R4 통과 항목이 받쳐 주는지.
- `calc`는 항목이 쓰는 묶음마다 `lint`를 돌려 문제를 `묶음 <mpn>: …`으로 내고, 그 묶음을 쓰는 항목을 검사 실패로 센다.

## 도구가 확인하지 못하는 것
- 회로가 전형 회로와 같은지(`same`은 사람이 적는다).
- `at`에 적은 회로 조건이 실제 회로와 맞는지.
- 지침을 문서에서 빠짐없이 뽑았는지.
- 고른 코너가 최악인지(`typ` 표시는 사람이 볼 곳을 알려 줄 뿐이다).
- 글로 적은 R1 관측값, R2·R3 판정 자체 — 가리킨 근거가 있는지만 본다(`backed_by` 항목이 그 조건을 실제로 다루는지도 보지 않는다).
- quote의 뜻이 `text`·수치와 맞는지(문구가 쪽에 있는지만 본다).
- `kind` 선택의 정직성 — 데이터시트 값을 `kind: circuit`으로 적으면 표시가 사라진다. 독립 대조 대상이다.
- `conditions_apply: false` 표시가 맞는지(정말 조건과 무관한 핀인지).
- R4에는 `no_basis`를 적을 수 없다(식은 늘 다시 판정된다). 계산할 근거가 없으면 R1·R3 항목으로 적는다.
- 공백이 낀 마이너스(`− 5 V`)에서는 양수 5가 맞는다(부호로 보지 않는다).
- R2·R3 통과는 사람 판정이다 — 요약의 `도구 재판정` 수에 들어가지 않는다.
- 수치의 부호는 확실히 가르지 못한다(음수 값 -5는 범위 표기 `3.3V-5V`에도 맞고, 앞은 띄우고 뒤는 붙인 범위 `2.5 -5.5`의 5.5는 불일치로 나온다) — 부호가 틀린 지침은 독립 대조로 잡는다.

## 에이전트용 작성 규칙
- `kind: circuit`은 회로도·요구사항 값에만 쓴다. 다른 부품의 데이터시트 값은 그 부품 묶음의 줄(`{mpn, row, col}`)을 쓰고, 묶음이 없으면 `min|max|typ`.
- `at`은 회로의 최악 범위를 적는다. 미정이면 권장 범위 전체이고, 전형 조건 안으로 좁히지 않는다.
- R1은 가능한 한 숫자로 양쪽(`observed_min`·`observed_max`) 다 적는다. 글은 상대 한계(`VIN + 0.3` 같은)에만.
- 같은 사실 하나에는 위반 하나만 센다(다른 항목은 note에 그 id를 가리킨다).
- 받침(`backed_by`)은 그 핀의 그 조건을 실제로 다루는 항목만 단다.
