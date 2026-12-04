"""只读核对单工程 WLAN Planner 导出包，列出未知模板中可定位的文件。"""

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
STAMPED = re.compile(r"(.+)_(\d{17})_(.+)")
PLANNER = re.compile(r"\bWLAN[\s_-]*(?:Planner|Planning)\b|网规报告", re.I)
RADIO_IMAGE = re.compile(r"\b(?:RSSI|SINR)\b|场强|信干噪比|(?:2\.4|5|6)\s*GHz", re.I)
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MAX_BYTES = 64 * 1024 * 1024


def read_member(archive, member):
    if archive.getinfo(member).file_size > MAX_BYTES:
        raise ValueError(f"成员超出 64 MiB 读取上限：{member}")
    return archive.read(member)


def add_header(headers, location, row, values, marked=False):
    if row is None or len(headers) >= 16:
        return
    # An unmarked row is only a candidate. Never scan data rows for likely labels.
    if not marked:
        populated = [v for v in values if v is not None and str(v).strip()]
        if not populated or any(not isinstance(v, str) or re.fullmatch(r"[+-]?\d+(?:[.,]\d+)?%?", v.strip())
                                for v in populated):
            return
    cells = ["" if v is None else str(v) for v in values[:24]]
    headers.append({**location, "行": row, "依据": "DOCX 表头标记" if marked else "首个非空行（候选）",
                    "原始单元格": [s[:120] for s in cells],
                    "已截断": len(values) > 24 or any(len(s) > 120 for s in cells)})


def docx_materials(data, headers):
    with ZipFile(BytesIO(data)) as document:
        root = ET.fromstring(read_member(document, "word/document.xml"))
    results = []
    for number, table in enumerate(root.iter(W + "tbl"), 1):
        header = {}
        first, raw, marked = None, [], False
        for index, row in enumerate(table.findall(W + "tr"), 1):
            values = ["".join(t.text or "" for t in c.iter(W + "t")) for c in row.findall(W + "tc")]
            cells = [v.strip() for v in values]
            marker = row.find(W + "trPr/" + W + "tblHeader")
            is_header = marker is not None and marker.get(W + "val", "1") not in {"0", "false", "off"}
            if any(cells) and (first is None or (is_header and not marked)):
                first, raw, marked = index, values, is_header
            if {"材料名称", "材料类型", "材料数量"}.issubset(cells):
                header = {key: cells.index(key) for key in ("材料名称", "材料类型", "材料数量")}
            elif header and len(cells) > max(header.values()) and any(cells):
                results.append({key: cells[col] for key, col in header.items()})
        if not header:
            add_header(headers, {"DOCX表": number}, first, raw, marked)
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


def summarize_xls(tables, headers):
    bom, radios = [], []
    for sheet_name, rows in tables:
        cols = {}
        mode = ""
        first, raw = None, []
        floor = ap = model = ""
        # 合并单元格下方的空白行沿用所属 AP 与楼层。
        for index, row_values in enumerate(rows):
            cells = [cell_text(v) for v in row_values]
            if first is None and any(v is not None and str(v).strip() for v in row_values):
                first, raw = index + 1, row_values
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
        if not mode:
            add_header(headers, {"工作表": sheet_name}, first, raw)
    counts = {}
    for row in radios:
        band = row["射频类型"]
        stats = counts.setdefault(band, {"信道行数": Counter(), "频宽行数": Counter(),
                                         "输出功率行数": Counter()})
        for key in ("信道", "频宽", "输出功率"):
            stats[key + "行数"][row[key] or "空白"] += 1
    return {"工程汇总物料": bom, "射频行数": len(radios),
            "按频段计数": counts, "射频记录": radios}


def parse_workbook(archive, name, sheetjs, headers):
    data = read_member(archive, name)
    is_xlsx = PurePosixPath(name).suffix.lower() == ".xlsx"
    if is_xlsx:
        with ZipFile(BytesIO(data)) as workbook:
            if "xl/workbook.xml" not in workbook.namelist():
                raise ValueError("XLSX 缺少工作簿清单")
            if sum(entry.file_size for entry in workbook.infolist()) > MAX_BYTES:
                raise ValueError("XLSX 展开后超过 64 MiB 读取上限")
    if not is_xlsx and not data.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
        raise ValueError("XLS 缺少此导出格式使用的 OLE 文件头")
    if sheetjs:
        tables = sheetjs_tables(data, sheetjs)
        return summarize_xls(tables, headers), "本地 SheetJS"
    if is_xlsx:
        try:
            from openpyxl import load_workbook
        except ImportError as exc:
            raise ValueError("XLSX 表头需本地 openpyxl 或显式指定 SheetJS") from exc
        book = load_workbook(BytesIO(data), read_only=True, data_only=True, keep_links=False)
        try:
            for sheet in book.worksheets[:16]:
                rows = sheet.iter_rows(max_row=32, max_col=min(25, sheet.max_column or 25), values_only=True)
                for number, row in enumerate(rows, 1):
                    if any(v is not None and str(v).strip() for v in row):
                        add_header(headers, {"工作表": sheet.title}, number, row)
                        break
        finally:
            book.close()
        return {}, "openpyxl"
    try:
        import xlrd
    except ImportError as exc:
        raise ValueError("当前 Python 缺少 xlrd，可用 --sheetjs 指定本地 SheetJS 库") from exc
    try:
        return summarize_xls(xls_tables(data, xlrd), headers), "xlrd"
    except xlrd.XLRDError as exc:
        raise ValueError("xlrd 无法读取此 XLS 文件") from exc


def image_labels(archive, parent, inventory_only=False):
    rows = []
    for entry in archive.infolist():
        path = PurePosixPath(entry.filename)
        if entry.is_dir() or path.name.startswith("._") or path.suffix.lower() not in IMAGE_EXTENSIONS:
            continue
        if inventory_only:
            if parent not in path.parents:
                continue
        elif path.parent != parent / "images":
            continue
        try:
            with archive.open(entry) as file:
                signature = file.read(8)
        except (OSError, BadZipFile, RuntimeError):
            signature = b""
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


def docx_mentions_planner(archive, name):
    try:
        with ZipFile(BytesIO(read_member(archive, name))) as document:
            root = ET.fromstring(read_member(document, "word/document.xml"))
    except (OSError, KeyError, ValueError, BadZipFile, RuntimeError, ET.ParseError):
        return False
    return any(PLANNER.search("".join(t.text or "" for t in p.iter(W + "t")))
               for p in root.iter(W + "p"))


def identify_export(archive, names, inventory_only):
    members = {PurePosixPath(name): name for name in names}
    if len(members) != len(names):
        raise ValueError("ZIP 内有同路径重名文件，请核对原始导出包")
    documents = [p for p in members if not p.name.startswith("._") and p.suffix.lower() in {".docx", ".xls", ".xlsx"}]
    if not documents:
        raise ValueError("未找到 DOCX 或 XLS/XLSX 候选文件，无法识别 Planner 导出包")
    known = {m.group(3): members[p] for p in documents if (m := FILE.fullmatch(p.name))}
    if known:
        # A verified export can include unrelated Office attachments.
        folders = {PurePosixPath(name).parent for name in known.values()}
        missing = {".xls", ".xlsx"} if "物料清单.xls" not in known else set()
        if "网规报告.docx" not in known:
            missing.add(".docx")
        documents = [p for p in documents if STAMPED.fullmatch(p.name)
                     or PLANNER.search(p.stem.replace("_", " "))
                     or p.name.endswith(("网规报告.docx", "物料清单.xls"))
                     or (p.parent in folders and p.suffix.lower() in missing)]
    reports = [p for p in documents if p.suffix.lower() == ".docx"]
    workbooks = [p for p in documents if p.suffix.lower() != ".docx"]
    parents = {p.parent for p in documents}
    projects = {m.group(1) for p in documents if (m := STAMPED.fullmatch(p.name))}
    if len(parents) != 1 or len(reports) > 1 or len(workbooks) > 1 or len(projects) > 1:
        raise ValueError("含多个工程或重复的报告、物料清单，请分别提供单工程原始 ZIP")
    parent = parents.pop()
    project = next(iter(projects), None)
    candidates = {"网规报告.docx": members[reports[0]] if reports else None,
                  "物料清单.xls": members[workbooks[0]] if workbooks else None}
    if len(known) == len(documents):
        return parent, project, known, candidates, False

    # Generic office and image files alone do not identify a Planner export.
    named = any(PLANNER.search(p.stem.replace("_", " ")) for p in documents)
    radio_images = any(p.suffix.lower() in IMAGE_EXTENSIONS and parent in p.parents
                       and RADIO_IMAGE.search(p.stem.replace("_", " ")) for p in members)
    native_layout = project and all(STAMPED.fullmatch(p.name) for p in documents) and radio_images
    planning_report = any(m.group(3).casefold() == "planning report.docx"
                          for p in reports if (m := STAMPED.fullmatch(p.name)))
    if not (inventory_only or known or named or native_layout or planning_report
            or (reports and docx_mentions_planner(archive, members[reports[0]]))):
        raise ValueError("未识别 Planner 导出包。确认来源后可用 --inventory-only 仅列文件清单")
    return parent, project, known, candidates, True


def compare_export_timestamps(candidates):
    def evidence(member):
        match = STAMPED.fullmatch(PurePosixPath(member).name) if member else None
        return {"成员": member, "文件名时间戳": match.group(2) if match else None}

    report = evidence(candidates["网规报告.docx"])
    workbook = evidence(candidates["物料清单.xls"])
    status = "未知"
    if report["文件名时间戳"] and workbook["文件名时间戳"]:
        status = "文件名时间戳一致" if report["文件名时间戳"] == workbook["文件名时间戳"] else "待复核"
    return {"状态": status, "网规报告": report, "物料清单": workbook}


def audit(path, sheetjs=None, inventory_only=False):
    with ZipFile(path) as archive:
        names = [entry.filename for entry in archive.infolist() if not entry.is_dir()]
        parent, project, files, candidates, unknown = identify_export(archive, names, inventory_only)
        images = image_labels(archive, parent, unknown or inventory_only)
        result = {"输入": str(path), "工程名（来自导出文件名）": project, "来源": files,
                  "ZIP成员": names, "ZIP内图像": images,
                  "导出批次核对": compare_export_timestamps(candidates), "工程验收状态": "待核验",
                  "指标判读范围": "文件名仅用于定位证据；覆盖、干扰和容量是否达标需另行核验。"}
        notes = []
        if inventory_only:
            result.update(读取状态="PARTIAL", 限制=["仅盘点文件及图片。请人工核对导出来源、工程归属、原始表头和图例。"])
            return result
        if unknown:
            notes.append("导出命名模板未完全识别。请先核对候选文件的工程归属、原始表头和图例。")
        pending = {}
        docname = candidates["网规报告.docx"]
        if docname:
            headers = []
            try:
                materials = docx_materials(read_member(archive, docname), headers)
                if docname == files.get("网规报告.docx"):
                    result["DOCX物料表"] = materials
            except (OSError, KeyError, ValueError, BadZipFile, RuntimeError, ET.ParseError) as exc:
                notes.append(f"DOCX 读取失败：{exc}")
            else:
                if not materials:
                    notes.append("DOCX 内未识别到中文物料表。")
            if headers:
                pending[docname] = headers
        else:
            notes.append("没有网规报告 DOCX。")
        xlsname = candidates["物料清单.xls"]
        if not xlsname:
            notes.append("没有物料清单 XLS，无法核对射频配置。")
        else:
            headers = []
            try:
                summary, reader = parse_workbook(archive, xlsname, sheetjs, headers)
                if xlsname == files.get("物料清单.xls"):
                    result["XLS"], result["XLS解析器"] = summary, reader
            except (OSError, ValueError, IndexError, KeyError, BadZipFile, RuntimeError,
                    EOFError, SyntaxError, struct.error, subprocess.TimeoutExpired) as exc:
                notes.append(f"XLS 读取失败：{exc}")
            if headers:
                pending[xlsname] = headers
        if pending:
            result["待核对表头"] = pending
        if "XLS" in result:
            if not result["XLS"]["工程汇总物料"]:
                notes.append("XLS 内未识别到工程级物料汇总行。")
            if not result["XLS"]["射频记录"]:
                notes.append("XLS 内未识别到射频设置行。")
        if not images:
            notes.append("在图像搜索范围内未发现 JPG 或 PNG。")
        elif any(image["文件头"] == "无法识别" for image in images):
            notes.append("图像成员中存在无法识别的文件头，需单独核实。")
        result["限制"] = notes
        result["读取状态"] = "PARTIAL" if notes else "已读取"
        return result


def main():
    from cli_output import configure_output

    configure_output()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip", type=Path, help="单个工程的原生 ZIP")
    parser.add_argument("--inventory-only", action="store_true", help="仅列文件和图像，手动核对来源及模板")
    parser.add_argument("--sheetjs", type=Path, metavar="FILE",
                        help="使用本机既有、可信的 SheetJS CommonJS 文件，由 node 读取 XLS")
    args = parser.parse_args()
    try:
        report = audit(args.zip, args.sheetjs, args.inventory_only)
    except (OSError, ValueError, KeyError, BadZipFile, ET.ParseError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print(f"无法核对：{exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["限制"] else 0


if __name__ == "__main__":
    sys.exit(main())
