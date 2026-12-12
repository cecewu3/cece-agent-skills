#!/usr/bin/env python3
"""Offline campus sizing and single-failure analysis. All capacities are project inputs."""
import argparse
from collections import defaultdict, deque
import csv
import json
from pathlib import Path
import sys

FIELDS = ("project,site,building,requirement_id,scope,requirement,requirement_source,survey_ref,"
          "design_ref,acceptance_method,acceptance_target,result,status,result_evidence,owner,next_action").split(",")


def quantity(obj, name, minimum=0):
    n = obj[name]
    if type(n) is not int or not minimum <= n <= 10**9:
        raise ValueError(f"Invalid integer {name}")
    return n


def text(value):
    if not isinstance(value, str) or not value.strip() or value != value.strip() or \
            not value.isprintable() or value.startswith(("=", "-", "+", "@")):
        raise ValueError("Expected a plain-text project field")
    return value


def capacity(access, cores, links, removed=None, lost=None):
    """Maximum aggregate upstream demand served, with a common source and sink."""
    source, sink = object(), object()
    graph = defaultdict(lambda: defaultdict(int))
    total = sum(access.values())
    for device, demand in access.items():
        graph[source][device] = demand
    for core in cores:
        if core != removed:
            graph[core][sink] = total
    for link in links:
        if link["id"] in (lost or ()) or removed in (link["lower"], link["upper"]):
            continue
        graph[link["lower"]][link["upper"]] += link["mbps"]

    served = 0
    while served < total:
        queue = deque([source])
        prev = {source: None}
        while queue and sink not in prev:
            u = queue.popleft()
            for v, room in graph[u].items():
                if room and v not in prev:
                    prev[v] = u
                    queue.append(v)
        if sink not in prev:
            break
        amount = total - served
        v = sink
        while v != source:
            amount = min(amount, graph[prev[v]][v])
            v = prev[v]
        v = sink
        while v != source:
            u = prev[v]
            graph[u][v] -= amount
            graph[v][u] += amount
            v = u
        served += amount
    return served


def evaluate(data):
    for field in ("project", "site", "design_ref", "requirement_source"):
        text(data[field])
    if type(data["require_n_minus_one"]) is not bool:
        raise ValueError("Specify true or false for require_n_minus_one")
    growth = quantity(data, "growth_pct")
    if growth > 1000:
        raise ValueError("Check growth_pct")
    for field in ("cores", "aggregation", "access", "links"):
        if not isinstance(data[field], list):
            raise ValueError(f"Expected a list for {field}")
    cores = [text(x) for x in data["cores"]]
    agg = [text(x) for x in data["aggregation"]]
    access, areas, deficits = {}, [], []
    for row in data["access"]:
        name = text(row["id"])
        text(row["building"])
        access[name] = quantity(row, "peak_mbps", 1)
        powered = row["poe"]
        if not isinstance(powered, list):
            raise ValueError("poe must list the powered terminal groups")
        count = watts = highest = 0
        for group in powered:
            n, w = quantity(group, "count", 1), quantity(group, "watts", 1)
            count += n
            watts += n * w
            highest = max(highest, w)
        needed = ((quantity(row, "wired") + count) * (100 + growth) + 99) // 100
        balance = dict(ports=quantity(row, "ports", 1) - needed,
                       poe_ports=quantity(row, "poe_ports") - count,
                       watts=quantity(row, "power_w") - watts,
                       per_port_w=quantity(row, "port_w") - highest)
        if row["poe_ports"] > row["ports"]:
            raise ValueError("PoE ports exceed available endpoint ports")
        areas.append(dict(id=name, building=row["building"], required_ports=needed,
                          powered_ports=count, required_w=watts, remaining=balance))
        deficits.extend(f"{name}/{key}" for key, n in balance.items() if n < 0)
    nodes = cores + agg + list(access)
    if not cores or not access or len(access) != len(data["access"]) or \
            len(set(x.casefold() for x in nodes)) != len(nodes):
        raise ValueError("Provide core and access nodes with unique IDs")
    ids, domains, outgoing = set(), defaultdict(set), set()
    links = data["links"]
    if not links:
        raise ValueError("No physical uplinks")
    optics = 0
    for link in links:
        key = text(link["id"])
        a, b = text(link["lower"]), text(link["upper"])
        if key in ids or not ((a in access and b in agg + cores) or (a in agg and b in cores)):
            raise ValueError("Duplicate ID or invalid uplink direction")
        ids.add(key)
        outgoing.add(a)
        quantity(link, "mbps", 1)
        if link["medium"] not in ("fiber", "copper", "dac"):
            raise ValueError("Unknown medium")
        optics += 2 if link["medium"] == "fiber" else 0
        if "domain" in link:
            domains[text(link["domain"])].add(key)
    if (set(access) | set(agg)) != outgoing:
        raise ValueError("Missing uplink for access or aggregation device")
    demand = sum(access.values())
    baseline = capacity(access, cores, links)
    cases = []
    for name in cores + agg:
        cases.append(("device", name, capacity(access, cores, links, removed=name)))
    for key in sorted(ids):
        cases.append(("link", key, capacity(access, cores, links, lost={key})))
    for key, group in domains.items():
        if len(group) > 1:
            cases.append(("domain", key, capacity(access, cores, links, lost=group)))
    results = [dict(kind=k, id=n, served_mbps=v, shortfall_mbps=demand-v) for k, n, v in cases]
    shortfalls = [row for row in results if row["shortfall_mbps"]]
    if baseline < demand:
        deficits.append("uplink_capacity")
    if data["require_n_minus_one"] and shortfalls:
        deficits.append("resilience")
    return dict(project=data["project"], design_ref=data["design_ref"], access=areas, fiber_modules=optics,
                demand_mbps=demand, normal_served_mbps=baseline, failures=results, gaps=deficits,
                resilience_required=data["require_n_minus_one"], result="GAP" if deficits else "REVIEW")


def acceptance(data, plan):
    def case(scope, goal, method, threshold):
        return dict(project=data["project"], site=data["site"], scope=scope, requirement=goal,
                    requirement_source=data["requirement_source"], design_ref=data["design_ref"],
                    acceptance_method=method, acceptance_target=threshold, status="PENDING",
                    next_action="业务方确认目标、观察时长及实测证据")
    for area in plan["access"]:
        row = case(area["id"], "接入与供电", "对照点位、接入端口和供电侧预算逐项核对",
                   f"可用端口至少 {area['required_ports']}，PoE 口至少 {area['powered_ports']}，"
                   f"可分配功率至少 {area['required_w']} W，逐口满足终端预算")
        yield dict(row, building=area["building"])
    yield case("全园区", "上联容量", "核对同一忙时口径的全网并发业务记录",
               f"各接入业务均满足约定，合计至少 {plan['demand_mbps']} Mbps")
    if plan["resilience_required"]:
        for event in plan["failures"]:
            yield case(event["kind"] + "/" + event["id"], "冗余路径", "核对获准演练记录和恢复时间",
                       f"各接入业务恢复，合计至少 {plan['demand_mbps']} Mbps，恢复时限待业务方确认")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        data = json.loads(args.source.read_text(encoding="utf-8-sig"))
        plan = evaluate(data)
        args.out.mkdir(mode=0o700, parents=True, exist_ok=False)
        (args.out / "capacity.json").write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")
        with (args.out / "requirements-acceptance.csv").open("x", newline="", encoding="utf-8-sig") as dest:
            writer = csv.DictWriter(dest, fieldnames=FIELDS)
            writer.writeheader()
            for i, row in enumerate(acceptance(data, plan), 1):
                writer.writerow(dict(row, requirement_id=f"PLAN-{i:03d}"))
    except (OSError, KeyError, ValueError, TypeError) as exc:
        parser.error(str(exc))
    print(plan["result"], "Planning estimate only. No live tests performed.")
    return int(bool(plan["gaps"]))


if __name__ == "__main__":
    raise SystemExit(main())
