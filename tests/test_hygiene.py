from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "hygiene.py"
sys.path.insert(0, str(ROOT / "scripts"))
import hygiene


def write_checkpoint(folder, files=None, receipt=False):
    folder.mkdir(parents=True, exist_ok=True)
    payload = {"schema_version": 1, "episode_id": "example", "files": []}
    (folder / "manifest.json").write_text(json.dumps(payload, ensure_ascii=False) + "\n", encoding="utf-8")
    files_dir = folder / "files"
    files_dir.mkdir(exist_ok=True)
    for name, text in (files or {"script.md": "这是可归档的测试口播。"}).items():
        path = files_dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    if receipt:
        (files_dir / "publish-receipt.md").write_text("草稿已保存，未公开发布。\n", encoding="utf-8")
    return folder


class HygieneTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def run_cli(self, checkpoint, *extra):
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(checkpoint), *extra],
            check=False, capture_output=True, text=True,
        )

    def test_pass_clean_checkpoint(self):
        dest = write_checkpoint(self.root / "clean")
        errors, warnings = hygiene.check(dest)
        self.assertEqual(errors, [])
        self.assertTrue(any("publish-receipt" in item for item in warnings))
        result = self.run_cli(dest)
        self.assertEqual(result.returncode, 0)
        self.assertIn("PASS", result.stdout)

    def test_require_receipt_pass_and_fail(self):
        missing = write_checkpoint(self.root / "no-receipt")
        result = self.run_cli(missing, "--require-receipt")
        self.assertEqual(result.returncode, 1)
        self.assertIn("publish-receipt", result.stderr)
        present = write_checkpoint(self.root / "with-receipt", receipt=True)
        result = self.run_cli(present, "--require-receipt")
        self.assertEqual(result.returncode, 0)

    def test_missing_manifest_fails(self):
        dest = self.root / "empty"
        dest.mkdir()
        (dest / "files").mkdir()
        result = self.run_cli(dest)
        self.assertEqual(result.returncode, 1)
        self.assertIn("manifest.json", result.stderr)

    def test_secret_path_and_banned_fail(self):
        secret = write_checkpoint(self.root / "secret", {"note.md": "MINIMAX_API_KEY=abcdEFGHijklMNOP1234"})
        self.assertEqual(self.run_cli(secret).returncode, 1)
        token = write_checkpoint(self.root / "token", {"note.json": '{"TOKEN": "abcdEFGHijklMNOP1234"}'})
        self.assertEqual(self.run_cli(token).returncode, 1)
        voice = write_checkpoint(self.root / "voice", {"note.md": "voice_id=CloneVoice01"})
        self.assertEqual(self.run_cli(voice).returncode, 1)
        local = write_checkpoint(self.root / "local", {"note.md": "源文件在 /workspace/episodes/example/script.md"})
        self.assertEqual(self.run_cli(local).returncode, 1)
        banned_file = self.root / "banned.txt"
        banned_file.write_text("禁用套话示例\n", encoding="utf-8")
        banned = write_checkpoint(self.root / "banned", {"script.md": "这段含有禁用套话示例。"})
        result = self.run_cli(banned, "--banned-words", str(banned_file))
        self.assertEqual(result.returncode, 1)
        self.assertIn("禁用短语", result.stderr)
        self.assertNotIn("禁用套话示例", result.stdout)


if __name__ == "__main__":
    unittest.main()
