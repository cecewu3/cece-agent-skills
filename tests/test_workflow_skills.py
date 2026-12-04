"""Run local workflow helpers on disposable documents and catalog records."""

import csv
from datetime import datetime, timedelta, timezone
from importlib.util import find_spec
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile


SKILLS = Path(__file__).resolve().parents[1] / "skills"


def run_script(script, directory, *args, stdin=None):
    return subprocess.run([sys.executable, "-B", "-X", "utf8", str(SKILLS / script), *map(str, args)],
                          cwd=directory, input=stdin, capture_output=True, encoding="utf-8", timeout=60)


class WorkflowSkills(unittest.TestCase):
    def test_boq_checks_poe_supply_in_the_ap_site(self):
        with TemporaryDirectory() as temp:
            quote = Path(temp) / "sites.csv"
            quote.write_text("Model,Description,Qty,Site\n"
                             "AP1000,无线AP,2,A\n"
                             "AP1000,无线AP,2,B\n"
                             "Lab-Switch,PoE 交换机,1,B\n"
                             "Lab-Switch,Non-PoE 交换机,1,A\n", encoding="utf-8")
            result = run_script("huawei-boq-review/scripts/review_boq.py", temp, quote, "--json")
            self.assertEqual(result.returncode, 0, result.stderr)
            findings = json.loads(result.stdout)["findings"]
            poe = [finding["evidence"] for finding in findings if finding["dimension"] == "PoE Power"]
            self.assertEqual(len(poe), 1)
            self.assertIn("Site=A, AP qty=2", poe[0])

    def test_boq_compares_wlan_design_report_with_site_model_quantities(self):
        with TemporaryDirectory() as temp:
            wlan = SKILLS / "huawei-wlan-planner"
            handoff = Path(temp) / "handoff.json"
            result = run_script("huawei-wlan-planner/scripts/ap_handoff.py", temp,
                                wlan / "assets/ap-handoff-example.csv", "--budgets", wlan / "assets/poe-budget-example.csv",
                                "--output", handoff)
            self.assertEqual(result.returncode, 0, result.stderr)
            quote = Path(temp) / "sites.csv"
            content = ("BOM,Model,Description,Qty,Site\n"
                       "DEMO0001,教学示例AP,无线AP,7,教学园区\n"
                       "DEMO0002,教学示例AP,无线AP,2,其他园区\n")
            for quote_text, expected_status, quantity in (
                (content, "DIFFERENCE", 7),
                (content + "DEMO0003,,无线AP,1,教学园区\n", "PENDING", None),
            ):
                with self.subTest(status=expected_status):
                    quote.write_text(quote_text, encoding="utf-8")
                    result = run_script("huawei-boq-review/scripts/review_boq.py", temp, quote,
                                        "--ap-handoff", handoff, "--json")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    comparison = json.loads(result.stdout)["ap_design_comparison"]["comparisons"]
                    self.assertEqual(comparison, [{"site": "教学园区", "model": "教学示例AP", "design_count": 6,
                                                   "boq_quantity": quantity, "status": expected_status}])

    def test_huawei_cutover_requires_matching_devices_and_readable_evidence(self):
        script = "huawei-cutover-and-diff/scripts/diff_cutover.py"
        with TemporaryDirectory() as temp:
            before, after = (Path(temp) / name for name in ("before", "after"))
            before.mkdir()
            after.mkdir()
            for capture in (before, after):
                (capture / "edge-a.log").write_text("", encoding="utf-8")

            result = run_script(script, temp, "--pre", before, "--post", after, "--json")
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertEqual(json.loads(result.stdout)["overall_verdict"], "WARN")

            (before / "edge-b.log").write_text("", encoding="utf-8")
            result = run_script(script, temp, "--pre", before, "--post", after, "--json")
            self.assertEqual(result.returncode, 1, result.stdout)

    def test_huawei_cutover_pairs_packaged_captures_by_stable_device_id(self):
        pack = "huawei-netops-collector/scripts/collect_and_pack.py"
        compare = "huawei-cutover-and-diff/scripts/diff_cutover.py"
        with TemporaryDirectory() as temp:
            root = Path(temp)
            inputs = {}
            for phase, devices, hour in [("pre", (1, 2), "09"), ("post", (2, 1), "10")]:
                source = root / f"source-{phase}"
                source.mkdir()
                archive = root / f"{phase}.zip"
                index = root / f"{phase}-index.csv"
                with index.open("w", encoding="utf-8", newline="") as output:
                    rows = csv.writer(output)
                    rows.writerow(["file", "device_id", "change_id", "phase", "captured_at"])
                    for n, device in enumerate(devices, start=1):
                        name = f"device-{n:04d}.txt"
                        (source / name).write_text(f"<device-{n:04d}>display interface brief\nGE1/0/{device} up up\n",
                                                   encoding="utf-8")
                        rows.writerow([name, f"SW-{device}", "CHG-001", phase, f"2026-02-03T{hour}:00:00+08:00"])
                result = run_script(pack, temp, "pack-o3", "--input-dir", source, "--output", archive,
                                    "--capture-index", index)
                self.assertEqual(result.returncode, 0, result.stderr)
                inputs[phase] = root / phase
                with ZipFile(archive) as packed:
                    packed.extractall(inputs[phase])

            args = ("--pre", inputs["pre"], "--post", inputs["post"], "--json",
                    "--require-command", "display interface brief")
            legacy = run_script(compare, temp, *args)
            self.assertEqual(legacy.returncode, 2, legacy.stderr)
            self.assertEqual(json.loads(legacy.stdout)["overall_verdict"], "WARN")

            paired = run_script(compare, temp, *args, "--pre-manifest", root / "pre_manifest.csv",
                                "--post-manifest", root / "post_manifest.csv")
            self.assertEqual(paired.returncode, 0, paired.stderr)
            report = json.loads(paired.stdout)
            self.assertEqual((report["pairing_mode"], report["change_id"], report["overall_verdict"]),
                             ("manifest", "CHG-001", "PASS"))
            self.assertEqual([(row["device"], row["evidence_status"]) for row in report["devices"]],
                             [("SW-1", "MANIFEST_VERIFIED"), ("SW-2", "MANIFEST_VERIFIED")])

    def test_huawei_upgrade_requires_evidence_before_offline_go(self):
        script = "huawei-device-upgrade/scripts/check_upgrade_readiness.py"
        with TemporaryDirectory() as temp:
            capture = Path(temp) / "edge-a.log"
            capture.write_text("", encoding="utf-8")
            result = run_script(script, temp, capture, "--image-size-mb", 200,
                                "--topology", "standalone", "--json")
            self.assertEqual(result.returncode, 3, result.stderr)
            verdict = json.loads(result.stdout)
            self.assertEqual(verdict["overall_verdict"], "HOLD")
            self.assertTrue(verdict["advisory_only"])

    def test_academy_catalog_preserves_verified_links_and_rejects_stale_records(self):
        now = datetime.now(timezone.utc)
        course = {
            "title": "Project rules for Claude Code",
            "url": "https://academy.claude.com/courses/project-rules?language=en#lesson-2",
            "kind": "course", "summary": "Using project rules in Claude Code.",
            "visibility": "gated", "products": ["Claude Code"], "tags": ["development"], "level": "beginner",
        }
        unrelated = dict(course, title="Unverified mirror", url="https://example.org/courses/project-rules")
        catalog = {"schemaVersion": 1, "generatedAt": now.isoformat(),
                   "staleAfter": (now + timedelta(days=2)).isoformat(), "items": [unrelated, course]}
        checker = "academy-guide/scripts/check_catalog.py"
        with TemporaryDirectory() as temp:
            live = run_script(checker, temp, stdin=json.dumps(catalog))
            self.assertEqual(live.returncode, 0, live.stderr)
            checked = json.loads(live.stdout)
            self.assertTrue(checked["usable"])
            self.assertEqual([(r["url"], r["title"], r["visibility"]) for r in checked["items"]],
                             [(course["url"], course["title"], "gated")])
            # A recent generation time must not overrule an explicit expired or malformed expiry.
            for expiry in ((now - timedelta(seconds=60)).isoformat(), "not a timestamp"):
                with self.subTest(stale_after=expiry):
                    result = run_script(checker, temp, stdin=json.dumps(dict(catalog, staleAfter=expiry)))
                    self.assertEqual(result.returncode, 0, result.stderr)
                    unavailable = json.loads(result.stdout)
                    self.assertFalse(unavailable["usable"])
                    self.assertEqual(unavailable["items"], [])
            for age, expected in [(29, True), (31, False)]:
                with self.subTest(generated_days_ago=age):
                    generated = {"items": [course], "generatedAt": (now - timedelta(days=age)).isoformat()}
                    result = run_script(checker, temp, stdin=json.dumps(generated))
                    self.assertEqual(result.returncode, 0, result.stderr)
                    checked = json.loads(result.stdout)
                    self.assertEqual(checked["usable"], expected)
                    self.assertEqual([item["url"] for item in checked["items"]], [course["url"]] if expected else [])
            self.assertEqual(list(Path(temp).iterdir()), [])

    @unittest.skipUnless(all(find_spec(p) for p in ("pypdf", "pdfplumber", "reportlab")),
                         "PDF integration uses pypdf, pdfplumber and ReportLab")
    def test_table_page_can_be_extracted_and_reassembled_without_overwriting(self):
        import pdfplumber
        from reportlab.lib import colors
        from reportlab.pdfgen.canvas import Canvas
        from reportlab.platypus import Table, TableStyle

        with TemporaryDirectory() as temp:
            folder = Path(temp) / "现场 验证"
            folder.mkdir()
            original, page, merged = (folder / name for name in ("规划.pdf", "规格页.pdf", "交接.pdf"))
            canvas = Canvas(str(original))
            canvas.drawString(48, 730, "WLAN survey summary")
            canvas.showPage()
            canvas.drawString(48, 730, "Radio specifications")
            rows = [["Model", "Bandwidth", "Max power"], ["AP-X1", "80 MHz", "18.5 W"]]
            table = Table(rows, colWidths=[110, 110, 110], rowHeights=[26, 26])
            table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 1, colors.black)]))
            table.wrapOn(canvas, 400, 100)
            table.drawOn(canvas, 48, 600)
            canvas.save()
            original_bytes = original.read_bytes()

            read = run_script("pdf/scripts/read_pdf.py", folder, original, "--first", 2, "--last", 2, "--tables")
            self.assertEqual(read.returncode, 0, read.stderr)
            payload = json.loads(read.stdout)
            self.assertEqual(payload["page_count"], 2)
            self.assertEqual([p["number"] for p in payload["pages"]], [2])
            self.assertIn("Radio specifications", payload["pages"][0]["text"])
            self.assertEqual(payload["pages"][0]["tables"], [rows])

            compose = "pdf/scripts/compose_pages.py"
            split = run_script(compose, folder, page, original, "--range", 2, 2)
            self.assertEqual(split.returncode, 0, split.stderr)
            joined = run_script(compose, folder, merged, page, original)
            self.assertEqual(joined.returncode, 0, joined.stderr)
            with pdfplumber.open(merged) as document:
                self.assertEqual([p.extract_text().splitlines()[0] for p in document.pages],
                                 ["Radio specifications", "WLAN survey summary", "Radio specifications"])
                self.assertEqual(document.pages[0].extract_table(), rows)
            saved = merged.read_bytes()
            self.assertNotEqual(run_script(compose, folder, merged, original).returncode, 0)
            self.assertEqual(merged.read_bytes(), saved)
            invalid = folder / "out-of-range.pdf"
            self.assertNotEqual(run_script(compose, folder, invalid, original, "--range", 2, 3).returncode, 0)
            self.assertFalse(invalid.exists())
            self.assertEqual(original.read_bytes(), original_bytes)

    @unittest.skipUnless(find_spec("yaml"), "skill metadata validation requires PyYAML")
    def test_created_skill_can_be_validated_without_changing_its_source(self):
        template = (SKILLS / "skill-creator/assets/handover-table.example.md").read_bytes()
        validator = "skill-creator/scripts/quick_validate.py"
        with TemporaryDirectory() as temp:
            draft = Path(temp) / "交接 演练" / "handover-table"
            draft.mkdir(parents=True)
            entry = draft / "SKILL.md"
            entry.write_bytes(template)
            valid = run_script(validator, temp, draft)
            self.assertEqual(valid.returncode, 0, valid.stdout + valid.stderr)
            self.assertEqual(entry.read_bytes(), template)
            wrong_name = draft.rename(draft.with_name("different-skill"))
            invalid = run_script(validator, temp, wrong_name)
            self.assertNotEqual(invalid.returncode, 0)
            self.assertEqual((wrong_name / "SKILL.md").read_bytes(), template)
