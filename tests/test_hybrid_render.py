import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import hybrid_render as render


class RenderChecks(unittest.TestCase):
    def setUp(self):
        self.folder = ROOT / "examples/v023"
        self.plan = json.loads((self.folder / "hybrid-16x9.json").read_text())

    def test_data_requires_input_and_source(self):
        shot = self.plan["shots"][2]
        for key in ("bars", "source", "unit"):
            value = shot["evidence"].pop(key)
            self.assertTrue(render.check_plan(self.plan))
            shot["evidence"][key] = value

    def test_bad_edge(self):
        plan = json.loads((self.folder / "hybrid-3x4.json").read_text())
        plan["shots"][2]["evidence"]["edges"][0][0] = "unknown"
        self.assertTrue(render.check_plan(plan))

    @unittest.skipUnless((render.visual.API / "catalog.json").exists(), "optional submodule")
    def test_replay_search_and_verify_ids(self):
        def verify():
            render.verify_library(self.plan, self.folder / "study.json", ROOT / "knowledge/creative-research/methods")
        verify()
        for key, value in (("creative_methods", ["invalid"]), ("visual_query", "absentxyz"),
                           ("motion_prompt_ids", ["999"])):
            record = self.plan["library"]
            old, record[key] = record[key], value
            with self.assertRaises(ValueError):
                verify()
            record[key] = old
        self.plan["shots"][1]["motion_id"] = "007"
        with self.assertRaises(ValueError):
            verify()

    def test_reject_demo_and_mock_media(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = self.plan["shots"][2]
            with self.assertRaises(ValueError):
                render.verify_media({"shots": [data]}, root)
            path = root / "test.mp4"
            path.touch()
            shot = {"kind": "breath", "src": path.name}
            for mock, link in [(True, "https://example.com"), (False, "mock://test")]:
                path.with_suffix(".mp4.json").write_text(json.dumps({"mock": mock, "hit": {"link": link}}))
                with self.assertRaises(ValueError):
                    render.verify_media({"shots": [shot]}, root)
