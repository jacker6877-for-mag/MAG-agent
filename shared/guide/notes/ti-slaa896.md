# PCB Layout Guidelines for TAS2xxx Series Class-D Boosted Audio Amplifier (SLAA896, 2020-01)

- 발행처: Texas Instruments
- URL: https://www.ti.com/lit/an/slaa896/slaa896.pdf
- 조회일: 2026-12-29
- 종류: 제조사 응용 노트
- 신뢰도 메모: 높음. D급 앰프 계열 전용
- 읽은 이: Claude. 인용은 도구로 원문 글자와 대조했다(쪽 번호는 PDF 파일의 쪽 순서).

## 요약

D급 앰프의 디커플링을 고리 인덕턴스로 설명하고, 가장 작은 캡을 핀에서 1 mm 미만에 두라고 한다. 핀별 허용 인덕턴스 표가 있어 거리 숫자의 물리적 이유를 보여 준다.

## 원문 인용

| 절 | 쪽 | 뜻 |
|---|---|---|
| 디커플링 | p.4 | 가장 작은 캡 1 mm 미만 |
| | | "The expectation from the system design is that the smallest decoupling cap is placed less than 1 mm of distance from the device pin and any further caps are placed next to it as close as possible." |
| 디커플링 | p.4 | 캡 접지 비아 여러 개, 패드 가까이 |
| | | "Using multiple vias to connect the capacitor to ground helps in reducing parasitic inductance because of multiple parallel via connections. Vias should be placed as close to capacitor pad as possible." |
| 전원 배선 | p.3 | 전원 배선 0.51~0.76 mm, 별 모양 분배 |
| | | "AVDD/VDD and IOVDD must be routed from the PMIC/source as star-connected thick traces (20–30 mils)" |
| 스피커 출력 | p.7 | 출력 배선 폭 0.76 mm 이상, 두 층 |
| | | "Class-D output signals should be routed at least 30 mil wide in two layers." |
