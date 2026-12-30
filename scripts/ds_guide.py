"""묶음의 guide.yaml(문서 목록·절 판정·지침) 검사와 지침 대조. 형식: shared/ds/README.md.
사용: python scripts/ds_guide.py lint <shared/ds/mpn> [--pdf 문서id=pdf경로]... [--strict]
      python scripts/ds_guide.py diff <shared/ds/mpn> <codex_guide.yaml> --pdf 문서id=pdf경로... [-o out.json]
diff는 두 지침 목록을 원문 위치(문서·쪽·인용문 구간)로 짝짓는다. 짝이 모두 같으면 0, 아니면 1, 입력 오류는 2.
--pdf를 주면 sha256, 지침 quote가 그 쪽에 있는지, 그 문서의 절이 모두 판정됐는지도 본다.
used 문서에 --pdf가 없으면 경고, --strict면 문제.
종료 코드: 0 = 문제 없음(경고가 있어도 0), 1 = 문제, 2 = 사용법·폴더 없음."""
import argparse
import json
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
NO_GUIDE = re.compile(r"\d{4}-\d{2}-\d{2} 사용자: 지침 없음 확인")  # Layout 제목 절의 none을 닫는 사용자 답 (전체 일치)
READ_ERRORS = (OSError, yaml.YAMLError, UnicodeDecodeError, AttributeError)


def lint(ds_dir, pdfs=None, strict=False):
    """(문제 목록, 경고 목록). pdfs = {문서 id: pdf 경로}. 지침 형식·quote는 ds_ref.lint가 본다.
    strict면 PDF를 주지 않은 used 문서도 문제."""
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
        if verdict == "none" and LAYOUT.search(str(title)) and not NO_GUIDE.fullmatch(str(s.get("user"))):
            out.append(f"guide: {tag}: Layout 절이 없음 판정 (사용자 확인 없음)")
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
        if did not in pdfs:
            (out if strict else warn).append(f"{did}: PDF 없음 — sha256·인용문·절 누락을 보지 않음")
            continue
        if not Path(pdfs[did]).is_file():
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


def diff(mine, codex, page_text):
    """지침 목록 둘을 원문 위치로 짝짓는다. page_text(doc, page) = 그 쪽 글.
    같은 문서·쪽에서 인용문 구간이 겹치면 한 묶음: 내 것 1 + Codex 1이면 pairs, 혼자면 only_*, 그 밖은 multi.
    쪽에 두 번 이상 나오는 인용문은 자리를 정할 수 없으므로 그 묶음은 pairs 대신 multi."""
    res = {"pairs": [], "multi": [], "only_mine": [], "only_codex": [], "unlocated": []}
    spots, texts = [], {}  # (side, 지침, (doc, page), 시작, 끝, 반복)
    for side, items in (("mine", mine), ("codex", codex)):
        for g in items:
            src = g.get("source")
            src = src if isinstance(src, dict) else {}
            doc, page = src.get("doc"), src.get("page")
            quote = "" if sm._blank(src.get("quote")) else ds_ref._squash(src["quote"])
            at = -1
            if quote and isinstance(doc, str) and sm._page_ok(page):
                try:
                    if (doc, page) not in texts:
                        texts[doc, page] = ds_ref._squash(page_text(doc, page))
                    at = texts[doc, page].find(quote)
                except (KeyError, IndexError, ValueError, RuntimeError, OSError):
                    pass
            if at < 0:
                res["unlocated"].append({"side": side, "id": g.get("id")})
            else:
                twice = texts[doc, page].find(quote, at + 1) >= 0
                spots.append((side, g, (doc, page), at, at + len(quote), twice))

    groups = []
    for spot in spots:
        hit = [grp for grp in groups if any(spot[2] == o[2] and spot[3] < o[4] and o[3] < spot[4] for o in grp)]
        groups = [grp for grp in groups if grp not in hit] + [sum(hit, []) + [spot]]

    def fields(g):
        c = g.get("check") if isinstance(g.get("check"), dict) else {}
        stage = g.get("stage") or []
        return {"stage": sorted(map(str, stage)) if isinstance(stage, list) else stage,
                "check.kind": c.get("kind"), "check.max": c.get("max"), "class": g.get("class")}

    for grp in groups:
        a, b = ([x[1] for x in grp if x[0] == side] for side in ("mine", "codex"))
        if len(grp) == 1:
            res["only_mine" if a else "only_codex"].append(grp[0][1].get("id"))
        elif len(a) == len(b) == 1 and not any(x[5] for x in grp):
            x, y = fields(a[0]), fields(b[0])
            res["pairs"].append({"mine": a[0].get("id"), "codex": b[0].get("id"),
                                 "differ": [k for k in x if x[k] != y[k]]})
        else:
            res["multi"].append({"mine": [g.get("id") for g in a], "codex": [g.get("id") for g in b]})
    return res


def _run_diff(ap, a, pdfs):
    missing = [p for p in pdfs.values() if not Path(p).is_file()]
    if missing:
        ap.error(f"--pdf 파일이 없음: {', '.join(missing)}")
    try:
        mine = ds_ref.guidelines(a.ds_dir)
        codex = ds_ref._load(a.codex)
    except READ_ERRORS as e:
        ap.error(f"지침을 읽을 수 없음: {e}")
    codex = codex.get("guidelines") if isinstance(codex, dict) else None
    if not (isinstance(codex, list) and all(isinstance(g, dict) for g in codex)):
        ap.error(f"{a.codex}: {{guidelines: [매핑, ...]}} 형식이 아님")
    res = diff(mine, codex, lambda doc, page: ds_figure.text(pdfs[doc], page))
    out = json.dumps(res, ensure_ascii=False, indent=1)
    if a.out:
        a.out.write_text(out, encoding="utf-8")
    else:
        print(out)
    differ = any(p["differ"] for p in res["pairs"])
    return 1 if differ or any(res[k] for k in ("multi", "only_mine", "only_codex", "unlocated")) else 0


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("lint", help="guide.yaml 검사")
    c = sub.add_parser("diff", help="Codex 지침 목록과 원문 위치로 대조")
    for x in (s, c):
        x.add_argument("ds_dir", type=Path)
        if x is c:
            x.add_argument("codex", type=Path)
        x.add_argument("--pdf", action="append", default=[], metavar="ID=PDF")
    s.add_argument("--strict", action="store_true", help="used 문서에 --pdf가 없으면 문제")
    c.add_argument("-o", "--out", type=Path)
    a = ap.parse_args(argv)
    pdfs = dict(x.split("=", 1) for x in a.pdf if "=" in x)
    if len(pdfs) != len(a.pdf):
        ap.error("--pdf는 id=경로 형식")
    if not a.ds_dir.is_dir():
        print(f"폴더가 아님: {a.ds_dir}")
        return 2
    if a.cmd == "diff":
        return _run_diff(ap, a, pdfs)
    problems, warnings = lint(a.ds_dir, pdfs, a.strict)
    print("\n".join(problems) if problems else "문제 없음")
    for w in warnings:
        print(f"경고: {w}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
