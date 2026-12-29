# ESP32-S3 Hardware Design Guidelines: PCB Layout Design

- 발행처: Espressif
- URL: https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/pcb-layout-design.html
- 조회일: 2026-12-29
- 종류: 제조사 설계 지침
- 신뢰도 메모: 높음. 최신 온라인판. 칩 직접 실장 조건이 많다
- 읽은 이: Claude. 인용은 도구로 원문 글자와 대조했다(온라인 문서라 쪽 없음).

## 요약

ESP32-S3 보드 배치 지침. 전원 폭, 접지 패드 비아 수, 크리스털 간격, 안테나 여유를 숫자로 준다. 크리스털은 칩 클럭 핀에서 2.0 mm 이상 떨어지라고 해, 무조건 가깝게가 아니라는 점이 특이하다.

## 원문 인용

| 절 | 쪽 | 뜻 |
|---|---|---|
| Power | - | 주 전원 폭 0.635 mm 이상 |
| | | "The width of the main power traces should be no less than 25 mil." |
| Power | - | 칩 접지 패드 비아 9개 이상 |
| | | "The ground pad at the bottom of the chip should be connected to the ground plane through at least nine ground vias." |
| Crystal | - | 크리스털–클럭 핀 간격 2.0 mm 이상 |
| | | "The gap should be at least 2.0 mm." |
| Crystal | - | 크리스털 아래 배선 금지 |
| | | "Do not route high-frequency digital signal traces under the crystal. It is best not to route any signal trace under the crystal." |
| Module | - | PCB 안테나 여유 15 mm |
| | | "A clearance of at least 15 mm is recommended in all directions." |
| USB | - | USB 층 전환마다 접지 비아 한 쌍 |
| | | "If vias are necessary, add a pair of ground return vias at each transition point." |
