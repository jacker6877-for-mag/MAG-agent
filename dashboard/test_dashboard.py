"""python -m unittest dashboard.test_dashboard"""
import datetime as dt
import http.client
import json
import tempfile
import threading
import unittest
from array import array
from pathlib import Path
from unittest import mock

from dashboard import data, server

REG = {"defs": {a: a in ("parts", "mech", "sch", "fw") for a, _ in data.AGENTS},
       "topics": {"parts.select": "parts", "mech.detail": "mech", "sch.netlist": "sch-pcb", "sch.verify": "sch-verify"},
       "tools": {}}


def make_project(root, name="p1"):
    p = Path(root) / "projects" / name
    for f in data.FOLDERS:
        (p / "98-Bus" / f).mkdir(parents=True)
    (p / "99-Agent").mkdir()

    def req(folder, rid, topic, frm, status, **kw):
        (p / "98-Bus" / folder / f"{rid}.json").write_text(json.dumps(
            {"req_id": rid, "topic": topic, "from": frm, "status": status, "created": "2026-12-17T09:00:00+09:00",
             "goal": "g" * 500, **kw}), "utf-8")

    req("04-Closed", "R-1", "parts.select", "mech", "done", result="99-Agent/R-1.2.json")
    req("04-Closed", "R-2", "parts.select", "mech", "blocked", detail="<script>x</script>")
    req("02-Claimed", "R-3", "mech.detail", "main", "running")
    req("03-Waiting", "R-4", "sch.netlist", "main", "needs_approval")
    req("01-Open", "R-5", "sch.verify", "sch", "open")
    (p / "98-Bus" / "04-Closed" / "R-9.json").write_text('{"req_id": "R-9", "topic"', "utf-8")  # 쓰는 중에 잘린 파일
    for n, s in ((1, "첫 실행"), (2, "둘째 실행"), (10, "열째 실행")):
        (p / "99-Agent" / f"R-1.{n}.json").write_text(json.dumps({"task_id": f"R-1.{n}", "summary": s}), "utf-8")
    (p / "99-Agent" / "T-REQ-001.json").write_text(json.dumps(
        {"task_id": "T-REQ-001", "agent": "requirements", "status": "needs_approval", "summary": "명세"}), "utf-8")
    ev = [{"at": "2026-12-17T10:00:00+09:00", "req_id": "R-1", "topic": "parts.select", "agent": "parts",
           "from_status": "running", "to_status": "waiting", "cost_usd": 1.5},
          {"at": "2026-12-17T11:00:00+09:00", "req_id": "R-1", "topic": "parts.select", "agent": "parts",
           "from_status": "running", "to_status": "done", "cost_usd": 2.0},
          {"at": "2026-12-12T11:00:00+09:00", "req_id": "R-2", "topic": "parts.select", "agent": "parts",
           "from_status": "running", "to_status": "blocked", "cost_usd": 4.0},
          {"at": "2026-12-01T11:00:00+09:00", "req_id": "R-4", "topic": "sch.netlist", "agent": "sch-pcb",
           "from_status": "running", "to_status": "needs_approval", "cost_usd": 8.0},
          {"at": "2026-12-17T12:00:00+09:00", "req_id": "R-3", "topic": "mech.detail", "agent": "bus",
           "from_status": "open", "to_status": "claimed", "cost_usd": None}]
    (p / "98-Bus" / "events.jsonl").write_text(
        "\n".join(json.dumps(e) for e in ev) + '\n{"at": "2026-12-17T12:0', "utf-8")  # 마지막 줄은 잘림
    return p


class DataTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        make_project(self.root)
        (self.root / "projects" / "nobus").mkdir()
        self.s = data.state(self.root, "p1", REG)
        self.agents = {a["key"]: a for a in self.s["agents"]}

    def tearDown(self):
        self.tmp.cleanup()

    def test_projects_only_with_bus(self):
        self.assertEqual(data.projects(self.root), ["p1"])

    def test_broken_files_are_skipped(self):
        self.assertEqual(sorted(r["id"] for r in self.s["requests"]), ["R-1", "R-2", "R-3", "R-4", "R-5"])

    def test_run_states(self):
        self.assertEqual({k: self.agents[k]["run"] for k in ("parts", "mech", "sch", "sch-verify", "bom")},
                         {"parts": "idle", "mech": "running", "sch": "approval", "sch-verify": "waiting", "bom": "idle"})

    def test_stuck_when_latest_closed_is_blocked(self):
        reqs = [{"status": "done", "updated": "1"}, {"status": "blocked", "updated": "2"}]
        self.assertEqual(data._run_state(reqs), "stuck")

    def test_dev_states(self):
        self.assertEqual({k: self.agents[k]["dev"] for k in ("requirements", "parts", "mech", "fw", "bom")},
                         {"requirements": "실사용", "parts": "실사용", "mech": "개발 중", "fw": "개발 중", "bom": "미개발"})

    def test_old_name_merged_and_cost(self):
        self.assertEqual(self.agents["sch"]["requests"], 1)  # 주제 담당 sch-pcb → sch
        self.assertEqual(self.agents["parts"]["cost"], 7.5)
        self.assertEqual(self.agents["parts"]["summary"], "둘째 실행")  # 요청 파일의 result가 가리키는 것

    def test_odd_status_does_not_break_state(self):
        p = self.root / "projects" / "p1" / "98-Bus" / "04-Closed" / "R-7.json"
        p.write_text(json.dumps({"req_id": "R-7", "topic": "parts.select", "from": "main", "status": {"x": 1}}), "utf-8")
        self.assertEqual(len(data.state(self.root, "p1", REG)["requests"]), 6)

    def test_pairs(self):
        pairs = {(p["src"], p["dst"]): p for p in self.s["pairs"]}
        self.assertEqual(pairs[("mech", "parts")]["count"], 2)
        self.assertEqual(pairs[("main", "sch")]["live"], 1)

    def test_events_newest_first_without_claims(self):
        self.assertEqual([e["id"] for e in self.s["events"]], ["R-4", "R-2", "R-1", "R-1"])
        self.assertNotIn("claimed", [e["to"] for e in self.s["events"]])
        self.assertEqual(len(self.s["events"]), 4)

    def test_request_detail_results_in_run_order(self):
        d = data.request_detail(self.root, "p1", "R-1")
        self.assertEqual([r["summary"] for r in d["results"]], ["첫 실행", "둘째 실행", "열째 실행"])
        self.assertEqual(len(d["events"]), 2)
        self.assertEqual(data.request_detail(self.root, "p1", "T-REQ-001")["request"], None)
        self.assertIsNone(data.request_detail(self.root, "p1", "R-404"))

    def test_projects_skip_underscore_folders(self):
        (self.root / "projects" / "_watch" / "98-Bus").mkdir(parents=True)
        (self.root / "projects" / "_watch" / "98-Bus" / "events.jsonl").write_text("", "utf-8")
        self.assertEqual(data.projects(self.root), ["p1"])

    # ── 감시(watch) 진행 표시 ──
    NOW = dt.datetime(2026, 12, 21, 12, 0, 0, tzinfo=dt.timezone.utc)

    def put_status(self, content=None, age=10, raw=None):
        d = self.root / "projects" / "p1" / "98-Bus" / "watch"
        d.mkdir(exist_ok=True)
        if raw is None:
            raw = json.dumps({"at": (self.NOW - dt.timedelta(seconds=age)).isoformat(), "watch_off": False,
                              "runner_off": False, "programs": [], "stage_table": {}, **(content or {})})
        (d / "status.json").write_text(raw, "utf-8")

    def test_watch_missing_file_is_stale(self):
        self.assertTrue(data.watch(self.root / "projects" / "p1", self.NOW)["stale"])

    def test_watch_old_file_is_stale(self):
        self.put_status(age=121)
        self.assertTrue(data.watch(self.root / "projects" / "p1", self.NOW)["stale"])
        self.put_status(age=119)
        self.assertFalse(data.watch(self.root / "projects" / "p1", self.NOW)["stale"])

    def test_broken_status_json_is_stale(self):
        for raw in ('{"at": "2026-12-21T1', "[]", '{"at": 5}', '{"at": "아님"}', '{"requests": [1, "x"]}'):
            self.put_status(raw=raw)
            self.assertTrue(data.watch(self.root / "projects" / "p1", self.NOW)["stale"], raw)

    def test_state_attaches_progress_to_agent(self):
        req = {"req_id": "R-3", "agent": "mech", "topic": "mech.detail", "stage": "case", "stage_name": "케이스",
               "stage_no": 2, "stage_total": 5, "pct": 40, "eta": 600, "delayed": ["stage_over"], "elapsed": 300}
        self.put_status({"requests": [req], "stage_table": {"R-3": [{"stage": "case", "name": "케이스", "secs": 60, "median": 50}]}})
        s = data.state(self.root, "p1", REG, now=self.NOW)
        p = {a["key"]: a for a in s["agents"]}
        self.assertEqual({k: p["mech"]["progress"][k] for k in ("stage_name", "stage_no", "stage_total", "pct", "eta", "delayed")},
                         {"stage_name": "케이스", "stage_no": 2, "stage_total": 5, "pct": 40, "eta": 600, "delayed": ["stage_over"]})
        self.assertIsNone(p["parts"]["progress"])
        self.assertFalse(s["watch"]["stale"])
        self.assertEqual(s["watch"]["stage_table"]["R-3"][0]["median"], 50)

    def test_state_stale_hides_progress(self):
        self.put_status({"requests": [{"req_id": "R-3", "agent": "mech", "stage_name": "케이스"}]}, age=500)
        s = data.state(self.root, "p1", REG, now=self.NOW)
        self.assertTrue(s["watch"]["stale"])
        self.assertNotIn("requests", s["watch"])
        self.assertTrue(all(a["progress"] is None for a in s["agents"]))

    def test_state_without_watch_file_still_works(self):
        s = data.state(self.root, "p1", REG, now=self.NOW)
        self.assertTrue(s["watch"]["stale"])
        self.assertEqual(sorted(r["id"] for r in s["requests"]), ["R-1", "R-2", "R-3", "R-4", "R-5"])
        self.assertEqual(s["agents"][0]["key"], "requirements")

    def test_artifact_only_inside_project(self):
        pdir = Path(self.root) / "projects" / "p1"
        (pdir / "a.png").write_bytes(b"PNG")
        (Path(self.root) / "secret.txt").write_text("x", "utf-8")
        arts = [{"path": "a.png"}, {"path": "projects/p1/a.png"}, {"path": "../../secret.txt"},
                {"path": str(Path(self.root) / "secret.txt")}, {"path": "a.step"}, "x"]
        (pdir / "99-Agent" / "R-1.11.json").write_text(json.dumps({"summary": "s", "artifacts": arts}), "utf-8")
        d = data.request_detail(self.root, "p1", "R-1")
        self.assertEqual([a["view"] for a in d["results"][-1]["artifacts"][:5]], ["img", "img", None, None, None])
        self.assertEqual(data.artifact(self.root, "p1", "R-1", 1), (b"PNG", "image/png"))
        for n in (2, 3, 4, 5, 99):
            self.assertIsNone(data.artifact(self.root, "p1", "R-1", n))

    def test_converted_artifact(self):
        """KiCad·STEP은 바꾼 조각을 보낸다. 변환이 실패하거나 조각 이름이 이상하면 없는 것으로 답한다."""
        pdir = Path(self.root) / "projects" / "p1"
        (pdir / "b.kicad_sch").write_text("x", "utf-8")
        (pdir / "99-Agent" / "R-1.11.json").write_text(json.dumps({"artifacts": [{"path": "b.kicad_sch"}]}), "utf-8")
        self.assertEqual(data.request_detail(self.root, "p1", "R-1")["results"][-1]["artifacts"][0]["view"], "eda")

        def ok(f, tmp):
            (tmp / "out").mkdir()
            (tmp / "out" / "meta.json").write_bytes(b"{}")
            (tmp / "out" / "sch-0.svg").write_bytes(b"<svg/>")
            return tmp / "out"

        def bad(f, tmp):
            raise ValueError
        with mock.patch.object(data, "VIEW_CACHE", Path(self.root) / "cache"):
            with mock.patch.dict(data.CONVERT, {".kicad_sch": (bad, "meta.json")}):
                self.assertIsNone(data.artifact(self.root, "p1", "R-1", 0))
            with mock.patch.dict(data.CONVERT, {".kicad_sch": (ok, "meta.json")}):
                self.assertEqual(data.artifact(self.root, "p1", "R-1", 0), (b"{}", "application/json; charset=utf-8"))
            with mock.patch.dict(data.CONVERT, {".kicad_sch": (bad, "meta.json")}):  # 두 번째부터는 보관본
                self.assertEqual(data.artifact(self.root, "p1", "R-1", 0, "sch-0.svg"), (b"<svg/>", "image/svg+xml"))
                for part in ("../meta.json", "nope.svg", "meta.txt", "a/b.svg"):
                    self.assertIsNone(data.artifact(self.root, "p1", "R-1", 0, part))

    def test_pcb_meta(self):
        """풋프린트 상자는 돌린 패드까지, 넷 이름의 {slash}는 /로."""
        tree = data._sexp("""(kicad_pcb (layers (0 "F.Cu" signal) (5 "F.SilkS" user "F.Silkscreen") (1 "F.Mask" user))
          (segment (start 0 0) (end 1 0) (width 0.2) (layer "F.Cu") (net "A{slash}B"))
          (via (at 1 0) (size 0.6) (net "A{slash}B"))
          (footprint "R" (at 10 10 90) (property "Reference" "R1")
            (pad "1" smd rect (at -1 0) (size 0.8 1) (net "A{slash}B")) (pad "2" smd rect (at 1 0) (size 0.8 1))))""")
        layers, fps, nets, pads = data._pcb_meta(tree)
        self.assertEqual(layers, [("F.Cu", "F.Cu"), ("F.SilkS", "F.Silkscreen")])
        self.assertEqual(fps, {"R1": [9.5, 8.5, 10.5, 11.5]})  # 90도 돌아 패드가 위아래로
        self.assertEqual(nets, {"A/B": {"l": [[0, 0, 1, 0, 0.2, "F.Cu"]], "c": [[1, 0, 0.3]], "p": [["R1", 0]]}})
        self.assertEqual(data._pcb_meta(data._sexp('(kicad_pcb (footprint "M" (at 0 0) (property "Reference" "M1") (pad "1" smd custom (at 1 0 90) (size 0.1 0.1) (primitives (gr_poly (pts (xy 0 0) (xy 1 0) (xy 1 1)))))))'))[3]["M1"][0][8],
                         ["p", 1, 0, 1, -1, 2, -1])  # 도형으로 적힌 패드는 패드 각도로 돌려서
        self.assertEqual(pads, {"R1": [[10, 11, 0.8, 1, 0, 0, "1", "*"], [10, 9, 0.8, 1, 0, 0, "2", "*"]]})  # 부품 강조는 패드 모양으로

    def test_sheet_meta(self):
        """선의 넷은 닿은 핀에서 얻는다. 접점으로 이어진 선도 같은 넷, 핀이 없으면 라벨."""
        tree = data._sexp("""(kicad_sch (lib_symbols (symbol "Device:R"
            (symbol "R_0_1" (rectangle (start -1 -2.5) (end 1 2.5)))
            (symbol "R_1_1" (pin passive line (at 0 3.8 270) (length 1.3) (number "1"))
                            (pin passive line (at 0 -3.8 90) (length 1.3) (number "2")))))
          (symbol (lib_id "Device:R") (at 50 50 90) (unit 1) (property "Reference" "R?")
            (instances (project "p" (path "/a" (reference "R7") (unit 1)))))
          (wire (pts (xy 46.2 50) (xy 40 50))) (wire (pts (xy 43 50) (xy 43 60))) (junction (at 43 50))
          (wire (pts (xy 53.8 50) (xy 60 50)))
          (wire (pts (xy 10 10) (xy 20 10))) (label "LED" (at 15 10 0)))""")
        got = data._sheet_meta(tree, {("R7", "1"): "VIN", ("R7", "2"): "OUT"}, ["VIN", "OUT", "/UI/LED"])
        self.assertEqual(got["syms"][0][:5], ["R7", 45.6, 48.4, 54.4, 51.6])
        hull = got["syms"][0][5]  # 윤곽: 핀 끝 둘 + 몸통 네 모서리 = 육각형
        self.assertEqual(len(hull), 12)
        self.assertIn(46.2, hull)
        shapes = got["syms"][0][6]  # 강조는 심벌 그림 그대로: 닫힌 몸통 + 핀 둘
        self.assertEqual([s[0] for s in shapes], [1, 0, 0])
        self.assertEqual(shapes[1][1:], [46.2, 50.0, 47.5, 50.0])
        mid = data._arc((1, 0), (0, 1), (-1, 0), 2)[1]  # 반원의 가운데
        self.assertAlmostEqual(mid[0], 0)
        self.assertAlmostEqual(mid[1], 1)
        self.assertEqual([w[0] for w in got["wires"]], ["VIN", "VIN", "OUT", "/UI/LED"])
        self.assertEqual([t[0] for t in got["tags"]], ["/UI/LED"])  # 라벨도 누를 수 있다
        x0, y0, x1, y1 = got["tags"][0][1:]
        self.assertTrue(x0 <= 15 < x1 and y0 < 10 <= y1)

    def test_step_mesh(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)

            def fake_cli(cmd, **kw):  # 사각형 한 장짜리 바디 둘
                (tmp / "m.obj").write_text("o a\nv 0 0 0\nv 1 0 0\nv 1 1 0\nv 0 1 0\nf 1//1 2//1 3//1 4//1\no b\nf 1 2 3\n", "utf-8")
            with mock.patch.object(data.subprocess, "run", fake_cli):
                raw = (data._step_mesh(tmp / "x.step", tmp) / "view.bin").read_bytes()
        n = array("I", raw[:4])[0]
        head = json.loads(raw[4:4 + n])
        self.assertEqual(head, {"nv": 4, "ni": 9, "parts": [{"path": ["a"], "n": 6}, {"path": ["b"], "n": 3}]})  # 트리를 못 읽으면 바디 이름만
        self.assertEqual(list(array("I", raw[-36:])), [0, 1, 2, 0, 2, 3, 0, 1, 2])
        self.assertEqual(len(raw), 4 + n + 4 * 12 + 9 * 4)

    def test_step_tree(self):
        """조립 트리: 바디 하나짜리 부품은 부품 이름, 여럿이면 바디 이름까지. 같은 이름의 n번째는 " (n)"."""
        step = """
#1=PRODUCT('id','ASM',$,(#90));
#2=PRODUCT_DEFINITION_FORMATION('',$,#1);
#3=PRODUCT_DEFINITION('id','ASM',#2,#91);
#4=PRODUCT_DEFINITION_SHAPE('',$,#3);
#5=SHAPE_REPRESENTATION('',(#92),#93);
#6=SHAPE_DEFINITION_REPRESENTATION(#4,#5);
#11=PRODUCT('id','TRAY',$,(#90));
#12=PRODUCT_DEFINITION_FORMATION('',$,#11);
#13=PRODUCT_DEFINITION('id','TRAY',#12,#91);
#14=PRODUCT_DEFINITION_SHAPE('',$,#13);
#15=SHAPE_REPRESENTATION('',(#92),#93);
#16=SHAPE_DEFINITION_REPRESENTATION(#14,#15);
#17=ADVANCED_BREP_SHAPE_REPRESENTATION('',(#18),#93);
#18=MANIFOLD_SOLID_BREP('\\X2\\BCF8CCB4\\X0\\1',#94);
#19=SHAPE_REPRESENTATION_RELATIONSHIP('SRR','None',#15,#17);
#21=PRODUCT('id','PCB',$,(#90));
#22=PRODUCT_DEFINITION_FORMATION('',$,#21);
#23=PRODUCT_DEFINITION('id','PCB',#22,#91);
#24=PRODUCT_DEFINITION_SHAPE('',$,#23);
#25=SHAPE_REPRESENTATION('',(#92),#93);
#26=SHAPE_DEFINITION_REPRESENTATION(#24,#25);
#27=ADVANCED_BREP_SHAPE_REPRESENTATION('',(#28,#29),#93);
#28=MANIFOLD_SOLID_BREP('\\X2\\BCF8CCB4\\X0\\1',#94);
#29=MANIFOLD_SOLID_BREP('\\X2\\BCF8CCB4\\X0\\2',#94);
#30=SHAPE_REPRESENTATION_RELATIONSHIP('SRR','None',#25,#27);
#40=NEXT_ASSEMBLY_USAGE_OCCURRENCE('TRAY:1','TRAY:1','TRAY:1',#3,#13,'TRAY:1');
#41=NEXT_ASSEMBLY_USAGE_OCCURRENCE('PCB:1','PCB:1','PCB:1',#3,
  #23,'PCB:1');
"""
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "a.step"
            f.write_text(step, "utf-8")
            self.assertEqual(data._step_tree(f), {"본체1": ["ASM", "TRAY:1"], "본체1 (2)": ["ASM", "PCB:1", "본체1 (2)"],
                                                  "본체2": ["ASM", "PCB:1", "본체2"]})

    def test_lanes(self):
        got = data.lanes([("M", ["C", "X"]), ("C", ["A"]), ("X", ["A"]), ("A", [])])
        self.assertEqual(got, {"M": 0, "C": 0, "X": 1, "A": 0})

    def test_missing_git_gives_empty(self):
        reg = data.registry(self.root, "no-such-ref")
        self.assertFalse(any(reg["defs"].values()))
        self.assertEqual(data.agent_detail(self.root, "no-such-ref", "pcb", reg)["commits"], [])
        self.assertEqual(data.git_graph(self.root)["commits"], [])

    def test_usage(self):
        home = self.root / "home"
        d = home / "projects" / (data.re.sub(r"[^A-Za-z0-9]", "-", str(self.root)) + "-wt")
        d.mkdir(parents=True)
        line = {"timestamp": "2026-12-17T03:00:00Z", "requestId": "q1",
                "message": {"id": "m1", "usage": {"input_tokens": 10, "output_tokens": 5, "cache_read_input_tokens": 100}}}
        (d / "s.jsonl").write_text("\n".join([json.dumps(line), json.dumps(line), "깨진 줄 \"usage\""]), "utf-8")
        u = data.usage(self.root, home, dt.date(2026, 12, 17))
        self.assertEqual(u["cost"], {"today": 3.5, "week": 7.5, "total": 15.5})
        self.assertEqual(u["by_agent"][0], ["sch", 8.0])
        self.assertEqual(u["tokens"]["week"], [10, 5, 0, 100])  # 같은 응답 두 줄은 한 번만
        self.assertEqual(u["tok_agents"], [["direct", 115]])

    def test_tokens_per_agent_from_session_id(self):
        home = self.root / "home"
        d = home / "projects" / data.re.sub(r"[^A-Za-z0-9]", "-", str(self.root))
        (d / "sid-1" / "subagents").mkdir(parents=True)
        line = lambda mid, n: json.dumps({"timestamp": "2026-12-17T03:00:00Z", "requestId": mid,
                                          "message": {"id": mid, "usage": {"input_tokens": n, "output_tokens": 1}}})
        (d / "sid-1.jsonl").write_text(line("a", 10), "utf-8")
        (d / "sid-1" / "subagents" / "agent-x.jsonl").write_text(line("b", 20), "utf-8")
        (d / "chat.jsonl").write_text(line("c", 300), "utf-8")
        p = self.root / "projects" / "p1" / "98-Bus" / "04-Closed" / "R-1.json"
        r = json.loads(p.read_text("utf-8"))
        r["session_id"] = "sid-1"
        p.write_text(json.dumps(r), "utf-8")
        idx = data.session_index(self.root, home)
        self.assertEqual(len(idx["sid-1"]), 2)
        agents = {a["key"]: a for a in data.state(self.root, "p1", REG, idx)["agents"]}
        self.assertEqual(agents["parts"]["tok"], [30, 2, 0, 0])
        u = data.usage(self.root, home, dt.date(2026, 12, 17), REG)
        self.assertEqual(u["tok_agents"], [["parts", 32], ["direct", 301]])
        self.assertEqual(sum(u["tokens"]["total"]), 333)

    def test_commit_detail_leaves_out_handoff(self):
        import subprocess
        repo = self.root / "repo"
        (repo / "docs").mkdir(parents=True)
        (repo / "dashboard").mkdir()
        (repo / "docs" / "HANDOFF.md").write_text("기록\n", "utf-8")
        (repo / "dashboard" / "a.py").write_text("x = 1\ny = 2\n", "utf-8")
        g = lambda *a: subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *a],
                                      capture_output=True, check=True)
        g("init", "-q")
        g("add", "-A")
        g("commit", "-q", "-m", "제목 줄", "-m", "본문")
        sha = data.git(repo, "rev-parse", "HEAD").strip()
        c = data.commit_detail(repo, sha)
        self.assertEqual((c["subject"], c["body"], c["handoff"]), ("제목 줄", "본문", True))
        self.assertEqual(c["files"], [{"path": "dashboard/a.py", "add": 2, "del": 0}])
        self.assertEqual(c["groups"], [{"dir": "dashboard", "files": 1, "add": 2, "del": 0}])
        self.assertIsNone(data.commit_detail(repo, "0" * 40))


class AuthTest(unittest.TestCase):
    def test_password(self):
        h = server.hash_password("correct horse")
        self.assertTrue(h.startswith("pbkdf2$200000$"))
        self.assertTrue(server.verify_password("correct horse", h))
        self.assertFalse(server.verify_password("wrong", h))
        self.assertFalse(server.verify_password("x", "garbage"))

    def test_lockout_and_expiry(self):
        a = server.Auth("u", server.hash_password("pw-pw-pw-pw-"))
        for _ in range(5):
            self.assertIsNone(a.login("1.1.1.1", "u", "bad", 1000))
        self.assertTrue(a.locked("1.1.1.1", 1000))
        self.assertIsNone(a.login("1.1.1.1", "u", "pw-pw-pw-pw-", 1001))  # 맞는 비밀번호도 잠긴 동안은 거부
        self.assertFalse(a.locked("2.2.2.2", 1100))
        tok = a.login("1.1.1.1", "u", "pw-pw-pw-pw-", 1000 + server.LOCK_S + 1)
        self.assertTrue(a.check(tok, 2000))
        self.assertFalse(a.check(tok, 2000 + server.SESSION_S + 1))
        self.assertFalse(a.check(None, 0))
        self.assertIsNone(a.login("3.3.3.3", "other", "pw-pw-pw-pw-", 5000))

    def test_at_most_two_ips_at_once(self):
        a = server.Auth("u", "x")
        self.assertTrue(a.admit("1.1.1.1", 1000))
        self.assertTrue(a.admit("2.2.2.2", 1001))
        self.assertFalse(a.admit("3.3.3.3", 1002))
        self.assertTrue(a.admit("1.1.1.1", 1003))  # 이미 보고 있는 IP는 계속 통과
        a.logout(None, "2.2.2.2")
        self.assertTrue(a.admit("3.3.3.3", 1004))  # 로그아웃하면 자리가 난다
        self.assertFalse(a.admit("4.4.4.4", 1005))
        self.assertTrue(a.admit("4.4.4.4", 1004 + server.ACTIVE_S + 1))  # 요청이 끊긴 IP는 시간이 지나면 빠진다

    def test_parallel_guesses_cannot_pass_lockout(self):
        a = server.Auth("u", server.hash_password("pw-pw-pw-pw-"))
        calls, real = [], server.verify_password
        server.verify_password = lambda pw, stored: calls.append(pw) or real(pw, stored)
        try:
            ts = [threading.Thread(target=a.login, args=("9.9.9.9", "u", "bad", 1000)) for _ in range(40)]
            for t in ts:
                t.start()
            for t in ts:
                t.join()
        finally:
            server.verify_password = real
        self.assertEqual(len(calls), server.MAX_FAILS)
        self.assertTrue(a.locked("9.9.9.9", 1000))


class HttpTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        make_project(root)
        cfg = {"root": str(root), "repo": str(root), "ref": "none", "tls": False}
        cls.auth = server.Auth("u", server.hash_password("pw-pw-pw-pw-"))
        cls.httpd = server.Server(("127.0.0.1", 0), server.make_handler(cfg, cls.auth))
        server.log = lambda msg: None
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.tmp.cleanup()

    def call(self, method, path, body=None, headers=None):
        c = http.client.HTTPConnection("127.0.0.1", self.httpd.server_address[1], timeout=10)
        c.request(method, path, body, headers or {})
        r = c.getresponse()
        out = (r.status, dict(r.getheaders()), r.read())
        c.close()
        return out

    def test_everything_needs_login(self):
        self.assertEqual(self.call("GET", "/api/state?project=p1")[0], 401)
        self.assertEqual(self.call("GET", "/api/projects")[0], 401)
        self.assertEqual(self.call("GET", "/app.js")[0], 302)
        self.assertEqual(self.call("GET", "/../server.py")[0], 302)
        self.assertEqual(self.call("GET", "/login")[0], 200)
        self.assertEqual(self.call("GET", "/api/state?project=p1", headers={"Cookie": "sid=guess"})[0], 401)

    def test_login_flow_and_input_checks(self):
        form = {"Content-Type": "application/x-www-form-urlencoded"}
        st, h, _ = self.call("POST", "/login", "user=u&password=nope", form)
        self.assertEqual((st, h["Location"]), (303, "/login?e=1"))
        st, h, _ = self.call("POST", "/login", "user=u&password=pw-pw-pw-pw-", {**form, "Origin": "https://evil.example"})
        self.assertEqual(st, 403)
        st, h, _ = self.call("POST", "/login", "user=u&password=pw-pw-pw-pw-", form)
        self.assertEqual((st, h["Location"]), (303, "/"))
        self.assertIn("HttpOnly; SameSite=Strict", h["Set-Cookie"])
        ck = {"Cookie": h["Set-Cookie"].split(";")[0]}
        st, h, body = self.call("GET", "/api/state?project=p1", headers=ck)
        self.assertEqual(st, 200)
        self.assertEqual(len(json.loads(body)["agents"]), 11)
        self.assertIn("default-src 'self'", h["Content-Security-Policy"])
        self.assertEqual(self.call("GET", "/api/state?project=p1", headers={**ck, "If-None-Match": h["ETag"]})[0], 304)
        for bad in ("/api/state?project=..", "/api/state?project=nobus", "/api/state",
                    "/api/request?project=p1&id=../../x", "/api/request?project=p1&id=R-1/..",
                    "/api/request?project=p1&id=R-1%0A", "/api/artifact?project=p1&id=R-1&n=x",
                    "/api/artifact?project=p1&id=../x&n=0", "/api/agent?name=x",
                    "/api/commit?h=--all", "/api/commit?h=HEAD", "/api/commit?h=abc"):
            self.assertEqual(self.call("GET", bad, headers=ck)[0], 400, bad)
        self.assertEqual(self.call("GET", "/api/request?project=p1&id=R-404", headers=ck)[0], 404)
        self.assertEqual(self.call("GET", "/server.py", headers=ck)[0], 404)
        st, h, body = self.call("GET", "/fonts/IBMPlexMono-Medium.woff2")  # 글꼴은 로그인 없이
        self.assertEqual((st, h["Content-Type"], body[:4]), (200, "font/woff2", b"wOF2"))
        self.assertEqual(self.call("GET", "/fonts/../server.py", headers=ck)[0], 404)
        self.assertEqual(self.call("GET", "/static/../server.py", headers=ck)[0], 404)
        self.assertEqual(self.call("GET", "/api/request?project=p1&id=R-1", headers=ck)[0], 200)
        self.assertEqual(self.call("POST", "/logout", "", ck)[0], 303)
        self.assertEqual(self.call("GET", "/api/projects", headers=ck)[0], 401)


if __name__ == "__main__":
    unittest.main()
