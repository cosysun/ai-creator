"""Offline research loop. All works, observations and feedback below are synthetic."""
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
import craft
import creative_research as cr
import creator as ws


class CreativeResearchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copytree(ROOT / "templates", self.root / "templates")
        (self.root / "knowledge").mkdir()
        shutil.copy(ROOT / "knowledge/writing-methods.json", self.root / "knowledge")
        self.p = ws.new(self.root, "demo", "分词教程")
        self.raw = "先看这个例子。再解释原因。"
        (self.p / "script.md").write_text(self.raw, encoding="utf-8")

    def work(self, access="clip", **overrides):
        data = dict(creator="虚构教学者", work="虚构示例", url="https://example.org/work",
                    checked_on="2026-12-25", observations=[
                        dict(id="opening", access=access, source_url="https://example.org/work",
                             locator="首段", observed="先展示两种输入，再问差异",
                             limitation="只看了这个片段，未验证传播效果")])
        return dict(data, **overrides)

    def idea(self, **overrides):
        data = dict(name="对比两种输入", rationale="推测具体差异能产生问题",
                    use="有两种可比较的真实输入", avoid="新闻快讯无需硬造对照",
                    original_example="自己构造两份不同长度的文本", evaluation="观众能指出差异",
                    problems=["clarity", "hook"], tags=["分词", "Token"],
                    steps=["展示两个输入", "解释差异"],
                    evidence=[dict(study_id="study", observation_id="opening")])
        return dict(data, **overrides)

    def setup_method(self, access="clip"):
        cr.study(self.root, "study", self.work(access))
        return cr.method(self.root, "contrast", self.idea())

    def use(self, **overrides):
        return dict(dict(method_id="contrast", quote="先看这个例子。",
                         reason="先交代具体任务", adaptation="将物件对照改作文本对照",
                         expected_signal="能复述两个输入差异", limitation="只用假设例子"), **overrides)

    def trial(self):
        self.setup_method()
        return cr.apply(self.root, "trial", dict(self.use(), episode="demo", version="script.md"))

    def event(self, trial, **overrides):
        return dict(dict(trial_id=trial["id"], script_sha=trial["data"]["script_sha"],
                         source="author", source_ref="本期作者试讲反馈（测试）",
                         observed="能更清楚地复述差异", interpretation="本次反馈支持预期信号",
                         limitations="只测一个人，不能推广", outcome="supported"), **overrides)

    def test_research_requires_actual_location_and_access_kind(self):
        for bad in (dict(observations=[]), dict(checked_on="2026-13-25"),
                    dict(url="file:///private")):
            with self.assertRaises(ValueError):
                cr.study(self.root, "bad", self.work(**bad))
        for key, value in (("locator", ""), ("access", "probably"), ("limitation", "")):
            item = self.work()
            item["observations"][0][key] = value
            with self.assertRaises(ValueError):
                cr.study(self.root, "bad", item)
        self.assertFalse(cr.library(self.root)["studies"])

    def test_canonical_duplicate_and_extending_same_work(self):
        first = self.work(url="https://youtu.be/abcdefghijk?t=1")
        cr.study(self.root, "original", first)
        duplicate = self.work(url="https://www.youtube.com/watch?v=abcdefghijk")
        with self.assertRaisesRegex(ValueError, "已研究"):
            cr.study(self.root, "duplicate", duplicate)
        with self.assertRaisesRegex(ValueError, "没有新的"):
            cr.study(self.root, "same", dict(duplicate, extends="original"))
        duplicate["observations"][0]["access"] = "full_video"
        result = cr.study(self.root, "follow-up", dict(duplicate, extends="original"))
        self.assertEqual(result["data"]["work_key"], "youtube:abcdefghijk")
        self.assertEqual(craft.reference_key("https://www.youtube.com/shorts/abcdefghijk"), "youtube:abcdefghijk")
        with self.assertRaises(ValueError):
            cr.study(self.root, "other", self.work(extends="original"))

    def test_method_must_cite_existing_observation_and_limit(self):
        cr.study(self.root, "study", self.work())
        for kwargs in (dict(evidence=[]), dict(evidence=[dict(study_id="study", observation_id="missing")]),
                       dict(problems=["not-real"]), dict(avoid=""), dict(original_example="")):
            with self.assertRaises(ValueError):
                cr.method(self.root, "bad", self.idea(**kwargs))
        method = cr.method(self.root, "contrast", self.idea())
        self.assertEqual(method["data"]["evidence"][0]["access"], "clip")
        self.assertEqual(method["data"]["evidence"][0]["work_url"], "https://example.org/work")
        with self.assertRaises(FileExistsError):
            cr.method(self.root, "contrast", self.idea())

    def test_problem_search_can_transfer_across_topics(self):
        self.setup_method()
        result = cr.find(self.root, "图像识别", ["clarity"])
        self.assertEqual(result["methods"][0]["match"], "problem_only")
        self.assertFalse(result["needs_research"])
        self.assertEqual(cr.find(self.root, "分词", ["clarity"])["methods"][0]["match"], "topic_and_problem")
        self.assertFalse(cr.find(self.root, "分词", ["visual"])["methods"])
        self.assertTrue(cr.find(self.root, "分词", ["visual"])["needs_research"])
        self.assertFalse(cr.find(self.root, "无关")["methods"])

    def test_limited_evidence_prompts_research_and_legacy_not_promoted(self):
        self.setup_method("description")
        result = content.brief(self.root, self.p, "分词", ["clarity"])["creative_research"]
        self.assertTrue(result["methods"][0]["limited_evidence"])
        self.assertTrue(result["needs_research"])
        self.assertTrue(result["legacy"]["matched"])
        self.assertEqual(len(result["methods"]), 1)
        self.assertEqual(len(cr.library(self.root)["studies"]), 1)

    def test_invalid_quote_or_missing_method_does_not_record_use(self):
        self.setup_method()
        for overrides in (dict(quote="不存在的句子"), dict(method_id="absent"), dict(expected_signal="")):
            with self.assertRaises(ValueError):
                cr.apply(self.root, "bad", dict(self.use(**overrides), episode="demo", version="script.md"))
        self.assertFalse(cr.library(self.root)["trials"])

    def test_trial_preserves_version_and_is_idempotent(self):
        before = ws.fingerprints(self.p, "script.md")
        trial = self.trial()
        result = cr.apply(self.root, "again", dict(self.use(), episode="demo", version="script.md"))
        self.assertEqual(result["id"], trial["id"])
        self.assertEqual(ws.fingerprints(self.p, "script.md"), before)
        (self.p / "script.md").write_text("作者新稿。", encoding="utf-8")
        self.assertEqual(cr.payload(self.root, "trials", "trial")["data"]["script_snapshot"], self.raw)
        cr.feedback(self.root, "event", self.event(trial))
        self.assertEqual(cr.find(self.root, "分词")["methods"][0]["history"]["applications"], 1)

    def test_feedback_bound_to_trial_and_cannot_claim_effect_from_metrics(self):
        trial = self.trial()
        for overrides in (dict(script_sha="wrong"), dict(source="editor"), dict(source="publication"),
                          dict(source="publication", outcome="inconclusive")):
            with self.assertRaises(ValueError):
                cr.feedback(self.root, "bad", self.event(trial, **overrides))
        cr.feedback(self.root, "author-event", self.event(trial))
        cr.feedback(self.root, "metrics", self.event(
            trial, source="publication", outcome="inconclusive", window="发布后24小时",
            metric_context="100次播放，选择题材差异；没有对照", observed="观看时长变化",
            interpretation="仅描述变化"))
        with self.assertRaises(ValueError):
            cr.feedback(self.root, "duplicate", self.event(trial))
        history = cr.find(self.root, "分词")["methods"][0]["history"]
        self.assertEqual(history["feedback_sources"], {"author": 1, "publication": 1})
        self.assertEqual(history["observed_outcomes"], {"supported": 1, "inconclusive": 1})
        self.assertEqual(history["episodes"], 1)

    def test_source_change_invalidates_method_and_feedback_not_used_for_ranking(self):
        trial = self.trial()
        cr.feedback(self.root, "event", self.event(trial))
        path = cr.path_for(self.root, "studies", "study")
        item = json.loads(path.read_text())
        item["data"]["observations"][0]["observed"] = "不同观察"
        item["fingerprint"] = cr.digest(item["data"])
        path.write_text(json.dumps(item), encoding="utf-8")
        found = cr.find(self.root, "分词")
        self.assertFalse(found["methods"])
        self.assertIn("methods/contrast", found["stale"])

    def test_rank_does_not_use_publication_performance_or_inferred_quality(self):
        trial = self.trial()
        cr.method(self.root, "also", self.idea())
        before = [m["id"] for m in cr.find(self.root, "分词", ["clarity"])["methods"]]
        cr.feedback(self.root, "event", self.event(trial))
        after = [m["id"] for m in cr.find(self.root, "分词", ["clarity"])["methods"]]
        self.assertEqual(before, after)

    def test_plan_integration_auto_records_only_after_save(self):
        self.setup_method()
        demo = ROOT / "examples/writing"
        raw = (demo / "report.md").read_text()
        plan = json.loads((demo / "plan.json").read_text())
        shutil.copy(demo / "research.md", self.p / "research.md")
        plan["creative_uses"] = [self.use(quote=plan["angles"][0]["opening"])]
        # Use a known spoken quote from the existing evidence mapping instead
        # of assuming the selected opening occupies one line.
        plan["creative_uses"][0]["quote"] = plan["evidence"][0]["quote"]
        report = content.evaluate(self.root, self.p, raw, plan, strict=True)
        self.assertEqual(len(report["creative_uses"]), 1)
        self.assertFalse(cr.library(self.root)["trials"])
        result = content.save_draft(self.root, self.p, raw, plan,
                                    ws.fingerprints(self.p, "script.md"), strict=True)
        self.assertEqual(result["approval"], "missing")
        self.assertFalse(result["creative_trials"]["errors"])
        trial = cr.library(self.root)["trials"][0]
        self.assertEqual(trial["version"], result["version"])
        self.assertEqual(trial["method_id"], "contrast")

    def test_invalid_plan_does_not_save_or_apply(self):
        self.setup_method()
        demo = ROOT / "examples/writing"
        raw = (demo / "report.md").read_text()
        plan = json.loads((demo / "plan.json").read_text())
        shutil.copy(demo / "research.md", self.p / "research.md")
        plan["creative_uses"] = [self.use(quote="无此原文")]
        with self.assertRaises(ValueError):
            content.save_draft(self.root, self.p, raw, plan,
                               ws.fingerprints(self.p, "script.md"))
        self.assertFalse(cr.library(self.root)["trials"])
        self.assertEqual((self.p / "script.md").read_text(), self.raw)

    def test_cli_end_to_end_commands(self):
        def call(*args):
            with patch.object(content, "ROOT", self.root), patch.object(sys, "argv", ["content.py", *args]):
                return content.main()
        def write(name, item):
            path = self.p / name
            path.write_text(json.dumps(item, ensure_ascii=False), encoding="utf-8")
            return str(path)
        self.assertEqual(call("creative-study", "study", "--file", write("study.json", self.work()))["id"], "study")
        call("creative-method", "contrast", "--file", write("method.json", self.idea()))
        found = call("creative-find", "--problem", "clarity")
        self.assertEqual(found["methods"][0]["id"], "contrast")
        trial = call("creative-apply", "trial", "--file", write("trial.json",
                     dict(self.use(), episode="demo", version="script.md")))
        data = call("creative-show", "trials", trial["id"])
        call("creative-feedback", "feedback", "--file", write("feedback.json", self.event(data)))
        self.assertEqual(call("creative-library")["feedback"][0]["outcome"], "supported")
        self.assertEqual(call("brief", "demo", "--problem", "clarity")["creative_research"]["methods"][0]["id"], "contrast")

    def test_builtin_public_studies_available_without_private_writes(self):
        shutil.copytree(ROOT / "knowledge/creative-research", self.root / "knowledge/creative-research")
        result = cr.find(self.root, "Agent", ["clarity"])
        self.assertEqual(result["methods"][0]["id"], "start-from-diagnostic-gap")
        self.assertEqual(len(result["methods"]), 2)
        self.assertFalse(result["needs_research"])
        self.assertFalse((self.root / "knowledge/private").exists())
        with self.assertRaises(FileExistsError):
            cr.put(self.root, "methods", "start-from-diagnostic-gap", {})
        self.assertEqual(len(cr.library(self.root)["studies"]), 2)

    def test_revision_requires_new_evidence_or_actual_feedback_record(self):
        trial = self.trial()
        override = dict(supersedes="contrast", revision_reason="对照的第二步需调整",
                        use="只保留必要对照")
        with self.assertRaisesRegex(ValueError, "新的观察"):
            cr.method(self.root, "revision", self.idea(**override))
        cr.feedback(self.root, "event", self.event(trial, outcome="mixed"))
        old = cr.find(self.root, "分词")["methods"][0]["history"]
        self.assertTrue(old["review_needed"])
        self.assertEqual(old["recent_feedback"][0]["outcome"], "mixed")
        cr.method(self.root, "revision", self.idea(**override, revision_feedback=["event"]))
        result = cr.find(self.root, "分词")
        self.assertEqual([m["id"] for m in result["methods"]], ["revision"])
        self.assertEqual(result["superseded"], ["contrast"])
        self.assertEqual(result["methods"][0]["history"]["applications"], 0)
        self.assertEqual(cr.payload(self.root, "methods", "contrast")["data"]["name"], self.idea()["name"])

    def test_refuses_symlink_and_traversal(self):
        with self.assertRaises(ValueError):
            cr.payload(self.root, "studies", "../secret")
        external = self.root / "elsewhere"
        external.mkdir()
        (self.root / "knowledge/private").symlink_to(external, target_is_directory=True)
        with self.assertRaises(ValueError):
            cr.study(self.root, "study", self.work())
        self.assertFalse(list(external.iterdir()))


if __name__ == "__main__":
    unittest.main()
