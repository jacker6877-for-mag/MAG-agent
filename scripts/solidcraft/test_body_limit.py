"""STEP 몸체 100,000개 한도: 버려진 몸체가 있으면 실행기가 코드 2 (경고를 흉내 낸 시험)와 랜드 면 삭제(실제 CLI)."""
import contextlib
import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parents[2]))
from scripts import cad  # noqa: E402
from scripts.solidcraft import build, case_lib, measure, sc, section  # noqa: E402

LOST = "more than 100000 bodies: the rest are left out"
COARSE = "solid '본체1 (2)': the file states a tolerance of 0.01 mm, but the part has edges as short as 4.408e-3 mm: read at 1.102e-3 mm"
# 형상을 잃지 않는 정리 경고 (앞 넷은 0.48.1 바이너리의 문구, 뒤 셋은 0.76.0이 실제 케이스에서 낸 문구)
TIDY = ["solid 'B': 3 slits of no area left out of the faces they lie in",
        "solid 'B': 4 wire edges and free vertices of its shells left out",
        "solid 'B': walls no wider than 0.001 mm left out (an outline running out and back along itself)",
        "solid 'B': 2 faces narrower than 0.001 mm left out, their two sides made one edge",
        "solid 'dial_knob': 2 faces not imported: its coincident boundary edges were collapsed within tolerance (faces #93216, #94550)",
        "solid 'dial_knob': face #7 not imported: its coincident boundary edges were collapsed within tolerance",
        "solid 'dial_knob': 2 faces between two edges that lie within 0.00008 mm of each other left out, the two edges made one"]
# 면·몸체·컴포넌트를 버리는 문구
DROPS = ["more than 5000 component instances: the rest are left out",
         "assembly nested too deeply or recursive: some components were left out",
         "the prim tree is too large or too deep: the rest was left out",
         "solid 'Body1': left out: face #98: missing entity #999999",
         "solid 'Body1': 2 faces not imported: excluded while recovering the remaining faces (faces #98, #138)",
         "solid 'Body1': face #98 not imported: could not resolve listed face: missing entity #98",
         "solid 'Body1': not imported: missing entity #999999",
         "solid 'A': imported as surfaces: the outer shell is not closed",
         "solid 'A': imported as an open body (the shell is not closed)"]


def fake_cli(warnings, body_count=1):
    def run(cmd, **kw):
        steps = json.loads(Path(cmd[2]).read_text(encoding="utf-8"))
        res = [{"warnings": warnings} if s["command"] == "file.insert_step" else
               {"bodies": [], "body_count": body_count, "components": []} for s in steps]
        Path(cmd[cmd.index("--json-out") + 1]).write_text(json.dumps(res), encoding="utf-8")
        for i, a in enumerate(cmd):
            if a in ("--out", "--save"):
                Path(cmd[i + 1]).write_text("x", encoding="utf-8")
        # --in으로 연 STEP의 경고는 stderr에 나온다
        opened = cmd[cmd.index("--in") + 1] if "--in" in cmd else ""
        err = "".join(f"{opened}: warning: {w}\n" for w in warnings) if opened.endswith(".step") else ""
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr=err)
    return run


class LimitTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.step = self.dir / "big.step"
        self.step.write_text("#1=MANIFOLD_SOLID_BREP('a',#2);\n#3=SHELL_BASED_SURFACE_MODEL('b',(#4));\n",
                             encoding="utf-8")

    def call(self, fake, fn, *args):
        out, err = (io.TextIOWrapper(io.BytesIO(), encoding="utf-8") for _ in range(2))  # 실행기가 reconfigure를 부른다
        with mock.patch.object(sc.subprocess, "run", side_effect=fake), contextlib.redirect_stderr(err), \
                contextlib.redirect_stdout(out):
            with mock.patch.object(sc, "CLI", "c"), mock.patch.object(measure.sc, "CLI", "c"), \
                    mock.patch.object(cad.sc, "CLI", "c"):
                code = fn(*args)
        err.flush()
        return code, err.buffer.getvalue().decode("utf-8")

    def assert_lost(self, got):
        code, err = got
        self.assertEqual(code, 2, err)
        for part in ("big.step", "2개", "left out", "LAND_"):
            self.assertIn(part, err)

    def test_section(self):
        self.assert_lost(self.call(fake_cli([LOST, COARSE]), section.main, [str(self.step), str(self.dir / "s.svg")]))

    def test_compare(self):
        self.assert_lost(self.call(fake_cli([LOST]), cad.main, ["compare", str(self.step), str(self.step)]))

    def test_measure(self):
        steps = self.dir / "steps.json"
        steps.write_text(json.dumps([{"name": "A", "step": str(self.step)}]), encoding="utf-8")
        self.assert_lost(self.call(fake_cli([LOST]), measure.main, str(steps), str(self.dir / "m.json")))

    def test_insert_in_script_removes_truncated_output(self):
        out = self.dir / "o.step"
        with mock.patch.object(sc, "CLI", "c"), mock.patch.object(sc.subprocess, "run", side_effect=fake_cli([LOST])):
            with self.assertRaisesRegex(sc.ScError, "big.step"):
                sc.run([case_lib.cmd("file.insert_step", path=str(self.step))], out=[out])
        self.assertFalse(out.exists())

    def test_other_warnings_go_to_stderr(self):
        err = io.StringIO()
        with mock.patch.object(sc, "CLI", "c"), contextlib.redirect_stderr(err), \
                mock.patch.object(sc.subprocess, "run", side_effect=fake_cli([COARSE, COARSE.replace("(2)", "(4)")])):
            sc.run([case_lib.cmd("file.insert_step", path=str(self.step))])
        self.assertIn(COARSE, err.getvalue())
        self.assertIn("2건", err.getvalue())
        self.assertNotIn("(4)", err.getvalue())

    def test_tidy_warnings_continue(self):
        steps = self.dir / "steps.json"
        steps.write_text(json.dumps([{"name": "A", "step": str(self.step)}]), encoding="utf-8")
        code, err = self.call(fake_cli(TIDY), cad.main, ["compare", str(self.step), str(self.step)])
        self.assertNotIn("다 읽지 못함", err)
        self.assertIn("slits of no area", err)

    def test_other_drops_show_warning_only(self):
        for drop in DROPS:
            with self.subTest(drop), mock.patch.object(sc, "CLI", "c"), \
                    mock.patch.object(sc.subprocess, "run", side_effect=fake_cli([drop])):
                with self.assertRaises(sc.ScError) as cm:
                    sc.run([case_lib.cmd("file.insert_step", path=str(self.step))])
                self.assertIn(drop, str(cm.exception))
                self.assertNotIn("LAND_", str(cm.exception))
                self.assertNotIn("한도", str(cm.exception))

    def test_build_over_limit(self):
        script = self.dir / "c.py"
        script.write_text("def commands(P, concept, mode):\n    return []\n", encoding="utf-8")
        (self.dir / "p.json").write_text("{}", encoding="utf-8")
        code, err = self.call(fake_cli([], body_count=100001), build.main, str(script), str(self.dir / "p.json"), "A",
                              "build", str(self.dir / "c.png"))
        self.assertEqual(code, 2, err)
        for part in ("100001", "LAND_", "남겨 둠"):
            self.assertIn(part, err)

    @unittest.skipUnless(sc.CLI, "solidcraft-cli 없음")
    def test_lost_face_real_cli(self):
        """면 하나의 정의가 없는 STEP(한글 경로): --in으로 열어도, 스크립트로 넣어도 실패한다."""
        (self.dir / "부품").mkdir()
        good, bad, out = self.dir / "good.step", self.dir / "부품" / "bad.step", self.dir / "o.step"
        sc.run([case_lib.box(0, 0, 0, 1, 1, 1, "B")], out=[good])
        bad.write_text(re.sub(r"(=ADVANCED_FACE\('',\([^)]*\),)#\d+", r"\1#999999", good.read_text(encoding="utf-8"),
                              count=1), encoding="utf-8")
        names = [case_lib.cmd("inspect.measure", names_only=True)]
        sc.run(names, inp=good)
        with self.assertRaisesRegex(sc.ScError, "다 읽지 못함"):
            sc.run(names, inp=bad, out=[out])
        self.assertFalse(out.exists())
        with self.assertRaisesRegex(sc.ScError, "다 읽지 못함"):
            sc.run([case_lib.cmd("file.insert_step", path=str(bad))])

    def test_broken_tolerance_is_left_alone(self):
        for text, want in (("1.E", "1.E"), ("0.01", "2.E-5"), ("1.E-7", "1.E-7")):
            self.step.write_text(f"#1=UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE({text}),#2);", encoding="utf-8")
            self.assertIn(f"({want})", Path(sc._fine(self.step, self.dir)).read_text(encoding="utf-8"))

    @unittest.skipUnless(sc.CLI, "solidcraft-cli 없음")
    def test_open_shell_real_cli(self):
        """껍질 목록에서 면 하나를 뺀 STEP: 솔리드가 면으로 떨어져 간섭·단면에서 사라지므로 실패한다."""
        step = self.dir / "open.step"
        sc.run([case_lib.box(0, 0, 0, 1, 1, 1, "B")], out=[step])
        text, count = re.subn(r"(=CLOSED_SHELL\('[^']*',\()#\d+,", r"\1", step.read_text(encoding="utf-8"), count=1)
        self.assertEqual(count, 1)
        step.write_text(text, encoding="utf-8")
        for commands, inp in (([case_lib.cmd("inspect.measure")], step), ([case_lib.cmd("file.insert_step", path=str(step))], None)):
            with self.assertRaisesRegex(sc.ScError, "open.step: .*imported as surfaces"):
                sc.run(commands, inp=inp)

    @unittest.skipUnless(sc.CLI, "solidcraft-cli 없음")
    def test_drop_land(self):
        part, cmd = self.dir / "part.step", case_lib.cmd
        sc.run([cmd("component.create", name="PART_U"), case_lib.box(0, 0, 0, 2, 2, 1, "U"),
                cmd("component.activate", component="root"), cmd("component.create", name="LAND_U"),
                cmd("sketch.create", plane="XY"), cmd("sketch.line", points=[[0, 0], [5, 0], [5, 5]], closed=True),
                cmd("sketch.finish"), cmd("surface.patch", profiles=[0]), cmd("component.activate", component="root")],
               out=[part])
        insert = cmd("file.insert_step", path=str(part), name="P")
        names = [cmd("inspect.measure", names_only=True)]
        self.assertEqual(len(sc.run([insert, *names])[-1]["bodies"]), 2)
        # 같은 부품을 두 번 넣어도 넣을 때마다 지울 수 있다
        steps = [insert, *case_lib.drop_land(part), insert, *case_lib.drop_land(part)]
        self.assertEqual(len(sc.run([*steps, *names])[-1]["bodies"]), 2)
        # STEP에 \X2\ 로 적히는 비ASCII 이름
        sc.run([cmd("component.create", name="LAND_부품"), case_lib.box(0, 0, 0, 1, 1, 1, "L")], out=[part])
        self.assertEqual(case_lib.drop_land(part), [cmd("component.delete", component="LAND_부품")])
        sc.run([insert, *case_lib.drop_land(part)])


if __name__ == "__main__":
    unittest.main()
