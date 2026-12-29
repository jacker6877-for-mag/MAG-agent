"""solidcraft/section.py 시험. 사용: python -m unittest scripts.solidcraft.test_section -v"""
import contextlib
import io
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parents[2]))  # fusion/test_section.py의 `section`과 겹치지 않게 패키지로 import
from scripts.solidcraft import section  # noqa: E402
sc = section.sc
cmd = section.cmd


def box(length, width, height, corner=(0, 0, 0), body="B"):
    return cmd("solid.box", length=length, width=width, height=height, corner=list(corner), body_name=body)


def component(name, *commands):
    return [cmd("component.create", name=name), *commands, cmd("component.activate", component="root")]


class ArcTest(unittest.TestCase):
    def test_arc_side_follows_boundary(self):
        arc = ([0, 0], 1.0, [1, 0], [0, 1])  # 중심, 반지름, 시작, 끝
        for on_boundary, mid_y in ((lambda p: p[1] > 0, 0.707), (lambda p: p[1] < 0, -0.707)):
            a, b = section.arc_candidates(*arc)
            got = a if on_boundary(a[len(a) // 2]) else b
            self.assertAlmostEqual(got[len(got) // 2][1], mid_y, delta=0.07)
            self.assertEqual([[round(v, 6) + 0 for v in p] for p in (got[0], got[-1])], [[1, 0], [0, 1]])

    def test_chord_error(self):
        pts = section.arc_points([0, 0], 30.0, 0.0, 2 * math.pi)
        sag = max(30 - math.hypot((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) for p, q in zip(pts, pts[1:]))
        self.assertLessEqual(sag, 0.002)


@unittest.skipUnless(sc.CLI, "solidcraft-cli 없음")
class SectionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.tmp.name)
        parts = {
            "plate": component("PLATE", box(40, 30, 10)),
            # 위쪽 y 방향 두 모서리에 필렛 R3
            "fillet": component("FIL", box(60, 40, 20),
                                cmd("solid.fillet", edges=[[0, 20, 20], [60, 20, 20]], radius=3)),
            "repeat": component("PIN", box(5, 5, 5, body="pin"))
                      + [cmd("occurrence.copy", component="PIN", translate=[5.5, 0, 0])],
            # 평면이 원통에 접하는 곳(경계 상자에는 걸리지만 교선 없음)과 LAND_ 제외
            "mix": component("A", box(10, 10, 10))
                   + component("CYL", cmd("solid.cylinder", radius=5, height=10, base=[30, 10, 0], operation="new",
                                          body_name="Cyl"))
                   + component("LAND_X", box(10, 10, 10, (50, 0, 0), "L")),
            # 단면 윤곽이 똑같은 두 몸체(y=5 평면에서 겹쳐 보임)
            "same": component("A", box(10, 10, 10)) + component("C", box(10, 10, 10, body="C")),
        }
        for name, commands in parts.items():
            sc.run(commands, out=[cls.dir / f"{name}.step"])

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_main(self, part, *args):
        """→ (단면 dict, svg 글자)"""
        out = self.dir / f"{part}.svg"
        with contextlib.redirect_stdout(io.TextIOWrapper(io.BytesIO())), \
                mock.patch.object(section.fusion_section.mech_dxf, "to_png", return_value=None):
            self.assertEqual(section.main([str(self.dir / f"{part}.step"), str(out), *args]), 0)
        return json.loads(out.with_suffix(".json").read_text(encoding="utf-8")), out.read_text(encoding="utf-8")

    def ranges(self, entry):
        pts = [p for line in entry["lines"] for p in line]
        return [[min(p[i] for p in pts), max(p[i] for p in pts)] for i in (0, 1)]

    def test_plate_rectangle(self):
        sec, _ = self.run_main("plate", "--offset", "15")
        self.assertEqual(list(sec), ["PLATE"])
        self.assertEqual(sec["PLATE"]["comp"], "PLATE")
        self.assertEqual(self.ranges(sec["PLATE"]), [[0, 40], [0, 10]])

    def test_axis_x(self):
        sec, _ = self.run_main("plate", "--axis", "x", "--offset", "20")
        self.assertEqual(self.ranges(sec["PLATE"]), [[0, 30], [0, 10]])

    def test_fillet_arc_side(self):
        sec, _ = self.run_main("fillet", "--offset", "20")
        arcs = [line for line in sec["FIL"]["lines"] if len(line) > 2]
        self.assertEqual(len(arcs), 2)
        for line in arcs:
            cx = 3 if line[0][0] < 30 else 57
            for x, z in line:  # 반대쪽 호라면 점이 중심 안쪽(아래·가운데)으로 간다
                self.assertAlmostEqual(math.hypot(x - cx, z - 17), 3, delta=0.01)
                self.assertGreaterEqual(z, 16.99)
                self.assertTrue(x <= 3.01 or x >= 56.99, (x, z))

    def test_repeated_placement(self):
        sec, _ = self.run_main("repeat", "--offset", "2")
        self.assertEqual(list(sec), ["PIN"])
        self.assertEqual(len(sec["PIN"]["lines"]), 8)
        self.assertEqual(self.ranges(sec["PIN"])[0], [0, 10.5])

    def test_tangent_and_land_skipped(self):
        sec, _ = self.run_main("mix", "--offset", "5")  # y=5는 원통(y 5..15)의 접선
        self.assertEqual(list(sec), ["A"])

    def test_same_outline_both_kept(self):
        sec, _ = self.run_main("same", "--offset", "5")
        self.assertEqual({k: len(v["lines"]) for k, v in sec.items()}, {"A": 4, "C": 4})

    def test_plane_misses_body(self):
        sec, svg = self.run_main("plate", "--offset", "100")
        self.assertEqual(sec, {})
        self.assertIn("<svg", svg)

    def test_svg_written(self):
        _, svg = self.run_main("plate", "--offset", "15", "--note", "PLATE=설명", "--mark", "1,2,3,여기")
        for want in ("<svg", "PLATE  설명", "여기"):
            self.assertIn(want, svg)

    def test_missing_step(self):
        with contextlib.redirect_stderr(io.TextIOWrapper(io.BytesIO())):
            self.assertEqual(section.main([str(self.dir / "none.step"), str(self.dir / "none.svg")]), 2)


if __name__ == "__main__":
    unittest.main()
