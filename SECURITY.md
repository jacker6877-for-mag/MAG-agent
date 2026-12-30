# Security Policy

**English** · [한국어](#한국어)

## Supported versions

There are no releases yet. Only the latest `master` is supported.

## Reporting a vulnerability

Do not open a public issue with the details.

1. Open the repository's **Security** tab and choose **Report a vulnerability**. The report stays private.
2. If that button is not shown, open an issue that says only that you have a security report, with no details, and wait for a reply.

Please include what you ran, what happened, and how to reproduce it. This is a personal project, so there is no guaranteed response time.

## What counts

- The dashboard (`dashboard/`): getting past the login, reading files outside a project folder, or anything that lets it change data. It is meant to be read-only.
- The bus (`scripts/bus.py`) and the agent definitions (`.claude/agents/`): a way for an agent to run commands or write files beyond what its definition allows.
- Text in a datasheet, web page or project file that makes an agent do something the user did not ask for.
- Secrets or personal data that ended up in the repository or its history.

## If you run it yourself

- Agents run as `claude -p` on your PC with the tools their definitions allow. Run it on a PC you trust, and treat datasheets and web pages as untrusted input.
- The dashboard listens on port 8443 with a self-signed certificate and a login. Set the password with `python dashboard/server.py --setup`. Open the port to the internet only if you need to.
- These files hold secrets and are ignored by git. Do not commit them: `dashboard/config.local.json`, `dashboard/*.pem`, `dashboard/access.log*`, `shared/bus/watch.local.json`, `.claude/settings.local.json`.
- `projects/` holds your designs and is ignored by git.

---

## 한국어

### 지원 범위

아직 릴리스가 없습니다. 최신 `master`만 지원합니다.

### 취약점 신고

자세한 내용을 공개 이슈로 올리지 마세요.

1. 저장소의 **Security** 탭에서 **Report a vulnerability**를 누릅니다. 신고 내용은 비공개로 유지됩니다.
2. 그 단추가 보이지 않으면, 보안 신고가 있다는 말만 적은 이슈를 열고 답을 기다려 주세요. 자세한 내용은 적지 않습니다.

실행한 것, 일어난 일, 재현 방법을 함께 적어 주세요. 개인 프로젝트라 답변 기한은 약속하지 못합니다.

### 신고 대상

- 대시보드(`dashboard/`): 로그인을 건너뛰는 방법, 프로젝트 폴더 밖의 파일을 읽는 방법, 데이터를 바꿀 수 있게 하는 방법. 대시보드는 읽기 전용이어야 합니다.
- 게시판(`scripts/bus.py`)과 에이전트 정의(`.claude/agents/`): 에이전트가 정의에서 허용한 범위를 넘어 명령을 실행하거나 파일을 쓰는 방법.
- 데이터시트·웹 페이지·프로젝트 파일 속 글이 에이전트에게 사용자가 시키지 않은 일을 하게 만드는 경우.
- 저장소나 기록에 들어간 비밀값·개인정보.

### 직접 실행할 때

- 에이전트는 내 PC에서 `claude -p`로 실행되고, 정의에 허용된 도구를 씁니다. 믿을 수 있는 PC에서 실행하고, 데이터시트와 웹 페이지는 신뢰할 수 없는 입력으로 다룹니다.
- 대시보드는 8443 포트에서 자체 서명 인증서와 로그인으로 열립니다. 비밀번호는 `python dashboard/server.py --setup`으로 정합니다. 인터넷에는 필요할 때만 엽니다.
- 다음 파일에는 비밀값이 들어 있고 git에서 제외됩니다. 커밋하지 마세요: `dashboard/config.local.json`, `dashboard/*.pem`, `dashboard/access.log*`, `shared/bus/watch.local.json`, `.claude/settings.local.json`.
- `projects/`에는 내 설계가 들어 있고 git에서 제외됩니다.
