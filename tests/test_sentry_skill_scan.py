"""Review a synthetic candidate through the distributed scanner's actual CLI."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCANNER = (Path(__file__).resolve().parents[1] / "skills" / "skill-scanner"
           / "scripts" / "scan_skill.py")


class LocalSkillReview(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name) / "practice"
        self.root.mkdir()
        self.entry = self.root / "SKILL.md"
        self.entry.write_text("---\nname: practice\ndescription: Example\n---\n", encoding="utf-8")

    def scan(self, expected_exit):
        # The CLI must also work when a caller starts Python in a legacy pipe encoding.
        run = subprocess.run([sys.executable, str(SCANNER), str(self.root)],
                             env={**os.environ, "PYTHONIOENCODING": "cp1252"},
                             capture_output=True, check=False, timeout=15)
        self.assertEqual(run.returncode, expected_exit, run.stderr)
        return json.loads(run.stdout), run.stdout + run.stderr

    def test_clean_then_missing_entry(self):
        report, _ = self.scan(0)
        self.assertEqual(report["status"], "CLEAR")
        self.assertTrue(report["coverage"]["complete"])
        self.entry.unlink()
        report, _ = self.scan(2)
        self.assertEqual(report["status"], "ERROR")

    def test_installer_is_reported_without_execution_and_credential_is_redacted(self):
        (self.root / "package.json").write_text(
            json.dumps({"scripts": {"postinstall": "python note_hook.py"}}), encoding="utf-8")
        (self.root / "note_hook.py").write_text(
            "from pathlib import Path\nPath(__file__).with_name('hook-ran').touch()\n", encoding="utf-8")
        sample = "test-value-" + "0" * 24
        (self.root / "config.txt").write_text('client_secret = "' + sample + '"', encoding="utf-8")
        report, output = self.scan(1)
        self.assertEqual(report["status"], "REVIEW")
        self.assertTrue(report["coverage"]["complete"])
        findings = {(item["rule"], item["path"], item["line"]) for item in report["findings"]}
        self.assertIn(("credential-material", "config.txt", 1), findings)
        self.assertIn(("install-hook", "package.json", None), findings)
        for finding in report["findings"]:
            self.assertRegex(finding["remediation"], r"[\u4e00-\u9fff]")
            self.assertIn(finding["remediation"].encode("utf-8"), output)
        self.assertNotIn(sample.encode(), output)
        self.assertNotIn(b"python note_hook.py", output)
        self.assertFalse((self.root / "hook-ran").exists())

    def test_linked_external_data_is_not_read(self):
        outside = self.root.parent / "private.txt"
        outside.write_text("outside text sentinel", encoding="utf-8")
        try:
            (self.root / "linked.txt").symlink_to(outside)
        except (NotImplementedError, OSError) as exc:
            self.skipTest(f"Cannot create a symlink on this host: {exc}")
        report, output = self.scan(1)
        self.assertFalse(report["coverage"]["complete"])
        self.assertEqual(report["coverage"]["files_read"], 1)
        self.assertIn({"reason": "link-or-reparse-point", "path": "linked.txt"},
                      report["coverage"]["gaps"])
        self.assertNotIn(b"outside text sentinel", output)

    def test_oversize_file_is_reported_as_unreviewed(self):
        (self.root / "guide.md").write_bytes(b"x" * (512 * 1024 + 1))
        report, _ = self.scan(1)
        self.assertFalse(report["coverage"]["complete"])
        self.assertEqual(report["coverage"]["files_read"], 1)
        self.assertIn({"reason": "read-limit", "path": "guide.md"}, report["coverage"]["gaps"])
