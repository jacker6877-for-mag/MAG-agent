# 자료 목록

조회일은 모두 2026-12-29. 요약과 인용을 남긴 자료는 53개이고, 그중 `criteria.md`가 인용하는 것은 49개다. 쓰지 않은 자료와 못 구한 자료는 아래 표에 따로 둔다. 원문 파일은 저장하지 않았다.

## 1. 요약과 인용을 남긴 자료

`hyperpcb-density`는 신뢰도가 낮아 근거 없음의 참고로만 적었다. `criteria.md`에서 아직 쓰지 않은 자료: bittele-dfa, infineon-an558, kontron-dfm, ti-slva139.

| 자료 | 제목 | 발행처 | 종류 | 다룬 주제 | 신뢰도 메모 | URL |
|---|---|---|---|---|---|---|
| [ti-slva959b](notes/ti-slva959b.md) | Best Practices for Board Layout of Motor Drivers (SLVA959B, 2021-10) | Texas Instruments | 제조사 응용 노트 | 디커플링, 열 비아 | 높음. 모터 드라이버용이라 스위칭 전류가 큰 조건 | https://www.ti.com/lit/an/slva959b/slva959b.pdf |
| [ti-tpa2005d1](notes/ti-tpa2005d1.md) | TPA2005D1 1.4-W Mono Filter-Free Class-D Audio Power Amplifier (Rev. G) | Texas Instruments | 데이터시트(레이아웃 절) | 디커플링 | 높음. 이 소자에만 해당하는 값 | https://www.ti.com/lit/ds/symlink/tpa2005d1.pdf |
| [ti-tpa2028d1](notes/ti-tpa2028d1.md) | TPA2028D1 3-W Mono Class-D Audio Amplifier (Rev. C) | Texas Instruments | 데이터시트(레이아웃 절) | 디커플링 | 높음. 이 소자에만 해당하는 값 | https://www.ti.com/lit/ds/symlink/tpa2028d1.pdf |
| [ti-slaa896](notes/ti-slaa896.md) | PCB Layout Guidelines for TAS2xxx Series Class-D Boosted Audio Amplifier (SLAA896, 2020-01) | Texas Instruments | 제조사 응용 노트 | 디커플링, 오디오 출력, 전원 배선 | 높음. D급 앰프 계열 전용 | https://www.ti.com/lit/an/slaa896/slaa896.pdf |
| [ti-slaa902](notes/ti-slaa902.md) | PCB Layout Guidelines for TAS2xxx Series Class-D Non-boosted Audio Amplifier (SLAA902) | Texas Instruments | 제조사 응용 노트 | 디커플링, 오디오 출력 | 높음. SLAA896과 같은 계열 문서 | https://www.ti.com/lit/an/slaa902/slaa902.pdf |
| [rohm-66an015e](notes/rohm-66an015e.md) | PCB Layout Essential Check sheet for Switching Regulator (66AN015E Rev.001, 2023-07) | ROHM | 제조사 응용 노트 | 입력 캡, 피드백, 스위칭 노드, 출력 캡 | 높음. 조사한 자료 가운데 숫자가 가장 많다. 스위칭 레귤레이터 전용 | https://fscdn.rohm.com/en/products/databook/applinote/ic/power/switching_regulator/swregpcb_layout_essentialchecksheet_an-e.pdf |
| [rohm-bd9b](notes/rohm-bd9b.md) | PCB Layout for BD9B100MUV, BD9B200MUV, BD9B300MUV, … (2015-07 Rev.001) | ROHM | 제조사 응용 노트(소자 계열) | 입력 캡, 피드백 배선 | 높음. 해당 벅 IC 계열 전용 | https://fscdn.rohm.com/en/products/databook/applinote/ic/power/switching_regulator/bd9bxxx_pcb-e.pdf |
| [rohm-buck-layout](notes/rohm-buck-layout.md) | PCB Layout Techniques of Buck Converter | ROHM | 제조사 응용 노트 | 입력 캡, 벌크 캡, 열 비아, 선폭, 비아 전류 | 높음 | https://fscdn.rohm.com/en/products/databook/applinote/ic/power/switching_regulator/converter_pcb_layout_appli-e.pdf |
| [mchp-pic32ck](notes/mchp-pic32ck.md) | PIC32CK 데이터시트 온라인 문서, 2.2 Decoupling Capacitors | Microchip | 데이터시트(시작 안내 절) | 디커플링 | 높음. 일반 MCU의 조건이라 적용 폭이 넓다 | https://onlinedocs.microchip.com/oxy/GUID-23E87D1E-D394-4999-8B0C-DC4246E39160-en-US-8/GUID-74E891BB-7089-49D9-983F-240806C7EDF4.html |
| [mchp-ds50003274](notes/mchp-ds50003274.md) | Basic 16-Bit MCU Design and Troubleshooting Checklist (DS50003274A) | Microchip | 제조사 점검표 | 디커플링, 비아, USB, 접지, 리셋, 미사용 핀 | 높음. 제조사가 낸 설계 점검표. 셸 접지 의견은 다른 제조사와 다르다 | https://ww1.microchip.com/downloads/aemDocuments/documents/MCU16/ProductDocuments/SupportingCollateral/Basic-16-Bit-MCU-Design-and-Troubleshooting-Checklist-DS50003274.pdf |
| [adi-adv7182](notes/adi-adv7182.md) | ADV7182 Data Sheet (Rev. C) | Analog Devices | 데이터시트(레이아웃 절) | 디커플링 | 높음. 영상 디코더지만 일반 원칙으로 서술 | https://www.analog.com/media/en/technical-documentation/data-sheets/adv7182.pdf |
| [adi-mixed-signal](notes/adi-mixed-signal.md) | What Are the Basic Guidelines for Layout Design of Mixed-Signal PCBs? (Analog Dialogue) | Analog Devices | 제조사 기술 글 | 디커플링, 벌크 캡, 접지면 | 높음 | https://www.analog.com/en/resources/analog-dialogue/articles/2022/09/02/02/40/what-are-the-basic-guidelines-for-layout-design-of-mixed-signal-pcbs.html |
| [murata-c39e](notes/murata-c39e.md) | Application Manual for Power Supply Noise Suppression and Decoupling for Digital ICs (C39E, 2010-07) | Murata (Mouser 배포본) | 수동 부품 제조사 설명서 | 디커플링 | 높음. 측정 결과가 있는 1차 자료. 판은 2010년 | https://www.mouser.com/pdfDocs/c39e.pdf |
| [nxp-an10897](notes/nxp-an10897.md) | AN10897 A guide to designing for ESD and EMC (Rev. 02, 2010-01) | NXP | 제조사 응용 노트 | 디커플링, 접지, 커넥터 | 높음. 2010년 판 | https://www.nxp.com/docs/en/application-note/AN10897.pdf |
| [ti-sprabv2](notes/ti-sprabv2.md) | General hardware design/BGA PCB design/BGA decoupling (SPRABV2, 2019-02) | Texas Instruments | 제조사 응용 노트 | 디커플링, 벌크 캡, 비드, 정격 여유 | 높음. BGA 프로세서 조건 | https://www.ti.com/lit/an/sprabv2/sprabv2.pdf |
| [ti-snva021c](notes/ti-snva021c.md) | AN-1149 Layout Guidelines for Switching Power Supplies (SNVA021C, 2013-04) | Texas Instruments | 제조사 응용 노트 | 선폭, 비아 전류, 피드백 | 높음 | https://www.ti.com/lit/an/snva021c/snva021c.pdf |
| [ti-slua271c](notes/ti-slua271c.md) | QFN and SON PCB Attachment (SLUA271C) | Texas Instruments | 제조사 응용 노트 | 열 비아 | 높음 | https://www.ti.com/lit/an/slua271c/slua271c.pdf |
| [ti-slma002h](notes/ti-slma002h.md) | PowerPAD Thermally Enhanced Package (SLMA002H, 2018-07) | Texas Instruments | 제조사 응용 노트 | 열 비아 | 높음 | https://www.ti.com/lit/an/slma002h/slma002h.pdf |
| [diodes-an1151](notes/diodes-an1151.md) | AN1151 TQFN Package Thermal Pad Via Design Guide | Diodes Incorporated | 제조사 응용 노트 | 열 비아 | 높음 | https://www.diodes.com/assets/App-Note-Files/TQFN-Package-thermal-via-design-guide.pdf |
| [ti-slva680a](notes/ti-slva680a.md) | ESD Protection Layout Guide (SLVA680A, 2022-04) | Texas Instruments | 제조사 응용 노트 | 보호 소자 | 높음 | https://www.ti.com/lit/an/slva680a/slva680a.pdf |
| [ti-slvaex9b](notes/ti-slvaex9b.md) | ESD Packaging and Layout Guide (SLVAEX9B, 2022-08) | Texas Instruments | 제조사 응용 노트 | 보호 소자 접지 | 높음 | https://www.ti.com/lit/an/slvaex9b/slvaex9b.pdf |
| [st-an5686](notes/st-an5686.md) | AN5686 PCB layout tips to maximize ESD protection efficiency | STMicroelectronics | 제조사 응용 노트 | 보호 소자 | 높음 | https://www.st.com/resource/en/application_note/an5686-pcb-layout-tips-to-maximize-esd-protection-efficiency-stmicroelectronics.pdf |
| [rohm-66an067e](notes/rohm-66an067e.md) | PCB Layout for TVS Diodes (66AN067E Rev.001, 2023-12) | ROHM | 제조사 응용 노트 | 보호 소자 | 높음. 시뮬레이션 근거 | https://fscdn.rohm.com/en/products/databook/applinote/discrete/diodes/pcb_layout_for_tvs_diodes_an-e.pdf |
| [st-usblc6-2](notes/st-usblc6-2.md) | USBLC6-2 Very low capacitance ESD protection (DS4260) | STMicroelectronics | 데이터시트(응용 절) | 보호 소자 | 높음. 추정 인덕턴스 예 | https://www.st.com/resource/en/datasheet/usblc6-2.pdf |
| [ti-spma059](notes/ti-spma059.md) | Tiva C Series TM4C123x System Design Guidelines (SPMA059, 2013-10) | Texas Instruments | 제조사 설계 지침 | 크리스털, 디커플링, 디버그 | 높음. MCU 보드 전체를 다룬다 | https://www.ti.com/lit/an/spma059/spma059.pdf |
| [st-an2867](notes/st-an2867.md) | AN2867 Guidelines for oscillator design on STM8AF/AL/S and STM32 MCUs/MPUs | STMicroelectronics | 제조사 응용 노트 | 크리스털 | 높음 | https://www.st.com/resource/en/application_note/an2867-guidelines-for-oscillator-design-on-stm8afals-and-stm32-mcusmpus-stmicroelectronics.pdf |
| [ti-szza009](notes/ti-szza009.md) | PCB Design Guidelines For Reduced EMI (SZZA009) | Texas Instruments | 제조사 응용 노트 | 크리스털 주변 | 중간~높음. 1999년 무렵의 오래된 자료, 큰 보드 기준 | https://www.ti.com/lit/an/szza009/szza009.pdf |
| [mchp-avr186](notes/mchp-avr186.md) | AVR186 Best Practices for the PCB Layout of Oscillators (2016-09) | Microchip (Atmel) | 제조사 응용 노트 | 크리스털 | 높음 | https://ww1.microchip.com/downloads/en/DeviceDoc/Atmel-8128-Best-Practices-for-the-PCB-Layout-of-Oscillators_ApplicationNote_AVR186.pdf |
| [espressif-s3-pcb](notes/espressif-s3-pcb.md) | ESP32-S3 Hardware Design Guidelines: PCB Layout Design | Espressif | 제조사 설계 지침 | 전원, 열 비아, 크리스털, 안테나, USB | 높음. 최신 온라인판. 칩 직접 실장 조건이 많다 | https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/pcb-layout-design.html |
| [espressif-s3-sch](notes/espressif-s3-sch.md) | ESP32-S3 Hardware Design Guidelines: Schematic Checklist | Espressif | 제조사 설계 지침 | 리셋, 스트랩 핀 | 높음 | https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html |
| [ti-spraar7j](notes/ti-spraar7j.md) | High-Speed Interface Layout Guidelines (SPRAAR7J) | Texas Instruments | 제조사 응용 노트 | 차동쌍, 스티칭 비아 | 높음. USB HS 이상 고속 조건 | https://www.ti.com/lit/an/spraar7j/spraar7j.pdf |
| [ti-sprabt8a](notes/ti-sprabt8a.md) | AM335x and AM43xx USB Layout Guidelines (SPRABT8A) | Texas Instruments | 제조사 응용 노트 | 차동쌍 | 높음 | https://www.ti.com/lit/an/sprabt8a/sprabt8a.pdf |
| [st-an5489](notes/st-an5489.md) | AN5489 Getting started with STM32MP23/25xx MPUs hardware development | STMicroelectronics | 제조사 응용 노트 | 차동쌍, 미사용 핀 | 높음 | https://www.st.com/resource/en/application_note/an5489-getting-started-with-stm32mp23xx-and-stm32mp25xx-hardware-development-stmicroelectronics.pdf |
| [adi-an136](notes/adi-an136.md) | AN-136 PCB Layout Considerations for Non-Isolated Switching Power Supplies | Analog Devices | 제조사 응용 노트 | 선폭, 피드백, 민감 배선 | 높음. 컨트롤러 IC 조건 | https://www.analog.com/en/resources/app-notes/an-136.html |
| [adi-adp2165](notes/adi-adp2165.md) | ADP2165/ADP2166 Data Sheet (Rev. B) | Analog Devices | 데이터시트(레이아웃 절) | 피드백 | 높음 | https://www.analog.com/media/en/technical-documentation/data-sheets/adp2165_2166.pdf |
| [ultracad-ipc-charts](notes/ultracad-ipc-charts.md) | Using the IPC Temperature Charts (2001-01) | UltraCAD Design | 설계 업체 설명 글 | 선폭 | 중간. IPC 표를 읽는 법을 설명한 2차 자료 | https://www.ultracad.com/using_ipc_temp_charts.pdf |
| [jlcpcb-smd-spacing](notes/jlcpcb-smd-spacing.md) | Minimum Spacing Requirements for SMD Components (2026-09-09 갱신) | JLCPCB | PCB·조립 업체 기준 | 부품 간격 | 높음. 이 업체 조립에만 해당 | https://jlcpcb.com/help/article/minimum-spacing-for-smd-components |
| [jlcpcb-fiducials](notes/jlcpcb-fiducials.md) | How to Add Edge Rails and Fiducials for PCB Assembly Orders | JLCPCB | PCB·조립 업체 기준 | 인식 마크 | 높음. 이 업체 조립에만 해당 | https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order |
| [bittele-dfa](notes/bittele-dfa.md) | DFA Guide for PCB Designers (2025) | Bittele Electronics | 조립 업체 기준 | 부품 간격, 가장자리 | 중간~높음. 다른 업체의 기준, 비교용 | https://www.7pcb.com/Upload_file/DFA_Guidelines.pdf |
| [kontron-dfm](notes/kontron-dfm.md) | Design Guidelines (PE3086, Version 15) | Kontron Austria Electronics | 조립 업체 기준 | 인식 마크, 가장자리 | 중간~높음. 다른 업체의 기준, 비교용 | https://www.kontron-electronics.de/fileadmin/media/unternehmen/ueber-uns/Design-Guidelines_Kontron_Austria_GmbH.pdf |
| [ect-fixture](notes/ect-fixture.md) | Design for Fixture Guidelines, Revision L (2014-08) | ECT (Everett Charles Technologies) | 시험 치구 업체 기준 | 테스트 포인트 | 높음. 바늘판 시험용 | https://ect-fsg.com/wp-content/uploads/2018/07/Design-For-Fixturing-Guidelines-RevL.pdf |
| [nasa-eee-inst-002](notes/nasa-eee-inst-002.md) | EEE-INST-002 Instructions for EEE Parts Selection, Screening, Qualification, and Derating (Addendum 1) | NASA GSFC | 공공 표준 | 정격 여유 | 높음. 우주용이라 일반 제품에는 엄격한 쪽 | https://nepp.nasa.gov/docuploads/FFB52B88-36AE-4378-A05B2C084B5EE2CC/EEE-INST-002_add1.pdf |
| [avx-dc-bias](notes/avx-dc-bias.md) | DC Bias Characteristics of Ceramic Capacitors | KYOCERA AVX | 수동 부품 제조사 기술 글 | 정격 여유 | 높음 | https://www.kyocera-avx.com/docs/techinfo/CeramicCapacitors/mlcc-dc-bias-characteristics.pdf |
| [ti-slyt365](notes/ti-slyt365.md) | Li-ion battery-charger solutions for JEITA compliance (SLYT365) | Texas Instruments | 제조사 기술 글 | 배터리 충전 | 높음. JEITA 원문이 아니라 해설 | https://www.ti.com/lit/an/slyt365/slyt365.pdf |
| [ti-sluaaj8](notes/ti-sluaaj8.md) | Maximizing the Full Potential of NTC Using BQ25180 Linear Charger (SLUAAJ8) | Texas Instruments | 제조사 응용 노트 | 배터리 충전 | 높음 | https://www.ti.com/lit/an/sluaaj8/sluaaj8.pdf |
| [ti-scba004e](notes/ti-scba004e.md) | Implications of Slow or Floating CMOS Inputs (SCBA004E) | Texas Instruments | 제조사 응용 노트 | 풀업·풀다운 | 높음 | https://www.ti.com/lit/an/scba004e/scba004e.pdf |
| [ti-slva689a](notes/ti-slva689a.md) | I2C Bus Pull-Up Resistor Calculation (SLVA689A) | Texas Instruments | 제조사 응용 노트 | 풀업 | 높음 | https://www.ti.com/lit/an/slva689a/slva689a.pdf |
| [ti-slva139](notes/ti-slva139.md) | Reverse Current/Battery Protection Circuits (SLVA139, 2003-06) | Texas Instruments | 제조사 응용 노트 | 역접속 보호 | 높음. 부품 표는 오래됨 | https://www.ti.com/lit/an/slva139/slva139.pdf |
| [st-an5225](notes/st-an5225.md) | AN5225 Introduction to USB Type-C Power Delivery for STM32 MCUs and MPUs | STMicroelectronics | 제조사 응용 노트 | USB-C | 높음. USB-IF 규격 표를 옮긴 것 | https://www.st.com/resource/en/application_note/an5225-introduction-to-usb-typec-power-delivery-for-stm32-mcus-and-mpus-stmicroelectronics.pdf |
| [infineon-an558](notes/infineon-an558.md) | AN558 MEMS microphone electrical implementation (v01_00) | Infineon (Mouser 배포본) | 제조사 응용 노트 | 마이크 | 높음 | https://www.mouser.com/pdfDocs/Infineon-AN558_MEMS_Electrical_Implementation-AN-v01_00-EN.pdf |
| [ti-slaa749](notes/ti-slaa749.md) | Common Noise Issues in Audio Codecs (SLAA749, 2017-07) | Texas Instruments | 제조사 응용 노트 | 오디오 분리 | 높음. 접지면 분할 권고는 다른 TI 자료와 다르다 | https://www.ti.com/lit/an/slaa749/slaa749.pdf |
| [mchp-an2519](notes/mchp-an2519.md) | AN2519 AVR Microcontroller Hardware Design Considerations | Microchip | 제조사 응용 노트 | 리셋, 디커플링 | 높음. AVR 전용 값 | https://ww1.microchip.com/downloads/en/AppNotes/AN2519-AVR-Microcontroller-Hardware-Design-Considerations-00002519B.pdf |
| [hyperpcb-density](notes/hyperpcb-density.md) | Assess PCB feasibility from dimensions and total component area | HyperPCB (업체 글) | 업체 블로그 | 면적 여유 | 낮음. 출처를 밝히지 않은 경험칙. 기준 근거로 쓰지 않는다 | https://www.hyperpcb.com/resources/articles/assess-pcb-feasibility-from-dimensions-and-total-component-area-r275 |

## 2. 읽었으나 쓰지 않은 자료

| 자료 | 이유 |
|---|---|
| TI SCAA082A, SLYT499, SLYT512, SLAA530, SPRAC76H / LearnEMC | 접지·전원 원칙. 기존 규칙에 이미 근거로 들어가 있고 새 숫자가 없음 |
| NXP AN13033, ST AN4488, ADI MT-101 | 디커플링을 "최대한 가깝게"로만 적어 숫자가 없음 |
| TI SLVA800, Toshiba TVS 배치 안내 | 보호 소자 배치 원칙이 SLVA680A와 같고 숫자가 없음 |
| TI LM1771 데이터시트 | 피드백 저항을 IC 가까이 두라는 원칙만 있음 |
| ADI AN-404 | 접지면을 2~3 mm 틈으로 나누라는 오래된 코덱 전용 안내. 접지면을 나누지 않는 원칙과 맞지 않음 |
| TI SLLU149E, SLLA414A, Atmel doc7633 | USB 길이 차 값이 다른 자료와 겹침 |
| ECS 크리스털 배치 안내 | 거리 숫자가 없음 |
| Sierra Circuits DFA Rules | 다른 업체의 간격 값. 실제 조립 업체 기준(JLCPCB)이 있어 쓰지 않음 |
| Knowles SiSonic 설계 안내 | 받아만 두고 자세히 읽지 못함 |
| 부품 배치·밀도에 관한 업체 홍보 글 여러 편 | 출처를 밝히지 않은 숫자라 제외 |

## 3. 못 구한 자료

| 자료 | 시도한 곳 | 결과 |
|---|---|---|
| IPC-2221, IPC-2152, IPC-7351 원문 | IPC 사이트(유료), 공개 자료 검색 | 못 구함. 허가 없이 올라온 사본은 열지 않음 |
| AMD UG483·UG583 (캡 배치) | docs.amd.com 브라우저(쿠키 거부 뒤에도 본문이 안 뜸), 검색 | 못 구함 |
| NXP AN1902 | 제조사 PDF를 브라우저로 읽음 | 본문 추출 결과를 저장하지 못해 쓰지 않음 |
| NXP UG10327, AN5236 | 제조사 직접 주소 | 404. 다른 경로는 시도하지 않음 |
| TI E2E의 USB-C 배치 자료 | 직접 주소 | 403. 다른 경로는 시도하지 않음 |
| Nuvoton ANA126 | 직접 주소 | 504 |
| Cadence의 배치 밀도 글 | 직접 주소, 브라우저 | 503 |
| ECSS-Q-ST-70-12C | 제공 사이트 직접 주소 | 다른 쪽으로 넘어가 본문을 못 봄 |
| JEITA 충전 안전 지침 원문 | 제조사 해설(SLYT365, SLUAAJ8)만 확인 | 원문은 찾지 않음 |
