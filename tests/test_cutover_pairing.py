"""Synthetic capture identity tests for the local cutover CLI."""

import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "skills/huawei-cutover-and-diff/scripts/diff_cutover.py"
PRE_TIME = "2026-12-04T09:00:00+08:00"
POST_TIME = "2026-12-04T01:00:01Z"
FIELDS = ("part", "file", "clean_bytes", "redacted_lines", "sha256", "device_id", "change_id", "phase", "captured_at")


class CutoverPairingTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.pre, self.post = self.root / "pre", self.root / "post"
        self.pre.mkdir()
        self.post.mkdir()
        self.pre_manifest = self.root / "pre.csv"
        self.post_manifest = self.root / "post.csv"

    def capture(self, phase, prompt, *, filename="capture-0001.txt", interface="GE0/0/1", state="up up"):
        path = (self.pre if phase == "pre" else self.post) / filename
        path.write_text(f"<{prompt}> display interface brief\n{interface} {state}\n", encoding="utf-8")
        return path

    def row(self, phase, path, device, *, time=None, change="CH-1"):
        data = path.read_bytes()
        return {"part": 1, "file": path.name, "clean_bytes": len(data), "redacted_lines": 0,
                "sha256": hashlib.sha256(data).hexdigest(), "device_id": device, "change_id": change, "phase": phase,
                "captured_at": time if time is not None else (PRE_TIME if phase == "pre" else POST_TIME)}

    def write_manifest(self, phase, *rows):
        manifest = self.pre_manifest if phase == "pre" else self.post_manifest
        with manifest.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)

    def cli(self, *, manifests=False, json_output=True, paths=None, extra=()):
        before, after = paths or (self.pre, self.post)
        command = [sys.executable, "-B", "-X", "utf8", str(SCRIPT), "--pre", str(before), "--post", str(after),
                   "--require-command", "display interface brief"]
        if manifests:
            command += ["--pre-manifest", str(self.pre_manifest), "--post-manifest", str(self.post_manifest)]
        if json_output:
            command.append("--json")
        command.extend(extra)
        return subprocess.run(command, cwd=self.root, capture_output=True, encoding="utf-8", timeout=15)

    def test_legacy_same_filename_with_different_devices_is_not_compared(self):
        self.capture("pre", "lab-a")
        self.capture("post", "lab-b")
        result = self.cli()
        self.assertEqual(result.returncode, 2, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual((report["pairing_mode"], report["overall_verdict"]), ("legacy", "WARN"))
        device, = report["devices"]
        self.assertEqual(device["evidence_status"], "IDENTITY_MISMATCH")
        self.assertEqual((device["compared_commands"], device["metrics"]), ([], {}))
        self.assertNotIn("lab-a", result.stdout)
        self.assertNotIn("lab-b", result.stdout)

    def test_legacy_output_is_a_preview_and_does_not_recommend_rollback(self):
        before = self.capture("pre", "device-0001", filename="before.log")
        after = self.capture("post", "device-0002", filename="after.log", state="down down")
        result = self.cli(paths=(before, after))
        self.assertEqual(result.returncode, 2, result.stderr)
        report = json.loads(result.stdout)
        device, = report["devices"]
        self.assertEqual((report["overall_verdict"], device["evidence_status"]), ("WARN", "LEGACY_UNVERIFIED"))
        self.assertEqual(device["compared_commands"], ["display interface brief"])
        self.assertEqual(device["counts"]["P0"], 0)
        self.assertTrue(any("Potential P0" in item["detail"] for item in device["diffs"]))

    def test_manifests_pair_by_stable_id_after_filenames_and_prompt_change(self):
        a_before = self.capture("pre", "lab-a", filename="capture-0001.txt")
        b_before = self.capture("pre", "lab-b", filename="capture-0002.txt", interface="GE0/0/2")
        a_after = self.capture("post", "lab-a-new", filename="reviewed.log")
        b_after = self.capture("post", "lab-b", filename="capture-0001.txt", interface="GE0/0/2")
        self.write_manifest("pre", self.row("pre", a_before, "zone-a"), self.row("pre", b_before, "zone-b"))
        self.write_manifest("post", self.row("post", b_after, "zone-b"), self.row("post", a_after, "zone-a"))

        result = self.cli(manifests=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual((report["pairing_mode"], report["change_id"], report["overall_verdict"]), ("manifest", "CH-1", "PASS"))
        self.assertEqual([r["device"] for r in report["devices"]], ["zone-a", "zone-b"])
        self.assertTrue(all(r["evidence_status"] == "MANIFEST_VERIFIED" and not r["diffs"] for r in report["devices"]))
        self.assertEqual(report["devices"][0]["captured_at"], {"pre": PRE_TIME, "post": POST_TIME})
        self.assertIn("MANIFEST_VERIFIED", self.cli(manifests=True, json_output=False).stdout)

    def test_missing_counterpart_uses_stable_id_and_holds(self):
        before = self.capture("pre", "lab-a")
        after = self.capture("post", "lab-b")
        self.write_manifest("pre", self.row("pre", before, "zone-a"))
        self.write_manifest("post", self.row("post", after, "zone-b"))
        result = self.cli(manifests=True)
        self.assertEqual(result.returncode, 2, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["overall_verdict"], "WARN")
        self.assertEqual([row["evidence_status"] for row in report["devices"]], ["UNMATCHED_CAPTURE", "UNMATCHED_CAPTURE"])
        self.assertTrue(all(not row["metrics"] for row in report["devices"]))

    def test_explicit_files_still_allow_verified_regression_advice(self):
        before = self.capture("pre", "lab-a", filename="old.log")
        after = self.capture("post", "lab-a", filename="new.log", state="down down")
        self.write_manifest("pre", self.row("pre", before, "zone-a"))
        self.write_manifest("post", self.row("post", after, "zone-a"))
        result = self.cli(manifests=True, paths=(before, after))
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertEqual(json.loads(result.stdout)["overall_verdict"], "ROLLBACK_RECOMMENDED")

    def test_rejects_missing_coverage_wrong_hash_and_wrong_time(self):
        before = self.capture("pre", "lab-a")
        after = self.capture("post", "lab-a")
        self.write_manifest("pre", self.row("pre", before, "zone-a"))
        good = self.row("post", after, "zone-a")
        for updates, message in (
            ({"file": "../capture-0001.txt"}, "capture basename"),
            ({"sha256": "0" * 64}, "SHA-256"),
            ({"captured_at": "2026-12-04T01:00:01"}, "timestamp with a timezone"),
            ({"captured_at": "2026-12-04T01:05:00+01:00"}, "must be later"),
            ({"captured_at": "2026-12-04T01:00:00.00Z"}, "must be later"),
            ({"phase": "pre"}, "inconsistent phase"),
            ({"change_id": "CH-2"}, "same change ID"),
        ):
            with self.subTest(updates=updates):
                self.write_manifest("post", {**good, **updates})
                result = self.cli(manifests=True)
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn(message, result.stderr)
        self.write_manifest("post", good)
        self.capture("post", "lab-b", filename="extra.txt")
        result = self.cli(manifests=True)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("cover every supplied capture", result.stderr)

    def test_manifest_arguments_and_capture_files_cannot_be_reused(self):
        capture = self.capture("pre", "lab-a")
        self.capture("post", "lab-a")
        missing = self.cli(extra=("--pre-manifest", str(self.pre_manifest)))
        self.assertEqual(missing.returncode, 2)
        self.assertIn("Supply both", missing.stderr)
        reused = self.cli(paths=(capture, capture))
        self.assertEqual(reused.returncode, 1)
        self.assertIn("separate file", reused.stderr)

    def test_pre_and_post_manifests_cannot_be_swapped(self):
        before = self.capture("pre", "lab-a")
        after = self.capture("post", "lab-a")
        self.write_manifest("pre", self.row("pre", before, "zone-a"))
        self.write_manifest("post", self.row("post", after, "zone-a"))
        result = self.cli(extra=("--pre-manifest", str(self.post_manifest), "--post-manifest", str(self.pre_manifest)))
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("inconsistent phase", result.stderr)

    def test_hardlinked_captures_cannot_be_used_as_both_phases(self):
        before = self.capture("pre", "lab-a")
        after = self.post / "capture-0001.txt"
        try:
            os.link(before, after)
        except OSError:
            self.skipTest("test directory does not support hard links")
        self.write_manifest("pre", self.row("pre", before, "zone-a"))
        self.write_manifest("post", self.row("post", after, "zone-a"))
        result = self.cli(manifests=True)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("separate file", result.stderr)


if __name__ == "__main__":
    unittest.main()
