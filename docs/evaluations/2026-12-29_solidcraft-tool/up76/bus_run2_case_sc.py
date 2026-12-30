"""C2 케이스 (돔 탑캡 + 바닥 트레이, 배터리 리드선 홈 포함) — SolidCraft 형상 스크립트 (mech.detail, task R-20261230-0001.1).
출발: 01-Case/_temp/R-20261216-0031.1/model/case.py (Fusion, 비교 기준 images/case.step을 낸 스크립트).
도구만 Fusion → SolidCraft로 바꿈 (사용자 결정 2026-12-30). 형상·값·순서는 case.py와 같다:
  임시 BRep 합·차·교(U/D/I) → solid.combine(join/cut/intersect), 기울어진 상자(t_obox) → XY 스케치 다각형 돌출,
  Fusion 필렛(모서리 고르기 함수) → solid.fillet(모서리 위 점 하나, 접한 모서리 함께), apply_features → case_lib.feature_commands.
params.json: base(이전 params.json 경로) + 경로 덮어쓰기(features_json·parts_dir·part_step_override).
좌표: 케이스 중심 바닥 원점, +x = 0°, USB 180°, 앞(그릴) 270°, 뒤 90°. 단위 mm.
mode: build | explode | stepN (N번째 조립 순서까지의 컴포넌트만 만들고 lift만큼 띄움)
"""
import json
import math
from pathlib import Path

from scripts.solidcraft import case_lib
from scripts.solidcraft.case_lib import cmd

USB_EDGE_FILLET = 0.3  # case.py와 같음: USB 구멍 바깥 모서리 둥글림 (MECH-S04, 0008.1 L1 대응)

COLORS = {"DARK": ("#2b2b2b", 1), "WHITE": ("#f0f0f0", 1), "GREY": ("#9a9a9a", 1), "GREEN": ("#1f7a3a", 1),
          "METAL": ("#b8bcc2", 1), "YELLOW": ("#f2d33c", 0.6), "GLASS": ("#cfe8ff", 0.3), "ORANGE": ("#e8822a", 1),
          "RED": ("#d03030", 1)}


class Cmds:
    """명령 목록과 도구 몸체 이름 (문서 전체에서 겹치지 않게 번호)."""

    def __init__(self):
        self.out, self.n = [], 0

    def name(self, p="t"):
        self.n += 1
        return f"_{p}{self.n}"

    def add(self, *c):
        self.out.extend(c)

    # ---- 기본 몸체 (모두 operation new, 이름을 돌려줌) ----
    def cyl(self, x, y, z0, z1, r, name=None):
        n = name or self.name("c")
        self.add(cmd("solid.cylinder", radius=r, height=z1 - z0, base=[x, y, z0], axis="Z", operation="new", body_name=n))
        return n

    def cyl_axis(self, p0, axis, length, r):
        n = self.name("c")
        self.add(cmd("solid.cylinder", radius=r, height=length, base=list(p0), axis=axis, operation="new", body_name=n))
        return n

    def cone(self, x, y, z0, r0, z1, r1, name=None):
        n = name or self.name("k")
        self.add(cmd("solid.cone", radius=r0, top_radius=r1, height=z1 - z0, base=[x, y, z0], axis="Z", operation="new",
                     body_name=n))
        return n

    def box(self, x0, y0, z0, x1, y1, z1, name=None):
        n = name or self.name("b")
        self.add(case_lib.box(x0, y0, z0, x1, y1, z1, n))
        return n

    def poly(self, pts, z0, z1):
        n = self.name("p")
        self.add(cmd("sketch.create", plane="XY", offset=repr(float(z0)), name=n + "_sk"),
                 cmd("sketch.line", points=[[float(x), float(y)] for x, y in pts], closed=True),
                 cmd("sketch.finish"),
                 cmd("solid.extrude", distance=z1 - z0, operation="new", body_name=n))
        return n

    def obox(self, cx, cy, ux, uy, L, W, z0, z1):
        """case.py t_obox: 중심 (cx, cy), 길이 L은 (ux, uy) 방향, 폭 W는 그 직각."""
        vx, vy = -uy, ux
        pts = [(cx + su * L / 2 * ux + sv * W / 2 * vx, cy + su * L / 2 * uy + sv * W / 2 * vy)
               for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        return self.poly(pts, z0, z1)

    def radial_box(self, deg, r0, r1, w, z0, z1):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        return self.obox((r0 + r1) / 2 * ca, (r0 + r1) / 2 * sa, ca, sa, r1 - r0, w, z0, z1)

    # ---- 불 연산 (target이 남고 tool은 사라짐) ----
    def U(self, a, *b):
        self.add(case_lib.combine(a, list(b), "join"))
        return a

    def D(self, a, *b):
        self.add(case_lib.combine(a, list(b), "cut"))
        return a

    def I(self, a, *b):
        self.add(case_lib.combine(a, list(b), "intersect"))
        return a

    def ring(self, x, y, z0, z1, ri, ro, name=None):
        return self.D(self.cyl(x, y, z0, z1, ro, name), self.cyl(x, y, z0 - 0.1, z1 + 0.1, ri))

    def sector(self, r0, r1, a0, a1, z0, z1, name=None):
        """case.py t_sector: 환형 부채꼴 (a1 − a0 < 180°)."""
        s = 100.0
        body = self.ring(0, 0, z0, z1, r0, r1, name)
        for a, sign in ((math.radians(a0), 1), (math.radians(a1), -1)):
            nx, ny = -math.sin(a) * sign, math.cos(a) * sign
            self.I(body, self.obox(nx * s / 2, ny * s / 2, math.cos(a), math.sin(a), 2 * s, s, z0 - 1, z1 + 1))
        return body

    def usb_rrect(self, x0, x1, uh):
        """case.py usb_rrect: x축 둥근 사각 기둥 → 도구 몸체 이름 목록 (한 번에 빼면 합집합을 뺀 것과 같다)."""
        w, h, r, zc = uh["w"], uh["h"], uh["r"], uh["zc"]
        tools = [self.box(x0, -w / 2 + r, zc - h / 2, x1, w / 2 - r, zc + h / 2),
                 self.box(x0, -w / 2, zc - h / 2 + r, x1, w / 2, zc + h / 2 - r)]
        for yy in (-w / 2 + r, w / 2 - r):
            for zz in (zc - h / 2 + r, zc + h / 2 - r):
                tools.append(self.cyl_axis((x0, yy, zz), "X", x1 - x0, r))
        return tools

    def fillet(self, body, pt, r):
        self.add(cmd("solid.fillet", edges=[list(pt)], radius=r, body=body))

    def color(self, bodies, key):
        c, o = COLORS[key]
        self.add(cmd("appearance.assign", bodies=list(bodies), color=c, opacity=o))

    def comp(self, name):
        self.add(cmd("component.create", name=name))

    def root(self):
        self.add(cmd("component.activate", component="root"))


def bosses(feats):
    return [f for f in feats if f["kind"] == "boss"]


def build_tray(C, P, feats):
    cs, lp, fz = P["case"], P["lip"], P["floor_z"]
    R, TZ = cs["R"], cs["split_z"]
    bo = P["boss_override"]
    C.comp("CASE_TRAY")
    z0b = P["battery_seat"]["tray_z0"]
    tr = C.cyl(0, 0, z0b, TZ, R, "tray")
    C.fillet(tr, (R, 0, z0b), cs["bottom_fillet"])
    Rin = lp["r_in"]
    C.D(tr, C.cyl(0, 0, fz, TZ + 0.5, Rin))                                   # 안쪽 벽면 R31.65 (MECH-S43)
    C.U(tr, C.ring(0, 0, TZ - 0.5, TZ + lp["h"], lp["r_in"], lp["r_out"]))   # 립 (MECH-S16)
    br = P["boss_rib"]
    for f in bosses(feats):                                                   # 보스-벽 리브 (MECH-S05)
        a = math.atan2(f["y"], f["x"])
        r0, r1 = math.hypot(f["x"], f["y"]), Rin + 0.3
        rc = (r0 + r1) / 2
        C.U(tr, C.obox(rc * math.cos(a), rc * math.sin(a), math.cos(a), math.sin(a), r1 - r0, br["w"], fz - 0.1, br["z1"]))
    m = P["magnets"]
    for x, y in m["xy"]:                                                      # 자석 위치 링 리브
        C.U(tr, C.ring(x, y, fz - 0.1, fz + m["ring_h"], m["r"] + m["gap"], m["r"] + m["gap"] + m["ring_w"]))
    mc = P["mic"]
    dx0, dy0, dx1, dy1 = mc["duct"]
    C.U(tr, C.box(dx0, dy0, fz - 0.1, dx1, dy1, mc["duct_z1"]))              # 마이크 음향 덕트
    use = []                                                                  # interface 형상: 보스(아래 체결안)·pogo 리브
    for f in feats:
        if f["kind"] == "boss":
            g = dict(f)
            g["z_top"], g["hole"] = bo["z_top"], bo["hole"]
            use.append(g)
        elif f["kind"] == "pcb_rib" and f["board"] == "pogo":
            g = dict(f)
            g["z"] = [P["pogo_rib_z0"], f["z"][1]]
            use.append(g)
    C.add(*case_lib.feature_commands(use, fz, tr, wall=R - lp["r_in"]))
    bp = P["bumpon"]
    for f in bosses(feats):                                                   # 범폰 덧살 (벽 안쪽 + 0.3으로 자름)
        C.U(tr, C.I(C.cyl(f["x"], f["y"], fz - 0.1, bp["pad_z1"], bp["pad_r"]), C.cyl(0, 0, fz - 0.1, bp["pad_z1"], Rin + 0.3)))
    for f in bosses(feats):                                                   # 범폰 포켓·볼트 관통·접시 자리 (MECH-S15, S09, S32)
        C.D(tr, C.cyl(f["x"], f["y"], -0.5, bp["pocket_z"], bp["pocket_d"] / 2))
        C.D(tr, C.cyl(f["x"], f["y"], -0.5, fz + 2.0, bo["hole"] / 2))
        hr = bo["hole"] / 2
        z0 = P["bolt"]["head_z"]
        if z0 > bp["pocket_z"]:
            C.D(tr, C.cyl(f["x"], f["y"], bp["pocket_z"] - 0.01, z0, P["bolt"]["passage_d"] / 2))
            C.D(tr, C.cone(f["x"], f["y"], z0, bo["csk_d"] / 2, z0 + (bo["csk_d"] / 2 - hr), hr))
        else:
            C.D(tr, C.cone(f["x"], f["y"], z0 - 0.5, bo["csk_d"] / 2 + 0.5, z0 + (bo["csk_d"] / 2 - hr), hr))
    bs = P["battery_seat"]                                                    # DZ603030 자리
    C.D(tr, C.box(-bs["half"], -bs["half"], bs["z0"], bs["half"], bs["half"], fz + 0.01))
    uh = P["usb_hole"]                                                        # MECH-S44 USB 구멍 + 안쪽 일자 트임
    C.D(tr, *C.usb_rrect(-R - 1.0, -(lp["r_in"] - 1.0), uh))
    C.D(tr, C.box(uh["x_front"], -uh["slot_y"], uh["open_z0"], -(lp["r_in"] - 1.0), uh["slot_y"], TZ + lp["h"] + 0.5))
    ph = P["pogo_holes"]
    for x, y in ph["xy"]:                                                     # 포고핀 바닥 구멍
        C.D(tr, C.cyl(x, y, -0.5, fz + 0.5, ph["d"] / 2))
    px, py = mc["port"]                                                       # 마이크 구멍: 수평(뒤 벽 관통) + 수직
    r = mc["bore_d"] / 2
    C.D(tr, C.cyl_axis((px, py, mc["z"]), "Y", R + 1.5 - py, r))
    C.D(tr, C.cyl(px, py, mc["z"] - 0.5, mc["duct_z1"] + 0.3, r))
    fs = P["fpc_slot"]                                                        # FFC 통로 (270°)
    C.D(tr, C.I(C.box(-fs["x"], -R - 1.0, fs["z0"], fs["x"], fs["y_in"], TZ + lp["h"] + 0.5),
                C.cyl(0, 0, fs["z0"] - 0.1, TZ + lp["h"] + 0.6, fs["r_out"])))
    ws = P.get("wire_slot")                                                   # 배터리 리드선 세로 홈 (MECH-S43)
    if ws:
        ztop = TZ + lp["h"] + 0.5
        C.D(tr, C.I(C.radial_box(ws["deg"], Rin - 2.0, R + 1.0, ws["w"], ws["z0"], ztop),
                    C.cyl(0, 0, ws["z0"] - 0.1, ztop + 0.1, ws["r_out"])))
    # USB 구멍 바깥 모서리 둥글림: 구멍 윗변(y 0, z = zc + h/2)이 바깥 R34 원통과 만나는 점 → 접한 고리 전체
    C.fillet(tr, (-R, 0, uh["zc"] + uh["h"] / 2), USB_EDGE_FILLET)
    C.color([tr], "DARK")
    C.root()


def build_cap(C, P, feats):
    cs, lp = P["case"], P["lip"]
    R, W, TZ, H = cs["R"], cs["cap_wall"], cs["split_z"], cs["H"]
    C.comp("CASE_TOPCAP")
    cap = C.cyl(0, 0, TZ, H, R, "topcap")
    C.fillet(cap, (R, 0, H), cs["dome_fillet"])
    core = C.cyl(0, 0, TZ - 1, H - W, R - W)
    C.fillet(core, (R - W, 0, H - W), cs["dome_fillet"] - W)
    C.D(cap, core)
    C.D(cap, C.cyl(0, 0, TZ - 1, TZ + lp["h"] + lp["gap_z"], lp["r_out"] + lp["gap_r"]))   # 립 홈 (MECH-S16/S07)
    C.D(cap, C.cyl(0, 0, 20.0, H + 1, P["cap_opening_r"]))                                  # 다이얼·도광 링 개구부
    gf = P["cap_gap_fill"]                                                                  # C자 링 끊긴 구간 위 막음
    ha = math.degrees(math.asin(gf["x"] / gf["r"][1]))
    C.U(cap, C.sector(gf["r"][0], gf["r"][1], -90 - ha, -90 + ha, gf["z"][0], gf["z"][1]))
    cb = P["cap_boss"]
    for f in bosses(feats):                                                                 # 탑캡 보스 (돔 밖은 아래에서 잘라냄)
        C.U(cap, C.cyl(f["x"], f["y"], cb["z0"], H + 1, cb["od"] / 2))
    outer = C.cyl(0, 0, TZ - 1, H + 5, R + 5)
    dome_b = C.cyl(0, 0, TZ - 1, H, R)
    C.fillet(dome_b, (R, 0, H), cs["dome_fillet"])
    C.D(outer, dome_b)
    C.D(cap, outer)
    for f in bosses(feats):
        C.D(cap, C.cyl(f["x"], f["y"], cb["z0"] - 0.5, cb["pilot_z1"], cb["pilot"] / 2))
    uh = P["usb_hole"]                                                                      # MECH-S44 USB 상하 고정 탭
    tx0, tx1 = uh["tab_x"]
    tz0 = uh["usb_top"] + uh["tab_gap_z"]
    ztop = TZ + lp["h"] + lp["gap_z"] + 0.3
    C.U(cap, C.box(tx0, -uh["tab_y"], tz0, tx1, uh["tab_y"], ztop))
    g = P["grille"]                                                                         # 스피커 그릴
    for rr in g["rows"]:
        for k in range(g["n"]):
            deg = g["deg0"] + (g["deg1"] - g["deg0"]) * k / (g["n"] - 1)
            a = math.radians(deg)
            hx, hy = rr * math.cos(a), rr * math.sin(a)
            if any(math.hypot(hx - f["x"], hy - f["y"]) < cb["od"] / 2 + g["hole_d"] / 2 + g["boss_clear"] for f in bosses(feats)):
                continue
            C.D(cap, C.cyl(hx, hy, g["z0"], H + 1, g["hole_d"] / 2))
    sf = P["spk_fence"]                                                                     # 스피커 울타리
    z0, z1 = sf["z"]
    for x0, y0, x1, y1 in [sf["outer"]] + sf["tabs"]:
        C.U(cap, C.box(x0, y0, z0, x1, y1, z1))
    C.color([cap], "WHITE")
    C.root()


def build_parts(C, P, feats, show):
    def want(n):
        return show is None or n in show

    if want("PART_LEDRING"):
        lr = P["ledring"]
        C.comp("PART_LEDRING")
        ring = C.U(C.ring(0, 0, lr["z0"], lr["z1"], lr["r_in"], lr["r_out"], "light_guide"),
                   C.ring(0, 0, lr["flange_z"][0], lr["flange_z"][1], lr["r_in"], lr["flange_r"]))
        gx0, gy0, gx1, gy1 = lr["gap_box"]
        C.D(ring, C.box(gx0, gy0, lr["z0"] - 1, gx1, gy1, lr["z1"] + 1))
        C.color([ring], "YELLOW")
        C.root()
    if want("PART_SPEAKER"):
        C.comp("PART_SPEAKER")
        C.color([C.box(*P["speaker"]["box"], name=P["speaker"]["name"])], "DARK")
        C.root()
    m = P["magnets"]
    if want("PART_MAGNET"):
        C.comp("PART_MAGNET")
        C.color([C.cyl(x, y, P["floor_z"], P["floor_z"] + m["t"], m["r"], "magnet_%d" % (i + 1))
                 for i, (x, y) in enumerate(m["xy"])], "METAL")
        C.root()
    if want("PART_BATTERY"):
        C.comp("PART_BATTERY")
        C.color([C.box(*P["battery"]["box"], name=P["battery"]["name"])], "ORANGE")
        C.root()
    ws, wr = P.get("wire_slot"), P.get("wire")
    if ws and wr and want("PART_WIRE"):                                       # 확인용 전선 2가닥
        C.comp("PART_WIRE")
        a = math.radians(ws["deg"])
        ca, sa = math.cos(a), math.sin(a)
        names = []
        for i, t in enumerate((-wr["t"], wr["t"])):
            x, y = wr["r"] * ca - t * sa, wr["r"] * sa + t * ca
            names.append(C.cyl(x, y, wr["z"][0], wr["z"][1], wr["d"] / 2, "wire_%d" % (i + 1)))
        C.color(names, "RED")
        C.root()
    if P.get("j4_plug") and want("PART_J4_PLUG"):
        C.comp("PART_J4_PLUG")
        C.color([C.box(*P["j4_plug"]["box"], name=P["j4_plug"]["name"])], "WHITE")
        C.root()
    for comp, key, body, col in (("PART_ANT_RESERVE", "ant_reserve", "antenna_reserve", "YELLOW"),
                                 ("PART_CABLE_RESERVE", "cable_reserve", "cable_80mm_reserve", "GLASS")):
        if want(comp):                                                        # 예약 공간 (실물 아님, 침범 검사용)
            a = P[key]
            C.comp(comp)
            C.color([C.sector(a["r"][0], a["r"][1], a["deg"][0], a["deg"][1], a["z"][0], a["z"][1], body)], col)
            C.root()
    if want("MOVE_DIAL"):                                                     # 다이얼 (EC21A 로터에 키 리브 + 스냅 후크)
        d, sn = P["dial"], P["dial_snap"]
        C.comp("MOVE_DIAL")
        kb = C.U(C.cyl(0, 0, d["z0"], d["z1"], d["r"], "dial_knob"), C.cyl(0, 0, d["hub_z0"], d["z0"] + 0.1, d["hub_r"]))
        C.D(kb, C.cyl(0, 0, d["hub_z0"] - 0.1, d["seat_z"], d["bore_r"]))
        C.D(kb, C.cyl(0, 0, d["seat_z"] - 0.1, d["z1"] + 0.1, d["hole_r"]))
        for deg in sn["key_deg"]:
            C.U(kb, C.radial_box(deg, sn["key_r"][0], sn["key_r"][1], sn["key_w"], *sn["key_z"]))
        for deg in sn["arm_deg"]:
            C.D(kb, C.radial_box(deg, sn["slot_r"][0], sn["slot_r"][1], sn["slot_w"], *sn["slot_z"]))
            r0, r1 = sn["arm_r"]
            C.U(kb, C.radial_box(deg, r0, r1, sn["arm_w"], *sn["arm_z"]))
            lr0, (lz0, lz1) = sn["lip_r"], sn["lip_z"]
            lip = C.D(C.radial_box(deg, lr0, r0 + 0.05, sn["arm_w"], lz0, lz1),
                      C.cone(0, 0, lz0 - 0.001, r0 + 0.001, lz1 + 0.001, lr0 - 0.001))
            C.U(kb, lip)
        C.fillet(kb, (d["r"], 0, d["z1"]), d["fillet"])
        C.color([kb], "METAL")
        C.root()
    if want("MOVE_BUTTON"):                                                   # 누름 버튼 (SW1)
        bt = P["button"]
        C.comp("MOVE_BUTTON")
        bb = C.U(C.cyl(0, 0, bt["cap_z"][0], bt["cap_z"][1], bt["cap_r"], "press_button"),
                 C.cyl(0, 0, bt["stem_z0"], bt["cap_z"][0] + 0.1, bt["stem_r"]))
        C.U(bb, C.cyl(0, 0, bt["flange_z"][0], bt["flange_z"][1], bt["flange_r"]))
        C.color([bb], "GREY")
        C.root()
    bo = P["bolt"]
    if want(bo["name"]):                                                      # 볼트 M2×12 ISO 10642
        C.comp(bo["name"])
        hh = (bo["head_d"] - bo["hole_d"]) / 2
        names = []
        for i, f in enumerate(bosses(feats)):
            x, y, z0 = f["x"], f["y"], bo["head_z"]
            head = C.cone(x, y, z0, bo["head_d"] / 2 - 0.01, z0 + hh, bo["hole_d"] / 2 - 0.01,
                          bo["name"].split("_")[1] + "_%d" % (i + 1))
            names.append(C.U(head, C.cyl(x, y, z0 + hh - 0.01, z0 + bo["len"], bo["shank_d"] / 2 - 0.01)))
        C.color(names, "METAL")
        C.root()
    bp = P["bumpon"]
    if want("PART_BUMPON"):
        C.comp("PART_BUMPON")
        C.color([C.cyl(f["x"], f["y"], bp["pocket_z"] - bp["t"], bp["pocket_z"], bp["d"] / 2, "bumpon_%d" % (i + 1))
                 for i, f in enumerate(bosses(feats))], "GREY")
        C.root()


def part_matrix(x, y, z, rot, side):
    """case.py part_matrix와 같은 변환 (아랫면은 x·z축 반전), 행 우선 3×4."""
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    s = -1 if side == "bottom" else 1
    return [[s * ca, -sa, 0, x], [s * sa, ca, 0, y], [0, 0, s, z]]


def place(C, P, ref, mpn, mtx):
    path = P.get("part_step_override", {}).get(mpn) or str(Path(P["parts_dir"]) / (mpn + ".step"))
    C.add(cmd("file.insert_step", path=path, name=f"{ref}_{mpn}", matrix=mtx), *case_lib.drop_land(path))


def build_pcbs(C, P, show):
    if show is None or "PCB_MAIN" in show:
        bm = P["boards"]["main"]
        C.comp("PCB_MAIN")
        z1 = bm["top"]
        z0 = z1 - bm["t"]
        brd = C.cyl(0, 0, z0, z1, bm["r"], "pcb_main_1.6T")
        ox, oy = bm["origin"]
        for hx, hy in bm["holes"]:
            C.D(brd, C.cyl(ox + hx, oy + hy, z0 - 0.1, z1 + 0.1, bm["hole_d"] / 2))
        px, py = P["mic"]["port"]
        C.D(brd, C.cyl(px, py, z0 - 0.1, z1 + 0.1, 0.4))
        C.color([brd], "GREEN")
        for ref, mpn, x, y, rot, side in bm["parts"]:
            place(C, P, ref, mpn, part_matrix(ox + x, oy + y, z1 if side == "top" else z0, rot, side))
        C.root()
    if show is None or "PCB_POGO" in show:
        bp = P["boards"]["pogo"]
        C.comp("PCB_POGO")
        z1 = bp["top"]
        z0 = z1 - bp["t"]
        ox, oy = bp["origin"]
        bx0, by0, bx1, by1 = bp["box"]
        C.color([C.box(ox + bx0, oy + by0, z0, ox + bx1, oy + by1, z1, "pcb_pogo_1.6T")], "GREEN")
        for ref, mpn, x, y, rot, side in bp["parts"]:
            place(C, P, ref, mpn, part_matrix(ox + x, oy + y, z1 if side == "top" else z0, rot, side))
        C.root()


def load(P):
    base = json.loads(Path(P["base"]).read_text(encoding="utf-8")) if P.get("base") else {}
    base.update({k: v for k, v in P.items() if k not in ("_note", "base")})
    return base


def commands(P: dict, concept: str, mode: str) -> list[dict]:
    P = load(P)
    feats = json.loads(Path(P["features_json"]).read_text(encoding="utf-8"))
    show, lift = None, {}
    if mode == "explode":
        lift = P["explode"]
    elif mode.startswith("step"):
        s = P["steps"][int(mode[4:]) - 1]
        show, lift = set(s["show"]), s["lift"]
    elif mode != "build":
        raise ValueError(f"모르는 mode: {mode}")
    C = Cmds()
    build_tray(C, P, feats)                                  # 첫 컴포넌트(고정) = CASE_TRAY, 모든 단계에 보임
    if show is None or "CASE_TOPCAP" in show:
        build_cap(C, P, feats)
    build_pcbs(C, P, show)
    build_parts(C, P, feats, show)
    for name, dz in lift.items():
        if show is None or name in show:
            C.add(cmd("occurrence.move", occurrence=name, translate=[0, 0, dz]))
    return C.out
