"""Offline tests. All requests use stubbed transports or mocked clients."""

import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import minimax_voice as mm
import studio
import creator

try:
    import httpx
except ImportError:
    httpx = None


class MiniMaxTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name)
        self.cfg = mm.Settings(
            "mock-secret", "Fixture001", mm.DEFAULT_URL, mm.DEFAULT_MODEL
        )

    def test_settings_require_key_and_official_host(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ValueError, "MINIMAX_API_KEY"):
                mm.settings()
            os.environ["MINIMAX_API_KEY"] = self.cfg.key
            with self.assertRaisesRegex(ValueError, "MINIMAX_VOICE_ID"):
                mm.request_body(mm.settings(), ["稿"], 1)
            os.environ["MINIMAX_BASE_URL"] = "https://api.minimaxi.com.invalid"
            with self.assertRaisesRegex(ValueError, "官方"):
                mm.settings()
        self.assertNotIn(self.cfg.key, repr(self.cfg))

    def test_existing_pixelle_config(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("optional PyYAML")
        source = self.folder / "config.yaml"
        provider = dict(
            api_key=self.cfg.key,
            default_model="speech-2.8-hd",
            default_voice_id=self.cfg.voice,
            default_voice_type="voice_cloning",
        )
        data = {"tts_models": {"providers": {"minimax": provider}}}
        with patch.dict(os.environ, {"PIXELLE_CONFIG": str(source)}, clear=True):
            source.write_text(yaml.safe_dump(data))
            cfg = mm.settings()
            self.assertEqual(
                (cfg.key, cfg.voice, cfg.model),
                (self.cfg.key, self.cfg.voice, "speech-2.8-hd"),
            )
            provider["default_voice_type"] = "system"
            source.write_text(yaml.safe_dump(data))
            self.assertFalse(mm.settings().voice)
            os.environ["MINIMAX_VOICE_ID"] = "OtherFixture"
            self.assertEqual(mm.settings().voice, "OtherFixture")

    def test_no_fallback_or_implicit_upload(self):
        args = SimpleNamespace(
            mode="recorded", take="one", audio=None, own_voice=False, allow_cloud=False
        )
        import shutil

        shutil.copytree(ROOT / "templates", self.folder / "templates")
        p = creator.new(self.folder, "test", "测试")
        (p / "script.md").write_text("今天很暖和。")
        with patch.object(mm, "post") as post:
            for mode, own, cloud, audio in [
                ("recorded", False, False, None),
                ("tts", True, True, None),
                ("clone", True, False, None),
                ("clone", False, True, None),
                ("clone", True, True, "already.wav"),
            ]:
                args.mode, args.own_voice, args.allow_cloud, args.audio = (
                    mode,
                    own,
                    cloud,
                    audio,
                )
                with self.assertRaises(ValueError):
                    studio.record(p, args)
            post.assert_not_called()

    def test_synthesis_input_limits_and_output(self):
        for lines, speed in [
            (["过快"], 3),
            (["长" * 10001], 1),
            (["空"], float("nan")),
        ]:
            with self.assertRaises(ValueError):
                mm.request_body(self.cfg, lines, speed)
        body = mm.request_body(self.cfg, ["第一句。", "第二句。"], 1)
        self.assertEqual(body["text"], "第一句。\n第二句。")
        self.assertEqual(body["voice_setting"]["voice_id"], self.cfg.voice)
        self.assertEqual(body["audio_setting"]["format"], "mp3")
        self.assertEqual(mm.DEFAULT_MODEL, "speech-2.8-hd")
        self.assertEqual(body["model"], "speech-2.8-hd")
        with patch.object(
            mm, "post", return_value={"data": {"audio": "494433"}}
        ) as post:
            self.assertEqual(mm.synthesize(self.cfg, body), b"ID3")
            post.assert_called_once_with(self.cfg, "t2a_v2", json=body)
        for payload in [{}, {"data": {"audio": "xyz"}}, {"data": {"audio": ""}}]:
            with patch.object(mm, "post", return_value=payload), self.assertRaises(
                RuntimeError
            ):
                mm.synthesize(self.cfg, body)

    def test_new_clone_validates_before_upload(self):
        path = self.folder / "private.wav"
        path.write_bytes(b"fixture")
        with patch.object(mm, "audio", return_value=range(mm.RATE * 9)), patch.object(
            mm, "post"
        ) as post:
            for name in ["bad", "Invalid_", "12TestID", self.cfg.voice]:
                with self.assertRaises(ValueError):
                    mm.create_voice(self.cfg, path, name)
            post.assert_not_called()
        with patch.object(mm, "audio", return_value=range(mm.RATE * 12)), patch.object(
            mm, "post", side_effect=[{"file": {"file_id": "45"}}, {}]
        ) as post:
            self.assertEqual(
                mm.create_voice(self.cfg, path, self.cfg.voice), self.cfg.voice
            )
            upload, clone = post.call_args_list
            self.assertEqual(upload.args[1], "files/upload")
            self.assertEqual(upload.kwargs["data"]["purpose"], "voice_clone")
            self.assertEqual(upload.kwargs["files"]["file"][0], "reference.wav")
            self.assertEqual(clone.args[1], "voice_clone")
            self.assertEqual(
                clone.kwargs["json"], {"file_id": 45, "voice_id": self.cfg.voice}
            )

    def test_reuse_and_no_silent_retry(self):
        d = self.folder / studio.MODELS["recorded"]
        d.mkdir()
        for filename in ["tokens.txt", "model.int8.onnx"]:
            (d / filename).touch()
        args = SimpleNamespace(
            own_voice=True,
            allow_cloud=True,
            audio=None,
            srt=None,
            speed=1,
            take="v1",
            models=self.folder,
        )
        with patch.dict(
            sys.modules,
            {name: SimpleNamespace() for name in ("numpy", "sherpa_onnx", "httpx")},
        ), patch.object(studio.shutil, "which", return_value="ffmpeg"), patch.object(
            mm, "settings", return_value=self.cfg
        ), patch.object(
            mm, "synthesize", return_value=b"mp3"
        ) as send:
            path, _ = studio.clone_audio(self.folder, args, ["你好。"])
            self.assertEqual(path.read_bytes(), b"mp3")
            for secret in [self.cfg.key, self.cfg.voice, "你好"]:
                self.assertNotIn(secret, (path.parent / "request.sha256").read_text())
            self.assertEqual(studio.clone_audio(self.folder, args, ["你好。"])[0], path)
            with self.assertRaisesRegex(ValueError, "参数不同"):
                studio.clone_audio(self.folder, args, ["改过。"])
            path.unlink()
            with self.assertRaisesRegex(ValueError, "结果未知"):
                studio.clone_audio(self.folder, args, ["你好。"])
            self.assertEqual(send.call_count, 1)

    @unittest.skipUnless(httpx, "optional httpx")
    def test_post_transport_and_redaction(self):
        def reply(req):
            self.assertEqual(req.url.path, "/v1/get_voice")
            self.assertEqual(req.headers["Authorization"], "Bearer " + self.cfg.key)
            self.assertEqual(json.loads(req.content), {"voice_type": "voice_cloning"})
            return httpx.Response(
                200,
                json={
                    "base_resp": {"status_code": 0},
                    "voice_cloning": [{"voice_id": self.cfg.voice}],
                    "system_voice": [{"voice_id": "unused"}],
                },
            )

        client = httpx.Client(transport=httpx.MockTransport(reply))
        with patch.object(httpx, "Client", return_value=client):
            self.assertEqual(mm.voices(self.cfg), [self.cfg.voice])
        for status, payload in [
            (200, {}),
            (200, {"base_resp": {"status_code": 2039, "status_msg": self.cfg.key}}),
            (401, {}),
        ]:
            client = httpx.Client(
                transport=httpx.MockTransport(
                    lambda req: httpx.Response(status, json=payload)
                )
            )
            with patch.object(httpx, "Client", return_value=client), self.assertRaises(
                RuntimeError
            ) as error:
                mm.voices(self.cfg)
            self.assertNotIn(self.cfg.key, str(error.exception))
