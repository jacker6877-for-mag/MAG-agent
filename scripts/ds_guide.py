"""묶음의 guide.yaml(문서 목록·절 판정·지침) 검사. 형식: shared/ds/README.md.
사용: python scripts/ds_guide.py lint <shared/ds/mpn> [--pdf 문서id=pdf경로]...
--pdf를 주면 sha256, 지침 quote가 그 쪽에 있는지, 그 문서의 절이 모두 판정됐는지도 본다.
종료 코드: 0 = 문제 없음(경고가 있어도 0), 1 = 문제, 2 = 사용법·폴더 없음."""
import argparse
import re
import sys
from collections import Counter
from pathlib import Path

import yaml

try:
    from scripts import ds_ref, ds_figure, spice_model as sm
except ImportError:  # python scripts/ds_guide.py 로 직접 실행
    import ds_ref
    import ds_figure
    import spice_model as sm

DOC_KINDS = ("datasheet", "app_note", "evm_guide", "design_guide", "other")
STATUSES = ("used", "not_relevant", "blocked")
OUTLINES = ("bookmarks", "toc", "font", "none")
LAYOUT = re.compile(r"layout|pcb|board", re.I)
CLOSED = re.compile(r"\d{4}-\d{2}-\d{2} 사용자: 없이 진행")  # blocked 문서를 닫는 사용자 답
READ_ERRORS = (OSError, yaml.YAMLError, UnicodeDecodeError, AttributeError)


def lint(ds_dir, pdfs=None):
    """(문제 목록, 경고 목록). pdfs = {문서 id: pdf 경로}. 지침 형식·quote는 ds_ref.lint가 본다."""
    d, pdfs = Path(ds_dir), pdfs or {}
    try:
        g = ds_ref._load(d / "guide.yaml")
    except (OSError, yaml.YAMLError, UnicodeDecodeError) as e:
        return [f"guide.yaml을 읽을 수 없음: {e}"], []
    if not isinstance(g, dict):
        return ["guide.yaml 최상위가 매핑이 아님"], []

    quoted = pdfs
    if (d / "ref.yaml").is_file():  # ds_ref.lint는 ref.yaml에 없는 문서의 --pdf를 문제로 본다
        try:
            known = [x.get("id") for x in ds_ref._dicts(ds_ref._load(d / "ref.yaml").get("documents"))]
        except READ_ERRORS:
            known = []
        quoted = {k: v for k, v in pdfs.items() if k in known}
    out, warn = ds_ref.lint(d, quoted), []

    def entries(key):
        v = g.get(key, [])
        if not isinstance(v, list):
            out.append(f"guide: {key}가 목록이 아님")
            return []
        out.extend(f"guide: {key}[{n}]가 매핑이 아님" for n, x in enumerate(v) if not isinstance(x, dict))
        return [(n, x) for n, x in enumerate(v) if isinstance(x, dict)]

    if str(g.get("mpn")) != d.name:
        out.append(f"guide: mpn {g.get('mpn')!r}이 폴더 이름 {d.name!r}과 다름")
    if not ds_ref.DATE.match(str(g.get("date"))):
        out.append(f"guide: date가 YYYY-MM-DD가 아님: {g.get('date')!r}")
    if g.get("guidelines") and (d / "ref.yaml").is_file():
        out.append("guide: 지침이 두 곳에 있음 (ref.yaml이 있는 품번의 guidelines는 ref.yaml에만)")

    docs = {}
    for n, x in entries("documents"):
        did = x.get("id")
        tag = f"documents[{n}]" if sm._blank(did) else did
        if sm._blank(did):
            out.append(f"guide: {tag}에 id 없음")
        elif did in docs:
            out.append(f"guide: documents id 중복: {did}")
        else:
            docs[did] = x
        out.extend(f"guide: {tag}.{k}가 비었음" for k in ("title", "url", "why") if sm._blank(x.get(k)))
        if x.get("kind") not in DOC_KINDS:
            out.append(f"guide: {tag}.kind가 {'|'.join(DOC_KINDS)}이 아님: {x.get('kind')!r}")
        if x.get("status") not in STATUSES:
            out.append(f"guide: {tag}.status가 {'|'.join(STATUSES)}이 아님: {x.get('status')!r}")
        if x.get("status") == "used" and not ds_ref.SHA.match(str(x.get("sha256"))):
            out.append(f"guide: {tag}.sha256이 64자 16진수가 아님 (used 문서)")
        if x.get("status") == "blocked":
            tried = x.get("tried")
            if not (isinstance(tried, list) and tried and all(
                    isinstance(t, dict) and not sm._blank(t.get("where")) and not sm._blank(t.get("result")) for t in tried)):
                out.append(f"guide: {tag}.tried가 비었거나 {{where, result}} 목록이 아님 (blocked 문서)")
            if not CLOSED.match(str(x.get("user"))):
                out.append(f"guide: {tag}는 blocked인데 사용자 답 없음 (user: \"<날짜> 사용자: 없이 진행\")")
    if not g.get("documents"):
        out.append("guide: documents가 비었음")

    try:
        listed = [x.get("id") for x in ds_ref.guidelines(d)]
    except READ_ERRORS:  # 원인은 ds_ref.lint가 알렸다
        listed = []
    judged = {}  # doc -> 판정한 절 제목(정규화)의 개수
    for n, s in entries("sections"):
        did, title, verdict = s.get("doc"), s.get("title"), s.get("verdict")
        tag = f"sections[{n}] {title!r}"
        if did not in docs:
            out.append(f"guide: {tag}: doc가 documents에 없음: {did!r}")
        else:
            judged.setdefault(did, Counter())[ds_ref._squash(title)] += 1
        if sm._blank(title):
            out.append(f"guide: {tag}: title이 비었음")
        if not (sm._page_ok(s.get("page")) and sm._page_ok(s.get("end")) and s["page"] <= s["end"]):
            out.append(f"guide: {tag}: page·end가 1 이상의 정수(page ≤ end)가 아님")
        if verdict not in ("guidelines", "none"):
            out.append(f"guide: {tag}: verdict가 guidelines|none이 아님: {verdict!r}")
        if verdict == "none" and LAYOUT.search(str(title)):
            out.append(f"guide: {tag}: Layout 절이 없음 판정")
        if verdict == "guidelines":
            ids = s.get("ids")
            if not (isinstance(ids, list) and ids):
                out.append(f"guide: {tag}: 없는 지침 id (ids가 비었음)")
            else:
                out.extend(f"guide: {tag}: 없는 지침 id: {i!r}" for i in ids if i not in listed)

    outline = g.get("outline", {})
    if not isinstance(outline, dict):
        out.append("guide: outline이 매핑이 아님")
        outline = {}
    out.extend(f"guide: outline.{k}가 {'|'.join(OUTLINES)}이 아님: {v!r}" for k, v in outline.items() if v not in OUTLINES)
    no_outline = "{}: 절 목록 없음 (쪽 단위로 판독)".format
    used = [did for did, x in docs.items() if x.get("status") == "used"]
    for did in used:
        if outline.get(did) == "none":
            warn.append(no_outline(did))
        elif did not in judged:
            out.append(f"guide: {did}: 절 판정 없음")

    ds_ref._pdf_problems(docs, pdfs, [], out, "guide")
    for did in used:
        if did not in pdfs or not Path(pdfs[did]).is_file():
            continue
        try:
            found = ds_figure.outline(pdfs[did])
        except (OSError, RuntimeError, ValueError) as e:
            out.append(f"--pdf {did}: 절 목록을 뽑을 수 없음: {e}")
            continue
        if found["source"] == "none":
            warn.append(no_outline(did))
        left = Counter(judged.get(did))
        for s in found["sections"]:
            key = ds_ref._squash(s["title"])
            if left[key]:
                left[key] -= 1
            else:
                out.append(f"guide: {did}: 판정 빠진 절: {s['title']!r} (p.{s['page']})")

    for n, x in entries("figures"):
        box = x.get("box")
        if not (isinstance(box, list) and len(box) == 4 and all(sm._num(v) for v in box)):
            out.append(f"guide: figures {x.get('id', n)}: box가 숫자 4개가 아님: {box!r}")
    return list(dict.fromkeys(out)), list(dict.fromkeys(warn))


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("lint", help="guide.yaml 검사")
    s.add_argument("ds_dir", type=Path)
    s.add_argument("--pdf", action="append", default=[], metavar="ID=PDF")
    a = ap.parse_args(argv)
    pdfs = dict(x.split("=", 1) for x in a.pdf if "=" in x)
    if len(pdfs) != len(a.pdf):
        ap.error("--pdf는 id=경로 형식")
    if not a.ds_dir.is_dir():
        print(f"폴더가 아님: {a.ds_dir}")
        return 2
    problems, warnings = lint(a.ds_dir, pdfs)
    print("\n".join(problems) if problems else "문제 없음")
    for w in warnings:
        print(f"경고: {w}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
