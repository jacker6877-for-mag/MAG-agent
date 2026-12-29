"""cad.py(기구 도구 선택·넘기기)와 solidcraft/sc.py 시험. 사용: python -m unittest scripts.test_cad -v"""
import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import cad  # noqa: E402
from solidcraft import sc  # noqa: E402


def project(cad_tool):
    """임시 projects/p에 spec을 만들고 그 안의 steps.json 경로를 돌려준다."""
    p = Path(tempfile.mkdtemp()) / "projects" / "p"
    (p / "00-Spec").mkdir(parents=True)
    (p / "00-Spec" / "spec.yaml").write_text(f"mechanical:\n  cad_tool: {cad_tool}\n", encoding="utf-8")
    return str(p / "01-Case" / "_temp" / "T" / "steps.json")


def dispatch(argv, code=0, cli="solidcraft-cli"):
    """subprocess.run을 가짜로 두고 cad.main을 돌린다: (종료 코드, 실행 명령, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with mock.patch.object(cad.subprocess, "run", return_value=subprocess.CompletedProcess([], code)) as run, \
            mock.patch.object(sc, "CLI", cli), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        got = cad.main(argv)
    cmd = run.call_args[0][0] if run.called else None
    return got, cmd, out.getvalue(), err.getvalue()


class CadTest(unittest.TestCase):
    def test_default_fusion(self):
        self.assertEqual(cad.tool_for(["a.step"]), "fusion")
        self.assertEqual(cad.tool_for([]), "fusion")

    def test_reads_project_spec(self):
        self.assertEqual(cad.tool_for([project("solidcraft")]), "solidcraft")

    def test_override_wins(self):
        self.assertEqual(cad.tool_for([project("solidcraft")], override="fusion"), "fusion")

    def test_unknown_value_raises(self):
        for bad in ("Fusion360", "solid craft", "null", '""'):
            with self.subTest(bad), self.assertRaises(ValueError):
                cad.tool_for([project(bad)])
        code, cmd, _, err = dispatch(["measure", project("Fusion360"), "o.json"])
        self.assertEqual(code, 2)
        self.assertIsNone(cmd)
        self.assertIn("'fusion'", err)
        self.assertIn("'solidcraft'", err)

    def test_dispatch_passes_args_and_code(self):
        code, cmd, out, _ = dispatch(["measure", "s.json", "o.json"], code=3)
        self.assertEqual(code, 3)
        self.assertEqual(cmd[0], sys.executable)
        self.assertEqual(Path(cmd[1]), Path(cad.__file__).parent / "fusion" / "measure.py")
        self.assertEqual(cmd[2:], ["s.json", "o.json"])
        self.assertEqual(out.splitlines()[0], "도구: fusion")

    def test_solidcraft_build_script(self):
        code, cmd, out, _ = dispatch(["build", "--tool", "solidcraft", "s.py", "p.json", "--views"])
        self.assertEqual(code, 0)
        self.assertEqual(Path(cmd[1]), Path(cad.__file__).parent / "solidcraft" / "build.py")
        self.assertEqual(cmd[2:], ["s.py", "p.json", "--views"])
        self.assertIn("도구: solidcraft", out)

    def test_solidcraft_without_cli_stops(self):
        code, cmd, _, err = dispatch(["measure", "--tool", "solidcraft", "s.json", "o.json"], cli=None)
        self.assertEqual(code, 2)
        self.assertIsNone(cmd)
        self.assertEqual(err.strip(), "solidcraft-cli 없음")

    def test_bad_command_line(self):
        for argv in ([], ["compare", "a", "b"], ["measure", "--tool"], ["measure", "--tool", "fusion360"]):
            with self.subTest(argv):
                code, cmd, _, err = dispatch(argv)
                self.assertEqual(code, 2)
                self.assertIsNone(cmd)
                self.assertTrue(err.strip())


class ScTest(unittest.TestCase):
    def test_sc_run_error_has_step(self):
        def fake(cmd, **kw):
            Path(cmd[cmd.index("--json-out") + 1]).write_text(
                json.dumps({"results": [], "error": {"step": 2, "command": "x.y", "error": "boom"}}), encoding="utf-8")
            return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="")

        with mock.patch.object(sc, "CLI", "solidcraft-cli"), mock.patch.object(sc.subprocess, "run", side_effect=fake):
            with self.assertRaises(sc.ScError) as cm:
                sc.run([{"command": "x.y", "params": {}}])
        for part in ("2", "x.y", "boom"):
            self.assertIn(part, str(cm.exception))

    def test_sc_run_timeout(self):
        def fake(cmd, **kw):
            raise subprocess.TimeoutExpired(cmd, kw["timeout"])

        with mock.patch.object(sc, "CLI", "solidcraft-cli"), mock.patch.object(sc.subprocess, "run", side_effect=fake):
            with self.assertRaisesRegex(sc.ScError, "시간 초과"):
                sc.run([])

    def test_sc_run_bad_result_or_exec(self):
        def broken(cmd, **kw):
            Path(cmd[cmd.index("--json-out") + 1]).write_text("[{", encoding="utf-8")
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

        for fake in (broken, OSError("실행 불가")):
            with self.subTest(fake), mock.patch.object(sc, "CLI", "solidcraft-cli"), \
                    mock.patch.object(sc.subprocess, "run", side_effect=fake):
                with self.assertRaises(sc.ScError):
                    sc.run([])

    def test_cli_missing(self):
        with mock.patch.object(sc.shutil, "which", return_value=None), mock.patch.object(sc.os.path, "isfile", return_value=False):
            found = sc.find_cli()
        self.assertIsNone(found)
        with mock.patch.object(sc, "CLI", found):
            with self.assertRaisesRegex(sc.ScError, "^solidcraft-cli 없음$"):
                sc.run([])

    @unittest.skipUnless(sc.CLI, "solidcraft-cli 없음")
    def test_real_box(self):
        step = Path(tempfile.mkdtemp()) / "box.step"
        res = sc.run([{"command": "solid.box", "params": {"length": 20, "width": 10, "height": 5}},
                      {"command": "inspect.measure", "params": {}}], out=[str(step)])
        self.assertEqual(len(res), 2)
        box = res[1]["bodies"][0]["bbox"]
        self.assertEqual([round(b - a, 3) for a, b in zip(box["min"], box["max"])], [20, 10, 5])
        self.assertTrue(step.is_file())


def holed(path, x, y):
    """40x30x3 판에 지름 6 구멍 하나."""
    sc.run([{"command": "solid.box", "params": {"length": 40, "width": 30, "height": 3, "corner": [0, 0, 0]}},
            {"command": "solid.cylinder", "params": {"radius": 3, "height": 3, "base": [x, y, 0], "axis": "Z",
                                                     "operation": "cut"}}], out=[str(path)])
    return str(path)


def plates(path, comps, extra=()):
    """comps: [(컴포넌트, 몸체 이름, x)] 10x5x2 판을 만들어 STEP으로 낸다. 컴포넌트가 None이면 루트에 몸체만."""
    cmds = []
    for comp, body, x in comps:
        if comp:
            cmds.append({"command": "component.create", "params": {"name": comp}})
        cmds.append({"command": "solid.box", "params": {"length": 10, "width": 5, "height": 2, "corner": [x, 0, 0],
                                                        "name": body, "body_name": body}})
        if comp:
            cmds.append({"command": "component.activate", "params": {"component": "root"}})
    sc.run([*cmds, *extra], out=[str(path)])
    return str(path)


@unittest.skipUnless(sc.CLI, "solidcraft-cli 없음")
class CompareTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name)
        base = [("A", "a", 0), ("B", "b", 20), ("C", "c", 40)]
        cls.a = plates(d / "a.step", base)
        cls.moved = plates(d / "moved.step", [base[0], ("B", "b", 20.5), base[2]])
        cls.near = plates(d / "near.step", [base[0], ("B", "b", 20.005), base[2]])
        cls.less = plates(d / "less.step", base[:2])
        cls.renamed = plates(d / "renamed.step", [("A", "본체1", 0), ("B", "본체2", 20), ("C", "본체3", 40)])
        cls.one = plates(d / "one.step", [(None, "CASE_TRAY", 0)])
        cls.other = plates(d / "other.step", [(None, "본체1", 0)])
        cls.hole1 = holed(d / "hole1.step", 10, 10)
        cls.hole2 = holed(d / "hole2.step", 30, 20)
        # Fusion 부품 STEP 모양: PART_ 옆에 두께 0 랜드 면(열린 면) LAND_
        face = [{"command": "component.create", "params": {"name": "LAND_X"}},
                {"command": "sketch.create", "params": {"plane": "XY", "name": "S"}},
                {"command": "sketch.line", "params": {"points": [[0, 0], [3, 0], [3, 2], [0, 2]], "closed": True}},
                {"command": "sketch.finish", "params": {}},
                {"command": "surface.patch", "params": {"sketch": "S", "profiles": [0]}},
                {"command": "component.activate", "params": {"component": "root"}}]
        cls.land = plates(d / "land.step", [("PART_X", "p", 0)], face)
        cls.part = plates(d / "part.step", [("PART_X", "p", 0)])
        cls.sheet = plates(d / "sheet.step", [("SHEET", "p", 0)], [{**c, "params": {"name": "PANEL"}} if i == 0 else c
                                                                  for i, c in enumerate(face)])
        cls.rooted1 = plates(d / "rooted1.step", [(None, "r", 60), ("A", "a", 0), ("B", "b", 20)])
        cls.rooted2 = plates(d / "rooted2.step", [(None, "본체9", 60), ("A", "a", 0), ("B", "b", 20)])

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def compare(self, a, b, *extra):
        out = Path(self.tmp.name) / "r.json"
        with contextlib.redirect_stdout(io.StringIO()):
            code = cad.main(["compare", a, b, "--json", str(out), *extra])
        return code, json.loads(out.read_text(encoding="utf-8"))

    def test_same_file(self):
        code, r = self.compare(self.a, self.a)
        self.assertEqual((code, r["same"], r["tol_mm"]), (0, True, 0.01))

    def test_moved_body(self):
        code, r = self.compare(self.a, self.moved)
        self.assertEqual(code, 1)
        self.assertEqual([d["comp"] for d in r["diff"]], ["B"])

    def test_missing_component(self):
        code, r = self.compare(self.a, self.less)
        self.assertEqual((code, r["only_a"], r["only_b"], r["diff"]), (1, ["C"], [], []))

    def test_within_tol(self):
        self.assertEqual(self.compare(self.a, self.near, "--tol", "0.01")[0], 0)

    def test_body_names_ignored(self):
        self.assertEqual(self.compare(self.a, self.renamed)[0], 0)

    def test_single_parts_pair_despite_file_name(self):
        self.assertEqual(self.compare(self.one, self.other)[0], 0)

    def test_moved_hole(self):
        code, r = self.compare(self.hole1, self.hole2)
        self.assertEqual(code, 1)
        d = r["diff"][0]
        self.assertGreater(abs(d["com_a"][0] - d["com_b"][0]), 0.01)

    def test_root_bodies_beside_components(self):
        code, r = self.compare(self.rooted1, self.rooted2)
        self.assertEqual((code, r["only_a"], r["only_b"]), (0, [], []))

    def test_open_face_body(self):
        self.assertEqual(self.compare(self.sheet, self.sheet)[0], 0)

    def test_land_faces_ignored(self):
        self.assertEqual(self.compare(self.land, self.part)[0], 0)
        self.assertEqual(self.compare(self.part, self.land)[0], 0)

    def test_unexpected_error_is_2(self):
        with mock.patch.object(cad, "compare", side_effect=TypeError("뜻밖")), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(cad.main(["compare", self.a, self.a]), 2)

    def test_failure_is_2_and_clears_old_json(self):
        out = Path(self.tmp.name) / "old.json"
        for argv in ([str(Path(self.tmp.name) / "none.step"), self.a], *(
                [self.a, self.a, "--tol", bad] for bad in ("nan", "inf", "0", "-1"))):
            with self.subTest(argv[1:]):
                out.write_text("{}", encoding="utf-8")
                with contextlib.redirect_stderr(io.StringIO()):
                    code = cad.main(["compare", *argv, "--json", str(out)])
                self.assertEqual(code, 2)
                self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
