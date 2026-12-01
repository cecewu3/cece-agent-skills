#!/usr/bin/env python3
"""Create a wall-only DXF and SVG from a rectilinear floor plan in metres."""

import argparse
from collections import Counter
from decimal import Decimal
import json
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET


def point(values):
    if not isinstance(values, list) or len(values) != 2:
        raise ValueError("坐标应为 [x, y]，单位米")
    result = []
    for value in values:
        if type(value) not in (int, Decimal):
            raise ValueError(f"坐标必须为有限数值：{value!r}")
        scaled = Decimal(value) * 1000
        if not scaled.is_finite() or abs(scaled) > 2**52 or scaled != scaled.to_integral_value():
            raise ValueError(f"坐标应为毫米精度且可表示的有限数值：{value!r}")
        result.append(int(scaled))
    return tuple(result)


def segment(a, b):
    if a == b or (a[0] != b[0] and a[1] != b[1]):
        raise ValueError(f"墙段应有长度且平行于 X 或 Y 轴：{a} → {b} mm")
    return tuple(sorted((a, b)))


def layer_name(prefix, material):
    if not isinstance(material, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,40}", material):
        raise ValueError("材质标识以英文字母起始，可含英文字母、数字、下划线（最多 41 字符）")
    return f"WALL_{prefix}_{material.upper()}"


def intersection(first, second):
    """Intersect the bounding boxes of two axis-aligned segments."""
    (a, b), (c, d) = first, second
    lo = tuple(map(max, zip(a, c)))
    hi = tuple(map(min, zip(b, d)))
    if lo[0] > hi[0] or lo[1] > hi[1]:
        return None
    return "overlap" if lo != hi else lo


def inside(x, y, outline):
    for (x0, y0), (x1, y1) in outline:
        if x0 <= x <= x1 and y0 <= y <= y1:
            return True
    return sum(x0 == x1 and x0 > x and y0 <= y < y1
               for (x0, y0), (x1, y1) in outline) % 2 == 1


def contained(edge, outline):
    a, b = edge
    axis = int(a[0] == b[0])
    cuts = {a[axis], b[axis]}
    cuts.update(p[axis] for border in outline for p in border if a[axis] < p[axis] < b[axis])
    cuts = sorted(cuts)
    for lo, hi in zip(cuts, cuts[1:]):
        mid = (lo + hi) / 2
        x, y = (a[0], mid) if axis else (mid, a[1])
        if not inside(x, y, outline):
            return False
    return True


def read_plan(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"), parse_float=Decimal)
    if not isinstance(data, dict) or data.get("units") != "m":
        raise ValueError('JSON 顶层须为对象，且 "units" 为 "m"')
    if not isinstance(data.get("outline"), list):
        raise ValueError("outline 应为按边界顺序给出的顶点数组")
    vertices = [point(v) for v in data["outline"]]
    if len(vertices) > 1 and vertices[-1] == vertices[0]:
        vertices.pop()
    if len(vertices) < 4:
        raise ValueError("直角外框至少需要 4 个顶点")
    outline = [segment(v, vertices[(i + 1) % len(vertices)]) for i, v in enumerate(vertices)]
    for i, edge in enumerate(outline):
        for j in range(i):
            hit = intersection(edge, outline[j])
            adjacent = i == j + 1 or (j == 0 and i == len(outline) - 1)
            if hit == "overlap" or (hit is not None and not adjacent):
                raise ValueError(f"外框第 {j + 1} 和 {i + 1} 条边重叠或自交")
    exterior = layer_name("EXT", data.get("exterior_material"))
    segments = [(exterior, edge) for edge in outline]
    walls = data.get("walls", [])
    if not isinstance(walls, list):
        raise ValueError("walls 应为墙段数组")
    for number, wall in enumerate(walls, 1):
        if not isinstance(wall, dict):
            raise ValueError(f"第 {number} 条内墙应为对象")
        layer = layer_name("INT", wall.get("material"))
        edge = segment(point(wall.get("from")), point(wall.get("to")))
        if any(intersection(edge, other) == "overlap" for _, other in segments):
            raise ValueError(f"第 {number} 条内墙与已有墙段重叠")
        if not contained(edge, outline):
            raise ValueError(f"第 {number} 条内墙超出外框")
        segments.append((layer, edge))
    return vertices, segments


def write_plan(folder, vertices, segments):
    try:
        import ezdxf
    except ImportError as exc:
        raise ValueError("当前 Python 环境缺少 ezdxf。请使用已具备该依赖的解释器，见 references/floorplan.md") from exc
    xs, ys = zip(*vertices)
    left, bottom, right, top = min(xs), min(ys), max(xs), max(ys)
    width, height = right - left, top - bottom
    counts = Counter(layer for layer, _ in segments)
    doc = ezdxf.new("R2010", units=ezdxf.units.MM)
    doc.header["$MEASUREMENT"] = 1
    model = doc.modelspace()
    for layer in counts:
        outer = layer.startswith("WALL_EXT_")
        doc.layers.new(layer, dxfattribs={"color": 7 if outer else 8, "lineweight": 50 if outer else 25})
    for layer, (a, b) in segments:
        model.add_line(a, b, dxfattribs={"layer": layer})
    doc.header["$EXTMIN"] = model.dxf.extmin = (left, bottom, 0)
    doc.header["$EXTMAX"] = model.dxf.extmax = (right, top, 0)
    doc.set_modelspace_vport(height=max(height, width) * 1.1,
                             center=((left + right) / 2, (bottom + top) / 2))
    path = folder / "walls.dxf"
    doc.saveas(path)
    back = ezdxf.readfile(path)
    actual = Counter((e.dxf.layer, tuple(sorted((tuple(e.dxf.start)[:2], tuple(e.dxf.end)[:2]))))
                     for e in back.modelspace().query("LINE"))
    if back.audit().has_errors or back.units != ezdxf.units.MM or actual != Counter(segments):
        raise ValueError("DXF 回读未通过单位、图层或墙线端点校验")

    stroke = max(width, height) / 650
    margin = 4 * stroke
    view = (left - margin, -top - margin, width + 2 * margin, height + 2 * margin)
    root = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", viewBox=" ".join(map(str, view)))
    for layer, ((x0, y0), (x1, y1)) in segments:
        outer = layer.startswith("WALL_EXT_")
        ET.SubElement(root, "line", x1=str(x0), y1=str(-y0), x2=str(x1), y2=str(-y1),
                      stroke="#25353c" if outer else "#6b7d83",
                      attrib={"stroke-width": str(stroke * (1.8 if outer else 1)), "data-layer": layer})
    ET.ElementTree(root).write(folder / "preview.svg", encoding="utf-8", xml_declaration=True)
    return f"{width / 1000:g} × {height / 1000:g} m，{len(segments)} 条墙线，{dict(counts)}"


def main():
    from cli_output import configure_output

    configure_output()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="以米为单位的平面 JSON")
    parser.add_argument("output_dir", type=Path, help="新的输出目录，上级目录须存在")
    args = parser.parse_args()
    out = args.output_dir
    try:
        vertices, segments = read_plan(args.input)
        if out.exists() or out.is_symlink():
            raise ValueError(f"输出目录已存在：{out}")
        with TemporaryDirectory(dir=out.parent) as temp:
            stage = Path(temp)
            summary = write_plan(stage, vertices, segments)
            out.mkdir()
            published = []
            try:
                for name in ("walls.dxf", "preview.svg"):
                    target = out / name
                    with (stage / name).open("rb") as source, target.open("xb") as destination:
                        published.append(target)
                        shutil.copyfileobj(source, destination)
            except OSError:
                for target in published:
                    target.unlink()
                if not any(out.iterdir()):
                    out.rmdir()
                raise
        print(f"{out}  {summary}")
    except (OSError, ValueError, ArithmeticError) as exc:
        parser.exit(2, f"出图失败：{exc}\n")


if __name__ == "__main__":
    main()
