# PCB Layout Essential Check sheet for Switching Regulator (66AN015E Rev.001, 2023-07)

- 발행처: ROHM
- URL: https://fscdn.rohm.com/en/products/databook/applinote/ic/power/switching_regulator/swregpcb_layout_essentialchecksheet_an-e.pdf
- 조회일: 2026-12-29
- 종류: 제조사 응용 노트
- 신뢰도 메모: 높음. 조사한 자료 가운데 숫자가 가장 많다. 스위칭 레귤레이터 전용
- 읽은 이: Claude. 인용은 도구로 원문 글자와 대조했다(쪽 번호는 PDF 파일의 쪽 순서).

## 요약

스위칭 레귤레이터 배치를 네 항목 점검표로 정리했다. 입력 고리 길이, 스위칭 노드 크기, 입력·출력 캡 접지 거리, 피드백 저항 거리를 모두 숫자로 준다. 입력 고리 값은 VIN 배선과 GND 배선 길이의 합이다.

## 원문 인용

| 절 | 쪽 | 뜻 |
|---|---|---|
| 점검표 1 | p.1 | 입력 캡 배선 길이 합 6 mm 미만(동기식) |
| | | "VIN length + GND length < 6mm (10mm or less for asynchronous buck)" |
| 점검표 1 설명 | p.2 | 한쪽 3 mm로 본 예 |
| | | "assuming that the yellow wiring section length is 3 mm (x2), the total loop length is 9 mm" |
| 점검표 1 설명 | p.3 | 배선 인덕턴스 약 1 nH/mm |
| | | "As a guideline for parasitic inductance, 1nH/mm(Cupper foil thickness = 35μm) is common" |
| 점검표 2 (표의 칸을 이어 붙임) | p.1 | SW 노드 각 구간 4 mm 이내, 면적 100 mm² 이하 권장(desirable), 인덕터 아래 부품면 구리 없음 |
| | | "Within each 4mm 100mm2 or less is desirable No Cu pattern on part surface (Note 2)" |
| 점검표 3 (표의 칸을 이어 붙임) | p.1 | 입력·출력 캡 접지 간 10 mm 초과, 출력 캡은 인덕터·다이오드에서 3 mm 이내 |
| | | "Over 10mm Within 3mm" |
| 점검표 4 (표의 칸을 이어 붙임) | p.1 | 분압 저항은 FB 핀에서 각 4 mm 이내, 잡음원에서 10 mm 이상 |
| | | "Within each 4mm 10mm or more is desirable" |
| 점검표 4 설명 | p.5 | 10 mm는 인덕터·다이오드까지 거리 |
| | | "The arrows of Criteria #4-1 mean a distance of at least 10 mm to L and at least 10 mm to Di, respectively." |
| 점검표 4 설명 | p.5 | 4 mm는 FB와 두 저항 사이 각각. 그림의 화살표를 'length'로 불러 직선거리인지 배선 길이인지 불분명 |
| | | "two arrows of Criteria #4-2 that are between FB-R1 and FB-R2 mean no more than 4mm each" |
