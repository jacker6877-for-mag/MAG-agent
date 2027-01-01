<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/brand/mag-logo-on-dark.svg">
  <img src="docs/brand/mag-logo-on-light.svg" alt="MAG" height="48">
</picture>

# MAG-agent

**아이디어 + Claude Code 에이전트 팀 = 케이스, 회로도, 배선이 끝난 PCB.**<br>
에이전트는 모두 요청 게시판 하나에 붙고, 쓰는 수치마다 데이터시트 쪽 번호를 대야 합니다.

[![License: MIT](https://img.shields.io/badge/License-MIT-555B65?labelColor=%231E2023)](LICENSE) ![Runs on Claude Code](https://img.shields.io/badge/runs%20on-Claude%20Code-555B65?labelColor=%231E2023) ![Platform: Windows](https://img.shields.io/badge/platform-Windows-555B65?labelColor=%231E2023)

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/images/route-phone-ko-dark.png">
  <source media="(max-width: 600px)" srcset="docs/images/route-phone-ko-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/flow-ko-dark.svg">
  <img src="docs/images/flow-ko-light.svg" alt="사용자가 요구사항 인터뷰에 답하면 spec.yaml이 만들어집니다. 메인 감독이 파일로 된 요청 게시판 Agent Bus에 일을 올리고, parts, guide, mech, sch, sch-verify, pcb, pcb-verify 에이전트가 게시판에서 요청을 가져갑니다. 승인 카드는 사용자에게 돌아오고, 읽기 전용 대시보드가 게시판을 보여 줍니다. BOM과 펌웨어 에이전트는 아직 없습니다. 좁은 화면에서는 같은 경로를 위에서 아래로 그리고, 시험 제품의 케이스, 회로도, 보드를 그것을 만든 에이전트 옆에 붙였습니다." width="860">
</picture>
</p>

[빠른 시작](#빠른-시작) · [하는 일](#하는-일) · [에이전트](#에이전트) · [한계](#한계) · [English](README.md)

제품을 설명하면 요구사항 에이전트가 인터뷰해서 명세서를 씁니다. 감독 에이전트가 일을 나누고, 담당 에이전트들이 부품을 고르고 케이스를 설계하고 회로도를 그리고 보드를 배치·배선합니다. 그 뒤 별도의 검증 에이전트가 회로도와 PCB를 데이터시트와 대조하고, 출처 없는 값이 든 결과는 스크립트가 받지 않습니다.

<img src="docs/images/hero.png" alt="시험 제품의 케이스 분해도, 배선을 마친 PCB, 전원 회로도 일부" width="860">

<sub>이 하네스로 만든 시험 제품: 케이스 분해도, 배선을 마친 PCB, 전원 회로도 일부.</sub>

## 하는 일

1. **인터뷰 → 명세서.** `/requirements-interview`가 제품에 대해 묻고 `spec.yaml`을 씁니다. 계약 검사기(`scripts/check_spec_contract.py`)가 빠진 항목이 있는 명세서를 설계 전에 돌려보냅니다.
2. **명세서 → 승인된 부품.** `parts` 에이전트가 후보를 찾고 데이터시트를 읽어 부품마다 판정을 냅니다. Claude와 Codex가 따로 찾고 결과를 비교합니다. 핵심 부품은 사용자가 비교표에서 승인하며, 표의 값마다 데이터시트의 해당 쪽으로 가는 링크가 있습니다.
3. **데이터시트 → 설계 지침.** `guide` 에이전트가 승인된 부품마다 제조사 문서를 절 단위로 읽어 회로·배치·배선·기구 지침을 쪽 번호와 함께 적습니다. Codex가 같은 문서를 따로 읽고 두 목록을 대조합니다. 뒤의 에이전트는 이 지침으로 설계하고, 검증 에이전트는 이 지침과 대조합니다.
4. **부품 + 설계자의 규칙 → 케이스.** `mech` 에이전트가 설계자의 규칙(벽 두께, 나사 보스, USB 구멍, 조립 순서)으로 Fusion 360 또는 SolidCraft(프로젝트 spec의 `mechanical.cad_tool`로 선택)에서 케이스를 만들고, 치수를 재고, 실제 PCB와 간섭을 검사합니다.
5. **부품 + 회로 블록 → 회로도.** `sch` 에이전트가 검토를 마친 회로 블록(지금 13개: 충전기, LDO 전원, ESP32-S3, 오디오 코덱 등)을 KiCad에 배치하고 ERC, 규칙 검사, ngspice를 돌립니다.
6. **회로도 → 배선된 PCB.** `pcb` 에이전트가 부품을 배치하고, 전원과 중요 넷을 먼저 배선하고, 나머지를 자동 배선한 뒤 GND 비아와 Pour를 넣습니다.
7. **KiCad 파일 + 데이터시트 → 판정.** `sch-verify`와 `pcb-verify`는 KiCad 파일을 읽기만 합니다. 핀, 정격, 랜드 패턴, 제조 한계를 데이터시트와 대조해 판정 파일을 씁니다.
8. **게시판 → 대시보드.** 모델을 쓰지 않는 루프(`scripts/watch.py`)가 30초마다 진행률과 지연을 계산합니다. 읽기 전용 웹 대시보드가 에이전트, 요청, 결과, 회로도와 PCB 나란히 보기, STEP 3D 보기를 보여 줍니다.

## 동작 방식

**에이전트는 감독을 거치지 않고 게시판으로 주고받습니다.** 요청은 파일이고 `01-Open → 02-Claimed → 03-Waiting → 04-Closed`로 옮겨 갑니다. 상태를 바꾸는 것은 `scripts/bus.py` 하나뿐입니다. 실행기가 담당 에이전트를 `claude -p --agent <이름>`으로 띄우고, 하위 요청이 끝나거나 사용자가 카드에 답하면 같은 세션을 이어 갑니다. 감독은 계획하고 감시하고 보고할 뿐, 메시지를 중계하지 않습니다.

**규칙은 두 단계입니다.**

| 단계 | 범위 | 위반하면 |
|---|---|---|
| L1 Hard | JLCPCB 공정 한계, 데이터시트 절대 최대 정격, ERC·DRC | 반드시 고침 |
| L2 Soft | `rules/*.md`의 설계자 규칙, `MECH-S04`·`PCB-S06` 같은 ID 80개 이상 | 가능하지만 규칙 ID와 사유를 기록 |

**수치마다 출처가 있습니다.** 값, 부품 번호, 핀 정보에는 데이터시트 URL, 쪽 번호, 조회일이 붙습니다. 데이터시트 표는 스크립트(`scripts/ds_figure.py`)가 뽑아서, 에이전트가 PDF 전체가 아니라 표를 읽습니다.

**승인은 작업 경계에서 받습니다.** 결정이 필요한 에이전트는 카드를 내고 끝납니다. `bus.py answer`로 보기를 고르면 같은 세션이 이어집니다.

**실행 비용이 낮습니다.** 에이전트마다 필요한 모델, 도구, MCP 서버만 줍니다(`shared/bus/agents.yaml`). 입력 파일의 목차도 함께 줍니다. 측정에서 에이전트 첫 턴의 비용이 91% 줄었고 답은 같았습니다([측정 기록](docs/evaluations/2026-11-30_baseline-tokens.md)).

## 에이전트

**지금 게시판에 붙은 에이전트**

| 에이전트 | 하는 일 | 상태 |
|---|---|---|
| requirements | 인터뷰 → `spec.yaml` | 완료 |
| main | 명세서 검사, 단계 계획, 승인 카드, 지연 진단 | 단독 실행 확인. 하위 에이전트를 모두 넣은 실행은 확인 전 |
| parts | 부품 탐색·판정, 비교표, 부품별 근거 묶음 | 완료, 실측 5차 |
| guide | 제조사 문서를 읽어 부품별 설계 지침 작성 | 완료, 시험 제품의 부품 16개에 실행 |
| mech | Fusion 360 또는 SolidCraft 케이스 설계, 측정, 간섭 검사 | 완료, 시험 제품에 사용 |
| sch | 회로 블록으로 회로도 작성, ERC, ngspice | 완료, 시험 보드에 사용 |
| sch-verify | 회로도를 데이터시트와 대조 | 완료 |
| pcb | KiCad 배치·배선 | 시험 보드에 사용. 게시판을 통한 무인 배선은 확인 전 |
| pcb-verify | 보드를 공정 한계·데이터시트와 대조 | 완료 |

**빈자리:** BOM과 펌웨어. 이 에이전트들은 아직 없습니다.

지금까지 시험 제품 하나에 돌려 봤습니다. ESP32-S3, Li-Po 충전기, 오디오 코덱이 올라간 원형 PCB와 3D 프린터로 뽑는 케이스입니다.

## 결과를 믿을 수 있는 이유

- **스크립트가 에이전트를 검사합니다.** `scripts/check_parts_verified.py`는 출처 없는 값, 그래프에서 읽은 값, 절대 최대 정격 위반, 단종 부품이 든 `pass`를 받지 않고 다시 시킵니다.
- **검증은 다른 에이전트가 합니다.** 검증 에이전트에는 Edit 도구와 KiCad MCP 서버를 주지 않고, 셸은 검사 스크립트만 쓸 수 있습니다.
- **두 모델을 비교합니다.** 부품 탐색과 비교표는 Claude와 Codex가 따로 만듭니다. 값이 다른 칸은 표시하고, 정하지 못한 차이는 미해결로 남깁니다.
- **게시판에 상한이 있습니다.** 재시도 3회, 깊이 3, 순환 요청 차단, 공유 파일의 쓰기 담당 하나, 실행 중에 입력 파일이 바뀌면 멈춤.
- **시험은 오프라인으로 돕니다.** 시험 파일 30개가 가짜 에이전트와 가짜 Codex를 써서 네트워크도 비용도 들지 않습니다.

## 빠른 시작

### 필요한 것

| 필요한 것 | 쓰는 곳 |
|---|---|
| Windows 10 또는 11 | 실행해 본 유일한 환경 |
| [Claude Code](https://claude.com/claude-code) CLI, 로그인된 상태 | 모든 에이전트가 `claude -p`로 실행됨 |
| Python 3.13 | 모든 스크립트. 실행해 본 버전 |
| Node.js | 훅 하나와 KiCad MCP 서버 |
| KiCad 10 | `sch`, `sch-verify`, `pcb`, `pcb-verify` |
| [KiCAD-MCP-Server](https://github.com/mixelpixx/KiCAD-MCP-Server) | `sch`만 |
| Fusion 360 또는 SolidCraft | `mech`만, `scripts/cad.py`로 |
| ngspice, Codex CLI | 선택: 시뮬레이션, 교차 검증 |

게시판, 감시, `parts` 에이전트는 위에서 넷째 줄까지만 있어도 써 볼 수 있습니다.

### 설치

```powershell
git clone https://github.com/jacker6877-for-mag/MAG-agent.git
cd MAG-agent
pip install pyyaml ezdxf pymupdf pillow matplotlib
```

동작을 확인합니다. 아래 시험은 가짜 에이전트를 쓰므로 모델을 부르지 않습니다.

```powershell
python scripts/test_bus.py
python scripts/test_watch.py
```

PC에 따라 달라지는 설정이 두 군데 있습니다.

| 파일 | 전제 |
|---|---|
| `.claude/settings.json` | [graphify](https://github.com/Graphify-Labs/graphify)를 부르는 훅 3개. 쓰지 않으면 지웁니다 |
| `shared/bus/mcp/sch.json` | KiCAD-MCP-Server가 `%USERPROFILE%\tools\KiCAD-MCP-Server`에 있다고 봅니다. 다른 곳이면 경로를 고칩니다 |

ngspice가 `~/tools/ngspice-47`에 없으면 환경 변수 `NGSPICE`에 `ngspice_con.exe` 경로를 넣습니다.

### 첫 프로젝트 실행

실제 실행은 Claude Opus 모델을 부르고 요금제 한도를 씁니다.

1. 프로젝트 폴더를 만듭니다.

   ```powershell
   python scripts/init_project.py my-product
   ```

2. 저장소에서 Claude Code를 열고 인터뷰를 실행합니다. `projects/my-product/00-Spec/spec.yaml`이 만들어집니다.

   ```
   /requirements-interview
   ```

3. 첫 요청을 올리고 실행기를 띄웁니다.

   ```powershell
   python scripts/bus.py post --project my-product --topic main.start --from user --input spec=00-Spec/spec.yaml --goal "명세서의 제품을 설계"
   python scripts/bus.py run --project my-product --agents main,parts,guide,mech,sch,sch-verify,pcb,pcb-verify
   ```

4. 사용자를 기다리는 요청을 보고 답합니다.

   ```powershell
   python scripts/bus.py status --project my-product
   python scripts/bus.py answer <req_id> <선택> --project my-product
   ```

감독 없이 에이전트 하나만 쓰려면 그 에이전트의 주제로 바로 올립니다. 예: `--topic parts.select`와 `--agents parts`. 실행 중이 아닌 에이전트로 가는 요청은 사용자 카드가 됩니다.

### 대시보드

```powershell
python dashboard/server.py --setup
python dashboard/server.py
python scripts/watch.py run
```

`--setup`은 사용자 이름과 비밀번호를 묻고 자체 서명 인증서를 만듭니다. 셋 다 PC에만 남고 git에 올라가지 않습니다. 그 뒤 `https://localhost:8443`을 엽니다. 자세한 내용은 [`dashboard/README.md`](dashboard/README.md)에 있습니다.

## 한계

> **이 에이전트들이 설계한 보드를 실제로 제작해 측정한 적은 아직 없습니다.** 결과는 검토를 거친 초안으로 보고, 주문 전에 직접 확인하세요. 에이전트는 주문을 하지 않습니다.

- 지금은 Windows 전용입니다. 경로, 파일 잠금, Fusion 360 실행기가 Windows를 전제로 합니다.
- 에이전트 정의, 규칙, 문서 대부분이 한국어입니다. 에이전트도 한국어로 일합니다.
- L2 규칙은 설계자 한 사람의 기준입니다. `rules/`를 읽고 자기 기준으로 바꿔 쓰세요.
- 제조 한계는 JLCPCB 기준입니다.
- BOM·펌웨어 에이전트는 아직 없습니다. 그 일은 감독이 보류해 둡니다.

## 문서

| 문서 | 내용 |
|---|---|
| [`docs/reference.ko.md`](docs/reference.ko.md) | 게시판, 감시, 토큰 절감, 부품 에이전트 상세 |
| [`docs/architecture.md`](docs/architecture.md) | 아키텍처와 결정 사항 |
| [`shared/bus/bus.md`](shared/bus/bus.md) | 게시판, 감독, 감시 운영법 |
| [`shared/contracts/`](shared/contracts/) | 에이전트 사이의 파일 계약 |
| [`rules/`](rules/) | L2 설계 규칙과 부품 판정 기준 |
| [`docs/evaluations/`](docs/evaluations/) | 측정과 실행 기록 |
| [`docs/HANDOFF.md`](docs/HANDOFF.md) | 현재 상태와 다음 할 일 |

## 저장소 구조

| 경로 | 내용 |
|---|---|
| `.claude/agents/` | 에이전트 정의 |
| `.claude/skills/` | `/requirements-interview`, `/mech-design-rules` |
| `scripts/` | 게시판, 감시, 검사기, KiCad·Fusion·SolidCraft 도구, 시험 |
| `shared/` | 게시판 등록부, 계약, 회로 블록, 풋프린트, 부품 모델, 데이터시트 근거 |
| `rules/` | L2 규칙 |
| `dashboard/` | 읽기 전용 웹 대시보드 |
| `projects/` | 사용자의 하드웨어 프로젝트. git에 올리지 않음 |

## 기여

이슈와 풀 리퀘스트를 환영합니다. 한국어, 영어 모두 됩니다. 처음 기여로는 다른 PC에서 돌려 본 결과 보고, 데이터시트 근거가 붙은 새 회로 블록, 다른 PCB 제조사의 공정 한계가 좋습니다. 풀 리퀘스트를 열기 전에 `scripts/`의 시험을 돌려 주세요. 자세한 내용은 [`CONTRIBUTING.md`](CONTRIBUTING.md)에 있습니다. 취약점 신고는 [`SECURITY.md`](SECURITY.md)를 봐 주세요.

## 라이선스

[MIT](LICENSE). 데이터시트 발췌, 부품 모델, KiCad에서 가져온 파일은 원 소유자의 조건을 따릅니다. [NOTICE.md](NOTICE.md)를 보세요.

이 프로젝트가 쓸모 있었다면 [스타](https://github.com/jacker6877-for-mag/MAG-agent)를 눌러 주세요. 다른 하드웨어 개발자가 찾는 데 도움이 됩니다.
