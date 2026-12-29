# Tiva C Series TM4C123x System Design Guidelines (SPMA059, 2013-10)

- 발행처: Texas Instruments
- URL: https://www.ti.com/lit/an/spma059/spma059.pdf
- 조회일: 2026-12-29
- 종류: 제조사 설계 지침
- 신뢰도 메모: 높음. MCU 보드 전체를 다룬다
- 읽은 이: Claude. 인용은 도구로 원문 글자와 대조했다(쪽 번호는 PDF 파일의 쪽 순서).

## 요약

MCU 보드 설계 지침. 크리스털 배선 길이의 목표와 상한을 숫자로 주는 드문 자료다. 디커플링은 VDD·GND 핀 쌍마다 하나, 최소한 패키지 각 변에 하나를 요구한다.

## 원문 인용

| 절 | 쪽 | 뜻 |
|---|---|---|
| 3.7.2 | p.29 | 크리스털 배선 목표 6 mm, 상한 18 mm |
| | | "Ideal trace length is less than 0.25 in or 6 mm. Do not exceed 0.75 in or 18 mm." |
| 디커플링 | p.22 | 핀 쌍마다 캡 하나 |
| | | "For optimal performance, locate one decoupling capacitor adjacent to each VDD power and ground pin pair." |
| 디커플링 | p.22 | MCU 벌크 합계 2~22 µF |
| | | "The combined VDD and VDDA bulk capacitance of the microcontroller is typically between 2 μF and 22 μF" |
| 디커플링 | p.22 | 세라믹 캡은 전압이 오르면 용량 감소 |
| | | "The capacitance of most ceramic capacitors decreases with increasing voltage." |
| 3.8.1 | p.30 | 디버그 커넥터 1.27 mm 2 × 5 |
| | | "uses a 0.05-in, half-pitch 2x5 connector known as the Cortex Debug Connector" |
