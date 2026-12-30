# PCB Layout for TVS Diodes (66AN067E Rev.001, 2023-12)

- 발행처: ROHM
- URL: https://fscdn.rohm.com/en/products/databook/applinote/discrete/diodes/pcb_layout_for_tvs_diodes_an-e.pdf
- 조회일: 2026-12-29
- 종류: 제조사 응용 노트
- 신뢰도 메모: 높음. 시뮬레이션 근거
- 읽은 이: Claude. 인용은 도구로 원문 글자와 대조했다(쪽 번호는 PDF 파일의 쪽 순서).

## 요약

커넥터에서 TVS까지 50 mm(폭 0.5 mm)면 52 nH가 되어 첫 봉우리 전압이 3.4 kV까지 오르는 모의 결과를 보인다. 상한을 주지는 않지만 50 mm가 실패 예라는 근거다.

## 원문 인용

| 절 | 쪽 | 뜻 |
|---|---|---|
| 1 | p.2 | 50 mm 배선은 52 nH |
| | | "the parasitic inductance is 52 nH between the connector and D1 in the layout in Figure 2 if a wiring length of 50 mm and wiring width of 0.5 mm are assumed" |
| 1 | p.2 | 그 조건에서 보호 실패 |
| | | "the electricity generated due to the parasitic inductance increases the first peak voltage up to 3.4 kV and the voltage is not clamped by the TVS diode" |
