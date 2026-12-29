"""pcb_place.py 시험. KiCad 10 파이썬(pcbnew)이 없으면 건너뛴다.
    python -m unittest scripts.test_pcb_place
"""
import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("pcb_place.py")
KICAD_PY = Path(r"C:\Program Files\KiCad\10.0\bin\python.exe")

NETLIST = """<export><components>
<comp ref="R1"><value>10k</value><footprint>Resistor_SMD:R_0603_1608Metric</footprint>
 <sheetpath names="/" tstamps="/"/><tstamps>11111111-1111-1111-1111-111111111111</tstamps></comp>
<comp ref="C1"><value>1uF</value><footprint>Capacitor_SMD:C_0603_1608Metric</footprint>
 <sheetpath names="/" tstamps="/"/><tstamps>22222222-2222-2222-2222-222222222222</tstamps></comp>
</components><nets>
<net code="1" name="N1"><node ref="R1" pin="1"/><node ref="C1" pin="1"/></net>
<net code="2" name="GND"><node ref="C1" pin="2"/></net>
</nets></export>"""

# X1은 회로도에 없는 번호: 품번(10k)이 하나뿐이라 R1로 이어져야 한다
INTERFACE = """version: 1
boards:
- id: main
  outline:
    - {line: [[0,0],[20,0]]}
    - {line: [[20,0],[20,10]]}
    - {arc: {center: [10,10], r: 10, start_deg: 0, end_deg: 180}}
    - {line: [[0,10],[0,0]]}
  mounting_holes: [{x: 3, y: 3, dia: 5.4, screw: M2}]
  fixed_parts:
    - {ref: X1, mpn: 10k, x: 10.0, y: 5.0, side: top, rot: 90}
"""

DUMP = """import json, sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); out = {}
for f in b.GetFootprints():
    bs = [p.GetBoundingBox() for p in f.Pads()]
    xs = [v for x in bs for v in (x.GetLeft(), x.GetRight())]; ys = [v for x in bs for v in (x.GetTop(), x.GetBottom())]
    out[f.GetReference()] = {"c": [pcbnew.ToMM((min(xs) + max(xs)) // 2), pcbnew.ToMM((min(ys) + max(ys)) // 2)],
        "rot": f.GetOrientationDegrees(), "locked": f.IsLocked(), "nets": [p.GetNetname() for p in f.Pads()]}
out["_edge"] = sum(1 for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts)
print(json.dumps(out))"""


class GuideCheckTest(unittest.TestCase):
    """PL-GUIDE·plan_gaps 순수 함수 시험 (보드 파일 없이)"""
    @classmethod
    def setUpClass(cls):
        try:
            import pcbnew  # noqa: F401  (없으면 pcb_place가 import 때 다시 실행·종료한다)
        except ImportError:
            raise unittest.SkipTest("pcbnew 없음")
        import yaml
        from scripts import pcb_place
        cls.tool = pcb_place
        cls.lim = yaml.safe_load(pcb_place.LIMITS.read_text(encoding="utf-8"))

    def check(self, blocks, c1_xy=(1.5, 0.0), c1_top=True, deviations=(), c1_pads=None, u1_pads=None):
        part = lambda xy, top: {"xy": xy, "top": top, "rot": 0, "locked": False, "hole": False, "no_courtyard": False,
                                "value": "", "pads": [("1", *xy, "N1")],
                                "polys": [[(xy[0] + dx, xy[1] + dy) for dx, dy in ((-.3, -.3), (.3, -.3), (.3, .3), (-.3, .3))]]}
        parts = {"U1": part((0.0, 0.0), True), "C1": part(c1_xy, c1_top)}
        parts["C1"]["pads"] = c1_pads or parts["C1"]["pads"]
        parts["U1"]["pads"] = u1_pads or parts["U1"]["pads"]
        outline = [(-10, -10), (10, -10), (10, 10), (-10, 10)]
        out = {}
        for it in self.tool.run_check(outline, parts, blocks, [], self.lim, deviations)[0]:
            out.setdefault(it["id"], []).append(it)
        return out

    def test_pl_guide(self):
        c = {"guideline": "X1/cap_close", "for": "U1", "kind": "near", "part": "C1", "near": "U1.1", "max_mm": 2.0, "side": "same"}
        with_ = lambda **kw: [{"id": "chg", "refs": ["U1", "C1"], "constraints": [{**c, **kw}]}]
        blocks = with_()
        item = self.check(blocks, c1_xy=(3.0, 0.0))["PL-GUIDE"][0]   # U1.1은 (0,0), C1 패드 중심 3.0
        self.assertEqual((item["pass"], item["level"], item["value"], item["limit"]), (False, "L2", 3.0, 2.0))
        self.assertEqual(self.check(blocks).get("PL-GUIDE", []), [])   # 통과는 항목 없음(개수만)
        self.assertEqual(self.check(blocks, c1_top=False)["PL-GUIDE"][0]["value"], "다른 면")
        side = with_(kind="same_side", side=None, max_mm=None)
        self.assertEqual(self.check(side, c1_xy=(5.0, 0.0)).get("PL-GUIDE", []), [])   # 거리는 안 본다
        self.assertEqual(self.check(side, c1_top=False)["PL-GUIDE"][0]["value"], "다른 면")
        self.assertEqual(self.check(with_(part="C9"))["PL-GUIDE"][0]["value"], "부품 없음")
        self.assertEqual(self.check(with_(near="U1.9"))["PL-GUIDE"][0]["value"], "핀 없음")
        for kind in ("near", "same_side"):   # 핀 번호가 없는 제약은 어느 패드든 재서 통과시키지 않는다
            self.assertEqual(self.check(with_(kind=kind, near="U1"))["PL-GUIDE"][0]["value"], "핀 없음")
        self.assertEqual(self.check(with_(kind="manual")).get("PL-GUIDE", []), [])

        t = "X1/cap_close C1→U1.1"
        dev = lambda reason, cid="PCB-LAYOUT-GUIDE": [{"id": cid, "target": t, "reason": reason}]
        ok = lambda d: self.check(blocks, c1_xy=(3.0, 0.0), deviations=d)["PL-GUIDE"][0]["pass"]
        self.assertFalse(ok(dev("기구 고정이라 불가")))
        self.assertFalse(ok(dev("사용자 수락 2026-12-30: 커넥터 고정", "PL-GUIDE")))
        self.assertTrue(ok(dev("사용자 수락 2026-12-30: 커넥터 고정")))

        # 거리 위반만 수락할 수 있다: 같은 target의 구조 실패는 수락 사유가 있어도 실패
        yes = dev("사용자 수락 2026-12-30: 커넥터 고정")
        self.assertFalse(self.check(blocks, c1_top=False, deviations=yes)["PL-GUIDE"][0]["pass"])
        self.assertFalse(self.check(blocks, c1_pads=[("1", 1.5, 0.0, "GND")], deviations=yes)["PL-GUIDE"][0]["pass"])
        for near, part, value in (("U1.9", "C1", "핀 없음"), ("U1.1", "C9", "부품 없음")):
            d = [{**yes[0], "target": f"X1/cap_close {part}→{near}"}]
            item = self.check(with_(near=near, part=part), deviations=d)["PL-GUIDE"][0]
            self.assertEqual((item["value"], item["pass"]), (value, False))

        # max_mm이 없거나 null이면 near_max
        no_max = [{"id": "chg", "constraints": [{k: v for k, v in c.items() if k != "max_mm"}]}]
        for b in (with_(max_mm=None), no_max):
            self.assertEqual(self.check(b, c1_xy=(3.0, 0.0))["PL-GUIDE"][0]["limit"], self.lim["near_max"])

    def test_near_same_net(self):
        """거리는 대상 핀과 같은 넷의 패드끼리만 잰다 (사용자 결정 2026-12-29)"""
        blocks = [{"id": "chg", "refs": ["U1", "C1"], "place_near": [{"part": "C1", "near": "U1.1"}],
                   "constraints": [{"guideline": "X1/cap_close", "for": "U1", "kind": "near", "part": "C1", "near": "U1.1", "max_mm": 2.0}]}]
        far = [("1", 3.2, 0.0, "N1"), ("2", 1.6, 0.0, "GND")]   # GND 패드만 핀 옆
        for pads, value in ((far, 3.2), ([("2", 1.5, 0.0, "GND")], "같은 넷 패드 없음"), ([("1", 1.5, 0.0, "")], "같은 넷 패드 없음")):
            out = self.check(blocks, c1_pads=pads)
            for cid in ("PL-NEAR", "PL-GUIDE"):
                item = out[cid][0]
                self.assertEqual((item["pass"], item["value"], item["limit"]), (False, value, 2.0), cid)
        out = self.check(blocks, c1_pads=[("1", 1.6, 0.0, "N1"), ("2", 3.2, 0.0, "GND")])
        self.assertEqual((out.get("PL-NEAR"), out.get("PL-GUIDE")), (None, None))

    def test_near_without_pin(self):
        """핀 없는 place_near는 GND를 뺀 공유 넷으로, 공유 넷이 GND뿐이면 GND로 잰다"""
        blocks = [{"id": "chg", "refs": ["U1", "C1"], "place_near": [{"part": "C1", "near": "U1"}]}]
        near = lambda u1, c1: self.check(blocks, u1_pads=u1, c1_pads=c1).get("PL-NEAR")
        u1 = [("1", 0.0, 0.0, "VCC"), ("2", 1.0, 0.0, "/GNDA")]
        item = near(u1, [("1", 4.0, 0.0, "VCC"), ("2", 1.5, 0.0, "/GNDA")])[0]
        self.assertEqual((item["pass"], item["value"]), (False, 4.0))
        self.assertIsNone(near(u1, [("1", 1.5, 0.0, "VCC"), ("2", 5.0, 0.0, "/GNDA")]))
        self.assertIsNone(near(u1, [("1", 4.0, 0.0, "OUT"), ("2", 1.5, 0.0, "/GNDA")]))
        self.assertEqual(near(u1, [("1", 1.5, 0.0, "OUT")])[0]["value"], "같은 넷 패드 없음")

    def test_near_unconnected_pin(self):
        """넷이 없는 핀끼리는 빈 이름이 같아도 같은 넷이 아니다"""
        parts = {"U1": {"pads": [("1", 0.0, 0.0, "")]}, "C1": {"pads": [("1", 1.0, 0.0, "")]}}
        self.assertIsNone(self.tool.same_net_d(parts, "C1", parts["U1"]["pads"]))

    def test_load_blocks(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "blocks.yaml"
            f.write_text("blocks: []", encoding="utf-8")
            self.assertEqual(self.tool.load_blocks(f), [])
            for text in ("", "- {id: chg}", "block: [{id: chg}]"):
                f.write_text(text, encoding="utf-8")
                with self.assertRaises(SystemExit) as cm, contextlib.redirect_stderr(io.StringIO()) as err:
                    self.tool.load_blocks(f)
                self.assertEqual(cm.exception.code, 2, text)
                self.assertIn("blocks 목록이 없음", err.getvalue())

    def test_plan_gaps(self):
        blocks = [{"id": "chg", "constraints": [{"guideline": "X1/cap_close", "part": "C1", "near": "U1.1"}]}]
        plan = {"groups": [{"name": "chg", "anchor": "U1", "parts": {"C1": {"dx": 1, "dy": 0}}}]}
        self.assertEqual(self.tool.plan_gaps(plan, blocks), ["X1/cap_close (C1)"])
        plan["groups"][0]["guides"] = ["X1/cap_close"]
        self.assertEqual(self.tool.plan_gaps(plan, blocks), [])
        loose = [{"constraints": [{"guideline": "X1/loop", "for": "U9", "kind": "manual"}]}]   # 낱개: 최상위 guides
        self.assertEqual(self.tool.plan_gaps(plan, loose), ["X1/loop (U9)"])
        self.assertEqual(self.tool.plan_gaps({**plan, "guides": ["X1/loop"]}, loose), [])


@unittest.skipUnless(KICAD_PY.exists(), "KiCad 10 파이썬 없음")
class PcbPlaceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.pcb, self.net, self.iface = d / "t.kicad_pcb", d / "net.xml", d / "interface.yaml"
        self.net.write_text(NETLIST, encoding="utf-8")
        self.iface.write_text(INTERFACE, encoding="utf-8")
        subprocess.run([str(KICAD_PY), "-c", "import sys,pcbnew; pcbnew.SaveBoard(sys.argv[1], pcbnew.BOARD())",
                        str(self.pcb)], check=True, capture_output=True)

    def tearDown(self):
        self.tmp.cleanup()

    def run_tool(self, *args):
        r = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True,
                           encoding="utf-8", timeout=120)
        return r.returncode, json.loads(r.stdout) if r.stdout.strip().startswith("{") else r.stdout + r.stderr

    def dump(self):
        r = subprocess.run([str(KICAD_PY), "-c", DUMP, str(self.pcb)], capture_output=True, text=True, check=True)
        return json.loads(r.stdout)

    def test_load_fixed(self):
        code, out = self.run_tool("load", self.net, self.pcb)
        self.assertEqual((code, out["added"], out["nets"]), (0, ["C1", "R1"], 2), out)

        code, out = self.run_tool("fixed", self.iface, self.pcb)
        self.assertEqual((code, out["placed"], out["ref_map"], out["holes"]), (0, ["X1"], {"X1": "R1"}, 1), out)
        b = self.dump()
        # 패드 바깥 사각형 중심이 interface (10, 5) → KiCad (110, 95)
        self.assertAlmostEqual(b["R1"]["c"][0], 110.0, places=2)
        self.assertAlmostEqual(b["R1"]["c"][1], 95.0, places=2)
        self.assertEqual((b["R1"]["rot"], b["R1"]["locked"], b["H1"]["locked"], b["_edge"]), (90.0, True, True, 4))
        self.assertEqual(b["C1"]["nets"], ["N1", "GND"])

        # 두 번 돌려도 같다: 부품은 자리를 지키고 외곽·홀이 늘지 않는다
        code, out = self.run_tool("load", self.net, self.pcb)
        self.assertEqual((out["kept"], out["added"], out["not_in_netlist"]), (2, [], []), out)
        self.run_tool("fixed", self.iface, self.pcb)
        b2 = self.dump()
        self.assertEqual((b2["R1"], b2["_edge"], len(b2)), (b["R1"], 4, len(b)))

    def test_apply_check(self):
        d = self.pcb.parent
        self.run_tool("load", self.net, self.pcb)
        self.run_tool("fixed", self.iface, self.pcb)
        fixed = self.iface.read_text(encoding="utf-8").replace("ref: X1", "ref: R1")   # check는 번호가 같아야 한다
        self.iface.write_text(fixed, encoding="utf-8")
        chk = lambda *a: self.run_tool("check", self.pcb, "--interface", self.iface, "-o", d / "c.json", *a)

        code, _ = chk()   # C1을 아직 안 놓음
        res = json.loads((d / "c.json").read_text(encoding="utf-8"))
        self.assertEqual((code, res["summary"]["unplaced"]), (1, 1), res["summary"])

        plan = d / "placement.yaml"
        plan.write_text("groups: [{name: g, anchor: C1, x: 10.0, y: 7.0, rot: 0}]", encoding="utf-8")
        self.assertEqual(self.run_tool("apply", plan, self.pcb)[0], 0)
        code, _ = chk()   # R1(세로) 위 2mm: courtyard가 겹친다
        res = json.loads((d / "c.json").read_text(encoding="utf-8"))
        self.assertEqual([i["id"] for i in res["items"] if not i["pass"]], ["PL-OVERLAP"], res["items"])

        plan.write_text("parts: {C1: {x: 10.0, y: 8.0, rot: 0}}", encoding="utf-8")
        self.run_tool("apply", plan, self.pcb)

        guided = d / "guided.yaml"   # 지침 제약을 다루지 않은 계획: 보드를 쓰지 않는다
        guided.write_text("blocks: [{id: b, constraints: [{guideline: X1/cap_close, for: R1, kind: near, "
                          "part: C1, near: R1.1, max_mm: 2.0}]}]", encoding="utf-8")
        before = self.pcb.stat().st_mtime_ns
        code, out = self.run_tool("apply", plan, self.pcb, "--blocks", guided)
        self.assertEqual((code, self.pcb.stat().st_mtime_ns), (3, before), out)
        self.assertIn("X1/cap_close (C1)", out)
        nokey = d / "nokey.yaml"   # blocks 키가 없는 파일: 제약 0개로 보지 않고 멈춘다
        nokey.write_text("- {id: b}", encoding="utf-8")
        self.assertEqual(self.run_tool("apply", plan, self.pcb, "--blocks", nokey)[0], 2)
        self.assertEqual((chk("--blocks", nokey)[0], self.pcb.stat().st_mtime_ns), (2, before))
        plan.write_text("guides: [X1/cap_close]\nparts: {C1: {x: 10.0, y: 8.0, rot: 0}}", encoding="utf-8")
        self.assertEqual(self.run_tool("apply", plan, self.pcb, "--blocks", guided)[0], 0)
        code, _ = chk("--svg", d / "p.svg")
        res = json.loads((d / "c.json").read_text(encoding="utf-8"))
        self.assertEqual((code, res["summary"]["pass"], res["summary"]["counts"]["PL-FIXED"]), (0, True, {"pass": 1, "fail": 0}), res)
        self.assertEqual(res["summary"]["counts"]["PL-GAP"], {"pass": 1, "fail": 0})   # 작은 부품끼리 0.79: 겹치지만 않으면 통과
        self.assertEqual(res["summary"]["ratsnest"]["nets"], 1)
        self.assertIn("C1", (d / "p.svg").read_text(encoding="utf-8"))

        blocks = d / "blocks.yaml"   # C1 패드가 R1 1번 핀에서 2.0mm보다 멀다
        blocks.write_text("blocks: [{id: b, refs: [R1, C1], place_near: [{part: C1, near: R1.1, why: t}]}]", encoding="utf-8")
        code, _ = chk("--blocks", blocks)
        res = json.loads((d / "c.json").read_text(encoding="utf-8"))
        self.assertEqual((code, [i["id"] for i in res["items"] if not i["pass"]]), (1, ["PL-NEAR"]), res["items"])

        # 금지 영역 안의 자유 부품은 L1
        self.iface.write_text(fixed + "  keepouts: [{name: k, polygon: [[8,7],[12,7],[12,9],[8,9]], layers: top}]\n", encoding="utf-8")
        code, _ = chk()
        res = json.loads((d / "c.json").read_text(encoding="utf-8"))
        self.assertEqual((code, [i["target"] for i in res["items"] if not i["pass"]]), (1, ["C1@k"]), res["items"])
        self.iface.write_text(fixed, encoding="utf-8")

        # 사유를 적은 L2 위반은 통과. 기준 부품이 잠겨 있으면 그 자리(10, 5, 90도)를 덩어리 기준으로 쓴다
        plan.write_text("groups: [{name: g, anchor: R1, parts: {C1: {dx: 3.0, dy: 0}}}]\n"
                        "deviations: [{id: PL-NEAR, target: C1→R1.1, reason: 시험}]", encoding="utf-8")
        self.assertEqual(self.run_tool("apply", plan, self.pcb)[0], 0)
        code, _ = chk("--blocks", blocks, "--placement", plan)
        self.assertEqual(code, 0)
        xy = self.dump()["C1"]["c"]
        self.assertAlmostEqual(xy[0], 110.0, places=2)   # 90도 돈 덩어리: dx 3 → 위로 3 (KiCad y 95 − 3)
        self.assertAlmostEqual(xy[1], 92.0, places=2)

        code, out = self.run_tool("pinmap", self.net, "C1", "-o", d / "pinmap.yaml")
        self.assertEqual((code, out["pins"]), (0, 2), out)

        # 핀 재배정: R1(10, 5, 세로)의 두 핀이 후보. C1이 위에 있을 때와 아래에 있을 때 중 한 번만 옮기자고 한다
        cand = d / "pin_candidates.yaml"
        cand.write_text("ref: R1\nnets: [{net: N1, candidates: [1, 2]}]", encoding="utf-8")
        n = []
        for y in (9.0, 1.0):
            plan.write_text("parts: {C1: {x: 10.0, y: %s, rot: 0}}" % y, encoding="utf-8")
            self.run_tool("apply", plan, self.pcb)
            code, out = self.run_tool("pins", self.pcb, "--candidates", cand)
            n.append(len(out["proposals"]))
            self.assertLessEqual(out["sum_after_mm"], out["sum_before_mm"])
        self.assertEqual(sorted(n), [0, 1], n)

        plan.write_text("parts: {R1: {x: 1.0, y: 1.0}}", encoding="utf-8")   # 잠긴 부품은 안 옮긴다
        code, out = self.run_tool("apply", plan, self.pcb)
        self.assertEqual((code, out["locked"]), (1, ["R1"]), out)

    def test_locked_project_blocks(self):
        (self.pcb.parent / "~t.kicad_pcb.lck").write_text("")
        code, out = self.run_tool("load", self.net, self.pcb)
        self.assertEqual(code, 2, out)


if __name__ == "__main__":
    unittest.main()
