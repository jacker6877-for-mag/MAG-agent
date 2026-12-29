# PCB Layout Techniques of Buck Converter (60AN066E Rev.004)

- 발행처: ROHM
- URL: https://fscdn.rohm.com/en/products/databook/applinote/ic/power/switching_regulator/converter_pcb_layout_appli-e.pdf
- 조회일: 2026-12-29
- 종류: 제조사 응용 노트
- 신뢰도 메모: 높음
- 읽은 이: Claude. 인용은 도구로 원문 글자와 대조했다(쪽 번호는 PDF 파일의 쪽 순서).

## 요약

벅 컨버터 배치 일반론. 바이패스 캡은 핀 옆, 큰 입력 캡은 2 cm까지 떨어져도 된다고 구분한다. 1oz 구리에서 1 A당 1 mm 선폭, 비아는 원둘레 기준 1 A당 2 mm를 권한다.

## 원문 인용

| 절 | 쪽 | 뜻 |
|---|---|---|
| 3 입력 캡 | p.1 | 벌크 입력 캡은 바이패스 캡에서 약 2 cm까지 가능 |
| | | "large capacitance capacitor CIN can be separated about 2cm from CBYPASS that supplies most of the pulse-current" |
| 3 입력 캡 | p.3 | 입력·출력 캡 접지 1~2 cm 이상 분리 |
| | | "Therefore placing ground of CIN and CO must be separated from each other by at least 1cm to 2cm." |
| 4 열 비아 | p.3 | 열 비아 간격 약 1.2 mm |
| | | "Spacing between thermal via is about 1.2mm and placed directly below the thermal pad which is at the reverse-side of IC." |
| 4 열 비아 | p.3 | 열 비아 안지름 0.3 mm |
| | | "thermal via with small-diameter, inner diameter of 0.3mm which can fill solder, is recommended" |
| 선폭 | p.5 | 2 A, 35 µm, 20 °C 상승: 0.53 mm |
| | | "when 2A current is flowing through the wire with conductor thickness of 35µm, keeping conductor width of 0.53mm is suitable to prevent temperature to rise by 20°C" |
| 선폭 | p.5 | 여유 있는 권장 폭 1 mm/A (1oz) |
| | | "for 1 ounce (35µm) board conductor, width more than 1mm per 1A, and for 2 ounce (70µm) board conductor, width more than 0.7mm per 1A is used for wiring" |
| 10-3 비아 전류 | p.10 | 비아는 원둘레(π × 지름) 기준 2 mm/A |
| | | "But in case of via, half of the thickness is metal planting, so conductor width of more than 2mm/A is recommended." |
