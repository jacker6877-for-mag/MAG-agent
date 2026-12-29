"""solidcraft/section.py 시험. 사용: python -m unittest scripts.solidcraft.test_section -v"""
import contextlib
import io
import json
import math
import re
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


# XZ 스케치 좌표 (y = -z)
TONGUE = [[0, 0], [-2.65, 0], [-2.85, -0.2], [-2.85, -0.5], [-2.65, -0.7], [0, -0.7]]
OCTAGON = [[5 * math.cos(i * math.pi / 4), 5 * math.sin(i * math.pi / 4)] for i in range(8)]


SLOPE = [[0, 0], [20, 0], [20, 10], [12, 10], [7, 5], [0, 5]]
VEE = [[0, 0], [20, 0], [20, 10], [15, 10], [10, 5], [5, 10], [0, 10]]


def prism(points, plane="XZ"):
    return [cmd("sketch.create", plane=plane), cmd("sketch.line", points=points, closed=True), cmd("sketch.finish"),
            cmd("solid.extrude", distance=10, operation="new", body_name="prism")]


class ArcTest(unittest.TestCase):
    def test_arc_is_counterclockwise_from_start(self):
        for start, end, mid in (([1, 0], [0, 1], [0.707, 0.707]), ([0, 1], [1, 0], [-0.707, -0.707])):
            pts = section.arc_from([0, 0], 1.0, start, end)
            for got, want in zip(pts[len(pts) // 2], mid):
                self.assertAlmostEqual(got, want, delta=0.07)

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
            # y=0에 닿기만 하는 원기둥 두 단(한 줄로 이어진 접선)이 붙은 몸체, 모서리만 닿는 마름모 기둥, 점만 닿는 구
            "touch": component("A", box(10, 10, 10, (0, -5, 0)),
                               cmd("solid.cylinder", radius=5, height=5, base=[20, 5, 0], operation="new", body_name="C1"),
                               cmd("solid.cylinder", radius=5, height=5, base=[20, 5, 5], operation="new", body_name="C2"),
                               box(12, 1, 1, (8, 4, 0), "arm"),
                               cmd("solid.combine", target="B", tools=["arm", "C1", "C2"], operation="join"))
                     + component("EDGE", cmd("sketch.create", plane="XY"),
                                 cmd("sketch.line", points=[[40, 0], [45, 5], [40, 10], [35, 5]], closed=True),
                                 cmd("sketch.finish"), cmd("solid.extrude", distance=10, operation="new"))
                     + component("BALL", cmd("solid.sphere", radius=5, center=[60, 5, 5], operation="new")),
            # 윗모서리 필렛 R2 원기둥(가운데를 벗어난 평면에서 필렛은 원이 아닌 곡선이다)
            "dome": component("D", cmd("solid.cylinder", radius=10, height=5, base=[0, 0, 0], operation="new", body_name="cap"),
                              cmd("solid.fillet", edges=[[0, 10, 5]], radius=2, body="cap")),
            # 꼭짓점을 지나는 평면(x=7, x=5)에서 SolidCraft가 네 변 중 둘만 주는 형상. half는 그런 단면 옆에 온전한 단면이 있다
            "slope": component("P", *prism(SLOPE, "XY")),
            "vee": component("P", *prism(VEE, "XY")),
            "half": component("P", *prism(SLOPE, "XY"), box(20, 5, 10, (0, -15, 0), "low"), box(1, 20, 10, (19, -12, 0), "tie"),
                              cmd("solid.combine", target="low", tools=["tie", "prism"], operation="join")),
            # 단면 윤곽이 똑같은 두 몸체(y=5 평면에서 겹쳐 보임)
            "same": component("A", box(10, 10, 10)) + component("C", box(10, 10, 10, body="C")),
            # USB-C 혀 끝처럼 모따기한 얇은 판: 네 꼭짓점이 한 원 위에 있고 y=0 면이 단면과 겹친다
            "tongue": component("T", *prism(TONGUE)),
            "octagon": component("O", *prism(OCTAGON)),
            # 반원을 넘는 호(x>3을 깎은 원기둥)와 오목한 호(모서리를 원기둥으로 파낸 상자)
            "arcs": component("MAJOR", cmd("solid.cylinder", radius=5, height=10, base=[0, 0, 0], axis="Y",
                                           operation="new", body_name="M"),
                              box(5, 20, 20, (3, -5, -10), "K"), cmd("solid.combine", target="M", tools=["K"],
                                                                     operation="cut"))
                    + component("CONCAVE", box(10, 10, 10, (20, 0, 0), "N"),
                                cmd("solid.cylinder", radius=4, height=10, base=[20, 0, 10], axis="Y",
                                    operation="new", body_name="H"),
                                cmd("solid.combine", target="N", tools=["H"], operation="cut")),
            # y=0에 내부 계단 면: y -5..0은 10×10, y 0..5는 4×4인 한 몸체
            "step": component("S", box(10, 5, 10, (0, -5, 0)),
                              cmd("solid.box", length=4, width=5, height=4, corner=[3, 0, 3], operation="join")),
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

    def test_off_centre_fillet_spline(self):
        sec, _ = self.run_main("dome", "--offset", "6")
        lines = sec["D"]["lines"]
        half = math.sqrt(10 ** 2 - 6 ** 2)  # y=6에서 옆면의 x
        self.assertEqual([[round(v, 2) for v in r] for r in self.ranges(sec["D"])], [[-half, half], [0, 5]])
        curves = [line for line in lines if len(line) > 2]
        self.assertEqual((len(lines), len(curves)), (6, 2))  # 윗변(양 끝이 곡선과만 닿는 직선)도 남는다
        for x, z in (p for line in curves for p in line):  # 필렛 토러스 위의 점
            self.assertAlmostEqual(math.hypot(math.hypot(x, 6) - 8, z - 3), 2, delta=0.002)
        ends = [tuple(p) for line in lines for p in (line[0], line[-1])]
        for p in ends:  # 윤곽이 닫혀 있다
            self.assertGreaterEqual(sum(math.dist(p, q) <= 0.002 for q in ends), 2, p)

    def test_spline_chord_error(self):
        """반지름 34 사분원에 가까운 3차 베지어: 점 사이 현의 가운데도 곡선에서 0.002 mm 안."""
        k = 34 * 0.5522847498
        c = {"degree": 3, "knots": [0] * 4 + [1] * 4, "points_at": [[34, 0], [34, k], [k, 34], [0, 34]]}
        pts = section.spline_points(c)
        self.assertEqual((pts[0], pts[-1]), ([34, 0], [0, 34]))
        sag = max(34 - math.hypot((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) for p, q in zip(pts, pts[1:]))
        self.assertLessEqual(sag, 0.002 + 1e-3)

    def test_contact_is_no_section(self):
        sec, _ = self.run_main("touch", "--offset", "0")
        self.assertEqual({k: len(v["lines"]) for k, v in sec.items()}, {"A": 4})
        self.assertEqual(self.ranges(sec["A"]), [[0, 10], [0, 10]])

    def test_drop_contact_keeps_thin_and_open_outlines(self):
        thin = [("line", p) for p in ([[0, 0], [9, 0]], [[9, 0], [9, 0.01]], [[9, 0.01], [0, 0.01]], [[0, 0.01], [0, 0]])]
        curved = [("line", [[0, 5], [9, 5]]), ("spline", [[9, 5], [0, 5]])]  # 곡선과 이은 윤곽
        touch = [("line", [[0, 8], [4, 8]]), ("line", [[4, 8], [9, 8]])]
        got = section.drop_contact(thin + touch + curved)
        self.assertEqual(sorted(got), sorted(thin + curved))

    def test_spline_inflection_at_middle(self):
        """첫 조각(0~1/4)의 가운데가 변곡점인 S자: 가운데 점은 현 위에 있어도 1/4·3/4 점은 0.015 mm 떨어진다."""
        a = 20  # y = a·x(x-1/8)(x-1/4)
        y = [0, a / 96, a / 48 - a / 8, a * 21 / 32]
        pts = section.spline_points({"degree": 3, "knots": [0] * 4 + [1] * 4, "points_at": [[i / 3, y[i]] for i in range(4)]})
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            for s in (0.25, 0.5, 0.75):
                x = x0 + s * (x1 - x0)
                self.assertAlmostEqual(y0 + s * (y1 - y0), a * x * (x - 1 / 8) * (x - 1 / 4), delta=0.002 + 1e-9)

    def test_coarse_step_keeps_thin_rib_and_slot(self):
        """공차를 0.01로 적은 STEP(Fusion이 내는 값)의 폭 0.1 mm 리브와 홈: 선 8개가 다 나온다."""
        for name, tool, operation in (("rib", box(0.1, 10, 5, (10, 5, 3), "R"), "join"),
                                      ("slot", box(0.1, 40, 5, (10, -5, 1), "R"), "cut")):
            step = self.dir / f"{name}.step"
            sc.run(component("P", box(30, 20, 3), tool, cmd("solid.combine", target="B", tools=["R"], operation=operation)),
                   out=[step])
            coarse = re.sub(r"LENGTH_MEASURE\([^)]*\)", "LENGTH_MEASURE(0.01)", step.read_text(encoding="utf-8"))
            step.write_text(coarse, encoding="utf-8")
            sec, _ = self.run_main(name, "--offset", "10")
            self.assertEqual(len(sec["P"]["lines"]), 8, name)
            self.assertEqual({10, 10.1} - {x for line in sec["P"]["lines"] for x, _ in line}, set(), name)
            self.assertEqual(step.read_text(encoding="utf-8"), coarse)  # 원본은 그대로

    def run_changed(self, change):
        """plate 단면에서 sketch.inspect의 곡선 목록을 change로 바꾼다 → (종료 코드, stderr)"""
        real = section.intersect

        def fake(*args):
            got = real(*args)
            for _, sketch in got:
                change(sketch["curves"])
            return got
        err = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
        with mock.patch.object(section, "intersect", fake), contextlib.redirect_stderr(err):
            code = section.main([str(self.dir / "plate.step"), str(self.dir / "bad.svg"), "--offset", "15"])
        err.flush()
        self.assertFalse((self.dir / "bad.json").exists())
        return code, err.buffer.getvalue().decode("utf-8")

    def test_open_outline_exit2(self):
        def shorten(curves):  # 한 변의 끝이 모서리에서 0.1 모자란다
            line = next(c for c in curves if c["type"] == "line" and abs(c["end_at"][0] - c["start_at"][0]) > 1)
            line["end_at"] = [line["end_at"][0] + math.copysign(0.1, line["start_at"][0] - line["end_at"][0]), line["end_at"][1]]
        code, err = self.run_changed(shorten)
        self.assertEqual(code, 2)
        for part in ("닫히지 않음", "PLATE", "끝점 2개"):
            self.assertIn(part, err)

    def test_plane_through_edge_is_not_silent(self):
        """평면이 모서리를 지나 선이 빠지면 빈 단면(코드 0)이 아니라 코드 2. 조금 옮기면 5×10 단면이 나온다."""
        for part, offset in (("slope", "7"), ("vee", "5"), ("half", "7")):
            err = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
            with contextlib.redirect_stderr(err):
                code = section.main([str(self.dir / f"{part}.step"), str(self.dir / "e.svg"), "--axis", "x", "--offset", offset])
            err.flush()
            self.assertEqual(code, 2, part)
            self.assertIn("0.02~0.05", err.buffer.getvalue().decode("utf-8"))
        sec, _ = self.run_main("slope", "--axis", "x", "--offset", "6.98")
        self.assertEqual(self.ranges(sec["P"]), [[0, 5], [0, 10]])

    def test_unsupported_curve_exit2(self):
        spline = {"type": "spline", "control": True, "degree": 1, "knots": [0, 0, 1, 1], "points_at": [[0, 0], [1, 0]]}
        for extra in ({"weights": [1, 2]}, {"periodic": True}, {"type": "ellipse"}):
            code, err = self.run_changed(lambda curves: curves[0].update({**spline, **extra}))
            self.assertEqual(code, 2, extra)
            self.assertIn("그릴 수 없는 단면 곡선", err)

    def test_same_outline_both_kept(self):
        sec, _ = self.run_main("same", "--offset", "5")
        self.assertEqual({k: len(v["lines"]) for k, v in sec.items()}, {"A": 4, "C": 4})

    def test_face_on_plane_keeps_straight_edges(self):
        for part, name, points in (("tongue", "T", TONGUE), ("octagon", "O", OCTAGON)):
            sec, _ = self.run_main(part, "--offset", "0")
            lines = sec[name]["lines"]
            self.assertEqual([len(line) for line in lines], [2] * len(points), part)  # 호·원이 되면 점이 많다
            got = {tuple(p) for line in lines for p in line}
            self.assertEqual(got, {(round(x, 3) + 0, round(-y, 3) + 0) for x, y in points}, part)

    def test_step_face_keeps_both_outlines(self):
        sec, _ = self.run_main("step", "--offset", "0")
        got = sorted(sorted(map(tuple, line)) for line in sec["S"]["lines"])
        want = [sorted([corners[i], corners[(i + 1) % 4]])
                for corners in ([(a, a), (b, a), (b, b), (a, b)] for a, b in ((0, 10), (3, 7))) for i in range(4)]
        self.assertEqual(got, sorted(want))

    def test_same_line_is_kept_once(self):
        a, b = [[0, 0], [10, 0]], [[10, 0.004], [0, 0]]
        arc, other = [[0, 0], [5, 5], [10, 0]], [[0, 0], [5, -5], [10, 0]]
        self.assertEqual(section.unique([a, b, arc, other, arc]), [a, arc, other])

    def test_major_and_concave_arcs(self):
        sec, _ = self.run_main("arcs", "--offset", "5")
        major = self.ranges(sec["MAJOR"])
        self.assertAlmostEqual(major[0][0], -5, delta=0.01)
        self.assertAlmostEqual(major[0][1], 3, delta=0.01)
        self.assertEqual(self.ranges(sec["CONCAVE"]), [[20, 30], [0, 10]])
        arc = max(sec["CONCAVE"]["lines"], key=len)
        for x, z in arc:  # 반대쪽 호라면 상자 밖으로 나간다
            self.assertAlmostEqual(math.hypot(x - 20, z - 10), 4, delta=0.01)
            self.assertTrue(20 - 1e-3 <= x <= 24.001 and 5.999 <= z <= 10.001, (x, z))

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
