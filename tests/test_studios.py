import json
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import creator
import narration as voice
import studio


class TimingTests(unittest.TestCase):
    def test_script(self):
        self.assertEqual(
            voice.script_lines("# 标题\n<!-- 跳过 -->\n真的？试一下。\n再说。"),
            ["真的？", "试一下。", "再说。"],
        )
        with self.assertRaises(ValueError):
            voice.script_lines("# 空模板\n<!-- 未完成 -->")

    def test_character_alignment_uses_original_wording(self):
        lines = ["今天睁眼，", "已经九点了！"]
        words = list(
            zip("今天整眼已经九点了", [0.1, 0.2, 0.4, 0.65, 1, 1.2, 1.4, 1.6, 2])
        )
        cues, issues = voice.align(lines, words, 75)
        self.assertEqual([c["at"] for c in cues], [3, 30])
        self.assertEqual(cues[0]["text"], lines[0])
        self.assertLessEqual(cues[0]["end"], 30)
        restored = voice.parse_srt(voice.srt(cues), lines, 75)
        self.assertEqual(restored[1]["at"], 30)

    def test_skipped_line_and_unrelated_recording(self):
        lines = ["今天天气好", "漏掉这句话", "明天去看海"]
        words = [(c, i * 0.15) for i, c in enumerate("今天天气好明天去看海")]
        cues, issues = voice.align(lines, words, 60)
        self.assertTrue(issues)
        self.assertLess(cues[1]["at"], cues[2]["at"])
        with self.assertRaises(ValueError):
            voice.align(["用户反馈"], words, 60)

    def test_invalid_srt(self):
        valid = "1\n00:00:00,100 --> 00:00:01,000\n第一句\n\n2\n00:00:01,100 --> 00:00:02,000\n第二句"
        for s in [
            valid.replace("第一句", "错"),
            valid.replace("01,100", "00,500"),
            valid.replace("02,000", "03,000"),
            "",
        ]:
            with self.subTest(s=s), self.assertRaises(ValueError):
                voice.parse_srt(s, ["第一句", "第二句"], 60)

    def test_boards(self):
        for script, board in [
            ("script.md", "board.json"),
            ("rewrite.md", "rewrite.json"),
        ]:
            d = ROOT / "examples/alarm"
            lines = voice.script_lines((d / script).read_text())
            cues = [
                dict(at=i * 30 + 3, end=(i + 1) * 30, text=l)
                for i, l in enumerate(lines)
            ]
            custom = json.loads((d / board).read_text())
            for value in (custom, studio.default_board(lines)):
                cut = studio.timeline(value, cues, len(lines) * 30, "tts")
                self.assertEqual(cut["scenes"][0]["start"], 0)
                self.assertEqual(cut["scenes"][-1]["stop"], len(lines) * 30)
                self.assertTrue(
                    all(
                        a["stop"] == b["start"]
                        for a, b in zip(cut["scenes"], cut["scenes"][1:])
                    )
                )
            custom["scenes"].pop()
            with self.assertRaises(ValueError):
                studio.timeline(custom, cues, 999, "tts")


class LocalStudioTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copytree(ROOT / "templates", self.root / "templates")
        self.p = creator.new(self.root, "test", "测试")
        (self.p / "script.md").write_text("今天是周末。\n今天是周末。")
        self.args = SimpleNamespace(
            mode="recorded",
            take="one",
            audio=None,
            srt=None,
            models=self.root,
            speed=1,
            own_voice=False,
            allow_cloud=False,
            final=False,
            board=None,
            output="first",
        )

    def save(self):
        cues = [
            dict(at=i * 30, end=(i + 1) * 30, text="今天是周末。") for i in range(2)
        ]
        self.args.audio = self.p / "recordings/input.wav"
        self.args.audio.write_bytes(b"recording")
        self.args.srt = self.p / "recordings/input.srt"
        self.args.srt.write_text(voice.srt(cues))
        with patch.object(
            studio, "audio", return_value=[0] * (2 * voice.RATE)
        ), patch.object(
            studio, "write_audio", side_effect=lambda p, x: p.write_bytes(b"fixture")
        ):
            studio.record(self.p, self.args)
        self.args.srt = None

    def test_review_compare(self):
        before = self.p / "versions/ai-v001.md"
        before.write_text("周五到了。")
        result = studio.review(self.p, before)
        self.assertTrue(result["revision"])
        self.assertIn("重复", result["suggestions"][0])
        self.assertEqual(result["approval"], "missing")

    def test_no_overwrite_stale_or_unapproved_final(self):
        self.save()
        with self.assertRaises(ValueError):
            self.save()
        self.args.final = True
        with self.assertRaisesRegex(ValueError, "有效确认"):
            studio.render(self.p, self.args)
        (self.p / "research.md").write_text("修正事实")
        with self.assertRaisesRegex(ValueError, "重新对齐"):
            studio.load_take(self.p, "one")
        self.assertEqual(
            creator.status(self.p)["production"]["recordings"]["one"]["script"], "stale"
        )

    def test_tampering(self):
        self.save()
        (self.p / "recordings/one/audio.wav").write_bytes(b"other")
        with self.assertRaises(ValueError):
            studio.load_take(self.p, "one")

    def test_clone_consent_and_path(self):
        self.args.mode = "clone"
        self.args.own_voice = False
        with self.assertRaisesRegex(ValueError, "本人授权"):
            studio.record(self.p, self.args)
        for path in ("../escape", "/tmp", "", "a--b"):
            with self.assertRaises(ValueError):
                studio.identifier(path)

    def test_reject_link(self):
        (self.p / "recordings/link").symlink_to(self.root)
        with self.assertRaises(ValueError):
            studio.load_take(self.p, "link")

    def test_failed_render_cleanup(self):
        self.save()
        cli = self.root / "motion/node_modules/.bin/remotion"
        cli.parent.mkdir(parents=True)
        cli.touch()
        with patch.object(studio, "ROOT", self.root), patch.object(
            studio.subprocess, "run", side_effect=OSError("test")
        ):
            with self.assertRaises(OSError):
                studio.render(self.p, self.args)
        self.assertEqual(
            [p for p in (self.p / "exports").iterdir() if p.name != ".gitkeep"], []
        )

    def test_formal_cut_requires_reviewed_timing_and_current_approval(self):
        self.save()
        creator.approve(self.root, "test", "script.md", "测试数据")
        meta = self.p / "recordings/one/alignment.json"
        data = json.loads(meta.read_text())
        data["issues"] = ["第 1 句需要校时"]
        creator.save_json(meta, data)
        self.args.final = True
        with self.assertRaisesRegex(ValueError, "待校对"):
            studio.render(self.p, self.args)
        self.args.srt = self.p / "recordings/checked.srt"
        self.args.srt.write_text(voice.srt(data["cues"]))
        with self.assertRaisesRegex(ValueError, "只用于校时"):
            studio.render(self.p, self.args)
        self.args.board = self.p / "bespoke.json"
        creator.save_json(self.args.board, {"scenes": [
            dict(view="checklist", title="周末安排", label="假日", count=2, checks=["出游", "休息"])
        ]})
        cli = self.root / "motion/node_modules/.bin/remotion"
        cli.parent.mkdir(parents=True)
        cli.touch()

        self.args.maker = "producer"
        self.args.keyframes = self.p / "sample.png"
        self.args.keyframes.write_bytes(b"frames")
        self.args.prepare_review = True
        with self.assertRaisesRegex(ValueError, "补全视觉"):
            studio.render(self.p, self.args)
        book = dict.fromkeys(studio.style.FIELDS, "测试风格")
        book["段落"] = [{"场景": n, "截至句": i, "如何延续风格": "木刻"}
                      for i, n in enumerate(["卧室", "时间尺"], 1)]
        source = self.p / "visual-bible.json"
        creator.save_json(source, book)
        with self.assertRaisesRegex(ValueError, "连续动画计划"):
            studio.render(self.p, self.args)
        motion_plan = self.p / "motion-plan.json"
        item = dict.fromkeys(studio.mr.FIELDS, "测试主动作")
        item.update(起始句=1, 截至句=2)
        creator.save_json(motion_plan, [item])
        with self.assertRaisesRegex(ValueError, "motion-preview"):
            studio.render(self.p, self.args)
        # Produce the actual preview via the usual code path with mocked encoder.
        self.args.final = False
        self.args.prepare_review = False
        self.args.output = "rough"
        def preview_render(options, **kwargs):
            Path(options[4]).write_bytes(b"rough-film")
        with patch.object(studio, "ROOT", self.root), patch.object(
            studio.subprocess, "run", side_effect=preview_render
        ):
            studio.render(self.p, self.args)
        self.args.final = True
        self.args.prepare_review = True
        self.args.output = "first"
        self.args.motion_preview = "rough"
        path = Path(studio.render(self.p, self.args)["review"])
        self.args.prepare_review = False
        with self.assertRaisesRegex(ValueError, "未通过"):
            studio.render(self.p, self.args)

        def sign(path, who):
            form = json.loads(path.read_text())
            form.update(reviewer=who, run_ref="fixture-"+who, verdict="pass")
            form["evidence"] = {k: "fixture " + k for k in form["evidence"]}
            creator.save_json(path, form)

        sign(path, "producer")
        with self.assertRaisesRegex(ValueError, "独立"):
            studio.render(self.p, self.args)
        sign(path, "critic")
        self.args.keyframes.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "变化"):
            studio.render(self.p, self.args)
        self.args.keyframes.write_bytes(b"frames")

        def fixture_render(options, **kwargs):
            self.assertFalse(any(a.startswith("--scale") for a in options))
            Path(options[4]).write_bytes(b"film")

        with patch.object(studio, "ROOT", self.root), patch.object(
            studio.subprocess, "run", side_effect=fixture_render
        ):
            result = studio.render(self.p, self.args)
        self.assertFalse(result["preview"])
        self.assertFalse(result["final"])
        dest = self.p / "exports/first"
        def sample(film, times, dest):
            dest.write_bytes(b"fixture")
        with patch.object(studio.style, "contact", side_effect=sample), patch.object(
            studio.qa, "scan", return_value={"events": ["freeze_start: 1"]}
        ):
            form = Path(studio.qa.finish(self.p, dest)["review"])
        with self.assertRaisesRegex(ValueError, "未通过"):
            studio.qa.finish(self.p, dest, True)
        sign(form, "critic")
        with self.assertRaisesRegex(ValueError, "独立"):
            studio.qa.finish(self.p, dest, True)
        sign(form, "qa")
        data = json.loads(form.read_text())
        key = "切换 1→2｜卧室 → 时间尺"
        del data["evidence"][key]
        creator.save_json(form, data)
        with self.assertRaisesRegex(ValueError, "证据"):
            studio.qa.finish(self.p, dest, True)
        data["evidence"][key] = "保留木刻线条"
        del data["evidence"]["freeze_start: 1"]
        creator.save_json(form, data)
        with self.assertRaisesRegex(ValueError, "证据"):
            studio.qa.finish(self.p, dest, True)
        data["evidence"]["freeze_start: 1"] = "fixture"
        creator.save_json(form, data)
        creator.save_json(source, dict(book, 美术方向="改为水彩"))
        with self.assertRaisesRegex(ValueError, "手册已变化"):
            studio.qa.finish(self.p, dest, True)
        creator.save_json(source, book)
        (dest/"style-001.png").write_bytes(b"swap")
        with self.assertRaisesRegex(ValueError, "对照图已变化"):
            studio.qa.finish(self.p, dest, True)
        (dest/"style-001.png").write_bytes(b"fixture")
        (dest/"film.mp4").write_bytes(b"new")
        with self.assertRaisesRegex(ValueError, "变化"):
            studio.qa.finish(self.p, dest, True)
        (dest/"film.mp4").write_bytes(b"film")
        creator.save_json(motion_plan, [dict(item, 看点="改变看点")])
        with self.assertRaisesRegex(ValueError, "不一致"):
            studio.qa.finish(self.p, dest, True)
        creator.save_json(motion_plan, [item])
        preview_file = self.p / "exports/rough/film.mp4"
        preview_file.write_bytes(b"wrong")
        with self.assertRaisesRegex(ValueError, "预览文件已变化"):
            studio.qa.finish(self.p, dest, True)
        preview_file.write_bytes(b"rough-film")
        self.assertTrue(studio.qa.finish(self.p, dest, True)["final"])
        self.assertEqual((dest/"approved.mp4").read_bytes(), b"film")
        self.assertTrue((self.root / result["file"]).is_file())
        self.assertTrue(
            json.loads((self.p / "exports/first/source.json").read_text())["corrected"]
        )
        (self.p / "script-notes.md").write_text("需要更换演示")
        self.assertEqual(creator.status(self.p)["approvals"]["script.md"], "stale")
        self.args.take = "two"
        self.args.srt = None
        self.save()
        with self.assertRaisesRegex(ValueError, "有效确认"):
            studio.render(self.p, self.args)

    def test_model_install_rejects_wrong_archive(self):
        import prepare_voice

        name = voice.MODELS["recorded"]
        (self.root / (name + ".tar.bz2")).write_bytes(b"incomplete")
        with self.assertRaisesRegex(ValueError, "校验失败"):
            prepare_voice.install(self.root / "models", name, self.root)
        self.assertFalse((self.root / "models" / name).exists())
