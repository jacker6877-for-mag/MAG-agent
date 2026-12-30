# AN-1149 Layout Guidelines for Switching Power Supplies (SNVA021C, 2013-04)

- 발행처: Texas Instruments
- URL: https://www.ti.com/lit/an/snva021c/snva021c.pdf
- 조회일: 2026-12-29
- 종류: 제조사 응용 노트
- 신뢰도 메모: 높음
- 읽은 이: Claude. 인용은 도구로 원문 글자와 대조했다(쪽 번호는 PDF 파일의 쪽 순서).

## 요약

스위칭 전원 배치 요점. 전력 배선은 1 A당 최소 15 mil, 층을 바꿀 때 비아 하나에 200 mA로 본다. 피드백·보상 부품은 IC 가까이, 인덕터에서는 멀리 두라고 하지만 거리 숫자는 없다.

## 원문 인용

| 절 | 쪽 | 뜻 |
|---|---|---|
| 5 Traces and Ground Plane | p.2 | 선폭 0.381 mm/A. 구리 두께·온도 상승·층 조건을 밝히지 않음(표준 PCB라고만 함) |
| | | "make the traces an absolute minimum of 15 mils (0.381mm) per Ampere" |
| 5 Traces and Ground Plane | p.2 | 비아 하나에 200 mA |
| | | "It is good practice to use one standard via per 200 mA of current" |
| 4 Compensation | p.2 | 보상 부품은 IC 가까이(숫자 없음) |
| | | "If external compensation components are needed for stability, they should also be placed closed to the IC." |
| 2 Feedback | p.2 | 피드백 배선은 인덕터에서 멀리(숫자 없음) |
| | | "Try to run the feedback trace as far from the inductor and noisy power traces as possible." |
