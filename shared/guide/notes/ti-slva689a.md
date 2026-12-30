# I2C Bus Pull-Up Resistor Calculation (SLVA689A)

- 발행처: Texas Instruments
- URL: https://www.ti.com/lit/an/slva689a/slva689a.pdf
- 조회일: 2026-12-29
- 종류: 제조사 응용 노트
- 신뢰도 메모: 높음
- 읽은 이: Claude. 인용은 도구로 원문 글자와 대조했다(쪽 번호는 PDF 파일의 쪽 순서).

## 요약

I2C 풀업의 최대값은 버스 용량과 상승 시간, 최소값은 구동 전류로 정한다. Rp(max) = tr / (0.8473 × Cb).

## 원문 인용

| 절 | 쪽 | 뜻 |
|---|---|---|
| 2 | p.3 | 최대값은 버스 용량과 상승 시간이 정함 |
| | | "The maximum pullup resistance is limited by the bus capacitance (Cb) due to I2C standard rise time specifications." |
