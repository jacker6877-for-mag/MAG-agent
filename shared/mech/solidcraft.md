# SolidCraft 형상 스크립트 쓰기

`mechanical.cad_tool: solidcraft`일 때 `commands()`를 쓰는 데 필요한 명령 사실. 절차·규칙은 `shared/mech/detail.md`, 본보기는 `scripts/solidcraft/example_case.py`.
출처: SolidCraft 0.48.1 명령줄을 직접 돌려 확인(2026-12-29). 여기 없는 명령은 `solidcraft-cli commands <낱말>`로 찾는다(예: `solidcraft-cli commands solid.extrude`. 낱말 없이 부르면 전체 목록이 나와 너무 길다). 그 설명에만 있고 돌려 보지 않은 것은 작은 형상으로 먼저 확인한다.

## 형식
- `def commands(P, concept, mode) -> list[dict]`가 `[{"command": "...", "params": {...}}, ...]`를 돌려준다. `case_lib.cmd("solid.box", length=..., ...)`가 한 항목을 만든다. 단위 mm, Z 위.
- 한 단계라도 실패하면 아무 파일도 나오지 않고 종료 코드 1, stderr에 단계 번호와 이유가 나온다(타임라인 피처 실패는 번호 없이 이유만).
- `mode`를 스크립트가 직접 처리해야 한다: `build` 조립 상태, `explode` 부품을 띄운 상태, `stepN` 조립 순서 N번째까지의 부품만. 무시하면 조립된 그림이 종료 코드 0으로 나온다.

## 컴포넌트와 부품 배치
- `component.create {"name": "CASE_TRAY"}`는 만들면서 활성화한다 → 그 안에서 몸체를 만든다 → `component.activate {"component": "root"}`로 나온다. 최상위 컴포넌트 이름이 `CASE_`·`PCB_`·`PART_`·`MOVE_`·`BOLT_` 접두사를 갖는다. 루트에 바로 만든 몸체는 측정되지 않는다.
- 부품 STEP: `file.insert_step {"path": <절대 경로>, "name": "PCB_MAIN", "matrix": [[1,0,0,x],[0,1,0,y],[0,0,1,z]]}` — 넷째 값이 이동이다. 활성 컴포넌트 안에 들어가므로 `root`에서 부른다.
- 부품을 돌려 놓으려면 → 같은 `matrix`의 앞 3×3에 회전을 넣는다(행 우선 3×4). Z축 임의 각도(45° 등)와 아랫면 뒤집기(x·z축 반전)가 정상 동작한다.
  ```python
  ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
  s = -1 if side == "bottom" else 1
  matrix = [[s * ca, -sa, 0, x], [s * sa, ca, 0, y], [0, 0, s, z]]
  ```
- 부품 STEP의 랜드 면을 지우려면 → `file.insert_step` 바로 뒤에 `*case_lib.drop_land(<STEP 경로>)`(`component.delete {"component": "LAND_<mpn>"}`). **반드시 넣는다.** 두께 0 면마다 몸체가 되어 조립 몸체가 10,000개를 넘으면 그 STEP을 다시 읽을 수 없다(SolidCraft가 나머지를 버려서 `build`·`section`·`compare`·`measure`가 코드 2).
  ```python
  B.do("file.insert_step", path=path, name=f"{ref}_{mpn}", matrix=matrix)
  B.out += case_lib.drop_land(path)
  ```
- `explode`·`stepN`에서 직접 만든 컴포넌트를 띄우려면 → `root`에서 `occurrence.move {"occurrence": <컴포넌트 이름>, "translate": [0, 0, dz]}`. 이동은 부를 때마다 쌓이지만 빌드마다 새 문서라 컴포넌트당 한 번만 부르면 된다(부품 STEP은 `matrix`의 이동 값을 `mode`에 따라 바꿔도 된다).
  ```python
  if lift.get(name):
      B.do("component.activate", component="root")
      B.do("occurrence.move", occurrence=name, translate=[0, 0, lift[name]])
  ```

## 몸체 만들기
- 상자 `solid.box {"length", "width", "height", "corner": [x,y,z], "operation": "new", "body_name"}` — X·Y·Z 길이와 최소 모서리.
- 원기둥 `solid.cylinder {"radius", "height", "base": [x,y,z], "axis": "Z", "operation": "new", "body_name"}`.
- X·Y축 원기둥이 필요하면 → `axis`에 `"X"`·`"Y"`(`base`는 시작 면 중심, `height`는 축 방향 길이): `do("solid.cylinder", radius=r, height=x1 - x0, base=[x0, yy, zz], axis="X", operation="new", body_name=name)`.
- 원뿔·접시 자리는 → `solid.cone {"radius", "top_radius", "height", "base", "operation": "new", "body_name"}`(`top_radius`를 빼면 뾰족한 원뿔): `do("solid.cone", radius=r0, top_radius=r1, height=z1 - z0, base=[x, y, z0], operation="new", body_name=name)`.
- 다각형 돌출(XY 평면): `sketch.create {"plane": "XY", "offset": "2", "name"}` → `sketch.line {"points": [[x,y], ...], "closed": true}` → `sketch.finish {}` → `solid.extrude {"distance", "operation": "new|join|cut", "body_name"}`. 안쪽에 닫힌 선을 하나 더 그리면 구멍이 된다. `XZ` 평면은 스케치 y가 −Z다. 길이 0 선은 거절된다. 스케치는 STEP에 나가지 않는다.
- 합치기·빼기 `solid.combine {"target": <몸체>, "tools": [<몸체>, ...], "operation": "join|cut|intersect"}` — 도구 몸체는 사라진다. 도구 몸체를 만들어 `combine`으로 빼는 쪽을 쓴다(곡면에 닿는 직접 `cut`은 실패할 수 있다). 떨어져 있는 몸체를 `join`하면 STEP에서 솔리드가 나뉜다.
- 겹치는 부분만 남기려면(부채꼴, 원 안으로 자른 상자) → `intersect`: `case_lib.combine(body, [tool], "intersect")`, 예 `I(box(-fs["x"], -R - 1.0, fs["z0"], fs["x"], fs["y_in"], ztop), cyl(0, 0, fs["z0"] - 0.1, ztop + 0.1, fs["r_out"]))`.
- 필렛 `solid.fillet {"edges": [[x,y,z], ...], "radius"}`, 쉘 `solid.shell {"faces": [[x,y,z]], "thickness"}` — 좌표에서 가장 가까운 모서리·면을 고른다. `faces`가 열릴 면이다. 바깥 필렛 → 쉘 → 안쪽 형상 순서.
- 원형 모서리나 이어진 모서리를 둥글리려면 → `edges`에 그 모서리 위의 점 하나, `body`에 몸체 이름. 접해서 이어진 모서리는 함께 처리된다(`tangent_chain` 기본 true): `do("solid.fillet", edges=[[0, R, H]], radius=cs["dome_fillet"], body=c)`.
- 몸체 색은 → `appearance.assign {"bodies": [<몸체>, ...], "color": "#rrggbb", "opacity": 0~1}`: `do("appearance.assign", bodies=[t], color="#1c1c1c", opacity=1)`.
- 보스·PCB 리브·개구부·포켓은 직접 그리지 않고 `case_lib.feature_commands(features, floor_z, body, wall)`를 케이스 컴포넌트가 활성인 상태에서 몸체당 한 번만 부른다.

## 결과 파일
`cad.py build`는 `<out>.png`·`.step`·`.sc`를 내고, `build` 모드면 `<out>_parts/<최상위 컴포넌트 이름>.step`도 하나씩 낸다. 좌표는 조립 위치 그대로다. `_parts`의 STEP에는 하위 컴포넌트 이름과 두께 0 랜드 면(`LAND_`)이 없다(전체 구조는 조립 STEP에 있다). 측정(`steps.json`)에는 `_parts`의 파일을 넣는다.
- 다른 빌드와 비교하려면 → **조립 STEP끼리** `python scripts/cad.py compare <이전 조립 STEP> <out>.step`. 부품이 여럿인 컴포넌트(PCB)는 `_parts`에 하위 이름이 없어 `_parts`끼리(또는 `_parts`와) 비교하면 늘 "다름"이다.
- 옛 `params.json`의 절대 경로가 없는 폴더를 가리키면 → 실제 폴더를 확인하고 사본에서 경로만 바꿔 쓴다(원본은 그대로).
