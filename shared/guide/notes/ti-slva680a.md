# ESD Protection Layout Guide (SLVA680A, 2022-04)

- 발행처: Texas Instruments
- URL: https://www.ti.com/lit/an/slva680a/slva680a.pdf
- 조회일: 2026-12-29
- 종류: 제조사 응용 노트
- 신뢰도 메모: 높음
- 읽은 이: Claude. 인용은 도구로 원문 글자와 대조했다(쪽 번호는 PDF 파일의 쪽 순서).

## 요약

보호 소자 배치를 인덕턴스 넷으로 나눠 설명한다. 커넥터 가까이, 보호할 IC는 그보다 훨씬 멀리, 스텁 없이 직접 지나가게 하라고 한다. 거리 숫자는 주지 않는다.

## 원문 인용

| 절 | 쪽 | 뜻 |
|---|---|---|
| 2.1 | p.4 | 커넥터에 최대한 가깝게(숫자 없음) |
| | | "Place the TVS as near to the connector as design rules allow" |
| 2.1 | p.4 | IC까지 거리 > 커넥터까지 거리 |
| | | "Place the Protected IC much further from the TVS than the TVS is to the connector" |
| 2.1 | p.4 | 스텁 금지 |
| | | "Do not use stubs between the TVS and the Protected Line, route directly from the ESD Source to the TVS" |
| 2.2 | p.5 | 커넥터–TVS 구간은 보호 안 된 배선 금지 구역 |
| | | "the PCB designer should consider this region a Keep-Out area for unprotected PCB traces" |
