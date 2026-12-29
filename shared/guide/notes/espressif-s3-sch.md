# ESP32-S3 Hardware Design Guidelines: Schematic Checklist

- 발행처: Espressif
- URL: https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html
- 조회일: 2026-12-29
- 종류: 제조사 설계 지침
- 신뢰도 메모: 높음
- 읽은 이: Claude. 인용은 도구로 원문 글자와 대조했다(온라인 문서라 쪽 없음).

## 요약

회로 점검표. 리셋(CHIP_PU) RC의 값과, 전원 상승이 느릴 때 전압 감시 IC를 쓰라는 조건이 있다.

## 원문 인용

| 절 | 쪽 | 뜻 |
|---|---|---|
| Chip Power-up | - | 리셋 RC 10 kΩ / 1 µF |
| | | "The recommended setting for the RC delay circuit is usually R = 10 kΩ and C = 1 μF." |
