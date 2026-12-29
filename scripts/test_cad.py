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


if __name__ == "__main__":
    unittest.main()
