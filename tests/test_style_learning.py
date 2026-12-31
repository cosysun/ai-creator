"""Offline v0.6 tests with entirely synthetic creator materials."""
import contextlib
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import content
import creator as ws
import style_learning as sl


class StyleLearningTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copytree(ROOT / "templates", self.root / "templates")
        (self.root / "knowledge").mkdir()
        shutil.copy(ROOT / "knowledge/writing-methods.json", self.root / "knowledge")
        self.p = ws.new(self.root, "demo", "AI 技术讲解")
        self.raw = "先打开这份报告。再看最后一列。"
        self.baseline = "大家好，今天我们来聊聊这份报告。"
        self.origin = "测试构造的本人改稿"

    def capture(self, source="author", text=None, episode="demo"):
        return sl.capture(self.root, text or self.raw, source, self.origin, episode)["id"]

    def proposal(self, sample_id, track="personal", **overrides):
        data = dict(track=track, category="特色" if track == "personal" else "表达缺陷",
                    observation="从具体动作开场", quality_reason="读者立即知道任务",
                    recommendation="先讲具体操作", scope="技术演示", counterexample="纯新闻不必套用",
                    tags=["技术", "AI"], evidence=[dict(sample_id=sample_id, quote="先打开这份报告。")])
        return dict(data, **overrides)

    def test_raw_material_deduplicated_and_no_automatic_learning(self):
        before = ws.fingerprints(self.p, "script.md")
        name = self.capture()
        result = sl.capture(self.root, self.raw, "author", "另一位置", "demo")
        self.assertEqual(result["id"], name)
        self.assertTrue(result["reused"])
        self.assertEqual(sl.sample(self.root, name)["origin"], self.origin)
        self.assertEqual(sl.sample(self.root, name)["text"], self.raw)
        self.assertFalse(sl.listing(self.root)["candidates"])
        self.assertEqual(sl.profile(self.root, "技术")["personal"], [])
        self.assertEqual(ws.fingerprints(self.p, "script.md"), before)

    def test_read_only_quality_and_comparison(self):
        name = sl.capture(self.root, self.raw, "author", self.origin, "demo", self.baseline)["id"]
        before = sl.path_for(self.root, "style-samples", name).read_bytes()
        report = sl.evaluate_sample(self.root, name)
        self.assertTrue(report["eligible"])
        self.assertTrue(report["comparison"]["edits"])
        self.assertEqual(sl.path_for(self.root, "style-samples", name).read_bytes(), before)
        bad = self.capture("ai", "英文逐字稿没核到。")
        result = sl.evaluate_sample(self.root, bad)
        self.assertFalse(result["eligible"])
        self.assertTrue(any("审稿过程泄漏" in x for x in result["warnings"]))

    def test_nonhuman_source_cannot_support_either_track(self):
        for source in ("ai", "clone", "unknown", "reference"):
            name = self.capture(source)
            for track in ("personal", "growth"):
                with self.subTest(source=source, track=track):
                    with self.assertRaisesRegex(ValueError, "学习证据"):
                        sl.propose(self.root, "invalid", self.proposal(name, track))
        self.assertFalse(sl.listing(self.root)["candidates"])

    def test_evidence_quote_scope_and_category_are_required(self):
        name = self.capture()
        for data in (self.proposal(name, evidence=[dict(sample_id=name, quote="凭空捏造")]),
                     self.proposal(name, quality_reason=""), self.proposal(name, counterexample=""),
                     self.proposal(name, tags=[]), self.proposal(name, category="表达缺陷")):
            with self.assertRaises(ValueError):
                sl.propose(self.root, "invalid", data)
        self.assertFalse(sl.listing(self.root)["candidates"])

    def test_feedback_uses_exact_user_words_without_invented_preference(self):
        name = self.capture("feedback", "太长了，这个例子可以省掉。")
        self.assertEqual(sl.evaluate_sample(self.root, name)["warnings"], [])
        self.assertFalse(sl.profile(self.root, "AI")["personal"])
        with self.assertRaises(ValueError):
            sl.propose(self.root, "invalid", self.proposal(name))
        result = sl.propose(self.root, "trim", self.proposal(name, evidence=[
            dict(sample_id=name, quote="这个例子可以省掉。")], category="偏好"))
        self.assertEqual(result["status"], "pending")

    def test_accept_only_with_explicit_confirmation_and_scoped_brief(self):
        name = self.capture()
        personal = sl.propose(self.root, "opening", self.proposal(name))
        self.assertEqual(personal["status"], "pending")
        self.assertFalse(content.brief(self.root, self.p, "技术")["style_profile"]["personal"])
        with self.assertRaisesRegex(ValueError, "明确确认"):
            sl.decide(self.root, "opening", "accept", False, "确认")
        with self.assertRaises(ValueError):
            sl.decide(self.root, "opening", "accept", True, "")
        sl.decide(self.root, "opening", "accept", True, "测试中模拟本人明确认可这条建议")
        result = content.brief(self.root, self.p, "技术")["style_profile"]
        self.assertEqual(result["personal"][0]["id"], "opening")
        self.assertFalse(result["growth"])
        self.assertFalse(sl.profile(self.root, "烹饪")["personal"])
        with self.assertRaises(ValueError):
            sl.decide(self.root, "opening", "reject", True, "重复决定")
        with self.assertRaises(FileExistsError):
            sl.propose(self.root, "opening", self.proposal(name))

    def test_growth_is_not_personal_preference(self):
        name = self.capture()
        sl.propose(self.root, "growth", self.proposal(name, "growth",
                     observation="开场未说明用途", recommendation="讲清操作目标",
                     quality_reason="降低理解成本"))
        sl.decide(self.root, "growth", "accept", True, "认可练习目标")
        result = content.brief(self.root, self.p, "技术")["style_profile"]
        self.assertFalse(result["personal"])
        self.assertEqual(result["growth"][0]["recommendation"], "讲清操作目标")
        self.assertFalse((self.root / "knowledge/private/materials").exists())

    def test_rejection_and_retirement_excluded(self):
        name = self.capture()
        for key, decision in (("rejected", "reject"), ("retired", "accept")):
            sl.propose(self.root, key, self.proposal(name))
            sl.decide(self.root, key, decision, True, "明确决定")
        with self.assertRaises(ValueError):
            sl.decide(self.root, "retired", "retire", False, "停用")
        sl.decide(self.root, "retired", "retire", True, "明确停止使用")
        self.assertFalse(sl.profile(self.root, "技术")["personal"])
        statuses = {it["id"]: it["status"] for it in sl.listing(self.root)["candidates"]}
        self.assertEqual(statuses, {"rejected": "rejected", "retired": "retired"})

    def test_changed_evidence_invalidates_acceptance(self):
        name = self.capture()
        sl.propose(self.root, "opening", self.proposal(name))
        sl.decide(self.root, "opening", "accept", True, "确认")
        path = sl.path_for(self.root, "style-samples", name)
        item = json.loads(path.read_text())
        item["text"] += "额外一句。"
        path.write_text(json.dumps(item), encoding="utf-8")
        result = sl.profile(self.root, "技术")
        self.assertEqual(result["stale"], ["opening"])
        self.assertFalse(result["personal"])

    def test_candidate_edit_does_not_reuse_approval(self):
        name = self.capture()
        sl.propose(self.root, "opening", self.proposal(name))
        sl.decide(self.root, "opening", "accept", True, "确认")
        path = sl.path_for(self.root, "style-candidates", "opening")
        item = json.loads(path.read_text())
        item["recommendation"] = "未经批准的修改"
        path.write_text(json.dumps(item), encoding="utf-8")
        self.assertEqual(sl.status(self.root, "opening"), "stale")
        self.assertFalse(sl.profile(self.root, "技术")["personal"])

    def test_capture_take_preserves_existing_attribution(self):
        (self.p / "script.md").write_text(self.baseline, encoding="utf-8")
        for source in ("recorded", "author", "clone", "unknown"):
            result = content.rehearse(self.p, self.raw, None, source)
            out = sl.capture_take(self.root, "demo/" + result["version"])
            self.assertEqual(out["source"], source)
            self.assertEqual(out["eligible"], source in {"author", "recorded"})
        self.assertEqual((self.p / "script.md").read_text(), self.baseline)
        self.assertFalse(sl.listing(self.root)["candidates"])

    def test_rehearse_cli_auto_captures_human_only(self):
        (self.p / "script.md").write_text(self.baseline, encoding="utf-8")
        spoken = self.p / "transcripts/take.md"
        spoken.write_text(self.raw, encoding="utf-8")
        for source in ("author", "clone"):
            args = ["content.py", "rehearse", "demo", "--source", source, "--spoken", str(spoken)]
            with patch.object(content, "ROOT", self.root), patch.object(sys, "argv", args):
                result = content.main()
            self.assertEqual("style_sample" in result, source == "author")
        self.assertEqual(len(sl.listing(self.root)["samples"]), 1)

    def test_traversal_and_symlink_rejected(self):
        with self.assertRaises(ValueError):
            sl.evaluate_sample(self.root, "../secret")
        with self.assertRaises(ValueError):
            self.capture(episode="../secret")
        external = self.root / "elsewhere"
        external.mkdir()
        (self.root / "knowledge/private").symlink_to(external, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.capture()
        self.assertFalse(list(external.iterdir()))

    def test_corrupted_candidate_does_not_break_brief(self):
        name = self.capture()
        sl.propose(self.root, "opening", self.proposal(name))
        sl.decide(self.root, "opening", "accept", True, "确认")
        sl.path_for(self.root, "style-candidates", "opening").write_text("{broken")
        result = content.brief(self.root, self.p, "技术")["style_profile"]
        self.assertEqual(result["stale"], ["opening"])
        self.assertFalse(result["personal"])
        self.assertEqual(sl.listing(self.root)["candidates"][0]["status"], "stale")

    def test_cli_capture_propose_decide_and_brief(self):
        tmp = self.p / "transcripts/manual.md"
        tmp.write_text(self.raw, encoding="utf-8")
        proposal = self.p / "candidate.json"

        def call(*args):
            with patch.object(content, "ROOT", self.root), patch.object(sys, "argv", ["content.py", *args]):
                return content.main()

        sample = call("style-capture", "--source", "author", "--origin", "本人改稿",
                      "--file", str(tmp), "--episode", "demo")
        info = call("style-inspect", sample["id"])
        self.assertEqual(info["sample"]["text"], self.raw)
        proposal.write_text(json.dumps(self.proposal(sample["id"]), ensure_ascii=False), encoding="utf-8")
        self.assertEqual(call("style-propose", "start", "--file", str(proposal))["status"], "pending")
        self.assertFalse(call("brief", "demo")["style_profile"]["personal"])
        self.assertEqual(call("style-decide", "start", "--decision", "accept",
                              "--confirmed", "--note", "确认这条")["status"], "accepted")
        self.assertEqual(call("brief", "demo")["style_profile"]["personal"][0]["id"], "start")
        self.assertEqual(call("style-list")["candidates"][0]["status"], "accepted")

    def test_cli_no_relabel_take(self):
        with patch.object(content, "ROOT", self.root), patch.object(sys, "argv", [
            "content.py", "style-capture", "--take", "demo/human-v001", "--source", "author"
        ]):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                content.main()


if __name__ == "__main__":
    unittest.main()
