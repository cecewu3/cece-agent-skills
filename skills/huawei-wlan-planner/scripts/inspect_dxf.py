#!/usr/bin/env python3
"""Inventory one local DXF. Emit a bounded JSON summary to stdout."""

import argparse
from collections import Counter, defaultdict
import json
import math
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory


MAX_ROWS = 100
MAX_TEXT = 160
SAMPLE_TYPES = ("TEXT", "MTEXT", "ATTDEF", "ATTRIB")
INLINE_FONT = re.compile(r"\\\\|\\[fF]([^;{}]*);")


def clipped(text):
    return text if len(text) <= MAX_TEXT else text[:MAX_TEXT] + "…"


def table(rows):
    return {"total": len(rows), "omitted": max(0, len(rows) - MAX_ROWS), "items": rows[:MAX_ROWS]}


def vector(coords):
    return [v if math.isfinite(v) else None for v in coords]


def inspect(doc, sample_limit):
    layers, styles, insertions = Counter(), Counter(), Counter()
    inline_fonts = Counter()
    samples = defaultdict(list)
    sample_counts = Counter()
    blocks, layouts, xrefs = [], [], []
    layout_names = {layout.block_record.dxf.name: layout.name for layout in doc.layouts}

    def record_text(entity, owner, frame, instance=None):
        typ, dxf = entity.dxftype(), entity.dxf
        style = dxf.get("style", "Standard") or "Standard"
        styles[style.casefold()] += 1
        mtext = entity if typ == "MTEXT" else None
        if typ in ("ATTDEF", "ATTRIB") and entity.has_embedded_mtext_entity:
            mtext = entity.virtual_mtext_entity()
        if mtext is not None:
            for match in INLINE_FONT.finditer(mtext.text):
                control = match.group(1)
                if control:
                    family = control.split("|", 1)[0]
                    if family:
                        inline_fonts[family] += 1
        sample_counts[typ] += 1
        if len(samples[typ]) >= sample_limit:
            return
        text = mtext.plain_text(fast=False) if mtext is not None else entity.plain_text()
        item = {
            "handle": dxf.handle, "owner": clipped(owner), "frame": frame,
            "layer": clipped(dxf.layer), "style": clipped(style),
            "text": clipped(text), "text_truncated": len(text) > MAX_TEXT,
            "point": vector(dxf.insert), "point_system": "WCS" if typ == "MTEXT" else "OCS",
            "extrusion": vector(dxf.get("extrusion", (0, 0, 1))),
        }
        if typ != "MTEXT" and dxf.hasattr("align_point"):
            item["align_point"] = vector(dxf.align_point)
        if typ in ("ATTRIB", "ATTDEF"):
            item["tag"] = clipped(dxf.tag)
        if instance is not None:
            item.update(insert_handle=instance.dxf.handle, block=clipped(instance.dxf.name))
        samples[typ].append(item)

    for block in doc.blocks:
        layout_name = layout_names.get(block.name)
        frame = "block_definition" if layout_name is None else (
            "model_space" if block.block_record.is_modelspace else "paper_space")
        owner = layout_name or block.name
        count = 0
        for entity in block:
            count += 1
            typ = entity.dxftype()
            layers[entity.dxf.layer.casefold()] += 1
            if typ in SAMPLE_TYPES:
                record_text(entity, owner, frame)
            elif typ == "INSERT":
                insertions[entity.dxf.name.casefold()] += 1
                for attrib in entity.attribs:
                    layers[attrib.dxf.layer.casefold()] += 1
                    record_text(attrib, owner, frame, entity)
        row = {"name": clipped(owner), "entities": count}
        if layout_name is not None:
            row["frame"] = frame
            layouts.append(row)
        else:
            row["base_point"] = vector(block.block.dxf.base_point)
            blocks.append((block.name, row))
            if block.block.is_xref or block.block.is_xref_overlay:
                xrefs.append({"block": clipped(block.name),
                              "mode": "overlay" if block.block.is_xref_overlay else "attach",
                              "path_declared": clipped(block.block.dxf.get("xref_path", ""))})

    for name, row in blocks:
        row["direct_inserts"] = insertions[name.casefold()]
    style_rows = []
    for entry in doc.styles:
        name = entry.dxf.name
        style_rows.append({"name": clipped(name), "font": clipped(entry.dxf.font),
                           "bigfont": clipped(entry.dxf.bigfont),
                           "text_references": styles[name.casefold()]})
    declared = {s.dxf.name.casefold() for s in doc.styles}
    layer_rows = [{"name": clipped(layer.dxf.name), "off": layer.is_off(),
                   "frozen": layer.is_frozen(), "entities": layers[layer.dxf.name.casefold()]}
                  for layer in doc.layers]
    return {
        "dxf_version": doc.dxfversion, "insunits": int(doc.units),
        "layouts": table(layouts), "layers": table(layer_rows), "blocks": table([r for _, r in blocks]),
        "xref_declarations": table(xrefs),
        "text_styles": table(style_rows),
        "undeclared_styles": table([{"name": clipped(n), "text_references": styles[n]}
                                    for n in sorted(set(styles) - declared)]),
        "mtext_inline_fonts": table([{"name": clipped(n), "controls": c}
                                     for n, c in inline_fonts.most_common()]),
        "text_samples": {t: {"total": sample_counts[t], "omitted": sample_counts[t] - len(samples[t]),
                             "items": samples[t]} for t in SAMPLE_TYPES},
        "limits": {"table_rows": MAX_ROWS, "samples_per_type": sample_limit, "string_characters": MAX_TEXT}
    }


def main():
    from cli_output import configure_output

    configure_output()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--samples", type=int, default=6, help="每类文字实体样本数，0–30")
    args = parser.parse_args()
    if not 0 <= args.samples <= 30:
        parser.error("--samples 应在 0–30 之间")
    # ezdxf may populate a font cache on import; keep it out of project and user directories.
    sys.dont_write_bytecode = True
    with TemporaryDirectory(prefix="dxf-inventory-") as cache:
        os.environ["XDG_CACHE_HOME"] = cache
        try:
            import ezdxf
            from ezdxf import units
        except ImportError:
            parser.exit(2, "当前 Python 环境缺少 ezdxf，请使用已有该依赖的解释器。\n")
        try:
            data = inspect(ezdxf.readfile(args.input), args.samples)
            data["units_name"] = units.unit_name(data["insunits"])
            print(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2))
        except (OSError, ValueError, ezdxf.DXFError) as exc:
            parser.exit(2, f"DXF 盘点失败：{exc}\n")


if __name__ == "__main__":
    main()
