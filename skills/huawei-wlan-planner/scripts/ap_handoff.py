"""Check one design snapshot of physical PoE APs and the switches serving them."""
import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from decimal import Decimal, MAX_PREC, localcontext
from itertools import product
from pathlib import Path

from cli_output import configure_output


AP_KEY = ("site", "building", "floor", "ap_id")
SWITCH_KEY = ("site", "building", "switch")
AP_COLUMNS = (*AP_KEY, "location", "model", "switch", "poe_reserved_w", "source")
BUDGET_COLUMNS = (*SWITCH_KEY, "available_poe_ports", "allocatable_poe_w", "source")


def read_rows(path, columns, key_fields, label, issues, duplicates):
    """Retain incomplete records, but merge records only on a complete identity."""
    records = []
    seen = {}
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file, strict=True)
        header = [v.strip() for v in next(reader, [])]
        if sorted(header) != sorted(columns):
            raise ValueError(f"{label}: expected columns {', '.join(columns)}")
        for values in reader:
            if not any(v.strip() for v in values):
                continue
            number = reader.line_num
            if len(values) != len(header):
                raise ValueError(f"{label} row {number}: column count differs from header")
            data = dict(zip(header, (v.strip() for v in values)))
            for name in ("poe_reserved_w", "allocatable_poe_w", "available_poe_ports"):
                value = data.get(name)
                if not value:
                    continue
                integer = name == "available_poe_ports"
                pattern = r"[0-9]+" if integer else r"[0-9]+(?:\.[0-9]+)?"
                if not re.fullmatch(pattern, value):
                    raise ValueError(f"{label} row {number}: {name} needs a nonnegative number ({'ports' if integer else 'W'})")
                data[name] = int(value) if integer else Decimal(value)
                if name == "poe_reserved_w" and data[name] == 0:
                    raise ValueError(f"{label} row {number}: poe_reserved_w must be positive or blank")

            missing = [k for k in columns if data[k] == ""]
            for k in missing:
                data[k] = None
            key = tuple(data[k] for k in key_fields)
            if all(key):
                if key in seen:
                    previous = seen[key]
                    changed = [k for k in columns if data[k] != previous[k]]
                    if changed:
                        raise ValueError(f"{label} rows {previous['row']} and {number}: conflicting {', '.join(changed)} for one identity")
                    duplicates.append({"input": label, "row": number, "retained_row": previous["row"]})
                    continue
                seen[key] = data
            if missing:
                issues.append({"input": label, "row": number, "missing": missing})
            data["row"] = number
            records.append(data)
    return records


def demand(rows):
    known = [row["poe_reserved_w"] for row in rows if row["poe_reserved_w"] is not None]
    return {"ap_count": len(rows), "ap_count_with_w": len(known), "known_reserved_w": sum(known, Decimal(0))}


def switch_result(key, rows, budget, uncertain):
    stats = demand(rows)
    ports = budget["available_poe_ports"] if budget else None
    watts = budget["allocatable_poe_w"] if budget else None
    source = budget["source"] if budget else None
    required = stats["ap_count"]
    known_w = stats["known_reserved_w"]
    limits = []
    if ports is None:
        limits.append("missing_port_budget")
    if watts is None:
        limits.append("missing_power_budget")
    if not source:
        limits.append("missing_budget_source")
    if uncertain:
        limits.append("unassigned_ap_in_scope")
    if stats["ap_count_with_w"] != required:
        limits.append("missing_ap_power")
    if any(not row["source"] for row in rows):
        limits.append("missing_ap_source")

    # A documented subset can already exceed a documented budget.
    sourced = [row for row in rows if row["source"]]
    sourced_w = sum((row["poe_reserved_w"] for row in sourced if row["poe_reserved_w"] is not None), Decimal(0))
    shortage = []
    if source and ports is not None and len(sourced) > ports:
        shortage.append("ports")
    if source and watts is not None and sourced_w > watts:
        shortage.append("power")
    status = "INSUFFICIENT" if shortage else ("PENDING" if limits else "READY")
    connections_complete = not uncertain and len(sourced) == required and bool(source)
    power_complete = connections_complete and stats["ap_count_with_w"] == required
    return {
        **dict(zip(SWITCH_KEY, key)), **stats, "required_ports": required,
        "available_poe_ports": ports, "allocatable_poe_w": watts,
        "port_margin": ports - required if connections_complete and ports is not None else None,
        "power_margin_w": watts - known_w if power_complete and watts is not None else None,
        "budget_row": budget["row"] if budget else None, "budget_source": source,
        "status": status, "shortages": shortage, "limitations": limits,
    }


def check_handoff(ap_path, budget_path):
    issues, duplicates = [], []
    aps = read_rows(ap_path, AP_COLUMNS, AP_KEY, "aps", issues, duplicates)
    budget_rows = read_rows(budget_path, BUDGET_COLUMNS, SWITCH_KEY, "budgets", issues, duplicates) if budget_path else []
    budgets = {tuple(r[k] for k in SWITCH_KEY): r for r in budget_rows if all(r[k] for k in SWITCH_KEY)}
    by_floor, by_switch = defaultdict(list), defaultdict(list)
    counts = Counter()
    model_labels = {}
    incomplete_connections = set()
    counts_complete = bool(aps)
    if not aps:
        issues.append({"input": "aps", "problem": "no_ap_rows"})
    for ap in aps:
        identified = all(ap[k] for k in AP_KEY)
        key = tuple(ap[k] for k in SWITCH_KEY)
        if identified:
            by_floor[(ap["site"], ap["building"], ap["floor"])].append(ap)
            if ap["model"]:
                model_key = (ap["site"], ap["model"].casefold())
                counts[model_key] += 1
                model_labels.setdefault(model_key, ap["model"])
        if not identified or not ap["model"] or not ap["source"]:
            counts_complete = False
        if identified and ap["switch"]:
            by_switch[key].append(ap)
        else:
            incomplete_connections.add(key)
    floors = [
        {"site": site, "building": building, "floor": floor, **demand(rows)}
        for (site, building, floor), rows in sorted(by_floor.items())
    ]
    switches = []
    for key, rows in sorted(by_switch.items()):
        # An unidentified row can affect just the sites/buildings/switches it might match.
        possible_scopes = product(*((value, None) for value in key))
        uncertain = any(scope in incomplete_connections for scope in possible_scopes)
        switches.append(switch_result(key, rows, budgets.get(key), uncertain))
    statuses = {report["status"] for report in switches}
    status = "INSUFFICIENT" if "INSUFFICIENT" in statuses else ("PENDING" if issues or "PENDING" in statuses else "READY")
    return {
        "schema_version": 1, "status": status, "issues": issues, "duplicates": duplicates,
        "aps": aps, "floors": floors, "switches": switches, "boq_counts_complete": counts_complete,
        "boq_design_counts": [
            {"site": key[0], "model": model_labels[key], "design_count": n}
            for key, n in sorted(counts.items())
        ],
    }


def main():
    configure_output()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("aps", type=Path, help="UTF-8 AP handoff CSV")
    parser.add_argument("--budgets", type=Path, help="optional UTF-8 switch budget CSV")
    parser.add_argument("-o", "--output", type=Path, help="write the UTF-8 JSON to a new file")
    args = parser.parse_args()
    try:
        with localcontext() as arithmetic:
            # Only addition and subtraction are used. Keep exact margins at the budget boundary.
            arithmetic.prec = MAX_PREC
            report = check_handoff(args.aps, args.budgets)
    except (OSError, csv.Error, ValueError) as exc:
        report = {"schema_version": 1, "status": "INVALID", "issues": [{"problem": str(exc)}],
                  "boq_counts_complete": False, "boq_design_counts": []}
    # Decimal strings preserve the quantities and units supplied by the engineer.
    rendered = json.dumps(report, ensure_ascii=False, indent=2, default=lambda value: format(value, "f")) + "\n"
    if args.output is None:
        sys.stdout.write(rendered)
    else:
        try:
            with args.output.open("x", encoding="utf-8") as output:
                output.write(rendered)
        except OSError as exc:
            print(f"Unable to create AP handoff report: {exc}", file=sys.stderr)
            return 2
    return {"READY": 0, "PENDING": 1, "INSUFFICIENT": 1, "INVALID": 2}[report["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
