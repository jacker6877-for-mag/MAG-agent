# Common Noise Issues in Audio Codecs (SLAA749, 2017-07)

- 발행처: Texas Instruments
- URL: https://www.ti.com/lit/an/slaa749/slaa749.pdf
- 조회일: 2026-12-29
- 종류: 제조사 응용 노트
- 신뢰도 메모: 높음. 접지면 분할 권고는 다른 TI 자료와 다르다
- 읽은 이: Claude. 인용은 도구로 원문 글자와 대조했다(쪽 번호는 PDF 파일의 쪽 순서).

## 요약

코덱 잡음 대책. 접지면을 둘로 나눠 0 Ω이나 좁은 배선으로 잇고 신호를 구역별로 나누라고 한다. 접지면은 나누지 않는다는 SLYT512 쪽 권고와 부딪힌다.

## 원문 인용

| 절 | 쪽 | 뜻 |
|---|---|---|
| 2.1 | p.4 | 접지면 분할 권고(다른 자료와 상충) |
| | | "Separate the ground plane into two different planes. Then, join both planes with a 0-Ω resistor or a single, small ground trace." |
| 2.1 | p.4 | 신호 구역 분리 |
| | | "Separate the digital activity from the analog activity." |
