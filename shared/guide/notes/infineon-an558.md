# AN558 MEMS microphone electrical implementation (v01_00)

- 발행처: Infineon (Mouser 배포본)
- URL: https://www.mouser.com/pdfDocs/Infineon-AN558_MEMS_Electrical_Implementation-AN-v01_00-EN.pdf
- 조회일: 2026-12-29
- 종류: 제조사 응용 노트
- 신뢰도 메모: 높음
- 읽은 이: Claude. 인용은 도구로 원문 글자와 대조했다(쪽 번호는 PDF 파일의 쪽 순서).

## 요약

MEMS 마이크 전기 연결 안내. 전원에 0.1 µF와 작은 RF용 캡을 두고 가장 작은 값이 마이크에 가장 가깝게 한다. 접지는 패드 위 비아로 바로 면에 잇는다. 디지털 배선과의 거리 숫자는 없다.

## 원문 인용

| 절 | 쪽 | 뜻 |
|---|---|---|
| 아날로그 | p.3 | 가장 작은 캡이 가장 가깝게 |
| | | "the power supply filtering capacitors should be placed physically as close to the microphone as possible, the smallest value one closest to the microphone" |
| 아날로그 | p.3 | RF용 50~100 pF 추가 |
| | | "Additional smaller value capacitors (50 - 100pF) may be needed on the power supply line to filter out RF disturbances." |
| 디지털 | p.7 | 접지 패드 바로 위 비아 |
| | | "should be connected to the circuit board ground plane with vias that are directly on the microphone ground pad; traces should be avoided" |
