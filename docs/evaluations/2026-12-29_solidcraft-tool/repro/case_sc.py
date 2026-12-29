"""interview-test 케이스 C2(돔 탑캡 + 바닥 트레이)의 SolidCraft 형상 스크립트.
Fusion 스크립트 ref/R-20261216-0031.1/model/case.py를 같은 치수·같은 순서로 옮긴 것. 함수 이름도 그쪽과 맞췄다.
실행: python scripts/cad.py build --tool solidcraft <case_sc.py> <params.json> C2 <build|explode|stepN> <out.png> [--views]
좌표: 케이스 중심 바닥 원점, +x = 0°, USB 180°, 앞(그릴) 270°, 뒤 90°. 단위 mm. 치수는 params.json·features.json에서만 읽는다.
"""
import json
import math
from pathlib import Path

from scripts.solidcraft import case_lib
from scripts.solidcraft.case_lib import cmd

USB_EDGE_FILLET = 0.3  # case.py의 같은 이름 상수: USB 구멍 바깥 모서리 둥글림 (예각 모서리의 얇은 두께 제거, MECH-S04)

# case.py의 재질 이름(무광 플라스틱 등)에 가까운 색. 형상에는 영향 없음
WHITE, GREY, DARK, GREEN, METAL = "#d8d8d4", "#8c8c8c", "#1c1c1c", "#1f7a3a", "#b8b8bc"
YELLOW, GLASS, ORANGE, RED = "#e0a020", "#a8c8d8", "#e07820", "#c02020"


class Builder:
    """명령을 쌓는다. 도형 메서드는 새 몸체 이름을 돌려주고, U·D·I(합·차·교)는 첫 몸체를 바꾸고 그 이름을 돌려준다."""

    def __init__(self):
        self.out, self.n = [], 0

    def do(self, command, **params):
        self.out.append(cmd(command, **params))

    def name(self):
        self.n += 1
        return f"TOOL_{self.n}"

    def comp(self, name):
        self.do("component.activate", component="root")
        self.do("component.create", name=name)

    def cone(self, x, y, z0, r0, z1, r1, name=None):
        name = name or self.name()
        self.do("solid.cone", radius=r0, top_radius=r1, height=z1 - z0, base=[x, y, z0], operation="new", body_name=name)
        return name

    def cyl(self, x, y, z0, z1, r, name=None, axis="Z"):
        """axis Z: (x, y)에서 z0~z1. X·Y축 원기둥은 cyl_axis."""
        name = name or self.name()
        self.do("solid.cylinder", radius=r, height=z1 - z0, base=[x, y, z0], operation="new", body_name=name)
        return name

    def cyl_axis(self, base, length, r, axis):
        name = self.name()
        self.do("solid.cylinder", radius=r, height=length, base=base, axis=axis, operation="new", body_name=name)
        return name

    def box(self, x0, y0, z0, x1, y1, z1, name=None):
        name = name or self.name()
        self.out.append(case_lib.box(x0, y0, z0, x1, y1, z1, name))
        return name

    def obox(self, cx, cy, ux, uy, L, W, z0, z1):
        """(ux, uy) 방향 길이 L, 그 직각 방향 폭 W의 기운 상자."""
        name = self.name()
        pts = [[cx + s * L / 2 * ux - t * W / 2 * uy, cy + s * L / 2 * uy + t * W / 2 * ux]
               for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        self.do("sketch.create", plane="XY", offset=str(z0), name=f"{name}_sk")
        self.do("sketch.line", points=pts, closed=True)
        self.do("sketch.finish")
        self.do("solid.extrude", distance=z1 - z0, operation="new", body_name=name)
        return name

    def combine(self, a, b, operation):
        self.out.append(case_lib.combine(a, b if isinstance(b, list) else [b], operation))
        return a

    def U(self, a, b):
        return self.combine(a, b, "join")

    def D(self, a, b):
        return self.combine(a, b, "cut")

    def I(self, a, b):
        return self.combine(a, b, "intersect")

    def fillet(self, body, points, r):
        self.do("solid.fillet", edges=points, radius=r, body=body)

    def look(self, bodies, color, opacity=1):
        self.do("appearance.assign", bodies=bodies, color=color, opacity=opacity)

    def ring(self, x, y, z0, z1, ri, ro, name=None):
        return self.D(self.cyl(x, y, z0, z1, ro, name), self.cyl(x, y, z0 - 0.1, z1 + 0.1, ri))

    def sector(self, r0, r1, a0, a1, z0, z1, name=None):
        """환형 부채꼴 (a1 - a0 < 180°)."""
        s = 100.0
        body = self.ring(0, 0, z0, z1, r0, r1, name)
        for a, sign in ((math.radians(a0), 1), (math.radians(a1), -1)):
            nx, ny = -math.sin(a) * sign, math.cos(a) * sign
            self.I(body, self.obox(nx * s / 2, ny * s / 2, math.cos(a), math.sin(a), 2 * s, s, z0 - 1, z1 + 1))
        return body

    def radial_box(self, deg, r0, r1, w, z0, z1):
        ca, sa = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        return self.obox((r0 + r1) / 2 * ca, (r0 + r1) / 2 * sa, ca, sa, r1 - r0, w, z0, z1)

    def usb_rrect(self, x0, x1, uh):
        """x축 방향 둥근 사각 기둥 (USB 구멍): 폭 w(y)·높이 h(z)·모서리 r, 중심 z zc."""
        w, h, r, zc = uh["w"], uh["h"], uh["r"], uh["zc"]
        b = self.box(x0, -w / 2 + r, zc - h / 2, x1, w / 2 - r, zc + h / 2)
        self.U(b, self.box(x0, -w / 2, zc - h / 2 + r, x1, w / 2, zc + h / 2 - r))
        for yy in (-w / 2 + r, w / 2 - r):
            for zz in (zc - h / 2 + r, zc + h / 2 - r):
                self.U(b, self.cyl_axis([x0, yy, zz], x1 - x0, r, "X"))
        return b


def bosses(feats):
    return [f for f in feats if f["kind"] == "boss"]


def build_tray(B, P, feats):
    cs, lp, fz = P["case"], P["lip"], P["floor_z"]
    R, TZ = cs["R"], cs["split_z"]
    bo = P["boss_override"]
    z0b = P["battery_seat"]["tray_z0"]
    B.comp("CASE_TRAY")
    t = B.cyl(0, 0, z0b, TZ, R, "CASE_TRAY")
    B.fillet(t, [[0, R, z0b]], cs["bottom_fillet"])
    Rin = lp["r_in"]
    B.D(t, B.cyl(0, 0, fz, TZ + 0.5, Rin))
    B.U(t, B.ring(0, 0, TZ - 0.5, TZ + lp["h"], lp["r_in"], lp["r_out"]))  # MECH-S16 립
    br = P["boss_rib"]  # MECH-S05 보스-벽 리브
    for f in bosses(feats):
        a = math.atan2(f["y"], f["x"])
        r0, r1 = math.hypot(f["x"], f["y"]), Rin + 0.3
        rc = (r0 + r1) / 2
        B.U(t, B.obox(rc * math.cos(a), rc * math.sin(a), math.cos(a), math.sin(a), r1 - r0, br["w"], fz - 0.1, br["z1"]))
    m = P["magnets"]
    for x, y in m["xy"]:
        B.U(t, B.ring(x, y, fz - 0.1, fz + m["ring_h"], m["r"] + m["gap"], m["r"] + m["gap"] + m["ring_w"]))
    mc = P["mic"]  # 마이크 음향 덕트
    dx0, dy0, dx1, dy1 = mc["duct"]
    B.U(t, B.box(dx0, dy0, fz - 0.1, dx1, dy1, mc["duct_z1"]))
    use = []  # 보스(윗면·구멍은 boss_override)와 pogo 리브. main 둘레 리브와 개구부는 case.py처럼 쓰지 않는다
    for f in feats:
        if f["kind"] == "boss":
            use.append({**f, "z_top": bo["z_top"], "hole": bo["hole"]})
        elif f["kind"] == "pcb_rib" and f["board"] == "pogo":
            use.append({**f, "z": [P["pogo_rib_z0"], f["z"][1]]})
    B.out += case_lib.feature_commands(use, fz, t, wall=R - lp["r_in"])
    bp = P["bumpon"]  # 볼트 관통 + 범폰 포켓 + 접시 자리 (MECH-S15, S09, S32)
    for f in bosses(feats):
        B.U(t, B.I(B.cyl(f["x"], f["y"], fz - 0.1, bp["pad_z1"], bp["pad_r"]), B.cyl(0, 0, fz - 0.1, bp["pad_z1"], Rin + 0.3)))
    hr, z0 = bo["hole"] / 2, P["bolt"]["head_z"]
    for f in bosses(feats):
        x, y = f["x"], f["y"]
        B.D(t, B.cyl(x, y, -0.5, bp["pocket_z"], bp["pocket_d"] / 2))
        B.D(t, B.cyl(x, y, -0.5, fz + 2.0, hr))
        if z0 > bp["pocket_z"]:
            B.D(t, B.cyl(x, y, bp["pocket_z"] - 0.01, z0, P["bolt"]["passage_d"] / 2))
            B.D(t, B.cone(x, y, z0, bo["csk_d"] / 2, z0 + (bo["csk_d"] / 2 - hr), hr))
        else:
            B.D(t, B.cone(x, y, z0 - 0.5, bo["csk_d"] / 2 + 0.5, z0 + (bo["csk_d"] / 2 - hr), hr))
    bs = P["battery_seat"]
    B.D(t, B.box(-bs["half"], -bs["half"], bs["z0"], bs["half"], bs["half"], fz + 0.01))
    uh = P["usb_hole"]  # MECH-S44: 바깥 막은 닫힌 둥근 구멍, 안쪽은 위로 일자 트임
    B.D(t, B.usb_rrect(-R - 1.0, -(lp["r_in"] - 1.0), uh))
    B.D(t, B.box(uh["x_front"], -uh["slot_y"], uh["open_z0"], -(lp["r_in"] - 1.0), uh["slot_y"], TZ + lp["h"] + 0.5))
    ph = P["pogo_holes"]
    B.D(t, [B.cyl(x, y, -0.5, fz + 0.5, ph["d"] / 2) for x, y in ph["xy"]])
    px, py = mc["port"]  # 마이크 구멍: 수평(뒤 벽 관통) + 수직(포트까지)
    r = mc["bore_d"] / 2
    B.D(t, B.cyl_axis([px, py, mc["z"]], R + 1.5 - py, r, "Y"))
    B.D(t, B.cyl(px, py, mc["z"] - 0.5, mc["duct_z1"] + 0.3, r))
    fs, ztop = P["fpc_slot"], TZ + lp["h"] + 0.5  # FFC 통로
    B.D(t, B.I(B.box(-fs["x"], -R - 1.0, fs["z0"], fs["x"], fs["y_in"], ztop), B.cyl(0, 0, fs["z0"] - 0.1, ztop + 0.1, fs["r_out"])))
    ws = P.get("wire_slot")  # 배터리 리드선 세로 홈
    if ws:
        B.D(t, B.I(B.radial_box(ws["deg"], Rin - 2.0, R + 1.0, ws["w"], ws["z0"], ztop), B.cyl(0, 0, ws["z0"] - 0.1, ztop + 0.1, ws["r_out"])))
    B.fillet(t, [[-R, 0, uh["zc"] + uh["h"] / 2]], USB_EDGE_FILLET)  # 접한 모서리 사슬 전체가 함께 둥글려진다
    B.look([t], DARK)


def build_cap(B, P, feats):
    cs, lp = P["case"], P["lip"]
    R, W, TZ, H = cs["R"], cs["cap_wall"], cs["split_z"], cs["H"]
    B.comp("CASE_TOPCAP")
    c = B.cyl(0, 0, TZ, H, R, "CASE_TOPCAP")
    B.fillet(c, [[0, R, H]], cs["dome_fillet"])
    core = B.cyl(0, 0, TZ - 1, H - W, R - W)
    B.fillet(core, [[0, R - W, H - W]], cs["dome_fillet"] - W)
    B.D(c, core)
    B.D(c, B.cyl(0, 0, TZ - 1, TZ + lp["h"] + lp["gap_z"], lp["r_out"] + lp["gap_r"]))  # 립 홈 (MECH-S16/S07)
    B.D(c, B.cyl(0, 0, 20.0, H + 1, P["cap_opening_r"]))  # 20.0·H+1은 case.py의 컷 여유값
    gf = P["cap_gap_fill"]
    ha = math.degrees(math.asin(gf["x"] / gf["r"][1]))
    B.U(c, B.sector(gf["r"][0], gf["r"][1], -90 - ha, -90 + ha, gf["z"][0], gf["z"][1]))
    cb = P["cap_boss"]
    for f in bosses(feats):
        B.U(c, B.cyl(f["x"], f["y"], cb["z0"], H + 1, cb["od"] / 2))
    outer = B.cyl(0, 0, TZ - 1, H + 5, R + 5)  # 돔 밖으로 나온 보스 끝을 자른다
    dome = B.cyl(0, 0, TZ - 1, H, R)
    B.fillet(dome, [[0, R, H]], cs["dome_fillet"])
    B.D(c, B.D(outer, dome))
    for f in bosses(feats):
        B.D(c, B.cyl(f["x"], f["y"], cb["z0"] - 0.5, cb["pilot_z1"], cb["pilot"] / 2))
    uh = P["usb_hole"]  # MECH-S44 USB 상하 고정 탭
    tx0, tx1 = uh["tab_x"]
    B.U(c, B.box(tx0, -uh["tab_y"], uh["usb_top"] + uh["tab_gap_z"], tx1, uh["tab_y"], TZ + lp["h"] + lp["gap_z"] + 0.3))
    g, holes = P["grille"], []  # 스피커 그릴 (보스 둘레에 걸리는 구멍은 뺀다)
    for rr in g["rows"]:
        for k in range(g["n"]):
            a = math.radians(g["deg0"] + (g["deg1"] - g["deg0"]) * k / (g["n"] - 1))
            hx, hy = rr * math.cos(a), rr * math.sin(a)
            if all(math.hypot(hx - f["x"], hy - f["y"]) >= cb["od"] / 2 + g["hole_d"] / 2 + g["boss_clear"] for f in bosses(feats)):
                holes.append(B.cyl(hx, hy, g["z0"], H + 1, g["hole_d"] / 2))
    B.D(c, holes)
    sf = P["spk_fence"]
    for x0, y0, x1, y1 in [sf["outer"]] + sf["tabs"]:
        B.U(c, B.box(x0, y0, sf["z"][0], x1, y1, sf["z"][1]))
    B.look([c], WHITE)


def build_ledring(B, P, feats):
    lr = P["ledring"]
    B.comp("PART_LEDRING")
    ring = B.ring(0, 0, lr["z0"], lr["z1"], lr["r_in"], lr["r_out"], "light_guide")
    B.U(ring, B.ring(0, 0, lr["flange_z"][0], lr["flange_z"][1], lr["r_in"], lr["flange_r"]))
    gx0, gy0, gx1, gy1 = lr["gap_box"]
    B.D(ring, B.box(gx0, gy0, lr["z0"] - 1, gx1, gy1, lr["z1"] + 1))
    B.look([ring], YELLOW)


def build_dial(B, P, feats):
    d, sn = P["dial"], P["dial_snap"]
    B.comp("MOVE_DIAL")
    kb = B.cyl(0, 0, d["z0"], d["z1"], d["r"], "dial_knob")
    B.U(kb, B.cyl(0, 0, d["hub_z0"], d["z0"] + 0.1, d["hub_r"]))
    B.D(kb, B.cyl(0, 0, d["hub_z0"] - 0.1, d["seat_z"], d["bore_r"]))
    B.D(kb, B.cyl(0, 0, d["seat_z"] - 0.1, d["z1"] + 0.1, d["hole_r"]))
    for deg in sn["key_deg"]:  # 키 리브
        B.U(kb, B.radial_box(deg, *sn["key_r"], sn["key_w"], *sn["key_z"]))
    for deg in sn["arm_deg"]:  # 스냅 후크
        B.D(kb, B.radial_box(deg, *sn["slot_r"], sn["slot_w"], *sn["slot_z"]))
        r0, r1 = sn["arm_r"]
        B.U(kb, B.radial_box(deg, r0, r1, sn["arm_w"], *sn["arm_z"]))
        lr0, (lz0, lz1) = sn["lip_r"], sn["lip_z"]
        B.U(kb, B.D(B.radial_box(deg, lr0, r0 + 0.05, sn["arm_w"], lz0, lz1),
                    B.cone(0, 0, lz0 - 0.001, r0 + 0.001, lz1 + 0.001, lr0 - 0.001)))
    B.fillet(kb, [[0, d["r"], d["z1"]]], d["fillet"])
    B.look([kb], METAL)


def build_button(B, P, feats):
    bt = P["button"]
    B.comp("MOVE_BUTTON")
    b = B.cyl(0, 0, *bt["cap_z"], bt["cap_r"], "press_button")
    B.U(b, B.cyl(0, 0, bt["stem_z0"], bt["cap_z"][0] + 0.1, bt["stem_r"]))
    B.U(b, B.cyl(0, 0, *bt["flange_z"], bt["flange_r"]))
    B.look([b], GREY)


def part_box(name, key, color):
    def f(B, P, feats):
        if P.get(key):
            B.comp(name)
            B.look([B.box(*P[key]["box"], P[key]["name"])], color)
    return f


def reserve(name, key, body, color):  # 안테나·케이블 예약 공간 (실물 아님, 침범 검사용)
    def f(B, P, feats):
        a = P[key]
        B.comp(name)
        B.look([B.sector(*a["r"], *a["deg"], *a["z"], body)], color, 0.4)
    return f


def build_magnet(B, P, feats):
    m, fz = P["magnets"], P["floor_z"]
    B.comp("PART_MAGNET")
    B.look([B.cyl(x, y, fz, fz + m["t"], m["r"], f"magnet_{i}") for i, (x, y) in enumerate(m["xy"], 1)], METAL)


def build_wire(B, P, feats):
    ws, wr = P.get("wire_slot"), P.get("wire")
    if ws and wr:
        B.comp("PART_WIRE")
        ca, sa = math.cos(math.radians(ws["deg"])), math.sin(math.radians(ws["deg"]))
        B.look([B.cyl(wr["r"] * ca - t * sa, wr["r"] * sa + t * ca, *wr["z"], wr["d"] / 2, f"wire_{i}")
                for i, t in enumerate((-wr["t"], wr["t"]), 1)], RED)


def build_bolt(B, P, feats):
    bo = P["bolt"]
    B.comp(bo["name"])
    hh, z0 = (bo["head_d"] - bo["hole_d"]) / 2, bo["head_z"]
    names = []
    for i, f in enumerate(bosses(feats), 1):
        x, y = f["x"], f["y"]
        b = B.cone(x, y, z0, bo["head_d"] / 2 - 0.01, z0 + hh, bo["hole_d"] / 2 - 0.01, bo["name"].split("_")[1] + f"_{i}")
        names.append(B.U(b, B.cyl(x, y, z0 + hh - 0.01, z0 + bo["len"], bo["shank_d"] / 2 - 0.01)))
    B.look(names, METAL)


def build_bumpon(B, P, feats):
    bp = P["bumpon"]
    B.comp("PART_BUMPON")
    B.look([B.cyl(f["x"], f["y"], bp["pocket_z"] - bp["t"], bp["pocket_z"], bp["d"] / 2, f"bumpon_{i}")
            for i, f in enumerate(bosses(feats), 1)], GREY)


def part_matrix(x, y, z, rot, side):
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    s = -1 if side == "bottom" else 1  # 아랫면 부품: x축과 z축을 뒤집는다 (case.py part_matrix와 같다)
    return [[s * ca, -sa, 0, x], [s * sa, ca, 0, y], [0, 0, s, z]]


def place_parts(B, P, bd):
    ox, oy = bd["origin"]
    ov = P.get("part_step_override", {})
    for ref, mpn, x, y, rot, side in bd["parts"]:
        path = ov.get(mpn) or str(Path(P["parts_dir"]) / f"{mpn}.step")
        B.do("file.insert_step", path=path, name=f"{ref}_{mpn}",
             matrix=part_matrix(ox + x, oy + y, bd["top"] - (0 if side == "top" else bd["t"]), rot, side))
        # case.py strip_surfaces와 같은 처리: 두께 0 랜드 면을 지운다. 놔두면 면 몸체가 약 1만 2천 개라
        # 조립 STEP을 다시 읽을 때 SolidCraft의 몸체 한도(10000)에 걸려 뒤쪽 컴포넌트가 빠진다
        if f"'LAND_{mpn}'".encode() in Path(path).read_bytes():
            B.do("component.delete", component=f"LAND_{mpn}")  # 넣자마자 지우므로 이 이름은 늘 하나뿐이다


def build_pcb_main(B, P, feats):
    bm = P["boards"]["main"]
    B.comp("PCB_MAIN")
    z1, (ox, oy) = bm["top"], bm["origin"]
    z0 = z1 - bm["t"]
    brd = B.cyl(0, 0, z0, z1, bm["r"], "pcb_main_1.6T")
    px, py = P["mic"]["port"]
    B.D(brd, [B.cyl(ox + hx, oy + hy, z0 - 0.1, z1 + 0.1, bm["hole_d"] / 2) for hx, hy in bm["holes"]]
        + [B.cyl(px, py, z0 - 0.1, z1 + 0.1, 0.4)])  # 0.4 = case.py의 마이크 음향 구멍 반지름
    B.look([brd], GREEN)
    place_parts(B, P, bm)


def build_pcb_pogo(B, P, feats):
    bp = P["boards"]["pogo"]
    B.comp("PCB_POGO")
    (ox, oy), (x0, y0, x1, y1) = bp["origin"], bp["box"]
    B.look([B.box(ox + x0, oy + y0, bp["top"] - bp["t"], ox + x1, oy + y1, bp["top"], "pcb_pogo_1.6T")], GREEN)
    place_parts(B, P, bp)


def builders(P):
    return {"CASE_TRAY": build_tray, "CASE_TOPCAP": build_cap, "PCB_MAIN": build_pcb_main, "PCB_POGO": build_pcb_pogo,
            "PART_LEDRING": build_ledring, "PART_SPEAKER": part_box("PART_SPEAKER", "speaker", DARK), "PART_MAGNET": build_magnet,
            "PART_BATTERY": part_box("PART_BATTERY", "battery", ORANGE), "PART_WIRE": build_wire,
            "PART_J4_PLUG": part_box("PART_J4_PLUG", "j4_plug", WHITE),
            "PART_ANT_RESERVE": reserve("PART_ANT_RESERVE", "ant_reserve", "antenna_reserve", YELLOW),
            "PART_CABLE_RESERVE": reserve("PART_CABLE_RESERVE", "cable_reserve", "cable_80mm_reserve", GLASS),
            "MOVE_DIAL": build_dial, "MOVE_BUTTON": build_button, P["bolt"]["name"]: build_bolt, "PART_BUMPON": build_bumpon}


def commands(P: dict, concept: str, mode: str, only=None) -> list[dict]:
    feats = json.loads(Path(P["features_json"]).read_text(encoding="utf-8"))
    show, lift = None, {}
    if mode == "explode":
        lift = P["explode"]
    elif mode.startswith("step"):
        s = P["steps"][int(mode[4:]) - 1]
        show, lift = s["show"], s["lift"]
    elif mode != "build":
        raise ValueError(f"모르는 모드: {mode}")
    B = Builder()
    for name, make in builders(P).items():
        if (show is None or name in show) and (only is None or name in only):
            make(B, P, feats)
            if lift.get(name):
                B.do("component.activate", component="root")
                B.do("occurrence.move", occurrence=name, translate=[0, 0, lift[name]])  # 빌드마다 새 문서라 한 번만 움직인다
    B.do("component.activate", component="root")
    return B.out
