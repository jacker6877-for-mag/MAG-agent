# General hardware design/BGA PCB design/BGA decoupling (SPRABV2, 2019-02)

- 발행처: Texas Instruments
- URL: https://www.ti.com/lit/an/sprabv2/sprabv2.pdf
- 조회일: 2026-12-29
- 종류: 제조사 응용 노트
- 신뢰도 메모: 높음. BGA 프로세서 조건
- 읽은 이: Claude. 인용은 도구로 원문 글자와 대조했다(쪽 번호는 PDF 파일의 쪽 순서).

## 요약

전원·접지면이 있는 BGA 보드에서는 IC까지의 거리보다 캡 패드에서 면까지의 배선 길이가 더 중요하다고 적는다. 직선거리만으로 판정할 때의 한계를 알려 주는 자료다.

## 원문 인용

| 절 | 쪽 | 뜻 |
|---|---|---|
| 3 | p.3 | 거리보다 캡 배선 길이가 중요 |
| | | "Short capacitor trace length is the most important measure of inductance in most PCB systems. Placement in relation to the BGA is also important, but not as important as trace length." |
| 6 Summary | p.5 | 벌크 캡 수량 |
| | | "Use one 15 µF or larger bulk cap for every 10 or so power balls, placed as closely as practical to the chip." |
| 6 Summary | p.2 | 탄탈·전해 캡 정격 2배 |
| | | "In other words you generally want to pick a voltage that is substantially higher (2x) than the voltage being applied to the cap." |
| 5.2 | p.4 | 비드 앞뒤에 캡 |
| | | "Ferrite beads should be used in between two capacitors to ground." |
