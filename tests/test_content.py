"""Offline Content Studio regression tests, no personal materials or remote calls."""
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import creator as ws
import content
import editorial
import studio


class ContentTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copytree(ROOT / "templates", self.root / "templates")
        (self.root / "knowledge").mkdir()
        shutil.copy(ROOT / "knowledge/writing-methods.json", self.root / "knowledge")
        self.p = ws.new(self.root, "fixture", "周报")
        demo = ROOT / "examples/writing"
        shutil.copy(demo / "research.md", self.p / "research.md")
        self.plan = json.loads(content.read(demo / "plan.json"))
        self.raw = content.read(demo / "report.md")
        self.card = dict(kind="style", tags=["技术讲解"], text="演示时先出题",
                         source="测试口述 D01", scope="只有互动题")
        self.versions = self.p / "versions"

    def save(self, raw=None):
        return content.save_draft(self.root, self.p, raw or self.raw, self.plan,
                                  ws.fingerprints(self.p, "script.md"))

    def test_brief_is_private_and_read_only(self):
        with self.assertRaises(ValueError):
            content.remember(self.root, "entry", self.card, False)
        self.assertFalse((self.root / "knowledge/private").exists())
        content.remember(self.root, "entry", self.card, True)
        with self.assertRaises(FileExistsError):
            content.remember(self.root, "entry", self.card, True)
        self.assertFalse(content.brief(self.root, self.p, "")["materials"])
        info = content.brief(self.root, self.p, "技术讲解")
        self.assertEqual(info["materials"][0]["scope"], "只有互动题")
        self.assertEqual(len(info["references"]), 3)
        self.assertFalse(list(self.versions.glob("ai-*")))

    def test_recent_skips_unapproved_and_stale(self):
        other = ws.new(self.root, "other", "旧稿")
        (other / "script.md").write_text(self.raw)
        self.assertFalse(content.recent(self.root, "fixture"))
        ws.approve(self.root, "other", "script.md", "fixture")
        self.assertEqual(content.recent(self.root, "fixture")[0]["id"], "other")
        self.assertTrue(any("other" in s for s in self.save()["review"]["warnings"]))
        (other / "research.md").write_text("资料更新")
        self.assertFalse(content.recent(self.root, "fixture"))

    def test_weak_openings_and_unverified_experience(self):
        lines = ["你有没有遇到过这种情况？", "我实测了五个模型。",
                 "每次都不一样。", "每次做出来的效果都不一样。"]
        notes = editorial.assess(lines)
        self.assertTrue(any("开场" in x for x in notes))
        self.assertTrue(any("第一人称" in x for x in notes))
        self.assertTrue(any("相近" in x for x in notes))

    def test_oral_lint_reaches_content_and_studio_review(self):
        bad = (ROOT / "tests/fixtures/oral_audit_failure.md").read_text(encoding="utf-8")
        raw = self.raw + "\n" + bad
        report = content.evaluate(self.root, self.p, raw, self.plan, strict=True)
        self.assertTrue(any("限定语集中" in w for w in report["warnings"]))
        self.assertEqual(report["desk"]["pending"], [])
        (self.p / "script.md").write_text(raw, encoding="utf-8")
        report = studio.review(self.p)
        self.assertIn("审稿过程泄漏", str(report))
        self.assertEqual(ws.approved(self.p, ws.read_state(self.p), "script.md"), "missing")

    def test_duplicate_angles_and_invalid_selection(self):
        a, b = self.plan["angles"]
        b["question"] = a["question"]
        report = content.evaluate(self.root, self.p, self.raw, self.plan)
        self.assertTrue(any("问题相近" in w for w in report["warnings"]))
        self.plan["selected"] = "missing"
        with self.assertRaises(ValueError):
            self.save()

    def test_invalid_evidence_locations(self):
        entry = self.plan["evidence"][1]
        entry["ref"] = "F0"
        with self.assertRaisesRegex(ValueError, "research.md"):
            self.save()
        entry.update(kind="personal", ref="D01")
        with self.assertRaisesRegex(ValueError, "discussion.md"):
            self.save()
        (self.p/"discussion.md").write_text("D01 本人提供测试资料")
        entry["quote"] = "这句话没出现在段落里"
        with self.assertRaisesRegex(ValueError, "无法定位"):
            self.save()

    def test_draft_history_preserves_approval_rules(self):
        first = self.save()
        self.assertEqual(first["version"], "ai-v001")
        self.assertEqual(first["approval"], "missing")
        ws.approve(self.root, self.p.name, "script.md", "fixture")
        second = self.save(self.raw + "\n我们再试试。")
        self.assertEqual(second["approval"], "stale")
        self.assertEqual(content.read(self.versions/"ai-v001.md"), self.raw)
        self.assertEqual(content.read(self.versions/"ai-v002/previous-script.md"), self.raw)
        self.assertIn("F01", content.read(self.p/"script-notes.md"))

    def test_concurrent_edit_prevents_save(self):
        before = content.brief(self.root, self.p, "")
        (self.p / "script.md").write_text("人工更改")
        with self.assertRaisesRegex(ValueError, "变化"):
            content.save_draft(self.root, self.p, self.raw, self.plan, before["version"])
        self.assertEqual(content.read(self.p / "script.md"), "人工更改")

    def test_script_write_failure_restores_notes(self):
        original = (self.p / "script-notes.md").read_bytes()
        swap = content.swap

        def fail(path, data):
            if path.name == "script.md":
                raise OSError("模拟写入错误")
            swap(path, data)

        with patch.object(content, "swap", side_effect=fail), self.assertRaises(OSError):
            self.save()
        self.assertEqual((self.p / "script-notes.md").read_bytes(), original)

    def test_transcript_is_never_a_style_approval(self):
        self.save()
        content.rehearse(self.p, self.raw, "ai-v001")
        spoken = "1\n00:00:00,000 --> 00:00:03,000\n先看这张表。\n"
        report = content.rehearse(self.p, spoken, "ai-v001")
        self.assertEqual(report["spoken"]["opening"], "先看这张表。")
        self.assertEqual(report["version"], "human-v002")
        self.assertTrue(report["edits"])
        self.assertEqual(content.read(self.versions/"human-v002.md"), spoken)
        self.assertEqual(content.read(self.p/"script.md"), self.raw)
        self.assertFalse((self.root / "knowledge/private").exists())

    def test_reject_link_and_traversal(self):
        with self.assertRaises(ValueError):
            content.remember(self.root, "../escape", self.card, True)
        with self.assertRaises(ValueError):
            content.rehearse(self.p, "示例", "../foo")
        (self.root / "knowledge/private").symlink_to(self.p, target_is_directory=True)
        with self.assertRaises(ValueError):
            content.remember(self.root, "bad", self.card, True)
        self.assertFalse((self.p/"materials").exists())
