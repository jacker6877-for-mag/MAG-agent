# ADV7182 Data Sheet (Rev. C)

- 발행처: Analog Devices
- URL: https://www.analog.com/media/en/technical-documentation/data-sheets/adv7182.pdf
- 조회일: 2026-12-29
- 종류: 데이터시트(레이아웃 절)
- 신뢰도 메모: 높음. 영상 디코더지만 일반 원칙으로 서술
- 읽은 이: Claude. 인용은 도구로 원문 글자와 대조했다(쪽 번호는 PDF 파일의 쪽 순서).

## 요약

전원 핀마다 약 0.5 cm 안에 디커플링 캡을 두고 반대 면에는 두지 말라고 한다. 전류는 전원면에서 캡을 거쳐 핀으로 가게 한다.

## 원문 인용

| 절 | 쪽 | 뜻 |
|---|---|---|
| PCB Layout Recommendations | p.94 | 전원 핀마다 약 5 mm 이내 |
| | | "The fundamental idea is to have a decoupling capacitor within about 0.5 cm of each power pin." |
| PCB Layout Recommendations | p.94 | 반대 면 배치 피하기 |
| | | "avoid placing the capacitor on the opposite side of the PCB from the ADV7182 because doing so interposes inductive vias in the path" |
| PCB Layout Recommendations | p.94 | 전원 → 캡 → 핀 순서 |
| | | "Flow current from the power plane to the capacitor and then to the power pin." |
