"""Offline DWG capability probes with a two-line synthetic DXF in a temporary directory."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


LINES = (("OUTER", (0, 0, 0), (12000, 0, 0)), ("INNER", (6000, 0, 0), (6000, 8000, 0)))
REFERENCE_DWG = Path(__file__).resolve().parent / "fixtures" / "toolcheck.dwg"
REFERENCE_SHA256 = "036047b01cb6140f8cf9e7ff926ec28635ad131e0a2c1b6e2581de7a6184a856"
PROBE_ERRORS = (OSError, ValueError, KeyError, IndexError, TypeError, subprocess.TimeoutExpired)


def fixture(path):
    tags = []

    def section(name, contents):
        tags.extend([(0, "SECTION"), (2, name), *contents, (0, "ENDSEC")])

    def table(name, handle, rows):
        return [(0, "TABLE"), (2, name), (5, handle), (330, "0"), (100, "AcDbSymbolTable"),
                (70, len(rows)), *(tag for row in rows for tag in row), (0, "ENDTAB")]

    def record(kind, handle, owner, subclass, contents):
        return [(0, kind), (5, handle), (330, owner), (100, "AcDbSymbolTableRecord"),
                (100, subclass), *contents]

    section("HEADER", [(9, "$ACADVER"), (1, "AC1015"), (9, "$HANDSEED"), (5, "50"),
                       (9, "$INSUNITS"), (70, 4)])
    layers = [record("LAYER", format(0x20 + i, "X"), "1", "AcDbLayerTableRecord",
                     [(2, name), (70, 0), (62, 7), (6, "Continuous")])
              for i, name in enumerate(("0", "OUTER", "INNER"))]
    ltypes = [record("LTYPE", format(0x24 + i, "X"), "2", "AcDbLinetypeTableRecord",
                     [(2, name), (70, 0), (3, ""), (72, 65), (73, 0), (40, 0)])
              for i, name in enumerate(("ByBlock", "ByLayer", "Continuous"))]
    records, blocks = [], []
    for name, owner, start, end in (("*Model_Space", "1F", "18", "19"), ("*Paper_Space", "1B", "1C", "1D")):
        records.append(record("BLOCK_RECORD", owner, "9", "AcDbBlockTableRecord", [(2, name)]))
        blocks.extend([(0, "BLOCK"), (5, start), (330, owner), (100, "AcDbEntity"), (8, "0"),
                       (100, "AcDbBlockBegin"), (2, name), (70, 0), (10, 0), (20, 0), (30, 0),
                       (3, name), (1, ""), (0, "ENDBLK"), (5, end), (330, owner),
                       (100, "AcDbEntity"), (8, "0"), (100, "AcDbBlockEnd")])
    section("TABLES", table("LTYPE", "2", ltypes) + table("LAYER", "1", layers) +
            table("BLOCK_RECORD", "9", records))
    section("BLOCKS", blocks)
    entities = []
    for i, (layer, a, b) in enumerate(LINES):
        entities.extend([(0, "LINE"), (5, format(0x40 + i, "X")), (330, "1F"), (100, "AcDbEntity"),
                         (8, layer), (100, "AcDbLine"), (10, a[0]), (20, a[1]), (30, a[2]),
                         (11, b[0]), (21, b[1]), (31, b[2])])
    section("ENTITIES", entities)
    tags.append((0, "EOF"))
    path.write_text("".join(f"{code}\n{value}\n" for code, value in tags), encoding="ascii")


def geometry(lines):
    return Counter((layer, tuple(sorted((tuple(a), tuple(b))))) for layer, a, b in lines)


def check_json(raw):
    doc = json.loads(raw)
    objects = doc["OBJECTS"]
    layers = {obj["handle"][-1]: obj["name"] for obj in objects if obj.get("object") == "LAYER"}
    lines = [(layers[obj["layer"][-1]], obj["start"], obj["end"]) for obj in objects
             if obj.get("entity") == "LINE"]
    return doc["HEADER"].get("INSUNITS") == 4 and geometry(lines) == geometry(LINES)


def check_dxf(path):
    # Only our ASCII fixture uses this small reader; customer files need a full DXF parser.
    txt = path.read_bytes().decode("ascii").splitlines()
    if len(txt) % 2:
        return False
    pairs = [(int(code), value.strip()) for code, value in zip(txt[::2], txt[1::2])]
    units = None
    section = None
    lines = []
    for i, pair in enumerate(pairs):
        if pair == (0, "SECTION"):
            section = pairs[i + 1][1]
        elif pair == (0, "ENDSEC"):
            section = None
        elif section == "HEADER" and pair == (9, "$INSUNITS"):
            units = pairs[i + 1]
        elif section == "ENTITIES" and pair == (0, "LINE"):
            fields = {}
            j = i + 1
            while j < len(pairs) and pairs[j][0]:
                code, value = pairs[j]
                fields[code] = value
                j += 1
            a = (float(fields[10]), float(fields[20]), float(fields.get(30, 0)))
            b = (float(fields[11]), float(fields[21]), float(fields.get(31, 0)))
            lines.append((fields[8], a, b))
    return units == (70, "4") and geometry(lines) == geometry(LINES)


def command(exe, args, folder, env):
    result = subprocess.run([exe, *args], cwd=folder, env=env, stdin=subprocess.DEVNULL,
                            capture_output=True, timeout=20)
    if result.returncode:
        raise ValueError(f"工具退出码 {result.returncode}，请在同一运行环境检查命令与动态库加载")
    return result.stdout


def read_geometry(name, exe, dwg, folder, env):
    if name == "dwgread":
        valid = check_json(command(exe, ["-O", "JSON", str(dwg)], folder, env))
    else:
        with TemporaryDirectory(dir=folder) as tmp:
            back = Path(tmp) / "back.dxf"
            command(exe, ["-o", str(back), str(dwg)], folder, env)
            valid = check_dxf(back)
    if not valid:
        raise ValueError("单位、图层或墙端点与已知测试几何不符")


def is_gui_candidate(path):
    if path.suffix.lower() == ".app":
        name = path.stem.lower()
        return (re.fullmatch(r"(?:autocad(?: lt)?|bricscad|odafileconverter)(?:[ _-]v?\d[\w.-]*)?", name)
                is not None and (path / "Contents" / "Info.plist").is_file()
                and (path / "Contents" / "MacOS").is_dir())
    name = path.name.lower().removesuffix(".exe")
    return name in {"acad", "autocad", "bricscad", "odafileconverter"} and path.is_file() and os.access(path, os.X_OK)


def gui_candidates(env):
    candidates = []
    if sys.platform == "darwin":
        for root in (Path("/Applications"), Path.home() / "Applications"):
            for pat in ("AutoCAD*.app", "Autodesk/AutoCAD*/AutoCAD*.app", "BricsCAD*.app",
                        "Bricsys*/BricsCAD*.app", "ODAFileConverter*.app", "ODAFileConverter*/*.app"):
                candidates.extend(root.glob(pat))
    elif os.name == "nt":
        for loc in ("ProgramFiles", "ProgramFiles(x86)"):
            if env.get(loc):
                root = Path(env[loc])
                for pat in ("Autodesk/AutoCAD*/acad.exe", "Bricsys/BricsCAD*/bricscad.exe",
                            "ODA/ODAFileConverter*/ODAFileConverter.exe"):
                    candidates.extend(root.glob(pat))
    elif sys.platform.startswith("linux"):
        for pat in ("bricscad*/bricscad", "bricsys/bricscad*/bricscad", "ODA*/ODAFileConverter*/ODAFileConverter"):
            candidates.extend(Path("/opt").glob(pat))
    for name in ("acad", "bricscad", "ODAFileConverter"):
        match = shutil.which(name, path=env.get("PATH", ""))
        if match:
            candidates.append(Path(match))
    return [p for p in dict.fromkeys(candidates) if is_gui_candidate(p)]


def check_cad(tasks, work, env, cad_app=None):
    if "dwg" not in tasks:
        return []
    results = []
    tools = {n: shutil.which(n, path=env.get("PATH", "")) for n in ("dxf2dwg", "dwgread", "dwg2dxf")}

    def record(name, status, detail):
        row = {"key": name, "status": status, "detail": detail}
        if tools.get(name):
            row["path"] = tools[name]
        results.append(row)
        return row

    with TemporaryDirectory(prefix="dwg-", dir=work) as temp:
        folder = Path(temp).resolve()
        source, dwg = folder / "source.dxf", folder / "check.dwg"
        try:
            reference_issue = "" if hashlib.sha256(REFERENCE_DWG.read_bytes()).hexdigest() == REFERENCE_SHA256 else "随附只读样本校验不一致"
        except OSError:
            reference_issue = "随附只读样本缺失或不可读"
        generated = False
        if tools["dxf2dwg"]:
            try:
                fixture(source)
                command(tools["dxf2dwg"], ["--as", "r2000", "-o", str(dwg), str(source)], folder, env)
                with dwg.open("rb") as f:
                    if f.read(6) != b"AC1015" or dwg.stat().st_size < 128:
                        raise ValueError("未生成可识别的 R2000 DWG")
                generated = True
                writer = record("dxf2dwg", "DETECTED", "已输出 R2000 DWG 容器，墙线几何尚未证实")
            except PROBE_ERRORS as exc:
                record("dxf2dwg", "FAILED", f"测试 DXF 转 DWG 失败：{exc}")
        else:
            record("dxf2dwg", "MISSING", "当前搜索路径未发现 DXF 转 DWG 工具")
        for name in ("dwgread", "dwg2dxf"):
            exe = tools[name]
            if not exe:
                record(name, "MISSING", "当前搜索路径未发现此工具")
                continue
            new_issue = ""
            if generated:
                try:
                    read_geometry(name, exe, dwg, folder, env)
                    record(name, "PASS", "本次生成的 DWG 已读回毫米单位及 12 m、8 m 两层线段的正确端点")
                    writer.update(status="PASS", detail="已从本次输出的 R2000 DWG 核对单位、图层与端点")
                    continue
                except PROBE_ERRORS as exc:
                    new_issue = f"本次写出文件回读失败（{exc}）"
            if reference_issue:
                try:
                    command(exe, ["--version"], folder, env)
                    record(name, "DETECTED", f"版本探测可运行。{reference_issue}。{new_issue or '几何读取待验证'}")
                except PROBE_ERRORS as exc:
                    record(name, "FAILED", f"{reference_issue}。工具探测失败：{exc}")
                continue
            try:
                read_geometry(name, exe, REFERENCE_DWG, folder, env)
                record(name, "PASS", "随附只读 DWG 的毫米单位、两层和 12 m、8 m 线段端点匹配。" + new_issue)
                if generated and writer["status"] != "PASS":
                    writer.update(status="FAILED", detail=f"{name} 可读标准样本，但本次写出的 DWG 未通过该工具的几何回读")
            except PROBE_ERRORS as exc:
                record(name, "FAILED", f"随附只读 DWG 验证失败：{exc}。{new_issue}")
    if reference_issue and not any(reference_issue in r["detail"] for r in results):
        next(r for r in results if r["key"] == "dwgread")["detail"] += f"。{reference_issue}"
    if cad_app:
        selected = Path(cad_app).expanduser()
        if not is_gui_candidate(selected):
            record("cad_app", "FAILED", "显式 --cad-app 路径不存在、不可用或名称未能识别为支持的 CAD 应用")["path"] = str(selected)
            return results
        found = [selected]
    else:
        found = gui_candidates(env)
    if found:
        text = "，".join(str(p) for p in found[:5])
        message = f"发现候选：{text}。未启动，授权和原生显示待验证"
        if any("odafileconverter" in p.name.lower() for p in found):
            message += "。ODA File Converter 是格式转换器"
        record("cad_app", "DETECTED", message)["path"] = str(found[0])
    else:
        record("cad_app", "MISSING", "指定位置、常见应用位置和可执行搜索路径均未发现已知候选")
    return results
