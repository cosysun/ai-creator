"""Independent animation and editorial checks. No cloud calls or approvals."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import shutil
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import creative
import director
import studio
from narration import script_lines

DEMO = ROOT / "examples/skills"


class DirectorTests(unittest.TestCase):
    def setUp(self):
        self.options = json.loads((DEMO / "pitches.json").read_text("utf-8"))
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_history_limit_and_current_episode(self):
        for i in range(13):
            d = self.root / str(i)
            d.mkdir()
            f = d/"direction.json"
            f.write_text(json.dumps(self.options[0]))
            os.utime(f, (100+i, 100+i))
        prior = creative.history(self.root, "11")
        self.assertEqual(len(prior), 10)
        self.assertEqual(prior[0][0], "12")
        self.assertNotIn("11", dict(prior))
        self.assertTrue(creative.audit(self.options, prior)["warnings"])

    def test_audit(self):
        self.assertFalse(creative.audit(self.options, [])["warnings"])
        self.options[1]["opening"] = self.options[0]["opening"]
        for shot in self.options[2]["shots"][:3]:
            shot["layout"] = "书封"
        self.options[0]["shots"][0]["action"] = self.options[0]["shots"][0]["line"]
        self.assertEqual(len(creative.audit(self.options, [])["warnings"]), 3)
        with self.assertRaises(ValueError):
            creative.audit(self.options[:2], [])

    def test_board_detects_duplicate_text_and_layout(self):
        lines = ["今天开会。"] * 9
        notes = director.board_notes(studio.default_board(lines), lines)
        self.assertTrue(any("连续" in item for item in notes))
        self.assertTrue(any("标题" in item for item in notes))
        self.assertTrue(any("重复" in item for item in notes))

    def test_preview_does_not_overwrite(self):
        with self.assertRaisesRegex(ValueError, "输出已存在"):
            director.animatic(DEMO/"intern.mjs", self.root)

    @unittest.skipUnless(shutil.which("node"), "Node required")
    def test_stage_timing_and_captions(self):
        for opt in self.options:
            pub = self.root / opt["id"]
            pub.mkdir()
            lines = [x["line"] for x in opt["shots"]]
            self.assertEqual(script_lines("\n".join(lines)), lines)
            cues = [dict(at=2+i*4, end=5+i*4, text=s) for i,s in enumerate(lines)]
            cfg = dict(width=720, fps=30, cues=cues, frames=26, credit="测试")
            cut = director.frames(DEMO/(opt["id"]+".mjs"), cfg, pub, self.root)
            self.assertEqual(cut["cues"], cues)
            self.assertEqual(len(list((pub/"stage").glob("*.svg"))), 26)
            for i, line in enumerate(lines):
                svg = (pub/"stage"/f"{2+i*4}.svg").read_text("utf-8")
                self.assertIn(line, svg)
            self.assertNotIn(lines[0], (pub/"stage/0.svg").read_text("utf-8"))

    @unittest.skipUnless(shutil.which("node"), "Node required")
    def test_wrong_take_rejected_before_frames(self):
        cfg = dict(width=720, fps=30, cues=[dict(at=0,end=30,text="不同的稿")],
                   frames=30, credit="测试")
        with self.assertRaisesRegex(ValueError, "分镜与口播不一致"):
            director.frames(DEMO/"manual.mjs", cfg, self.root, self.root)
        self.assertFalse((self.root/"stage").exists())
