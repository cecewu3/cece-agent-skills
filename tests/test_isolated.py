"""Safety contracts for the two runtime-only upstream skills. No network or Docker required."""

import argparse
from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import run_isolated as runner
from isolated import worker


class IsolationTests(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name).resolve()
        self.doc = self.root / "example.docx"
        self.doc.write_bytes(b"private dummy input")
        self.out = self.root / "report.pdf"

    def cli(self, *args):
        with patch.object(sys, "argv", ["isolated", *map(str, args)]), \
                redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            return runner.main()

    def test_same_pins_stay_blocked_outside_runtime(self):
        pins = runner.read_manifest()
        policy = json.loads((ROOT / "scripts/upstream-reviews.json").read_text(encoding="utf-8"))
        isolated = policy["isolated_only"]
        self.assertEqual(policy["scanner"], runner.gate.CISCO_VERSION)
        self.assertEqual(set(isolated["skills"]), set(runner.OPERATIONS))
        for name, item in isolated["skills"].items():
            self.assertEqual(pins["blocked"][name], isolated["base"])
            self.assertNotIn(name, [record["name"] for record in policy["reviews"]])
            self.assertTrue(item["findings"])
            for digest in ("sha256", "windows_sha256"):
                self.assertRegex(item[digest], "^[a-f0-9]{64}$")
            with self.assertRaises(runner.gate.ReviewError):
                runner.gate.review(argparse.Namespace(skill=self.root / name, install=True))

    def test_no_arbitrary_operations_or_passthrough(self):
        with patch.object(runner, "local_docker") as docker:
            for args in [("skill-creator", "serve", self.root, "report.html"),
                         ("skill-creator", "pdf", self.root, self.out),
                         ("skill-creator", "static", self.root, "report.html", "--port", "5000"),
                         ("docx", "pdf", self.doc, "report.cmd")]:
                with self.assertRaises(SystemExit):
                    self.cli(*args)
            docker.assert_not_called()
        with self.assertRaises(ValueError):
            worker.operation("skill-creator/serve")

    def test_no_host_fallback_and_no_overwrite(self):
        with patch.object(runner, "local_docker", side_effect=FileNotFoundError) as docker, \
                patch.object(runner, "approved_files") as prepare, patch.object(runner, "execute") as run:
            self.assertEqual(self.cli("docx", "pdf", self.doc, self.out), 1)
            self.assertFalse(self.out.exists())
            self.out.write_bytes(b"existing")
            self.assertEqual(self.cli("docx", "pdf", self.doc, self.out), 1)
            self.assertEqual(self.out.read_bytes(), b"existing")
            self.assertEqual(docker.call_count, 1)
            prepare.assert_not_called()
            run.assert_not_called()

    def test_remote_docker_rejected(self):
        with patch.dict(os.environ, {"DOCKER_HOST": "tcp://example.invalid"}), \
                patch.object(runner.shutil, "which", return_value=sys.executable), \
                patch.object(runner.subprocess, "run") as run:
            with self.assertRaises(runner.gate.ReviewError):
                runner.local_docker()
            run.assert_not_called()

    def test_runtime_flags_no_mounts_or_paths(self):
        image = "sha256:" + "0" * 64
        with patch.object(runner.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, b"file")) as run:
            result = runner.execute(["docker"], image, "docx/pdf", {"SKILL.md": b"official"},
                                    runner.inputs("docx", "pdf", self.doc))
        self.assertEqual(result, b"file")
        argv = run.call_args.args[0]
        for arg in ("--network=none", "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges",
                    "--user=65534:65534", "--pull=never", "--rm", "--log-driver=none"):
            self.assertIn(arg, argv)
        self.assertTrue(any(a.startswith("--tmpfs=/tmp:rw,noexec,nosuid,nodev") for a in argv))
        self.assertFalse(any(a.startswith(("-v", "--volume", "--mount", "--pid", "--privileged"))
                             for a in argv if not a.startswith("--pids-limit")))
        self.assertNotIn(str(self.root), " ".join(argv))
        self.assertTrue(run.call_args.kwargs["check"])
        with zipfile.ZipFile(io.BytesIO(run.call_args.kwargs["input"])) as archive:
            self.assertEqual(archive.read("official/SKILL.md"), b"official")
            self.assertEqual(archive.read("input/source.docx"), self.doc.read_bytes())

    def test_static_report_only_with_inert_text(self):
        outputs = self.root / "case" / "outputs"
        outputs.mkdir(parents=True)
        (outputs / "answer.md").write_text("answer")
        (outputs / ".env").write_text("ignored")
        (self.root / "notes.md").write_text("ignored")
        self.assertEqual(runner.inputs("skill-creator", "static", self.root), {"case/outputs/answer.md": b"answer"})
        data = {"runs": [{"prompt": "<b>test</b>", "id": "case", "outputs": [], "grading": None}]}
        with patch.object(worker, "run") as call, patch.object(
                Path, "read_text", return_value="const EMBEDDED_DATA = " + json.dumps(data) + ";"):
            output = worker.static_report()
        call.assert_called_once_with("eval-viewer/generate_review.py", "input", "--static", "review.html")
        self.assertIn(b"&lt;b&gt;test", output)
        self.assertIn(b"default-src 'none'", output)
        self.assertNotIn(b"<script", output)

    def test_original_scan_must_match_exact_snapshot_and_alerts(self):
        item = json.loads((ROOT / "scripts/upstream-reviews.json").read_text(encoding="utf-8"))["isolated_only"]["skills"]["docx"]
        digest = item["windows_sha256" if os.name == "nt" else "sha256"]
        high = [dict(severity=f["severity"], rule_id=f["rule"], file_path=f["file"], line_number=line)
                for f in item["findings"] for line in f["lines"]]
        report = {"status": "BLOCKED", "sha256": digest, "supply_chain": {"count": 0},
                  "sentry": {"coverage": {"complete": True}}, "cisco": {"findings": high}}
        with patch.object(runner, "pinned_repo"), patch.object(runner, "materialize"), \
                patch.object(runner.gate, "snapshot_hash", return_value=digest) as snapshot, \
                patch.object(runner.gate, "review", return_value=(report, 1)), redirect_stderr(io.StringIO()):
            runner.approved_files("docx")
            for key, changed in [("sha256", "0" * 64), ("cisco", {"findings": high + high[:1]}),
                                 ("supply_chain", {"count": 1}), ("sentry", {"coverage": {"complete": False}})]:
                with patch.dict(report, {key: changed}), self.assertRaises(runner.gate.ReviewError):
                    runner.approved_files("docx")
            snapshot.return_value = "wrong"
            with self.assertRaises(runner.gate.ReviewError):
                runner.approved_files("docx")
