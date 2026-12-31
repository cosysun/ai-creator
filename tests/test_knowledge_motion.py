import json
import tempfile
from pathlib import Path
import unittest
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import knowledge_motion as km
import film_qa as qa

class KnowledgeTests(unittest.TestCase):
    def test_plan_and_review(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            item=dict.fromkeys(km.FIELDS,"具体动画")
            item.update(起始句=1,截至句=2)
            path=p/"knowledge-plan.json"
            path.write_text(json.dumps([item]))
            plan=km.load(p,2)
            expected=qa.packet({"knowledge":plan},km.checks(plan))
            form=dict(expected,reviewer="reviewer",run_ref="run",verdict="pass")
            with self.assertRaisesRegex(ValueError,"证据"):
                qa.validate(form,expected,[])
            item["截至句"]=3
            path.write_text(json.dumps([item]))
            with self.assertRaisesRegex(ValueError,"越界"):
                km.load(p,2)

    def test_import_changes_invalidate_fingerprint(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            motion=root/"motion";src=motion/"src";src.mkdir(parents=True)
            entry=src/"entry.tsx";entry.write_text("entry")
            imported=src/"component.tsx";imported.write_text("original")
            for name in ("package.json","package-lock.json","tsconfig.json","remotion.config.ts","remotion-ui-lock.json"):
                (motion/name).write_text(name)
            old=km.fingerprint(root,entry)
            imported.write_text("new")
            self.assertNotEqual(old,km.fingerprint(root,entry))
            outside=root/"outside.tsx";outside.touch()
            with self.assertRaisesRegex(ValueError,"可信"):
                km.fingerprint(root,outside)
