import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from production import real_scene


class RealScenes(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.plan = self.root / "plan.json"
        self.out = self.root / "out"
        self.data = dict(video="white.mp4", narration="voice.wav", review="clear",
                         start_ms=250, end_ms=1250, source_ms=100, masks=[])

    def prepare(self, **changes):
        self.plan.write_text(json.dumps({**self.data, **changes}))
        return real_scene.prepare(self.plan, self.out)

    def test_review_and_bounds(self):
        for changes in (dict(review="pending"), dict(review="masked"),
                        dict(masks=[[0, 0, 50, 50]]), dict(source_ms=-1),
                        dict(end_ms=200), dict(start_ms=True),
                        dict(review="masked", masks=[[9900, 0, 200, 300]])):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.prepare(**changes)
        self.assertFalse(self.out.exists())

    def test_mask_and_audio(self):
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                        "color=white:s=160x90:d=2", "-c:v", "libx264", str(self.root/"white.mp4")], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                        "anullsrc=r=48000:cl=mono:d=2", str(self.root/"voice.wav")], check=True)
        with self.assertRaises(ValueError):
            self.prepare(end_ms=3000)
        clip = self.prepare(review="masked", masks=[[0, 0, 5000, 10000]])
        self.assertAlmostEqual(real_scene.duration(clip, "a:0"), 1, places=2)
        frame = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(clip),
                                         "-frames:v", "1", "-pix_fmt", "gray", "-f", "rawvideo", "-"])
        self.assertLess(frame[20], 10)
        self.assertGreater(frame[120], 240)
        self.assertEqual(json.loads((self.out / "props.json").read_text()),
                         {"src": "scene.mp4", "startMs": 250, "endMs": 1250})
        with self.assertRaises(FileExistsError):
            self.prepare()

    def test_no_arbitrary_tapes(self):
        with self.assertRaises(ValueError):
            real_scene.capture_demo("untrusted.tape", self.out)
        with patch("shutil.which", return_value=None), self.assertRaisesRegex(RuntimeError, "vhs"):
            real_scene.capture_demo("terminal", self.out)
