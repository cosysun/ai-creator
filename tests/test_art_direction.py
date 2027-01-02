import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import art_direction as art
import visual_style as style


class ArtDirectionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.p = Path(temp.name)
        self.folder = self.p / "art-01"
        self.script = self.p / "script.md"
        self.script.write_text("# 标题\nRAG 检索。再回答。", encoding="utf8")

    def test_local_adapter_reads_data_only(self):
        atlas = self.p / "atlas.js"
        row = dict(id="500", name="样例", colors=["#122334"], keys=["砂砾"], scenes=["private"])
        atlas.write_text("const ATLAS=" + json.dumps([row]) + ";")
        rows = art.catalog(atlas)
        self.assertNotIn("scenes", rows["500"])
        self.assertEqual(list(art.search(rows, "砂砾"))[0][0], "500")
        self.assertEqual(art.recommend({**art.catalog(None), **rows}, "砂砾", [], {})[0][1], "500")
        atlas.write_text(atlas.read_text() + "alert(1)")
        with self.assertRaises(ValueError):
            art.catalog(atlas)
        atlas.write_text("const ATLAS=" + json.dumps([row, row]) + ";")
        with self.assertRaises(ValueError):
            art.catalog(atlas)

    def test_preferences_and_repeat_penalty(self):
        rows = art.catalog(None)
        self.assertEqual(art.recommend(rows, "RAG", ["106"], {"prefer": ["111"]})[0][1], "111")
        self.assertNotIn("111", [r[1] for r in art.recommend(rows, "检索", [], {"avoid": ["111"]})])

    def make(self):
        return art.plan(self.p, self.folder, None, "取出卡片", "3:4", [], {})

    def test_no_implicit_selection_or_overwrite(self):
        choices = self.make()
        self.assertEqual(len(choices), 3)
        self.assertEqual(choices[0]["draft"]["段落"][0]["截至句"], 2)
        self.assertFalse((self.p / "visual-bible.json").exists())
        with self.assertRaises(FileExistsError):
            self.make()
        with self.assertRaises(ValueError):
            art.select(self.p, self.folder, "111", "缺样张")
        self.script.write_text("已变化")
        with self.assertRaisesRegex(ValueError, "口播"):
            art.select(self.p, self.folder, "111", "测试")

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "media tools")
    def test_real_frames_and_review(self):
        choices = self.make()
        for c, color in zip(choices, ["red", "blue", "green"]):
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                            "color=c=" + color + ":s=96x128", "-frames:v", "1", "-threads", "1",
                            str(self.folder / (c["id"] + ".png"))], check=True)
        with self.assertRaisesRegex(ValueError, "画幅"):
            art.frame_info(self.folder / "111.png", "16:9")
        art.select(self.p, self.folder, "111", "图层清晰")
        book = style.load(self.p, 2)
        self.assertTrue(any("材质" in t for t in style.checks(book)))
        ref = self.folder / "111.png"
        film = self.p / "test.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-loop", "1", "-i", str(ref), "-t", "1",
                        "-pix_fmt", "yuv420p", str(film)], check=True)
        report = style.sample_style(self.p, book, [{}, {"at": 2, "end": 12}], film)
        self.assertAlmostEqual(report[0]["color_distance"], 0)
        with self.assertRaises(FileExistsError):
            art.select(self.p, self.folder, "211", "已有手册")
        shutil.copyfile(self.folder / "211.png", ref)
        with self.assertRaisesRegex(ValueError, "变化"):
            style.load(self.p, 2)
        with self.assertRaisesRegex(ValueError, "重复"):
            art.select(self.p, self.folder, "111", "重复样张")
