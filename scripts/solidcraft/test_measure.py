"""solidcraft/measure.py 시험. 사용: python -m unittest scripts.solidcraft.test_measure -v"""
import contextlib
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parents[2]))  # fusion/test_measure.py의 `measure`와 겹치지 않게 패키지로 import
from scripts import mech_check  # noqa: E402
from scripts.solidcraft import measure  # noqa: E402
sc = measure.sc
cmd = measure.cmd


def box(x=0, z=0, body="B"):
    return cmd("solid.box", length=40, width=30, height=10, corner=[x, 0, z], body_name=body)


def cylinder(radius, body):
    return cmd("solid.cylinder", radius=radius, height=10, base=[0, 0, 0], operation="new", name=body, body_name=body)


class PickTest(unittest.TestCase):
    def fake(self, reason):
        def run(commands, **kw):
            return [{"hits": [[] if r == "bad" else [r] for r in c["params"]["rays"]],
                     **({"warnings": [f"body B: the operation failed: ray: {reason}"]} if "bad" in c["params"]["rays"] else {})}
                    for c in commands]
        return mock.patch.object(sc, "run", side_effect=run)

    def test_ray_on_face_is_skipped(self):
        with self.fake("solidcore failed (status 1001)"):
            self.assertEqual(measure.pick("d.sc", ["a", "b", "bad", "c"]), [["a"], ["b"], [], ["c"]])
            with mock.patch.object(measure, "MAX_RAYS", 2):
                self.assertEqual(measure.pick("d.sc", ["a", "b", "c", "bad", "d"]), [["a"], ["b"], ["c"], [], ["d"]])

    def test_other_failure_raises(self):  # 다른 이유로 몸체를 건너뛴 것은 "벽 없음"으로 넘기지 않는다
        with self.fake("out of memory"), self.assertRaisesRegex(sc.ScError, "out of memory"):
            measure.pick("d.sc", ["a", "bad"])
        with mock.patch.object(sc, "run", side_effect=sc.ScError("시간 초과")), self.assertRaises(sc.ScError):
            measure.pick("d.sc", ["a"])

    def test_edge_grows_to_cap(self):
        mesh = {"positions": [[0, 0, 0], [40, 0, 0], [0, 30, 0]], "triangles": [[0, 1, 2]]}
        self.assertEqual(measure.capped_samples(mesh, [])[1], 2)
        with mock.patch.object(measure, "MAX_SAMPLES", 100):
            pts, edge = measure.capped_samples(mesh, [])
        self.assertLessEqual(len(pts), 100)
        self.assertGreater(edge, 2)
        with mock.patch.object(measure, "MAX_SAMPLES", 0):
            self.assertEqual(len(measure.capped_samples(mesh, [])[0]), 1)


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
            "plate_z5": [box(z=5.5)],
            "shell": [box(), cmd("solid.shell", faces=[], thickness=2, body="B")],
            # 벽 0.8 원통 관: 곡면에서도 두께가 정확해야 한다
            "tube": [cylinder(10, "T"), cylinder(9.2, "H"), cmd("solid.combine", target="T", tools=["H"], operation="cut")],
            # 같은 부품을 두 번 배치한 조립
            "repeat": [cmd("component.create", name="PIN"),
                       cmd("solid.box", length=5, width=5, height=5, corner=[0, 0, 0], body_name="pin"),
                       cmd("component.activate", component="root"),
                       cmd("occurrence.copy", component="PIN", translate=[5.5, 0, 0])],
        }
        # 위·아래 포켓이 x 22..25에서 겹쳐 0.5 mm 벽이 평면 가운데에 남는 블록
        parts["pockets"] = [box(),
                            cmd("solid.box", length=20, width=20, height=5, corner=[5, 5, 5], operation="new", body_name="U"),
                            cmd("solid.box", length=13, width=20, height=4.5, corner=[22, 5, 0], operation="new", body_name="L"),
                            cmd("solid.combine", target="B", tools=["U", "L"], operation="cut")]
        # 실제 PCB STEP 모양: 한 부품 안에서 겹친 몸체 둘 + 겹쳐 놓인 두께 0 랜드 면 둘
        land = [c for _ in range(2) for c in (
            cmd("sketch.create", plane="XY"),
            cmd("sketch.line", points=[[0, 0], [60, 0], [60, 30], [0, 30]], closed=True),
            cmd("sketch.finish"), cmd("surface.patch", profiles=[0]))]
        parts["pcb"] = [cmd("component.create", name="PART_U"), box(), box(x=20, body="B2"), cmd("component.activate", component="root"),
                        cmd("component.create", name="LAND_U"), *land, cmd("component.activate", component="root")]
        parts["land_near"] = [box(z=50), *parts["pcb"][4:]]
        for name, commands in parts.items():
            sc.run(commands, out=[cls.dir / f"{name}.step"])
        # 배치 이름이 참조번호(R1, R2)인 PCB STEP
        text = (cls.dir / "repeat.step").read_text(encoding="utf-8")
        named = text.replace("'PIN:1','PIN:1'", "'R1','R1'").replace("'PIN:2','PIN:2'", "'R2 (alt)','R2 (alt)'")
        assert named != text
        (cls.dir / "refdes.step").write_text(named, encoding="utf-8")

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

    def test_coarse_step_shallow_overlap(self):
        """공차를 0.01로 적은 STEP(Fusion이 내는 값): 깊이 0.005 mm 겹침은 간섭, 0.005 mm 틈은 0.005로 나온다."""
        paths = []
        for name, z in (("base", 0), ("in", 9.995), ("out", 10.005)):
            paths.append(self.dir / f"coarse_{name}.step")
            sc.run([box(z=z)], out=[paths[-1]])
            paths[-1].write_text(re.sub(r"LENGTH_MEASURE\([^)]*\)", "LENGTH_MEASURE(0.01)",
                                        paths[-1].read_text(encoding="utf-8")), encoding="utf-8")
        for path, overlaps, gap in ((paths[1], [6.0], 0), (paths[2], [], 0.005)):  # 40×30×0.005
            res = measure.measure([{"name": "PART_A", "step": str(paths[0])}, {"name": "PCB_B", "step": str(path)}])
            self.assertEqual([o["volume_mm3"] for o in res["overlaps"]], overlaps)
            self.assertEqual([g["d"] for g in res["gaps"]], [gap])
            self.assertEqual(any(i["status"] == "L1" for i in mech_check.evaluate(res)["items"]), bool(overlaps))

    def test_gap_points(self):  # near는 1.0 미만만 낸다 (Fusion의 NEAR_MM) → 틈 0.9
        res = self.run_main(("PART_A", "plate"), ("PART_B", "plate_z109"))
        self.assertEqual(len(res["gaps"]), 1)
        gap = res["gaps"][0]
        self.assertAlmostEqual(gap["d"], 0.9, delta=0.001)
        self.assertAlmostEqual(gap["p1"][2], 10, delta=0.001)
        self.assertAlmostEqual(gap["p2"][2], 10.9, delta=0.001)

    def test_pcb_inner_pairs_and_land_skipped(self):
        res = self.run_main(("PCB_MAIN", "pcb"), ("PART_A", "plate_z109"))
        self.assertEqual(len(res["bodies"]), 5)  # Fusion처럼 목록에는 랜드 면도 남는다
        self.assertEqual(res["overlaps"], [])
        self.assertEqual([round(g["d"], 3) for g in res["gaps"]], [0.9, 0.9])

    def test_land_not_paired(self):  # 몸체(z 50)와는 멀고 랜드 면(z 0)하고만 닿는다
        res = self.run_main(("PCB_MAIN", "land_near"), ("PART_A", "plate"))
        self.assertEqual((res["overlaps"], res["gaps"]), ([], []))

    def test_case_without_body_exit2(self):
        steps, err = self.dir / "empty.json", io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
        steps.write_text(json.dumps([{"name": "CASE_T", "step": str(self.dir / "plate.step")}]), encoding="utf-8")
        with mock.patch.object(measure, "load", return_value=([], {}, set())), contextlib.redirect_stderr(err):
            self.assertEqual(measure.main(str(steps), str(self.dir / "o.json")), 2)
        err.seek(0)
        self.assertIn("CASE_T: 몸체 없음", err.read())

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
        count = res["wall_samples"]["CASE_T"]  # 끝 고리면의 현 조각이 구멍 안에 걸친 표본만 빠진다
        self.assertLess(count["skipped"], count["rays"] * 0.05)

    def test_wall_mid_face(self):
        res = self.run_main(("CASE_T", "pockets"))
        self.assertAlmostEqual(min(w["min_mm"] for w in res["walls"]), 0.5, delta=0.01)
        self.assertEqual(res["wall_samples"]["CASE_T"]["edge_mm"], 2)
        self.assertEqual(res["wall_samples"]["CASE_T"]["mesh_tol"], measure.MESH_TOL)

    def test_all_rays_failed_exit2(self):
        steps = self.dir / "none.json"
        steps.write_text(json.dumps([{"name": "CASE_T", "step": str(self.dir / "shell.step")}]), encoding="utf-8")
        err = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
        with mock.patch.object(measure, "pick", side_effect=lambda d, rays: [[] for _ in rays]), \
                contextlib.redirect_stderr(err):
            self.assertEqual(measure.main(str(steps), str(self.dir / "o.json")), 2)
        err.seek(0)
        self.assertIn("CASE_T", err.read())

    def test_repeated_part(self):
        res = self.run_main(("CASE_R", "repeat"), ("PART_A", "plate_z50"))
        self.assertEqual([b["comp"] for b in res["bodies"]], ["CASE_R", "CASE_R", "PART_A"])
        self.assertEqual(res["gaps"], [])  # 같은 컴포넌트 안의 쌍은 뺀다
        self.assertEqual(res["wall_samples"]["CASE_R"]["skipped"], 0)
        self.assertEqual([w["min_mm"] for w in res["walls"]], [5.0, 5.0])

    def test_refdes_placements(self):  # 배치된 몸체 이름이 "pin (…/R2 (alt))"여도 배치마다 짝과 벽이 나온다
        res = self.run_main(("CASE_R", "refdes"), ("PART_A", "plate_z109"), ("PART_B", "plate_z5"))
        self.assertEqual([b["comp"] for b in res["bodies"]], ["CASE_R", "CASE_R", "PART_A", "PART_B"])
        self.assertEqual([({g["a"], g["b"]}, g["d"]) for g in res["gaps"] if "CASE_R" in (g["a"], g["b"])],
                         [({"CASE_R", "PART_B"}, 0.5)] * 2)
        self.assertEqual([w["min_mm"] for w in res["walls"]], [5.0, 5.0])
        self.assertEqual(res["wall_samples"]["CASE_R"]["skipped"], 0)

    def test_sample_on_edge_is_no_wall(self):
        """45도 쐐기의 뾰족한 모서리 위 표본은 두께가 없다(거짓 얇은 벽). 면 안의 표본은 잰다."""
        step = self.dir / "wedge.step"
        sc.run([cmd("sketch.create", plane="XY"), cmd("sketch.line", points=[[0, 0], [10, 0], [10, 10]], closed=True),
                cmd("sketch.finish"), cmd("solid.extrude", distance=10, operation="new", body_name="W")], out=[step])
        design = self.dir / "wedge.sc"
        [(_, body, path, _)], named, _ = measure.load([{"name": "CASE_W", "step": str(step)}], design)
        down = [0, -1, 0]
        got = measure.thickness(design, [(body, path, [([0, 0, 5], down), ([5, 0, 5], down)])], 0.2, named)
        self.assertIsNone(got[0])
        self.assertAlmostEqual(got[1][0], 5, delta=0.01)

    def test_ray_from_face_fails_alone(self):  # 실제 CLI: 면 위에서 출발한 광선만 몸체를 못 맞힌다
        design = self.dir / "plate.sc"
        sc.run([box()], save=design)
        hits = measure.pick(design, [{"origin": [20, 15, z], "dir": [0, 0, 1]} for z in (0, 0.001)])
        self.assertEqual(hits[0], [])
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
