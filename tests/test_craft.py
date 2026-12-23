"""All transcripts and approvals in these tests belong to disposable fixtures."""
import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import content as c
import craft
import creator as ws
import editorial


class CraftTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        shutil.copytree(ROOT / "templates", self.root / "templates")
        (self.root / "knowledge").mkdir()
        shutil.copy(ROOT / "knowledge/writing-methods.json", self.root / "knowledge")
        self.p = ws.new(self.root, "draft", "测试")
        self.plan, self.text = self.demo(self.p, "writing")

    def demo(self, p, name):
        demo = ROOT / "examples" / name
        shutil.copy(demo / "research.md", p)
        return json.loads(c.read(demo / "plan.json")), c.read(demo / "report.md")

    def save(self, p, text, plan):
        return c.save_draft(self.root, p, text, plan, ws.fingerprints(p, "script.md"), strict=True)

    def test_reference_index_and_private_import(self):
        result = c.brief(self.root, self.p, "分词 BPE")
        self.assertTrue(result["matched"])
        self.assertIn("Tokenizer", result["references"][0]["work"])
        item = copy.deepcopy(result["references"][0])
        item["url"] = "https://youtu.be/zduSFxRajkE?t=30"
        with self.assertRaisesRegex(ValueError, "已有"):
            c.add_reference(self.root, "duplicate", item)
        item.update(url="https://example.org/clip", tags=["独有主题"])
        c.add_reference(self.root, "new-work", item)
        result = c.brief(self.root, self.p, "独有主题")
        self.assertEqual(result["references"][0]["url"], item["url"])
        self.assertEqual(result["total_references"], 8)
        self.assertFalse(c.brief(self.root, self.p, "")["matched"])

    def test_reference_rejects_bad_input(self):
        sample = c.methods(self.root)[0]
        for change in [dict(url="file:///private"), dict(tags=[]), dict(locator=" "),
                       dict(url="https://a:b@example.org")]:
            with self.assertRaises(ValueError):
                c.add_reference(self.root, "bad", dict(sample, **change))
        with self.assertRaises(ValueError):
            c.add_reference(self.root, "../x", sample)

    def test_two_complete_examples_and_approvals(self):
        for name in ("writing", "tokenizer"):
            plan, raw = self.demo(self.p, name)
            result = self.save(self.p, raw, plan)
            self.assertEqual(result["approval"], "missing")
            desk = result["review"]["desk"]
            self.assertEqual(len(desk["dimensions"]), 7)
            self.assertEqual(desk["pending"], [])
            self.assertTrue(all(item["lines"] for item in desk["dimensions"].values()))

    def test_incomplete_reviews_never_save_in_strict_mode(self):
        self.plan["reviews"]["吸引力"]["status"] = "待改"
        with self.assertRaisesRegex(ValueError, "吸引力"):
            self.save(self.p, self.text, self.plan)
        self.plan.pop("reviews")
        report = c.evaluate(self.root, self.p, self.text, self.plan)
        self.assertEqual(len(report["desk"]["pending"]), 7)
        with self.assertRaisesRegex(ValueError, "审稿尚未完成"):
            self.save(self.p, self.text, self.plan)
        self.assertFalse(list((self.p / "versions").glob("ai-v*.md")))

    def test_reviews_follow_current_text(self):
        self.plan["reviews"]["理解成本"]["quote"] = "已经被删掉的句子"
        with self.assertRaisesRegex(ValueError, "重审"):
            self.save(self.p, self.text, self.plan)

    def test_unknown_structure_rejected_and_old_plan_supported(self):
        angle = self.plan["angles"][0]
        angle["story"]["arc"] = "随便填"
        with self.assertRaises(ValueError):
            self.save(self.p, self.text, self.plan)
        angle.pop("story")
        self.plan.pop("reviews")
        self.assertTrue(c.evaluate(self.root, self.p, self.text, self.plan)["narrative"]["inferred"])
        with self.assertRaisesRegex(ValueError, "完整"):
            self.save(self.p, self.text, self.plan)

    def test_structure_matches_even_with_unrelated_words(self):
        other = ws.new(self.root, "previous", "周报")
        self.demo(other, "writing")
        self.save(other, self.text, self.plan)
        ws.approve(self.root, other.name, "script.md", "test")
        hist = c.recent(self.root, self.p.name)
        self.assertEqual(hist[0]["inferred"], [])
        self.assertEqual(hist[0]["story"]["arc"], "纠错追因")
        lines = ["红球和蓝球，你选哪个？", "这个直觉有个漏洞。", "换成硬币呢？"]
        current = craft.structure(lines, self.plan["angles"][0])
        report = craft.diversity(current, hist)
        self.assertTrue(any("共用" in warning for warning in report["warnings"]))
        self.assertFalse(craft.diversity(craft.structure(lines, self.plan["angles"][1]), hist)["warnings"])
        (other / "script.md").write_text("先看这张照片。")
        self.assertFalse(c.recent(self.root, self.p.name))
        ws.approve(self.root, other.name, "script.md", "test")
        self.assertEqual(c.recent(self.root, self.p.name)[0]["story"], {"opening": "现场演示"})

    def test_limit_and_inference(self):
        for i in range(12):
            p = ws.new(self.root, "prev-" + str(i), "旧稿")
            (p / "script.md").write_text("做一道题。\n手里只有一张图。\n回到开头的例子。")
            ws.approve(self.root, p.name, "script.md", "test")
        recent = c.recent(self.root, "draft")
        self.assertEqual(len(recent), 10)
        self.assertTrue(all(set(r["inferred"]) == {"opening", "ending"} for r in recent))
        self.assertEqual(craft.structure(["为什么？"])["story"], {})

    def test_learn_distinct_episodes_and_exclusions(self):
        for p in (self.p, ws.new(self.root, "two", "另一篇")):
            (p / "script.md").write_text("接下来我们来看这张图片。")
            for source in ("recorded", "author", "clone", "unknown"):
                c.rehearse(p, "咱们瞧瞧\n这张图片。", None, source)
        first = ["draft/human-v001", "draft/human-v002", "two/human-v003", "two/human-v004"]
        self.assertFalse(c.learn(self.root, first)["candidates"])
        result = c.learn(self.root, first + ["two/human-v002"])
        self.assertEqual(result["excluded"], first[2:])
        self.assertEqual(result["candidates"][0]["spoken"], "瞧瞧")
        self.assertEqual(len(result["candidates"][0]["examples"]), 2)
        self.assertFalse((self.root / "knowledge/private").exists())
        with self.assertRaises(ValueError):
            c.learn(self.root, ["../two/human-v001"])

    def test_transcript_segmentation_numbers_and_personal_claim(self):
        self.assertFalse(list(craft.substitutions("我用了20次。", "我用了\n30次。")))
        self.assertFalse(list(craft.substitutions("这是一段口播。", "这是一段\n口播！")))
        self.assertTrue(editorial.assess(["我现在用软件有一个习惯。"]))


if __name__ == "__main__":
    unittest.main()
