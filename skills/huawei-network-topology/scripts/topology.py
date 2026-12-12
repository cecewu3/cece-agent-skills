#!/usr/bin/env python3
"""Turn reviewed port labels or W06 rows into editable draw.io and static SVG."""
import argparse
from collections import defaultdict, deque
import csv
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

DESIGN = ("LocalDevice", "LocalPort", "PeerDevice", "PeerPort")
ACTUAL = ("actual_local_device", "actual_local_port", "actual_peer_device", "actual_peer_port")
PROOF = ("physical_evidence", "as_built_ref", "reviewer")
INK, BLUE, TEAL = "#153250", "#1257a0", "#087671"


def load_links(path, actual, filters):
    columns = ACTUAL if actual else DESIGN
    links, ports, pending, names = {}, {}, [], {}
    scope = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        header = reader.fieldnames or []
        needed = set(columns) | set(filters)
        if actual:
            needed.update((*PROOF, "deviation_status"))
        if len(header) != len(set(header)) or not needed.issubset(header):
            raise ValueError("Missing or duplicate endpoint, scope or evidence headers")
        for line, row in enumerate(reader, 2):
            if None in row or None in row.values():
                raise ValueError(f"Row {line}: wrong number of fields")
            if any(row[k].strip() != v for k, v in filters.items()):
                continue
            for key in ("project", "as_built_ref" if actual else "design_ref"):
                value = row.get(key, "").strip()
                if value and scope.setdefault(key, value) != value:
                    raise ValueError(f"Row {line}: mixed project or drawing revisions")
            fields = [row[k].strip() for k in columns]
            if actual and (row["deviation_status"].strip() not in {"MATCHED", "UPDATED"}
                           or not all(row[k].strip() for k in PROOF)):
                pending.append([line, "unverified actual endpoints"])
                continue
            if not all(fields):
                pending.append([line, "missing endpoint"])
                continue
            mode, service = (row.get(k, "").strip() for k in ("Mode", "VLAN_or_IP"))
            # W06 records the physical observation only, not an observed VLAN.
            if actual:
                mode, service = "", ""
            if any(not v.isprintable() or len(v) > 100 or any(c in v for c in "<>")
                   for v in fields + [mode, service]):
                raise ValueError(f"Row {line}: invalid label")
            a, p, b, q = fields
            if actual and row["deviation_status"].strip() == "MATCHED" and all(k in row for k in DESIGN):
                expected = [row[k].strip() for k in DESIGN]
                if fields != expected and fields != expected[2:] + expected[:2]:
                    pending.append([line, "actual ports differ from MATCHED design"])
                    continue
            for name in (a, b):
                if names.setdefault(name.casefold(), name) != name:
                    raise ValueError(f"Row {line}: inconsistent device name case")
            if a == b:
                raise ValueError(f"Row {line}: self-link")
            left, right = sorted(((a, p), (b, q)))
            key = tuple((d, port.casefold()) for d, port in (left, right))
            for end in key:
                if ports.setdefault(end, key) != key:
                    raise ValueError(f"Row {line}: port reused, check device IDs or filter by floor")
            entry = links.setdefault(key, dict(left=left, right=right, details=[], rows=[], source_ids=[]))
            entry["rows"].append(line)
            if row.get("link_id", "").strip():
                entry["source_ids"].append(row["link_id"].strip())
            detail = " · ".join(x for x in (mode, service) if x)
            if detail and detail not in entry["details"]:
                entry["details"].append(detail)
    if not links:
        raise ValueError("No complete links in scope. Check endpoints and approval evidence.")
    return list(links.values()), pending


def layout(links, roots):
    neighbors = defaultdict(set)
    for item in links:
        a, b = item["left"][0], item["right"][0]
        neighbors[a].add(b)
        neighbors[b].add(a)
    if set(roots) - neighbors.keys():
        raise ValueError("Unknown root in selected links")
    order = sorted(neighbors, key=lambda d: (-len(neighbors[d]), d))
    levels = {r: 0 for r in roots}
    queue = deque(roots)
    components = []
    while len(levels) < len(order) or queue:
        if not queue:
            seed = next(n for n in order if n not in levels)
            levels[seed] = 0
            components.append(seed)
            queue.append(seed)
        node = queue.popleft()
        for peer in sorted(neighbors[node]):
            if peer not in levels:
                levels[peer] = levels[node] + 1
                queue.append(peer)
    layers = defaultdict(list)
    for name, level in levels.items():
        layers[level].append(name)
    span = max(268, max(len(n.encode("utf-8")) for n in levels) * 9 + 56)
    width = max(980, span * max(map(len, layers.values())) + 72)
    points = {name: (width // 2 + (2 * i + 1 - len(layer)) * span // 2, 154 + 142 * level)
              for level, layer in layers.items() for i, name in enumerate(layer)}
    return points, span - 38, width, 234 + 142 * max(layers), components


def render(links, roots, actual, pending):
    points, box, width, top, seeds = layout(links, roots)
    height = top + 113 + 34 * len(links)
    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", viewBox=f"0 0 {width} {height}",
                     width=str(width), height=str(height))
    ET.SubElement(svg, "rect", width="100%", height="100%", fill="#ffffff")
    diagram = ET.Element("mxfile", host="app.diagrams.net")
    model = ET.SubElement(ET.SubElement(diagram, "diagram", name="Campus"), "mxGraphModel",
                          pageWidth=str(width), pageHeight=str(height), page="1", grid="1")
    root = ET.SubElement(model, "root")
    ET.SubElement(root, "mxCell", id="0")
    ET.SubElement(root, "mxCell", id="1", parent="0")

    def vertex(key, x, y, w, h, value, style):
        node = ET.SubElement(root, "mxCell", id=key, value=value, style=style, parent="1", vertex="1")
        ET.SubElement(node, "mxGeometry", x=str(x), y=str(y), width=str(w), height=str(h), **{"as": "geometry"})

    def text(x, y, value, size=14, color=INK, bold=False, center=False):
        node = ET.SubElement(svg, "text", x=str(x), y=str(y), fill=color)
        node.attrib.update({"font-family": "Arial, sans-serif", "font-size": str(size),
                            "font-weight": "bold" if bold else "normal", "text-anchor": "middle" if center else "start"})
        node.text = value

    def caption(x, y, value, size, color, w):
        text(x, y, value, size, color, True)
        vertex("t" + str(len(root)), x, y - size, w, size + 6, value,
               f"text;html=0;align=left;fontStyle=1;fontSize={size};fontColor={color};")

    caption(36, 43, "园区物理拓扑  /  " + ("竣工回填" if actual else "设计评审"), 24, INK, 500)
    caption(36, 73, f"{len(points)} 台设备     {len(links)} 条链路     {len(pending)} 行待核     ·     端口与链路编号见下表", 14, TEAL, 840)
    ids = {name: f"n{i}" for i, name in enumerate(points)}
    grouped = defaultdict(list)
    for i, entry in enumerate(links, 1):
        entry["id"] = f"L{i:02d}"
        grouped[entry["left"][0], entry["right"][0]].append(entry["id"])
    for i, ((a, b), labels) in enumerate(grouped.items()):
        x, y = points[a]
        u, v = points[b]
        same = y == v
        mid = (x + u) // 2
        bend = y - 58 if same else (y + v) // 2
        # A single line per device pair. Retain every physical port in the key below.
        label = labels[0] if len(labels) == 1 else f"{labels[0]} +{len(labels)-1}"
        path = f"M{x},{y} V{bend} H{u} V{v}" if same else f"M{x},{y} L{u},{v}"
        ET.SubElement(svg, "path", d=path, stroke="#709abb", fill="none", **{"stroke-width": "2"})
        lx, ly = (mid, bend) if same else ((x * 2 + u) // 3, (y * 2 + v) // 3)
        ET.SubElement(svg, "rect", x=str(lx - 32), y=str(ly - 11), width="64", height="22", rx="6", fill="#edf5fc")
        text(lx, ly + 5, label, 13, BLUE, True, True)
        edge = ET.SubElement(root, "mxCell", id=f"e{i}", parent="1", edge="1", source=ids[a], target=ids[b],
                             value=label, style="html=0;endArrow=none;strokeColor=#709abb;strokeWidth=2;labelBackgroundColor=#edf5fc;")
        geom = ET.SubElement(edge, "mxGeometry", relative="1", x="0" if same else "-0.33", **{"as": "geometry"})
        if same:
            array = ET.SubElement(geom, "Array", **{"as": "points"})
            for coordinate in (x, u):
                ET.SubElement(array, "mxPoint", x=str(coordinate), y=str(bend))
    for name, (x, y) in points.items():
        color = BLUE if y == 154 else TEAL
        ET.SubElement(svg, "rect", x=str(x - box // 2), y=str(y - 24), width=str(box), height="48", rx="9", fill=color)
        text(x, y + 6, name, 16, "#ffffff", True, True)
        vertex(ids[name], x - box // 2, y - 24, box, 48, name,
               f"rounded=1;html=0;fillColor={color};strokeColor=none;fontColor=#ffffff;fontSize=16;fontStyle=1;")
    # Size each column for the longest endpoint, including wide CJK characters.
    columns = ["编号", "端点 A", "端点 B", "设计标注" if not actual else "证据所在行"]
    rows = [[r["id"], "  /  ".join(r["left"]), "  /  ".join(r["right"]),
             " | ".join(r["details"]) if not actual else ", ".join(map(str, r["rows"]))] for r in links]
    widths = [max(default, max(len(cell.encode("utf-8")) for cell in col) * 8 + 32)
              for default, col in zip((80, 292, 292, 230), zip(*rows))]
    width = max(width, sum(widths) + 80)
    svg.attrib.update(width=str(width), viewBox=f"0 0 {width} {height}")
    model.set("pageWidth", str(width))
    for i, row in enumerate([columns] + rows):
        y = top + i * 34
        if i % 2 == 0:
            ET.SubElement(svg, "rect", x="32", y=str(y), width=str(width-64), height="34", rx="4", fill="#eff5fa")
        x = 44
        for j, cell in enumerate(row):
            color = BLUE if i == 0 or j == 0 else INK
            text(x, y + 22, cell, 14, color, not i or not j)
            vertex(f"r{i}c{j}", x, y, widths[j], 34, cell, f"text;align=left;html=0;fontColor={color};fontSize=14;")
            x += widths[j]
    return svg, diagram, seeds


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--root", action="append", default=[])
    parser.add_argument("--as-built", action="store_true")
    for flag in ("site", "building", "floor"):
        parser.add_argument("--" + flag)
    args = parser.parse_args()
    try:
        filters = {k: getattr(args, k) for k in ("site", "building", "floor") if getattr(args, k)}
        links, pending = load_links(args.source, args.as_built, filters)
        svg, diagram, seeds = render(links, args.root, args.as_built, pending)
        args.out.mkdir(mode=0o700, parents=True, exist_ok=False)
        for doc, name in ((svg, "topology.svg"), (diagram, "topology.drawio")):
            ET.ElementTree(doc).write(args.out / name, encoding="utf-8", xml_declaration=True)
        report = dict(as_built=args.as_built, filters=filters, links=links, pending=pending, auto_roots=seeds)
        (args.out / "links.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    except (csv.Error, ValueError, OSError) as exc:
        parser.error(str(exc))
    print(f"Draft: {len(links)} physical links, {len(pending)} pending rows. See links.json.")
    return int(bool(pending))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
