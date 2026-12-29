"""solidcraft/measure.py 시험. 사용: python -m unittest scripts.solidcraft.test_measure -v"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent))
import measure  # noqa: E402
import mech_check  # noqa: E402
sc = measure.sc
cmd = measure.cmd


def box(x=0, z=0, body="B"):
    return cmd("solid.box", length=40, width=30, height=10, corner=[x, 0, z], body_name=body)


def cylinder(radius, body):
    return cmd("solid.cylinder", radius=radius, height=10, base=[0, 0, 0], operation="new", name=body, body_name=body)


class PickTest(unittest.TestCase):
    def test_failed_ray_is_skipped(self):
        def fake(commands, **kw):
            rays = [r for c in commands for r in c["params"]["rays"]]
            if "bad" in rays:
                step = next(i for i, c in enumerate(commands, 1) if "bad" in c["params"]["rays"])
                raise sc.ScError(f"단계 {step} (view.pick): status 1001")
            return [{"hits": [[r] for r in c["params"]["rays"]]} for c in commands]

        with mock.patch.object(sc, "run", side_effect=fake):
            self.assertEqual(measure.pick("d.sc", ["a", "b", "bad", "c"]), [["a"], ["b"], None, ["c"]])
            with mock.patch.object(measure, "MAX_RAYS", 2):
                self.assertEqual(measure.pick("d.sc", ["a", "b", "c", "bad", "d"]), [["a"], ["b"], ["c"], None, ["d"]])

    def test_other_error_not_split(self):
        with mock.patch.object(sc, "run", side_effect=sc.ScError("시간 초과")) as run:
            with self.assertRaises(sc.ScError):
                measure.pick("d.sc", ["a", "b"])
        self.assertEqual(run.call_count, 1)


@unittest.skipUnless(sc.CLI, "solidcraft-cli 없음")
class MeasureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.tmp.name)
        parts = {
            "plate": [box()],
            "plate_x38": [box(x=38)],
            "plate_z109": [box(z=10.9)],
            "plate_z50": [box(z=50)],
            "shell": [box(), cmd("solid.shell", faces=[], thickness=2, body="B")],
            # 벽 0.8 원통 관: 곡면에서도 두께가 정확해야 한다
            "tube": [cylinder(10, "T"), cylinder(9.2, "H"), cmd("solid.combine", target="T", tools=["H"], operation="cut")],
            # 같은 부품을 두 번 배치한 조립
            "repeat": [cmd("component.create", name="PIN"),
                       cmd("solid.box", length=5, width=5, height=5, corner=[0, 0, 0], body_name="pin"),
                       cmd("component.activate", component="root"),
                       cmd("occurrence.copy", component="PIN", translate=[5.5, 0, 0])],
        }
        for name, commands in parts.items():
            sc.run(commands, out=[cls.dir / f"{name}.step"])

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_main(self, *parts):
        """parts: (컴포넌트 이름, STEP 이름) → 결과 dict"""
        steps, out = self.dir / "steps.json", self.dir / "measure.json"
        steps.write_text(json.dumps([{"name": n, "step": str(self.dir / f"{s}.step")} for n, s in parts]), encoding="utf-8")
        with contextlib.redirect_stdout(io.TextIOWrapper(io.BytesIO())):
            self.assertEqual(measure.main(str(steps), str(out)), 0)
        return json.loads(out.read_text(encoding="utf-8"))

    def test_overlap_and_gap(self):
        res = self.run_main(("CASE_A", "plate"), ("PCB_B", "plate_x38"))
        self.assertEqual(len(res["overlaps"]), 1)
        self.assertEqual({res["overlaps"][0]["a"], res["overlaps"][0]["b"]}, {"CASE_A", "PCB_B"})
        self.assertAlmostEqual(res["overlaps"][0]["volume_mm3"], 600, delta=6)
        self.assertEqual([g["d"] for g in res["gaps"]], [0])

    def test_gap_points(self):  # near는 1.0 미만만 낸다 (Fusion의 NEAR_MM) → 틈 0.9
        res = self.run_main(("PART_A", "plate"), ("PART_B", "plate_z109"))
        self.assertEqual(len(res["gaps"]), 1)
        gap = res["gaps"][0]
        self.assertAlmostEqual(gap["d"], 0.9, delta=0.001)
        self.assertAlmostEqual(gap["p1"][2], 10, delta=0.001)
        self.assertAlmostEqual(gap["p2"][2], 10.9, delta=0.001)

    def test_far_pair_omitted(self):
        self.assertEqual(self.run_main(("PART_A", "plate"), ("PART_B", "plate_z50"))["gaps"], [])

    def test_wall_shell(self):
        res = self.run_main(("CASE_T", "shell"))
        self.assertAlmostEqual(min(w["min_mm"] for w in res["walls"]), 2.0, delta=0.01)
        self.assertGreater(res["wall_samples"]["CASE_T"]["rays"], 0)
        self.assertEqual(res["wall_samples"]["CASE_T"]["skipped"], 0)

    def test_wall_curved(self):
        res = self.run_main(("CASE_T", "tube"))
        self.assertAlmostEqual(min(w["min_mm"] for w in res["walls"]), 0.8, delta=0.01)
        self.assertEqual(res["wall_samples"]["CASE_T"]["skipped"], 0)

    def test_repeated_part(self):
        res = self.run_main(("CASE_R", "repeat"), ("PART_A", "plate_z50"))
        self.assertEqual([b["comp"] for b in res["bodies"]], ["CASE_R", "CASE_R", "PART_A"])
        self.assertEqual(res["gaps"], [])  # 같은 컴포넌트 안의 쌍은 뺀다
        self.assertEqual(res["wall_samples"]["CASE_R"], {"rays": 24, "skipped": 0})
        self.assertEqual([w["min_mm"] for w in res["walls"]], [5.0, 5.0])

    def test_ray_from_face_fails_alone(self):  # 실제 CLI: 면 위에서 출발한 광선만 None
        design = self.dir / "plate.sc"
        sc.run([box()], save=design)
        hits = measure.pick(design, [{"origin": [20, 15, z], "dir": [0, 0, 1]} for z in (0, 0.001)])
        self.assertIsNone(hits[0])
        self.assertAlmostEqual(hits[1][0]["depth"], 9.999, delta=0.001)

    def test_wall_only_case(self):
        self.assertEqual(self.run_main(("PART_X", "shell"))["walls"], [])

    def test_std_parts(self):
        self.assertEqual(self.run_main(("BOLT_M2", "plate"))["std_parts"], ["BOLT_M2"])

    def test_feeds_mech_check(self):
        res = self.run_main(("CASE_A", "plate"), ("PCB_B", "plate_x38"))
        rules = {(i["rule"], i["status"]) for i in mech_check.evaluate(res)["items"]}
        self.assertIn(("L1-interference", "L1"), rules)

    def test_missing_step_exit2(self):
        steps = self.dir / "missing.json"
        steps.write_text(json.dumps([{"name": "CASE_A", "step": str(self.dir / "nope.step")}]), encoding="utf-8")
        err = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
        with contextlib.redirect_stderr(err):
            self.assertEqual(measure.main(str(steps), str(self.dir / "o.json")), 2)
        err.seek(0)
        self.assertIn("nope.step", err.read())

    def test_open_flag_exit2(self):
        with contextlib.redirect_stderr(io.TextIOWrapper(io.BytesIO())):
            self.assertEqual(measure.main("--open", str(self.dir / "o.json")), 2)


if __name__ == "__main__":
    unittest.main()
