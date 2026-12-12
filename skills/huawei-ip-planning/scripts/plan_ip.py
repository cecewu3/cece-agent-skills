#!/usr/bin/env python3
"""Deterministic LAN allocation for one routing domain. No network operations."""
import argparse
import csv
import ipaddress as ip
import json
from pathlib import Path
import re
import sys


def number(value, low, high, label):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{label} must be an integer in {low}..{high}")
    return value


def label(value):
    if not isinstance(value, str) or not value or len(value) > 80 or not value.isprintable() or \
            value != value.strip() or value[0] in "=+-@":
        raise ValueError("Expected a short plain-text name")
    return value


def network(value, version):
    if not isinstance(value, str) or "/" not in value:
        raise ValueError("CIDR required")
    net = ip.ip_network(value, strict=True)
    if (net.version != version or net.network_address.is_unspecified or net.network_address.is_loopback
            or net.is_multicast or net.is_reserved or net.network_address.is_link_local):
        raise ValueError("Invalid LAN prefix")
    return net


def allocate(data):
    if not isinstance(data, dict) or set(data) - {"pool", "pool6", "reserved", "segments"}:
        raise ValueError("Unknown plan field")
    pools = {4: network(data["pool"], 4)}
    if "pool6" in data:
        pools[6] = network(data["pool6"], 6)
        if pools[6].prefixlen > 64:
            raise ValueError("IPv6 pool cannot supply /64 LANs")
    free = {v: [pool] for v, pool in pools.items()}

    def claim(net):
        blocks = free.get(net.version, [])
        for block in blocks:
            if net.subnet_of(block):
                blocks.remove(block)
                blocks.extend(block.address_exclude(net))
                blocks.sort()
                return net
        raise ValueError(f"Outside pool or overlap: {net}")

    def take(v, prefix):
        for block in free[v]:
            if block.prefixlen <= prefix:
                return claim(next(block.subnets(new_prefix=prefix)))
        raise ValueError(f"Insufficient contiguous IPv{v} space for /{prefix}")

    if not isinstance(data.get("reserved", []), list):
        raise ValueError("reserved must be a list of CIDRs")
    for entry in data.get("reserved", []):
        claim(network(entry, 6 if ":" in entry else 4))
    if not isinstance(data["segments"], list) or not data["segments"]:
        raise ValueError("At least one LAN is required")
    plans = {}
    for row in data["segments"]:
        if not isinstance(row, dict) or set(row) - {
            "site", "service", "device", "vlan", "hosts", "growth_pct", "static", "fixed", "fixed6"
        }:
            raise ValueError("Unknown LAN field")
        vlan = number(row["vlan"], 1, 4094, "VLAN")
        if vlan in plans:
            raise ValueError(f"Duplicate VLAN {vlan}")
        device = label(row["device"])
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,62}", device):
            raise ValueError("Invalid LLD hostname")
        hosts = number(row["hosts"], 1, 2**32 - 4, "hosts")
        growth = number(row.get("growth_pct", 0), 0, 1000, "growth_pct")
        static = number(row.get("static", 0), 0, 2**32 - 4, "static")
        demand = (hosts * (100 + growth) + 99) // 100
        # One gateway, two network/broadcast addresses and extra static reservations.
        size = demand + static + 3
        prefix = 32 - (size - 1).bit_length()
        fixed = claim(network(row["fixed"], 4)) if "fixed" in row else None
        if prefix < 0 or (fixed and fixed.prefixlen > prefix):
            raise ValueError(f"Subnet too small for VLAN {vlan}")
        fixed6 = claim(network(row["fixed6"], 6)) if "fixed6" in row else None
        if fixed6 and fixed6.prefixlen != 64:
            raise ValueError("Expected fixed IPv6 /64")
        plans[vlan] = dict(site=label(row["site"]), service=label(row["service"]), device=device,
                           vlan=vlan, hosts=hosts, growth_pct=growth, planned_hosts=demand,
                           static=static, prefix=prefix, fixed=fixed, fixed6=fixed6)

    # Place fixed networks before first-fit decreasing to avoid renumbering existing LANs.
    summaries = {}
    for vlan, row in sorted(plans.items(), key=lambda pair: (pair[1]["prefix"], pair[0])):
        prefix = row.pop("prefix")
        net = row.pop("fixed") or take(4, prefix)
        v6 = row.pop("fixed6") or (take(6, 64) if 6 in pools else None)
        row.update(subnet=str(net), mask=str(net.netmask), gateway=str(net[1]),
                   dhcp_start=str(net[2 + row["static"]]), dhcp_end=str(net[-2]),
                   spare=net.num_addresses - 3 - row["static"] - row["planned_hosts"],
                   subnet6=str(v6) if v6 else "", gateway6=str(v6[1]) if v6 else "")
        group = summaries.setdefault(row["site"], {4: [], 6: []})
        group[4].append(net)
        if v6:
            group[6].append(v6)
    return {"segments": [plans[k] for k in sorted(plans)],
            "exact_cover": {site: [str(n) for v in pools for n in ip.collapse_addresses(nets[v])]
                            for site, nets in summaries.items()},
            "unallocated": [str(n) for v in pools for n in free[v]]}


def export(plan, out, excel):
    rows = plan["segments"]
    vlans = [["Hostname", "VlanID", "Name", "GatewayIP", "Mask", "Description", "DHCPMode", "DHCPRelayServer"]]
    for row in rows:
        vlans.append([row["device"], row["vlan"], f"LAN_{row['vlan']}", row["gateway"], row["mask"], "", "", ""])
    tables = {"address-plan": [list(rows[0]), *[list(row.values()) for row in rows]], "VLANs": vlans}
    if excel:
        from openpyxl import Workbook
        from openpyxl.utils import get_column_letter
        book = Workbook()
        book.remove(book.active)
        for name, table in tables.items():
            sheet = book.create_sheet(name)
            for row in table:
                sheet.append(row)
            sheet.freeze_panes = "C2"
            sheet.auto_filter.ref = sheet.dimensions
            for index, col in enumerate(zip(*table), 1):
                sheet.column_dimensions[get_column_letter(index)].width = min(65, 5 + max(len(str(v)) * 2 for v in col))
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    for name, table in tables.items():
        with (out / (name + ".csv")).open("x", encoding="utf-8-sig", newline="") as stream:
            csv.writer(stream).writerows(table)
    (out / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    if excel:
        book.save(out / "address-plan.xlsx")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--xlsx", action="store_true", help="Also export an Excel workbook with openpyxl")
    args = parser.parse_args()
    try:
        plan = allocate(json.loads(args.source.read_text(encoding="utf-8-sig")))
        export(plan, args.out, args.xlsx)
    except ImportError:
        parser.error("Missing openpyxl. Retry without --xlsx for CSV and JSON.")
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))
    print(f"Draft: {len(plan['segments'])} LANs. Review gateway ownership and DHCP before use.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
