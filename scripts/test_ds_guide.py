"""ds_guide.py 시험: python -m unittest scripts.test_ds_guide"""
import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

try:
    from scripts import ds_guide
    from scripts.test_ds_ref import ext, ref, write
except ImportError:  # cd scripts && python -m unittest test_ds_guide
    import ds_guide
    from test_ds_ref import ext, ref, write

SCRIPT = Path(__file__).with_name("ds_guide.py")
QUOTE = "Place the input capacitor close to IN"
NO_PDF = "ds: PDF 없음 — sha256·인용문·절 누락을 보지 않음"


def guide():
    doc = lambda i, **kw: {"id": i, "title": "T", "url": "http://x", "kind": "datasheet", "status": "used",
                           "why": "지침 있음", "sha256": "0" * 64, **kw}
    return {
        "mpn": "J1", "date": "2026-12-30",
        "documents": [doc("ds"),
                      doc("an", kind="app_note", status="not_relevant", why="다른 소자"),
                      doc("evm", kind="evm_guide", status="blocked", why="로그인", sha256=None,
                          tried=[{"where": "유통사 문서 링크", "result": "없음"}], user="2026-12-30 사용자: 없이 진행")],
        "sections": [{"doc": "ds", "title": "Overview", "page": 1, "end": 1, "verdict": "none"},
                     {"doc": "ds", "title": "Layout Guidelines", "page": 2, "end": 2, "verdict": "guidelines", "ids": ["cap"]}],
        "outline": {"ds": "bookmarks"},
        "guidelines": [{"id": "cap", "class": "signal", "text": "입력 캐패시터를 IN 가까이", "stage": ["place"],
                        "check": {"kind": "near", "part_role": ["CIN"], "pin": ["IN"]},
                        "source": {"doc": "ds", "page": 2, "quote": QUOTE}}],
        "figures": [{"id": "f1", "doc": "ds", "page": 2, "box": [0, 0, 10, 10.5], "guideline": "cap"}],
    }


def make_pdf(path, titles=("Overview", "Layout Guidelines"), text=QUOTE):
    """쪽마다 책갈피 하나. text는 2쪽. titles가 비면 글자 없는 PDF(스캔)."""
    import pymupdf
    doc = pymupdf.open()
    for n in range(max(len(titles), 1)):
        page = doc.new_page()
        if titles:
            page.insert_text((50, 100), text if n == 1 else "hello")
    doc.set_toc([[1, t, n + 1] for n, t in enumerate(titles)])
    doc.save(str(path))
    doc.close()


class Base(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)
        self.d = self.tmp / "J1"
        self.d.mkdir()

    def lint(self, mut=lambda g: None, **kw):
        g = guide()
        mut(g)
        write(self.d, "guide.yaml", g)
        return ds_guide.lint(self.d, **kw)

    def has(self, problems, *words):
        self.assertTrue(any(all(w in p for w in words) for p in problems), (words, problems))


class LintTest(Base):
    def test_clean(self):
        self.assertEqual(self.lint(), ([], [NO_PDF]))

    def test_strict(self):
        self.assertEqual(self.lint(strict=True), ([NO_PDF], []))  # used 문서만 센다
        pdf = self.tmp / "d.pdf"
        make_pdf(pdf)
        sha = lambda g: g["documents"][0].update(sha256=hashlib.sha256(pdf.read_bytes()).hexdigest())
        self.assertEqual(self.lint(sha, pdfs={"ds": pdf}, strict=True), ([], []))

    def test_documents(self):
        for k in ("status", "why"):
            self.has(self.lint(lambda g: g["documents"][1].pop(k))[0], "an", k)
        self.has(self.lint(lambda g: g["documents"][2].update(tried=[]))[0], "evm", "tried")
        for user in (None, "", "2026-12-30 사용자: 나중에"):
            self.has(self.lint(lambda g: g["documents"][2].update(user=user))[0], "evm", "사용자 답 없음")
        self.has(self.lint(lambda g: g["documents"][0].pop("sha256"))[0], "ds", "sha256")
        self.has(self.lint(lambda g: g.update(documents=[], sections=[]))[0], "documents")
        self.has(self.lint(lambda g: g.update(mpn="Z9"))[0], "mpn")

    def test_sections(self):
        self.has(self.lint(lambda g: g.update(sections=[]))[0], "ds", "절 판정 없음")
        problems, warnings = self.lint(lambda g: (g.update(sections=[]), g["outline"].update(ds="none")))
        self.assertEqual(problems, [])
        self.has(warnings, "ds", "절 목록 없음")
        for title in ("10 LAYOUT", "PCB design", "Board notes"):
            self.has(self.lint(lambda g: g["sections"][0].update(title=title))[0], "Layout 절이 없음 판정")
        pin = lambda **kw: self.lint(lambda g: g["sections"][0].update(title="Pin Layout", **kw))[0]
        self.assertEqual(pin(user="2026-12-30 사용자: 지침 없음 확인"), [])  # 사용자 답으로만 닫힌다
        for user in (None, "지침 없음 확인", "2026-12-30 사용자: 없이 진행", "2026-12-30 사용자: 지침 없음 확인 안 됨",
                     "2026-12-30 사용자: 지침 없음 확인\n"):
            self.has(pin(user=user), "Layout 절이 없음 판정")
        for ids in ([], ["nope"], None):
            self.has(self.lint(lambda g: g["sections"][1].update(ids=ids))[0], "없는 지침 id")

    def test_guidelines(self):
        self.has(self.lint(lambda g: g["guidelines"][0].pop("check"))[0], "cap", "check 없음")
        self.has(self.lint(lambda g: g["guidelines"][0].update(check={"kind": "manual"}))[0], "cap", "why")
        self.has(self.lint(lambda g: g["guidelines"][0]["source"].update(quote="x" * 81))[0], "cap", "80자")
        self.has(self.lint(lambda g: g.update(guidelines={"cap": 1}))[0], "guidelines", "목록이 아님")

    def test_figures_and_forbidden_files(self):
        for box in ([0, 0, 1], [0, 0, 1, "2"], None):
            self.has(self.lint(lambda g: g["figures"][0].update(box=box))[0], "f1", "box")
        (self.d / "fig.png").write_bytes(b"x")
        self.has(self.lint()[0], "라이브러리에 둘 수 없는 파일")

    def test_ref_bundle(self):
        """ref.yaml이 있는 묶음: 지침은 ref.yaml의 것이고 guide.yaml에 지침이 있으면 문제."""
        d = self.tmp / "X1"
        d.mkdir()
        write(d, "extract.yaml", ext())
        write(d, "ref.yaml", ref())
        g = guide()
        g.update(mpn="X1", guidelines=[])
        g["sections"][1]["ids"] = ["g1"]
        g["documents"][1].update(status="used", sha256="1" * 64)  # ref.yaml에 없는 문서
        g["sections"].append({"doc": "an", "title": "Intro", "page": 1, "end": 1, "verdict": "none"})
        write(d, "guide.yaml", g)
        self.assertEqual(ds_guide.lint(d), ([], [NO_PDF, NO_PDF.replace("ds", "an", 1)]))
        pdf = self.tmp / "an.pdf"
        make_pdf(pdf, ("Intro", "Other"))
        g["documents"][1]["sha256"] = hashlib.sha256(pdf.read_bytes()).hexdigest()
        g["sections"].append({"doc": "an", "title": "Other", "page": 2, "end": 2, "verdict": "none"})
        write(d, "guide.yaml", g)
        self.assertEqual(ds_guide.lint(d, {"an": pdf}), ([], [NO_PDF]))  # ref.yaml에 없는 문서의 PDF도 guide.yaml로 확인
        g["guidelines"] = copy.deepcopy(guide()["guidelines"])
        write(d, "guide.yaml", g)
        self.has(ds_guide.lint(d)[0], "지침이 두 곳")

    def test_pdf(self):
        pdf = self.tmp / "d.pdf"
        make_pdf(pdf)
        sha = lambda g: g["documents"][0].update(sha256=hashlib.sha256(pdf.read_bytes()).hexdigest())
        pdfs = {"ds": pdf}
        self.assertEqual(self.lint(sha, pdfs=pdfs), ([], []))
        self.has(self.lint(pdfs=pdfs)[0], "ds", "sha256")
        self.has(self.lint(lambda g: (sha(g), g["sections"].pop(0)), pdfs=pdfs)[0], "판정 빠진 절", "Overview")
        self.has(self.lint(lambda g: (sha(g), g["guidelines"][0]["source"].update(quote="not in the page")),
                           pdfs=pdfs)[0], "quote가 ds p.2에 없음")
        make_pdf(pdf, ("Overview", "Layout Guidelines", "Overview"))  # 같은 제목이 둘이면 판정도 둘
        self.has(self.lint(sha, pdfs=pdfs)[0], "판정 빠진 절", "Overview")

    def test_scanned_pdf(self):
        pdf = self.tmp / "s.pdf"
        make_pdf(pdf, ())
        g = guide()
        g["documents"][0]["sha256"] = hashlib.sha256(pdf.read_bytes()).hexdigest()
        g.update(sections=[], guidelines=[], figures=[], outline={"ds": "none"})
        write(self.d, "guide.yaml", g)
        problems, warnings = ds_guide.lint(self.d, {"ds": pdf})
        self.assertEqual(problems, [])
        self.assertEqual(len(warnings), 1, warnings)
        self.has(warnings, "ds", "절 목록 없음")

    def test_cli(self):
        run = lambda *a: subprocess.run([sys.executable, str(SCRIPT), "lint", *map(str, a)], capture_output=True,
                                        text=True, encoding="utf-8")
        write(self.d, "guide.yaml", guide())
        r = run(self.d)
        self.assertEqual((r.returncode, r.stdout.strip()), (0, f"문제 없음\n경고: {NO_PDF}"), r.stderr)
        r = run(self.d, "--strict")
        self.assertEqual((r.returncode, r.stdout.strip()), (1, NO_PDF), r.stderr)
        g = guide()
        g["sections"] = []
        write(self.d, "guide.yaml", g)
        r = run(self.d)
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("절 판정 없음", r.stdout)
        self.assertEqual(run(self.tmp / "nope").returncode, 2)


SENTENCE = "Place the input capacitor close to IN and keep the loop short."


class DiffTest(unittest.TestCase):
    PAGES = {("ds", 1): SENTENCE, ("ds", 2): SENTENCE, ("an", 1): SENTENCE}

    def g(self, gid, quote=SENTENCE, doc="ds", page=1, **kw):
        return {"id": gid, "text": "t", "class": "signal", "stage": ["place"], "check": {"kind": "near", "max": 2.0},
                "source": {"doc": doc, "page": page, "quote": quote}, **kw}

    def diff(self, mine, codex, **want):
        got = ds_guide.diff(mine, codex, lambda doc, page: self.PAGES[doc, page])
        self.assertEqual(got, {"pairs": [], "multi": [], "only_mine": [], "only_codex": [], "unlocated": [], **want})

    def pair(self, *differ):
        return [{"mine": "a", "codex": "x", "differ": list(differ)}]

    def test_pair_by_position(self):
        # 길이·대소문자·공백이 달라도 같은 자리면 짝. stage는 순서를 보지 않는다
        self.diff([self.g("a", stage=["place", "route"])],
                  [self.g("x", "input  capacitor\nCLOSE to in", stage=["route", "place"])], pairs=self.pair())

    def test_only(self):
        self.diff([self.g("a", "Place the input capacitor")], [self.g("x", "keep the loop short")],
                  only_mine=["a"], only_codex=["x"])

    def test_multi(self):
        two = [self.g("x", "input capacitor close to IN"), self.g("y", "keep the loop short")]
        self.diff([self.g("a")], two, multi=[{"mine": ["a"], "codex": ["x", "y"]}])
        self.diff(two, [self.g("a")], multi=[{"mine": ["x", "y"], "codex": ["a"]}])
        # 한 자리에 같은 쪽 지침이 둘이면 상대가 없어도 multi
        self.diff([self.g("a"), self.g("b")], [], multi=[{"mine": ["a", "b"], "codex": []}])

    def test_repeated_quote(self):
        # 같은 문구가 쪽에 두 번이면(핀 A·핀 B 설명) 어느 자리인지 모른다. pairs로 확정하지 않는다
        self.PAGES = {("ds", 1): f"Pin A: {SENTENCE} Pin B: {SENTENCE}"}
        multi = [{"mine": ["a"], "codex": ["x"]}]
        self.diff([self.g("a")], [self.g("x")], multi=multi)
        for mine, codex in ((self.g("a", "Pin A: Place"), self.g("x", "Place")),
                            (self.g("a", "Place"), self.g("x", "Pin A: Place"))):
            self.diff([mine], [codex], multi=multi)  # 한쪽 인용만 반복이어도 같다

    def test_differ(self):
        self.diff([self.g("a")], [self.g("x", check={"kind": "near", "max": 5.0})], pairs=self.pair("check.max"))
        self.diff([self.g("a")], [self.g("x", stage=["route"], check={"kind": "width"}, **{"class": "power"})],
                  pairs=self.pair("stage", "check.kind", "check.max", "class"))

    def test_unlocated(self):
        bad = [self.g("x", "not in the page"), self.g("y", ""), self.g("z", page=0), self.g("w", doc="nope"),
               {"id": "v"}]
        self.diff([self.g("a")], bad, only_mine=["a"],
                  unlocated=[{"side": "codex", "id": i} for i in "xyzwv"])

    def test_other_doc_or_page(self):
        for kw in ({"page": 2}, {"doc": "an"}):
            self.diff([self.g("a")], [self.g("x", **kw)], only_mine=["a"], only_codex=["x"])


class DiffCliTest(Base):
    def test_cli(self):
        pdf = self.tmp / "d.pdf"
        make_pdf(pdf)
        write(self.d, "guide.yaml", guide())
        codex = self.tmp / "codex_guide.yaml"
        out = self.tmp / "guide_diff.json"
        run = lambda *a: subprocess.run([sys.executable, str(SCRIPT), "diff", str(self.d), str(codex), *map(str, a)],
                                        capture_output=True, text=True, encoding="utf-8")
        codex.write_text(yaml.safe_dump({"guidelines": guide()["guidelines"]}, allow_unicode=True), encoding="utf-8")
        r = run("--pdf", f"ds={pdf}", "-o", out)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["pairs"],
                         [{"mine": "cap", "codex": "cap", "differ": []}])
        r = run()  # PDF가 없으면 자리를 못 찾는다
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertEqual(len(json.loads(r.stdout)["unlocated"]), 2)
        self.assertEqual(run("--pdf", f"ds={self.tmp / 'none.pdf'}").returncode, 2)
        for bad in ("[]", "guidelines: [1]", "guidelines: {", "{}"):
            codex.write_text(bad, encoding="utf-8")
            self.assertEqual(run("--pdf", f"ds={pdf}").returncode, 2, bad)


if __name__ == "__main__":
    unittest.main()
