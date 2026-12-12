"""Offline integration tests for campus planning, IP allocation, topology and reuse."""
import csv
from importlib.util import find_spec, module_from_spec, spec_from_file_location
import ipaddress
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
CAMPUS = SKILLS / "huawei-campus-network-planning"
IP = SKILLS / "huawei-ip-planning"
TOPO = SKILLS / "huawei-network-topology"
NET = SKILLS / "huawei-network-stack"
LLD = SKILLS / "huawei-lld-to-config"
BOQ = SKILLS / "huawei-boq-review"


def tool(skill, name):
    spec = spec_from_file_location(name, skill / "scripts" / (name + ".py"))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


ip = tool(IP, "plan_ip")
capacity = tool(CAMPUS, "campus_capacity")
topology = tool(TOPO, "topology")
reuse = tool(BOQ, "reuse")
lld = tool(LLD, "lld_to_cfg")


class CampusTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(prefix="离线 核算 ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.office = read(IP / "assets/office.json")
        self.park = read(CAMPUS / "assets/multi-building.json")

    def cli(self, folder, name, *args, code=0):
        p = subprocess.run([sys.executable, "-IB", str(folder / "scripts" / (name + ".py")), *map(str, args)],
                           cwd=self.root, capture_output=True, timeout=25)
        self.assertEqual(p.returncode, code, (p.stdout, p.stderr))

    def test_vlsm_growth_reservations_exact_cover_and_no_mutation(self):
        before = json.dumps(self.office)
        plan = ip.allocate(self.office)
        self.assertEqual(before, json.dumps(self.office))
        office, ap, guest = plan["segments"]
        self.assertEqual((office["planned_hosts"], office["spare"]), (102, 15))
        self.assertEqual((office["subnet"], ap["subnet"], guest["subnet"]),
                         ("198.18.1.0/25", "198.18.2.0/27", "198.18.0.0/24"))
        self.assertEqual(office["dhcp_start"], "198.18.1.10")
        for family, field in ((4, "subnet"), (6, "subnet6")):
            allocated = [ipaddress.ip_network(r[field]) for r in plan["segments"]]
            self.assertEqual(len(set(allocated)), 3)
            self.assertTrue(all(str(n) in plan["exact_cover"]["办公楼"] for n in ipaddress.collapse_addresses(allocated)))
            used = sum(n.num_addresses for n in allocated)
            for value in self.office["reserved"] + plan["unallocated"]:
                block = ipaddress.ip_network(value)
                if block.version == family:
                    self.assertFalse(any(block.overlaps(n) for n in allocated))
                    used += block.num_addresses
            self.assertEqual(used, ipaddress.ip_network(self.office["pool" if family == 4 else "pool6"]).num_addresses)

    def test_invalid_and_overlapping_requests_fail_closed(self):
        for change in [{"fixed": "198.18.3.0/24"}, {"fixed": "198.18.2.0/24"},
                       {"fixed": "198.18.1.0/28"}, {"fixed": "198.18.0.2/24"},
                       {"fixed6": "2001:db8:24:ff::/64"}, {"vlan": 20}, {"hosts": True},
                       {"vlan": 4095}, {"growth_pct": -1}, {"service": "=bad"}, {"hosts": 9000}]:
            source = read(IP / "assets/office.json")
            source["segments"][0].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                ip.allocate(source)

    def test_ipv4_only_and_optional_xlsx(self):
        self.office.pop("pool6")
        self.office["reserved"] = []
        draft = ip.allocate(self.office)
        self.assertFalse(any(r["subnet6"] for r in draft["segments"]))
        if find_spec("openpyxl"):
            from openpyxl import load_workbook
            ip.export(draft, self.root / "excel", True)
            book = load_workbook(self.root / "excel/address-plan.xlsx", read_only=True)
            self.assertEqual(book.sheetnames, ["address-plan", "VLANs"])
            self.assertEqual(book["VLANs"]["D2"].value, draft["segments"][0]["gateway"])
            book.close()

    def test_ip_review_handoff_into_complete_lld(self):
        folder = self.root / "review"
        self.cli(IP, "plan_ip", IP / "assets/office.json", "--out", folder)
        self.cli(IP, "plan_ip", IP / "assets/office.json", "--out", folder, code=2)
        self.assertEqual(len(rows(folder / "VLANs.csv")), 3)
        sample = self.root / "lld"
        lld.init_templates(sample)
        for name in ("Devices.csv", "Interfaces.csv", "Routes.csv"):
            (folder / name).write_bytes((sample / name).read_bytes())
        self.cli(LLD, "lld_to_cfg", folder, "--validate-only")
        self.assertFalse(list(folder.rglob("*.cfg")))
        tables = lld.read_csv_dir(folder)
        tables["vlans"][1].update(gatewayip="198.18.1.2", mask="26")
        self.assertTrue(any("overlapping" in e for e in lld.validate_lld(tables)[0]))
        tables["vlans"][1].update(gatewayip="198.18.1.63")
        self.assertTrue(any("broadcast" in e for e in lld.validate_lld(tables)[0]))

    def test_port_labels_deduplicate_and_preserve_unresolved_evidence(self):
        source = self.root / "port-labels.csv"
        source.write_text("LocalDevice,LocalPort,PeerDevice,PeerPort,Mode,VLAN_or_IP\n"
                          "A,GE1,B,GE2,trunk,10\nB,GE2,A,GE1,trunk,10\nA,GE3,B,GE4,trunk,20\n"
                          "B,GE6,,,access,10\n", encoding="utf-8")
        folder = self.root / "draft"
        self.cli(TOPO, "topology", source, "--root", "A", "--out", folder, code=1)
        report = read(folder / "links.json")
        self.assertEqual([r["rows"] for r in report["links"]], [[2, 3], [4]])
        self.assertEqual(report["pending"][0][0], 5)
        svg = ET.parse(folder / "topology.svg")
        self.assertIn("L01 +1", list(svg.getroot().itertext()))
        drawio = ET.parse(folder / "topology.drawio")
        self.assertEqual(len(drawio.findall(".//mxCell[@edge='1']")), 1)
        self.assertEqual(drawio.find(".//mxCell[@id='n0']").get("value"), "A")
        self.cli(TOPO, "topology", source, "--out", folder, code=2)

    def test_as_built_does_not_infer_design_values(self):
        source = NET / "assets/installation-as-built.csv"
        links, pending = topology.load_links(source, True, {"floor": "2F"})
        self.assertFalse(pending)
        self.assertIn(("SW-2", "GE0/0/4"), links[1].values())
        self.assertFalse(links[1]["details"])
        self.assertEqual(links[1]["source_ids"], ["LINK-2F-02"])
        table = rows(source)
        table[1]["physical_evidence"] = ""
        table[2]["actual_local_port"] = "GE0/0/20"
        copy = self.root / "copy.csv"
        with copy.open("w", newline="", encoding="utf-8") as dest:
            writer = csv.DictWriter(dest, fieldnames=list(table[0]))
            writer.writeheader()
            writer.writerows(table)
        links, pending = topology.load_links(copy, True, {"floor": "1F"})
        self.assertEqual((len(links), len(pending)), (1, 2))

    def test_cannot_mix_projects_or_design_versions(self):
        source = self.root / "mixed.csv"
        for name in ("project", "design_ref"):
            source.write_text(f"LocalDevice,LocalPort,PeerDevice,PeerPort,{name}\nA,GE1,B,G1,v1\nA,GE2,C,G2,v2\n")
            with self.assertRaises(ValueError):
                topology.load_links(source, False, {})

    def test_conflicting_physical_port_rejected(self):
        source = self.root / "ports.csv"
        source.write_text("LocalDevice,LocalPort,PeerDevice,PeerPort\nA,GE1,B,G1\nA,ge1,C,G2\n")
        with self.assertRaises(ValueError):
            topology.load_links(source, False, {})

    def test_shared_bottleneck_and_common_failure(self):
        result = capacity.evaluate(self.park)
        self.assertEqual((result["normal_served_mbps"], result["fiber_modules"]), (1300, 12))
        self.assertEqual(result["gaps"], ["resilience"])
        losses = {x["id"]: x["shortfall_mbps"] for x in result["failures"]}
        self.assertEqual((losses["CORE-A"], losses["东管道"]), (300, 300))
        for link in self.park["links"][:2]:
            link["mbps"] = 1500
        self.assertFalse(capacity.evaluate(self.park)["gaps"])
        self.park["links"][1]["domain"] = "东管道"
        self.assertIn("resilience", capacity.evaluate(self.park)["gaps"])

    def test_capacity_gaps_and_pending_acceptance(self):
        small = read(CAMPUS / "assets/small-office.json")
        plan = capacity.evaluate(small)
        self.assertEqual(plan["access"][0]["required_ports"], 44)
        self.assertEqual(plan["access"][0]["required_w"], 136)
        small["access"][0].update(ports=42, power_w=130, port_w=19)
        self.assertCountEqual(capacity.evaluate(small)["gaps"], ["SW-1/ports", "SW-1/watts", "SW-1/per_port_w"])
        folder = self.root / "checks"
        self.cli(CAMPUS, "campus_capacity", CAMPUS / "assets/multi-building.json", "--out", folder, code=1)
        cases = rows(folder / "requirements-acceptance.csv")
        self.assertEqual(list(cases[0]), list(rows(NET / "assets/requirements-acceptance.csv")[0]))
        self.assertTrue(all(r["status"] == "PENDING" and not r["result"] and not r["result_evidence"] for r in cases))
        self.assertIn("domain/东管道", [r["scope"] for r in cases])

    def test_inventory_no_double_count_or_unverified_deductions(self):
        demand = BOQ / "assets/reuse-demand.csv"
        inventory = BOQ / "assets/reuse-assets.csv"
        orders, decisions = reuse.evaluate(demand, inventory)
        self.assertEqual((orders[0]["purchase"], orders[0]["estimate"]), (3, "4500.00"))
        self.assertEqual((orders[1]["purchase"], orders[1]["estimate"]), (2, ""))
        self.assertEqual(decisions[-1]["reviewed"], "pending")
        duplicate = self.root / "duplicate.csv"
        duplicate.write_text(inventory.read_text(encoding="utf-8").replace("SW-04", "sw-01"), encoding="utf-8")
        with self.assertRaises(ValueError):
            reuse.evaluate(demand, duplicate)

    def test_diagram_and_stacks_agree(self):
        data = read(ROOT / "docs/images/huawei-stack-flow.spec.json")
        manifest = read(ROOT / "plugins/huawei/stack.json")
        ids = [x["id"] for x in data["notes"] if x["id"].startswith("huawei-")]
        self.assertCountEqual(ids, manifest[1:])
        for stack in (NET, SKILLS / "huawei-security-stack"):
            self.cli(stack, "check_env", "--expert", IP.name, "--expert", TOPO.name)
        for skill in (IP, TOPO):
            self.cli(skill, "check_env")
