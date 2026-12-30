"""Run Huawei workflow helpers on disposable inputs."""

import csv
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
