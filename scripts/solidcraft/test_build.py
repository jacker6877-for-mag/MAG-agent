import contextlib
import io
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts.solidcraft import build, case_lib, measure, sc

HERE = Path(__file__).resolve().parent
BUILD, EXAMPLE = HERE / "build.py", HERE / "example_case.py"

BOSS = {"kind": "boss", "x": 20, "y": 20, "od": 6, "hole": 1.8, "z_top": 10}
OPENING = {"kind": "opening", "face": "+x", "rect": [15, 6, 25, 10], "at": 56.8, "depth": 1.2}
# 바깥 루프는 벽 안쪽면(벽 2)에 닿는다. 떠 있으면 STEP에서 솔리드가 나뉜다
RIB = {"kind": "pcb_rib", "z": [6, 8], "outer": [[2, 2], [58, 2], [58, 38], [2, 38]],
       "inner": [[3, 3], [57, 3], [57, 37], [3, 37]]}
POCKET = {"kind": "pocket", "box": [[30, 15, 1], [40, 25, 3]]}


def volume(step):
    b = sc.run([{"command": "inspect.measure", "params": {}}], inp=step)[0]["bodies"]
    return [x["name"] for x in b], sum(x["volume_mm3"] or 0 for x in b)


@unittest.skipUnless(sc.CLI, "solidcraft-cli 없음")
class BuildTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def build(self, features, name="case", script=EXAMPLE, mode="build", extra=(), params=None):
        feats, p = self.dir / f"{name}.features.json", self.dir / f"{name}.params.json"
        feats.write_text(json.dumps(features), encoding="utf-8")
        p.write_text(json.dumps({"features_json": str(feats), "floor_z": 2, **(params or {})}), encoding="utf-8")
        out = self.dir / f"{name}.png"
        r = subprocess.run([sys.executable, str(BUILD), str(script), str(p), "A", mode, str(out), *extra],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        return r, out

    def built(self, features, name="case", **kw):
        r, out = self.build(features, name, **kw)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return volume(out.with_suffix(".step"))

    def test_example_builds(self):
        names, _ = self.built([POCKET, OPENING, RIB, BOSS], extra=["--history"])
        self.assertEqual(names, ["CASE_TRAY"])
        for ext in (".step", ".sc", ".png"):
            self.assertTrue((self.dir / f"case{ext}").is_file(), ext)

    def test_feature_volumes(self):
        plain = self.built([], "plain")[1]
        # 외형 60×40×20 세로 모서리 R4, 벽 2 (안쪽 R2), 위가 열림
        self.assertAlmostEqual(plain, (2400 - (4 - math.pi) * 16) * 20 - (56 * 36 - (4 - math.pi) * 4) * 18, delta=1)
        self.assertAlmostEqual(self.built([BOSS], "boss")[1] - plain, math.pi * (9 - 0.81) * 8, delta=1)
        # 거치 리브: 4 × 1 상자 두 개(겹침 1×1)가 원(r 3) 밖으로 나온 만큼 늘어난다
        rest = self.built([{**BOSS, "rest_z": 8, "rest_r": 4.0, "rest_w": 1.0}], "rest")[1]
        self.assertTrue(20 < rest - plain - math.pi * (9 - 0.81) * 8 < 4 * 1.2 * 6, rest - plain)
        self.assertAlmostEqual(self.built([RIB], "rib")[1] - plain, (56 * 36 - (4 - math.pi) * 4 - 54 * 34) * 2, delta=1)
        # pocket: 바닥(z<2) 1mm만 깎인다
        self.assertAlmostEqual(plain - self.built([POCKET], "pocket")[1], 10 * 10 * 1, delta=1)

    def test_opening_cuts_wall(self):
        plain = self.built([], "plain")[1]
        self.assertAlmostEqual(plain - self.built([OPENING], "open")[1], 10 * 4 * 2, delta=1)

    def test_opening_boxes(self):
        """면 방향별 컷 상자: fusion/case_lib.apply_features와 같은 좌표."""
        want = {"+x": ([5, 1, 2], [8.2, 3, 4]), "-x": ([1.8, 1, 2], [5, 3, 4]),
                "+y": ([1, 5, 2], [3, 8.2, 4]), "-y": ([1, 1.8, 2], [3, 5, 4]), "top": ([1, 2, 5], [3, 4, 7])}
        for face, (lo, hi) in want.items():
            f = {"kind": "opening", "face": face, "rect": [1, 2, 3, 4], "at": 5, "depth": 1.2}
            p = case_lib.feature_commands([f], 0, "B")[0]["params"]
            got = p["corner"] + [p["corner"][i] + p[k] for i, k in enumerate(("length", "width", "height"))]
            for g, w in zip(got, lo + hi):
                self.assertAlmostEqual(g, w, msg=face)

    def part(self):
        """20x20x2 판 (원점 = 아랫면 모서리) + 두께 0 랜드 면"""
        f, cmd = self.dir / "part.step", case_lib.cmd
        sc.run([cmd("component.create", name="PART_U"), case_lib.box(0, 0, 0, 20, 20, 2, "U"),
                cmd("component.activate", component="root"), cmd("component.create", name="LAND_U"),
                cmd("sketch.create", plane="XY"), cmd("sketch.line", points=[[0, 0], [5, 0], [5, 5]], closed=True),
                cmd("sketch.finish"), cmd("surface.patch", profiles=[0]), cmd("component.activate", component="root")], out=[f])
        return {"part_step": str(f), "part_name": "PCB_B", "part_at": [10, 10, 1]}  # 바닥(0~2)과 1 mm 겹친다

    def test_parts_export_finds_overlap(self):
        r, out = self.build([], params=self.part())
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        parts = {p.stem: p for p in (self.dir / "case_parts").glob("*.step")}
        self.assertEqual(sorted(parts), ["CASE_TRAY", "PCB_B"])
        self.assertEqual(len(volume(out.with_suffix(".step"))[0]), 2)  # 랜드 면은 본보기가 지운다
        self.assertEqual(len(volume(parts["PCB_B"])[0]), 1)  # 랜드 면은 빠진다
        names = [c["name"] for c in sc.run([case_lib.cmd("component.list")], inp=parts["PCB_B"])[0]["components"]]
        self.assertIn("PART_U", names)  # 하위 컴포넌트 이름은 남는다
        res = measure.measure([{"name": n, "step": str(p)} for n, p in parts.items()])
        self.assertEqual(len(res["overlaps"]), 1)
        self.assertAlmostEqual(res["overlaps"][0]["volume_mm3"], 20 * 20 * 1, delta=1)

    def test_parts_export_skips_land(self):
        """랜드 면을 지우지 않는 형상 스크립트여도 _parts에는 랜드가 없다."""
        step = self.part()["part_step"]
        script = self.dir / "keep_land.py"
        script.write_text("def commands(P, concept, mode):\n"
                          f"    return [{{'command': 'file.insert_step', 'params': {{'path': {step!r}, 'name': 'PCB_B'}}}}]\n",
                          encoding="utf-8")
        r, out = self.build([], script=script)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(len(volume(out.with_suffix(".step"))[0]), 2)  # 조립에는 랜드 면이 있다
        self.assertEqual(len(volume(self.dir / "case_parts" / "PCB_B.step")[0]), 1)

    def test_part_modes(self):
        def top(mode):
            r, out = self.build([], mode, mode=mode, params={**self.part(), "steps": [{}, {}]})
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            b = sc.run([{"command": "inspect.measure", "params": {}}], inp=out.with_suffix(".step"))[0]["bodies"]
            return len(b), round(max(x["bbox"]["max"][2] for x in b), 3)

        self.assertEqual([top(m) for m in ("build", "explode", "step1", "step2")], [(2, 20), (2, 43), (1, 20), (2, 20)])
        self.assertFalse((self.dir / "explode_parts").exists())
        self.assertEqual(self.build([], mode="explode")[0].returncode, 1)  # 띄울 부품이 없으면 조립된 그림을 내지 않는다

    def test_tool_failure_exit2(self):
        p = self.dir / "p.json"
        p.write_text("{}", encoding="utf-8")
        with mock.patch.object(sc.subprocess, "run", side_effect=[subprocess.TimeoutExpired("x", 1), OSError("x")]), \
                contextlib.redirect_stderr(io.StringIO()):
            for _ in range(2):
                self.assertEqual(build.main(str(EXAMPLE), str(p), "A", "build", str(self.dir / "t.png")), 2)

    def test_views(self):
        r, out = self.build([], extra=["--views"])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        for v in ("top", "bottom", "front", "back", "left", "right", "iso"):
            self.assertTrue((self.dir / f"case_{v}.png").is_file(), v)

    def test_bottom_step_view(self):
        up = self.build([], "up")[1]
        r, down = self.build([], "down", mode="step1", params={"steps": [{"view": "bottom"}]})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotEqual(up.read_bytes(), down.read_bytes())

    def test_script_error_exit(self):
        bad = self.dir / "bad.py"
        bad.write_text("def commands(P, concept, mode):\n    return [{'command': 'no.such', 'params': {}}]\n", encoding="utf-8")
        r, _ = self.build([], script=bad)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("단계 1 (no.such)", r.stderr)

    def test_bad_script_exit2(self):
        empty = self.dir / "empty.py"
        empty.write_text("x = 1\n", encoding="utf-8")
        self.assertEqual(self.build([], script=empty)[0].returncode, 2)
        self.assertEqual(self.build([], script=self.dir / "없음.py")[0].returncode, 2)


if __name__ == "__main__":
    unittest.main()
