"""Offline B-roll pipeline tests. No Pexels key and no network."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import broll


class BrollSearchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cache = Path(tmp.name)

    def test_mock_filters_orientation_resolution_and_duration(self):
        wide = broll.search(
            "server room",
            orientation="landscape",
            min_width=1920,
            min_height=1080,
            min_duration=4,
            max_duration=10,
            mock=True,
            cache_dir=self.cache,
        )
        ids = [hit["pexels_id"] for hit in wide["hits"]]
        self.assertEqual(ids, [900001])
        self.assertEqual(wide["hits"][0]["attribution"]["source"], "Pexels")
        self.assertIn("pexels_id", wide["hits"][0]["attribution"])
        tall = broll.search(
            "window light",
            orientation="portrait",
            min_width=1080,
            min_height=1440,
            mock=True,
            cache_dir=self.cache,
        )
        self.assertEqual([hit["pexels_id"] for hit in tall["hits"]], [900003])

    def test_search_cache_dedupes_without_network(self):
        first = broll.search("desk", orientation="landscape", mock=True, cache_dir=self.cache)
        second = broll.search("desk", orientation="landscape", mock=True, cache_dir=self.cache)
        self.assertFalse(first["cache_hit"])
        self.assertTrue(second["cache_hit"])
        self.assertEqual(first["hits"], second["hits"])

    def test_live_search_requires_key_and_mock_does_not(self):
        with patch.dict(os.environ, {"PEXELS_API_KEY": ""}, clear=False):
            with self.assertRaisesRegex(ValueError, "PEXELS_API_KEY"):
                broll.search("ocean", mock=False, cache_dir=self.cache)
        mocked = broll.search("ocean", mock=True, cache_dir=self.cache)
        self.assertTrue(mocked["mock"])
        blob = json.dumps(mocked)
        self.assertNotIn("PEXELS_API_KEY", blob)

    def test_live_never_reuses_mock(self):
        hit = broll.search("desk", mock=True, cache_dir=self.cache)["hits"][0]
        with patch.object(broll, "live_search", return_value=[]) as api:
            self.assertEqual(broll.search("desk", cache_dir=self.cache)["hits"], [])
            api.assert_called_once()
        with self.assertRaises(ValueError):
            broll.download(hit, cache_dir=self.cache)

    def test_download_writes_attribution_and_reuses_file(self):
        hits = broll.search("keyboard", orientation="landscape", min_duration=4, mock=True, cache_dir=self.cache)
        meta = broll.download(hits["hits"][0], cache_dir=self.cache, mock=True)
        self.assertTrue(Path(meta["path"]).is_file())
        sidecar = json.loads((self.cache / "mock" / "pexels-900001.json").read_text(encoding="utf-8"))
        self.assertEqual(sidecar["pexels_id"], 900001)
        self.assertEqual(sidecar["source"], "Pexels")
        again = broll.download(hits["hits"][0], cache_dir=self.cache, mock=True)
        self.assertTrue(again["cache_hit"])


class BrollNormalizeTests(unittest.TestCase):
    def test_normalize_strips_audio_and_sets_yuv420p_30fps(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name)
        src = folder / "raw.mp4"
        dest = folder / "ready.mp4"
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error",
                "-f", "lavfi", "-i", "testsrc=size=1280x720:rate=24:duration=1",
                "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
                "-shortest", str(src),
            ],
            check=True,
        )
        report = broll.normalize(src, dest, aspect="16:9", grade="cinematic")
        self.assertEqual((report["width"], report["height"]), (1920, 1080))
        self.assertEqual(report["pix_fmt"], "yuv420p")
        self.assertFalse(report["has_audio"])
        self.assertTrue(dest.is_file())

    def test_prepare_mock_writes_sidecar_without_key(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name)
        dest = folder / "broll.mp4"
        with patch.dict(os.environ, {"PEXELS_API_KEY": ""}, clear=False):
            payload = broll.fetch_and_normalize(
                "server room", dest, aspect="16:9", mock=True, cache_dir=folder / "cache", grade="dark"
            )
        self.assertEqual(payload["normalize"]["width"], 1920)
        self.assertTrue((folder / "broll.mp4.json").is_file())
        self.assertEqual(payload["attribution"]["source"], "Pexels")


class BrollCliTests(unittest.TestCase):
    def test_cli_mock_search(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        result = subprocess.run(
            [
                sys.executable, str(ROOT / "scripts" / "broll.py"), "search",
                "--query", "desk", "--orientation", "landscape", "--mock", "--cache", tmp.name,
            ],
            check=True, capture_output=True, text=True,
        )
        payload = json.loads(result.stdout)
        self.assertTrue(payload["hits"])
        self.assertNotRegex(result.stdout, r"/(?:Users|home|workspace)/")


if __name__ == "__main__":
    unittest.main()
