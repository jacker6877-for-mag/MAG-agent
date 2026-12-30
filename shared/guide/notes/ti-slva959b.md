# Best Practices for Board Layout of Motor Drivers (SLVA959B, 2021-10)

- 발행처: Texas Instruments
- URL: https://www.ti.com/lit/an/slva959b/slva959b.pdf
- 조회일: 2026-12-29
- 종류: 제조사 응용 노트
- 신뢰도 메모: 높음. 모터 드라이버용이라 스위칭 전류가 큰 조건
- 읽은 이: Claude. 인용은 도구로 원문 글자와 대조했다(쪽 번호는 PDF 파일의 쪽 순서).

## 요약

모터 드라이버 보드의 접지·열·캡 배치를 다룬다. 바이패스 캡은 소자와 같은 면에 두고, 캡과 핀 사이에 비아를 넣지 말라고 한다. 거리는 5 mm 미만으로 숫자를 준다(배선 길이인지 직선거리인지는 안 밝힘).

## 원문 인용

| 절 | 쪽 | 뜻 |
|---|---|---|
| 바이패스 캡 | p.20 | 캡 거리 5 mm 미만(모터 드라이버용) |
| | | "The closer the bypass capacitor, the better (less than 0.5 cm, 0.2 in)" |
| 바이패스 캡 | p.20 | 같은 면, 캡–핀 사이 비아 금지 |
| | | "Make sure bypass capacitors are on the same layer as active components for best results. Do not place a via between the bypass capacitor pin and the IC supply or ground pin." |
| 2.5 Thermal Via Width | p.10 | 열 비아 패드 0.508 / 구멍 0.203 mm |
| | | "recommends having thermal vias directly beneath the thermal pad that are 20 mil in diameter with a hole size of 8 mil" |
