from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import json
import subprocess

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import distribute as d


class Distribution(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.video = self.root/"film.mp4"
        self.video.write_bytes(b"candidate")
        self.plan = {"title": "Example", "platforms": {}}
        for platform, ratios in d.SLOTS.items():
            paths = {}
            for ratio in ratios:
                name = platform+"-"+ratio+".jpg"
                (self.root/name).write_text(name)
                paths[ratio] = name
            self.plan["platforms"][platform] = dict(title="测试", description="说明", tags=["AI"],
                                                   covers=paths, audience="not_made_for_kids")
        mock = patch.object(d, "media", side_effect=self.fake_media)
        mock.start()
        self.addCleanup(mock.stop)

    def fake_media(self, path):
        if path == self.video:
            return dict(streams=[dict(codec_type=x) for x in ("audio", "video")], format=dict(duration="3"))
        w, h = map(int, path.stem.split("-")[-1].split("x"))
        return dict(streams=[dict(width=w, height=h, codec_name="mjpeg")])

    def prepare(self):
        d.save(self.root/"plan.json", self.plan)
        return d.prepare(self.root, self.video)

    def test_slots(self):
        pkg, hashes, job = self.prepare()
        self.assertEqual(len(hashes), 7)
        self.assertFalse(pkg["cover"]["uploadCustomCover"])
        self.assertEqual(pkg["youtubeVisibility"], "private")
        slots = pkg["cover"]["platforms"]
        self.assertNotEqual(slots["douyin"], slots["wechat_channels"])
        self.assertEqual(job, self.prepare()[2])

    def test_ratio(self):
        covers = self.plan["platforms"]["wechat_channels"]["covers"]
        covers["3x4"] = covers["4x3"]
        with self.assertRaises(ValueError):
            self.prepare()

    def test_weight(self):
        d.check_text("xiaohongshu", "A"*40, "内容", ["AI"])
        with self.assertRaises(ValueError):
            d.check_text("xiaohongshu", "A"*39+"中", "内容", ["AI"])

    def test_changed(self):
        job = self.prepare()[2]
        (self.root/"youtube-16x9.jpg").write_text("replacement")
        self.assertNotEqual(job, self.prepare()[2])

    def test_no_upload(self):
        pkg, hashes, job = self.prepare()
        d.save(self.root/"preview.json", {"jobId":job})
        with patch.object(sys, "argv", ["tool", "draft", str(self.root), str(self.video),
                                        "--confirm-draft", job]), patch.object(d, "handoff") as send:
            with self.assertRaisesRegex(ValueError, "终审"):
                d.main()
            send.assert_not_called()

    def test_partial_receipt(self):
        pkg, hashes, job = self.prepare()
        result = dict(jobId=job, ready=False, platforms=dict(douyin=dict(ready=False, blocker="USER_CONTROL")))
        with patch.object(d, "linked", return_value=self.root), patch.object(subprocess, "check_output",
             return_value='{"onboardingRequired":false}'), patch.object(subprocess, "run",
             return_value=subprocess.CompletedProcess([], 10, json.dumps(result))) as run:
            self.assertEqual(d.handoff(self.root, pkg, job, True, ["douyin"]), 10)
            args = run.call_args.args[0]
            self.assertIn("--inspect-only", args)
            self.assertIn("--no-cleanup-stale-spaces", args)
            self.assertNotIn("--confirm-original-rights", args)
            self.assertEqual(d.read(self.root/(job+".douyin.receipt.json")), result)
