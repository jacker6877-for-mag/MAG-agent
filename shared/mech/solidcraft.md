# SolidCraft 형상 스크립트 쓰기

`mechanical.cad_tool: solidcraft`일 때 `commands()`를 쓰는 데 필요한 명령 사실. 절차·규칙은 `shared/mech/detail.md`, 본보기는 `scripts/solidcraft/example_case.py`.
출처: SolidCraft 0.48.1 명령줄을 직접 돌려 확인(2026-12-29). 여기 없는 명령은 `solidcraft-cli commands <낱말>`로 찾는다(예: `solidcraft-cli commands solid.extrude`. 낱말 없이 부르면 전체 목록이 나와 너무 길다). 그 설명에만 있고 돌려 보지 않은 것은 작은 형상으로 먼저 확인한다.

## 형식
- `def commands(P, concept, mode) -> list[dict]`가 `[{"command": "...", "params": {...}}, ...]`를 돌려준다. `case_lib.cmd("solid.box", length=..., ...)`가 한 항목을 만든다. 단위 mm, Z 위.
- 한 단계라도 실패하면 아무 파일도 나오지 않고 종료 코드 1, stderr에 단계 번호와 이유가 나온다(타임라인 피처 실패는 번호 없이 이유만).
- `mode`를 스크립트가 직접 처리해야 한다: `build` 조립 상태, `explode` 부품을 띄운 상태, `stepN` 조립 순서 N번째까지의 부품만. 무시하면 조립된 그림이 종료 코드 0으로 나온다.

## 컴포넌트와 부품 배치
- `component.create {"name": "CASE_TRAY"}`는 만들면서 활성화한다 → 그 안에서 몸체를 만든다 → `component.activate {"component": "root"}`로 나온다. 최상위 컴포넌트 이름이 `CASE_`·`PCB_`·`PART_`·`MOVE_`·`BOLT_` 접두사를 갖는다. 루트에 바로 만든 몸체는 측정되지 않는다.
- 부품 STEP: `file.insert_step {"path": <절대 경로>, "name": "PCB_MAIN", "matrix": [[1,0,0,x],[0,1,0,y],[0,0,1,z]]}` — 넷째 값이 이동이다. 활성 컴포넌트 안에 들어가므로 `root`에서 부른다. 회전이 든 행렬은 확인하지 않았다(미확인).
- 분해도·조립 순서는 `matrix`의 이동 값을 `mode`에 따라 바꾼다. `occurrence.move`는 부를 때마다 이동이 쌓이니 쓰지 않는다.

## 몸체 만들기
- 상자 `solid.box {"length", "width", "height", "corner": [x,y,z], "operation": "new", "body_name"}` — X·Y·Z 길이와 최소 모서리.
- 원기둥 `solid.cylinder {"radius", "height", "base": [x,y,z], "axis": "Z", "operation": "new", "body_name"}`.
- 다각형 돌출(XY 평면): `sketch.create {"plane": "XY", "offset": "2", "name"}` → `sketch.line {"points": [[x,y], ...], "closed": true}` → `sketch.finish {}` → `solid.extrude {"distance", "operation": "new|join|cut", "body_name"}`. 안쪽에 닫힌 선을 하나 더 그리면 구멍이 된다. `XZ` 평면은 스케치 y가 −Z다. 길이 0 선은 거절된다. 스케치는 STEP에 나가지 않는다.
- 합치기·빼기 `solid.combine {"target": <몸체>, "tools": [<몸체>, ...], "operation": "join|cut"}` — 도구 몸체는 사라진다. 도구 몸체를 만들어 `combine`으로 빼는 쪽을 쓴다(곡면에 닿는 직접 `cut`은 실패할 수 있다). 떨어져 있는 몸체를 `join`하면 STEP에서 솔리드가 나뉜다.
- 필렛 `solid.fillet {"edges": [[x,y,z], ...], "radius"}`, 쉘 `solid.shell {"faces": [[x,y,z]], "thickness"}` — 좌표에서 가장 가까운 모서리·면을 고른다. `faces`가 열릴 면이다. 바깥 필렛 → 쉘 → 안쪽 형상 순서.
- 보스·PCB 리브·개구부·포켓은 직접 그리지 않고 `case_lib.feature_commands(features, floor_z, body, wall)`를 케이스 컴포넌트가 활성인 상태에서 몸체당 한 번만 부른다.

## 결과 파일
`cad.py build`는 `<out>.png`·`.step`·`.sc`를 내고, `build` 모드면 `<out>_parts/<최상위 컴포넌트 이름>.step`도 하나씩 낸다. 좌표는 조립 위치 그대로다. `_parts`의 STEP에는 하위 컴포넌트 이름과 두께 0 랜드 면(`LAND_`)이 없다(전체 구조는 조립 STEP에 있다). 측정(`steps.json`)에는 `_parts`의 파일을 넣는다.
