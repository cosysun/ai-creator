"""Synthetic review receipts; no real delegation or model-quality claims."""
import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import creator as ws
import editorial_desk as d
import content as c
import writing_quality as q

BAD = "工具越来越强。\n实验室暂停了一个测试。\n所以行业判断永远不会过时。"
GOOD = "工具越来越强。\n假设报表只写订单数，不能据此判断广告效果。\n仍需要核对归因证据。"


class EditorialDeskTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copytree(ROOT / "templates", self.root / "templates")
        (self.root / "knowledge").mkdir()
        shutil.copy(ROOT / "knowledge/writing-methods.json", self.root / "knowledge")
        self.p = ws.new(self.root, "episode", "测试")

    def report(self, req, issues=None, source="delegated", prior=None):
        lines = d.script_lines(req["data"]["script"])
        return dict(request_id=req["id"],request_fingerprint=req["fingerprint"],
                    script_sha=req["data"]["script_sha"],source=source,identity="合成测试编辑",
                    host="fixture",run_ref=req["id"]+"-synthetic-only",thesis="工具与判断",
                    challenge="安全事件不证明行业判断长期有效",challenge_quote=lines[-1],
                    keep="提出工具变化",keep_quote=lines[0],
                    issues=issues if issues is not None else [],prior_decisions=prior or {})

    def issue(self):
        return dict(id="detour",kind="relevance",severity="major",quote="实验室暂停了一个测试。",
                    finding="不能支持行业判断的主张",action="remove",test="删除无关事件，改为可推演例子")

    def first(self):
        r = d.request(self.p,"first",BAD,"critical-editor","科技读者")
        d.submit(self.p,"initial",self.report(r,[self.issue()]))
        return r

    def test_cold_packet_no_author_plan_or_private_profile(self):
        r=d.request(self.p,"cold",BAD,"critical-editor","科技读者")
        self.assertEqual(set(r["data"]),{"episode_id","role","audience","script","script_sha","prior_review","created_at"})
        self.assertEqual(r["data"]["script_sha"],q.sha(BAD))
        with self.assertRaises(FileExistsError):
            d.request(self.p,"cold",GOOD,"critical-editor","科技读者")

    def test_anchor_hash_and_receipt_required(self):
        r=d.request(self.p,"cold",BAD,"critical-editor","受众")
        data=self.report(r);data["script_sha"]=q.sha(GOOD)
        with self.assertRaisesRegex(ValueError,"不匹配"):
            d.submit(self.p,"review",data)
        data=self.report(r); data["challenge_quote"]="不存在"
        with self.assertRaisesRegex(ValueError,"引用"):
            d.submit(self.p,"review",data)
        data=self.report(r);data.pop("run_ref")
        with self.assertRaisesRegex(ValueError,"run_ref"):
            d.submit(self.p,"review",data)

    def test_independent_required_only_for_high_risk(self):
        self.assertEqual(d.evaluate(self.p,GOOD,{},True)["status"],"self_only")
        with self.assertRaisesRegex(ValueError,"独立批判性"):
            d.evaluate(self.p,GOOD,{},True,True)
        r=d.request(self.p,"cold",GOOD,"critical-editor","观众")
        d.submit(self.p,"own",self.report(r,source="self"))
        with self.assertRaisesRegex(ValueError,"独立批判性"):
            d.evaluate(self.p,GOOD,{"editorial_desk":{"reviews":["own"]}},True,True)

    def test_other_role_cannot_substitute_critical_editor(self):
        r=d.request(self.p,"cold",GOOD,"copy-editor","观众")
        d.submit(self.p,"copy",self.report(r))
        with self.assertRaisesRegex(ValueError,"独立批判性"):
            d.evaluate(self.p,GOOD,{"editorial_desk":{"reviews":["copy"]}},True,True)

    def test_cannot_hide_known_major_by_selecting_clean_review(self):
        self.first()
        r=d.request(self.p,"another",GOOD,"critical-editor","观众")
        d.submit(self.p,"clean",self.report(r))
        with self.assertRaisesRegex(ValueError,"未纳入复核"):
            d.evaluate(self.p,GOOD,{"editorial_desk":{"reviews":["clean"]}},True,True)

    def test_complete_followup_can_close_real_remove(self):
        self.first()
        r=d.request(self.p,"second",GOOD,"critical-editor","观众","initial")
        prior={"detour":dict(verdict="resolved",reason="旧事件已删除，改成可判断的订单归因例子",
                            quote="假设报表只写订单数，不能据此判断广告效果。")}
        d.submit(self.p,"recheck",self.report(r,prior=prior))
        result=d.evaluate(self.p,GOOD,{"editorial_desk":{"reviews":["recheck"]}},True,True)
        self.assertEqual(result["status"],"independent_review_recorded")
        self.assertEqual(result["independent_roles"],["critical-editor"])
        with self.assertRaisesRegex(ValueError,"最终正文"):
            d.evaluate(self.p,GOOD+"\n",{"editorial_desk":{"reviews":["recheck"]}},True)

    def test_false_delete_or_self_closure_rejected(self):
        self.first()
        prior={"detour":dict(verdict="resolved",reason="声称删了",quote="工具越来越强。")}
        r=d.request(self.p,"same",BAD,"critical-editor","观众","initial")
        with self.assertRaisesRegex(ValueError,"原句仍存在"):
            d.submit(self.p,"same-review",self.report(r,prior=prior))
        r=d.request(self.p,"new",GOOD,"critical-editor","观众","initial")
        with self.assertRaisesRegex(ValueError,"自审不能关闭"):
            d.submit(self.p,"self-review",self.report(r,source="self",prior=prior))

    def test_independent_can_overrule_prior_advice_not_fake_delete(self):
        self.first()
        r=d.request(self.p,"same",BAD,"critical-editor","观众","initial")
        prior={"detour":dict(verdict="overruled",reason="合成协议示例：独立复核须说明真实反证",
                            quote="工具越来越强。")}
        with self.assertRaisesRegex(ValueError,"自审不能关闭"):
            d.submit(self.p,"self",self.report(r,source="self",prior=prior))
        d.submit(self.p,"overruled",self.report(r,prior=prior))
        self.assertEqual(d.evaluate(self.p,BAD,{"editorial_desk":{"reviews":["overruled"]}},True,True)["status"],
                         "independent_review_recorded")

    def test_missing_disposition_and_open_downgrade_rejected(self):
        self.first()
        r=d.request(self.p,"same",BAD,"critical-editor","观众","initial")
        with self.assertRaisesRegex(ValueError,"逐项"):
            d.submit(self.p,"no-decision",self.report(r))
        prior={"detour":dict(verdict="open",reason="仍然离题",quote=self.issue()["quote"])}
        issue=self.issue();issue["severity"]="minor"
        with self.assertRaisesRegex(ValueError,"原严重性"):
            d.submit(self.p,"downgraded",self.report(r,[issue],prior=prior))
        d.submit(self.p,"still-open",self.report(r,[self.issue()],prior=prior))
        with self.assertRaisesRegex(ValueError,"detour"):
            d.evaluate(self.p,BAD,{"editorial_desk":{"reviews":["still-open"]}},True,True)

    def test_delegation_claim_must_match_real_record(self):
        plan={"quality":{"reviewer":{"mode":"delegated","run_ref":"missing"}}}
        with self.assertRaisesRegex(ValueError,"委派声明"):
            d.evaluate(self.p,GOOD,plan,True)
        r=d.request(self.p,"new",GOOD,"critical-editor","观众")
        data=self.report(r);d.submit(self.p,"record",data)
        plan["quality"]["reviewer"]["run_ref"]=data["run_ref"]
        plan["editorial_desk"]={"reviews":["record"]}
        self.assertEqual(d.evaluate(self.p,GOOD,plan,True)["status"],"independent_review_recorded")

    def test_immutable_and_symlink(self):
        r=self.first()
        with self.assertRaises(FileExistsError):
            d.submit(self.p,"initial",self.report(r))
        with self.assertRaises(ValueError):
            d.get(self.p,"requests","../escape")
        f=d.folder(self.p,"reviews")/"initial.json"
        data=json.loads(f.read_text());data["data"]["source"]="manual";f.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError,"变化"):
            d.get(self.p,"reviews","initial")

    def test_review_records_not_auto_approval(self):
        e=ROOT/"examples/writing"
        shutil.copy(e/"research.md",self.p)
        raw=c.read(e/"report.md")
        plan=json.loads(c.read(e/"quality-plan.json"))
        req=d.request(self.p,"cold",raw,"critical-editor","观众")
        d.submit(self.p,"review",self.report(req))
        plan["editorial_desk"]={"reviews":["review"]}
        result=c.save_draft(self.root,self.p,raw,plan,ws.fingerprints(self.p,"script.md"),quality_required=True)
        self.assertEqual(result["approval"],"missing")
        self.assertEqual(result["review"]["editorial_desk"]["status"],"independent_review_recorded")

    def test_native_profiles_exist_and_dont_pin_model(self):
        import tomllib
        for role in ("critical-editor","copy-editor","fact-checker","researcher"):
            name="creator-"+role
            claude=(ROOT/".claude/agents"/(name+".md")).read_text()
            oc=(ROOT/".opencode/agents"/(name+".md")).read_text()
            codex=tomllib.loads((ROOT/".codex/agents"/(name+".toml")).read_text())
            self.assertIn("tools: Read",claude)
            self.assertIn("mode: subagent",oc)
            self.assertIn("effect: deny",oc)
            self.assertEqual(codex["name"],name.replace("-","_"))
            self.assertNotIn("model",codex)
