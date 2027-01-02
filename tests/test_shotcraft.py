from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import shotcraft
from shotcraft_draft import clock


class ShotcraftTests(unittest.TestCase):
    def test_full_index(self):
        rows = list(shotcraft.search(""))
        self.assertEqual(len(rows), 124)
        self.assertEqual(len({r["category"] for r in rows}), 10)
        previews = [url for r in rows for url in r["previews"].values()]
        self.assertEqual(len(set(previews)), 150)
        self.assertTrue(all(url.startswith(shotcraft.GALLERY+"media/") for url in previews))

    def test_search(self):
        self.assertIn("scanline-annotate-focus", [r["name"] for r in shotcraft.search("扫描", "effects")])
        self.assertEqual(list(shotcraft.search("whip-pan"))[0]["name"], "shot-transitions")

    def test_review(self):
        revision, _ = shotcraft.index()
        item = dict(card="shot-transitions", variant="whip-pan", cue=1, purpose="转向结果",
                    change="固定方向", check="停止后能否看清结果")
        data = dict(revision=revision, shots=[item])
        shotcraft.validate(data, 1)
        self.assertIn(item["check"], shotcraft.checks(data)[0])
        for patch in (dict(cue=2), dict(variant="nonexistent"), dict(change=" ")):
            with self.assertRaises(ValueError):
                shotcraft.validate(dict(data, shots=[dict(item, **patch)]), 1)

    def test_frame_ranges(self):
        plan = dict(fps=24, cuts=[0, 122, 504], captions=[[0, 72, "问题"]])
        us = clock(plan)
        self.assertEqual(us(504), 21000000)
        for patch in (dict(cuts=[0, 0]), dict(captions=[[0, 70, "甲"], [69, 85, "乙"]])):
            with self.assertRaises(ValueError):
                clock(dict(plan, **patch))
