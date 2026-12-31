"""Offline v0.19 engine tests. No live TTS keys."""

import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from production import audio, brandkit, capture, config, cover, diversity, doubao, layout, motion, qa, sfx, sfx_events, timestamps, tts


class LayoutTests(unittest.TestCase):
    def test_three_aspects_and_vertical_safe_zone(self):
        vertical = layout.canvas("9:16")
        self.assertEqual((vertical["width"], vertical["height"]), (1080, 1920))
        self.assertEqual(vertical["stage"]["y"], 220)
        self.assertEqual(vertical["stage"]["y"] + vertical["stage"]["h"], 1380)
        self.assertEqual(vertical["subtitle"]["y"], 1430)
        self.assertEqual(vertical["subtitle"]["y"] + vertical["subtitle"]["h"], 1510)
        self.assertEqual(vertical["bottom_clearance"], 410)
        self.assertTrue(layout.subtitle_in_safe_zone(vertical["subtitle"], vertical))
        wide = layout.resolve({"format": "tool", "aspect": "16:9"})
        self.assertEqual(wide["columns"], 12)
        squareish = layout.resolve({"format": "concept"})
        self.assertEqual(squareish["aspect"], "9:16")
        editorial = layout.canvas("3:4")
        self.assertEqual(editorial["stage"], {"x": 60, "y": 360, "w": 960, "h": 760})
        self.assertEqual(editorial["subtitle"]["y"], 1205)
        self.assertEqual(editorial["headline_size"], 57)
        painted = layout.dual_headline("倒计时走到零", "并不等于已经判断", ["并不等于"])
        self.assertEqual(painted["line2"]["keyword"], "并不等于")

    def test_plan1_caption(self):
        parts = layout.highlight_caption("先看检索结果。", "检索")
        self.assertEqual(parts["text"], "先看检索结果")
        self.assertEqual(parts["keyword"], "检索")
        style = layout.subtitle_style()
        self.assertFalse(style["pill"])
        self.assertEqual(style["highlight"], "#D94E2A")
        self.assertEqual(style["color"], "#1C1917")


class ConfigTests(unittest.TestCase):
    def test_sample_configs(self):
        for name in ("episode-16x9.json", "episode-3x4.json", "episode-9x16.json"):
            data = config.load(ROOT / "examples" / "v019" / name)
            self.assertIn(data["aspect"], layout.ASPECTS)
            self.assertIn(data["brand"]["name"], {"Demo Studio", "TechBrief", "BrandName"})
            blob = json.dumps(data)
            self.assertNotRegex(blob, r"(^|[\"'\\s])/(?:workspace|Users|home)/")


class TimestampTests(unittest.TestCase):
    def test_doubao_seconds_to_ms_and_repairs(self):
        words = timestamps.canonical_words(
            [
                {"word": "GPT", "startTime": 0.10, "endTime": 0.13, "confidence": 0.9},
                {"word": "好", "startTime": 0.20, "endTime": 0.40, "confidence": 0.0},
            ]
        )
        self.assertEqual(words[0]["start_ms"], 100)
        self.assertEqual(words[0]["end_ms"], 130)
        repaired = timestamps.repair_words(words)
        self.assertGreaterEqual(repaired[0]["end_ms"] - repaired[0]["start_ms"], 80)
        self.assertEqual(repaired[1].get("repaired"), "trailing-zero-confidence")

    def test_lead_time_window(self):
        self.assertEqual(timestamps.event_time_ms(1000, -0.24), 760)
        with self.assertRaises(ValueError):
            timestamps.lead_offset_ms(-0.1)


class DoubaoTests(unittest.TestCase):
    def test_request_shape_and_stream_parse(self):
        with patch.dict(os.environ, {"VOLCENGINE_SPEECH_API_KEY": "mock-secret-key", "VOLCENGINE_SPEECH_SPEAKER": "FixtureVoice"}, clear=False):
            cfg = doubao.settings(speech_rate=5, context_texts=["用平稳的讲解语气"])
        headers = doubao.request_headers(cfg, request_id="req-1")
        self.assertEqual(headers["X-Api-Resource-Id"], "seed-tts-2.0")
        self.assertEqual(headers["X-Api-Request-Id"], "req-1")
        self.assertNotIn(cfg.key, repr(cfg))
        body = doubao.request_body(cfg, "你好 GPT")
        self.assertTrue(body["req_params"]["audio_params"]["enable_subtitle"])
        self.assertEqual(body["req_params"]["audio_params"]["speech_rate"], 5)
        additions = json.loads(body["req_params"]["additions"])
        self.assertEqual(additions["context_texts"], ["用平稳的讲解语气"])
        payload = (
            json.dumps({"code": 0, "data": "aGVsbG8=", "sentence": {"words": [{"word": "你", "startTime": 0.1, "endTime": 0.2, "confidence": 0.9}]}})
            + json.dumps({"code": 20000000, "message": "OK", "data": None})
        )
        parsed = doubao.parse_stream(payload)
        self.assertEqual(parsed["audio"], b"hello")
        self.assertEqual(parsed["words"][0]["start_ms"], 100)

    def test_live_call_requires_flag_and_mock_needs_no_key(self):
        with self.assertRaisesRegex(ValueError, "allow-cloud"):
            doubao.synthesize(doubao.Settings("k", "s"), "hi", allow_cloud=False)
        mocked = tts.synthesize("doubao", "你好", mock=True)
        self.assertTrue(mocked["mock"])
        self.assertEqual(mocked["unit"], "ms")


class AudioSfxTests(unittest.TestCase):
    def test_library_mapping_and_master(self):
        self.assertEqual(sfx.resolve_sfx("enter"), "pop")
        self.assertEqual(sfx.resolve_sfx("highlight"), "ding")
        self.assertEqual(sfx.resolve_sfx("transition"), "whoosh")
        self.assertEqual(sfx.resolve_sfx("money"), "kaching")
        self.assertEqual(sfx.resolve_sfx("reject"), "buzzer")
        events = sfx_events.events_from_actions([{"action": "slam", "start_ms": 800, "keyword": "否决"}])
        self.assertEqual(events[0]["sfx"], "slam")
        self.assertEqual(events[0]["at_ms"], 560)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name)
        speech = audio.tone_wav(folder / "speech.wav", seconds=1.6)
        report = audio.master(speech, folder / "master.wav", events=[{"sfx": "pop", "start_ms": 400}], bgm=True)
        self.assertFalse(report["clipped"])
        self.assertTrue((folder / "master.wav").is_file())
        checked = qa.check_audio(folder / "master.wav")
        self.assertFalse(checked["issues"], checked)


class BrandCoverQaTests(unittest.TestCase):
    def test_outros_and_cover_html(self):
        tool = brandkit.outro_for("tool", {"tagline": "See the mechanism", "cta": "Follow / Save"})
        self.assertEqual(tool["kind"], "cta")
        concept = brandkit.outro_for("concept", {})
        self.assertEqual(concept["kind"], "choice")
        html = cover.cover_html(cover.load_cover(ROOT / "examples" / "v019" / "cover-3x4.json"))
        self.assertIn("Demo Studio", html)
        self.assertIn("#FAF8F4", html)
        self.assertNotRegex(html, r"/(?:Users|home|workspace)/")

    def test_subtitle_qa_on_samples(self):
        data = config.load(ROOT / "examples" / "v019" / "episode-9x16.json")
        self.assertEqual(qa.check_subtitles(data), [])
        editorial = config.load(ROOT / "examples" / "v019" / "episode-3x4.json")
        self.assertEqual(diversity.check_diversity(editorial["scenes"]), [])
        self.assertFalse(diversity.character_allowed(editorial["scenes"][1], "3:4"))
        self.assertTrue(diversity.character_allowed(editorial["scenes"][0], "3:4"))


class MotionCaptureTests(unittest.TestCase):
    def test_spring_pan_and_reflow(self):
        self.assertEqual(motion.spring(0, 0), 0)
        self.assertGreater(motion.spring(0.35, 0), 0.4)
        pan = motion.spatial_pan(1.0, [{"t": 0, "x": 0}, {"t": 2, "x": 400}], 400)
        self.assertGreater(pan, 0)
        self.assertLess(pan, 400)
        self.assertAlmostEqual(motion.center_first_reflow(0, 100, 20), 100)
        self.assertLess(abs(motion.center_first_reflow(1, 100, 20) - 20), 1)
        self.assertNotEqual(motion.impact_shake(0.2, 0.1), 0)

    def test_blank_frame_white_card_on_minimal_canvas(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name)
        empty = folder / "empty.png"
        carded = folder / "card.png"
        subprocess = __import__("subprocess")
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=0xF7F8FA:s=1080x1440", "-frames:v", "1", str(empty)],
            check=True,
        )
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error",
                "-f", "lavfi", "-i", "color=c=0xF7F8FA:s=1080x1440",
                "-f", "lavfi", "-i", "color=c=0xFFFFFF:s=720x480",
                "-filter_complex", "overlay=180:480",
                "-frames:v", "1", str(carded),
            ],
            check=True,
        )
        spec = {
            "stage": {"x": 60, "y": 360, "w": 960, "h": 760},
            "paper": "#F7F8FA",
            "theme": {"name": "editorial-minimal"},
            "blank_delta": 4,
        }
        self.assertLess(qa.stage_coverage(empty, spec, thresh=4), 0.20)
        self.assertGreaterEqual(qa.stage_coverage(carded, spec, thresh=4), 0.20)
        self.assertLess(qa.stage_coverage(carded, spec, thresh=8), 0.20)

    def test_minimal_theme_sample(self):
        data = config.load(ROOT / "examples" / "v019" / "episode-3x4-minimal.json")
        self.assertEqual(data["theme"], "editorial-minimal")
        self.assertEqual(data["layout"]["paper"], "#F7F8FA")
        self.assertEqual(data["brand"]["top_right_mark"], "TechBrief")
        html = __import__("production.html_render", fromlist=["scene_html"]).scene_html(data, data["scenes"][1], 2)
        self.assertIn("#F7F8FA", html)
        self.assertIn("TechBrief", html)

    def test_offline_fixture_capture(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        dest = Path(tmp.name) / "page.png"
        result = capture.capture(ROOT / "examples" / "v019" / "fixtures" / "demo-page.html", dest, 800, 600)
        self.assertTrue(result["ok"])
        self.assertTrue(dest.is_file())
        self.assertGreater(dest.stat().st_size, 1000)


if __name__ == "__main__":
    unittest.main()
