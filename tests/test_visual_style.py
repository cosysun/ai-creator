import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import film_qa
import visual_style as style


class StyleTests(unittest.TestCase):
    def test_incomplete_or_unordered_sections(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            for ends in ([1], [1, 1], [3, 2], [True, 2], [0, 2]):
                book = dict.fromkeys(style.FIELDS, "风格")
                book["段落"] = [dict(截至句=n, 场景="剪辑", 如何延续风格="纸纹") for n in ends]
                (p / "visual-bible.json").write_text(json.dumps(book))
                with self.assertRaises(ValueError):
                    style.load(p, 2)

    def test_pair_sampling(self):
        cues = [dict(at=i*30, end=i*30+30) for i in range(4)]
        book = {"段落": [{"截至句": 2}, {"截至句": 4}]}
        self.assertEqual(list(style.pairs(book, cues)), [(0.5, 3.5), (1.5, 2.5)])

    def test_copied_comments(self):
        checks = style.checks({"段落": [{"场景": "夜景"}, {"场景": "工时"}]})
        expected = film_qa.packet({}, checks)
        signed = dict(expected, reviewer="critic", run_ref="test", verdict="pass",
                      evidence=dict.fromkeys(checks, "风格一致"))
        with self.assertRaisesRegex(ValueError, "同一评语"):
            film_qa.validate(signed, expected, [])
