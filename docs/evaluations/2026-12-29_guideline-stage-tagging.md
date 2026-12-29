# 근거 묶음 16개: 배치·배선 지침에 `stage`·`check` 붙이기 (2026-12-29)

## 결론

- 묶음 16개의 지침 470개 가운데 **87개**가 배치·배선·면적을 말한다. 이 87개에 `stage`와 `check`를 붙였다. 배치·배선·면적 지침이 하나도 없는 묶음은 없다.
- 확인 방법: `manual` 46, `plane` 16, `near` 14, `via` 4, `width` 3, `keepout` 2, `area` 1, `figure` 1. 지금 도구가 잴 수 있는 종류는 `near`(와 `same_side`)뿐이라, 나머지 73개는 에이전트가 캡처로 답해야 한다.
- Codex 독립 분류와 **66개**가 달랐다. 지침인지 아닌지가 다른 것 13개, 단계·종류가 다른 것 42개, 역할·핀만 다른 것 11개다.
- 다시 읽은 결과 내 분류 유지 54개, Codex대로 4개, 둘을 합치거나 새로 고침 4개, 검토 뒤 수정 4개다.
- 검토에서 8개를 추가로 붙였고(위 87개에 포함), `layout_decap_loop`를 `near`에서 `manual`로 바꿨다.
- 인용문만으로 정할 수 없어 `manual`로 둔 것은 2개다: SK6812MINIRGBW-WS-P6-A/`decoupling_each`, SN74LVC1T45DBVR/`ringing`.

| 묶음 | 지침 | 붙임 | place | route | mech | sch | manual | Codex와 다름 |
|---|---|---|---|---|---|---|---|---|
| BQ25185DLHR | 63 | 6 | 4 | 3 | 0 | 2 | 1 | 3 |
| ES8311 | 20 | 2 | 2 | 1 | 0 | 1 | 1 | 1 |
| ESP32-S3-MINI-1U-N4R2 | 50 | 7 | 4 | 4 | 0 | 3 | 4 | 4 |
| ESP32-S3-WROOM-1U-N8R2 | 47 | 7 | 4 | 4 | 0 | 3 | 4 | 8 |
| IM73A135V01XTSA1 | 21 | 4 | 4 | 0 | 2 | 1 | 2 | 4 |
| MAX98357AETE+T | 28 | 5 | 1 | 4 | 0 | 1 | 1 | 2 |
| OPA2320AIDGKT | 19 | 6 | 4 | 3 | 0 | 1 | 6 | 6 |
| SK6812MINIRGBW-WS-P6-A | 18 | 2 | 2 | 0 | 0 | 2 | 2 | 1 |
| SN74LVC1T45DBVR | 21 | 4 | 3 | 3 | 0 | 3 | 4 | 3 |
| TLV75533PDQNR | 26 | 6 | 3 | 4 | 0 | 2 | 3 | 4 |
| TLV75733PDRVR | 33 | 10 | 4 | 7 | 1 | 2 | 3 | 7 |
| TPD4E05U06DQAR | 16 | 5 | 1 | 4 | 0 | 1 | 5 | 6 |
| TPS26621DRCR | 42 | 12 | 8 | 9 | 0 | 3 | 6 | 9 |
| TPS7A20285PDBVR | 27 | 5 | 3 | 2 | 1 | 1 | 1 | 3 |
| TPS7A8101DRBR | 35 | 5 | 3 | 3 | 1 | 2 | 2 | 4 |
| TSD05CDYFR | 4 | 1 | 1 | 1 | 0 | 0 | 1 | 1 |
| **합계** | 470 | 87 | 51 | 52 | 5 | 28 | 46 | 66 |

한 지침에 단계가 여럿일 수 있어 단계별 수의 합은 붙인 수보다 크다.

## 분류 기준

- `text`와 `source.quote`의 내용으로 골랐고 id 이름은 쓰지 않았다.
- 값과 위치를 함께 말하는 지침은 `sch`도 붙였다. 배선을 짧게 하라는 지침은 부품 위치가 길이를 정하므로 `place`도 붙였다.
- 전원에서 멀면 캐패시터를 키우라는 지침은 거리가 조건이므로 `place`에 붙이고 `manual`로 두었다.
- 역할·핀 이름은 그 묶음의 전형 회로와 핀 표에 있는 것만 썼다. 인용문·지침 글에 부품-핀 거리 수치가 없어 `max`는 한 곳에도 넣지 않았다.
- `near`가 역할·핀을 여러 개 적은 경우, 어느 부품이 어느 핀에 붙는지는 전형 회로의 연결을 따른다.

## Codex 실행

- 묶음마다 `stage`·`check`가 없는 `ref.yaml` 하나만 주고 `codex exec`(읽기 전용)로 차례로 돌렸다. 16개 모두 첫 실행에 성공했고, 빠뜨린 id는 없다. 모델은 gpt-6-luna.
- 내 분류는 Codex 결과를 보기 전에 끝냈고, 프롬프트에 넣지 않았다. 다만 종류의 뜻풀이는 내가 썼으므로 그 부분은 독립이 아니다.
- 뜻이 모호한 문구 16곳은 Codex 결과를 읽기 전에 데이터시트의 그 쪽 앞뒤 문장도 읽었다.

## 다른 항목과 판정

`내 분류`는 Codex를 보기 전의 것이다. 인용은 해당 행 바로 아래에 있다.

| 지침 | 내 분류 | Codex | 결정 | 근거 |
|---|---|---|---|---|
| BQ25185DLHR/`csys_min` | sch, place<br>`near`<br>역할 CSYS<br>핀 SYS, GND | place<br>`near`<br>역할 CSYS<br>핀 GND, SYS | 내 분류 유지: sch, place<br>`near`<br>역할 CSYS<br>핀 SYS, GND | 값이나 부품 자체도 요구하므로 회로 단계에도 남김 |
| | | | | 인용(p.4): "Connect at least a 10µF ceramic capacitor" |
| BQ25185DLHR/`cap_dielectric` | sch, place<br>`near`<br>역할 CIN<br>핀 IN, GND | place<br>`near`<br>역할 CIN<br>핀 IN | 내 분류 유지: sch, place<br>`near`<br>역할 CIN<br>핀 IN, GND | 값이나 부품 자체도 요구하므로 회로 단계에도 남김. 문구가 접지 핀도 함께 말해 GND 포함 |
| | | | | 인용(p.21): "Low ESR ceramic capacitors, such as X7R or X5R, are preferred" |
| BQ25185DLHR/`layout_button_gnd` | place, route<br>`manual`<br>핀 GND | route<br>`manual`<br>핀 TS/MR | 내 분류 유지: place, route<br>`manual`<br>핀 GND | 문구가 말하는 것은 단추의 GND 연결이라 핀은 GND. 단추 위치도 관련되어 배치 포함 |
| | | | | 인용(p.23): "The pushbutton GND must be connected as close to the device as possible." |
| ES8311/`analog_device_layout` | sch, place, route<br>`plane`<br>역할 R_GND<br>핀 AGND | sch, place, route<br>`manual`<br>역할 R_GND<br>핀 AGND | Codex대로: sch, place, route<br>`manual`<br>역할 R_GND<br>핀 AGND | 재는 기준이 문구에 없어 `plane`으로 단정할 수 없음 |
| | | | | 인용(p.4): "In the layout, chip is treated as a analog device" |
| ESP32-S3-MINI-1U-N4R2/`entry_cap` | sch, place<br>`manual` | place<br>`manual`<br>역할 ESD diode and capacitor | 내 분류 유지: sch, place<br>`manual` | 전원 입구에 놓을 부품과 값을 말함. 배선 요구는 없고, 해당 부품은 parts에 없어 역할 칸을 비움. 값이나 부품 자체도 요구하므로 회로 단계에도 남김 |
| | | | | 인용(p.8): "at least 10 μF capacitor at the main power entrance" |
| ESP32-S3-MINI-1U-N4R2/`epad_gnd_optional` | route<br>`plane`<br>핀 EPAD | route<br>`manual`<br>핀 EPAD | 내 분류 유지: route<br>`plane`<br>핀 EPAD | 열 패드를 접지 구리에 납땜하는 내용이라 `plane`으로 볼 수 있음 |
| | | | | 인용(p.41): "Soldering the EPAD to the ground of the base board is not a must" |
| ESP32-S3-MINI-1U-N4R2/`en_trace_short` | place, route<br>`manual`<br>핀 EN | route<br>`manual`<br>핀 EN | 내 분류 유지: place, route<br>`manual`<br>핀 EN | 배선 길이는 부품 위치가 정하므로 배치 단계에서도 봐야 함 |
| | | | | 인용(p.11): "make the CHIP_PU trace as short as possible" |
| ESP32-S3-MINI-1U-N4R2/`usb_rc_reserve` | sch, place<br>`near`<br>역할 R4, R6, C5, C6<br>핀 IO19, IO20 | place<br>`near`<br>역할 series resistor and capacitor<br>핀 IO19, IO20 | 내 분류 유지: sch, place<br>`near`<br>역할 R4, R6, C5, C6<br>핀 IO19, IO20 | R4·R6·C5·C6이 전형 회로에 USB 직렬 저항·접지 캐패시터로 있음. 값이나 부품 자체도 요구하므로 회로 단계에도 남김 |
| | | | | 인용(p.22): "(initial value can be 22/33 Ω) and capacitors to ground on the traces" |
| ESP32-S3-WROOM-1U-N8R2/`entry_cap` | sch, place<br>`manual` | place, route<br>`manual` | 내 분류 유지: sch, place<br>`manual` | 전원 입구에 놓을 부품과 값을 말함. 배선 요구는 없고, 해당 부품은 parts에 없어 역할 칸을 비움. 값이나 부품 자체도 요구하므로 회로 단계에도 남김 |
| | | | | 인용(p.8): "at least 10 μF capacitor at the main power entrance" |
| ESP32-S3-WROOM-1U-N8R2/`adc_filter_cap` | 아님 | sch, place, route<br>`manual`<br>핀 ADC pins | 내 분류 유지: 아님 | 핀과 GND 사이에 단다는 연결·값만 말하고 위치 문구가 없음. 같은 문구를 MINI 묶음에서는 Codex도 아니라고 함 |
| | | | | 인용(p.21): "Please add a 0.1 μF filter capacitor between ESP pins and ground" |
| ESP32-S3-WROOM-1U-N8R2/`en_trace_short` | place, route<br>`manual`<br>핀 EN | route<br>`manual`<br>핀 EN | 내 분류 유지: place, route<br>`manual`<br>핀 EN | 배선 길이는 부품 위치가 정하므로 배치 단계에서도 봐야 함 |
| | | | | 인용(p.11): "make the CHIP_PU trace as short as possible" |
| ESP32-S3-WROOM-1U-N8R2/`power_monitor` | 아님 | sch, place<br>`manual` | 검토 뒤 수정: sch, place<br>`manual` | 감시 IC 자리를 두라는 내용이라 배치에서도 보이게 함. 위치는 문서에 없음 |
| | | | | 인용(p.12): "the threshold of the power monitor chip is recommended to be around 3.0 V" |
| ESP32-S3-WROOM-1U-N8R2/`gpio0_pullup` | 아님 | sch, place<br>`manual`<br>핀 IO0 | 내 분류 유지: 아님 | 'place'는 저항을 단다는 뜻이고 위치 요구가 아님. MINI 묶음에서는 Codex도 아니라고 함 |
| | | | | 인용(p.18): "It is recommended to place a pull-up resistor at the GPIO0 pin." |
| ESP32-S3-WROOM-1U-N8R2/`gpio0_no_big_cap` | 아님 | sch, place<br>`manual`<br>핀 IO0 | 내 분류 유지: 아님 | 캐패시터 값 제한. MINI 묶음에서는 Codex도 아니라고 함 |
| | | | | 인용(p.18): "Do not add high-value capacitors at GPIO0" |
| ESP32-S3-WROOM-1U-N8R2/`usb_rc_reserve` | sch, place<br>`near`<br>역할 R4, R6, C5, C6<br>핀 IO19, IO20 | sch, place, route<br>`near`<br>핀 IO19, IO20 | 내 분류 유지: sch, place<br>`near`<br>역할 R4, R6, C5, C6<br>핀 IO19, IO20 | R4·R6·C5·C6이 전형 회로에 USB 직렬 저항·접지 캐패시터로 있음. 값이나 부품 자체도 요구하므로 회로 단계에도 남김 |
| | | | | 인용(p.22): "(initial value can be 22/33 Ω) and capacitors to ground on the traces" |
| ESP32-S3-WROOM-1U-N8R2/`epad_gnd_optional` | route<br>`plane`<br>핀 EPAD | sch, route<br>`manual`<br>핀 EPAD | 내 분류 유지: route<br>`plane`<br>핀 EPAD | 열 패드를 접지 구리에 납땜하는 내용이라 `plane`으로 볼 수 있음 |
| | | | | 인용(p.41): "Soldering the EPAD to the ground of the base board is not a must" |
| IM73A135V01XTSA1/`cvdd_bypass` | sch, place<br>`near`<br>역할 CVDD<br>핀 VDD | place<br>`near`<br>역할 CVDD<br>핀 VDD | 내 분류 유지: sch, place<br>`near`<br>역할 CVDD<br>핀 VDD | 값이나 부품 자체도 요구하므로 회로 단계에도 남김 |
| | | | | 인용(p.8): "A 100nF bypass capacitor(CVDD) should be placed close to the microphone VDD pin" |
| IM73A135V01XTSA1/`pcb_sound_port` | mech, place<br>`manual` | mech<br>`area` | 내 분류 유지: mech, place<br>`manual` | `area`는 보드·구리 면적용이라 구멍 지름과 다름. 구멍 위치는 마이크 배치와 함께 정해짐 |
| | | | | 인용(p.12): "A PCB sound port size of radius 0.4 mm (diameter 0.8mm) is" |
| IM73A135V01XTSA1/`pcb_port_larger` | mech, place<br>`manual` | mech<br>`area` | 내 분류 유지: mech, place<br>`manual` | `area`는 보드·구리 면적용이라 구멍 지름과 다름. 구멍 위치는 마이크 배치와 함께 정해짐 |
| | | | | 인용(p.12): "should be larger than the acoustic port hole diameter of the MEMS" |
| IM73A135V01XTSA1/`footprint_smd` | place<br>`figure` | place, route<br>`figure` | 내 분류 유지: place<br>`figure` | 부품 풋프린트의 패드 정의이고 배선 요구가 아님 |
| | | | | 인용(p.12): "are based on Solder Mask Defined (SMD) pads" |
| MAX98357AETE+T/`bulk_long_trace` | sch, place<br>`near`<br>역할 C_bulk<br>핀 VDD | place<br>`near`<br>역할 C_bulk<br>핀 VDD | 내 분류 유지: sch, place<br>`near`<br>역할 C_bulk<br>핀 VDD | 값이나 부품 자체도 요구하므로 회로 단계에도 남김 |
| | | | | 인용(p.33): "additional bulk capacitance at the ICs if long input traces" |
| MAX98357AETE+T/`layout_wide_output` | route<br>`width`<br>핀 OUTP, OUTN, VDD, GND | route<br>`width`<br>핀 OUTN, OUTP | 내 분류 유지: route<br>`width`<br>핀 OUTP, OUTN, VDD, GND | 지침 글이 전원·접지 배선도 넓게 하라고 함 |
| | | | | 인용(p.33): "Use wide, low-resistance output traces." |
| OPA2320AIDGKT/`bypass_cap` | sch, place<br>`manual`<br>핀 V+, V– | place<br>`near`<br>핀 V+ | 내 분류 유지: sch, place<br>`manual`<br>핀 V+, V– | 바이패스 캐패시터가 전형 회로 parts에 없어 `near`를 쓸 수 없음. 값이나 부품 자체도 요구하므로 회로 단계에도 남김. 전원 핀은 V+와 V– 둘 |
| | | | | 인용(p.28): "Place 0.1-µF bypass capacitors close to the power-supply pins" |
| OPA2320AIDGKT/`layout_bypass_close` | place<br>`manual`<br>핀 V+, V– | place<br>`near`<br>핀 V+, V– | 내 분류 유지: place<br>`manual`<br>핀 V+, V– | 바이패스 캐패시터가 전형 회로 parts에 없어 `near`를 쓸 수 없음 |
| | | | | 인용(p.28): "pin and ground as close to the device as possible" |
| OPA2320AIDGKT/`layout_bypass_inductance` | place, route<br>`manual`<br>핀 V+, V– | route<br>`manual`<br>핀 V+, V– | 내 분류 유지: place, route<br>`manual`<br>핀 V+, V– | 배선 길이는 부품 위치가 정하므로 배치 단계에서도 봐야 함 |
| | | | | 인용(p.28): "The bypass capacitor traces should be designed for minimum inductance." |
| OPA2320AIDGKT/`layout_input_away` | route<br>`manual`<br>핀 –IN A, +IN A, –IN B, +IN B, V+, V– | route<br>`manual`<br>핀 +IN, –IN | 내 분류 유지: route<br>`manual`<br>핀 –IN A, +IN A, –IN B, +IN B, V+, V– | 핀 표 이름(A·B 채널)으로 적고, 멀리할 상대인 전원 핀도 적음 |
| | | | | 인용(p.28): "Run the input traces as far away from the supply lines as possible." |
| OPA2320AIDGKT/`layout_parts_close` | place<br>`near`<br>역할 R1, C2, R3, R4, C5<br>핀 –IN, OUT | place<br>`manual`<br>역할 C2, C5, R1, R3, R4 | 고침: place<br>`manual`<br>핀 –IN, +IN, OUT | 문구에 부품 이름이 없고, 데이터시트 그림 49의 부품은 parts(그림 47 필터)와 다름. 역할은 비우고 핀만 적음 |
| | | | | 인용(p.28): "close to the device and to each other to reduce parasitic errors." |
| OPA2320AIDGKT/`highz_leakage` | route<br>`manual`<br>핀 –IN A, –IN B | route<br>`manual`<br>핀 –IN | 내 분류 유지: route<br>`manual`<br>핀 –IN A, –IN B | 같은 핀. 핀 표 이름(A·B 채널)으로 적음 |
| | | | | 인용(p.23): "Circuit board leakage can degrade the performance" |
| SK6812MINIRGBW-WS-P6-A/`decoupling_each` | 아님 | sch, place<br>`manual`<br>역할 C1<br>핀 GND, VDD | Codex대로: sch, place<br>`manual`<br>역할 C1<br>핀 VDD, GND | 'LED 사이마다'가 위치인지 개수인지 인용문만으로 정할 수 없어 `manual` |
| | | | | 인용(p.10): "the decoupling capacitance between each LED is essential" |
| SN74LVC1T45DBVR/`ringing` | 아님 | route<br>`manual`<br>핀 A, B | 고침: sch, route<br>`manual`<br>핀 A, B | 임피던스 정합이 배선인지 회로인지 인용문만으로 정할 수 없어 `manual`. 회로 단계도 포함 |
| | | | | 인용(p.13): "impedance matching and load conditions should be considered to prevent" |
| SN74LVC1T45DBVR/`layout_short` | place, route<br>`manual`<br>핀 A, B | route<br>`manual`<br>핀 A, B | 내 분류 유지: place, route<br>`manual`<br>핀 A, B | 배선 길이는 부품 위치가 정하므로 배치 단계에서도 봐야 함 |
| | | | | 인용(p.17): "Short trace lengths should be used to avoid excessive loading." |
| SN74LVC1T45DBVR/`layout_rc_pads` | sch, place<br>`manual`<br>핀 A, B | route<br>`manual`<br>역할 PU_PD_1, PU_PD_2<br>핀 A, B | 고침: sch, place, route<br>`manual`<br>역할 PU_PD_1, PU_PD_2<br>핀 A, B | 패드 자리는 배선 위에 놓이므로 배선 단계와 풀업 역할을 받아들임. 부품 자리라 회로·배치도 유지 |
| | | | | 인용(p.17): "Placing pads on the signal paths for loading capacitors or pullup resistors" |
| TLV75533PDQNR/`cin_min` | 아님 | sch<br>`manual`<br>역할 CIN<br>핀 IN | 내 분류 유지: 아님 | 핀에 단다는 연결·값만 말함. 위치는 같은 묶음의 `layout_caps_close`가 요구함 |
| | | | | 인용(p.15): "Place a 1µF or greater capacitor on the input pin of the LDO." |
| TLV75533PDQNR/`supply_direct` | 아님 | sch<br>`manual`<br>핀 IN | 검토 뒤 수정: sch, route<br>`manual`<br>핀 IN | '직접'과 '저출력 임피던스'는 경로를 말함 |
| | | | | 인용(p.20): "Connect a low output impedance power supply directly to the IN pin" |
| TLV75533PDQNR/`cin_load_transient` | sch, place<br>`manual`<br>역할 CIN<br>핀 IN | place<br>`manual`<br>역할 CIN | 내 분류 유지: sch, place<br>`manual`<br>역할 CIN<br>핀 IN | 값(더 큰 캐패시터)도 요구해 회로 단계에 남기고, 대상은 입력 캐패시터라 CIN·IN으로 적음 |
| | | | | 인용(p.15): "higher-value capacitor if large, fast, rise-time load transients are expected" |
| TLV75533PDQNR/`layout_caps_close` | place<br>`near`<br>역할 CIN, COUT<br>핀 IN, OUT | place<br>`near`<br>역할 CIN, COUT | 내 분류 유지: place<br>`near`<br>역할 CIN, COUT<br>핀 IN, OUT | 캐패시터마다 대응하는 핀이 전형 회로에 있음 |
| | | | | 인용(p.21): "Place input and output capacitors as close as possible to the device." |
| TLV75733PDRVR/`cin_min` | 아님 | sch, place<br>`near`<br>역할 CIN<br>핀 IN | 내 분류 유지: 아님 | 핀에 단다는 연결·값만 말함. 위치는 같은 묶음의 `layout_caps_close`가 요구함 |
| | | | | 인용(p.15): "Place a 1µF or greater capacitor on the input pin of the LDO." |
| TLV75733PDRVR/`cin_load_transient` | sch, place<br>`manual`<br>역할 CIN<br>핀 IN | sch, place<br>`manual`<br>역할 CIN | 내 분류 유지: sch, place<br>`manual`<br>역할 CIN<br>핀 IN | 값(더 큰 캐패시터)도 요구해 회로 단계에 남기고, 대상은 입력 캐패시터라 CIN·IN으로 적음 |
| | | | | 인용(p.15): "higher-value capacitor if large, fast, rise-time load transients are expected" |
| TLV75733PDRVR/`thermal_pad_vias` | route<br>`via`<br>핀 PAD | mech, route<br>`via`<br>핀 PAD | 내 분류 유지: route<br>`via`<br>핀 PAD | 구리·비아 요구이고 기구가 알아야 할 면적 수치가 없음 |
| | | | | 인용(p.18): "solder the thermal pad to a copper pad area under the device" |
| TLV75733PDRVR/`pcb_heat_free` | mech, place<br>`keepout` | place<br>`keepout` | 내 분류 유지: mech, place<br>`keepout` | 다른 부품을 두지 않는 영역이라 작업 지시의 '금지 영역 → mech·place'를 따름 |
| | | | | 인용(p.18): "as free of other heat-generating devices as possible" |
| TLV75733PDRVR/`supply_direct` | 아님 | sch, route<br>`manual`<br>핀 IN | 검토 뒤 수정: sch, route<br>`manual`<br>핀 IN | '직접'과 '저출력 임피던스'는 경로를 말함 |
| | | | | 인용(p.20): "Connect a low output impedance power supply directly to the IN pin" |
| TLV75733PDRVR/`layout_copper` | route<br>`plane`<br>핀 IN, OUT, GND | route<br>`plane` | 내 분류 유지: route<br>`plane`<br>핀 IN, OUT, GND | 소자 연결 전체를 말하므로 연결 핀을 적음 |
| | | | | 인용(p.21): "Use copper planes for device connections to optimize thermal performance." |
| TLV75733PDRVR/`layout_pad_solder` | route<br>`plane`<br>핀 PAD | mech, route<br>`manual`<br>핀 PAD | 내 분류 유지: route<br>`plane`<br>핀 PAD | 열 패드와 구리의 연결이라 `plane`. 기구가 알아야 할 내용은 없음 |
| | | | | 인용(p.21): "Thermal resistance increases significantly when the thermal pad is not soldered." |
| TPD4E05U06DQAR/`place_near_connector` | place<br>`manual`<br>핀 D1+, D1–, D2+, D2– | place<br>`manual` | 내 분류 유지: place<br>`manual`<br>핀 D1+, D1–, D2+, D2– | 보호 채널 핀을 적어 어느 소자의 지침인지 묶을 수 있게 함 |
| | | | | 인용(p.16): "The optimum placement is as close to the connector as possible." |
| TPD4E05U06DQAR/`separate_unprotected` | route<br>`manual`<br>핀 D1+, D1–, D2+, D2– | route<br>`manual` | 내 분류 유지: route<br>`manual`<br>핀 D1+, D1–, D2+, D2– | 보호 배선은 보호 채널 핀에서 나오는 배선임 |
| | | | | 인용(p.16): "keeping any unprotected traces away from the protected traces" |
| TPD4E05U06DQAR/`straight_traces` | route<br>`manual`<br>핀 D1+, D1–, D2+, D2– | route<br>`manual` | 내 분류 유지: route<br>`manual`<br>핀 D1+, D1–, D2+, D2– | 보호 배선은 보호 채널 핀에서 나오는 배선임 |
| | | | | 인용(p.16): "Route the protected traces as straight as possible." |
| TPD4E05U06DQAR/`rounded_corners` | route<br>`manual`<br>핀 D1+, D1–, D2+, D2– | route<br>`manual` | 내 분류 유지: route<br>`manual`<br>핀 D1+, D1–, D2+, D2– | 보호 배선은 보호 채널 핀에서 나오는 배선임 |
| | | | | 인용(p.16): "using rounded corners with the largest radii possible" |
| TPD4E05U06DQAR/`nc_routing` | route<br>`manual`<br>핀 NC | sch, route<br>`manual`<br>핀 NC | Codex대로: sch, route<br>`manual`<br>핀 NC | 띄울지 접지할지는 회로에서도 정하므로 `sch` 추가 |
| | | | | 인용(p.4): "Can be left floating or grounded" |
| TPD4E05U06DQAR/`gnd_pins` | 아님 | sch, route<br>`manual`<br>핀 GND | 내 분류 유지: 아님 | 접지에 연결하라는 말뿐이고 접지면·비아 문구가 없음 |
| | | | | 인용(p.4): "Ground; Connect to ground" |
| TPS26621DRCR/`cin_far_supply` | sch, place<br>`manual`<br>역할 CIN<br>핀 IN | place<br>`manual`<br>역할 CIN<br>핀 IN | 내 분류 유지: sch, place<br>`manual`<br>역할 CIN<br>핀 IN | 값이나 부품 자체도 요구하므로 회로 단계에도 남김 |
| | | | | 인용(p.33): "an input ceramic bypass capacitor higher than 0.1 μF" |
| TPS26621DRCR/`layout_power_path` | place, route<br>`width`<br>핀 IN, OUT | route<br>`width` | 내 분류 유지: place, route<br>`width`<br>핀 IN, OUT | 배선 길이는 부품 위치가 정하므로 배치 단계에서도 봐야 함. 전력 경로는 IN·OUT |
| | | | | 인용(p.35): "must be sized to carry at least twice the full-load current" |
| TPS26621DRCR/`cin_bypass_close` | sch, place<br>`near`<br>역할 CIN<br>핀 IN, GND | place<br>`near`<br>역할 CIN<br>핀 GND, IN | 내 분류 유지: sch, place<br>`near`<br>역할 CIN<br>핀 IN, GND | 값이나 부품 자체도 요구하므로 회로 단계에도 남김 |
| | | | | 인용(p.23): "TI recommends a ceramic bypass capacitor close to the device from IN to GND" |
| TPS26621DRCR/`transient_short_leads` | place, route<br>`manual`<br>핀 IN, OUT | route<br>`manual`<br>핀 IN, OUT | 내 분류 유지: place, route<br>`manual`<br>핀 IN, OUT | 배선 길이는 부품 위치가 정하므로 배치 단계에서도 봐야 함 |
| | | | | 인용(p.33): "Minimizing lead length and inductance into and out of the device" |
| TPS26621DRCR/`layout_decap_loop` | place, route<br>`near`<br>역할 CIN<br>핀 IN, GND | place, route<br>`manual`<br>역할 CIN<br>핀 GND, IN | 검토 뒤 수정: place, route<br>`manual`<br>역할 CIN<br>핀 IN, GND | 거리만 통과하면 루프 면적을 아무도 보지 않게 됨. 거리는 `cin_bypass_close`가 이미 잼 |
| | | | | 인용(p.35): "minimize the loop area formed by the bypass-capacitor connection" |
| TPS26621DRCR/`layout_rilim_short` | place, route<br>`manual`<br>역할 RILIM<br>핀 ILIM | route<br>`manual`<br>역할 RILIM<br>핀 ILIM | 내 분류 유지: place, route<br>`manual`<br>역할 RILIM<br>핀 ILIM | 배선 길이는 부품 위치가 정하므로 배치 단계에서도 봐야 함 |
| | | | | 인용(p.35): "These traces must not have any coupling to switching signals on the board." |
| TPS26621DRCR/`layout_schottky_close` | place<br>`manual`<br>핀 OUT, GND | place<br>`near`<br>핀 GND, OUT | 내 분류 유지: place<br>`manual`<br>핀 OUT, GND | 쇼트키 다이오드가 전형 회로 parts에 없어 `near`를 쓸 수 없음 |
| | | | | 인용(p.35): "it must be physically close to the OUT and GND pins." |
| TPS26621DRCR/`pad_not_only_rtn` | route<br>`manual`<br>핀 RTN | 아님 | 내 분류 유지: route<br>`manual`<br>핀 RTN | 같은 넷이라 회로로는 드러나지 않고, 구리 연결에서만 지킬 수 있음 |
| | | | | 인용(p.4): "Do not use PowerPAD as the only electrical connection to RTN." |
| TPS26621DRCR/`layout_no_reverse` | sch, route<br>`plane`<br>핀 RTN, GND | route<br>`plane`<br>핀 GND, RTN | 내 분류 유지: sch, route<br>`plane`<br>핀 RTN, GND | RTN과 GND를 묶을지는 회로에서도 정함 |
| | | | | 인용(p.35): "can have RTN, GND and PowerPAD connected together" |
| TPS7A20285PDBVR/`cin_far_source` | sch, place<br>`manual`<br>역할 CIN<br>핀 IN | place<br>`manual` | 내 분류 유지: sch, place<br>`manual`<br>역할 CIN<br>핀 IN | 값(더 큰 캐패시터)도 요구해 회로 단계에 남기고, 대상은 입력 캐패시터라 CIN·IN으로 적음 |
| | | | | 인용(p.27): "located more than a few centimeters from the input power source." |
| TPS7A20285PDBVR/`pcb_heat_sources` | mech, place<br>`keepout` | place<br>`manual` | 내 분류 유지: mech, place<br>`keepout` | TLV75733PDRVR의 같은 문구에는 Codex도 `keepout`이라고 함. 두 묶음을 같게 맞춤 |
| | | | | 인용(p.28): "must be as free as possible of other heat-generating devices" |
| TPS7A20285PDBVR/`layout_copper_planes` | route<br>`plane`<br>핀 IN, OUT, GND | route<br>`plane` | 내 분류 유지: route<br>`plane`<br>핀 IN, OUT, GND | 소자 연결 전체를 말하므로 연결 핀을 적음 |
| | | | | 인용(p.31): "Use copper planes for device connections to optimize thermal performance." |
| TPS7A8101DRBR/`cin_good_practice` | sch, place<br>`near`<br>역할 CIN<br>핀 IN | place<br>`near`<br>역할 CIN<br>핀 IN | 내 분류 유지: sch, place<br>`near`<br>역할 CIN<br>핀 IN | 값이나 부품 자체도 요구하므로 회로 단계에도 남김 |
| | | | | 인용(p.14): "low equivalent series resistance (ESR) capacitor across the input supply" |
| TPS7A8101DRBR/`cin_transient` | sch, place<br>`manual`<br>역할 CIN<br>핀 IN | place<br>`manual` | 내 분류 유지: sch, place<br>`manual`<br>역할 CIN<br>핀 IN | 값(더 큰 캐패시터)도 요구해 회로 단계에 남기고, 대상은 입력 캐패시터라 CIN·IN으로 적음 |
| | | | | 인용(p.14): "located several inches from the power source" |
| TPS7A8101DRBR/`pad_copper` | route<br>`plane`<br>핀 GND | mech, route<br>`area`<br>핀 GND | 고침: mech, place, route<br>`area`<br>핀 GND | 인용문이 필요한 구리 '면적'을 말하므로 `area`와 `mech` 추가. 면적은 배치 자리도 차지해 `place` 포함 |
| | | | | 인용(p.17): "it should be attached to an appropriate amount of copper PCB area" |
| TPS7A8101DRBR/`pad_gnd_or_float` | route<br>`plane`<br>핀 GND | 아님 | Codex대로: 아님 | 접지하거나 띄워도 된다는 연결 선택뿐. 구리 요구는 `pad_copper`에 있음 |
| | | | | 인용(p.17): "The pad can be connected to ground or be left floating" |
| TSD05CDYFR/`layout_guide` | place, route<br>`manual` | place<br>`manual` | 내 분류 유지: place, route<br>`manual` | 다른 문서 전체를 가리키므로 배치로만 좁힐 근거가 없음 |
| | | | | 인용(p.13): "refer to the ESD Packaging and Layout Guide" |

## 검토에서 추가로 붙인 지침

| 지침 | 인용 | 붙인 칸 | 이유 |
|---|---|---|---|
| TLV75533PDQNR/`current_limit_inductance` | p.13: "Excess inductance causes the current limit to oscillate." | place, route<br>`manual` | 회로 값도 연결도 아니다. 보드에서는 짧고 넓은 경로로 지킨다. 데이터시트의 다음 문장도 인덕턴스를 줄이라고 한다. `transient_short_leads`·`layout_bypass_inductance`와 같은 요구 |
| TLV75733PDRVR/`current_limit_inductance` | p.13: "Excess inductance causes the current limit to oscillate." | place, route<br>`manual` | 회로 값도 연결도 아니다. 보드에서는 짧고 넓은 경로로 지킨다. 데이터시트의 다음 문장도 인덕턴스를 줄이라고 한다. `transient_short_leads`·`layout_bypass_inductance`와 같은 요구 |
| SK6812MINIRGBW-WS-P6-A/`series_r` | p.10: "about 500 ohms for R1 and R2" | sch, place<br>`manual`<br>역할 R1, R2<br>핀 DIN, DOUT | 저항을 신호 입력·출력 끝에 두라고 위치를 말한다. 같은 묶음의 `decoupling_each`와 같게 맞춤 |
| TLV75533PDQNR/`supply_direct` | p.20: "Connect a low output impedance power supply directly to the IN pin" | sch, route<br>`manual`<br>핀 IN | '직접'과 '저출력 임피던스'는 넷뿐 아니라 경로를 말한다. TPS7A8101DRBR/`layout_bypass_gnd`와 같게 맞춤 |
| TLV75733PDRVR/`supply_direct` | p.20: "Connect a low output impedance power supply directly to the IN pin" | sch, route<br>`manual`<br>핀 IN | '직접'과 '저출력 임피던스'는 넷뿐 아니라 경로를 말한다. TPS7A8101DRBR/`layout_bypass_gnd`와 같게 맞춤 |
| ESP32-S3-MINI-1U-N4R2/`power_monitor` | p.12: "the threshold of the power monitor chip is recommended to be around 3.0 V" | sch, place<br>`manual` | 감시 IC 자리를 두라는 내용이라 배치에서도 보여야 한다. 둘지는 회로에서 정한다 |
| ESP32-S3-WROOM-1U-N8R2/`power_monitor` | p.12: "the threshold of the power monitor chip is recommended to be around 3.0 V" | sch, place<br>`manual` | 감시 IC 자리를 두라는 내용이라 배치에서도 보여야 한다. 둘지는 회로에서 정한다 |
| SN74LVC1T45DBVR/`layout_bypass` | p.17: "Bypass capacitors should be used on power supplies." | sch, place<br>`manual`<br>핀 VCCA, VCCB | 데이터시트 레이아웃 지침 절의 항목이다. 위치·거리 문구는 없다 |

## 붙이지 않았지만 배치에서도 볼 만한 회로 지침

값이나 연결만 말해서 칸을 붙이지 않았다. 배치·배선 도구에는 나오지 않는다.

| 지침 | 배치와 닿는 점 |
|---|---|
| TPS26621DRCR/`rtn_not_gnd` | RTN 구리와 GND 구리를 나눠야 한다. RTN 면 자체는 `layout_rtn_plane`에 붙였다 |
| TPS26621DRCR/`support_to_rtn` | 설정 부품의 기준이 GND가 아니라 RTN이다. 위치는 `layout_support_close`에 붙였다 |
| TPS26621DRCR/`layout_decap` | IN–GND 디커플링 값. 위치는 `layout_decap_loop`에 붙였다 |
| TPD4E05U06DQAR/`channel_any` | 채널을 바꿔 배선 교차를 줄일 수 있다 |
| TPS7A8101DRBR/`pad_gnd_or_float` | 열 패드를 접지하거나 띄운다. 구리 면적은 `pad_copper`에 붙였다 |
| ESP32-S3 두 묶음/`adc_filter_cap` | 필터 캐패시터 자리가 필요하나 위치 요구는 없다 |
