import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

from scripts.solidcraft import make_part, sc

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "pcb_part" / "TYPE-C-31-M-12.dims.yaml"


def run_main(dims, out):
    """(종료 코드, 표준 출력+오류)"""
    buf = io.StringIO()
    buf.reconfigure = lambda **kw: None
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        code = make_part.main(str(dims), str(out))
    return code, buf.getvalue()


def bbox(step):
    b = sc.run([{"command": "inspect.measure", "params": {}}], inp=step)[0]["bodies"]
    return [[min(x["bbox"]["min"][i] for x in b) for i in range(3)], [max(x["bbox"]["max"][i] for x in b) for i in range(3)]]


@unittest.skipUnless(sc.CLI, "solidcraft-cli 없음")
class MakePartTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.out = self.dir / "p.step"

    def test_from_dims_bbox(self):
        code, text = run_main(FIX, self.out)
        self.assertEqual(code, 0, text)
        self.assertIn("dims로 제작", text.splitlines()[-1])
        parts = sc.run([{"command": "component.list", "params": {"bodies": True}}], inp=self.out)[0]["components"]
        self.assertEqual([c["name"] for c in parts if c["bodies"]], ["PART_TYPE-C-31-M-12"])  # 다시 읽은 컴포넌트 이름
        self.assertTrue(self.out.with_suffix(".sc").is_file())

    def test_bbox_mismatch_exit1(self):
        with mock.patch.object(make_part, "expected_bbox", return_value=[[-4.97, -4.1, -0.5], [4.97, 4.1, 3.76]]):
            self.assertEqual(run_main(FIX, self.out)[0], 1)

    def test_openings_and_cylinder(self):
        d = {"mpn": "RING", "body": [{"cyl": {"x": 0, "y": 0, "r": 5, "z": [0, 2]}}, {"box": {"x": [4, 8], "y": [-1, 1], "z": [0, 1]}}],
             "openings": [{"x": 0, "y": 0, "dia": 4}], "pads": [], "holes": [], "silk": [{"arc": {"start": [6, 0], "mid": [0, 6], "end": [-6, 0]}},
                                                                                 {"circle": {"x": 0, "y": 0, "r": 6}}]}
        (self.dir / "r.yaml").write_text(yaml.safe_dump(d), encoding="utf-8")
        code, text = run_main(self.dir / "r.yaml", self.out)
        self.assertEqual(code, 0, text)
        res = sc.run([{"command": "inspect.measure", "params": {}}], inp=self.out)[0]["bodies"]
        self.assertEqual(len(res), 1)
        # 원기둥 π25·2 + 상자 4×2×1 − 겹침 − 구멍 π4·2
        self.assertTrue(125 < res[0]["volume_mm3"] < 125 + 8 + 20, res[0]["volume_mm3"])

    def test_zero_length_silk(self):  # 실제 dims의 1번 핀 표시가 길이 0 선으로 온다
        d = {"mpn": "DOT", "body": [{"box": {"x": [-1, 1], "y": [-1, 1], "z": [0, 1]}}], "pads": [], "holes": [],
             "silk": [{"line": [[-0.62, 1.41], [-0.62, 1.41]]}, {"line": [[-1, 1.4], [1, 1.4]]}]}
        (self.dir / "z.yaml").write_text(yaml.safe_dump(d), encoding="utf-8")
        code, text = run_main(self.dir / "z.yaml", self.out)
        self.assertEqual(code, 0, text)

    def test_origin_shift(self):
        src = self.dir / "src.step"
        sc.run([{"command": "solid.box", "params": {"length": 4, "width": 2, "height": 1, "corner": [1, 1, 0]}}], out=[src])
        d = {"mpn": "M1", "step_source": "src.step", "origin_shift": [5, 6], "body": [{"box": {"x": [6, 10], "y": [7, 9], "z": [0, 1]}}],
             "pads": [], "holes": [], "silk": []}
        (self.dir / "m.yaml").write_text(yaml.safe_dump(d), encoding="utf-8")
        code, text = run_main(self.dir / "m.yaml", self.out)
        self.assertEqual(code, 0, text)
        self.assertIn("원본 STEP", text)
        self.assertEqual([round(g - w, 3) for g, w in zip(bbox(self.out)[0], bbox(src)[0])], [5, 6, 0])

    def test_missing_dims_exit2(self):
        self.assertEqual(run_main(self.dir / "없음.yaml", self.out)[0], 2)


if __name__ == "__main__":
    unittest.main()
