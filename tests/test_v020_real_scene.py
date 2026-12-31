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
                         {"src": "scene.mp4", "startMs": 250, "endMs": 1250, "fps": 30, "width": 160, "height": 90})
        with self.assertRaises(FileExistsError):
            self.prepare()

    def test_no_arbitrary_tapes(self):
        with self.assertRaises(ValueError):
            real_scene.capture_demo("untrusted.tape", self.out)
        with patch("shutil.which", return_value=None), self.assertRaisesRegex(RuntimeError, "vhs"):
            real_scene.capture_demo("terminal", self.out)

    def test_failed_capture_can_retry_and_only_media_survives(self):
        def record(kind, folder, width, height):
            self.assertEqual((width, height), (960, 760))
            (folder / "browser.json").touch()
            (folder / ".playwright-cli").mkdir()
            result = folder / "web.webm"
            result.write_bytes(b"demo")
            return result

        with patch.object(real_scene, "_record", side_effect=record), \
             patch.object(real_scene, "duration", side_effect=[ValueError("invalid"), 2]):
            with self.assertRaises(ValueError):
                real_scene.capture_demo("web", self.out, "stage")
            self.assertEqual(list(self.root.iterdir()), [])
            result = real_scene.capture_demo("web", self.out, "stage")
            self.assertEqual(list(self.out.iterdir()), [result])
            with self.assertRaises(FileExistsError):
                real_scene.capture_demo("web", self.out)
            self.assertEqual(result.read_bytes(), b"demo")

    def test_recorders_receive_custom_dimensions(self):
        def fake(cmd, cwd, **kwargs):
            if "demo.tape" in cmd:
                tape = (cwd / "demo.tape").read_text()
                self.assertIn("Set Width 1080", tape)
                self.assertIn("Set Height 1440", tape)
                (cwd / "terminal.mp4").write_bytes(b"file")
            elif "video-start" in cmd:
                self.assertIn("--size=1080x1440", cmd)
                (cwd / "web.webm").write_bytes(b"file")
            elif cmd[1].endswith("record-demo.cjs"):
                self.assertEqual(cmd[-2:], ["1080", "1440"])
                (cwd / "web.webm").write_bytes(b"file")

        with patch("shutil.which", return_value="demo"), patch("subprocess.run", side_effect=fake), \
             patch("time.sleep"), patch.object(real_scene, "duration", return_value=1):
            for kind in ("web", "terminal", "web-local"):
                output = self.root / kind
                file = real_scene.capture_demo(kind, output, "3:4")
                self.assertEqual(list(output.iterdir()), [file])

    def test_cli_errors(self):
        self.plan.write_text("{")
        for args in (["prepare-scene", str(self.plan)], ["prepare-scene", "missing-plan.json"],
                     ["record-demo", "terminal", "--size", "1x1"]):
            result = subprocess.run([sys.executable, str(ROOT/"scripts/engine.py"), *args, str(self.out)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn("Traceback", result.stderr)
            self.assertFalse(self.out.exists())

    def test_webm_crop_and_fps(self):
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=320x180:d=2",
                        "-c:v", "libvpx-vp9", str(self.root/"test.webm")], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                        "anullsrc=r=48000:cl=mono:d=2", str(self.root/"voice.wav")], check=True)
        with self.assertRaises(ValueError):
            self.prepare(crop=[5000, 0, 8000, 8000])
        self.prepare(video="test.webm", crop=[2500, 0, 5000, 10000], fps=24)
        props = json.loads((self.out/"props.json").read_text())
        self.assertEqual((props["width"], props["height"], props["fps"]), (160, 180, 24))

    def test_odd_rotated_input(self):
        def run(*args):
            subprocess.run(["ffmpeg", "-v", "error", *args], cwd=self.root, check=True)
        run("-f", "lavfi", "-i", "testsrc=s=321x181:d=2", "-c:v", "libx264", "-pix_fmt", "yuv444p", "odd.mp4")
        help_text = subprocess.check_output(["ffmpeg", "-hide_banner", "-h", "full"], text=True)
        if "-display_rotation" in help_text:
            run("-display_rotation:v:0", "90", "-i", "odd.mp4", "-c", "copy", "rotated.mp4")
        else:
            run("-i", "odd.mp4", "-c", "copy", "-metadata:s:v:0", "rotate=90", "rotated.mp4")
        run("-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono:d=2", "voice.wav")
        self.prepare(video="rotated.mp4", review="masked", masks=[[0, 0, 5000, 10000]])
        props = json.loads((self.out/"props.json").read_text())
        self.assertEqual((props["width"], props["height"]), (180, 320))
