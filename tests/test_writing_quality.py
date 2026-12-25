"""Contract and regression tests, not model-quality evaluation."""
import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import content as c
import creator as ws
import writing_quality as q
import editorial_desk as desk


class QualityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        shutil.copytree(ROOT / "templates", self.root / "templates")
        (self.root / "knowledge").mkdir()
        shutil.copy(ROOT / "knowledge/writing-methods.json", self.root / "knowledge")
        self.p = ws.new(self.root, "quality", "测试")
        example = ROOT / "examples/writing"
        shutil.copy(example / "research.md", self.p)
        self.raw = c.read(example / "report.md")
        self.plan = json.loads(c.read(example / "quality-plan.json"))
        self.bad = c.read(ROOT / "tests/fixtures/quality_failure.md")

    def save(self, **kw):
        return c.save_draft(self.root, self.p, self.raw, self.plan,
                            ws.fingerprints(self.p, "script.md"), **kw)

    def test_two_positive_examples(self):
        for name in ("writing", "tokenizer"):
            e = ROOT / "examples" / name
            report = q.evaluate(c.read(e/"report.md"), json.loads(c.read(e/"quality-plan.json")), required=True)
            self.assertEqual(report["status"], "review_record_complete")
            self.assertEqual(report["reviewer"]["mode"], "self")
            self.assertIn("不代表作品优秀", report["caveat"])

    def test_missing_record_does_not_overwrite(self):
        self.plan.pop("quality")
        before = c.read(self.p/"script.md")
        self.assertEqual(c.evaluate(self.root, self.p, self.raw, self.plan)["quality"]["status"], "not_reviewed")
        with self.assertRaisesRegex(ValueError, "缺少 plan.quality"):
            self.save(quality_required=True)
        self.assertEqual(c.read(self.p/"script.md"), before)
        self.assertFalse(list((self.p/"versions").glob("ai-*")))

    def test_new_contract_replaces_legacy_review_not_double_forms(self):
        self.assertNotIn("reviews", self.plan)
        result = self.save(quality_required=True)
        self.assertEqual(result["review"]["desk"]["status"],"superseded_by_quality")
        self.assertEqual(result["review"]["quality"]["status"],"review_record_complete")

    def test_stale_after_any_edit(self):
        with self.assertRaisesRegex(ValueError, "正文版本"):
            q.evaluate(self.raw+"\n", self.plan, required=True)

    def test_gaps_and_duplicate_contribution(self):
        original = copy.deepcopy(self.plan)
        self.plan["quality"]["beats"][1]["start"] += 1
        with self.assertRaisesRegex(ValueError, "连续覆盖"):
            self.save(quality_required=True)
        self.plan = original
        beats = self.plan["quality"]["beats"]
        beats[1]["contribution"] = beats[0]["contribution"]
        with self.assertRaisesRegex(ValueError, "重复"):
            self.save(quality_required=True)

    def test_review_revision_and_missing_signal_response_block(self):
        self.plan["quality"]["checks"]["depth"]["verdict"] = "revise"
        with self.assertRaisesRegex(ValueError, "depth"):
            self.save(quality_required=True)
        self.plan["quality"]["checks"]["depth"]["verdict"] = "retain"
        self.plan["quality"]["signal_responses"].pop(next(iter(self.plan["quality"]["signal_responses"])))
        with self.assertRaisesRegex(ValueError, "质量门禁未通过"):
            self.save(quality_required=True)

    def test_distant_echo_and_disclaimer_cluster(self):
        text = ("这就是工具替人执行固定流程。\n"
                "第一句。第二句。第三句。第四句。\n"
                "最终还是工具替人执行固定流程。\n"
                "这是教学模拟。厂商自报。主观体感。没有复测。\n"
                + "无关观察。"*25)
        notes = q.inspect_candidate(text)["signals"]
        self.assertTrue(any("短语重复" in s["message"] for s in notes))
        self.assertTrue(any("限定语集中" in s["message"] for s in notes))

    def test_delegation_requires_reference(self):
        self.plan["quality"]["reviewer"]["mode"] = "delegated"
        with self.assertRaisesRegex(ValueError, "run_ref"):
            self.save(quality_required=True)

    def test_real_pattern_synthetic_failure(self):
        signals = q.inspect_candidate(self.bad)["signals"]
        self.assertTrue(any(s["blocking"] and "熬夜学" in s["message"] for s in signals))
        self.assertTrue(any("限定语集中" in s["message"] for s in signals))
        # Partial evidence in the same sentence cannot clear the personal claim.
        partial = [dict(kind="personal",quote="这张表")]
        self.assertTrue(any(s["blocking"] for s in q.signals(self.bad, partial)))
        full = [dict(kind="personal",quote="我熬夜学来的自动化技巧")]
        self.assertFalse(any(s["blocking"] for s in q.signals(self.bad, full)))

    def test_rejected_case_forces_actual_rewrite(self):
        q.capture_case(self.root, "old", self.bad, "不接受此稿", "ai", ["reasoning"])
        self.plan["quality"].update(mode="polish", baseline_sha=q.sha(self.bad))
        with self.assertRaisesRegex(ValueError, "实质重写"):
            self.save(quality_required=True, baseline_case="old")
        self.plan["quality"].update(mode="rewrite", changes=[dict(kind="replace_argument",
             before="另一个团队发布了安全通报。", after="咱们这周投没投广告，表里压根没写。",
             reason="从不相干的安全事件改为直接展示缺乏因果证据的任务")])
        with self.assertRaisesRegex(ValueError, "独立批判性复核"):
            self.save(quality_required=True, baseline_case="old")
        req=desk.request(self.p,"cold",self.raw,"critical-editor","周报读者")
        desk.submit(self.p,"cold-result",dict(request_id="cold",request_fingerprint=req["fingerprint"],
            script_sha=q.sha(self.raw),source="manual",identity="合成测试编辑",host="fixture",
            run_ref="fixture-only",thesis="证据与原因区分",challenge="广告未必不存在，只是不能证明因果",
            challenge_quote="咱们这周投没投广告，表里压根没写。",keep="复算增幅与原题对照",
            keep_quote="涨了四分之一",issues=[]))
        self.plan["editorial_desk"]={"reviews":["cold-result"]}
        result = self.save(quality_required=True, baseline_case="old")
        self.assertEqual(result["review"]["quality"]["status"], "review_record_complete")
        self.assertEqual(result["approval"], "missing")

    def test_punctuation_only_rewrite_cannot_pass(self):
        self.plan["quality"].update(mode="rewrite", baseline_sha=q.sha(self.raw.replace("。","！")),
            changes=[dict(kind="replace_example", before="得删六个字！",after="得删六个字。",
                          reason="仅换标点")])
        with self.assertRaisesRegex(ValueError,"只改变标点"):
            q.evaluate(self.raw,self.plan,self.raw.replace("。","！"),required=True)

    def test_case_private_immutable_and_traversal(self):
        q.capture_case(self.root,"old", self.bad, "真实否定", "ai", ["delivery"])
        self.assertEqual(q.get_case(self.root,"old")["script"], self.bad)
        self.assertEqual(q.cases(self.root)[0]["source"], "ai")
        self.assertNotIn("script", q.cases(self.root)[0])
        with self.assertRaises(FileExistsError):
            q.capture_case(self.root,"old", self.raw, "另一个反馈","ai",["depth"])
        with self.assertRaises(ValueError):
            q.get_case(self.root,"../old")
        self.assertFalse((self.root/"knowledge/private/style-learning").exists())

    def test_cli_save_default_gate_and_candidate_archive(self):
        self.plan.pop("quality")
        rawfile=self.root/"raw.md"; rawfile.write_text(self.raw)
        planfile=self.root/"plan.json"; planfile.write_text(json.dumps(self.plan))
        brief=self.root/"brief.json"; brief.write_text(json.dumps(c.brief(self.root,self.p,"")))
        argv=["content.py","edit",self.p.name,"--script",str(rawfile),"--plan",str(planfile),"--save-against",str(brief)]
        before=c.read(self.p/"script.md")
        with patch.object(c,"ROOT",self.root), patch.object(sys,"argv",argv):
            with self.assertRaisesRegex(ValueError,"缺少 plan.quality"):
                c.main()
        with patch.object(c,"ROOT",self.root), patch.object(sys,"argv",argv+["--draft-only"]):
            result=c.main()
        self.assertTrue(result["candidate_only"])
        self.assertEqual(c.read(self.p/"script.md"),before)
        self.assertEqual(c.read(self.p/"versions/candidate-v001.md"),self.raw)
        self.assertNotIn("creative_trials", result)
