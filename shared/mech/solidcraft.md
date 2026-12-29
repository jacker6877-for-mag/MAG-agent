# SolidCraft 형상 스크립트 쓰기

`mechanical.cad_tool: solidcraft`일 때 `commands()`를 쓰는 데 필요한 명령 사실. 절차·규칙은 `shared/mech/detail.md`, 본보기는 `scripts/solidcraft/example_case.py`.
출처: SolidCraft 0.48.1 명령줄을 직접 돌려 확인(2026-12-29), 0.76.0에서 아래 예와 실제 C2 케이스를 다시 돌려 확인(2026-12-30). 여기 없는 명령은 `solidcraft-cli commands <낱말>`로 찾는다(예: `solidcraft-cli commands solid.extrude`. 낱말 없이 부르면 전체 목록이 나와 너무 길다). 그 설명에만 있고 돌려 보지 않은 것은 작은 형상으로 먼저 확인한다.

## 형식
- `def commands(P, concept, mode) -> list[dict]`가 `[{"command": "...", "params": {...}}, ...]`를 돌려준다. `case_lib.cmd("solid.box", length=..., ...)`가 한 항목을 만든다. 단위 mm, Z 위.
- 한 단계라도 실패하면 아무 파일도 나오지 않고 종료 코드 1, stderr에 단계 번호와 이유가 나온다(타임라인 피처 실패는 번호 없이 이유만).
- `mode`를 스크립트가 직접 처리해야 한다: `build` 조립 상태, `explode` 부품을 띄운 상태, `stepN` 조립 순서 N번째까지의 부품만. 무시하면 조립된 그림이 종료 코드 0으로 나온다.
- 아래 예의 `cmd`는 `from scripts.solidcraft import case_lib` 뒤의 `cmd = case_lib.cmd`다. 예는 `commands()`가 돌려주는 목록의 항목이고, 앞 예에서 만든 몸체·컴포넌트 이름을 뒤 예가 쓴다.

## 컴포넌트와 부품 배치
- `component.create {"name": "CASE_TRAY"}`는 만들면서 활성화한다 → 그 안에서 몸체를 만든다 → `component.activate {"component": "root"}`로 나온다. 최상위 컴포넌트 이름이 `CASE_`·`PCB_`·`PART_`·`MOVE_`·`BOLT_` 접두사를 갖는다. 루트에 바로 만든 몸체는 측정되지 않는다.
- 부품 STEP: `file.insert_step {"path": <절대 경로>, "name": "PCB_MAIN", "matrix": [[1,0,0,x],[0,1,0,y],[0,0,1,z]]}` — 넷째 값이 이동이다. 활성 컴포넌트 안에 들어가므로 `root`에서 부른다.
- 부품을 돌려 놓으려면 → 같은 `matrix`의 앞 3×3에 회전을 넣는다(행 우선 3×4). Z축 임의 각도(45° 등)와 아랫면 뒤집기(x·z축 반전)가 정상 동작한다.
  ```python
  import math
  rot, side, x, y, z = 45, "bottom", 10, 20, 5
  ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
  s = -1 if side == "bottom" else 1
  matrix = [[s * ca, -sa, 0, x], [s * sa, ca, 0, y], [0, 0, s, z]]
  ```
- 부품 STEP의 랜드 면을 지우려면 → `file.insert_step` 바로 뒤에 `*case_lib.drop_land(<STEP 경로>)`(`component.delete {"component": "LAND_<mpn>"}` 목록, 랜드 면이 없으면 빈 목록). **반드시 넣는다.** 두께 0 면마다 몸체가 되어 빌드와 읽기가 느려진다. 조립 몸체가 100,000개를 넘으면 그 STEP을 다시 읽을 수 없다(SolidCraft가 나머지를 버려서 `build`·`section`·`compare`·`measure`가 코드 2).
  ```python
  path = P["part_step"]
  part = [cmd("file.insert_step", path=path, name="PCB_MAIN", matrix=matrix), *case_lib.drop_land(path)]
  ```
- `explode`·`stepN`에서 직접 만든 컴포넌트를 띄우려면 → `root`에서 `occurrence.move`. 설계의 첫 컴포넌트는 고정(grounded)돼 있어 `move_grounded=True`가 없으면 `is grounded: unground it first`로 실패한다. 이동은 부를 때마다 쌓이지만 빌드마다 새 문서라 컴포넌트당 한 번만 부르면 된다(부품 STEP은 `matrix`의 이동 값을 `mode`에 따라 바꿔도 된다).
  ```python
  lift = [cmd("component.activate", component="root"),
          cmd("occurrence.move", occurrence="CASE_TRAY", translate=[0, 0, 30], move_grounded=True)]
  ```

## 몸체 만들기
- 상자 `solid.box {"length", "width", "height", "corner": [x,y,z], "operation": "new", "body_name"}` — X·Y·Z 길이와 최소 모서리.
- 원기둥 `solid.cylinder {"radius", "height", "base": [x,y,z], "axis": "Z", "operation": "new", "body_name"}`.
- X·Y축 원기둥이 필요하면 → `axis`에 `"X"`·`"Y"`(`base`는 시작 면 중심, `height`는 축 방향 길이). `solid.cylinder`는 `radius`(반지름)를 받고, `case_lib.cyl(x, y, z0, z1, d, name)`은 Z축 전용이며 **지름** `d`를 받는다.
  ```python
  pin = [cmd("solid.cylinder", radius=1.5, height=8, base=[-20, 0, 3], axis="X", operation="new", body_name="pin")]
  ```
- 원뿔·접시 자리는 → `solid.cone`. `radius`는 `base`쪽, `top_radius`는 반대쪽 반지름(빼면 뾰족한 원뿔).
  ```python
  csk = [cmd("solid.cone", radius=2.2, top_radius=1.1, height=1.1, base=[0, 0, 0], operation="new", body_name="csk")]
  ```
- 다각형 돌출(XY 평면): `sketch.create {"plane": "XY", "offset": "2", "name"}` → `sketch.line {"points": [[x,y], ...], "closed": true}` → `sketch.finish {}` → `solid.extrude {"distance", "operation": "new|join|cut", "body_name"}`. 안쪽에 닫힌 선을 하나 더 그리면 구멍이 된다. `XZ` 평면은 스케치 y가 −Z다. 길이 0 선은 거절된다. 스케치는 STEP에 나가지 않는다.
- 합치기·빼기 `solid.combine {"target": <몸체>, "tools": [<몸체>, ...], "operation": "join|cut|intersect"}` — 도구 몸체는 사라진다. 도구 몸체를 만들어 `combine`으로 빼는 쪽을 쓴다(곡면에 닿는 직접 `cut`은 실패할 수 있다). 떨어져 있는 몸체를 `join`하면 STEP에서 솔리드가 나뉜다.
- 겹치는 부분만 남기려면(부채꼴, 원 안으로 자른 상자) → `intersect`. `box`(`target`)가 겹친 부분만 남고 `round`(`tool`)는 사라진다. `case_lib.cyl`의 14.0은 지름이다.
  ```python
  clip = [case_lib.box(-3, -10, 0, 3, 10, 2, "box"), case_lib.cyl(0, 0, -0.1, 2.1, 14.0, "round"),
          case_lib.combine("box", ["round"], "intersect")]
  ```
- 필렛 `solid.fillet {"edges": [[x,y,z], ...], "radius"}`, 쉘 `solid.shell {"faces": [[x,y,z]], "thickness"}` — 좌표에서 가장 가까운 모서리·면을 고른다. `faces`가 열릴 면이다. 바깥 필렛 → 쉘 → 안쪽 형상 순서.
- 원형 모서리나 이어진 모서리를 둥글리려면 → `edges`에 그 모서리 위의 점 하나, `body`에 몸체 이름. 접해서 이어진 모서리는 함께 처리된다(`tangent_chain` 기본 true). 반지름 10, 윗면 z=5인 원기둥의 윗 모서리:
  ```python
  dome = [case_lib.cyl(0, 0, 0, 5, 20, "cap"), cmd("solid.fillet", edges=[[0, 10, 5]], radius=2, body="cap")]
  ```
- 몸체 색은 → `appearance.assign`(`color` "#rrggbb", `opacity` 0~1).
  ```python
  paint = [cmd("appearance.assign", bodies=["cap"], color="#1c1c1c", opacity=1)]
  ```
- 보스·PCB 리브·개구부·포켓은 직접 그리지 않고 `case_lib.feature_commands(features, floor_z, body, wall)`를 케이스 컴포넌트가 활성인 상태에서 몸체당 한 번만 부른다.

## 결과 파일
`cad.py build`는 `<out>.png`·`.step`·`.sc`를 내고, `build` 모드면 `<out>_parts/<최상위 컴포넌트 이름>.step`도 하나씩 낸다. 좌표는 조립 위치 그대로다. `_parts`의 STEP도 하위 컴포넌트 구조와 이름을 유지하고(0.76.0부터), 두께 0 랜드 면(`LAND_`)만 뺀다. 측정(`steps.json`)에는 `_parts`의 파일을 넣는다.
- 다른 빌드와 비교하려면 → **조립 STEP끼리** `python scripts/cad.py compare <이전 조립 STEP> <out>.step`. 부품이 여럿인 컴포넌트(PCB)의 `_parts` 하나를 Fusion이나 0.48.1이 낸 STEP과 비교하면 하위 이름이 달라 "다름"이 나온다(0.76.0 `_parts`끼리는 비교된다).
- stderr의 `STEP 경고 …` 줄 읽는 법 → 형상을 잃은 경고(`left out: face #…`, `not imported: …`, `imported as surfaces: the outer shell is not closed`, `the rest are left out`)는 실행기가 코드 2로 멈춘다. 계속 진행하는 줄은 정리 알림이다. 예: `N faces not imported: its coincident boundary edges were collapsed within tolerance`는 STEP이 적은 공차 안에서 겹친 모서리 사이의 조각 면을 없앤 것이다(실제 다이얼에서 부피·겉넓이·경계 상자가 허용 0.01 mm 안에서 같았다).
  한계: 실행기는 경고 문구로 구분한다. 처음 보는 문구는 멈추지 않고 알리기만 하므로, `not imported`·`left out`이 든 낯선 줄이 있으면 `compare`로 확인한다.
  한계: STEP의 `ADVANCED_BREP_SHAPE_REPRESENTATION` 항목 참조가 깨져 있으면 SolidCraft가 경고 없이 몸체를 버린다(40개 중 1개, 경고 0건). 밖에서 받은 STEP은 `cad.py measure`가 찍는 `bodies` 수를 파일의 몸체 수와 맞춰 본다.
- STEP이 적은 공차 → 실행기가 STEP을 읽을 때마다 `UNCERTAINTY_MEASURE_WITH_UNIT` 값을 `2.E-5`로 낮춘 임시 사본을 쓴다(원본은 그대로). Fusion STEP의 0.01을 그대로 읽으면 0.15 mm 이하 리브·홈의 단면 선이 빠지고, 0.01 mm보다 얕은 겹침이 접촉으로 나온다. `solidcraft-cli`나 MCP로 Fusion STEP을 직접 열어 재면 이 처리가 없으므로, 단면·간섭은 `cad.py`로 잰다. 압축·XML STEP(`.step.gz`·`.stpZ`·`.stpx`), `POSITIVE_LENGTH_MEASURE`로 적은 공차, 괄호 안에 주석이 있는 공차, 깨진 숫자(`1.E`)는 낮추지 않고 그대로 읽는다.
  한계: 값을 mm로 본다. 길이 단위가 m인 STEP은 낮추지 않는다(지금까지 쓴 STEP은 모두 mm).
- `단면 윤곽이 닫히지 않음`·`단면 선을 빠뜨림`·`그릴 수 없는 단면 곡선`(코드 2) → 틀린 그림을 내지 않으려고 멈춘 것이다. 평면이 몸체 모서리에 딱 닿은 위치일 수 있으니 `--offset`을 0.02~0.05 옮겨 다시 자른다(`CASE_TRAY` y=5는 0.01로는 못 벗어나고 0.02부터 된다). 그래도 나면 그 몸체를 `compare`로 확인한다.
- 옛 `params.json`의 절대 경로가 없는 폴더를 가리키면 → 실제 폴더를 확인하고 사본에서 경로만 바꿔 쓴다(원본은 그대로).
