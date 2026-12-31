import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from production import real_scene


class FocusTests(unittest.TestCase):
    cue = dict(at=[100, 300, 500, 700], rect=[7000, 2000, 3000, 4000], zoom=2)

    def test_bad_tracks(self):
        for value in [None, {}, [None], [self.cue, self.cue],
                      *[[dict(self.cue, zoom=z)] for z in [True, 0, 3, float("nan")]],
                      [dict(self.cue, rect=[8000, 100, 3000, 200])],
                      [dict(self.cue, at=[0, 10, 10, 400])],
                      [dict(self.cue, at=[0, 10, 20, 1001])]]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                real_scene.focus_track({"focus": value}, 1000)

    def test_local_track_after_crop(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=320x180:d=2",
                            "-f", "lavfi", "-i", "anullsrc=d=2", str(root/"input.mp4")], check=True)
            plan = dict(video="input.mp4", narration="input.mp4", start_ms=900, end_ms=1900,
                        source_ms=0, review="masked", masks=[[0,0,1000,10000]],
                        crop=[0,0,5000,10000], focus=[self.cue])
            (root/"plan.json").write_text(json.dumps(plan))
            real_scene.prepare(root/"plan.json", root/"ready")
            props = json.loads((root/"ready/props.json").read_text())
            self.assertEqual(props["focus"], [self.cue])
            self.assertEqual((props["startMs"], props["width"]), (900, 160))
