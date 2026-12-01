"""只读核对单个华为 WLAN Planner 中文原生导出 ZIP。"""

import argparse
from collections import Counter
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import struct
import subprocess
import sys
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile


FILE = re.compile(r"(.+)_(\d{17})_(网规报告\.docx|物料清单\.xls)$")
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MAX_BYTES = 64 * 1024 * 1024


def read_member(archive, member):
    if archive.getinfo(member).file_size > MAX_BYTES:
        raise ValueError(f"成员超出 64 MiB 读取上限：{member}")
    return archive.read(member)


def docx_materials(data):
    with ZipFile(BytesIO(data)) as document:
        root = ET.fromstring(read_member(document, "word/document.xml"))
    results = []
    for table in root.iter(W + "tbl"):
        header = {}
        for row in table.findall(W + "tr"):
            cells = ["".join(t.text or "" for t in c.iter(W + "t")).strip()
                     for c in row.findall(W + "tc")]
            if {"材料名称", "材料类型", "材料数量"}.issubset(cells):
                header = {key: cells.index(key) for key in ("材料名称", "材料类型", "材料数量")}
            elif header and len(cells) > max(header.values()) and any(cells):
                results.append({key: cells[col] for key, col in header.items()})
    return results


def cell_text(value):
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def xls_tables(data, xlrd):
    book = xlrd.open_workbook(file_contents=data, on_demand=True)
    try:
        for sheet in book.sheets():
            yield sheet.name, (sheet.row_values(i) for i in range(sheet.nrows))
    finally:
        book.release_resources()


def sheetjs_tables(data, library):
    # An explicitly supplied local CommonJS build is loaded only by request.
    reader = """
const xlsx = require(process.argv[1]);
const data = require('node:fs').readFileSync(0);
const book = xlsx.read(data, {type:'buffer'});
const tables = book.SheetNames.map(name => [name, xlsx.utils.sheet_to_json(
  book.Sheets[name], {header:1, defval:'', blankrows:true}
)]);
process.stdout.write(JSON.stringify(tables));
"""
    process = subprocess.run(["node", "-e", reader, str(library.resolve(strict=True))],
                             input=data, capture_output=True, timeout=60)
    if process.returncode:
        raise ValueError("本地 SheetJS 解析失败，请核对库类型和 XLS 格式")
    return json.loads(process.stdout)


def summarize_xls(tables):
    bom, radios = [], []
    for sheet_name, rows in tables:
        cols = {}
        mode = ""
        floor = ap = model = ""
        # 合并单元格下方的空白行沿用所属 AP 与楼层。
        for index, row_values in enumerate(rows):
            cells = [cell_text(v) for v in row_values]
            if {"区域", "楼层", "物料型号", "物料类型", "数量"}.issubset(cells):
                cols = {v: i for i, v in enumerate(cells)}
                mode = "bom"
                continue
            if {"楼层", "AP名称", "AP型号", "射频类型", "频宽", "输出功率", "信道"}.issubset(cells):
                cols = {v: i for i, v in enumerate(cells)}
                mode = "radio"
                floor = ap = model = ""
                continue
            if mode and len(cells) <= max(cols.values()):
                cells.extend([""] * (max(cols.values()) + 1 - len(cells)))
            if mode == "bom" and cells[cols["区域"]] == cells[cols["楼层"]] == "汇总":
                bom.append({k: cells[cols[k]] for k in ("物料类型", "物料型号", "数量")})
            if mode != "radio":
                continue
            band = cells[cols["射频类型"]]
            if not band:
                continue
            floor = cells[cols["楼层"]] or floor
            if cells[cols["AP名称"]]:
                ap = cells[cols["AP名称"]]
                model = cells[cols["AP型号"]]
            radios.append({"工作表": sheet_name, "Excel行": index + 1, "楼层": floor,
                           "AP名称": ap, "AP型号": model,
                           **{k: cells[cols[k]] for k in ("射频类型", "频宽", "输出功率", "信道")}})
    counts = {}
    for row in radios:
        band = row["射频类型"]
        stats = counts.setdefault(band, {"信道行数": Counter(), "频宽行数": Counter(),
                                         "输出功率行数": Counter()})
        for key in ("信道", "频宽", "输出功率"):
            stats[key + "行数"][row[key] or "空白"] += 1
    return {"工程汇总物料": bom, "射频行数": len(radios),
            "按频段计数": counts, "射频记录": radios}


def parse_workbook(archive, name, sheetjs):
    data = read_member(archive, name)
    if not data.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
        raise ValueError("XLS 缺少此导出格式使用的 OLE 文件头")
    if sheetjs:
        tables = sheetjs_tables(data, sheetjs)
        return summarize_xls(tables), "本地 SheetJS"
    try:
        import xlrd
    except ImportError as exc:
        raise ValueError("当前 Python 缺少 xlrd，可用 --sheetjs 指定本地 SheetJS 库") from exc
    try:
        return summarize_xls(xls_tables(data, xlrd)), "xlrd"
    except xlrd.XLRDError as exc:
        raise ValueError("xlrd 无法读取此 XLS 文件") from exc


def image_labels(archive, parent):
    rows = []
    for entry in archive.infolist():
        path = PurePosixPath(entry.filename)
        if path.parent != parent / "images" or path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
            continue
        with archive.open(entry) as file:
            signature = file.read(8)
        label = path.stem.rsplit("_", 1)[-1]
        bands = re.findall(r"(?<![\d.])(2\.4|5|6)G(?:Hz)?", label, re.I)
        metric = next((m for m in ("系统规划图", "信干噪比", "场强") if m in label), None)
        fmt = "无法识别"
        if signature.startswith(b"\xff\xd8\xff"):
            fmt = "JPEG"
        elif signature == b"\x89PNG\r\n\x1a\n":
            fmt = "PNG"
        rows.append({"成员": entry.filename, "文件头": fmt, "文件名标注频段GHz": bands,
                     "文件名标注指标": metric})
    return rows


def audit(path, sheetjs=None):
    with ZipFile(path) as archive:
        files = {}
        projects = set()
        for name in archive.namelist():
            member = PurePosixPath(name)
            kind = next((suffix for suffix in ("网规报告.docx", "物料清单.xls")
                         if member.name.endswith(suffix)), None)
            if kind is None:
                continue
            match = FILE.fullmatch(member.name)
            if not match or kind in files:
                raise ValueError("报告或物料清单命名不符合已验证格式，或含同类重复文件")
            projects.add((member.parent, match.group(1)))
            files[kind] = name
        if len(projects) != 1:
            raise ValueError("请提供单个工程的原生导出 ZIP；未识别工程或发现多个工程")
        parent, project = projects.pop()
        result = {"输入": str(path), "工程名（来自导出文件名）": project, "来源": files}
        notes = []
        docname = files.get("网规报告.docx")
        if docname:
            try:
                result["DOCX物料表"] = docx_materials(read_member(archive, docname))
            except (OSError, KeyError, ValueError, BadZipFile, RuntimeError, ET.ParseError) as exc:
                notes.append(f"DOCX 读取失败：{exc}")
            else:
                if not result["DOCX物料表"]:
                    notes.append("DOCX 内未识别到中文物料表。")
        else:
            notes.append("没有网规报告 DOCX。")
        xlsname = files.get("物料清单.xls")
        if not xlsname:
            notes.append("没有物料清单 XLS，无法核对射频配置。")
        else:
            try:
                result["XLS"], result["XLS解析器"] = parse_workbook(archive, xlsname, sheetjs)
            except (OSError, ValueError, IndexError, KeyError, BadZipFile, RuntimeError,
                    EOFError, struct.error, subprocess.TimeoutExpired) as exc:
                notes.append(f"XLS 读取失败：{exc}")
        if "XLS" in result:
            if not result["XLS"]["工程汇总物料"]:
                notes.append("XLS 内未识别到工程级物料汇总行。")
            if not result["XLS"]["射频记录"]:
                notes.append("XLS 内未识别到射频设置行。")
        result["ZIP内图像"] = image_labels(archive, parent)
        if not result["ZIP内图像"]:
            notes.append("未发现与报告同目录的 images/ 中的 JPG 或 PNG。")
        elif any(image["文件头"] == "无法识别" for image in result["ZIP内图像"]):
            notes.append("图像成员中存在无法识别的文件头，需单独核实。")
        result["限制"] = notes
        result["读取状态"] = "PARTIAL" if notes else "已读取"
        result["指标判读范围"] = "文件名仅用于定位证据；覆盖、干扰和容量是否达标需另行核验。"
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip", type=Path, help="单个工程的原生 ZIP")
    parser.add_argument("--sheetjs", type=Path, metavar="FILE",
                        help="使用本机既有、可信的 SheetJS CommonJS 文件，由 node 读取 XLS")
    args = parser.parse_args()
    try:
        report = audit(args.zip, args.sheetjs)
    except (OSError, ValueError, KeyError, BadZipFile, ET.ParseError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print(f"无法核对：{exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["限制"] else 0


if __name__ == "__main__":
    sys.exit(main())
