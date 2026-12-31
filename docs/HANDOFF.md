# HANDOFF — claude.ai 대화에서 Claude Code로 이관

> 이전 기록 전체는 `docs/handoff-archive/HANDOFF-2026-12-26.md`에 있다. 아래 (L123) 표기는 그 파일의 줄 번호다. 갱신: 2026-12-27.
> Claude Code 세션은 이 문서와 `docs/architecture.md`를 기준으로 이어서 작업한다.

## 1. 지금까지의 흐름
1. 멀티 에이전트 구조 결정: 메인 감독 에이전트가 Task를 서브에이전트에 분배하고, 검증된 결과를 받아 통합.
2. 하네스 설계 질문 리스트(A~J) 작성 → 사용자 답변 및 아키텍처 초안 수령 (`harness-questions-answered.md`).
3. 검토 v0.2 → 사용자 결정 반영 v0.3 → 실행 환경 결정 v0.4 → 에이전트 간 통신 게시판 v0.5 (`architecture.md`).

## 2. 확정된 결정
- 규칙 우선순위: **DFM(Hard) > 사용자 개발 관점(Soft)**. Soft 규칙은 사용하며 피드백으로 수정.
- 기구: 3D프린터로 확인 → 사출. 구배 등은 금형 업체가 변경 → 에이전트는 구배 설계 안 함.
- Fusion 360: STEP만 출력. 특정 요청 시에만 구속 없는 히스토리 모델로 변환.
- 회로: 전원 **레일당** 벌크 캡 3개 이상.
- PCB: GND Pour Outline 이격 **0.3mm 이상**. 규칙 6번(종단 Top/횡단 Bottom) 우선 → 1번(레이어 변경 최소화).
- 서브에이전트 출력: md 필수 아님. 대시보드가 현황·결과물·검증 데이터를 보여줄 수 있으면 됨 → 공통 JSON(`schemas/agent-result.schema.json`).
- 실행 환경: Claude Code CLI. **Claude Agent SDK 미사용.**
- 대시보드: 로컬 PC를 서버로 사용, 외부 접속은 DDNS + **포트 8443 하나 개방, HTTPS(자체 서명) + 로그인**(사용자 결정 2026-12-17, 이전의 'VPN 경유·포트 개방 금지'를 바꿈). 읽기 전용, 자유 입력 명령창 없음.
- 승인: Task 경계에서 `needs_approval`로 종료 → 사용자 선택 → `--resume`으로 재개.

- **제조사 원본은 git에 올리지 않는다 (2026-12-29, 사용자 결정)**: 저장소가 공개라 재배포할 수 없는 파일을 뺀다. `shared/mech/parts/*/_vendor/`(10개 파일)를 `master`에서 추적 해제하고 `.gitignore`에 넣었다(478d5a0). 파일은 주 체크아웃에 그대로 있다. **다른 워크트리·브랜치가 `master`를 병합하면 그 폴더의 `_vendor/`가 지워지니**, 필요하면 주 체크아웃에서 복사한다. 과거 커밋에는 남아 있다(기록에서 지우기는 강제 push가 필요해 하지 않음). 남은 확인: `_vendor` 밖 부품 STEP 22개와 `shared/mech/reference` 그림 4장의 출처.

- **공개용 README·라이선스·개인정보 (2026-12-29, 사용자 요청)**: `README.md`(영어)·`README.ko.md`(한국어) 두 판, 바꾸면 함께 고친다. 상세는 `docs/reference.ko.md`. 라이선스 MIT(`LICENSE`·`NOTICE.md`). 추적 파일에서 DDNS 주소·PC 계정 이름을 뺐다. 근거·경과: 보관 파일 끝 "2026-12-29 공개 준비"

## 3. 미정 항목
- 부품 자동 대체 허용 범위 (결정 전까지 모든 대체는 승인 필요)
- 형상관리: 에이전트 vs 하네스 (추천: 기본 하네스 자동 커밋, 판단 필요 시에만 에이전트)
- 충돌 우선순위 (제안: 안전 > DFM > 기구 기능 > 디자인 > 단가)
- PART-S01에 "재고 충분 + JLCPCB Basic 우선" 추가 여부

## 4. 현재 단계 (2026-12-29, PR #17 병합 3688b56)
| 에이전트 | 상태 · 병합 | 핵심 한계 |
|---|---|---|
| 요구사항 | 완료 11-28, `interview-test` spec v3(계약 v6) 승인 12-26 | 스킬 4단계(`functions[]` 초안 → 승인 표)는 실측함. 새 인터뷰 전체를 v6으로 돌려 본 적은 없음 |
| 버스 | 완료 11-30 | 같은 프로젝트에 `bus.py run` 하나만(잠금), `--once` 중 다른 주제 요청은 `unhandled` (L145, L326), `--once`는 60분에서 멈춤(이어받기 됨) |
| 부품 parts | 실측 5차 완료, master af8ccda (12-04). 12-27 근거 묶음 확장 병합 | 근거 묶음 16개(승인 IC·모듈·마이크·LED), `stage.parts_ref`·5개 동시 요청은 시험 프로젝트에서만 확인 |
| 기구 mech | PR #1·#2(12-11), #3(12-12), #4(12-15), 12-23 bde9e43 | Fusion에 사용자 문서가 열려 있으면 러너 멈춤(L91), 간섭 검사는 구간 분할 필수(L232) |
| 회로 sch | PR #5(12-17) | 시트 병렬 실행 안 됨(L207), `pin_candidates` 절차는 12-26에 넣었고 무인 실행 전 |
| 회로 검증 sch-verify | PR #10(12-22), 12-23 병합 | 항목 묶음이 실행마다 달라져 조건 목록으로 고정 중(L461~464), C08·참조 항목(`see`)은 12-26 수정, 새 정의로 실행 전 |
| PCB pcb | pcb-core, 12-23 병합·push 44f1cb1(PR 없음) | `pcb.route` 게시판 실행 안 해 봄(L334), 자동 배선은 전원–신호 이격을 모름(L293) |
| PCB 검증 | 같은 병합. 마지막 pcb.verify R-20261227-0037 pass 51 | 풋프린트 랜드 대조가 sch-verify와 겹침(L455), 배선이 GND Pour를 끊어 지워진 면적은 검사하지 않음(12-27) |
| 감시 watch | PR #9(12-22), 12-24 `watch` 에이전트 제거(담당 main) | 디스코드 웹훅·`stages.yaml` 초안 사용자 확인 전(L441, L471) |
| 대시보드 | PR #7(12-17)·#8(12-18), 12-23 1bf1e87 병합 | 외부 접속·휴대폰 실물 미확인(L429) |
| 메인 감독 main | PR #11(12-25)·#12 | 하위 에이전트 포함 실행 안 해 봄, 카드가 열려 있으면 다른 단계 확인이 멈춤(L504) |
| BOM·펌웨어 | 미구현(메인은 "담당 없음, 보류", L484) | 펌웨어 요구사항은 메인이 모아 둠. 배터리 감지 요구는 보관 파일 끝 12-27 |

## 5. 다음 할 일 (미완만. 항목 번호는 아래 표시의 기준)
2. **메인 감독을 하위 에이전트와 함께 실행** — 사용자 결정 필요(유료·승인). `--agents main,parts,…`로 범위 확인·게이트 보고서·사건 조치 확인, 카드가 열려 있을 때 멈춤 한계도 본다. 파일: `.claude/agents/main.md`, `scripts/bus_main.py`. 선행: 없음(spec v6 승격은 12-26 완료). 같은 spec을 두 번 돌려 결과가 같은지도 비교한다(6차 실행은 1회뿐). 시험용 `projects/main-run6`의 승인 카드는 답하지 않은 채 남아 있다. 완료: 게이트 보고서와 사건 조치가 기록됨. (L503~504, 12-25 메인 세션 마지막 보고)
5. **근거 묶음 실사용** — ①`sch.verify` 실제 1회 끝(12-27, 사본, `docs/evaluations/2026-12-27_sch-verify-ds-run.md`): 79분(옛 37분), pass 158·fail 7·unknown 17. 12-28 사용자 결정 반영: spec v4 온도 0~40°C, fail 6건은 원본 `blocks.yaml`에 이번 보드만 예외(펌웨어 요구·다음 보드 항목은 평가 문서 끝). 남은 결정: (가) V171 USB ESD — D4를 단방향 TSD05DYFR로(180° 회전 필수) 또는 U6 RTN 분리 (나) 그 뒤 원본에서 `sch.verify` 재검증(유료). ②실제 프로젝트에서 `stage.parts_ref` 1회(유료, 사용자 결정). `bus.py run --once`는 60분에 끊기므로 `sch.verify`는 `--once` 없이 돌린다. MAX98357 `RSMALL`은 식 69.2kΩ·그림 69.8kΩ이 달라 비워 둠. 파일: `.claude/agents/sch-verify.md`, 계약 `shared/contracts/sch.md` 5.3절. 완료: (가)~(다)와 ② 결과 기록.
6. **PCB 풋프린트·검증 잔여** — 사용자 결정 필요. ①U4 BQ25185가 KiCad 표준 풋프린트라 TI 권장보다 0.175mm 길다 → `hw` 풋프린트로 교체할지 ②CC1 비아 0.5/0.3 유지 여부 ③J5 Codex 재대조 ④`pcb-verify` 랜드 대조 제거 여부(sch-verify와 중복, 상태 불확실) ⑤`hw` 풋프린트 3D 모델: 12-27 끝. 원본 보드 D3·D4·U402·U403·U501에 반영(모델 줄만 바뀜, DRC 전후 같음, 백업 `01-Backup/261227_PCB_3d.zip`), 풋프린트 4종은 `sch-pcb-core` 9b0b642, `master` 병합 02816ee(push 안 함). 보드 해시가 바뀌어 R-20261227-0037 판정 파일의 해시와 다르다(구리·패드는 같음) ⑥디버그 패드(TP-M1~M4: EN·BOOT·TXD0·RXD0) 옆에 3.3V·GND 패드 추가, 지그 배열 확정(spec `mcu.debug_connector`). 파일: `shared/kicad/hw.pretty`, `.claude/agents/pcb-verify.md`, `scripts/footprint.py`. 완료: `pcb_verify.py footprint` 불일치 0. (L480, L408, L409, L455, L352)
7. **`pcb.route` 게시판 실제 실행** — 사용자 결정 필요(유료). 지금 배선은 손 수정 1~44로 끝났고, `pcb.md` 절차 자체는 무인 실행으로 확인한 적 없음. 파일: `.claude/agents/pcb.md`, `shared/bus/topics.yaml`. 선행: 6 이후 권장. 완료: 사본 보드에서 L1 0건. (L334)
8. **시제품 확인 목록** — 사용자 작업. 제작·주문 때 적층 7628/7628A를 두께 값으로 확인. 측정: I2S_MCLK 잡음, 마이크 잡음·직렬 22K 필요 여부(감도·THD), C409·C416 사이 GND 비아 납 흐름, ESP32 꺼지는 전압, 3.0~3.7V LED 색·밝기, 전원 끌 때 MIC1P/N 파형, LED 켤 때 +BAT·VDD_SYS 파형, 배터리 플러그 실물, ES8311 납땜(랜드 자료 없음, V029), B401+11uF 공진(V085), U5 발열(75℃ 이하면 만족, V255), LED 켤 때 돌입(V264), 배터리 감지 정확도(C304가 핀에서 19mm). 선행: 주문 결정. 완료: 결과를 5-1에 적음. (L407, L467, L131, L259)
9. **대시보드 외부 개방** — 사용자 작업. `python dashboard/server.py --setup`, 공유기 8443 포트포워딩·방화벽, 인증서 기기별 설치(`dashboard/README.md`), 휴대폰·폴드 확인. 남은 소항목: 요금제 한도 표시 없음, 안 쓰는 `/api/agent`. 선행: 없음. 완료: `https://<DDNS 주소>:8443` 접속. (L423~431) 뷰어(12-29, `master` 병합): STEP 3D(파츠 트리·숨기기·회전·X/Y/Z 단면), 회로도·PCB 나란히 보기(양쪽에서 부품·넷을 눌러 강조, 층별 보이기, 찾기). 배치 기준은 폴드 5 펼침 690×829. 남은 것: 폴드 실물에서 두 손가락 조작 확인, 구리 면(zone) 강조, 맨 위 시트의 시트 사이 선.
10. **감시 설정 확인** — 사용자 결정 필요. `shared/bus/stages.yaml` 단계 목록(초안, `pcb.*` 포함) 확인, 디스코드 웹훅 주소를 `shared/bus/watch.local.json`(`discord_webhook`)에 사용자가 직접 넣기(에이전트는 안 만듦). 선행: 없음. 완료: 알림 1건 수신. (L441, L471)
11. **설계 사유 보고서·시트 병렬 실행 결정** — 사용자 결정 필요. ①보고서(`scripts/sch_report.py`) 위치, 그림·계산표 추가 여부, `basis[].refs`를 `sch.md`에 적을지 ②시트 병렬 실행(부품 번호 잠금, 장부, 공용 라이브러리 쓰기, MCP 동시 사용 시험). 파일: `scripts/sch_report.py`, `scripts/bus_flow.py`, `scripts/sch_block.py`. 선행: 없음(`sch.md`를 같이 건드리던 4는 12-26 완료). 완료: 결정이 기록됨. (L136~142, L207)
12. **회로 잔여 소항목 (12-29 확인)** — 사용자 결정 필요. ①`codex.sch_review` 미구현(계획 1차-B): `sch_report.py`로 대신할지 ②`parts_needed` 일괄 승인 미구현(`sch.md:56` 범위 밖) ③연습 폴더 정리: `projects/sch-smoke`(35개), `projects/interview-test/02-PCB/_temp/SPIKE-sch-ldo`(11개, `shared/contracts/sch.md:17`·`ldo_rail/block.yaml:11`이 출처로 참조) ④기밀 표기가 있는 ES8311 사용 설명서(Waveshare 배포본)를 근거로 쓸지(`claude/awesome-feistel-b6f218` 597b1e8). 끝난 것: 커넥터 도형·장부 위치 `<K>/agent/`·TLV75533 5번 핀은 반영 확인.
13. **기구 interview-test 잔여 (12-26 확인 완료, 남은 것만)** — 사용자 확인 필요. ①배터리 플러그 실물 확인: 리드선 AWG24(사용자 12-16)가 PicoBlade 단자 범위 AWG26~32 밖이라 플러그가 51021 하우징인지 봐야 한다(회로 검증 unknown V078). 극성은 끝남(J4 1번 핀 = +). ②시제품에서 볼 것: J4 530470210 다리 2.3 ±0.5가 1.6T 기판 아래로 0.2~1.2mm 나옴(드릴 0.5는 Molex 권장 ø0.5 ±0.05와 같음). ③작업 폴더 `projects/interview-test/01-Case/_temp/T-261226-asm/`는 사용자 최종 확인 뒤 `_archive`로 압축. ④공용 `shared/mech/parts/EC21A1540401/`을 `make_part.py`로 다시 만들면 STEP이 외곽 모델로 되돌아간다(`dims.yaml`에 `step_source` 없음, 원본 가져오기가 12-13에 Fusion 오류) — 다시 만들 일이 생기면 그때 고친다. ⑤디버그 패드(TP-M1~M4 등) 위치를 `interface.yaml` `fixed_parts`에 넣기(`check_interface.py` 오류 1건, 6번 ⑥과 같이). 선행: 없음. 완료: ①은 사용자 답, ②는 시제품 기록. (L128, L98)
14. **정리 소항목** — 루트 `fusion_hang_*.png` 5개(삭제는 사용자 승인), 프롬프트 감사 잔여 2건(`parts.md:82`의 형식 기준 파일이 git 제외 `projects/`에 있음, 사용자 수준 kicad 서브에이전트와 sch의 잠금 파일 규칙 충돌 가능), 체크리스트 보류 6항목(IP 시험·EVT/DVT/PVT·안전·수명·보안·유해물질, 필요할 때 추가). 선행: 없음. 완료: 항목별 처리. (L474, L508, L506)
15. **병합된 `claude/*` 브랜치·워크트리 정리** — 사용자 결정 필요(삭제). 대상: `git branch --merged master`. 완료: `master`·`<에이전트>-core`·진행 중 브랜치만 남음.
16. **통합 개발환경(탭 프로그램) 설계** — 창 넣기 시험 끝(12-28), 다음은 설계 문서. 경과·결정: `docs/research/2026-12-28_embed-spike/README.md`

18. **공개 준비 잔여 (12-30)** — 사용자 작업·결정. ①GitHub에 남은 옛 커밋 지우기: PR 참조(`refs/pull/*` 19개)로 옛 커밋이 아직 조회된다. GitHub 지원에 삭제 요청하거나 저장소를 다시 만든다 ②GitHub 계정에서 메일 비공개 설정(웹 병합 커밋용) 경과: 보관 파일 끝 "2026-12-30 기록 다시 쓰기 적용"

19. **설계 지침 에이전트(guide) 신설** — 설계 문서 초안 작성(12-29, 브랜치 `guide-core`): `docs/superpowers/specs/2026-12-29-guide-agent-design.md`. 배경: PCB 설계·검증이 데이터시트 Layout guideline을 근거 묶음에서 읽지 않음(BQ25185 지침이 최신 PCB 판정에 0개). 사용자 결정(12-29): 전담 에이전트, 승인 부품만 대상, 제조사 문서 전부, 설계 단계에서 제약으로 받고 블록마다 자체 검사, 검증은 재확인, 면적 지침은 기구 단계에도 전달. Codex 독립 검토 반영, 사용자 승인(12-29, 만드는 순서는 연결 먼저: 기존 묶음으로 제약 묶기·배치 자체 검사·검증 판정을 먼저, guide 에이전트는 그다음). 추가 결정(12-29): 못 구한 문서는 공개 경로 탐색 후 승인 카드로 설계 전에 멈춤, 기본 기준값 `PCB-G01~07`은 웹 설계 자료 조사 → 기존 보드 실측 → 평가 보드 확인 순. 1단계(연결) 구현 계획 작성(12-29): `docs/superpowers/plans/2026-12-29-guide-phase1-connect.md` (Task 8개. Task 8은 PCB 아트워크·EMI/EMC 설계 자료를 넓게 학습해 기준을 역제안하고 자료를 guide 지식 폴더 `shared/guide/`에 출처와 함께 정리 — 사용자 결정 12-29). 추가 결정(12-29): guide는 계속 학습한다 — 회로·PCB 실무 가이드라인을 폭넓게 조사, 프로젝트가 끝날 때마다 배운 것 기록, 기준 변경은 역제안 후 승인(설계 문서 5.5, 2단계에서 구현). 추가 결정(12-29): 지식 폴더와 부품 묶음은 나중에 공개 공유 라이브러리로 떼어 낸다 — 지금부터 저작물(PDF·그림·3D 모델)과 프로젝트·개인 정보를 넣지 않고 위치를 한 곳에서 읽는 틀로 만든다(설계 문서 5.6). 단일 창구(12-29): 지식은 조회 명령 `ds_ref.py find <부품·주제>` 하나에서 찾기 시작한다 — 값은 복사하지 않고 위치만, 없는 것도 "없음"으로 표시, `guide.ask`는 미룸(설계 문서 5.7, 2단계 계획에서 구현). 공개 저장소에 올라가 있는 제조사 원본 `shared/mech/parts/*/_vendor/`(10개 파일) 는 `master`에서 추적 해제함(478d5a0, 파일은 주 체크아웃에 로컬로 남음). 계획 승인(12-29). **1단계(연결) Task 1~8과 수정 묶음 완료, 전체 브랜치 검토 통과(Ready to merge)** — `guide-core`, **`master`에 병합함(12-30, push 안 함)**. 시험: 일반 509, dashboard 29, KiCad 파이썬 `scripts.test_pcb_place` 9. **사용자 결정(12-29)**: ① `PL-NEAR`·`PL-GUIDE`는 같은 넷 패드끼리 잰다(핀 없는 `place_near`는 GND가 아닌 공유 넷) ② `sch.constraints`는 끝에 `sch.verify`를 요청하고 게시판이 그 판정을 요구 ③ 일반 IC 캡 한계 2.0 mm 유지 ④ `rules/pcb-emc-rules.md`에 PCB-G01a·G01b·G01c(벌크 20 mm, 제약에 `basis: PCB-G01c`)·G03·G06, USB 길이 차 1 mm는 PCB-E28. 나머지 기준 후보는 `shared/guide/criteria.md`에 후보로 남음 ⑤ 기존 보드(Node) 실측 보고서는 비공개: 주 체크아웃 `docs/evaluations/_private/`(git 제외). **결과물**: interview-test 기준선 보고서와 그림 7장은 비공개(사용자 결정 12-30): 주 체크아웃 `docs/evaluations/_private/2026-12-29_guideline-baseline-interview-test.md`(git 제외). 12-30에 `guide-core` 기록에서 걷어내 커밋 번호가 모두 바뀌었다(옛 기록은 로컬 `refs/backup/guide-core-before-private`, push하지 않는다). 요약: 고치기 전 도구 값 기준 near 43줄 중 24줄 위반, "같은 넷 mm" 열이 지금 도구 값. BQ25185 IN 옆에 입력 캡 없음. 실제 보드의 배치·캡처가 든 보고서는 `docs/evaluations/_private/`에 쓴다. 지식 폴더 `shared/guide/`(노트 53, 후보 25행). **주의**: 같은 넷 측정으로 interview-test의 `PL-NEAR` 위반이 26→49로 늘었다(C407→MIC401은 공유 넷이 없어 `place_near` 수정 필요). 옛 `98-Bus/main/plan.yaml`에 `constraints`가 없으면 main이 계획에 더한다(`main.md`). **알려진 한계(2단계 후보)**: 에이전트 지시문은 실제 실행으로 시험 안 함 / `pcb_verify.py check --blocks`를 게시판이 강제하지 않음 / 판정 해시에 `blocks.yaml` 없음 / `sch.revise` 뒤 새 넷리스트가 `state.json`에 안 남아 `sch.constraints` 재시도는 옛 넷리스트로 묶음 / 역할 일부만 skip하면 도구는 모름(검증 에이전트 대조에 의존) / 기준선 Codex 교차 검증 안 함 / 묶음 16개의 `documents.note`에 `projects/` 경로(라이브러리 분리 전 정리). 전체 목록과 결정 기록: `.superpowers/sdd/2026-12-29-guide-phase1-connect/progress.md`. **실제 실행(12-30, interview-test `R-20261230-0001` `sch.constraints`)**: 회로 에이전트가 지시문대로 묶고(제약 192개, `constraints_skip` 포함 지침 줄 210, `ds_ref.py constraints` 빠짐·낡음·모름·어긋남 0) `sch.verify`(`R-20261230-0002`)를 스스로 올림. 회로 검증은 pass 179, fail 0, unknown 5로 판정 fail → 게시판이 `sch.constraints`를 닫지 않고 **사용자 답 대기(needs_approval)**. unknown 5건은 지침 제약과 무관한 기존 회로 항목(V029 ES8311 랜드 패턴, V056 거치대 전원 정격, V084 B401 비드 곡선, V091 스피커 인덕턴스, V264 배터리 내부 저항). `.kicad_pcb`·`.kicad_sch`는 안 바뀜, 백업 `02-PCB/01-Backup/261230_PCB.zip`. **드러난 문제**: 회로 전체 판정을 요구해서 묶기와 무관한 unknown이 묶기를 막는다(범위를 묶기 항목으로 좁힐지 2단계에서 결정). 기준선(손으로 묶은 137+13)과의 대조는 아직 안 함. **사용자 답(12-30 08:50)**: V084는 에이전트가 받기, 나머지 넷은 없음(시제품 확인) → 회로 에이전트가 Murata SPICE 모델 `05-Datasheet/BLM18KG221SN1D/BLM18KG221SN1.mod`를 받고, 나머지 4건은 자료로 안 풀리고 V029(풋프린트)는 waiver도 안 돼 통과가 나올 수 없다며 `sch.verify`를 다시 올리지 않고 **`blocked`로 닫음**(확인 카드 남음). 제약은 `blocks.yaml`에 남아 있으나 게시판 산출물(`constraints`)로는 안 실림 → `pcb.route`가 이어받지 못함. **기준선 대조**: 지침 74개 모두 양쪽에 있음(빠진 지침 0), 에이전트는 부품–핀 짝마다 나눠 써서 줄 수가 많음(191 대 126 고유 키), 값 차이는 C413 벌크 2.0→20 mm(`basis: PCB-G01c`, 에이전트가 맞음), 건너뜀 5건 추가(모두 사유·출처 있음). ES8311 예외(사용자 결정 12-30): 공식 자료에 권장 랜드 도면이 없어 `unknown`인 풋프린트 항목은 ES8311에만 `waiver`로 `pass`. 다른 부품·다른 항목에는 예외를 늘리지 않는다(`.claude/agents/sch-verify.md`, `shared/contracts/sch.md`, `sch-verify-core` → `master` 병합 6808ab2, push 안 함). 재실행은 안 함 — 남은 unknown 3건(V056 거치대 전원 정격, V091 스피커 인덕턴스, V264 배터리 내부 저항)이 그대로라 판정이 다시 fail. 남은 3건 조사(12-30, 값은 `blocks.yaml`에 아직 안 넣음): V056 — 기존 거치대 `dock_ver1.0`는 USB-C(CC 5.1K) → TPS259470(R34 1K, 제한 3334/RILM = 3.33A, SLVSFC9 p30 식 5) → 포고 5개. 자체 전원이 없어 공급 정격 = 연결한 어댑터 정격, interview-test 거치대는 미설계라 명세에 값이 필요. V091 — CMS-151125-18SP-X8 인덕턴스는 데이터시트·웹에 없음. 같은 제조사 다른 품번(CMS-4012-34L200-X7, 40mm 4Ω)은 DigiKey TechForum 문의로 44uH@1kHz 회신(forum.digikey.com/t/…/71935) — 같은 경로로 문의하거나 LCR 실측. V264 — DZ603030(Da Zheng) 사양서는 공개 경로에 없음. 같은 크기 타사: Liter 603030 셀 <90mΩ·완성품 <250mΩ(AC 1kHz, 사양서 p6·p7), LiPol LP603030 <200mΩ(p1). 리드 AWG24 50mm 한 쌍 계산값 약 40~80nH, 왕복 8.4mΩ. 다음: 회로 전체 통과를 요구하는 문(`bus_flow.py` `_check_own_verify`)을 묶기 항목으로 좁힘(사용자 결정 12-30, 749d68c): `constraints`만 싣는 `sch` done은 판정에 `fail` 항목이 없으면 받는다(`unknown`만 남은 `verdict: fail` 허용, 넷리스트는 그대로 `pass` 필요). 게시판 시험 340건 통과. 재실행 R-20261230-0008(`sch.constraints`) → R-20261230-0009(`sch.verify`) 완료: `sch.constraints` `done`. 판정 pass 182·fail 0·unknown 2(V091 스피커 인덕턴스, V264 배터리 내부 저항 — 실측 대기). V029(ES8311 사용자 예외)·V056(1A ≥ 0.697A)·V084(Murata SPICE 모델) pass. 제약 192개·건너뜀 18건, 빠진·낡은·어긋난 제약 0건. 2단계 계획: `docs/superpowers/plans/2026-12-30-guide-phase2-extract.md`(`guide-core` 089a24f, 사용자 검토 대기, 실행은 subagent-driven-development). 사용자 결정(12-30): 거치대 전원은 명세에 1A 이상으로 적음(interview-test `spec.yaml` v5 `power.dock_supply`, 백업 `00-Spec/_archive/261230_spec_v4.*`, 계약 검사 수신 가능) — V056은 다음 회로 검증에서 풀릴 것. 배터리(V264)·스피커(V091)는 실측까지 `unknown`으로 둠(타사 값·계산값을 근거로 쓰지 않음) → 2단계 계획(guide 에이전트, `ds_ref.py find`, `guide.learn`). **2단계(추출) Task 1~8 구현 완료(12-30, `guide-core` 089a24f..17f2c95)**: 계획 `docs/superpowers/plans/2026-12-30-guide-phase2-extract.md`. 들어간 것: `ds_figure.py outline`, `ds_guide.py lint`(`--strict`)·`diff`, 에이전트 `guide`(`guide.extract`·`guide.revise`·`guide.learn`)와 `codex.guide`, 조회 `ds_ref.py find`, `ds_ref.py lint --library`, 파이프라인 단계 `guide`(`parts_ref` 뒤)·`guide_2`(회로 뒤, `guide_final`), 회로 검증이 `guide.yaml`만 있는 품번의 지침도 요구. 브랜치 전체 검토 With fixes → 코드 수정 재검토 통과. 사용자 승인(12-30): 카드에서 "이 부품 없이 진행"을 고른 부품은 `guide-declined`(soft warn). **12-30~31 이어서**: 지시문 수정 반영(`8990298`·`d0f8275`) 뒤 `guide-core` → `master` 병합(`d0f8275`, push 안 함). **Task 9 첫 실행 완료**(`82e5466`): `guide.extract` `R-20261230-0010`으로 BQ25185DLHR·TPS26621DRCR·MAX98357AETE+T 지침 84·61·46개(더함 21·19·18, MAX는 최신 데이터시트 Rev 16으로 다시 읽어 10개 고침), `codex.guide` 대조 불일치 213건 중 더함 6·고침 2·남김 205. 부품당 약 22분. 보고서 `docs/evaluations/_private/2026-12-30_guide-extract-first3.md`(git 제외, 워크트리 `sweet-wilson-95c912`에 있음). **연결 검증**: `sch.constraints` `R-20261231-0004`가 빠진 제약 28건을 묶고(제약 192 → 222) `sch.verify` `R-20261231-0005`가 pass 182·fail 0·unknown 2(실측 대기 V091·V264), `ds_ref.py constraints` 종료 0. `guide.revise`와 `pcb`·`pcb-verify` 쪽은 실제로 돌리지 않음. **Task 10**(`codex.layout`, `5206768`): 주제·실행·판정 검사(`pcb_verify.py check`가 그림 지침의 `pass`를 두 답이 모두 `yes`일 때만 받음) 구현, 검토 Important 1건(기존 `사용자 수락` 경로 유지)을 `db20536`에서 고치고 재검토 통과, `.claude/agents/pcb-verify.md`에 그림 비교 절차 반영(`78fb690`, 사용자 승인 12-31). 전체 시험(12-31): 일반 518건 중 507 통과·11건은 60초 시간 초과(PC 부하, 그 네 묶음만 다시 돌려 42건 통과), dashboard 34 통과. `guide-core` → `master` 빨리 감기(12-31, push 안 함). **남은 것**: ③ 실제 Codex로 `codex.layout` 한 번 ④ MAX98357AETE+T의 `parts` 자료(`ref.yaml` typical·pinmap, `extract.yaml`)가 구판 Rev 7 기준 — `parts.ref` 다시 ⑤ 나머지 13개 부품 `guide.extract`(약 5시간, 사용자 결정) ⑥ 그림 지침 6개에 `check.questions`가 없어 기본 물음이 안 맞는 것(`footprint_smd`, `layout_example_wlp_fig`)은 `guide`가 물음을 적게 해야 함(`guide.md`에 지시 없음) ⑦ `pcb_verify.py check`가 물음 목록이 다 있는지와 `layout.cmp`가 실제 `codex.layout` 산출물인지는 안 봄 ⑧ `pcb`·`pcb-verify`·`guide.revise`는 실제로 돌리지 않음. 사용자 결정 대기: `class: layout`을 CLASSES에 넣을지, 자동 `guide.learn`이 `gate_final` 뒤 `watch.review`가 없으면 안 올라감, `interface.yaml` 계약에 지침 반영 칸, 대시보드 흐름 그림에 `guide`, README 에이전트 표에 `guide` 줄.

## 5-1. 완료 이력
- 11-28~12-21 요구사항 1단계, 게시판, parts 실측 5차, mech C2 확정(PR #1~#4), 회로·PCB 4분할(PR #5), 대시보드(PR #7·#8), 배선 수정 1~38, 감시(PR #9). 줄마다의 이력은 보관 파일 끝 "5-1에서 줄인 이력 원문" (L28~L441)
- 12-22~27 PR #10~#16: sch-verify 항목 고정, 전체 병합·push, 메인 감독, spec 계약 v6·spec v2~v3, 근거 묶음 16개. 줄마다의 이력은 보관 파일 끝 "5-1에서 줄인 이력 원문 (12-22~27)"
- 12-29 PR #17(`main-core` → `master`, interview-test 회로·PCB 마감·풋프린트 3D 모델) 병합 3688b56. 저장소 이름 `MAG-agent`, 폴더 `00. MAG-agent`로 변경(경로 수정·시험 30개 통과·`master` push). 경과: 보관 파일 끝 "2026-12-29 이름 변경"
- 12-29 `sch-verify-core`(근거 묶음 판정 개정) `master` 병합 5fd5435. 12번 소항목 상태 확인, `sch_check`가 멈출 때 옛 결과 파일이 남던 것 수정 83a04ae(`sch-pcb-core` → `master`)
- 12-29 옛 17번 SolidCraft 추가(`scripts/cad.py`, `docs/evaluations/2026-12-29_solidcraft-tool.md`), 전체 검토 발견 수정(실제 PCB 측정·부품 STEP 22개·컴포넌트별 STEP). 실제 C2 케이스 재현 같음(16개, 평가 문서 끝). 막힌 곳 10곳은 `shared/mech/solidcraft.md`·`detail.md`에 반영. 12-30 SolidCraft 0.76.0으로 확인(실행기 수정, 결과 같음), Fusion 열기·게시판 `mech.detail` 확인(평가 문서 끝). 12-30 `mech-core` → `master` 병합. 남은 한계: 보관 파일 끝
- 12-29 대시보드 결과물 뷰어: STEP 3D(`view3d.js`, `solidcraft-cli`), 회로도·PCB 나란히 보기(`vieweda.js`, `kicad-cli` SVG·넷리스트). 시험 34개, interview-test 실물로 화면 확인. `dashboard-core` → `master` 병합
- 12-30 대시보드 화면·뷰어: 화면 디자인을 스킬별 시안 비교에서 고른 C안으로 교체, `회로|나란히|PCB` 전환, PCB 넷 이름·핀 글자, 넷 강조(패드 포함, 앞면 주황빛 노랑·뒷면 하늘색, 회로도는 선·심볼·라벨 글자 자체), 접는 층 조절. 시험 34개. `dashboard-core` → `master` 병합. 구조를 바꾼 시안 3개+대표 아이콘은 사용자 선택 대기, 폴드 실물 확인 남음

- 12-29 공개용 README 두 판·MIT 라이선스·개인정보 치환(23개 파일), 관련 시험 통과
- 12-29 Codex 라이선스 교차 검증(MIT 일치, `NOTICE.md` 4곳 보완), PC 전용 설정 정리(`GRAPHIFY_OUT`은 `.claude/settings.local.json`+`.worktreeinclude`, `sch.json`은 `${USERPROFILE}`), Autodesk 문서 ID 140곳·사진 EXIF 3장 제거

- 12-30 PR #18·#19 병합(`master` push), **전체 기록 다시 쓰기 적용·강제 push**: 모든 커밋 ID가 바뀜. 커밋 메일은 GitHub noreply(`git config`), 원본 백업 `_backup/261230_pre-rewrite.bundle`(git 제외, 개인정보 포함이라 공유 금지)

- 12-30 GitHub 설명·주제 20개 설정, `CONTRIBUTING.md`·`SECURITY.md` 추가(한 파일에 영어·한국어), README 두 판 기여 절에 연결. push 완료, GitHub 비공개 취약점 신고 켬

- 12-30 README 두 판 첫 화면에 실제 결과 그림 `docs/images/hero.png`(interview-test의 케이스 분해도·PCB 렌더·전원 회로도 일부, 만드는 법 `docs/images/make_hero.py`). `projects/`는 계속 비공개이고 이 그림 한 장만 공개
- 12-31 README 두 판을 MAG 브랜드 규칙으로 다시 디자인(사용자 선택: 문구·구조 도해는 시안 A2, 좁은 화면 도해는 시안 D2). 로고 `docs/brand/mag-logo-on-{dark,light}.svg`, 결합식 첫 문장, 배지 3개(라벨 `%231E2023`; `#` 없이 쓰면 shields.io가 회색으로 그림), mermaid 대신 선 그림 `docs/images/flow-*.svg`(넓은 화면)·`route-phone-*.png`(600px 이하), 한국어판은 `-ko-` 그림. 그림을 고치려면 글자만 바꾸는 SVG는 직접 편집, `route-phone-*`는 다시 그려야 함(생성 스크립트는 저장소에 없고 이 PC의 `_trash/261231_readme_design/readme_design/`에 시안 12개·캡처와 함께 있음: `cand/D/_build/pics.py`, `tools/ko_pics.py`). push 전. 브랜드 로고·색은 브랜드 문서상 아직 "제안" 단계

## 6. 참고: 사용자 환경
- Windows PC, KiCad 10.0, Fusion 360, ESP-IDF, VS Code, GitHub, Notion, Synology NAS(Git 활용 검토), DDNS 보유
- 부품 구매: 엘레파츠, LCSC / 제작: JLCPCB (SMT 포함)
- 로컬 MCP: kicad, kicad-mcp-pro, Autodesk Fusion

## 7. 평가 기록
- 2026-11-20 요구사항 에이전트 골든 레퍼런스 비교: `docs/evaluations/2026-11-20_requirements-agent.md`
- 이후 평가는 `docs/evaluations/`의 날짜별 파일(예: 2026-11-30 토큰 측정, 2026-12-15 ds 시험, 2026-12-23 메인 실행) (L57, L146, L499)

## 이 문서의 작성 규칙
1. 작업을 마치면 5번에서 그 항목을 지우고 5-1에 한 줄을 더한다.
2. 자세한 경과는 이 문서가 아니라 `docs/handoff-archive/`의 날짜별 파일에 덧붙인다.
3. 이 문서는 15 KB를 넘기지 않는다.
