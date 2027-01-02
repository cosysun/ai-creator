"""Hybrid shot plans, library gate, and segmented score."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from production import audio, hybrid
import visual


class HybridPlanTests(unittest.TestCase):
    def test_sample_plans_pass(self):
        for name in ("hybrid-16x9.json", "hybrid-3x4.json"):
            plan = json.loads((ROOT / "examples" / "v023" / name).read_text(encoding="utf-8"))
            self.assertEqual(hybrid.check_plan(plan), [], name)
            blob = json.dumps(plan)
            self.assertNotRegex(blob, r"/(?:workspace|Users|home)/")
            self.assertNotIn("YOUR_API", blob)

    def test_rejects_missing_library_and_heavy_hud(self):
        plan = json.loads((ROOT / "examples" / "v023" / "hybrid-16x9.json").read_text(encoding="utf-8"))
        broken = dict(plan)
        broken["library"] = {}
        issues = hybrid.check_plan(broken)
        self.assertTrue(any("visual.py" in item for item in issues))
        heavy = json.loads(json.dumps(plan))
        heavy["shots"][0]["hud"]["opacity"] = 0.8
        heavy["shots"][0]["hud"]["box"] = {"x": 0, "y": 0, "w": 1920, "h": 200}
        issues = hybrid.check_plan(heavy)
        self.assertTrue(any("毛玻璃" in item or "安全区" in item for item in issues))

    def test_breath_and_product_rules(self):
        plan = json.loads((ROOT / "examples" / "v023" / "hybrid-16x9.json").read_text(encoding="utf-8"))
        bad = json.loads(json.dumps(plan))
        bad["shots"][3]["duration_ms"] = 800
        bad["shots"][3]["overlay_text"] = "结论"
        bad["shots"][1]["source"] = "unknown"
        issues = hybrid.check_plan(bad)
        self.assertTrue(any("呼吸镜" in item for item in issues))
        self.assertTrue(any("playwright" in item for item in issues))


class LibraryStudyTests(unittest.TestCase):
    @unittest.skipUnless((visual.API / "catalog.json").is_file(), "optional submodule")
    def test_public_study_refs_exist(self):
        index = visual.catalog()
        rows = visual.cards(ROOT / "examples" / "v023" / "study.json", index)
        self.assertGreaterEqual(len(rows), 4)
        queried = [row for row in rows if row["status"] != "弃用" and "推近" in row["action"] + row["intent"]]
        self.assertTrue(queried)


class SegmentedScoreTests(unittest.TestCase):
    def test_acts_change_energy_and_keep_phone_band(self):
        bed, spans = audio.make_segmented_bgm(6.0)
        self.assertEqual([span["id"] for span in spans], ["open", "explain", "close"])
        n = len(bed)
        thirds = [bed[: n // 3], bed[n // 3 : 2 * n // 3], bed[2 * n // 3 :]]
        rms = [float(np.sqrt(np.mean(part * part))) for part in thirds]
        self.assertGreater(rms[0], rms[1])
        spectrum = np.abs(np.fft.rfft(bed))
        freqs = np.fft.rfftfreq(len(bed), 1.0 / audio.RATE)
        low = float(spectrum[freqs < 90].sum())
        mid = float(spectrum[(freqs >= 100) & (freqs <= 10000)].sum())
        self.assertGreater(mid, low * 8)

    def test_default_pulse_bgm_unchanged_and_acts_master(self):
        pulse = audio.make_bgm(1.0)
        self.assertEqual(len(pulse), audio.RATE)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name)
        speech = audio.tone_wav(folder / "speech.wav", seconds=1.6)
        report = audio.master(
            speech,
            folder / "master.wav",
            events=[{"sfx": "pop", "start_ms": 400}],
            bgm=True,
            score="acts",
        )
        self.assertEqual(report["score"], "acts")
        self.assertFalse(report["clipped"])
        self.assertTrue(report["sfx"])


if __name__ == "__main__":
    unittest.main()
