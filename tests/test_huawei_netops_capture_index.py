import csv
import hashlib
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "skills/huawei-netops-collector/scripts/collect_and_pack.py"
LEGACY = ["part", "file", "clean_bytes", "redacted_lines", "sha256"]
METADATA = ["device_id", "change_id", "phase", "captured_at"]


class CaptureIndexTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / "staging"
        self.source.mkdir()
        self.index = self.root / "local-index.csv"
        self.target = self.root / "review.zip"
        self.manifest = self.root / "review_manifest.csv"
        self.rows = [
            ["private-b.log", "dev-B", "change_34", "pre", "2026-03-01T02:03:05.125Z"],
            ["private-a.txt", "dev-A", "change_34", "pre", "2026-03-01T10:03:05+08:00"],
        ]
        for name, *_ in self.rows:
            (self.source / name).write_bytes(b"active\r\npassword synthetic-test-line\r\n")

    def write_index(self, rows, header=None):
        with self.index.open("w", newline="", encoding="utf-8-sig") as output:
            writer = csv.writer(output)
            writer.writerow(["file", *METADATA] if header is None else header)
            writer.writerows(rows)

    def pack(self, indexed=True):
        command = [sys.executable, "-B", str(SCRIPT), "pack-o3", "--input-dir", str(self.source),
                   "--output", str(self.target)]
        if indexed:
            command.extend(["--capture-index", str(self.index)])
        return subprocess.run(command, capture_output=True, text=True, timeout=10)

    def test_index_enriches_only_sidecar_and_hashes_clean_capture(self):
        self.write_index(self.rows)
        result = self.pack()
        self.assertEqual(result.returncode, 0, result.stderr)
        with self.manifest.open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            self.assertEqual(reader.fieldnames, LEGACY + METADATA)
            entries = list(reader)
        self.assertEqual([row["device_id"] for row in entries], ["dev-A", "dev-B"])
        with zipfile.ZipFile(self.target) as archive:
            self.assertEqual(archive.namelist(), ["capture-0001.txt", "capture-0002.txt"])
            for entry, (_, device, change, phase, timestamp) in zip(entries, reversed(self.rows)):
                with self.subTest(device=device):
                    clean = archive.read(entry["file"])
                    self.assertEqual(clean, b"active\n")
                    self.assertEqual([entry[key] for key in METADATA], [device, change, phase, timestamp])
                    self.assertEqual(entry["sha256"], hashlib.sha256(clean).hexdigest())
                    self.assertEqual((entry["part"], entry["clean_bytes"], entry["redacted_lines"]), ("1", "7", "1"))
        published = self.manifest.read_text(encoding="utf-8") + result.stdout + result.stderr
        for forbidden in ("private-", "synthetic-test-line", str(self.source)):
            self.assertNotIn(forbidden, published)

    def test_omitting_index_preserves_original_manifest_even_if_bad_index_exists(self):
        self.write_index([["invalid"]])
        result = self.pack(indexed=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        with self.manifest.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.reader(stream))
        self.assertEqual(rows[0], LEGACY)
        self.assertEqual([len(row) for row in rows[1:]], [5, 5])

    def test_post_batch_preserves_ids_and_part_numbers_across_500_file_boundary(self):
        rows = [list(row) for row in self.rows]
        for n in range(499):
            name = f"extra-{n:03}.log"
            (self.source / name).write_bytes(b"ok\n")
            rows.append([name, f"ext-{n:03}", "change_34", "pre", "2026-03-01T00:00:00-02:30"])
        for row in rows:
            row[3] = "post"
        self.write_index(rows)
        result = self.pack()
        self.assertEqual(result.returncode, 0, result.stderr)
        with self.manifest.open(encoding="utf-8", newline="") as stream:
            entries = list(csv.DictReader(stream))
        self.assertEqual(len(entries), 501)
        self.assertTrue(all(row["phase"] == "post" for row in entries))
        self.assertEqual(entries[-2]["part"], "1")
        self.assertEqual((entries[-1]["part"], entries[-1]["device_id"]), ("2", "dev-B"))
        self.assertFalse(self.target.exists())
        with zipfile.ZipFile(self.root / "review_part2.zip") as second:
            self.assertEqual(second.namelist(), [entries[-1]["file"]])
            self.assertEqual(entries[-1]["file"], "capture-0501.txt")

    def test_incomplete_duplicate_or_invalid_metadata_leaves_no_outputs(self):
        a, b = self.rows
        cases = {
            "missing": [a], "duplicate file": [a, a], "unknown": [a, ["elsewhere.txt", *b[1:]]],
            "duplicate device": [a, [b[0], a[1], *b[2:]]], "invalid device": [a, [b[0], "bad device", *b[2:]]],
            "oversize change": [[*a[:2], "x" * 65, *a[3:]], b], "mixed change": [a, [*b[:2], "change99", *b[3:]]],
            "mixed phase": [a, [*b[:3], "post", b[4]]], "unknown phase": [a, [*b[:3], "before", b[4]]],
            "extra value": [a, [*b, "extra"]], "missing value": [a, b[:4]],
        }
        for bad in ("2026-03-01T00:00:00", "2026-02-30T00:00:00Z", "2026-03-01T00:00:00+00:60"):
            cases[bad] = [a, [*b[:4], bad]]
        for name, rows in cases.items():
            with self.subTest(case=name):
                self.write_index(rows)
                result = self.pack()
                self.assertEqual(result.returncode, 1)
                self.assertIn("Capture index", result.stderr)
                self.assertNotIn("private-", result.stderr)
                self.assertFalse(self.target.exists())
                self.assertFalse(self.manifest.exists())

    def test_invalid_header_and_existing_manifest_are_preserved(self):
        self.write_index(self.rows, header=["file", "device_id", "change_id", "phase", "phase"])
        self.assertEqual(self.pack().returncode, 1)
        self.assertFalse(self.target.exists())
        self.write_index(self.rows)
        self.manifest.write_bytes(b"existing")
        self.assertEqual(self.pack().returncode, 1)
        self.assertFalse(self.target.exists())
        self.assertEqual(self.manifest.read_bytes(), b"existing")

    def test_failed_second_capture_rolls_back_archive(self):
        self.write_index(self.rows)
        (self.source / self.rows[0][0]).write_bytes(b"")
        self.assertEqual(self.pack().returncode, 1)
        self.assertFalse(self.target.exists())
        self.assertFalse(self.manifest.exists())


if __name__ == "__main__":
    unittest.main()
