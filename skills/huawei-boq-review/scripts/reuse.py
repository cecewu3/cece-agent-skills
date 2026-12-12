#!/usr/bin/env python3
"""Reconcile explicit, approved reuse decisions with site demand. Offline only."""
import argparse
import csv
from decimal import Decimal
from pathlib import Path
import re


def rows(path, fields):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != fields.split(","):
            raise ValueError(f"Expected header: {fields}")
        for n, row in enumerate(reader, 2):
            if None in row or any(v is None or not v.isprintable() or v != v.strip()
                                  or v.startswith(("=", "+", "-", "@")) for v in row.values()):
                raise ValueError(f"Invalid plain text on row {n}")
            if not all(row[k] for k in ("site", "sku")):
                raise ValueError("Both site and SKU are required")
            yield row


def evaluate(demand, inventory):
    orders, assets, ids = {}, [], set()
    for row in rows(demand, "site,sku,required,unit_price"):
        key = row["site"], row["sku"]
        if key in orders or not re.fullmatch("[0-9]{1,8}", row["required"]):
            raise ValueError("Duplicate demand or invalid count")
        if row["unit_price"] and not re.fullmatch(r"[0-9]{1,10}(\.[0-9]{1,2})?", row["unit_price"]):
            raise ValueError("Invalid unit price")
        orders[key] = dict(row, approved=0, pending=0, replace=0)
    if not orders:
        raise ValueError("Empty demand")
    for row in rows(inventory, "asset_id,site,sku,decision,evidence"):
        key = row["site"], row["sku"]
        ident = row["asset_id"].casefold()
        status = row["decision"]
        if not ident or ident in ids or status not in {"approved", "replace", "pending"}:
            raise ValueError("Invalid or duplicate asset ID or unknown decision")
        ids.add(ident)
        if not row["evidence"]:
            status = "pending"
        if key in orders:
            orders[key][status] += 1
        assets.append(dict(row, reviewed=status, in_scope="yes" if key in orders else "no"))
    for order in orders.values():
        qty = int(order["required"])
        reuse = min(qty, order["approved"])
        price = order["unit_price"]
        order.update(reused=reuse, surplus=order["approved"] - reuse, purchase=qty-reuse,
                     estimate=f"{Decimal(price) * (qty-reuse):.2f}" if price else "")
    return list(orders.values()), assets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("demand", type=Path)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        orders, assets = evaluate(args.demand, args.inventory)
        args.out.mkdir(mode=0o700, parents=True, exist_ok=False)
        for name, records in [("purchase", orders), ("decisions", assets)]:
            if records:
                with (args.out / (name + ".csv")).open("x", encoding="utf-8-sig", newline="") as f:
                    writer = csv.DictWriter(f, list(records[0]))
                    writer.writeheader()
                    writer.writerows(records)
    except (ValueError, OSError, csv.Error) as exc:
        parser.error(str(exc))
    print("Internal estimate. Pending and unverified assets were not deducted.")


if __name__ == "__main__":
    main()
