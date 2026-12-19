import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

creator = load("creator")
installer = load("install")
lint = load("lint_script")

class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        shutil.copytree(ROOT / "templates", self.root / "templates")
        shutil.copytree(ROOT / ".agents", self.root / ".agents")
        (self.root / "episodes").mkdir()

    def tearDown(self):
        self.temp.cleanup()

    def test_new_and_resume(self):
        p = creator.new(self.root, "agent-skills", "测试标题")
        self.assertEqual(creator.status(p)["title"], "测试标题")
        self.assertEqual(creator.status(p)["approvals"]["script.md"], "missing")
        self.assertTrue((p / "recordings").is_dir())

    def test_no_overwrite(self):
        p = creator.new(self.root, "ep", "标题")
        (p / "context.md").write_text("用户原话", encoding="utf-8")
        with self.assertRaises(ValueError):
            creator.new(self.root, "ep", "其他标题")
        self.assertEqual((p / "context.md").read_text(encoding="utf-8"), "用户原话")

    def test_invalid_ids(self):
        for name in ("../outside", "/tmp/escape", "UP", "a--b", "", "x" * 81):
            with self.subTest(name=name), self.assertRaises(ValueError):
                creator.new(self.root, name, "测试")

    def test_script_approval_invalidation(self):
        p = creator.new(self.root, "ep", "标题")
        (p / "script.md").write_text("这是经过讨论的真实口播。", encoding="utf-8")
        creator.approve(self.root, "ep", "script.md", "测试中模拟用户明确确认")
        self.assertEqual(creator.status(p)["approvals"]["script.md"], "valid")
        (p / "research.md").write_text("更新事实与限定", encoding="utf-8")
        self.assertEqual(creator.status(p)["approvals"]["script.md"], "stale")
        creator.approve(self.root, "ep", "script.md", "测试中模拟再次确认")
        self.assertEqual(creator.status(p)["approvals"]["script.md"], "valid")
        (p / "script.md").write_text("另一个版本", encoding="utf-8")
        self.assertEqual(creator.status(p)["approvals"]["script.md"], "stale")
        self.assertEqual(len(creator.read_state(p)["approvals"]), 2)

    def test_plan_approval_depends_on_script(self):
        p = creator.new(self.root, "ep", "标题")
        (p / "recording-plan.md").write_text("镜头 A：真实口播", encoding="utf-8")
        with self.assertRaises(ValueError):
            creator.approve(self.root, "ep", "recording-plan.md", "测试确认")
        (p / "script.md").write_text("这是口播正文。", encoding="utf-8")
        creator.approve(self.root, "ep", "script.md", "测试确认")
        creator.approve(self.root, "ep", "recording-plan.md", "测试确认")
        self.assertEqual(creator.status(p)["approvals"]["recording-plan.md"], "valid")
        (p / "decisions.md").write_text("改变主线", encoding="utf-8")
        self.assertEqual(creator.status(p)["approvals"]["recording-plan.md"], "stale")

    def test_blank_template_cannot_approve(self):
        creator.new(self.root, "ep", "标题")
        with self.assertRaises(ValueError):
            creator.approve(self.root, "ep", "script.md", "测试确认")

    def test_state_schema(self):
        p = creator.new(self.root, "ep", "标题")
        data = creator.read_state(p)
        data["schema_version"] = 999
        creator.save_json(p / "state.json", data)
        with self.assertRaises(ValueError):
            creator.check(p)

    def test_missing_file(self):
        p = creator.new(self.root, "ep", "标题")
        (p / "discussion.md").unlink()
        with self.assertRaises(ValueError):
            creator.check(p)

    def test_symlink_escape(self):
        p = self.root / "episodes" / "escape"
        p.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(ValueError):
            creator.episode(self.root, "escape")

    def test_skill_format_and_adapters(self):
        installer.validate_skills(self.root)
        installer.install(self.root, "codex")
        installer.install(self.root, "opencode")
        installer.install(self.root, "claude-code")
        installer.install(self.root, "claude-code")
        for name in installer.CORE:
            link = self.root / ".claude" / "skills" / name
            self.assertTrue(link.is_symlink())
            self.assertTrue((link / "SKILL.md").is_file())

    def test_no_clobber_adapter(self):
        p = self.root / ".claude" / "skills" / "creator"
        p.mkdir(parents=True)
        (p / "SKILL.md").write_text("existing")
        with self.assertRaises(ValueError):
            installer.install(self.root, "claude-code")
        self.assertEqual((p / "SKILL.md").read_text(), "existing")

    def test_lint_is_advisory(self):
        self.assertTrue(lint.inspect("值得一提的是，" + "测试" * 40))
        self.assertFalse(lint.inspect("这是一个简短的句子。"))

if __name__ == "__main__":
    unittest.main()
