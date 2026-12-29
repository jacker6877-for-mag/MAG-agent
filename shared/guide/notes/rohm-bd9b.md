# PCB Layout for BD9B100MUV, BD9B200MUV, BD9B300MUV, … (2015-07 Rev.001)

- 발행처: ROHM
- URL: https://fscdn.rohm.com/en/products/databook/applinote/ic/power/switching_regulator/bd9bxxx_pcb-e.pdf
- 조회일: 2026-12-29
- 종류: 제조사 응용 노트(소자 계열)
- 신뢰도 메모: 높음. 해당 벅 IC 계열 전용
- 읽은 이: Claude. 인용은 도구로 원문 글자와 대조했다(쪽 번호는 PDF 파일의 쪽 순서).

## 요약

벅 IC 계열의 배치 설명. 바이패스 캡을 VIN 핀에서 1 mm 이내까지도 붙이고 IC와 같은 면에 두라고 한다. 피드백 배선은 인덕터 바로 아래나 나란히 지나가지 않게 한다.

## 원문 인용

| 절 | 쪽 | 뜻 |
|---|---|---|
| 입력 캡 | p.1 | 1 mm 이내, 같은 면 |
| | | "The bypass capacitor should be brought as close to the VIN pin as possible (even within 1 mm) and positioned on the same surface as the IC." |
| 피드백 | p.2 | 인덕터 아래·나란히 배선 금지 |
| | | "it is recommended to avoid wiring directly under and parallel to the inductor to prevent capacitive coupling" |
