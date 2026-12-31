"""ds_ref.py 시험: python -m unittest scripts.test_ds_ref"""
import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

import yaml

try:
    from scripts import ds_ref
except ImportError:  # cd scripts && python -m unittest test_ds_ref
    import ds_ref

SCRIPT = Path(__file__).with_name("ds_ref.py")
MPN = "X1"


def ext():
    def r(i, **kw):
        d = {"id": i, "table": "electrical", "param": "p", "symbol": "S", "conditions": "c",
             "min": None, "typ": None, "max": None, "unit": "V", "page": 6}
        d.update(kw)
        return d
    return {"mpn": MPN, "datasheet": {"doc": "D", "rev": "C", "file": "d.pdf"},
            "rows": [r("vdo", max=238.0, unit="mV"), r("vout_nom", typ=3.3),
                     r("vin_absmax", table="abs_max", min=-0.3, max=6.0),
                     r("tj_roc", table="recommended", min=-40, max=125, unit="°C"),
                     r("cin_roc", table="recommended", min=1, unit="µF"),
                     r("fen_roc", table="recommended", max=10, unit="kHz")]}


def ref(sha="0" * 64):
    return {
        "mpn": MPN,
        "documents": [{"id": "ds", "kind": "datasheet", "title": "T", "file": "d.pdf", "sha256": sha,
                       "url": "http://x", "retrieved": "2026-12-15"}],
        "searched": "응용 노트 없음",
        "typical": [{"id": "fig", "doc": "ds", "figure": "Figure 1", "page": 1, "conditions_note": "c",
                     "conditions_none": "시험용 — 조건 없음",
                     "parts": [{"name": "CIN", "role": "입력", "value": 1, "unit": "uF", "required": True,
                                "quote": "input capacitor of 1"}],
                     "pins": [{"pin": "EN", "connect": "VIN", "quote": "EN to VIN", "page": 1}]}],
        "guidelines": [{"id": "g1", "class": "rail", "text": "출력 캐패시터", "param": "COUT", "min": 0.47,
                        "unit": "uF", "source": {"doc": "ds", "page": 1,
                                                 "quote": "minimum effective capacitance of 0.47"}}],
    }


def write(d, name, data):
    Path(d, name).write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


def make_pdf(path, text="Minimum effective capacitance of 0.47 uF. input capacitor of 1 uF. EN to VIN"):
    import pymupdf as fitz
    doc = fitz.open()
    page = doc.new_page()
    tw = fitz.TextWriter(page.rect)  # 내장 cjk 글꼴: μ(U+03BC)·−(U+2212)를 그리고 글자 그대로 다시 읽힌다
    tw.append((50, 100), text, font=fitz.Font("cjk"))
    tw.write_text(page)
    doc.save(str(path))
    doc.close()


def calc_doc(**kw):
    c = {"id": "dro", "part": "U3", "mpn": MPN, "class": "rail", "basis": "R4", "what": "여유",
         "names": {"VDO": {"mpn": MPN, "row": "vdo", "col": "max", "scale": 0.001},
                   "VIN_MIN": {"value": 3.6, "source": "회로도", "kind": "circuit"},
                   "VOUT": {"mpn": MPN, "row": "vout_nom", "col": "typ"}},
         "expr": "VIN_MIN - VOUT", "compare": "ge", "limit": "VDO", "value": 0.3, "limit_value": 0.238,
         "verdict": "pass"}
    c.update(kw)
    return {"project": "p", "sheet": "Power", "checks": [c]}


def chk(basis, **kw):
    c = {"id": basis.lower(), "part": "U3", "class": "rail", "basis": basis, "what": "w", "verdict": "pass"}
    c.update(kw)
    return c


def r4(names, expr, value, compare="le", limit="1", limit_value=1, **kw):
    return chk("R4", names=names, expr=expr, compare=compare, limit=limit, value=value,
               limit_value=limit_value, **kw)


VDO = {"mpn": MPN, "row": "vdo", "col": "max", "scale": 0.001}
VOUT_TYP = {"mpn": MPN, "row": "vout_nom", "col": "typ"}


class Base(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)
        self.root = self.tmp / "ds"
        self.d = self.root / MPN
        self.d.mkdir(parents=True)
        write(self.d, "extract.yaml", ext())
        write(self.d, "ref.yaml", ref())

    def lint_ref(self, mut, **kw):
        r = ref()
        mut(r)
        write(self.d, "ref.yaml", r)
        return ds_ref.lint(self.d, **kw)

    def has(self, problems, text):
        self.assertTrue(any(text in p for p in problems), problems)

    def calc(self, doc):
        p = self.tmp / "calc.yaml"
        p.write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")
        return ds_ref.calc(p, self.root)


class LintTest(Base):
    def test_lint_ok_and_required(self):
        self.assertEqual(ds_ref.lint(self.d), [])
        self.has(self.lint_ref(lambda r: r.pop("searched")), "searched")
        self.has(self.lint_ref(lambda r: r["documents"][0].update(kind="app_note")), "datasheet 문서가 없음")
        self.has(self.lint_ref(lambda r: r.update(typical=[])), "typical_none")
        self.assertEqual(self.lint_ref(lambda r: r.update(typical=[], typical_none="없음")), [])
        self.has(self.lint_ref(lambda r: r["guidelines"][0].update({"class": "x"})), "class")
        self.has(self.lint_ref(lambda r: r["guidelines"][0]["source"].update(quote="a" * 81)), "80자")
        self.has(self.lint_ref(lambda r: r["guidelines"].append(copy.deepcopy(r["guidelines"][0]))), "id 중복")
        self.has(self.lint_ref(lambda r: r["guidelines"][0]["source"].update(doc="nope")), "documents에 없음")
        self.has(self.lint_ref(lambda r: r["typical"][0]["parts"][0].update(required="yes")), "required")
        self.has(self.lint_ref(lambda r: r["documents"][0].update(retrieved="12/15")), "retrieved")

    def lint_with(self, extra):
        """첫 지침에 extra를 합쳐 lint하고 그 지침의 문제만."""
        return [p for p in self.lint_ref(lambda r: r["guidelines"][0].update(extra)) if "g1" in p]

    def test_stage_check_fields(self):
        ok = {"stage": ["place"], "check": {"kind": "near", "part_role": ["CIN"], "pin": ["IN"]}}
        self.assertEqual(self.lint_with(ok), [])
        self.assertIn("stage가 목록 밖", " ".join(self.lint_with({"stage": ["layout"]})))
        self.assertIn("stage가 목록이 아님", " ".join(self.lint_with({"stage": "place"})))
        self.assertIn("check.kind가 목록 밖", " ".join(self.lint_with({"stage": ["place"], "check": {"kind": "close"}})))
        self.assertIn("check 없음", " ".join(self.lint_with({"stage": ["place"]})))  # place·route·mech는 check 필수
        self.assertEqual(self.lint_with({"stage": ["sch"]}), [])  # sch만이면 check 없어도 됨
        self.assertIn("why 없음", " ".join(self.lint_with({"stage": ["route"], "check": {"kind": "manual"}})))
        near = lambda **kw: {"stage": ["place"], "check": dict(ok["check"], **kw)}
        self.assertIn("pin 없음", " ".join(self.lint_with(
            {"stage": ["place"], "check": {"kind": "near", "part_role": ["CIN"]}})))
        self.assertIn("part_role 없음", " ".join(self.lint_with(near(part_role="CIN"))))
        self.assertIn("check.max가 유한한 수가 아님", " ".join(self.lint_with(near(max="2mm"))))
        self.assertIn("check가 매핑이 아님", " ".join(self.lint_with({"check": "near"})))

    def test_library_forbidden_file(self):
        (self.d / "fig.PNG").write_bytes(b"")
        self.has(ds_ref.lint(self.d), "라이브러리에 둘 수 없는 파일")

    def test_library_project_path(self):
        mut = lambda r: r["documents"][0].update(note="projects/p/x.pdf")
        self.assertEqual(self.lint_ref(mut), [])
        self.assertNotIn("프로젝트 경로", " ".join(self.lint_ref(mut, strict=True)))
        self.has(self.lint_ref(mut, library=True), "프로젝트 경로가 들어 있음")
        self.has(self.lint_ref(lambda r: r["documents"][0].update(note="projects\\p\\x.pdf"), library=True), "프로젝트 경로가 들어 있음")
        self.assertEqual(self.lint_ref(mut), [])  # 아래 CLI 시험은 슬래시 경로로
        run = lambda *a: subprocess.run([sys.executable, str(SCRIPT), "lint", str(self.d), *a],
                                        capture_output=True, text=True, encoding="utf-8").returncode
        self.assertEqual((run("--library"), run()), (1, 0))

    def test_library_project_path_in_guide_yaml(self):  # ref.yaml이 있는 묶음의 guide.yaml도 본다
        write(self.d, "guide.yaml", {"documents": [{"id": "ds", "note": "projects/p/x.pdf"}]})
        self.assertEqual(self.lint_ref(lambda r: None), [])
        self.has(self.lint_ref(lambda r: None, library=True), "guide.yaml:3: 프로젝트 경로가 들어 있음")

    def test_library_url_is_not_project_path(self):
        url = lambda r: r["documents"][0].update(url="https://docs.example.com/projects/hw/a.pdf")
        self.assertEqual(self.lint_ref(url, library=True), [])

    def test_library_guide_folder(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            (d / "notes").mkdir()
            (d / "library.yaml").write_text("schema: 1\n", encoding="utf-8")
            note, lessons = d / "notes" / "a.md", d / "lessons.md"
            put = lambda n: note.write_text(f'# A\n\n| | | "{"가" * n}" |\n', encoding="utf-8")
            put(300)
            lessons.write_text("# 교훈\n", encoding="utf-8")
            self.assertEqual(ds_ref.lint(d, library=True), [])
            put(301)
            self.has(ds_ref.lint(d, library=True), "notes/a.md:3: 인용이 300자를 넘음 (301자)")
            put(1)
            lessons.write_text("# 교훈\n- projects\\p\\x.yaml에서 배움\n", encoding="utf-8")
            self.has(ds_ref.lint(d, library=True), "lessons.md:2: 프로젝트 경로가 들어 있음")
            run = subprocess.run([sys.executable, str(SCRIPT), "lint", str(d), "--library"], capture_output=True)
            self.assertEqual(run.returncode, 1)
            lessons.write_text("# 교훈\n", encoding="utf-8")
            (d / "fig.png").write_bytes(b"")
            self.has(ds_ref.lint(d, library=True), "라이브러리에 둘 수 없는 파일")

    def test_guide_folder_in_repo_is_publishable(self):
        self.assertTrue((ds_ref.GUIDE_ROOT / "lessons.md").is_file())
        self.assertEqual(ds_ref.lint(ds_ref.GUIDE_ROOT, library=True), [])

    def test_lint_pinmap(self):
        pm = lambda r: r.update(pinmap=[{"num": "1", "name": "OUT", "page": 3}, {"num": "2", "name": "GND", "page": 3}])
        self.assertEqual(self.lint_ref(pm), [])  # pinmap 없는 기본 묶음도 문제 없음 (test_lint_ok_and_required)
        self.has(self.lint_ref(lambda r: r.update(pinmap=[{"num": "1", "name": "A", "page": 1},
                                                          {"num": "1", "name": "B", "page": 1}])), "num 중복")
        self.has(self.lint_ref(lambda r: r.update(pinmap=[{"num": "1", "name": "A", "page": 0}])), "page")
        self.has(self.lint_ref(lambda r: r.update(pinmap=[{"num": 1, "name": "A", "page": 1}])), "num")
        self.has(self.lint_ref(lambda r: r.update(pinmap=[{"num": "1", "name": "", "page": 1}])), "name")
        self.has(self.lint_ref(lambda r: r.update(pinmap="x")), "pinmap가 목록이 아님")
        pdf = self.tmp / "d.pdf"
        make_pdf(pdf)
        sha = hashlib.sha256(pdf.read_bytes()).hexdigest()
        ok = lambda r: (r["documents"][0].update(sha256=sha), r.update(pinmap=[{"num": "1", "name": "A", "page": 1}]))
        self.assertEqual(self.lint_ref(ok, pdfs={"ds": pdf}), [])
        bad = lambda r: (ok(r), r["pinmap"][0].update(page=5))
        self.has(self.lint_ref(bad, pdfs={"ds": pdf}), "pinmap")

    def test_lint_number_boundary(self):
        g = lambda r: r["guidelines"][0]["source"].update(quote="minimum effective capacitance of 10.47")
        self.has(self.lint_ref(g), "수치가 quote에 없음")
        self.has(self.lint_ref(lambda r: r["typical"][0]["parts"][0].update(quote="input capacitor of 10")),
                 "수치가 quote에 없음")
        self.has(self.lint_ref(lambda r: r["guidelines"][0]["source"].update(quote="minimum effective capacitance")),
                 "수치가 quote에 없음")

    def test_lint_pdf_quote(self):
        pdf = self.tmp / "d.pdf"
        make_pdf(pdf)
        sha = hashlib.sha256(pdf.read_bytes()).hexdigest()
        pdfs = {"ds": pdf}
        self.assertEqual(self.lint_ref(lambda r: r["documents"][0].update(sha256=sha), pdfs=pdfs), [])
        self.assertEqual(self.lint_ref(
            lambda r: (r["documents"][0].update(sha256=sha),
                       r["guidelines"][0]["source"].update(quote="Minimum  effective capacitance of 0.47")),
            pdfs=pdfs), [])

        def mut(**kw):
            def f(r):
                r["documents"][0]["sha256"] = sha
                r["guidelines"][0]["source"].update(**kw)
            return f
        self.has(self.lint_ref(mut(page=2), pdfs=pdfs), "읽을 수 없음")
        self.has(self.lint_ref(mut(quote="made up requirement"), pdfs=pdfs), "quote가")
        self.has(self.lint_ref(mut(quote="minimum effective capacitance of"), pdfs=pdfs), "수치가 quote에 없음")
        self.has(self.lint_ref(lambda r: None, pdfs=pdfs), f"(PDF: {hashlib.sha256(pdf.read_bytes()).hexdigest()})")
        st = {}
        self.assertEqual(self.lint_ref(lambda r: None, stats=st), [])
        self.assertEqual(st["unverified"], 3)  # 부품 1, 핀 1, 지침 1
        st = {}
        self.has(ds_ref.lint(self.d, pdfs=pdfs, stats=st), "sha256")
        self.assertEqual(st["unverified"], 0)

    def test_lint_normalize_and_sign(self):
        pdf = self.tmp / "d.pdf"
        make_pdf(pdf, "1 μF junction-to- ambient −5 V")
        sha = hashlib.sha256(pdf.read_bytes()).hexdigest()

        def mut(**g):
            def f(r):
                r["documents"][0]["sha256"] = sha
                r["typical"][0]["parts"][0]["quote"] = "1 µF"
                r["typical"][0]["pins"][0]["quote"] = "junction-to-ambient"
                r["guidelines"][0].pop("min")
                r["guidelines"][0].update(g)
            return f
        self.has(self.lint_ref(mut(max=5, source={"doc": "ds", "page": 1, "quote": "-5 V"}), pdfs={"ds": pdf}),
                 "수치가 quote에 없음")
        self.assertEqual(self.lint_ref(mut(min=-5, source={"doc": "ds", "page": 1, "quote": "−5 V"}),
                                       pdfs={"ds": pdf}), [])

    def test_lint_range_and_sign(self):
        cases = [("3.3V-5V", 5, True), ("4.3-5.5", 5.5, True), ("2.5 \u2013 5.5 V", 5.5, True),
                 ("2.5 - 5.5 V", 5.5, True), ("VOUT \u2013 5 V", 5, True), ("2.7V-5.5V", 5.5, True),
                 ("-5 V", 5, False), ("(-5 V", 5, False), ("to -5 V", 5, False), ("\u22125 V", 5, False),
                 ("-5 V", -5, True), ("(-5 V", -5, True), ("to -5 V", -5, True), ("(\u2212 5 V", -5, True),
                 ("5 V", -5, False), ("VOUT  5 V", -5, False), ("-15 V", -5, False), ("-5.5 V", -5, False),
                 ("10.47", 0.47, False), ("10", 1, False),
                 # 알려진 한계: 범위가 음수에 맞음, 앞은 띄우고 뒤는 붙인 범위의 양수 불일치
                 ("2.5 \u2013 5.5 V", -5.5, True), ("3.3V-5V", -5, True), ("2.5 -5.5", 5.5, False)]
        for q, v, ok in cases:
            pr = self.lint_ref(lambda r: (r["guidelines"][0].update(min=v),
                                          r["guidelines"][0]["source"].update(quote=q)))
            self.assertEqual(not any("수치가 quote에 없음" in x for x in pr), ok, (q, v, pr))
        sq = ds_ref._squash
        self.assertEqual(sq("Junction\u2010to\u00ad ambient"), "junction-to-ambient")
        self.assertEqual(sq("a\u2011b"), "a-b")
        self.assertEqual(sq("2.5 - 5.5 V"), "2.5 - 5.5 v")
        self.assertEqual(sq("VOUT -  5"), "vout - 5")

    def test_lint_typical_conditions_required(self):  # A7
        self.has(self.lint_ref(lambda r: r["typical"][0].pop("conditions_none")), "conditions_none")
        self.has(self.lint_ref(lambda r: (r["typical"][0].pop("conditions_none"),
                                          r["typical"][0].update(conditions={}))), "conditions_none")
        self.assertEqual(self.lint_ref(lambda r: (r["typical"][0].pop("conditions_none"), r["typical"][0].update(
            conditions={"vin": {"max": 5, "unit": "V"}}))), [])

    def test_lint_mpn_matches_folder(self):  # A9
        self.has(self.lint_ref(lambda r: r.update(mpn="Y1")), "ref: mpn 'Y1'이 폴더 이름 'X1'과 다름")
        e = ext()
        e["mpn"] = "Y1"
        write(self.d, "extract.yaml", e)
        self.has(ds_ref.lint(self.d), "extract: mpn 'Y1'이 폴더 이름 'X1'과 다름")

    def test_lint_strict(self):
        self.has(ds_ref.lint(self.d, strict=True), "미확인 quote")
        run = lambda *a: subprocess.run([sys.executable, str(SCRIPT), "lint", str(self.d), *a],
                                        capture_output=True, text=True, encoding="utf-8").returncode
        self.assertEqual((run("--strict"), run()), (1, 0))


class CalcTest(Base):
    def test_calc_recompute(self):
        r = self.calc(calc_doc())
        self.assertEqual(r["problems"], [])
        i = r["items"][0]
        self.assertAlmostEqual(i["value"], 0.3)
        self.assertAlmostEqual(i["limit_value"], 0.238)
        self.assertAlmostEqual(i["margin"], 0.062)
        self.assertEqual(i["verdict"], "pass")
        self.assertEqual(i["flags"], ["typ"])
        self.has(self.calc(calc_doc(value=0.5))["problems"], "value")
        d = calc_doc()
        d["checks"][0]["names"]["VIN_MIN"]["value"] = 3.5
        self.has(self.calc(d)["problems"], "violation")
        d = calc_doc()
        d["checks"][0]["names"]["VDO"]["row"] = "nope"
        self.has(self.calc(d)["problems"], "VDO")
        d = calc_doc()
        d["checks"][0]["names"]["VIN_MIN"].pop("source")
        self.has(self.calc(d)["problems"], "source")
        self.has(self.calc(calc_doc(expr="__import__('os')"))["problems"], "식")

    def test_calc_merge(self):  # 재검증: 직전 판정을 이어 받고 다시 판정한 것만 바꾼다
        base = calc_doc()
        base["checks"] += [dict(base["checks"][0], id="old"), dict(base["checks"][0], id="gone")]
        base["skip"] = [{"mpn": MPN, "ids": ["rows.vdo", "rows.fen_roc"], "why": "w"}]
        delta = {"checks": [dict(base["checks"][0], id="old", what="다시"), dict(base["checks"][0], id="new")],
                 "skip": [{"mpn": MPN, "ids": ["rows.x"], "why": "v"}], "drop": ["gone"]}
        write(self.tmp, "base.yaml", base)
        write(self.tmp, "delta.yaml", delta)
        out = self.tmp / "calc.yaml"
        self.assertEqual(ds_ref.merge_calc(self.tmp / "base.yaml", self.tmp / "delta.yaml", out), (1, 1, 1, 1))
        d = yaml.safe_load(out.read_text(encoding="utf-8"))
        self.assertEqual([c["id"] for c in d["checks"]], ["dro", "old", "new"])
        self.assertEqual(d["checks"][1]["what"], "다시")
        self.assertEqual([e["why"] for e in d["skip"]], ["w", "v"])
        delta["drop"] = ["nope"]
        write(self.tmp, "delta.yaml", delta)
        with self.assertRaises(ValueError):
            ds_ref.merge_calc(self.tmp / "base.yaml", self.tmp / "delta.yaml", out)
        run = lambda *x: subprocess.run([sys.executable, str(SCRIPT), "calc", *map(str, x), "--ds", str(self.root)],
                                        capture_output=True, text=True, encoding="utf-8").returncode
        self.assertEqual(run(self.tmp / "base.yaml", "--merge", self.tmp / "base.yaml", self.tmp / "delta.yaml"), 2)

    def test_calc_typ_flag(self):
        self.assertEqual(self.calc(calc_doc())["summary"]["typ"], 1)
        d = calc_doc()
        d["checks"][0]["names"]["VOUT"]["col"] = "max"
        d["checks"][0]["names"]["VOUT"]["row"] = "vdo"
        self.assertEqual(self.calc(d)["summary"]["typ"], 0)

    def test_calc_ref_items(self):
        def item(**kw):
            c = {"id": "g", "part": "U3", "mpn": MPN, "class": "rail", "basis": "R3", "what": "w",
                 "ref": {"mpn": MPN, "guideline": "g1"}, "observed": "o", "observed_source": "s",
                 "verdict": "pass"}
            c.update(kw)
            return {"checks": [c]}
        self.assertEqual(self.calc(item())["problems"], [])
        self.has(self.calc(item(ref={"mpn": MPN, "guideline": "zzz"}))["problems"], "guideline")
        r2 = dict(basis="R2", ref={"mpn": MPN, "typical": "fig", "part": "CIN"}, same=False)
        self.has(self.calc(item(**r2))["problems"], "note")
        self.assertEqual(self.calc(item(note="사유", **r2))["problems"], [])
        self.has(self.calc(item(basis="R1", ref={"mpn": MPN, "row": "zz"}))["problems"], "줄")
        self.has(self.calc(item(verdict="no_basis", ref=None))["problems"], "note")
        self.has(self.calc(item(observed_source=""))["problems"], "observed_source")
        self.has(self.calc(item(basis="R5", ref=None))["problems"], "R5")
        self.assertEqual(self.calc(item(basis="R5", ref=None, note="참고 설계 문서 X"))["problems"], [])
        r2.pop("same")
        self.has(self.calc(item(note="사유", **r2))["problems"], "same")
        self.has(self.calc(item(note="사유", **{**r2, "same": "false"}))["problems"], "same")

    def test_calc_scale(self):
        for sc in (0, -0.001, True, "x"):
            d = calc_doc(limit_value=0.0)
            d["checks"][0]["names"]["VDO"]["scale"] = sc
            self.has(self.calc(d)["problems"], "scale이 0보다 큰 유한한 수가 아님")

    def one(self, c):
        r = self.calc({"checks": [c]})
        return r, r["items"][0]

    def test_r4_name_kinds(self):
        r, i = self.one(r4({"A": VDO}, "A", 0.238, limit="A*10", limit_value=2.38))
        self.assertEqual((r["problems"], i["flags"]), ([], []))
        ceff = {"value": 0.047, "source": "x", "kind": "min"}
        r, i = self.one(r4({"CEFF_MIN": ceff}, "CEFF_MIN", 0.047, compare="ge", limit="0.01", limit_value=0.01))
        self.assertEqual((r["problems"], i["flags"]), ([], ["unchecked"]))
        no_kind = {"value": 0.047, "source": "x"}
        self.has(self.one(r4({"C": no_kind}, "C", 0.047, compare="ge", limit="0", limit_value=0))[0]["problems"], "kind(circuit|min|max|typ|curve)가 필요함")
        r, i = self.one(r4({"C": {**ceff, "kind": "curve"}}, "C", 0.047, compare="ge", limit="0", limit_value=0))
        self.assertEqual((r["problems"], i["flags"]), ([], ["typ", "unchecked"]))
        g = {"mpn": MPN, "guideline": "g1", "field": "min"}
        r, i = self.one(r4({"G": g}, "G", 0.47, limit="G*10", limit_value=4.7))
        self.assertEqual(r["problems"], [])
        self.assertAlmostEqual(i["value"], 0.47)
        self.assertEqual(i["flags"], [])
        self.has(self.one(r4({"G": {**g, "guideline": "zz"}}, "G", 0.47))[0]["problems"], "지침 'zz'이 없음")
        circ = {"value": 0.047, "source": "x", "kind": "circuit"}
        r, i = self.one(r4({"A": VDO, "C": circ}, "C", 0.047, compare="ge", limit="0", limit_value=0))
        self.assertEqual((r["problems"], i["flags"]), ([], ["unchecked"]))  # 안 쓴 이름은 문제가 아님, 손 한계 0은 unchecked

    def test_r1_numeric(self):
        def r1(**kw):
            return chk("R1", **{"class": "rating", "ref": {"mpn": MPN, "row": "vin_absmax"},
                                "observed_source": "s", "observed_unit": "V", **kw})
        r, i = self.one(r1(observed_max=4.59, observed_min=3.0))
        self.assertEqual(r["problems"], [])
        self.assertAlmostEqual(i["margin"], 1.41)
        r, i = self.one(r1(observed_max=12))
        self.has(r["problems"], "violation")
        self.assertIsNone(i["verdict"])
        r, i = self.one(r1(observed_max=12, verdict="violation"))
        self.assertEqual((r["problems"], i["verdict"]), ([], "violation"))
        r, i = self.one(r1(observed="4.59 V"))
        self.assertEqual((r["problems"], i["flags"]), ([], ["unchecked"]))
        self.has(self.one(r1())[0]["problems"], "observed_min·observed_max(숫자) 또는 observed(글)가 필요함")
        self.has(self.one(r1(ref={"mpn": MPN, "row": "vout_nom"}, observed_max=1))[0]["problems"],
                 "줄 vout_nom에 max 칸이 없음")
        for v in ("info", "no_basis"):  # 숫자 R1은 info·no_basis로 적어도 다시 판정한다
            r, i = self.one(r1(observed_max=12, verdict=v, note="n"))
            self.has(r["problems"], "verdict가 pass|violation이어야 함")
            self.assertIsNone(i["verdict"])

    def test_r2_conditions(self):
        r = ref()
        r["typical"][0]["conditions"] = {"vin": {"min": 4.3, "max": 4.3, "unit": "V"}, "iout": {"max": 0.25, "unit": "A"}}
        write(self.d, "ref.yaml", r)
        ok_at = {"vin": [4.3, 4.3], "iout": [0, 0.2]}
        wide = {"vin": [3.0, 4.59], "iout": [0, 0.355]}

        def r2(**kw):
            return chk("R2", **{"ref": {"mpn": MPN, "typical": "fig", "part": "CIN"}, "same": True,
                                "observed": "o", "observed_source": "s", **kw})
        r4_ok = r4({"A": VDO}, "A", 0.238, limit="A*10", limit_value=2.38, id="r4_ok")
        other = r2(id="r2_other", at=ok_at)
        run = lambda *cs: self.calc({"checks": list(cs)})
        self.has(run(r2())["problems"], "at.vin: 전형 회로 조건이 있어")
        self.has(run(r2())["problems"], "at.iout: 전형 회로 조건이 있어")
        self.assertEqual(run(r2(verdict="info", note="사실"))["problems"], [])
        res = run(r2(at=ok_at))
        self.assertEqual(res["problems"], [])
        self.assertNotIn("outside", res["items"][0])
        self.has(run(r2(at=wide))["problems"], "pass이고 backed_by가 없음")
        res = run(r2(at=wide, backed_by=["r4_ok"]), r4_ok)
        self.assertEqual(res["problems"], [])
        self.assertEqual(res["items"][0]["outside"], ["vin", "iout"])
        not_backing = "같은 파일에서 판정이 pass인 R3·R4 항목이 아님"
        self.has(run(r2(at=wide, backed_by=["r2_other"]), other)["problems"], not_backing)
        self.has(run(r2(at=wide, backed_by=["nope"]))["problems"], not_backing)
        bad = r4({"A": VDO}, "A", 0.238, compare="ge", id="r4_bad")  # 적힌 pass, 다시 낸 판정 violation
        res = run(r2(at=wide, backed_by=["r4_bad"]), bad)
        self.has(res["problems"], "backed_by 'r4_bad': " + not_backing)
        self.assertIsNone(res["items"][0]["verdict"])
        self.has(run(r2(at=wide, backed_by=["r2"]))["problems"], "자기 자신을 가리킴")
        typ_backer = r4({"V": VOUT_TYP}, "V", 3.3, limit="V*10", limit_value=33, id="r4_typ")  # A6
        res = run(r2(at=wide, backed_by=["r4_ok", "r4_typ"]), r4_ok, typ_backer)
        self.assertEqual((res["problems"], res["items"][0]["flags"]), ([], ["typ"]))
        self.has(self.lint_ref(lambda r: r["typical"][0].update(conditions="Vin 4.3 V")), "fig.conditions가 매핑")
        for conds in ("Vin 4.3 V", {"vin": {"min": "4.3", "unit": "V"}}):  # 묶음 문제는 쓰는 항목을 실패로
            r = ref()
            r["typical"][0]["conditions"] = conds
            write(self.d, "ref.yaml", r)
            res = run(r2())
            self.has(res["problems"], f"calc r2: 묶음 {MPN}에 문제가 있음")
            self.assertEqual((res["items"][0]["verdict"], res["summary"]["error"]), (None, 1))

    def test_r2_pin_without_conditions(self):  # A8
        r = ref()
        r["typical"][0]["conditions"] = {"vin": {"min": 4.3, "max": 4.3, "unit": "V"}}
        r["typical"][0]["pins"].append({"pin": "GND", "connect": "접지", "quote": "EN to VIN", "page": 1,
                                        "conditions_apply": False})
        write(self.d, "ref.yaml", r)
        gnd = chk("R2", ref={"mpn": MPN, "typical": "fig", "pin": "GND"}, same=True, observed="o", observed_source="s")
        res = self.calc({"checks": [gnd]})
        self.assertEqual(res["problems"], [])
        self.assertNotIn("outside", res["items"][0])
        en = {**gnd, "ref": {"mpn": MPN, "typical": "fig", "pin": "EN"}}
        self.has(self.calc({"checks": [en]})["problems"], "at.vin")
        self.has(self.lint_ref(lambda r: r["typical"][0]["pins"][0].update(conditions_apply="no")),
                 "conditions_apply가 bool이 아님")

    def test_info_and_error_summary(self):
        info = chk("R3", ref={"mpn": MPN, "guideline": "g1"}, verdict="info", note="사실")
        r = self.calc({"checks": [info]})
        self.assertEqual(r["problems"], [])
        self.assertEqual((r["summary"]["info"], r["summary"]["pass"]), (1, 0))
        self.has(self.calc({"checks": [{**info, "note": ""}]})["problems"], "info인데 note(사유)가 없음")
        self.has(self.calc({"checks": [r4({"A": VDO}, "A", 0.238, verdict="info", note="n")]})["problems"],
                 "R4에는 info를 쓸 수 없음")
        s = self.calc({"checks": [r4({"A": VDO}, "A +", 0.238)]})["summary"]
        self.assertEqual((s["pass"], s["error"]), (0, 1))

    def test_summary_weak(self):
        doc = {"checks": [r4({"A": VDO}, "A", 0.238, limit="A*10", limit_value=2.38, id="a"),
                          r4({"V": VOUT_TYP}, "V", 3.3, limit="V*10", limit_value=33, id="b"),
                          chk("R1", id="c", ref={"mpn": MPN, "row": "vin_absmax"}, observed="o", observed_source="s")]}
        s = self.calc(doc)["summary"]
        self.assertEqual((s["pass"], s["pass_tool"], s["pass_weak"], s["typ"], s["unchecked"]), (3, 2, 2, 1, 1))
        p = self.tmp / "calc.yaml"
        r = subprocess.run([sys.executable, str(SCRIPT), "calc", str(p), "--ds", str(self.root)],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.stdout.strip().splitlines()[-1],
                         "통과 3 (도구 재판정 2, 약한 근거 2: 전형·곡선 1, 대조 안 됨 1), 위반 0, 근거 없음 0, 사실 기록 0, 검사 실패 0")
        self.assertIn("b R4 rail pass", r.stdout)
        self.assertIn("[typ]", r.stdout)

    def test_r4_hand_constants(self):  # A1
        vmax = {"mpn": MPN, "row": "vin_absmax", "col": "max"}
        both = {"VMAX": vmax, "VDO": VDO}
        for names, expr, value, lim, lv in (({"VMAX": vmax}, "4.59", 4.59, "VMAX", 6),
                                            ({"VDO": VDO}, "VDO + 0.1", 0.338, "1.2", 1.2),
                                            (both, "-0.5 + VDO", -0.262, "VMAX", 6),
                                            (both, "VDO**2", 0.238 ** 2, "VMAX", 6)):
            r, i = self.one(r4(names, expr, value, limit=lim, limit_value=lv))
            self.assertEqual((r["problems"], i["flags"]), ([], ["unchecked"]), expr)
        for expr, value in (("VDO*1000 + 0", 238), ("VDO/0.01", 23.8), ("VDO*1e-3", 0.000238)):
            r, i = self.one(r4(both, expr, value, limit="VMAX*1000", limit_value=6000))
            self.assertEqual((r["problems"], i["flags"]), ([], []), expr)

    def test_r4_formula_without_names(self):  # 식·한계 각각에 영향 있는 이름이 없으면 unchecked (문제는 아님)
        vmax = {"mpn": MPN, "row": "vin_absmax", "col": "max"}
        both = {"VMAX": vmax, "VDO": VDO}
        for names, expr, value, lim, lv in (({"VMAX": vmax}, "VMAX*0 + 1", 1, "VMAX", 6),      # 식에 영향 없음
                                            ({"A": VDO}, "A - A", 0, "A", 0.238),
                                            ({"VDO": VDO}, "VDO", 0.238, "10 - 1 - 1 - 1", 7),  # 손 한계
                                            ({"VDO": VDO}, "VDO", 0.238, "1", 1)):
            r, i = self.one(r4(names, expr, value, limit=lim, limit_value=lv))
            self.assertEqual((r["problems"], i["flags"]), ([], ["unchecked"]), (expr, lim))
        # 정직한 max(): 지는 쪽 이름이 있어도 문제·표시 없음. 0은 +1로 흔든다
        r, i = self.one(r4(both, "max(VDO, VMAX)", 6, limit="VMAX*10", limit_value=60))
        self.assertEqual((r["problems"], i["flags"]), ([], []))
        zero = {"value": 0, "source": "x", "kind": "circuit"}
        r, i = self.one(r4({"Z": zero, "A": VDO}, "Z + A", 0.238, limit="A*10", limit_value=2.38))
        self.assertEqual((r["problems"], i["flags"]), ([], []))

    def test_r4_scale_pow10(self):  # A3
        for sc, ok in ((2, False), (0.002, False), (1e-9, True), (1000, True), (1, True)):
            d = {"S": {**VDO, "scale": sc}}
            r, _ = self.one(r4(d, "S", 238 * sc, limit="1000", limit_value=1000))
            self.assertEqual(not any("scale이 10의 거듭제곱이 아님" in x for x in r["problems"]), ok, (sc, r["problems"]))

    def r1(self, **kw):
        return chk("R1", **{"class": "rating", "ref": {"mpn": MPN, "row": "vin_absmax"},
                            "observed_source": "s", "observed_unit": "V", **kw})

    def test_r1_table_and_unit(self):  # A4
        r, _ = self.one(self.r1(ref={"mpn": MPN, "row": "vdo"}, observed_max=100, observed_unit="mV"))
        self.has(r["problems"], "줄 vdo의 표가 정격·권장(abs_max|recommended)이 아님")
        self.has(self.one(self.r1(ref={"mpn": MPN, "row": "vdo"}, observed="100 mV"))[0]["problems"],
                 "줄 vdo의 표가 정격·권장")
        r, _ = self.one(self.r1(ref={"mpn": MPN, "row": "tj_roc"}, observed_min=3.0, observed_max=6.5))
        self.has(r["problems"], "observed_unit 'V'이 줄 tj_roc의 단위 '°C'와 다름")
        r, _ = self.one(self.r1(observed_min=0.003, observed_max=0.0046, observed_unit="kV"))
        self.has(r["problems"], "단위")
        c = self.r1(observed_min=3.0, observed_max=4.59)
        c.pop("observed_unit")
        self.has(self.one(c)[0]["problems"], "observed_unit이 비었음")
        r, i = self.one(self.r1(observed_min=3.0, observed_max=4.59, observed_unit=" V "))
        self.assertEqual((r["problems"], i["flags"]), ([], []))
        r, _ = self.one(self.r1(ref={"mpn": MPN, "row": "cin_roc"}, observed_min=1, observed_unit="μF"))
        self.assertEqual(r["problems"], [])
        self.has(self.one(self.r1(observed_max=4.59, observed_min=3.0, observed_unit="v"))[0]["problems"], "단위")

    def test_r1_one_sided(self):  # A4
        r, i = self.one(self.r1(observed_max=4.59))
        self.assertEqual((r["problems"], i["flags"], i["verdict"]), ([], ["unchecked"], "pass"))
        r, i = self.one(self.r1(ref={"mpn": MPN, "row": "fen_roc"}, observed_max=1, observed_unit="kHz"))
        self.assertEqual((r["problems"], i["flags"]), ([], []))

    def test_calc_runs_lint(self):
        r = ref()
        r["searched"] = ""
        write(self.d, "ref.yaml", r)
        res = self.calc(calc_doc())
        self.assertTrue(any(p.startswith(f"묶음 {MPN}: ref: searched") for p in res["problems"]), res["problems"])
        self.assertEqual((res["items"][0]["verdict"], res["summary"]["error"]), (None, 1))


class NumInTest(unittest.TestCase):
    def test_trailing_zero(self):  # 2026-12-26: 값 3은 문구의 "3.0"과 같은 수다
        for v, q, ok in ((3, "above 3.0 v", True), (3, "3.00v", True), (3, "3.05 v", False), (3, "3.01", False),
                         (3.3, "3.30 v", False), (3, "13.0", False), (2, "2.0 v to 3.6 v", True)):
            self.assertEqual(ds_ref._num_in(v, q), ok, (v, q))


class DiffTest(Base):  # Codex 독립 대조 (codex.parts_ref)
    def test_blank_hides_values(self):
        write(self.d, "ref.yaml", {**ref(), "pinmap": [{"num": "1", "name": "VBAT", "page": 3}],
                                   "guidelines": [{**ref()["guidelines"][0], "text": "출력 0.47uF 이상"}]})
        b = ds_ref.blank(self.d)
        txt = yaml.safe_dump(b, allow_unicode=True)
        for secret in ("0.47", "238", "quote", "VBAT"):
            self.assertNotIn(secret, txt)
        self.assertEqual(b["guidelines"][0]["text"], "출력 #uF 이상")
        self.assertEqual(b["rows"][0], {"id": "vdo", "table": "electrical", "param": "p", "symbol": "S",
                                        "conditions": "c", "page": 6})
        self.assertEqual((b["typical"][0]["parts"], b["pinmap"]),
                         ([{"name": "CIN", "role": "입력"}], [{"num": "1", "page": 3}]))

    def test_diff(self):
        r = ref()
        r["typical"][0]["conditions"] = {"VIN": {"min": 4.3, "max": 4.3, "unit": "V"}}
        r["pinmap"] = [{"num": "1", "name": "EN/UVLO", "page": 3}, {"num": "2", "name": "GND", "page": 3}]
        write(self.d, "ref.yaml", r)
        codex = {"rows": [{"id": "vdo", "max": 238, "unit": "mV"}, {"id": "vin_absmax", "min": "\u22120.3", "max": 6.5, "unit": "V"},
                          {"id": "cin_roc", "min": "1.0", "max": "-", "unit": "uF"}, {"id": "vout_nom", "typ": 3.3, "max": 3.4, "unit": "V"}],
                 "guidelines": [{"id": "g1", "min": 0.47, "unit": "\u00b5F"}],  # micro sign = uF
                 "typical": [{"id": "fig", "conditions": {"VIN": {"min": 4.3, "max": 4.3, "unit": "V"}},
                              "parts": [{"name": "CIN", "value": 10, "unit": "uF"}]}],
                 "pinmap": [{"num": "1", "name": "en"}, {"num": "2", "name": "VSS"}, "깨진 줄"]}
        d = ds_ref.diff(self.d, codex)
        self.assertEqual({m["key"]: (m["claude"], m["codex"]) for m in d["mismatch"]},
                         {"rows.vin_absmax.max": (6.0, 6.5), "rows.vout_nom.max": (None, 3.4),  # 내가 빠뜨린 칸도 불일치
                          "typical.fig.parts.CIN.value": (1, 10), "pinmap.2.name": ("GND", "VSS")})
        self.assertEqual(d["codex_missing"], ["rows.fen_roc", "rows.tj_roc"])
        self.assertEqual(d["same"], 15)  # µF=uF, 별칭 EN/UVLO=en, 둘 다 빈 칸은 세지 않는다
        self.assertEqual(ds_ref.diff(self.d, None)["same"], 0)

    def test_cli_diff(self):
        f = self.tmp / "c.yaml"
        f.write_text(yaml.safe_dump({"rows": [{"id": "vdo", "max": 1, "unit": "mV"}]}), encoding="utf-8")
        r = subprocess.run([sys.executable, str(SCRIPT), "diff", str(self.d), str(f)],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("불일치 rows.vdo.max: 묶음 238.0, Codex 1", r.stdout)


class ConstraintTest(Base):
    def bundle(self, mpn, guidelines):
        (self.root / mpn).mkdir(exist_ok=True)
        write(self.root / mpn, "ref.yaml", {"mpn": mpn, "guidelines": guidelines})
        return self.root

    def guideline(self, ds, mpn, gid):
        return next(g for g in yaml.safe_load((ds / mpn / "ref.yaml").read_text(encoding="utf-8"))["guidelines"]
                    if g["id"] == gid)

    def test_constraint_problems(self):
        ds = self.bundle("X1", [{"id": "cap_close", "stage": ["place"], "check": {"kind": "near", "part_role": ["CIN"], "pin": ["IN"]}},
                                {"id": "vin", "stage": ["sch"]}])
        h = ds_ref.gl_hash(self.guideline(ds, "X1", "cap_close"))
        fp = [{"ref": "U1", "mpn": "X1"}, {"ref": "U2", "mpn": "X1"}, {"ref": "U3", "mpn": "NOBUNDLE"}]
        c = lambda ref, **k: {"guideline": "X1/cap_close", "for": ref, "kind": "near", "part": "C1", "near": f"{ref}.1", "max_mm": 2.0, "hash": h, **k}
        r = ds_ref.constraint_problems([{"id": "b", "constraints": [c("U1")]}], fp, ds)
        self.assertEqual(r["missing"], ["U2 X1/cap_close"])            # 같은 품번 둘 중 하나만 묶음
        self.assertEqual(r["no_bundle"], ["NOBUNDLE"])
        self.assertEqual(r["hashes"], {"X1/cap_close": h})             # sch만인 지침은 없음
        r = ds_ref.constraint_problems([{"id": "b", "constraints": [c("U1"), c("U2", hash="00000000")]}], fp, ds)
        self.assertEqual((r["missing"], r["stale"]), ([], ["U2 X1/cap_close"]))
        r = ds_ref.constraint_problems([{"id": "b", "constraints": [c("U1")], "constraints_skip": [{"guideline": "X1/cap_close", "for": "U2", "why": ""}]}], fp, ds)
        self.assertEqual(r["missing"], ["U2 X1/cap_close"])            # 빈 사유는 건너뛰기로 치지 않음
        r = ds_ref.constraint_problems([{"id": "b", "constraints": [c("U1"), c("U2"), {**c("U1"), "guideline": "X1/none"}]}], fp, ds)
        self.assertEqual(r["unknown"], ["U1 X1/none"])
        with mock.patch.object(ds_ref, "gl_hash", return_value="12345678"):  # 따옴표 없는 hash는 숫자로 읽힌다
            r = ds_ref.constraint_problems([{"id": "b", "constraints": [c("U1", hash=12345678)]}], fp, ds)
        self.assertEqual(r["stale"], [])

    def test_constraint_mismatch(self):
        """제약의 kind·why·max_mm이 지침과 다르면 mismatch"""
        near = {"kind": "near", "part_role": ["CIN"], "pin": ["IN"]}
        ds = self.bundle("X1", [{"id": "cap", "stage": ["place"], "check": near},
                                {"id": "cap3", "stage": ["place"], "check": {**near, "max": 3, "why": "RTN까지 짧게"}},
                                {"id": "gnd", "stage": ["route"], "check": {"kind": "plane", "pin": ["GND"]}}])
        def run(gid, **k):
            c = {"guideline": f"X1/{gid}", "for": "U1", "kind": "near", "part": "C1", "near": "U1.1", "max_mm": 2.0,
                 "hash": ds_ref.gl_hash(self.guideline(ds, "X1", gid)), **k}
            return ds_ref.constraint_problems([{"id": "b", "constraints": [c]}], [], ds)["mismatch"]
        why = {"why": "RTN까지 짧게"}
        for ok in (run("cap"), run("cap", max_mm=20, basis="PCB-G01c"), run("cap3", max_mm=3.0, **why),
                   run("gnd", kind="plane", part=None, near=None, max_mm=None)):
            self.assertEqual(ok, [])
        for bad, word in ((run("cap", kind="same_side"), "kind"), (run("cap", max_mm=20), "max_mm"), (run("cap", max_mm=None), "max_mm"),
                          (run("cap", max_mm=20, basis="PCB-G01a"), "max_mm"), (run("cap", max_mm=15, basis="PCB-G01c"), "max_mm"),
                          (run("cap3", max_mm=2.0, **why), "max_mm"), (run("cap3", max_mm=20, basis="PCB-G01c", **why), "max_mm"),
                          (run("cap3", max_mm=3), "why"), (run("cap3", max_mm=3, why="다른 글"), "why"),
                          (run("gnd", kind="manual", max_mm=None), "kind")):
            self.assertEqual(len(bad), 1, bad)
            self.assertIn(word, bad[0])
            self.assertTrue(bad[0].startswith("U1 X1/"), bad)

    def test_constraint_stage_string(self):  # stage를 목록이 아니라 글자로 적은 지침도 빠뜨리지 않는다
        ds = self.bundle("X1", [{"id": "cap_close", "stage": "place"}, {"id": "vin", "stage": "sch"}])
        r = ds_ref.constraint_problems([], [{"ref": "U1", "mpn": "X1"}], ds)
        self.assertEqual(r["missing"], ["U1 X1/cap_close"])

    def test_guide_only_bundle(self):
        """ref.yaml 없는 품번: 지침이 guide.yaml에만 있어도 빠진 제약으로 세고, lint가 그 지침을 검사한다."""
        d = self.root / "J1"
        d.mkdir()
        g = {"id": "keep", "class": "signal", "text": "배선 금지", "stage": ["place"],
             "check": {"kind": "manual", "why": "그림 대조"},
             "source": {"doc": "ds", "page": 1, "quote": "keep out"}}
        data = {"mpn": "J1", "documents": [{"id": "ds", "sha256": "0" * 64}], "guidelines": [g]}
        write(d, "guide.yaml", data)
        self.assertEqual(ds_ref.guidelines(d), [g])
        r = ds_ref.constraint_problems([], [{"ref": "J3", "mpn": "J1"}], self.root)
        self.assertEqual((r["missing"], r["no_bundle"]), (["J3 J1/keep"], []))
        self.assertEqual(ds_ref.lint(d), [])
        r3 = lambda gid: self.calc({"checks": [chk("R3", ref={"mpn": "J1", "guideline": gid}, observed="o", observed_source="s")]})
        self.assertEqual(r3("keep")["problems"], [])
        self.has(r3("nope")["problems"], "'nope'")
        write(d, "guide.yaml", {**data, "guidelines": [{**g, "max": 5, "unit": "mm", "source": {**g["source"], "quote": "5 mm"}}]})
        names = {"D": {"mpn": "J1", "guideline": "keep", "field": "max"}}
        self.assertEqual(self.calc({"checks": [r4(names, "D", 5, limit="10", limit_value=10)]})["problems"], [])
        g.pop("check")
        write(d, "guide.yaml", data)
        self.has(ds_ref.lint(d), "guide: keep에 check 없음")
        write(d, "extract.yaml", ext())  # parts 묶음이 반쯤 만들어진 폴더는 지금처럼 ref.yaml을 요구한다
        self.has(ds_ref.lint(d), "ref.yaml을 읽을 수 없음")
        write(self.d, "guide.yaml", {"guidelines": [g]})  # 둘 다 있으면 ref.yaml만
        self.assertEqual([x["id"] for x in ds_ref.guidelines(self.d)], ["g1"])

    def test_cli_constraints(self):
        """footprints.json의 묶음(refs 목록)을 그대로 받고, 문제가 있으면 종료 1."""
        self.bundle("X1", [{"id": "cap_close", "stage": ["place"]}])
        blocks, fp = self.tmp / "blocks.yaml", self.tmp / "footprints.json"
        fp.write_text(json.dumps({"groups": [{"mpn": "X1", "footprint": "a:b", "refs": ["U1", "U2"]}]}), encoding="utf-8")
        run = lambda *a: subprocess.run([sys.executable, str(SCRIPT), "constraints", "--blocks", str(blocks), "--fp", str(fp),
                                         "--ds", str(self.root), *a], capture_output=True, text=True, encoding="utf-8")
        write(self.tmp, "blocks.yaml", {"blocks": [{"id": "b"}]})
        r = run("--json")
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertEqual(json.loads(r.stdout)["missing"], ["U1 X1/cap_close", "U2 X1/cap_close"])
        h = ds_ref.gl_hash(self.guideline(self.root, "X1", "cap_close"))
        self.assertEqual(json.loads(r.stdout)["hashes"], {"X1/cap_close": h})
        write(self.tmp, "blocks.yaml", {"blocks": [{"id": "b", "constraints": [
            {"guideline": "X1/cap_close", "for": "U1", "hash": "00000000"}]}]})
        out = run().stdout
        self.assertIn(f"빠진 제약: U2 X1/cap_close (hash {h})", out)
        self.assertIn(f"낡은 제약: U1 X1/cap_close (hash {h})", out)
        write(self.tmp, "blocks.yaml", {"blocks": [{"id": "b", "constraints": [
            {"guideline": "X1/cap_close", "for": "U1 U2", "hash": "00000000"}]}]})  # for에 빈칸
        self.assertIn(f"낡은 제약: U1 U2 X1/cap_close (hash {h})", run().stdout)
        write(self.tmp, "blocks.yaml", {"blocks": [{"id": "b"}]})
        self.assertEqual(run("--stage", "route").returncode, 0)
        self.bundle("X2", [{"id": "cap", "stage": ["place"], "check": {"kind": "near", "part_role": ["CIN"], "pin": ["IN"]}}])
        write(self.tmp, "blocks.yaml", {"blocks": [{"id": "b", "constraints": [   # 어긋난 제약만 있어도 종료 1
            {"guideline": "X2/cap", "for": "U3", "kind": "near", "part": "C1", "near": "U3.1", "max_mm": 5,
             "hash": ds_ref.gl_hash(self.guideline(self.root, "X2", "cap"))}]}]})
        r = run("--stage", "route")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("어긋난 제약: U3 X2/cap C1→U3.1: max_mm 5", r.stdout)
        self.assertEqual(len(json.loads(run("--stage", "route", "--json").stdout)["mismatch"]), 1)
        write(self.tmp, "blocks.yaml", {"blocks": [{"id": "b", "constraints_skip": [
            {"guideline": "X1/cap_close", "for": u, "why": "사유"} for u in ("U1", "U2")]}]})
        self.assertEqual(run().returncode, 0)
        blocks.unlink()
        self.assertEqual(run().returncode, 2)


class CliTest(Base):
    def run_cli(self, *a):
        return subprocess.run([sys.executable, str(SCRIPT), *map(str, a)], capture_output=True, text=True,
                              encoding="utf-8")

    def test_cli_exit_codes(self):
        d = calc_doc()
        d["checks"][0]["names"]["VIN_MIN"]["value"] = 3.5
        d["checks"][0].update(verdict="violation", value=0.2)
        d["checks"].append({"id": "nb", "part": "U3", "class": "startup", "basis": "R3", "what": "w",
                            "verdict": "no_basis", "note": "요구 없음"})
        p = self.tmp / "calc.yaml"
        p.write_text(yaml.safe_dump(d, allow_unicode=True), encoding="utf-8")
        r = self.run_cli("calc", p, "--ds", self.root)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("통과 0 (도구 재판정 0, 약한 근거 0: 전형·곡선 0, 대조 안 됨 0), 위반 1, 근거 없음 1, 사실 기록 0, 검사 실패 0", r.stdout)
        d["checks"][0]["value"] = 9.0
        p.write_text(yaml.safe_dump(d, allow_unicode=True), encoding="utf-8")
        self.assertEqual(self.run_cli("calc", p, "--ds", self.root).returncode, 1)
        self.assertEqual(self.run_cli("calc", self.tmp / "none.yaml", "--ds", self.root).returncode, 2)
        self.assertEqual(self.run_cli("lint", self.d).returncode, 0)
        self.assertEqual(self.run_cli("lint", self.tmp / "none").returncode, 2)


class FindTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)
        self.roots = {k: self.tmp / k for k in ("ds", "guide", "rules", "pcb")}
        for d in (*self.roots.values(), self.roots["ds"] / MPN, self.roots["guide"] / "notes"):
            d.mkdir(exist_ok=True)
        r = ref()
        r["guidelines"][0].update(text="X7R 캡 2.0 mm 안, AGND-2.0V", stage=["sch", "place"], check={"kind": "near", "part_role": ["CIN"], "pin": ["IN"]})
        r["guidelines"].append({"id": "g2", "class": "signal", "text": "단추 GND", "stage": ["mech"],
                                "check": {"kind": "manual", "why": "w"}})
        write(self.roots["ds"] / MPN, "ref.yaml", r)
        write(self.roots["ds"] / MPN, "extract.yaml", ext())
        self.put("guide/criteria.md", "# 기준\n\n| 기준 | 재는 것 | 도구 |\n|---|---|---|\n"
                 "| **PCB-G01** 캡 거리 | 2 mm | 됨 (PL-NEAR) |\n| | | 판단: PL-NEAR |\n| nearby 아님 | - | - |\n")
        self.put("guide/notes/ti.md", "# TI 배치 노트\n\nPlace it near the pin\n")
        self.put("rules/soft-rules.md", "# 규칙\n- PCB-S10 캡은 핀 가까이 2.0 mm (near_max)\n- MECH-S01 파츠 최소화\n")
        self.put("pcb/place_limits.yaml", "# near 설명\nnear_max: 2.0   # 캡 거리 — 원문 2.0 mm\n")

    def put(self, name, text):
        (self.tmp / name).write_text(text, encoding="utf-8")

    def find(self, q, stage=None):
        return ds_ref.find(q, stage, self.roots)

    def line(self, i):
        return Path(i["file"]).read_text(encoding="utf-8").splitlines()[i["line"] - 1]

    def of(self, items, kind):
        return [i for i in items if i["kind"] == kind]

    def test_part(self):
        got = self.find("x1")  # 대소문자 무시
        g = self.of(got, "guideline")
        self.assertEqual([i["id"] for i in g], ["X1/g1", "X1/g2"])
        self.assertIn("sch,place", g[0]["summary"])
        self.assertIn("near", g[0]["summary"])
        self.assertIn("p1", g[0]["summary"])
        self.assertIn("id: g1", self.line(g[0]))
        self.assertIn("id: vdo", self.line(self.of(got, "bundle_table")[0]))
        self.assertIn("id: fig", self.line(self.of(got, "typical")[0]))
        self.assertEqual(self.of(got, "none"), [])

    def test_stage(self):
        got = self.find("X1", "route")
        self.assertEqual(self.of(got, "guideline"), [])
        self.assertEqual([i["summary"] for i in self.of(got, "none")], ["route 지침 0개"])
        self.assertEqual([i["id"] for i in self.of(self.find("X1", "place"), "guideline")], ["X1/g1"])

    def test_no_bundle(self):
        self.assertEqual([(i["kind"], i["summary"]) for i in self.find("ZZ999", "route")], [("none", "근거 묶음 없음")])

    def test_guide_yaml_only(self):
        d = self.roots["ds"] / "SW9"
        d.mkdir()
        write(d, "guide.yaml", {"guidelines": [{"id": "s1", "class": "signal", "text": "t"}]})
        got = self.find("SW9")
        self.assertEqual([(i["kind"], i["id"]) for i in got], [("guideline", "SW9/s1")])
        self.assertIn("id: s1", self.line(got[0]))

    def test_topic(self):
        self.put("guide/lessons.md", "# 교훈\n- near 캡은 2.0 mm 안에 먼저 놓는다\n")
        got = self.find("near")
        self.assertEqual([i["line"] for i in self.of(got, "lesson")], [2])
        self.assertEqual([i["id"] for i in self.of(got, "guideline")], ["X1/g1"])
        c = self.of(got, "criteria")
        self.assertEqual([i["id"] for i in c], ["PCB-G01"])
        self.assertIn("PCB-G01", self.line(c[0]))
        self.assertIn("near the pin", self.line(self.of(got, "note")[0]))
        self.assertEqual([i["id"] for i in self.of(got, "rule")], ["PCB-S10"])
        pr = self.of(got, "process")
        self.assertEqual([i["id"] for i in pr], ["near_max"])
        for i in got:  # 값은 복사하지 않는다
            self.assertNotIn("2.0", i["summary"], i["kind"])
        self.assertIn("X7R", self.of(got, "guideline")[0]["summary"])  # 이름 속 숫자는 남긴다
        self.assertIn("PCB-S10", self.of(got, "rule")[0]["summary"])
        self.assertIn("near_max:", self.line(pr[0]))
        self.assertEqual([i["id"] for i in self.of(self.find("MECH"), "rule")], ["MECH-S01"])  # 규칙 id 머리글자

    def test_manual_only(self):
        self.assertIn("기준 없음(manual)", [i["summary"] for i in self.of(self.find("signal"), "none")])
        self.assertEqual(self.of(self.find("near"), "none"), [])

    def test_missing_roots(self):  # 규칙·공정 한계는 라이브러리 밖: 없으면 그 부분만 비운다
        self.roots.update(rules=self.tmp / "no", pcb=self.tmp / "no2")
        self.assertEqual({i["kind"] for i in self.find("near")}, {"guideline", "criteria", "note"})

    def test_cli(self):
        r = subprocess.run([sys.executable, str(SCRIPT), "find", "no-such-part-1"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual((r.returncode, r.stdout), (0, "none\t-\t근거 묶음 없음\t-\n"), r.stderr)


if __name__ == "__main__":
    unittest.main()
