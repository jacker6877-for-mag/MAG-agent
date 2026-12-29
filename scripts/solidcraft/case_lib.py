"""scripts/case_features.py 항목 → SolidCraft 명령 목록. 치수·순서·적용 규칙은 scripts/fusion/case_lib.py의 apply_features와 같다.
형상 스크립트가 `from scripts.solidcraft import case_lib`로 쓴다. 단위 mm. 케이스 몸체가 든 컴포넌트를 활성화한 상태에서 실행한다.
도구 몸체를 만들어 solid.combine으로 합치거나 뺀다(곡면에 닿는 직접 cut은 실패할 수 있다).
"""
import itertools
import re
from pathlib import Path


def cmd(command, **params):
    return {"command": command, "params": params}


def _step_text(s):
    """STEP 문자열의 \\X2\\…\\X0\\(UTF-16 16진)를 글자로. 비ASCII 부품 이름이 컴포넌트 이름과 같아야 지워진다."""
    return re.sub(r"\\X2\\([0-9A-F]+)\\X0\\", lambda m: bytes.fromhex(m[1]).decode("utf-16-be"), s)


def drop_land(step):
    """file.insert_step 바로 뒤에 붙이는 명령: 그 STEP의 두께 0 랜드 면 컴포넌트(LAND_<mpn>)를 지운다.
    놔두면 면마다 몸체가 되어 조립 STEP이 SolidCraft의 몸체 한도(100,000개)에 가까워지고 빌드·읽기가 느려진다. 넣자마자 지우므로 이름은 늘 하나다."""
    names = dict.fromkeys(re.findall(rb"'(LAND_[^':]*)'", Path(step).read_bytes()))
    return [cmd("component.delete", component=_step_text(n.decode())) for n in names]


def box(x0, y0, z0, x1, y1, z1, name):
    return cmd("solid.box", length=x1 - x0, width=y1 - y0, height=z1 - z0, corner=[x0, y0, z0], operation="new",
               body_name=name)


def cyl(x, y, z0, z1, d, name):
    return cmd("solid.cylinder", radius=d / 2, height=z1 - z0, base=[x, y, z0], operation="new", body_name=name)


def combine(target, tools, operation):
    return cmd("solid.combine", target=target, tools=tools, operation=operation)


def feature_commands(features, floor_z, body, wall=1.0):
    """features를 몸체 body에 적용하는 명령 목록. 인자 뜻은 fusion/case_lib.apply_features와 같다.
    몸체당 한 번만 부른다(도구 몸체·pcb_rib 스케치 이름이 겹친다)."""
    order = {"boss": 0, "pcb_rib": 1, "opening": 2, "pocket": 3}
    out, count = [], itertools.count(1)

    def name():
        return f"{body}_T{next(count)}"

    def apply(operation, make, *args):
        n = name()
        out.extend((make(*args, n), combine(body, [n], operation)))

    for f in sorted(features, key=lambda f: order[f["kind"]]):
        k = f["kind"]
        if k == "boss":
            apply("join", cyl, f["x"], f["y"], floor_z, f["z_top"], f["od"])
            if f.get("rest_z"):  # MECH-S19 옆면 거치 리브 4개 (PCB 아래면까지)
                r, w = f["rest_r"], f["rest_w"]
                apply("join", box, f["x"] - r, f["y"] - w / 2, floor_z, f["x"] + r, f["y"] + w / 2, f["rest_z"])
                apply("join", box, f["x"] - w / 2, f["y"] - r, floor_z, f["x"] + w / 2, f["y"] + r, f["rest_z"])
            apply("cut", cyl, f["x"], f["y"], floor_z, f["z_top"], f["hole"])
        elif k == "opening":
            u0, v0, u1, v1 = f["rect"]
            a, face = f["at"], f["face"]
            reach = f["depth"] + wall + 1.0  # shortcut: +1.0 여유는 벽 바깥면 위치를 몰라서 둔 값, 벽 바깥면 z/좌표를 받으면 제거
            if face == "+x":
                apply("cut", box, a, u0, v0, a + reach, u1, v1)
            elif face == "-x":
                apply("cut", box, a - reach, u0, v0, a, u1, v1)
            elif face == "+y":
                apply("cut", box, u0, a, v0, u1, a + reach, v1)
            elif face == "-y":
                apply("cut", box, u0, a - reach, v0, u1, a, v1)
            else:
                apply("cut", box, u0, v0, a, u1, v1, a + wall + 1.0)  # shortcut: top 벽은 부품 윗면 바로 위에 있다고 가정
        elif k == "pcb_rib":
            # 바깥·안쪽 두 루프를 그린 스케치를 돌출하면 안쪽 루프는 구멍이 되어 링이 나온다
            z0, z1 = f["z"]
            n = name()
            out += [cmd("sketch.create", plane="XY", offset=str(z0), name=f"{n}_rib"),
                    cmd("sketch.line", points=[list(p) for p in f["outer"]], closed=True),
                    cmd("sketch.line", points=[list(p) for p in f["inner"]], closed=True),
                    cmd("sketch.finish"),
                    cmd("solid.extrude", distance=z1 - z0, operation="new", body_name=n),
                    combine(body, [n], "join")]
        elif k == "pocket":
            (x0, y0, z0), (x1, y1, z1) = f["box"]
            apply("cut", box, x0, y0, z0, x1, y1, z1)
    return out
