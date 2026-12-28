import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import archive
import creator


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.engine = base / "engine"
        self.content = base / "content"
        for p in (self.engine, self.content):
            p.mkdir()
            archive.git(p, "init", "-q")
            archive.git(p, "config", "user.email", "test@example.invalid")
            archive.git(p, "config", "user.name", "Archive Test")
            (p / "README.md").write_text("test")
            archive.git(p, "add", "README.md")
            archive.git(p, "commit", "-qm", "init")
        archive.git(self.content, "remote", "add", "origin", "https://github.com/example/private-content.git")
        (self.engine / "VERSION").write_text("0.15.0-preview")
        (self.engine / ".gitignore").write_text("episodes/\n.creator.local.json\n")
        archive.git(self.engine, "add", "VERSION", ".gitignore")
        archive.git(self.engine, "commit", "-qm", "version")
        shutil.copytree(ROOT / "templates", self.engine / "templates")
        self.episode = creator.new(self.engine, "example", "归档测试")
        self.verify = patch.object(archive, "verify_private")
        self.mock_private = self.verify.start()
        self.addCleanup(self.verify.stop)
        archive.link(self.engine, self.content, "example/private-content")

    def test_checkpoint_and_no_overwrite(self):
        (self.episode / "script.md").write_text("这是测试口播")
        folder = self.episode / "exports" / "v1"
        folder.mkdir()
        (folder / "approved.mp4").write_bytes(b"fake video")
        (self.episode / "recordings" / "sample.wav").write_bytes(b"fake voice")
        result = archive.checkpoint(self.engine, "example", "script-v001")
        dest = self.content / result["checkpoint"]
        manifest = json.loads((dest / "manifest.json").read_text())
        self.assertEqual(manifest["engine_commit"], archive.git(self.engine, "rev-parse", "HEAD"))
        self.assertEqual(manifest["approval_status"]["script.md"], "missing")
        self.assertEqual((dest / "files" / "script.md").read_text(), "这是测试口播")
        self.assertEqual(manifest["media"][0]["upload_status"], "not_uploaded")
        self.assertFalse((dest / "files" / "recordings" / "sample.wav").exists())
        self.assertFalse((dest / "files" / "exports" / "v1" / "approved.mp4").exists())
        self.assertFalse(result["pushed"])
        self.assertEqual(archive.git(self.content, "status", "--porcelain"), "")
        with self.assertRaises(ValueError):
            archive.checkpoint(self.engine, "example", "script-v001")

    def test_dirty_and_secret_and_symlink(self):
        (self.content / "uncommitted").write_text("unrelated")
        with self.assertRaises(ValueError):
            archive.checkpoint(self.engine, "example", "v1")
        (self.content / "uncommitted").unlink()
        (self.episode / "script.md").write_text("sk-api-" + "X" * 30)
        with self.assertRaises(ValueError):
            archive.checkpoint(self.engine, "example", "v1")
        (self.episode / "script.md").write_text("clean")
        (self.episode / "link.md").symlink_to(self.content / "README.md")
        with self.assertRaises(ValueError):
            archive.checkpoint(self.engine, "example", "v1")

    def test_privacy_denial_and_push_remote_mismatch(self):
        self.mock_private.side_effect = ValueError("not private")
        with self.assertRaises(ValueError):
            archive.checkpoint(self.engine, "example", "v1")
        self.mock_private.side_effect = None
        archive.git(self.content, "remote", "set-url", "--push", "origin", "https://github.com/example/other.git")
        with self.assertRaises(ValueError):
            archive.checkpoint(self.engine, "example", "v1")

    def test_real_private_check_rejects_public(self):
        self.verify.stop()
        with patch.object(archive, "run", return_value='{"nameWithOwner":"example/private-content","visibility":"PUBLIC"}'):
            with self.assertRaises(ValueError):
                archive.verify_private(self.content, "example/private-content")

if __name__ == "__main__":
    unittest.main()
