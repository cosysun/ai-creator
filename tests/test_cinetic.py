import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import cinetic as cn
import creator
import film_qa as qa
import studio


# Synthetic receipts for validation tests only. No production review is signed.
def fixture(form, role):
    form.update(reviewer=role, run_ref="fixture-" + role, verdict="pass")
    form["evidence"] = {k: "fixture " + k for k in form["evidence"]}
    if "cinetic" in form:
        form["cinetic"]["scores"] = dict.fromkeys(cn.rubric(), 1)
        form["cinetic"]["passes"] = {k: "fixture " + k for k in cn.PASSES}
    return form


class CineticTests(unittest.TestCase):
    def test_taste(self):
        subject = {"cinetic": cn.ENGINE}
        expected = qa.packet(subject, [])
        receipt = fixture(qa.packet(subject, []), "critic")
        self.assertEqual(len(cn.rubric()), 20)
        with self.assertRaisesRegex(ValueError, "独立"):
            qa.validate(receipt, expected, ["critic"])
        receipt["issues"] = ["open"]
        with self.assertRaisesRegex(ValueError, "14/20"):
            qa.validate(receipt, expected, [])
        receipt["issues"] = []
        scores = receipt["cinetic"]["scores"]
        scores[cn.rubric()[0]] = True
        with self.assertRaisesRegex(ValueError, "0 或 1"):
            cn.check(receipt)
        for i, key in enumerate(cn.rubric()[:8]):
            scores[key] = 0
            if i == 2:
                self.assertEqual(cn.check(receipt), 17)
            if i == 3:
                with self.assertRaisesRegex(ValueError, "返工"):
                    cn.check(receipt)
        with self.assertRaisesRegex(ValueError, "重构"):
            cn.check(receipt)
        fixture(receipt, "critic")
        receipt["cinetic"]["passes"].pop("motion-2")
        with self.assertRaisesRegex(ValueError, "两轮"):
            cn.check(receipt)
        fixture(receipt, "critic")
        receipt["evidence"].pop(cn.LOCAL[0])
        with self.assertRaisesRegex(ValueError, "证据"):
            qa.validate(receipt, expected, [])

    @unittest.skipUnless(shutil.which("node"), "requires node")
    def test_kit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "film"
            data = dict(frames=123, cues=[], audio_sha256="fixture")
            cn.init(path, data, True)
            self.assertIn("width: 1080, height: 1920", (path / "src/films.ts").read_text())
            self.assertIn("end: 123,", (path / "src/films/main/Film.tsx").read_text())
            self.assertTrue((path / "scripts/frames.mjs").is_file())
            self.assertFalse((path / "node_modules").exists())
            with self.assertRaises(ValueError):
                cn.init(path, data)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe")
                         and importlib.util.find_spec("numpy"), "requires local video tools")
    def test_real_stage_and_review(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(studio, "ROOT", Path(tmp)):
            root = Path(tmp)
            shutil.copytree(ROOT / "templates", root / "templates")
            p = creator.new(root, "test", "fixture")
            (p / "script.md").write_text("检查动画。")
            creator.approve(root, "test", "script.md", "fixture")
            cues = [dict(at=0, end=60, text="检查动画。")]
            args = SimpleNamespace(mode="recorded", take="one", audio=p / "test.wav",
                                   srt=p / "test.srt", board=None, final=False, output="rough")
            args.srt.write_text(studio.srt(cues))
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                            "sine=frequency=440:duration=2", args.audio], check=True)
            studio.record(p, args)
            _, data = studio.load_take(p, args.take)
            work = p / "studio" / "shot"
            cn.init(work, data)
            (work / "scene.py").write_text(
                "import numpy as np\ndef scene(t, f):\n"
                "    x = np.full((1920,1080,3), 235, np.uint8)\n"
                "    x[300:1200,10*f:10*f+400]=[20,90,50]\n    return x\n")
            args.cinetic = work / "picture.mp4"
            cn.paint(work, "python", args.cinetic)
            book = dict.fromkeys(studio.style.FIELDS, "fixture")
            book["段落"] = [dict(场景="移动", 截至句=1, 如何延续风格="颜色")]
            creator.save_json(p / "visual-bible.json", book)
            row = dict.fromkeys(studio.mr.FIELDS, "fixture")
            row.update(起始句=1, 截至句=1)
            creator.save_json(p / "motion-plan.json", [row])
            studio.render(p, args)
            proof = p / "exports/rough/cinetic"
            self.assertTrue((proof / "index.html").exists())
            self.assertEqual(qa.read(proof / "report.json")["frames"], 60)
            args.final = args.prepare_review = True
            args.maker, args.motion_preview, args.output = "artist", "rough", "candidate"
            args.keyframes = proof / "overview.png"
            receipt = Path(studio.render(p, args)["review"])
            args.prepare_review = False
            with self.assertRaises(ValueError):
                studio.render(p, args)
            creator.save_json(receipt, fixture(qa.read(receipt), "critic"))
            original = args.cinetic.read_bytes()
            args.cinetic.write_bytes(original + b"changed")
            with self.assertRaisesRegex(ValueError, "重新预览"):
                studio.render(p, args)
            args.cinetic.write_bytes(original)
            studio.render(p, args)
            dest = p / "exports/candidate"
            report = dest / "cinetic/report.json"
            saved = report.read_bytes()
            report.write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "报告已变化"):
                qa.finish(p, dest)
            report.write_bytes(saved)
            form = Path(qa.finish(p, dest)["review"])
            self.assertFalse((dest / "approved.mp4").exists())
            creator.save_json(form, fixture(qa.read(form), "critic"))
            with self.assertRaisesRegex(ValueError, "独立"):
                qa.finish(p, dest, True)
            creator.save_json(form, fixture(qa.read(form), "final-reviewer"))
            self.assertTrue(qa.finish(p, dest, True)["final"])
