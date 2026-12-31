"""근거 묶음(shared/ds/<mpn>/ref.yaml, extract.yaml)과 회로 쪽 계산 검사(calc.yaml) 도구.
사용: python scripts/ds_ref.py lint <shared/ds/mpn> [--pdf 문서id=pdf경로]... [--strict] [--library]
      python scripts/ds_ref.py lint shared/guide --library
      python scripts/ds_ref.py calc <calc.yaml> --ds <shared/ds 루트> [--json]
      python scripts/ds_ref.py diff <shared/ds/mpn> <mpn.codex_ref.yaml>
      python scripts/ds_ref.py constraints --blocks <blocks.yaml> --fp <footprints.json> [--ds <shared/ds 루트>] [--stage place,route] [--json]
      python scripts/ds_ref.py find <품번 또는 주제> [--stage sch|mech|place|route]
lint: 형식 검사. --pdf를 주면 sha256과, 그 문서를 가리키는 quote가 그 쪽 글자에 있는지도 대조한다.
      --strict면 대조하지 못한 quote가 있는 것도 문제로 본다.
      --library는 공개 라이브러리로 내보내기 전 검사(글 안의 프로젝트 경로).
      폴더에 library.yaml이 있으면 지식 폴더(shared/guide)로 보고 금지 파일과 notes/의 인용 길이를 본다.
calc: 식(R4)과 숫자로 적은 정격(R1)을 다시 판정해 적힌 값·판정과 대조하고, ref가 실제로 있는지,
      전형 회로 조건 밖의 R2 통과에 받침 항목이 있는지 본다. 쓰는 묶음마다 lint를 돌린다.
diff: Codex가 같은 PDF에서 따로 읽은 값과 묶음의 수치·단위·핀 이름을 대조한다 (종료 1 = 불일치·미추출 있음).
constraints: 보드 부품의 지침이 blocks.yaml의 constraints에 묶였는지, 제약의 kind·max_mm·why가 지침과 같은지 본다 (종료 1 = 빠진·낡은·묶음에 없는·어긋난 제약).
find: 근거 묶음·일반 지식(shared/guide)·규칙(rules)·공정 한계(shared/pcb)에서 찾아 종류·id·한 줄 요약·파일:줄을 낸다. 없는 것은 none 줄.
종료 코드: 0 = 정상(위반·근거 없음 판정이 있어도 0), 1 = 형식·대조 문제, 2 = 사용법·파일 없음.
"""
import argparse
import ast
import hashlib
import json
import math
import re
import sys
import unicodedata
from pathlib import Path

import yaml

try:
    from scripts import spice_model as sm, ds_figure
except ImportError:  # python scripts/ds_ref.py 로 직접 실행
    import spice_model as sm
    import ds_figure

KINDS = ("datasheet", "app_note", "evm", "other")
BASES = ("R1", "R2", "R3", "R4", "R5")
VERDICTS = ("pass", "violation", "no_basis", "info")
FLAGS = ("typ", "unchecked")
# 공유 라이브러리 두 폴더의 위치(설계 5.6-5). 별도 저장소로 옮기면 여기만 바꾼다
REPO = Path(__file__).resolve().parent.parent
DS_ROOT = REPO / "shared" / "ds"
GUIDE_ROOT = REPO / "shared" / "guide"
NAME_KINDS = {"circuit": (), "min": ("unchecked",), "max": ("unchecked",),
              "typ": ("typ", "unchecked"), "curve": ("typ", "unchecked")}
QUOTE_MAX = 80
NOTE_QUOTE_MAX = 300  # 지식 폴더 notes/
STAGES = ("sch", "mech", "place", "route")
CHECK_KINDS = ("near", "same_side", "order", "width", "plane", "via", "keepout", "area", "figure", "manual")
# 공유 라이브러리 틀(설계 문서 5.6): 저작물·프로젝트 정보를 두지 않는다
LIB_FORBIDDEN = (".pdf", ".png", ".jpg", ".step", ".stp", ".wrl")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}$")
SHA = re.compile(r"[0-9a-fA-F]{64}$")
R1_NUMS = ("observed_max", "observed_min")
R4_KEYS = ("names", "expr", "compare", "limit", "value", "limit_value")
R1_TABLES = ("abs_max", "recommended")


def _pow10(x):
    return sm._num(x) and x > 0 and abs(math.log10(x) - round(math.log10(x))) <= 1e-9


def _hand_constant(*exprs):
    """식에 0과 10의 거듭제곱이 아닌 숫자 상수가 있는지."""
    for e in exprs:
        try:
            nodes = ast.walk(ast.parse(e, mode="eval")) if isinstance(e, str) else ()
        except (SyntaxError, RecursionError, MemoryError):
            continue
        if any(isinstance(n, ast.Constant) and sm._num(n.value) and n.value != 0 and not _pow10(n.value)
               for n in nodes):
            return True
    return False


def _unit(u):
    return "".join(str(u).replace("\u00b5", "\u03bc").split())


def _load(path):
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


HYPHENS = re.compile("[\u2010\u2011\u00ad\u2013\u2212]")


def _squash(s):
    s = HYPHENS.sub("-", unicodedata.normalize("NFKC", str(s)))
    s = re.sub(r"(?<=[^\W\d_])-\s+", "-", s)  # 글자 바로 뒤 하이픈의 줄바꿈만 잇는다 (junction-to- ambient)
    return " ".join(s.split()).lower()


def _num_in(v, q):
    """수 v가 정규화한 quote q에 있는지. 양수는 숫자 경계, 단 붙은 -의 앞이 글자·숫자가 아니면(부호) 불일치.
    음수는 - 뒤 공백 0~1개 다음에 본다. 한계: 음수는 범위 "3.3v-5v"에도 맞고, 양수는 "2.5 -5.5"의 5.5에 안 맞는다."""
    head = r"- ?" if v < 0 else r"(?<![\d.])(?<!\W-)(?<!^-)"
    return re.search(head + re.escape(f"{abs(v):g}") + r"(?:\.0+)?(?!\d|\.\d)", q) is not None


# ---- lint ----

def _quote_problems(tag, q):
    if sm._blank(q):
        return [f"{tag}: quote가 비었음"]
    return [f"{tag}: quote가 {QUOTE_MAX}자를 넘음 ({len(q)}자)"] if len(q) > QUOTE_MAX else []


def _stage_problems(tag, g):
    """지침의 stage·check 칸(둘 다 선택)."""
    out = []
    stage = g.get("stage", [])
    if not isinstance(stage, list):
        out.append(f"{tag}.stage가 목록이 아님: {stage!r}")
        stage = []
    out += [f"{tag}.stage가 목록 밖: {s!r}" for s in stage if s not in STAGES]
    if "check" not in g:
        if any(s in ("place", "route", "mech") for s in stage):
            out.append(f"{tag}에 check 없음 (stage에 place·route·mech가 있음)")
        return out
    c = g["check"]
    if not isinstance(c, dict):
        return out + [f"{tag}.check가 매핑이 아님: {c!r}"]
    if c.get("kind") not in CHECK_KINDS:
        out.append(f"{tag}.check.kind가 목록 밖: {c.get('kind')!r}")
    if c.get("kind") in ("near", "same_side"):
        out += [f"{tag}.check.{k} 없음 (비어 있지 않은 목록)" for k in ("part_role", "pin")
                if not (isinstance(c.get(k), list) and c[k])]
    if c.get("kind") == "manual" and sm._blank(c.get("why")):
        out.append(f"{tag}.check.why 없음")
    if "max" in c and not sm._num(c["max"]):
        out.append(f"{tag}.check.max가 유한한 수가 아님: {c['max']!r}")
    return out


def guidelines(ds_dir):
    """묶음의 지침. ref.yaml이 있으면 그것만, 없으면 guide.yaml의 guidelines(ref.yaml 없는 품번)."""
    d = Path(ds_dir)
    f = d / "ref.yaml" if (d / "ref.yaml").is_file() else d / "guide.yaml"
    return _dicts(_load(f).get("guidelines")) if f.is_file() else []


def _guideline_problems(gl, src, out, where):
    """지침 목록의 형식. where = 문제 앞에 붙일 파일 이름(ref|guide)."""
    ids = set()
    for n, g in enumerate(gl):
        tag = f"guidelines[{n}]"
        if not isinstance(g, dict):
            out.append(f"{where}: {tag}가 매핑이 아님")
            continue
        if sm._blank(g.get("id")):
            out.append(f"{where}: {tag}에 id 없음")
        else:
            if g["id"] in ids:
                out.append(f"{where}: guidelines id 중복: {g['id']}")
            ids.add(g["id"])
            tag = g["id"]
        if g.get("class") not in sm.CLASSES:
            out.append(f"{where}: {tag}.class가 목록 밖: {g.get('class')!r}")
        if sm._blank(g.get("text")):
            out.append(f"{where}: {tag}.text가 비었음")
        vals = [g[k] for k in sm.VALS if k in g]
        for k in sm.VALS:
            if k in g and not sm._num(g[k]):
                out.append(f"{where}: {tag}.{k}가 유한한 수가 아님: {g[k]!r}")
        if vals and sm._blank(g.get("unit")):
            out.append(f"{where}: {tag}.unit이 비었음")
        out += _stage_problems(f"{where}: {tag}", g)
        s = g.get("source")
        if not isinstance(s, dict):
            out.append(f"{where}: {tag}.source가 없음")
            continue
        src(f"{where}: {tag}.source", s.get("doc"), s.get("page"), s.get("quote"), vals)


def _path_problems(d):
    """폴더의 글 파일 안에 있는 프로젝트 경로. 웹 주소의 /projects/(제조사 문서)는 프로젝트 경로가 아니다."""
    return [f"{f.relative_to(d).as_posix()}:{n}: 프로젝트 경로가 들어 있음 (projects/)"
            for f in sorted(d.rglob("*")) if f.suffix.lower() in (".md", ".yaml")
            for n, line in _numbered(f)
            if "projects/" in re.sub(r"https?://[^\s|)>\"']+", "", line).replace("\\", "/")]


def _note_quotes(d):
    """notes/의 인용 (파일:줄, 글). 인용은 한 줄의 첫 큰따옴표부터 마지막 큰따옴표까지."""
    return [(f"notes/{f.name}:{n}", m[1]) for f in sorted((d / "notes").glob("*.md"))
            for n, line in _numbered(f) if (m := re.search('"(.*)"', line))]


def lint(ds_dir, pdfs=None, stats=None, strict=False, library=False):
    """문제 목록. pdfs = {문서 id: pdf 경로}. stats가 dict면 stats["unverified"]에 대조하지 못한 quote 수.
    strict면 대조하지 못한 quote가 있는 것도 문제. library면 글 안의 프로젝트 경로도 문제.
    library.yaml이 있는 폴더(지식 폴더)는 금지 파일·notes/의 인용 길이·프로젝트 경로만 본다.
    ref.yaml·extract.yaml 없이 guide.yaml만 있는 묶음은 그 지침과 quote만 본다(나머지는 ds_guide.py lint)."""
    d = Path(ds_dir)
    pdfs = pdfs or {}
    out = [f"라이브러리에 둘 수 없는 파일: {p.relative_to(d).as_posix()}"
           for p in sorted(d.rglob("*")) if p.suffix.lower() in LIB_FORBIDDEN]
    if library:  # 공개 라이브러리로 내보낼 때만
        out += _path_problems(d)
    if (d / "library.yaml").is_file():
        found = _note_quotes(d)
        if stats is not None:
            stats["unverified"] = len(found)
        return out + [f"{at}: 인용이 {NOTE_QUOTE_MAX}자를 넘음 ({len(q)}자)" for at, q in found if len(q) > NOTE_QUOTE_MAX]
    docs, quotes = {}, []  # quotes: (태그, doc, page, quote, 숫자 목록)

    def need_doc(tag, k, v):
        if v is not None and v not in docs:
            out.append(f"{tag}: {k}가 documents에 없음: {v!r}")

    def src(tag, doc, page, quote, vals=()):
        need_doc(tag, "doc", doc)
        if not sm._page_ok(page):
            out.append(f"{tag}: page가 1 이상의 정수가 아님: {page!r}")
        out.extend(_quote_problems(tag, quote))
        if isinstance(quote, str) and doc in docs and sm._page_ok(page):
            quotes.append((tag, doc, page, quote, [v for v in vals if sm._num(v)]))

    def finish(where):
        for tag, _, _, quote, nums in quotes:  # 형식 검사: PDF 없이도 수치가 quote에 숫자 경계로 있어야 함
            out.extend(f"{tag}: 수치가 quote에 없음: {v:g}" for v in nums if not _num_in(v, _squash(quote)))
        if pdfs:
            _pdf_problems(docs, pdfs, quotes, out, where)
        unverified = sum(1 for q in quotes if q[1] not in pdfs)
        if strict and unverified:
            out.append(f"미확인 quote {unverified}개 (--strict)")
        if stats is not None:
            stats["unverified"] = unverified
        return out

    if (d / "guide.yaml").is_file() and not any((d / n).exists() for n in ("ref.yaml", "extract.yaml")):
        try:
            g = _load(d / "guide.yaml")
        except (OSError, yaml.YAMLError, UnicodeDecodeError) as e:
            return out + [f"guide.yaml을 읽을 수 없음: {e}"]
        if not isinstance(g, dict):
            return out + ["guide.yaml 최상위가 매핑이 아님"]
        docs.update((x["id"], x) for x in _dicts(g.get("documents")) if not sm._blank(x.get("id")))
        gl = g.get("guidelines", [])
        if not isinstance(gl, list):
            out.append("guide: guidelines가 목록이 아님")
            gl = []
        _guideline_problems(gl, src, out, "guide")
        return finish("guide")

    try:
        ex = _load(d / "extract.yaml")
    except (OSError, yaml.YAMLError, UnicodeDecodeError) as e:
        ex = None
        out.append(f"extract.yaml을 읽을 수 없음: {e}")
    if ex is not None:
        out += sm._extract_problems(ex)[0]
        if isinstance(ex, dict) and not sm._blank(ex.get("mpn")) and str(ex["mpn"]) != d.name:
            out.append(f"extract: mpn {ex['mpn']!r}이 폴더 이름 {d.name!r}과 다름")
    try:
        ref = _load(d / "ref.yaml")
    except (OSError, yaml.YAMLError, UnicodeDecodeError) as e:
        return out + [f"ref.yaml을 읽을 수 없음: {e}"]
    if not isinstance(ref, dict):
        return out + ["ref.yaml 최상위가 매핑이 아님"]
    if sm._blank(ref.get("mpn")):
        out.append("ref: mpn 없음")
    elif str(ref["mpn"]) != d.name:
        out.append(f"ref: mpn {ref['mpn']!r}이 폴더 이름 {d.name!r}과 다름")
    if sm._blank(ref.get("searched")):
        out.append("ref: searched(응용 노트를 찾은 방법과 결과)가 비었음")

    dl = ref.get("documents")
    if not isinstance(dl, list):
        out.append("ref: documents가 목록이 아님")
        dl = []
    for n, x in enumerate(dl):
        tag = f"documents[{n}]"
        if not isinstance(x, dict):
            out.append(f"ref: {tag}가 매핑이 아님")
            continue
        if sm._blank(x.get("id")):
            out.append(f"ref: {tag}에 id 없음")
        elif x["id"] in docs:
            out.append(f"ref: documents id 중복: {x['id']}")
        else:
            docs[x["id"]] = x
            tag = x["id"]
        if x.get("kind") not in KINDS:
            out.append(f"ref: {tag}.kind가 {'|'.join(KINDS)}이 아님: {x.get('kind')!r}")
        if sm._blank(x.get("title")):
            out.append(f"ref: {tag}.title이 비었음")
        if not (isinstance(x.get("retrieved"), str) and DATE.match(x["retrieved"])):
            out.append(f"ref: {tag}.retrieved가 YYYY-MM-DD가 아님: {x.get('retrieved')!r}")
        if x.get("sha256") is not None and not (isinstance(x["sha256"], str) and SHA.match(x["sha256"])):
            out.append(f"ref: {tag}.sha256이 64자 16진수가 아님")
    if not any(x.get("kind") == "datasheet" for x in docs.values()):
        out.append("ref: datasheet 문서가 없음")

    def seq(tag, v):
        if not isinstance(v, list):
            out.append(f"ref: {tag}가 목록이 아님")
            return []
        return v

    tl, ids = seq("typical", ref.get("typical")), set()
    if not tl and sm._blank(ref.get("typical_none")):
        out.append("ref: typical이 비었는데 typical_none 사유가 없음")
    for n, t in enumerate(tl):
        tag = f"typical[{n}]"
        if not isinstance(t, dict):
            out.append(f"ref: {tag}가 매핑이 아님")
            continue
        if sm._blank(t.get("id")):
            out.append(f"ref: {tag}에 id 없음")
        else:
            if t["id"] in ids:
                out.append(f"ref: typical id 중복: {t['id']}")
            ids.add(t["id"])
            tag = t["id"]
        need_doc(f"ref: {tag}", "doc", t.get("doc"))
        if "conditions" in t:
            out += _conditions_problems(f"ref: {tag}.conditions", t["conditions"])
        if not (isinstance(t.get("conditions"), dict) and t["conditions"]) and sm._blank(t.get("conditions_none")):
            out.append(f"ref: {tag}에 conditions(비어 있지 않은 매핑)도 conditions_none(사유)도 없음")
        if sm._blank(t.get("figure")):
            out.append(f"ref: {tag}.figure가 비었음")
        if not sm._page_ok(t.get("page")):
            out.append(f"ref: {tag}.page가 1 이상의 정수가 아님: {t.get('page')!r}")
        for n2, p in enumerate(seq(f"{tag}.parts", t.get("parts"))):
            if not isinstance(p, dict) or sm._blank(p.get("name")):
                out.append(f"ref: {tag}.parts[{n2}]에 name 없음")
                continue
            if not isinstance(p.get("required"), bool):
                out.append(f"ref: {tag}.parts {p['name']}: required가 bool이 아님")
            if "value" in p and not sm._num(p["value"]):
                out.append(f"ref: {tag}.parts {p['name']}: value가 숫자가 아님")
            src(f"ref: {tag}.parts {p['name']}", t.get("doc"), t.get("page"), p.get("quote"), [p.get("value")])
        for n2, p in enumerate(seq(f"{tag}.pins", t.get("pins"))):
            if not isinstance(p, dict) or sm._blank(p.get("pin")) or sm._blank(p.get("connect")):
                out.append(f"ref: {tag}.pins[{n2}]에 pin·connect 없음")
                continue
            if not isinstance(p.get("conditions_apply", True), bool):
                out.append(f"ref: {tag}.pins {p['pin']}: conditions_apply가 bool이 아님")
            src(f"ref: {tag}.pins {p['pin']}", t.get("doc"), p.get("page"), p.get("quote"))

    _guideline_problems(seq("guidelines", ref.get("guidelines")), src, out, "ref")

    pm = ref.get("pinmap")
    if pm is not None and not isinstance(pm, list):
        out.append("ref: pinmap가 목록이 아님")
    nums_seen, ds_id = set(), next((i for i, x in docs.items() if x.get("kind") == "datasheet"), None)
    for n, x in enumerate(pm if isinstance(pm, list) else []):
        tag = f"ref: pinmap[{n}]"
        if not isinstance(x, dict) or not (isinstance(x.get("num"), str) and x["num"].strip()):
            out.append(f"{tag}: num이 글자가 아님 (따옴표로 감싼 핀 번호)")
            continue
        if x["num"] in nums_seen:
            out.append(f"{tag}: num 중복: {x['num']}")
        nums_seen.add(x["num"])
        if sm._blank(x.get("name")):
            out.append(f"{tag}: name이 비었음")
        if not sm._page_ok(x.get("page")):
            out.append(f"{tag}: page가 1 이상의 정수가 아님: {x.get('page')!r}")
        elif ds_id in pdfs and Path(pdfs[ds_id]).is_file():  # 데이터시트 PDF가 있으면 쪽이 문서 안에 있어야 함
            try:
                ds_figure.text(pdfs[ds_id], x["page"])
            except (IndexError, ValueError, RuntimeError, TypeError) as e:
                out.append(f"{tag}: {ds_id} p.{x['page']}을 읽을 수 없음: {e}")

    return finish("ref")


def _conditions_problems(tag, conds):
    if not isinstance(conds, dict):
        return [f"{tag}가 매핑 {{이름: {{min?, max?, unit}}}}이 아님 (글은 conditions_note에): {conds!r}"]
    out = []
    for nm, cd in conds.items():
        if not isinstance(cd, dict):
            out.append(f"{tag}.{nm}이 매핑이 아님")
            continue
        if not any(k in cd for k in ("min", "max")):
            out.append(f"{tag}.{nm}에 min·max가 없음")
        out += [f"{tag}.{nm}.{k}가 유한한 수가 아님: {cd[k]!r}" for k in ("min", "max") if k in cd and not sm._num(cd[k])]
        if sm._blank(cd.get("unit")):
            out.append(f"{tag}.{nm}.unit이 비었음")
    return out


def _pdf_problems(docs, pdfs, quotes, out, where="ref"):
    for did, path in pdfs.items():
        if did not in docs:
            out.append(f"--pdf {did}: documents에 없는 문서")
        elif not Path(path).is_file():
            out.append(f"--pdf {did}: 파일이 없음: {path}")
        elif str(docs[did].get("sha256", "")).lower() != (sha := hashlib.sha256(Path(path).read_bytes()).hexdigest()):
            out.append(f"{where}: {did}의 sha256이 PDF 파일과 다름 (PDF: {sha})")
    cache = {}
    for tag, doc, page, quote, nums in quotes:
        if doc not in pdfs or not Path(pdfs[doc]).is_file():
            continue
        try:
            if (doc, page) not in cache:
                cache[doc, page] = _squash(ds_figure.text(pdfs[doc], page))
        except (IndexError, ValueError, RuntimeError) as e:
            out.append(f"{tag}: {doc} p.{page}을 읽을 수 없음: {e}")
            continue
        q = _squash(quote)
        if q not in cache[doc, page]:
            out.append(f"{tag}: quote가 {doc} p.{page}에 없음: {quote!r}")


# ---- calc ----

def _close(a, b):
    return abs(a - b) <= 1e-9 if a == 0 or b == 0 else abs(a - b) <= 1e-3 * abs(b)


def merge_calc(base_path, delta_path, out_path):
    """직전 calc.yaml(base)에 이번에 다시 판정한 근거(delta)를 얹어 out에 쓴다 (재검증용).

    delta의 checks는 id가 같으면 base 것을 바꾸고 새 id면 뒤에 붙는다. delta의 drop(id 목록)은 base에서 뺀다(없어진 부품의 근거).
    skip은 base 뒤에 delta 것을 붙인다. 돌려주는 값: (이어 받은 수, 바꾼 수, 더한 수, 뺀 수).
    """
    base, delta = _load(base_path), _load(delta_path)
    for name, d in (("base", base), ("delta", delta)):
        if not isinstance(d, dict) or not isinstance(d.get("checks"), list):
            raise ValueError(f"{name}: checks가 목록이 아님")
    new = {c.get("id"): c for c in _dicts(delta["checks"])}
    drop = set(delta.get("drop") or [])
    unknown = sorted(drop - {c.get("id") for c in _dicts(base["checks"])})
    if unknown:
        raise ValueError(f"delta: drop에 base에 없는 id: {', '.join(map(str, unknown))}")
    kept = [c for c in base["checks"] if not (isinstance(c, dict) and (c.get("id") in drop or c.get("id") in new))]
    replaced = sum(1 for c in _dicts(base["checks"]) if c.get("id") in new and c.get("id") not in drop)
    checks = kept + list(delta["checks"])
    skip = list(base.get("skip") or []) + list(delta.get("skip") or [])
    dump = lambda o: yaml.safe_dump(o, allow_unicode=True, default_flow_style=True, sort_keys=False, width=10 ** 9).strip()
    lines = [f"# 이어 받음: base {Path(base_path).as_posix()} + delta {Path(delta_path).as_posix()} (ds_ref.py calc --merge). 이 파일은 손으로 고치지 않는다.",
             "checks:", *(f"  - {dump(c)}" for c in checks), "skip:" if skip else "skip: []", *(f"  - {dump(e)}" for e in skip)]
    Path(out_path).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(kept), replaced, len(delta["checks"]) - replaced, len(drop)


def calc(calc_path, ds_root):
    """{"problems": [...], "items": [...], "summary": {...}}"""
    root = Path(ds_root)
    problems, items = [], []
    cache = {}

    def bundle(mpn, name):
        """(내용, 읽기 오류). name은 파일 이름 또는 "guidelines"(지침 목록)."""
        if (mpn, name) not in cache:
            d = root / str(mpn)
            try:
                cache[mpn, name] = guidelines(d) if name == "guidelines" else _load(d / name)
            except (OSError, yaml.YAMLError, UnicodeDecodeError, AttributeError) as e:  # AttributeError: 최상위가 매핑이 아님
                cache[mpn, name] = e
        v = cache[mpn, name]
        return None if isinstance(v, Exception) else v, v if isinstance(v, Exception) else None

    def rows_of(mpn):
        ex, err = bundle(mpn, "extract.yaml")
        if err or not isinstance(ex, dict):
            return None
        _, ids, rows = sm._extract_problems(ex)
        return {k: v for k, v in ids.items() if k in rows}

    doc = _load(calc_path)
    cl = doc.get("checks") if isinstance(doc, dict) else None
    if not isinstance(cl, list):
        return {"problems": ["calc: checks가 목록이 아님"], "items": [], "summary": _summary(items)}
    seen, entries, linted = set(), [], {}
    for n, c in enumerate(cl):
        if not isinstance(c, dict):
            problems.append(f"calc: checks[{n}]가 매핑이 아님")
            continue
        cid = c.get("id")
        tag = cid if not sm._blank(cid) else f"checks[{n}]"
        p = []
        if sm._blank(cid):
            p.append("id 없음")
        elif cid in seen:
            p.append("id 중복")
        seen.add(cid)
        for k, ok in (("class", c.get("class") in sm.CLASSES), ("basis", c.get("basis") in BASES), ("verdict", c.get("verdict") in VERDICTS)):
            if not ok:
                p.append(f"{k}가 목록 밖: {c.get(k)!r}")
        for k in ("part", "what"):
            if sm._blank(c.get(k)):
                p.append(f"{k}가 비었음")
        v = c.get("verdict")
        item = {"id": cid, "basis": c.get("basis"), "class": c.get("class"), "verdict": v}
        flags = set()
        if c.get("basis") == "R4":
            if v == "info":
                p.append("R4에는 info를 쓸 수 없음")
            item.update(_r4(c, rows_of, bundle, flags, p))
        elif v not in ("no_basis", "info") or "ref" in c or any(k in c for k in R1_NUMS):
            item.update(_ref(c, rows_of, bundle, flags, p))
        if v in ("no_basis", "info") and sm._blank(c.get("note")):
            p.append(f"{v}인데 note(사유)가 없음")
        mpns = [s.get("mpn") for s in (c["names"].values() if isinstance(c.get("names"), dict) else ())
                if isinstance(s, dict) and ("row" in s or "guideline" in s)]
        mpns += [c["ref"].get("mpn")] if isinstance(c.get("ref"), dict) else []
        for m in dict.fromkeys(m for m in mpns if not sm._blank(m)):
            if m not in linted:
                linted[m] = lint(root / m)
                problems += [f"묶음 {m}: {x}" for x in linted[m]]
            if linted[m]:
                p.append(f"묶음 {m}에 문제가 있음")
        item["flags"] = [f for f in FLAGS if f in flags]
        if p:
            item["verdict"] = None
        entries.append((tag, c, item, p))
    # 받침은 모든 항목을 판정한 뒤, 결과 판정이 pass인 R3·R4만 인정한다
    done = {i["id"]: i for _, _, i, _ in entries if isinstance(i["id"], str)}
    for tag, c, item, p in entries:
        if item.get("outside") and c.get("verdict") == "pass":
            bb = c.get("backed_by")
            if not (isinstance(bb, list) and bb):
                p.append(f"전형 회로 조건 밖({', '.join(map(str, item['outside']))})인데 pass이고 backed_by가 없음")
            for x in bb if isinstance(bb, list) else []:
                o = done.get(x) if isinstance(x, str) else None
                if x == c.get("id"):
                    p.append(f"backed_by {x!r}: 자기 자신을 가리킴")
                elif not (o and o["basis"] in ("R3", "R4") and o["verdict"] == "pass"):
                    p.append(f"backed_by {x!r}: 같은 파일에서 판정이 pass인 R3·R4 항목이 아님")
                else:  # 받침의 표시는 받쳐진 판정에도 남는다
                    item["flags"] = [f for f in FLAGS if f in item["flags"] or f in o["flags"]]
            if p:
                item["verdict"] = None
    for tag, _, item, p in entries:
        problems += [f"calc {tag}: {x}" for x in p]
        items.append(item)
    return {"problems": problems, "items": items, "summary": _summary(items)}


def _guideline(bundle, mpn, gid, field):
    g = next((g for g in bundle(mpn, "guidelines")[0] or [] if g.get("id") == gid), None)
    if g is None:
        raise ValueError(f"{mpn}의 묶음에 지침 {gid!r}이 없음")
    if field not in sm.VALS or not sm._num(g.get(field)):
        raise ValueError(f"지침 {gid}의 field {field!r}이 min|typ|max가 아니거나 숫자가 아님")
    return g[field]


def _r4(c, rows_of, bundle, flags, p):
    for k in R4_KEYS:
        if c.get(k) in (None, ""):
            p.append(f"R4에 {k} 없음")
    if c.get("compare") not in ("ge", "le"):
        p.append(f"compare가 ge|le가 아님: {c.get('compare')!r}")
    names, vals, direct = c.get("names"), {}, False
    if not isinstance(names, dict):
        p.append("names가 매핑이 아님")
        names = {}
    for nm, s in names.items():
        if not isinstance(s, dict):
            p.append(f"이름 {nm}이 매핑이 아님")
        elif "row" in s or "guideline" in s:
            direct = True
            try:
                sc = s.get("scale", 1)
                if not sm._num(sc) or sc <= 0:
                    raise ValueError(f"scale이 0보다 큰 유한한 수가 아님: {sc!r}")
                if not _pow10(sc):
                    raise ValueError(f"scale이 10의 거듭제곱이 아님: {sc!r}")
                if "row" in s:
                    rows, col = rows_of(s.get("mpn")), s.get("col")
                    if rows is None:
                        raise ValueError(f"{s.get('mpn')}의 extract.yaml을 읽을 수 없음")
                    x = sm._cell(rows, s["row"], col)
                else:
                    col = s.get("field")
                    x = _guideline(bundle, s.get("mpn"), s["guideline"], col)
                vals[nm] = x * sc
                if col == "typ":
                    flags.add("typ")
            except (ValueError, TypeError) as e:
                p.append(f"이름 {nm}: {e}")
        elif s.get("kind") in NAME_KINDS and sm._num(s.get("value")) and not sm._blank(s.get("source")):
            vals[nm] = s["value"]
            flags.update(NAME_KINDS[s["kind"]])
        else:
            p.append(f"이름 {nm}: 손으로 적은 값은 숫자 value, 출처 source, kind({'|'.join(NAME_KINDS)})가 필요함")
    if not direct or _hand_constant(c.get("expr"), c.get("limit")):
        flags.add("unchecked")
    res = {}
    try:
        v, lim = sm._formula(c.get("expr"), vals), sm._formula(c.get("limit"), vals)
    except ValueError as e:
        p.append(f"식: {e}")
        return res
    same = lambda a, b: abs(a - b) <= 1e-12 * max(abs(a), abs(b))
    for k, base in (("expr", v), ("limit", lim)):  # 이름 값을 1%(0이면 +1) 흔들어도 그대로인 식은 손으로 적은 값이다
        def moves(nm):
            try:
                return not same(base, sm._formula(c[k], {**vals, nm: vals[nm] * 1.01 if vals[nm] else 1}))
            except ValueError:
                return True
        if not any(moves(nm) for nm in vals):
            flags.add("unchecked")
    for k, got in (("value", v), ("limit_value", lim)):
        if not sm._num(c.get(k)) or not _close(got, c[k]):
            p.append(f"{k}: 적힌 {c.get(k)!r}, 다시 계산한 값 {got:g}")
    ok = v >= lim if c.get("compare") == "ge" else v <= lim
    res.update(value=v, limit_value=lim, margin=(v - lim) if c.get("compare") == "ge" else (lim - v),
               verdict="pass" if ok else "violation")
    if res["verdict"] != c.get("verdict"):
        p.append(f"verdict: 적힌 {c.get('verdict')}, 다시 낸 판정 {res['verdict']}")
    return res


def _ref(c, rows_of, bundle, flags, p):
    """R1·R2·R3·R5 항목. 결과 항목에 더할 dict."""
    r, b, v, res = c.get("ref"), c.get("basis"), c.get("verdict"), {}
    judged = v not in ("no_basis", "info")
    if judged:
        for k in ("observed_source",) if b == "R1" else ("observed", "observed_source"):
            if sm._blank(c.get(k)):
                p.append(f"{k}가 비었음")
    if b == "R5":
        if v == "pass":
            flags.add("unchecked")
        if r is None:
            if v == "pass" and sm._blank(c.get("note")):
                p.append("R5 pass는 ref 또는 note(참고 설계의 문서·경로)가 필요함")
            return res
    if not isinstance(r, dict):
        p.append("ref가 없음")
        return res
    mpn = r.get("mpn")
    if b == "R1":
        rows = rows_of(mpn)
        row = rows.get(r.get("row")) if rows else None
        if row is None:
            p.append(f"ref: {mpn}의 extract.yaml에 줄 {r.get('row')!r}이 없음")
        elif row.get("table") not in R1_TABLES:
            p.append(f"ref: 줄 {r.get('row')}의 표가 정격·권장({'|'.join(R1_TABLES)})이 아님: {row.get('table')!r}")
        if judged or any(k in c for k in R1_NUMS):
            res.update(_r1(c, row, r.get("row"), flags, p))
        return res
    if b == "R3":
        if r.get("guideline") not in {g.get("id") for g in bundle(mpn, "guidelines")[0] or []}:
            p.append(f"ref: guideline {r.get('guideline')!r}이 {mpn}의 묶음에 없음")
        return res
    ref, err = bundle(mpn, "ref.yaml")
    if err or not isinstance(ref, dict):
        p.append(f"ref: {mpn}의 ref.yaml을 읽을 수 없음")
    elif b == "R2":
        t = next((t for t in ref.get("typical") or [] if isinstance(t, dict) and t.get("id") == r.get("typical")), None)
        if t is None:
            p.append(f"ref: typical {r.get('typical')!r}이 ref.yaml에 없음")
        elif not (r.get("part") in {x.get("name") for x in t.get("parts") or [] if isinstance(x, dict)}
                  or r.get("pin") in {x.get("pin") for x in t.get("pins") or [] if isinstance(x, dict)}):
            p.append(f"ref: typical {r['typical']}에 part {r.get('part')!r}·pin {r.get('pin')!r}이 없음")
        if not isinstance(c.get("same"), bool):
            p.append("R2는 same(bool)이 필수")
        if c.get("same") is False and v == "pass" and sm._blank(c.get("note")):
            p.append("전형 회로와 다른데 pass이고 note(사유)가 없음")
        conds = t.get("conditions") if t else None
        pin = next((x for x in t.get("pins") or [] if isinstance(x, dict) and x.get("pin") == r.get("pin")), None) if t else None
        if pin is not None and pin.get("conditions_apply") is False:
            conds = None  # 조건과 무관한 핀(접지 등)은 at을 요구하지 않는다
        if isinstance(conds, dict) and v not in ("no_basis", "info"):
            res.update(_r2_at(c, conds, p))
    return res


def _r1(c, row, rid, flags, p):
    nums = {k: c[k] for k in R1_NUMS if k in c}
    if not nums:
        if sm._blank(c.get("observed")):
            p.append("R1은 observed_min·observed_max(숫자) 또는 observed(글)가 필요함")
        else:
            flags.add("unchecked")  # 글로 적은 관측값은 다시 판정하지 않는다
        return {}
    margins = []
    if sm._blank(c.get("observed_unit")):
        p.append("observed_unit이 비었음 (숫자 R1은 줄의 단위를 적는다)")
    elif row is not None and _unit(c["observed_unit"]) != _unit(row.get("unit")):
        p.append(f"observed_unit {c['observed_unit']!r}이 줄 {rid}의 단위 {row.get('unit')!r}와 다름")
    if row is not None and len(nums) == 1 and all(sm._num(row.get(k)) for k in ("min", "max")):
        flags.add("unchecked")  # 줄은 양쪽 한계인데 한쪽만 비교했다
    for k, x in nums.items():
        col = k[len("observed_"):]
        if not sm._num(x):
            p.append(f"{k}가 유한한 수가 아님: {x!r}")
        elif row is not None and not sm._num(row.get(col)):
            p.append(f"ref: 줄 {rid}에 {col} 칸이 없음 ({k}와 비교할 수 없음)")
        elif row is not None:
            margins.append(row[col] - x if col == "max" else x - row[col])
    if c.get("verdict") not in ("pass", "violation"):
        p.append(f"숫자 관측값이 있는 R1은 verdict가 pass|violation이어야 함 (적힌 {c.get('verdict')})")
    if len(margins) != len(nums):
        return {}
    res = {"margin": min(margins), "verdict": "pass" if min(margins) >= 0 else "violation"}
    if c.get("verdict") in ("pass", "violation") and res["verdict"] != c.get("verdict"):
        p.append(f"verdict: 적힌 {c.get('verdict')}, 다시 낸 판정 {res['verdict']}")
    return res


def _r2_at(c, conds, p):
    at = c.get("at") if isinstance(c.get("at"), dict) else {}
    outside = []
    for nm, cd in conds.items():
        rg = at.get(nm)
        if not (isinstance(rg, list) and len(rg) == 2 and all(sm._num(x) for x in rg) and rg[0] <= rg[1]):
            p.append(f"at.{nm}: 전형 회로 조건이 있어 [lo, hi](숫자 둘, lo ≤ hi)가 필요함: {rg!r}")
        elif isinstance(cd, dict) and ((sm._num(cd.get("min")) and rg[0] < cd["min"])
                                       or (sm._num(cd.get("max")) and rg[1] > cd["max"])):
            outside.append(nm)
    return {"outside": outside} if outside else {}


def _summary(items):
    ps = [i for i in items if i["verdict"] == "pass"]
    n = lambda v: sum(1 for i in items if i["verdict"] == v)
    f = lambda k: sum(1 for i in ps if k in i["flags"])
    return {"pass": len(ps), "pass_tool": sum(1 for i in ps if "margin" in i), "pass_weak": sum(1 for i in ps if i["flags"]), "typ": f("typ"),
            "unchecked": f("unchecked"), "violation": n("violation"), "no_basis": n("no_basis"),
            "info": n("info"), "error": n(None)}


# ---- Codex 독립 대조 (게시판 주제 codex.parts_ref) ----

def _dicts(v):
    return [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []


def blank(ds_dir):
    """Codex에게 줄 빈 묶음: 줄·지침·전형 회로·핀의 이름과 쪽만. 값·단위·quote는 넣지 않고 글 속 숫자는 #로 가린다."""
    d = Path(ds_dir)
    ex, ref = _load(d / "extract.yaml"), _load(d / "ref.yaml")
    mask = lambda t: re.sub(r"\d+(?:\.\d+)?", "#", str(t or ""))
    return {
        "mpn": ref.get("mpn"),
        "rows": [{k: r.get(k) for k in ("id", "table", "param", "symbol", "conditions", "page")}
                 for r in _dicts(ex.get("rows"))],
        "guidelines": [{"id": g.get("id"), "text": mask(g.get("text")), "param": g.get("param"),
                        "doc": (g.get("source") or {}).get("doc"), "page": (g.get("source") or {}).get("page")}
                       for g in _dicts(ref.get("guidelines")) if any(k in g for k in sm.VALS)],
        "typical": [{"id": t.get("id"), "doc": t.get("doc"), "figure": t.get("figure"), "page": t.get("page"),
                     "conditions": list(t["conditions"]) if isinstance(t.get("conditions"), dict) else [],
                     "parts": [{"name": x.get("name"), "role": mask(x.get("role"))}
                               for x in _dicts(t.get("parts")) if "value" in x]}
                    for t in _dicts(ref.get("typical"))],
        "pinmap": [{"num": x.get("num"), "page": x.get("page")} for x in _dicts(ref.get("pinmap"))],
    }


def _flat(b):
    """대조할 칸 {키: 값}. 키는 rows.<id>.max, guidelines.<id>.min, typical.<id>.conditions.<이름>.max,
    typical.<id>.parts.<이름>.value, pinmap.<번호>.name."""
    out = {}
    for sec in ("rows", "guidelines"):
        for r in _dicts(b.get(sec)):
            for k in (*sm.VALS, "unit"):
                out[f"{sec}.{r.get('id')}.{k}"] = r.get(k)
    for t in _dicts(b.get("typical")):
        cs = t.get("conditions")
        for nm, cd in (cs.items() if isinstance(cs, dict) else ()):
            for k in ("min", "max", "unit"):
                out[f"typical.{t.get('id')}.conditions.{nm}.{k}"] = cd.get(k) if isinstance(cd, dict) else None
        for x in _dicts(t.get("parts")):
            for k in ("value", "unit"):
                out[f"typical.{t.get('id')}.parts.{x.get('name')}.{k}"] = x.get(k)
    for x in _dicts(b.get("pinmap")):
        out[f"pinmap.{x.get('num')}.name"] = x.get("name")
    return out


def _cnum(x):
    """Codex는 숫자를 글자로도 낸다('–10', '0.1250', 빈 칸 '-')."""
    if not isinstance(x, str):
        return x
    t = HYPHENS.sub("-", x).strip()
    if t in ("", "-", "—"):
        return None
    try:
        return float(t)
    except ValueError:
        return x


def _same_cell(key, a, b):
    if not key.endswith((".unit", ".name")):
        a, b = _cnum(a), _cnum(b)
        if a is None and b is None:
            return True
    if sm._num(a) and sm._num(b):
        return _close(a, b)
    if key.endswith(".unit"):  # uF = µF = μF, 단위 없음은 "-"·빈 값과 같다
        u = lambda x: "" if x in (None, "-", "—") else _unit(unicodedata.normalize("NFKC", str(x))).replace("\u03bc", "u")  # Ω(U+2126)=Ω
        return u(a) == u(b)
    if key.startswith("pinmap."):  # EN/UVLO 같은 별칭은 하나만 같아도 일치
        al = lambda x: {t.strip().upper() for t in str(x).split("/")}
        return bool(al(a) & al(b))
    return str(a).strip() == str(b).strip()


def diff(ds_dir, codex):
    """묶음(ref.yaml + extract.yaml의 rows)과 Codex가 따로 읽은 값의 대조.
    {"same": n, "mismatch": [{key, claude, codex}], "codex_missing": [항목]}. 내 값이 있는 칸만 센다."""
    d = Path(ds_dir)
    ex = _load(d / "extract.yaml")
    mine = _flat({**_load(d / "ref.yaml"), "rows": ex.get("rows") if isinstance(ex, dict) else None})
    theirs = _flat(codex if isinstance(codex, dict) else {})
    got = {k.rsplit(".", 1)[0] for k, v in theirs.items() if v is not None}
    same, mismatch, missing = 0, [], set()
    for key, a in mine.items():
        item, b = key.rsplit(".", 1)[0], theirs.get(key)
        if item not in got:
            if a is not None:
                missing.add(item)
        elif _same_cell(key, a, b):
            same += a is not None
        else:
            mismatch.append({"key": key, "claude": a, "codex": b})
    return {"same": same, "mismatch": mismatch, "codex_missing": sorted(missing)}


# ---- 배치·배선 제약 (blocks.yaml의 constraints) ----

def gl_hash(g):
    """지침의 text·source.quote·check 요약값. 제약에 적어 두고 지침이 바뀌면 낡은 것으로 본다."""
    src = g.get("source") if isinstance(g.get("source"), dict) else {}
    body = json.dumps([g.get("text"), src.get("quote"), g.get("check")], sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha1(body.encode("utf-8")).hexdigest()[:8]


PLACE_LIMITS = Path(__file__).resolve().parent.parent / "shared" / "pcb" / "place_limits.yaml"
BULK = ("PCB-G01c", 20)  # 벌크 캡 예외: 제약의 basis와 그 한계 (rules/pcb-emc-rules.md)


def _stages(g):
    """지침의 stage 목록. 글자 하나로 적은 것도 받는다(lint가 형식을 알린다)."""
    return [g["stage"]] if isinstance(g.get("stage"), str) else g.get("stage") or []


def _constraint_mismatch(c, check, near_max):
    """제약의 kind·max_mm·why가 지침의 check와 다른 점"""
    out = []
    if c.get("kind") != check.get("kind"):
        out.append(f"kind {c.get('kind')} (지침 {check.get('kind')})")
    elif c["kind"] == "near":
        allowed = [check["max"]] if check.get("max") is not None else [near_max] + [BULK[1]] * (c.get("basis") == BULK[0])
        if c.get("max_mm") not in allowed:
            out.append(f"max_mm {c.get('max_mm')} (허용 {'·'.join(map(str, allowed))})")
    if check.get("why") and c.get("why") != check["why"]:
        out.append("why가 지침의 check.why와 다름")
    return out


def constraint_problems(blocks, fp, ds_root, stages=("place", "route")):
    """보드 부품의 지침이 blocks의 constraints에 묶였는지. fp = [{ref, mpn}] 또는 footprints.json의 groups({refs, mpn}).
    hashes = 제약에 적을 값(요구 대상 지침과 낡은 제약의 지침)."""
    cons = [c for b in _dicts(blocks) for c in _dicts(b.get("constraints"))]
    done = {(c.get("guideline"), c.get("for")) for c in cons}
    done |= {(c.get("guideline"), c.get("for")) for b in _dicts(blocks) for c in _dicts(b.get("constraints_skip"))
             if not sm._blank(c.get("why"))}
    res = {"missing": [], "stale": [], "unknown": [], "mismatch": [], "no_bundle": [], "hashes": {}}
    near_max = _load(PLACE_LIMITS)["near_max"]
    bundles = {}  # mpn -> {"<mpn>/<id>": 지침} | None(묶음 없음)

    def bundle(mpn):
        if mpn not in bundles:
            d = Path(ds_root) / mpn
            has = (d / "ref.yaml").is_file() or (d / "guide.yaml").is_file()
            bundles[mpn] = {f"{mpn}/{g.get('id')}": g for g in guidelines(d)} if has else None
        return bundles[mpn]

    for part in _dicts(fp):
        mpn = part.get("mpn")
        if not mpn:
            continue
        gls = bundle(mpn)
        if gls is None:
            res["no_bundle"].append(mpn)
            continue
        need = {key: g for key, g in gls.items() if set(_stages(g)) & set(stages)}
        res["hashes"].update((key, gl_hash(g)) for key, g in need.items())
        for ref in part.get("refs") or [part.get("ref")]:
            res["missing"] += [f"{ref} {key}" for key in need if (key, ref) not in done]
    for c in cons:
        key = str(c.get("guideline"))
        g = (bundle(key.rpartition("/")[0]) or {}).get(key)
        if g is None:
            res["unknown"].append(f"{c.get('for')} {key}")
            continue
        if str(c.get("hash")) != gl_hash(g):
            res["stale"].append(f"{c.get('for')} {key}")
            res["hashes"][key] = gl_hash(g)
        if isinstance(g.get("check"), dict):
            pair = f" {c['part']}→{c['near']}" if c.get("part") and c.get("near") else ""
            res["mismatch"] += [f"{c.get('for')} {key}{pair}: {m}" for m in _constraint_mismatch(c, g["check"], near_max)]
    res["no_bundle"] = sorted(set(res["no_bundle"]))
    return res


# ---- 단일 창구: 조회 (설계 5.7). 색인을 저장하지 않고 원본에서 바로 만든다 ----

RULE_LINE = re.compile(r"\s*(?:- |\||#+ )\s*\**((?:MECH|SCH|PCB|PART)-(?:[A-Z]+-)?[A-Z]*\d+[a-z]?)")
# 영문-숫자(IPC-2221)는 이름, 영문-소수(AGND-0.3V)는 값
NUMBER = re.compile(r"(?<![A-Za-z\d.])(?:\d+\.\d+|(?<![A-Za-z]-)\d+)")


def _no_values(text):
    """원문 요약에서 수치를 가린다(값은 원본에서 읽는다). 품번·규칙 id 속 숫자는 남긴다."""
    return NUMBER.sub("#", str(text))


def _item(kind, summary, file=None, line=None, id=None):
    s = " ".join(str(summary).replace("**", "").split())
    if file is not None:
        file = (file.relative_to(REPO) if file.is_relative_to(REPO) else file).as_posix()
    return {"kind": kind, "summary": s if len(s) <= 100 else s[:99] + "…", "file": file, "line": line,
            **({"id": id} if id else {})}


def _lined(path, key):
    """yaml 최상위 목록 key의 (항목, 줄 번호)."""
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8")
    top = yaml.compose(text)
    seq = next((v for k, v in top.value if k.value == key), None) if isinstance(top, yaml.MappingNode) else None
    if not isinstance(seq, yaml.SequenceNode):
        return []
    return [(x, n.start_mark.line + 1) for x, n in zip(yaml.safe_load(text)[key], seq.value) if isinstance(x, dict)]


def _bundle_guidelines(d):
    """(지침, 파일, 줄, 키). 파일 고르기는 guidelines()와 같다."""
    f = d / "ref.yaml" if (d / "ref.yaml").is_file() else d / "guide.yaml"
    return [(g, f, n, f"{d.name}/{g.get('id')}") for g, n in _lined(f, "guidelines")]


def _guideline_item(g, f, n, key):
    check = g.get("check") if isinstance(g.get("check"), dict) else {}
    src = g.get("source") if isinstance(g.get("source"), dict) else {}
    head = f"[{','.join(map(str, _stages(g))) or '-'}] {check.get('kind') or '-'} {src.get('doc')} p{src.get('page')}"
    return _item("guideline", f"{head}: {_no_values(g.get('text'))}", f, n, key)


def _numbered(path):
    return enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1) if path.is_file() else ()


def find(query, stage=None, roots=None):
    """query(품번 앞부분 또는 주제어)에 걸리는 지식의 위치 목록. 값은 복사하지 않는다.
    roots = {ds, guide, rules, pcb} 폴더. 없는 폴더·파일은 건너뛴다."""
    roots = {"ds": DS_ROOT, "guide": GUIDE_ROOT, "rules": REPO / "rules", "pcb": PLACE_LIMITS.parent, **(roots or {})}
    q = query.strip().lower()
    # 영문 낱말은 다른 낱말의 일부(nearby)에 걸리지 않게 한다. 숫자로 끝나는 품번·규칙 id는 앞부분 일치
    pat = re.escape(q)
    if re.match("[a-z]", q):
        pat = "(?<![a-z])" + pat
    if re.search("[a-z]$", q):
        pat += "(?![a-z])"
    hit = re.compile(pat, re.I).search
    out = []

    dirs = [d for d in sorted(roots["ds"].glob("*"))
            if any((d / f).is_file() for f in ("ref.yaml", "extract.yaml", "guide.yaml"))]
    parts = [d for d in dirs if d.name.lower().startswith(q)]
    # 품번처럼 보이는 말: 영문·숫자가 섞였고 규칙 id가 아니다
    partlike = re.search("[a-z]", q) and re.search(r"\d", q) and not re.match("(mech|sch|pcb|part)-", q)
    groups = []  # (묶음 이름, 지침) — stage·manual 판정 단위
    for d in parts:
        tables = {}
        for r, n in _lined(d / "extract.yaml", "rows"):
            tables.setdefault(r.get("table"), []).append(n)
        out += [_item("bundle_table", f"{t} 표 {len(ns)}줄", d / "extract.yaml", ns[0], f"{d.name}/{t}")
                for t, ns in tables.items()]
        out += [_item("typical", f"{t.get('figure')} {t.get('doc')} p{t.get('page')}", d / "ref.yaml", n,
                      f"{d.name}/{t.get('id')}") for t, n in _lined(d / "ref.yaml", "typical")]
        groups.append((d.name, _bundle_guidelines(d)))
    if not parts and not partlike:
        groups.append((None, [x for d in dirs for x in _bundle_guidelines(d)
                              if q in (str((x[0].get("check") or {}).get("kind")), str(x[0].get("class")))]))
    for name, gls in groups:
        gls = [x for x in gls if not stage or stage in _stages(x[0])]
        out += [_guideline_item(*x) for x in gls]
        if stage and not gls:
            out.append(_item("none", f"{stage} 지침 0개", id=name))
        kinds = {x[0]["check"].get("kind") for x in gls if isinstance(x[0].get("check"), dict)}
        if kinds == {"manual"}:
            out.append(_item("none", "기준 없음(manual)", id=name))

    crit = roots["guide"] / "criteria.md"
    lines = list(_numbered(crit))
    for i, (n, text) in enumerate(lines):
        first = text.split("|")[1].strip() if text.startswith("|") and text.count("|") > 1 else ""
        header = i + 1 < len(lines) and lines[i + 1][1].startswith("|---")
        if first and not first.startswith("---") and not header and hit(text):
            m = re.match(r"\*\*([A-Z]+-[A-Z]*\d+[a-z]?)\*\*", first)
            out.append(_item("criteria", first, crit, n, m and m[1]))
    for f in sorted((roots["guide"] / "notes").glob("*.md")):
        lines = list(_numbered(f))
        n = next((n for n, text in lines if hit(text)), None)
        if n:
            out.append(_item("note", lines[0][1].lstrip("# "), f, n, f.stem))
    lessons = roots["guide"] / "lessons.md"
    out += [_item("lesson", _no_values(text.lstrip("-# ")), lessons, n) for n, text in _numbered(lessons) if hit(text)]
    for f in sorted(roots["rules"].glob("*.md")):
        for n, text in _numbered(f):
            m = RULE_LINE.match(text)
            if m and hit(text):
                out.append(_item("rule", _no_values(text.strip("-#| ")), f, n, m[1]))
    for f in sorted(roots["pcb"].glob("*.yaml")):
        for n, text in _numbered(f):
            m = re.match(r"\s*([A-Za-z_][\w.]*):", text)
            if m and hit(text):
                out.append(_item("process", m[1], f, n, m[1]))  # 주석에도 한계값이 있어 키 이름만

    if not parts and (partlike or not out):
        out.insert(0, _item("none", "근거 묶음 없음"))
    return out


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("lint", help="근거 묶음 형식·quote 검사")
    s.add_argument("ds_dir", type=Path)
    s.add_argument("--pdf", action="append", default=[], metavar="ID=PDF")
    s.add_argument("--strict", action="store_true", help="대조하지 못한 quote가 있으면 문제")
    s.add_argument("--library", action="store_true", help="공개 라이브러리로 내보내기 전 검사")
    s = sub.add_parser("calc", help="계산 검사 파일 대조")
    s.add_argument("calc_yaml", type=Path)
    s.add_argument("--ds", type=Path, required=True)
    s.add_argument("--merge", nargs=2, type=Path, metavar=("BASE", "DELTA"),
                   help="재검증: 직전 calc.yaml(BASE)에 다시 판정한 근거(DELTA)를 얹어 calc_yaml을 새로 쓴 뒤 검사")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("diff", help="Codex가 따로 읽은 값(<mpn>.codex_ref.yaml)과 묶음 대조")
    s.add_argument("ds_dir", type=Path)
    s.add_argument("codex_yaml", type=Path)
    s = sub.add_parser("constraints", help="보드 부품의 지침이 blocks.yaml의 constraints에 있는지")
    s.add_argument("--blocks", type=Path, required=True)
    s.add_argument("--fp", type=Path, required=True, help="sch_verdict.py fp list가 낸 footprints.json")
    s.add_argument("--ds", type=Path, help="근거 묶음 루트 (기본 shared/ds)")
    s.add_argument("--stage", default="place,route")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("find", help="품번·주제로 지침·기준·규칙·공정 한계의 위치 조회")
    s.add_argument("query")
    s.add_argument("--stage", choices=STAGES)
    a = ap.parse_args(argv)
    if a.cmd == "find":
        for i in find(a.query, a.stage):
            where = f"{i['file']}:{i['line']}" if i["file"] else "-"
            print(f"{i['kind']}\t{i.get('id', '-')}\t{i['summary']}\t{where}")
        return 0
    if a.cmd == "constraints":
        stages = a.stage.split(",")
        if not set(stages) <= set(STAGES):
            ap.error(f"--stage는 {','.join(STAGES)} 가운데서")
        ds = a.ds or DS_ROOT
        try:
            if not ds.is_dir():
                raise OSError(f"폴더가 아님: {ds}")
            fp = json.loads(a.fp.read_text(encoding="utf-8"))
            r = constraint_problems(_load(a.blocks)["blocks"], fp["groups"], ds, stages)
        except (OSError, ValueError, yaml.YAMLError, KeyError, TypeError, AttributeError) as e:
            print(f"읽을 수 없음: {e!r}")
            return 2
        if a.json:
            print(json.dumps(r, ensure_ascii=False, indent=2))
        else:
            for k, label in (("missing", "빠진 제약"), ("stale", "낡은 제약"), ("unknown", "묶음에 없는 지침"), ("mismatch", "어긋난 제약"), ("no_bundle", "묶음 없음")):
                tail = (lambda x: f" (hash {r['hashes'][x.rsplit(' ', 1)[1]]})") if k in ("missing", "stale") else (lambda x: "")
                print("\n".join(f"{label}: {x}{tail(x)}" for x in r[k]) or f"{label} 없음")
        return 1 if r["missing"] or r["stale"] or r["unknown"] or r["mismatch"] else 0
    if a.cmd == "diff":
        try:
            r = diff(a.ds_dir, _load(a.codex_yaml))
        except (OSError, yaml.YAMLError, UnicodeDecodeError, AttributeError) as e:
            print(f"읽을 수 없음: {e}")
            return 2
        for m in r["mismatch"]:
            print(f"불일치 {m['key']}: 묶음 {m['claude']!r}, Codex {m['codex']!r}")
        print("\n".join(f"Codex 미추출 {x}" for x in r["codex_missing"]) or "Codex 미추출 없음")
        print(f"같음 {r['same']}, 불일치 {len(r['mismatch'])}, Codex 미추출 {len(r['codex_missing'])}")
        return 1 if r["mismatch"] or r["codex_missing"] else 0
    if a.cmd == "lint":
        pdfs = dict(x.split("=", 1) for x in a.pdf if "=" in x)
        if len(pdfs) != len(a.pdf):
            ap.error("--pdf는 id=경로 형식")
        if not a.ds_dir.is_dir():
            print(f"폴더가 아님: {a.ds_dir}")
            return 2
        st = {}
        pr = lint(a.ds_dir, pdfs, st, a.strict, a.library)
        print("\n".join(pr) if pr else "문제 없음")
        print(f"미확인 quote {st.get('unverified', 0)}개")  # 파일을 못 읽으면 값이 없다
        return 1 if pr else 0
    if a.merge:
        base, delta = a.merge
        if a.calc_yaml.resolve() in (base.resolve(), delta.resolve()):
            print("--merge: calc_yaml이 BASE·DELTA와 같은 파일이면 안 됨")
            return 2
        try:
            n = merge_calc(base, delta, a.calc_yaml)
        except (OSError, yaml.YAMLError, UnicodeDecodeError, ValueError) as e:
            print(f"--merge 실패: {e}")
            return 2
        if not a.json:
            print(f"이어 받음 {n[0]}, 바꿈 {n[1]}, 더함 {n[2]}, 뺌 {n[3]}")
    if not a.calc_yaml.is_file() or not a.ds.is_dir():
        print(f"파일·폴더가 없음: {a.calc_yaml if not a.calc_yaml.is_file() else a.ds}")
        return 2
    try:
        r = calc(a.calc_yaml, a.ds)
    except (OSError, yaml.YAMLError, UnicodeDecodeError) as e:
        print(f"calc.yaml을 읽을 수 없음: {e}")
        return 2
    s = r["summary"]
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        for i in r["items"]:
            line = f"{i['id']} {i['basis']} {i['class']} {i['verdict'] or '검사 실패'}"
            if "value" in i:
                line += f"  값 {i['value']:g} 한계 {i['limit_value']:g}"
            if "margin" in i:
                line += f" 여유 {i['margin']:g}"
            if i.get("outside"):
                line += f"  전형 조건 밖: {', '.join(map(str, i['outside']))}"
            if i["flags"]:
                line += f" [{','.join(i['flags'])}]"
            print(line)
        print("\n".join(r["problems"]))
        print(f"통과 {s['pass']} (도구 재판정 {s['pass_tool']}, 약한 근거 {s['pass_weak']}: 전형·곡선 {s['typ']}, 대조 안 됨 {s['unchecked']}), "
              f"위반 {s['violation']}, 근거 없음 {s['no_basis']}, 사실 기록 {s['info']}, 검사 실패 {s['error']}")
    return 1 if r["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
