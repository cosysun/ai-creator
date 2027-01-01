import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import visual


class LibraryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "study.json"
        self.row = json.loads(visual.read(ROOT / "examples/v022/study.json"))[0]
        self.index = {i: {"pack": "motion"} for i in self.row["refs"]}

    def test_reject_bad_studies(self):
        for rows in ([], [self.row, self.row], [dict(self.row, status="approved")],
                     [dict(self.row, refs=["../"])], [dict(self.row, cue="")]):
            self.path.write_text(json.dumps(rows))
            with self.assertRaises(ValueError):
                visual.cards(self.path, self.index)

    @unittest.skipUnless((visual.API / "catalog.json").is_file(), "optional submodule")
    def test_offline_and_escaped(self):
        self.path.write_text(json.dumps([dict(self.row, source="<script>alert(0)</script>")]))
        self.path.with_name("DESIGN.md").write_text("</pre><script>bad()</script>")
        dest = self.path.with_suffix(".html")
        cmd = [sys.executable, str(ROOT / "scripts/visual.py"), str(self.path),
               "--query", "Exploded view", "--html", str(dest)]
        subprocess.run(cmd, check=True)
        result = visual.read(dest)
        self.assertNotIn("<script>alert", result)
        self.assertNotIn("<script>bad", result)
        self.assertIn("data:image/webp;base64", result)
        self.assertIn('sandbox="allow-scripts"', result)
        self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
        self.assertEqual(result, visual.read(dest))

    @unittest.skipUnless((visual.API / "catalog.json").is_file(), "optional submodule")
    def test_native_export(self):
        output = self.path.with_suffix(".mjs")
        cmd = [sys.executable, str(ROOT / "scripts/motion-study.py")]
        self.assertNotEqual(subprocess.run(cmd+["216", str(output)], capture_output=True).returncode, 0)
        self.assertFalse(output.exists())
        subprocess.run(cmd+["143", str(output)], check=True)
        self.assertIn("// Motion Prompt #143", visual.read(output))
        self.assertIn("MIT License", visual.read(output))
