"""Regression signals from the anonymized '大睡理论' failure, not authorship detection."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from lint_script import inspect
from editorial import assess

FAILURE = ROOT / "tests/fixtures/oral_audit_failure.md"


class OralLintTests(unittest.TestCase):
    def test_failure_sample_flags_specific_patterns(self):
        warnings = inspect(FAILURE.read_text(encoding="utf-8"))
        for signal in ("审稿过程泄漏", "限定语集中", "反转句式重复", "过渡话术重复",
                       "短语重复「是固定步骤的通用操作」"):
            with self.subTest(signal=signal):
                self.assertTrue(any(signal in w for w in warnings), warnings)
        self.assertTrue(any("第 13 行" in w and "审稿过程泄漏" in w for w in warnings))

    def test_natural_hypothesis_and_necessary_attribution(self):
        text = ("假设你要整理一份很长的文档。\n"
                "你可以先让工具按主题归纳，再核对遗漏的内容。\n"
                "这是教学模拟，不是实测。\n"
                "厂商公布的测试结果只适用于指定任务。\n"
                "先看它能不能找到关键段落。")
        warnings = inspect(text)
        self.assertFalse(any(x in w for w in warnings for x in
                             ("限定语集中", "审稿过程泄漏", "反转句式重复")))

    def test_wrap_and_comments(self):
        text = ("# 待补核\n<!-- 审稿记录\n中文转引、待补核。\n-->\n"
                "不是分数，\n是操作时间。\n"
                "不是价格，\n是流程。\n"
                "不是次数，\n是结果。")
        warnings = inspect(text)
        self.assertFalse(any("审稿过程泄漏" in w for w in warnings))
        self.assertTrue(any("第 5、7、9 行" in w and "反转句式重复" in w for w in warnings), warnings)

    def test_repeat_count_by_distinct_sentence_and_no_ngram_flood(self):
        phrase = "固定步骤的通用操作"
        self.assertFalse(any("短语重复" in w for w in inspect((phrase + "，") * 3 + "结束。")))
        warnings = inspect(f"{phrase}。\n减少{phrase}。\n审视{phrase}。")
        self.assertEqual(sum("短语重复" in w for w in warnings), 1)
        self.assertTrue(any(phrase in w for w in warnings))

    def test_single_contrast_and_intentional_term_are_not_banned(self):
        text = "这是预测，不是定律。\n固定步骤的通用操作。\n再看固定步骤的通用操作。"
        self.assertFalse(any("重复" in w or "集中" in w for w in inspect(text)))

    def test_personal_experience_requires_evidence(self):
        line = "这张卡，是我熬夜学的一套技巧。"
        self.assertTrue(any("第一人称" in w for w in assess([line])))
        self.assertFalse(any("第一人称" in w for w in assess(
            [line], evidence=[dict(kind="personal", quote="我熬夜学的一套技巧")])))

    def test_cli_advisory_and_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "draft.md"
            original = FAILURE.read_bytes()
            path.write_bytes(original)
            result = subprocess.run([sys.executable, str(ROOT / "scripts/lint_script.py"), str(path)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("限定语集中", result.stdout)
            self.assertEqual(path.read_bytes(), original)
        self.assertFalse(inspect(""))
