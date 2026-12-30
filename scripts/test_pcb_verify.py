"""pcb_verify.py rules·drc 시험. KiCad 10이 없으면 건너뛴다.
    python -m unittest scripts.test_pcb_verify
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("pcb_verify.py")
KICAD_PY = Path(r"C:\Program Files\KiCad\10.0\bin\python.exe")

# 20 x 20 보드에 선 두 개: 폭 0.05(최소 0.09보다 좁다), 폭 0.2인데 외곽에서 0.1(최소 0.2보다 가깝다)
MAKE = """import sys, pcbnew
b = pcbnew.BOARD(); mm = pcbnew.FromMM
for (x0, y0), (x1, y1) in (((0, 0), (20, 0)), ((20, 0), (20, 20)), ((20, 20), (0, 20)), ((0, 20), (0, 0))):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts)
    s.SetStart(pcbnew.VECTOR2I(mm(x0), mm(y0))); s.SetEnd(pcbnew.VECTOR2I(mm(x1), mm(y1))); b.Add(s)
for w, y in ((0.05, 10), (0.2, 0.25)):
    t = pcbnew.PCB_TRACK(b); t.SetLayer(pcbnew.F_Cu); t.SetWidth(mm(w))
    t.SetStart(pcbnew.VECTOR2I(mm(5), mm(y))); t.SetEnd(pcbnew.VECTOR2I(mm(15), mm(y))); b.Add(t)
f = pcbnew.FOOTPRINT(b); f.SetReference("U1"); f.SetValue("PARTX"); f.SetPosition(pcbnew.VECTOR2I(mm(10), mm(15)))
for name, x in (("1", -1.0), ("2", 1.0)):
    p = pcbnew.PAD(f); p.SetNumber(name); p.SetAttribute(pcbnew.PAD_ATTRIB_SMD); p.SetShape(pcbnew.F_Cu, pcbnew.PAD_SHAPE_RECT)
    p.SetSize(pcbnew.F_Cu, pcbnew.VECTOR2I(mm(0.6), mm(1.0))); p.SetLayerSet(pcbnew.PAD.SMDMask()); f.Add(p)
    p.SetFPRelativePosition(pcbnew.VECTOR2I(mm(x), 0))
f.SetOrientationDegrees(90)   # 패드를 단 뒤에 돌려야 패드도 같이 돈다
b.Add(f)
pcbnew.SaveBoard(sys.argv[1], b)"""


class GuidelineTest(unittest.TestCase):
    """지침 제약(blocks.yaml constraints)마다 판정 항목. KiCad 없이 돈다."""

    def setUp(self):
        sys.path.insert(0, str(SCRIPT.parent))
        import pcb_verify
        self.pv = pcb_verify
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        (self.base / "drc.json").write_text("{}", encoding="utf-8")
        self.baseline_problems = pcb_verify.verdict_problems(self.good_verdict(), self.base, None)

    def item(self, kind, **kw):
        basis = [{"doc": "d", "page": 1, "file": "drc.json"}] if kind == "critical" else []
        return {"id": kind, "kind": kind, "level": "L2", "target": "t", "expected": "e", "actual": "a",
                "result": "pass", "files": ["drc.json"], "basis": basis, **kw}

    def good_verdict(self):
        items = [self.item(k) for k in self.pv.KINDS]
        return {"req_id": "R", "board": "b", "fab": {}, "hashes": {"before": {"a": "1"}, "after": {"a": "1"}},
                "items": items, "summary": {"pass": len(items), "fail": 0, "unknown": 0}, "verdict": "pass"}

    def with_item(self, v, item):
        items = v["items"] + [item]
        return {**v, "items": items, "summary": {**v["summary"], "pass": len(items)}}

    def problems(self, v, blocks):
        return self.pv.verdict_problems(v, self.base, None, blocks)

    def blocks(self, **kw):
        c = {"guideline": "X1/cap_close", "for": "U1", "kind": "near", "part": "C1", "near": "U1.1", "max_mm": 2.0, **kw}
        return [{"id": "chg", "constraints": [c]}]

    def test_guideline_items(self):
        blocks, v = self.blocks(), self.good_verdict()
        self.assertEqual(self.baseline_problems, [])
        self.assertIn("지침 판정 없음: U1 X1/cap_close C1→U1.1", self.problems(v, blocks))
        item = self.item(kind="critical", guideline="X1/cap_close", target="U1 C1→U1.1 거리", files=[])
        self.assertEqual(self.problems(self.with_item(v, item), blocks), self.baseline_problems)   # near만이면 캡처 불필요
        bad = self.with_item(v, {**item, "waived": "배치 공간 부족"})
        self.assertTrue(any("사용자 수락" in p for p in self.problems(bad, blocks)))
        ok = self.with_item(v, {**item, "waived": "사용자 수락: 배치 공간 부족"})
        self.assertEqual(self.problems(ok, blocks), [])
        self.assertEqual(self.pv.verdict_problems(v, self.base, None), self.baseline_problems)   # blocks 없으면 지금과 같음
        skip = [{"id": "chg", "constraints_skip": [{"guideline": "X1/cap_close", "for": "U1", "why": "해당 없음"}]}]
        self.assertEqual(self.problems(v, skip), [])

    def test_guideline_target_whole_token(self):
        v = self.with_item(self.good_verdict(), self.item(kind="place", guideline="X1/cap_close", target="U10 C1→U10.1"))
        self.assertIn("지침 판정 없음: U1 X1/cap_close C1→U1.1", self.problems(v, self.blocks()))
        loose = self.blocks(kind="plane", part=None, near=None)   # part·near가 없는 제약은 for로 찾는다
        self.assertIn("지침 판정 없음: U1 X1/cap_close", self.problems(v, loose))
        self.assertEqual(self.problems(self.with_item(self.good_verdict(), self.item(kind="place", guideline="X1/cap_close", target="U1 접지 면")), loose), [])

    def test_guideline_items_per_pair(self):
        """역할–핀 짝마다 판정이 있어야 한다: 한 짝의 항목으로 나머지 짝이 통과하지 않는다"""
        blocks = [{"id": "chg", "constraints": [self.blocks(part=p, near=n)[0]["constraints"][0]
                                                for p, n in (("C1", "U1.1"), ("C1", "U1.2"), ("C2", "U1.1"), ("C1", "U1.10"))]}]
        it = lambda pair: self.item(kind="place", guideline="X1/cap_close", target=f"U1 {pair}")
        v = self.with_item(self.good_verdict(), it("C1→U1.10"))
        self.assertEqual(self.problems(v, blocks), [f"지침 판정 없음: U1 X1/cap_close {p}" for p in ("C1→U1.1", "C1→U1.2", "C2→U1.1")])
        for pair in ("C1→U1.1", "C1→U1.2", "C2→U1.1"):
            v = self.with_item(v, it(pair))
        self.assertEqual(self.problems(v, blocks), [])

    def test_guideline_capture(self):
        msg = "지침 판정에 캡처 없음: U1 X1/cap_close C1→U1.1"
        bare = self.item(kind="critical", guideline="X1/cap_close", target="U1 C1→U1.1", files=[])
        for blocks in (self.blocks(why="RTN까지 가장 짧게"), self.blocks(kind="manual")):
            self.assertIn(msg, self.problems(self.with_item(self.good_verdict(), bare), blocks))
            both = self.with_item(self.with_item(self.good_verdict(), bare), {**bare, "files": ["drc.json"]})
            self.assertEqual(self.problems(both, blocks), [])
        self.assertEqual(self.problems(self.with_item(self.good_verdict(), bare), self.blocks(kind="same_side")), [])

    def test_guideline_figure_layout(self):
        """그림 지침(kind: figure)의 pass는 내 답과 Codex 답이 모두 yes이거나 사용자가 수락했을 때만 받는다"""
        blocks = self.blocks(kind="figure", part=None, near=None)
        cmp = "02-PCB/_temp/R/layout/X1_U1.layout_cmp.json"
        (self.base / cmp).parent.mkdir(parents=True)

        def got(codex, mine, path=cmp, **kw):
            (self.base / cmp).write_text(json.dumps({"answers": [{"id": k, "answer": a, "why": "w"} for k, a in codex.items()]}), encoding="utf-8")
            it = self.item(kind="critical", guideline="X1/cap_close", target="U1 배치 예", layout={"cmp": path, "answers": mine}, **kw)
            return self.problems(self.with_item(self.good_verdict(), it), blocks)
        yes = {"cap": "yes", "via": "yes"}
        self.assertEqual(got(yes, yes), [])
        self.assertEqual(got(yes, {"cap": True, "via": True}), [])   # YAML의 따옴표 없는 yes
        for codex, mine in ((yes, {"cap": "yes", "via": "no"}), ({"cap": "yes", "via": "no"}, yes), (yes, {"cap": "yes", "via": "unclear"}),
                            ({"cap": "yes", "via": "unclear"}, {"cap": "yes", "via": "unclear"}), ({"cap": "yes", "via": "no"}, {"cap": "yes", "via": False}),
                            (yes, {"cap": "yes"}), ({"cap": "yes"}, yes)):
            self.assertEqual(got(codex, mine), ["지침 그림 비교가 pass를 받치지 않음: U1 X1/cap_close — 답이 다르거나 yes가 아님: via"], (codex, mine))
        self.assertEqual(got(yes, {"cap": "yes", "via": "no"}, waived="사용자 수락: 배치 공간"), [])   # 다른 제약과 같은 수락 경로
        self.assertTrue(any("그림 비교" in p for p in got(yes, {"cap": "yes", "via": "no"}, waived="배치 공간 부족")))   # 그 밖의 사유로는 닫지 않는다
        self.assertTrue(got({}, {}))
        self.assertTrue(got(yes, None))
        for path in (None, "02-PCB/_temp/R/layout/X1_U2.layout_cmp.json", "02-PCB/_temp/R-old/layout/X1_U1.layout_cmp.json",
                     "02-PCB/_temp/R/layout/X1_U1_cap_close.layout_cmp.json"):   # 없음, 다른 부품, 이전 요청, 파일 없음
            self.assertTrue(got(yes, yes, path), path)
        (self.base / "02-PCB/_temp/R/layout/X1_U1_cap_close.layout_cmp.json").write_text((self.base / cmp).read_text(encoding="utf-8"), encoding="utf-8")
        own = "02-PCB/_temp/R/layout/X1_U1_cap_close.layout_cmp.json"
        self.assertEqual(got(yes, yes, own), [])
        # 한 부품에 그림 지침이 둘이면 지침 id가 붙은 결과만 받는다 (다른 부품의 그림 지침은 세지 않는다)
        blocks += self.blocks(kind="figure", part=None, near=None, guideline="X1/evm_fig", **{"for": "U2"})
        self.assertEqual(got(yes, yes), ["지침 판정 없음: U2 X1/evm_fig"])
        blocks += self.blocks(kind="figure", part=None, near=None, guideline="X1/evm_fig")
        self.assertTrue(any(p.startswith("지침 그림 비교가 pass를 받치지 않음: U1 X1/cap_close") for p in got(yes, yes)))
        self.assertEqual(got(yes, yes, own), ["지침 판정 없음: U2 X1/evm_fig", "지침 판정 없음: U1 X1/evm_fig"])

    def test_guideline_figure_old_verdict(self):
        """layout 칸이 없는 기존 판정 파일의 pass는 받지 않는다. fail·unknown은 그대로 받는다"""
        blocks = self.blocks(kind="figure", part=None, near=None)
        old = self.item(kind="critical", guideline="X1/cap_close", target="U1 배치 예")
        self.assertEqual(self.problems(self.with_item(self.good_verdict(), old), blocks),
                         ["지침 그림 비교가 pass를 받치지 않음: U1 X1/cap_close — 비교 결과 없음(layout.cmp)"])
        v = self.good_verdict()
        v = {**v, "items": v["items"] + [{**old, "result": "unknown", "need": "사용자 확인"}], "summary": {**v["summary"], "unknown": 1}, "verdict": "fail"}
        self.assertEqual(self.problems(v, blocks), [])

    def test_guideline_cli(self):
        (self.base / "v.yaml").write_text(json.dumps(self.good_verdict()), encoding="utf-8")   # JSON은 YAML이기도 하다
        (self.base / "blocks.yaml").write_text(json.dumps({"blocks": self.blocks()}), encoding="utf-8")
        r = subprocess.run([sys.executable, str(SCRIPT), "check", str(self.base / "v.yaml"), "--base", str(self.base),
                            "--blocks", str(self.base / "blocks.yaml")], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual((r.returncode, json.loads(r.stdout)["problems"]), (1, ["지침 판정 없음: U1 X1/cap_close C1→U1.1"]), r.stderr)
        for text in ("", "- {id: chg}"):   # blocks 키가 없으면 제약 0개로 보지 않고 멈춘다
            (self.base / "blocks.yaml").write_text(text, encoding="utf-8")
            r = subprocess.run([sys.executable, str(SCRIPT), "check", str(self.base / "v.yaml"), "--base", str(self.base),
                                "--blocks", str(self.base / "blocks.yaml")], capture_output=True, text=True, encoding="utf-8", timeout=60)
            self.assertEqual((r.returncode, r.stdout), (2, ""), text)
            self.assertIn("blocks 목록이 없음", r.stderr)


@unittest.skipUnless(KICAD_PY.exists(), "KiCad 10 없음")
class PcbVerifyTest(unittest.TestCase):
    def run_tool(self, *args):
        r = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, encoding="utf-8", timeout=180)
        return r.returncode, json.loads(r.stdout) if r.stdout.strip().startswith("{") else r.stdout + r.stderr

    def test_rules_drc(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "p").mkdir()
            fab = d / "fab.yaml"
            fab.write_text("layers: 2\nouter_copper_oz: 1", encoding="utf-8")
            code, out = self.run_tool("rules", fab, "-o", d / "t.kicad_dru")
            self.assertEqual((code, out["profile"]), (0, "2layer_1oz"), out)
            self.assertIn("(constraint track_width (min 0.1mm))", (d / "t.kicad_dru").read_text(encoding="utf-8"))

            pcb = d / "p" / "t.kicad_pcb"
            subprocess.run([str(KICAD_PY), "-c", MAKE, str(pcb)], check=True, capture_output=True)
            before = pcb.read_bytes()
            code, out = self.run_tool("drc", pcb, "--work", d / "w")
            types = {b["type"]: b["level"] for b in out["by_type"]}
            self.assertEqual(code, 1, out)
            self.assertEqual((types.get("track_width"), types.get("copper_edge_clearance")), ("L1", "L1"), out)
            self.assertEqual(pcb.read_bytes(), before)                     # 원본은 그대로
            self.assertFalse((d / "p" / "t.kicad_dru").exists())           # 규칙 파일은 복사본에만

            # 풋프린트 대조: 90도 돌려 놓은 부품도 풋프린트 좌표로 비교한다. 패드 폭이 다르면 실패
            dims = d / "PARTX.dims.yaml"
            pads = "pads: [{name: '1', x: -1.0, y: 0, w: %s, h: 1.0}, {name: '2', x: 1.0, y: 0, w: 0.6, h: 1.0}]"
            dims.write_text(pads % 0.6, encoding="utf-8")
            code, out = self.run_tool("footprint", pcb, "--parts", d)
            self.assertEqual((code, out["items"][0]["same"]), (0, 2), out)
            dims.write_text(pads % 0.4, encoding="utf-8")
            code, out = self.run_tool("footprint", pcb, "--parts", d)
            self.assertEqual(code, 1)   # 랜드 패턴 중심으로 맞춰 비교하므로 x도 같이 어긋난다
            self.assertIn({"pad": "1", "key": "w", "board": 0.6, "dims": 0.4}, out["items"][0]["mismatch"], out)

            # Codex 대조 입력: 보드 패드(풋프린트 좌표)와 랜드 패턴 쪽이 dims 형식으로 나온다. 데이터시트가 없으면 쓰지 않는다
            (d / "ds.pdf").write_bytes(b"%PDF")
            code, out = self.run_tool("fpreq", pcb, "U1", "--base", d, "--datasheet", "ds.pdf", "--pages", "7", "-o", d / "fp")
            import yaml
            got = yaml.safe_load((d / "fp" / "PARTX.dims.yaml").read_text(encoding="utf-8"))
            self.assertEqual((code, got["datasheet"], [(q["name"], q["x"], q["w"], q["p"]) for q in got["pads"]]),
                             (0, "ds.pdf", [("1", -1.0, 0.6, 7), ("2", 1.0, 0.6, 7)]), out)
            self.assertNotEqual(self.run_tool("fpreq", pcb, "U1", "--base", d, "--datasheet", "no.pdf", "--pages", "7", "-o", d / "fp2")[0], 0)
            self.assertFalse((d / "fp2").exists())

            # 전원 선폭: 1A는 외층 1oz·10도에서 약 0.3mm가 필요하다. 0.2mm 선은 실패, 0.1A면 통과
            code, out = self.run_tool("measure", pcb, "--current", "=1")
            self.assertEqual((code, out["nets"][0]["min_width"], out["nets"][0]["pass"]), (1, 0.05, False), out)
            self.assertAlmostEqual(out["nets"][0]["need_width"], 0.3, delta=0.02)

    def test_verdict_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "k").mkdir()
            (d / "k" / "t.kicad_pcb").write_text("x", encoding="utf-8")
            (d / "drc.json").write_text("{}", encoding="utf-8")
            h = self.run_tool("hash", d / "k")[1]
            item = lambda kind, **kw: {"id": kind, "kind": kind, "level": "L1", "target": "t", "expected": "e", "actual": "a",
                                       "result": "pass", "files": ["drc.json"], **kw}
            kinds = ("drc", "parity", "place", "footprint", "power", "assembly", "silk")
            v = {"req_id": "R", "board": "k/t.kicad_pcb", "fab": {}, "hashes": {"before": h, "after": h},
                 "items": [item(k) for k in kinds] + [item("critical", result="unknown", need="USB 설계 지침", files=[])],
                 "summary": {"pass": 7, "fail": 0, "unknown": 1}, "verdict": "fail"}
            f = d / "v.yaml"
            f.write_text(json.dumps(v, ensure_ascii=False), encoding="utf-8")   # JSON은 YAML이기도 하다
            code, out = self.run_tool("check", f, "--base", d, "--project-dir", d / "k")
            self.assertEqual((code, out["problems"]), (0, []), out)

            v["items"][0]["files"] = []                       # 도구 항목인데 근거 파일 없음
            v["items"][7] = item("critical", files=[])        # 데이터시트 항목인데 쪽 없음
            v["summary"], v["verdict"] = {"pass": 8, "fail": 0, "unknown": 0}, "pass"
            (d / "k" / "t.kicad_pcb").write_text("y", encoding="utf-8")   # 검증 뒤 파일이 바뀜
            f.write_text(json.dumps(v, ensure_ascii=False), encoding="utf-8")
            code, out = self.run_tool("check", f, "--base", d, "--project-dir", d / "k")
            self.assertEqual((code, len(out["problems"])), (1, 3), out)

    def test_pair_paths(self):
        """경로 길이는 패드→패드 최단: 반대쪽 열로 가는 가지(T 접합)는 더하지 않는다. 끊기면 None"""
        sys.path.insert(0, str(SCRIPT.parent))
        import pcb_verify
        box = lambda cx, cy: (cx, cy, lambda x, y: abs(x - cx) <= 0.3 and abs(y - cy) <= 0.3)
        segs = {"DP": [(0, 0, 10, 0), (5, 0, 5, 3)], "DN": [(0, 1, 9, 1)]}          # DP에 3mm 가지
        pads = {"DP": {"J.A": box(0, 0), "J.B": box(5, 3), "U.1": box(10, 0)}, "DN": {"J.A": box(0, 1), "U.2": box(9, 1), "U.9": box(20, 20)}}
        r = pcb_verify.pair_rows([{"name": "A", "max_skew": 0.5, "p": [["DP", "J.A", "U.1"]], "n": [["DN", "J.A", "U.2"]]},
                                  {"name": "B", "max_skew": 1.0, "p": [["DP", "J.B", "U.1"]], "n": [["DN", "J.A", "U.9"]]}], segs, pads)
        self.assertEqual((r[0]["p_mm"], r[0]["n_mm"], r[0]["skew_mm"], r[0]["pass"]), (10, 9, 1, False))
        self.assertEqual(pcb_verify.path_len(segs["DP"], pads["DP"], "J.B", "U.1"), 8)
        self.assertEqual((r[1]["n_mm"], r[1]["pass"]), (None, None))

    def test_spacing(self):
        """종류는 풋프린트 이름에서, 간격은 외접 사각형 사이. 다른 면·표에 없는 종류는 판정하지 않는다"""
        sys.path.insert(0, str(SCRIPT.parent))
        import pcb_verify
        self.assertEqual([pcb_verify.pkg_kind(n) for n in ("C_0603_1608Metric", "Texas_DRV0006A_WSON-6-1EP_2x2mm", "VSSOP-8_3x3mm", "AOS_SOT23_PO-00001", "JST_GH_BM02B")],
                         ["chip_0603", "QFN", "SOP", "SOT", None])
        table = {"chip_0603": {"chip_0603": 0.18, "QFN": 1.0}, "QFN": {"QFN": 1.0}}
        parts = [{"ref": "C1", "fp": "C_0603_1608Metric", "side": "F.Cu", "rects": [(0, 0, 1, 1)]},
                 {"ref": "C2", "fp": "C_0603_1608Metric", "side": "F.Cu", "rects": [(1.1, 0, 2, 1)]},            # 0.1 < 0.18
                 {"ref": "U1", "fp": "VQFN-20-1EP_3x3mm", "side": "F.Cu", "rects": [(0, 2.2, 3, 5)]},            # C1과 1.2 ≥ 1.0
                 {"ref": "C3", "fp": "C_0603_1608Metric", "side": "B.Cu", "rects": [(0, 0, 1, 1)]},              # 다른 면
                 {"ref": "J1", "fp": "JST_GH_BM02B", "side": "F.Cu", "rects": [(0, 1.01, 1, 2)]}]
        r = pcb_verify.spacing_rows(parts, table)
        self.assertEqual([(f["a"], f["b"], f["gap"], f["need"]) for f in r["fail"]], [("C1", "C2", 0.1, 0.18)])
        self.assertEqual(r["closest"]["QFN–chip_0603"]["gap"], 1.2)
        self.assertEqual(r["unclassified"], ["J1 (JST_GH_BM02B)"])

    def test_emc_rows(self):
        sys.path.insert(0, str(SCRIPT.parent))
        import pcb_verify
        rt = {"classes": [{"name": "PowerHi", "width": 0.5, "nets": ["VIN", "GND"]}, {"name": "Clock", "width": 0.15, "nets": ["CLK"]},
                          {"name": "USB", "width": 0.29, "dp_width": 0.29, "dp_gap": 0.2, "nets": ["USB_DP", "USB_DN"]}]}
        segs = {"F.Cu": [("CLK", 0, 0, 10, 0, 0.15), ("VIN", 0, 1, 10, 1, 0.5), ("VIN", 10, 1, 12, 1, 0.2),   # 클록 옆 전원(간격 0.675), 전원 2 mm가 좁다
                         ("USB_DP", 0, 5, 10, 5, 0.29), ("USB_DN", 0, 5.49, 10, 5.49, 0.29), ("SIG", 0, 4.4, 10, 4.4, 0.15)],   # 쌍끼리는 빼고, 옆 신호는 3W 안
                "B.Cu": [("CLK", 0, 0, 10, 0, 0.15), ("GND", 0, 0.5, 10, 0.5, 0.5), ("VIN", 0, 1.2, 10, 1.2, 0.5)]}             # 사이에 GND 배선이 있으면 E11 아님
        r = pcb_verify.emc_rows(segs, [("CLK", 0, 0), ("GND", 3, 4), ("SIG", 9, 9)], rt)
        self.assertEqual(r["E13"], [{"net": "VIN", "narrow_mm": 2.0, "class_width": 0.5}])
        self.assertEqual([(x["net"], x["other"], x["layer"], x["parallel_mm"], x["min_gap"], x["pour_fits"]) for x in r["E11"]],
                         [("CLK", "VIN", "F.Cu", 10.0, 0.68, False)])
        self.assertEqual([(x["net"], x["other"], x["min_gap"]) for x in r["E24"]], [("USB_DP", "SIG", 0.38)])
        self.assertEqual(r["E07"], [{"net": "CLK", "at": [0, 0], "gnd_via": 5.0}])


if __name__ == "__main__":
    unittest.main()
