#!/usr/bin/env python3
"""从同一张 CAD 栅格图生成带问题编号的总览与原分辨率局部图。"""

import argparse
from contextlib import suppress
from pathlib import Path
import re

from PIL import Image, ImageDraw, ImageFont, ImageOps


def load_source(path):
    with Image.open(path, formats=("PNG", "JPEG")) as original:
        width, height = original.size
        if width * height > 24_000_000 or max(width, height) > 16_384:
            raise ValueError("输入超过 2400 万像素或单边超过 16384 像素")
        if getattr(original, "n_frames", 1) != 1:
            raise ValueError("请导出需要核对的单页静态图像")
        with ImageOps.exif_transpose(original) as upright:
            pixels = Image.new("RGB", upright.size, "white")
            if "A" in upright.getbands() or "transparency" in upright.info:
                with upright.convert("RGBA") as rgba:
                    pixels.paste(rgba, (0, 0), rgba)
            else:
                pixels.paste(upright)
    return pixels


def labelled_view(pixels, title, margin):
    font_size = max(18, min(64, round(max(pixels.size) / 45)))
    font = ImageFont.load_default(size=font_size)
    left, top, right, bottom = font.getbbox(title)
    header = bottom - top + 2 * margin
    width = max(pixels.width, right - left) + 2 * margin
    view = Image.new("RGB", (width, header + pixels.height + margin), "white")
    view.paste(pixels, (margin, header))
    draw = ImageDraw.Draw(view)
    draw.text((margin - left, margin - top), title, font=font, fill="#172233")
    return view, (margin, header)


def make_views(source, issue, box):
    x0, y0, x1, y1 = box
    stroke = max(2, min(12, round(max(source.size) / 650)))
    margin = max(10, stroke + 4)
    overview, (dx, dy) = labelled_view(source, f"{issue}  /  OVERVIEW", margin)
    # Pillow draws the stroke inside its rectangle. Keep the crop pixels clear.
    outline = (dx + x0 - stroke, dy + y0 - stroke, dx + x1 + stroke - 1,
               dy + y1 + stroke - 1)
    ImageDraw.Draw(overview).rectangle(outline, outline="#e33e20", width=stroke)
    yield "overview", overview
    with source.crop(box) as crop:
        detail, _ = labelled_view(crop, f"{issue}  /  DETAIL", 10)
    yield "detail", detail


def write_pair(source, issue, box, output):
    x0, y0, x1, y1 = box
    if not (0 <= x0 < x1 <= source.width and 0 <= y0 < y1 <= source.height):
        raise ValueError(f"选框必须在 {source.width} × {source.height} 的图内，且具有正宽与正高")
    output.mkdir()
    created = []
    try:
        for kind, view in make_views(source, issue, box):
            name = output / f"{issue}-{kind}.png"
            with view, name.open("xb") as file:
                created.append(name)
                view.save(file, format="PNG")
    except BaseException:
        for name in created:
            name.unlink(missing_ok=True)
        with suppress(OSError):
            output.rmdir()
        raise
    return created


def main():
    from cli_output import configure_output

    configure_output()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="单页 CAD 截图或核对过的出图 PNG/JPEG")
    parser.add_argument("output", type=Path, help="全新输出目录，上一级目录须已存在")
    parser.add_argument("--issue", required=True, help="问题编号，如 Q01")
    parser.add_argument("--box", required=True, type=int, nargs=4,
                        metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"),
                        help="正向显示原图的像素边界，左上包含，右下排除")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,31}", args.issue):
        parser.error("编号须以英文字母或数字开头，仅可用字母、数字、下划线及连字符，共 1–32 位")
    try:
        with load_source(args.source) as source:
            paths = write_pair(source, args.issue, tuple(args.box), args.output)
    except FileExistsError:
        parser.exit(2, f"输出位置已存在，请另选新目录：{args.output}\n")
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        parser.exit(2, f"{error}\n")
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()
