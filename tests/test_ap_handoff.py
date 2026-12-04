import csv
from decimal import Decimal
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills" / "huawei-wlan-planner"
AP_FIELDS = ("site", "building", "floor", "ap_id", "location", "model", "switch", "poe_reserved_w", "source")
BUDGET_FIELDS = ("site", "building", "switch", "available_poe_ports", "allocatable_poe_w", "source")


def ap(ap_id="AP-01", **changes):
    row = dict(site="园区甲", building="办公楼", floor="1F", ap_id=ap_id, location="会议室",
               model="AP-A", switch="SW-01", poe_reserved_w="20", source="点位表 v2 第 1 页")
    row.update(changes)
    return row


def budget(**changes):
    row = dict(site="园区甲", building="办公楼", switch="SW-01", available_poe_ports="4",
               allocatable_poe_w="80", source="接入预算 v2")
    row.update(changes)
    return row


class ApHandoffCliTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(prefix="WLAN 交接 ")
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)

    def write_csv(self, name, fields, rows):
        path = self.work / name
        with path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fields)
            writer.writeheader()
            writer.writerows(rows)
        return path

    def run_cli(self, status, ap_path, budget_path=None):
        args = [sys.executable, "-B", str(SKILL / "scripts" / "ap_handoff.py"), str(ap_path)]
        if budget_path is not None:
            args.extend(["--budgets", str(budget_path)])
        result = subprocess.run(args, cwd=self.work, capture_output=True, encoding="utf-8",
                                env=dict(os.environ, PYTHONIOENCODING="utf-8"), timeout=30)
        expected_code = {"READY": 0, "PENDING": 1, "INSUFFICIENT": 1, "INVALID": 2}[status]
        self.assertEqual(result.returncode, expected_code, (result.stdout, result.stderr))
        report = json.loads(result.stdout)
        self.assertEqual(report["schema_version"], 1)
        self.assertEqual(report["status"], status, report)
        return report

    def report_for(self, status, aps, budgets=None):
        ap_path = self.write_csv("无线点位.csv", AP_FIELDS, aps)
        budget_path = None
        if budgets is not None:
            budget_path = self.write_csv("交换机预算.csv", BUDGET_FIELDS, budgets)
        return self.run_cli(status, ap_path, budget_path)

    def test_published_two_floor_example(self):
        assets = SKILL / "assets"
        report = self.run_cli("READY", assets / "ap-handoff-example.csv", assets / "poe-budget-example.csv")
        self.assertEqual(len(report["floors"]), 2)
        self.assertEqual(len({row["floor"] for row in report["floors"]}), 2)
        for row in report["floors"]:
            self.assertEqual(row["ap_count"], 3)
            self.assertEqual(Decimal(str(row["known_reserved_w"])), 60)
        self.assertEqual(len(report["switches"]), 2)
        for row in report["switches"]:
            self.assertEqual(row["status"], "READY")
            self.assertEqual(row["required_ports"], 3)
            self.assertEqual(Decimal(str(row["allocatable_poe_w"])), 80)
            self.assertEqual(Decimal(str(row["power_margin_w"])), 20)
        self.assertEqual(sum(row["design_count"] for row in report["boq_design_counts"]), 6)

    def test_shared_switch_has_one_budget_across_floors(self):
        report = self.report_for("READY", [ap(), ap("AP-02", floor="2F")],
                                 [budget(available_poe_ports="2", allocatable_poe_w="40")])
        self.assertEqual({(row["site"], row["building"], row["floor"], row["ap_count"])
                          for row in report["floors"]},
                         {("园区甲", "办公楼", "1F", 1), ("园区甲", "办公楼", "2F", 1)})
        switch, = report["switches"]
        self.assertEqual((switch["site"], switch["building"], switch["switch"]), ("园区甲", "办公楼", "SW-01"))
        self.assertEqual((switch["available_poe_ports"], switch["required_ports"], switch["port_margin"]), (2, 2, 0))
        self.assertEqual(Decimal(str(switch["known_reserved_w"])), 40)
        self.assertEqual(Decimal(str(switch["power_margin_w"])), 0)

    def test_identical_rows_count_as_one_physical_ap(self):
        report = self.report_for("READY", [ap(), ap()], [budget()])
        floor, = report["floors"]
        switch, = report["switches"]
        self.assertEqual(floor["ap_count"], 1)
        self.assertEqual(switch["required_ports"], 1)
        self.assertEqual(Decimal(str(switch["known_reserved_w"])), 20)
        self.assertEqual(report["boq_design_counts"], [{"site": "园区甲", "model": "AP-A", "design_count": 1}])

    def test_boq_combines_model_case_variants_and_keeps_first_spelling(self):
        report = self.report_for("READY", [ap(model="AirAp-X"), ap("AP-02", model="AIRAP-X")], [budget()])
        self.assertEqual(report["boq_design_counts"], [{"site": "园区甲", "model": "AirAp-X", "design_count": 2}])

    def test_conflicting_model_for_same_physical_ap_invalidates_boq(self):
        report = self.report_for("INVALID", [ap(), ap(model="AP-B")], [budget()])
        self.assertFalse(report.get("boq_design_counts"))

    def test_sites_with_same_switch_name_cannot_share_budget(self):
        report = self.report_for("PENDING", [ap(), ap("AP-02", site="园区乙")], [budget(site="园区乙")])
        switches = {row["site"]: row for row in report["switches"]}
        self.assertEqual(switches["园区甲"]["status"], "PENDING")
        self.assertEqual(switches["园区乙"]["status"], "READY")
        self.assertEqual(Decimal(str(switches["园区乙"]["power_margin_w"])), 60)

    def test_missing_inputs_leave_handoff_pending(self):
        cases = [
            ("未给预算", [ap()], None),
            ("未知功耗", [ap(poe_reserved_w="")], [budget()]),
            ("点位缺来源", [ap(source="")], [budget()]),
            ("预算缺来源", [ap()], [budget(source="")]),
        ]
        for label, aps, budgets in cases:
            with self.subTest(label=label):
                self.report_for("PENDING", aps, budgets)

    def test_port_or_power_shortfall_is_insufficient(self):
        for field, remaining in (("allocatable_poe_w", "39.5"), ("available_poe_ports", "1")):
            with self.subTest(field=field):
                report = self.report_for("INSUFFICIENT", [ap(), ap("AP-02")], [budget(**{field: remaining})])
                switch, = report["switches"]
                self.assertEqual(switch["status"], "INSUFFICIENT")
                if field == "allocatable_poe_w":
                    self.assertEqual(Decimal(str(switch["power_margin_w"])), Decimal("-0.5"))
                else:
                    self.assertEqual(switch["port_margin"], -1)

    def test_known_load_over_budget_remains_insufficient_with_unknown_load(self):
        report = self.report_for("INSUFFICIENT", [ap(), ap("AP-02", poe_reserved_w="")],
                                 [budget(allocatable_poe_w="19")])
        switch, = report["switches"]
        self.assertEqual(switch["status"], "INSUFFICIENT")
        self.assertEqual(Decimal(str(switch["known_reserved_w"])), 20)


if __name__ == "__main__":
    unittest.main()
