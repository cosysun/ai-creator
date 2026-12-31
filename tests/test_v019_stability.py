"""Offline regressions for v0.19.1. Never contact a TTS provider."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from production import audio, cli, final_video, qa, tts


class StabilityTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def test_no_cloud_without_both_flags(self):
        for flags in ({}, {"allow_cloud": True}, {"own_voice": True}):
            with self.assertRaisesRegex(ValueError, "own-voice"):
                tts.synthesize("minimax", "test", **flags)

    def test_paid_output_and_collision(self):
        dest = self.folder / "voice.mp3"
        args = ["tts", "--provider", "minimax", "--text", "test",
                "--allow-cloud", "--own-voice", "--output", str(dest)]
        with patch("production.cli.synthesize", return_value={"audio": b"payload", "words": []}) as call:
            with redirect_stdout(io.StringIO()):
                self.assertEqual(cli.main(args), 0)
            self.assertTrue(call.call_args.kwargs["own_voice"])
            self.assertEqual(dest.read_bytes(), b"payload")
            meta = json.loads(dest.with_suffix(".json").read_text())
            self.assertEqual(meta["timing"], "needs_alignment")
            self.assertNotIn("audio", meta)
            dest.unlink()
            with self.assertRaises(FileExistsError):
                cli.main(args)
            self.assertFalse(dest.exists())
            call.assert_called_once()

    def test_provider_times(self):
        words = [{"text": "a", "start_ms": 80, "end_ms": 200}]
        dest = self.folder / "words.json"
        with patch("production.cli.synthesize", return_value={"audio": b"mp3", "words": words}), redirect_stdout(io.StringIO()):
            cli.main(["tts", "--provider", "doubao", "--text", "a", "--allow-cloud",
                      "--output", str(self.folder / "test.mp3"), "--timestamps", str(dest)])
        self.assertEqual(json.loads(dest.read_text())["words"], words)

    def test_loudnorm_trailer(self):
        stats = dict(input_i="-15", input_tp="-2", input_lra="1", input_thresh="-25")
        with patch("production.audio.subprocess.run") as run:
            run.return_value.stderr = "log\n" + json.dumps(stats) + "\n[out] size=N/A {other}"
            self.assertEqual(audio.measure_loudness(__file__)["input_i"], -15)

    def test_real_audio_required(self):
        with self.assertRaisesRegex(ValueError, "audio"):
            qa.run(None, self.folder)
        config = ROOT / "examples/v019/episode-9x16.json"
        quiet = audio.tone_wav(self.folder / "input.wav")
        with patch.object(qa, "tone_wav", side_effect=AssertionError), \
             patch.object(qa, "storyboard", return_value={"frames": [], "indices": []}), \
             patch.object(qa, "check_phone_readability", return_value=[]), \
             patch.object(qa, "run_lint", return_value=[]):
            report = qa.run(config, self.folder, audio_path=quiet)
        self.assertEqual(report["audio"]["source"], "input")
        self.assertTrue(any("响度" in issue for issue in report["issues"]))

    def test_long_storyboard(self):
        scenes = [{"id": str(i)} for i in range(20)]
        scenes[9]["transition"] = True
        scenes[-1]["enter_delay_s"] = 1
        indices = qa.sample_indices(20)
        self.assertEqual(indices[-1], 19)
        with patch.object(qa, "stage_coverage", return_value=1):
            issues = qa.check_blank_frames({"scenes": scenes, "layout": {}}, range(10), indices)
        self.assertTrue(any(issue.startswith("19 ") for issue in issues))

    def test_blank_video_missing_audio(self):
        video = self.folder / "blank.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                        "color=white:size=160x90:rate=5:duration=1", "-c:v", "mpeg4", str(video)], check=True)
        report = final_video.inspect_video(video)
        self.assertFalse(report["ok"])
        self.assertIn("缺少音轨", report["issues"])
        self.assertEqual(report["frames"], 5)
        self.assertEqual(report["blank_ranges"][0]["frames"], 5)


if __name__ == "__main__":
    unittest.main()
