# Contributing to MAG-agent

**English** · [한국어](#한국어)

Issues and pull requests are welcome, in English or Korean. Most internal documents are in Korean. You do not need to read them to contribute.

## Good first contributions

- A report from running it on another PC: what worked, what broke, and your versions of Windows, Python, Claude Code and KiCad.
- A new circuit block in `shared/kicad/blocks/` with its datasheet evidence.
- Process limits for a board house other than JLCPCB.
- Fixes to the English README and documents.

## Before you open a pull request

1. Run the tests. `python scripts/test_bus.py` and `python scripts/test_watch.py` always, plus the test file of any script you changed (`scripts/test_<name>.py`). For the dashboard, `python -m unittest dashboard.test_dashboard`.
2. Give a source for every value, part number and pin: the datasheet URL and the page. A value without a source will not be merged.
3. Keep the rule levels apart. L1 (process limits, absolute maximum ratings, ERC and DRC) must not be relaxed. A new L2 rule goes in `rules/` with its own ID.
4. Keep your own data out. No absolute paths with a user name, no host names or addresses, no keys or passwords, nothing from `projects/`.
5. If you add material you did not make (datasheet excerpts, vendor 3D models, KiCad library items), add a row for it in [`NOTICE.md`](NOTICE.md).
6. If you change `README.md`, change `README.ko.md` too, and the other way round.

Keep one topic per pull request and say how you tested it. Commit messages may be in English or Korean.

## License

By contributing you agree that your contribution is licensed under the [MIT License](LICENSE). Third-party material keeps its own terms, as listed in [`NOTICE.md`](NOTICE.md).

## Security

Do not report a vulnerability in a public issue. See [`SECURITY.md`](SECURITY.md).

---

## 한국어

이슈와 풀 리퀘스트를 환영합니다. 한국어, 영어 모두 됩니다.

### 처음 기여하기 좋은 것

- 다른 PC에서 돌려 본 결과: 된 것, 안 된 것, Windows·Python·Claude Code·KiCad 버전.
- 데이터시트 근거가 붙은 새 회로 블록(`shared/kicad/blocks/`).
- JLCPCB가 아닌 다른 PCB 제조사의 공정 한계.
- 영어 README와 문서 교정.

### 풀 리퀘스트를 열기 전에

1. 시험을 돌립니다. `python scripts/test_bus.py`와 `python scripts/test_watch.py`는 항상, 고친 스크립트가 있으면 그 시험 파일(`scripts/test_<이름>.py`)도 돌립니다. 대시보드는 `python -m unittest dashboard.test_dashboard`.
2. 수치·부품 번호·핀 정보에는 출처(데이터시트 URL과 쪽 번호)를 적습니다. 출처 없는 값은 병합하지 않습니다.
3. 규칙 단계를 섞지 않습니다. L1(공정 한계, 절대 최대 정격, ERC·DRC)은 완화하지 않습니다. 새 L2 규칙은 `rules/`에 ID를 붙여 넣습니다.
4. 본인 정보를 넣지 않습니다. 사용자 이름이 든 절대 경로, 호스트 이름·주소, 키·비밀번호, `projects/`의 내용은 올리지 않습니다.
5. 직접 만들지 않은 자료(데이터시트 발췌, 제조사 3D 모델, KiCad 라이브러리 요소)를 넣으면 [`NOTICE.md`](NOTICE.md)에 한 줄을 추가합니다.
6. `README.md`를 고치면 `README.ko.md`도 함께 고칩니다.

풀 리퀘스트 하나에는 한 가지 주제만 담고, 어떻게 확인했는지 적어 주세요. 커밋 메시지는 한국어, 영어 모두 됩니다.

### 라이선스

기여한 내용은 [MIT 라이선스](LICENSE)로 공개됩니다. 외부 자료는 [`NOTICE.md`](NOTICE.md)에 적힌 각자의 조건을 따릅니다.

### 보안

취약점은 공개 이슈로 올리지 마세요. [`SECURITY.md`](SECURITY.md)를 봐 주세요.
