"""在指定解释器中用合成数据检查 WLAN Planner 技能的 Python 工具。"""

from importlib import import_module
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


TASK_KEYS = {
    "cad": ("ezdxf", "cad_helpers"), "issues": ("pillow", "issue_images"),
    "fonts": ("fonttools", "shx_helper"), "pdf": ("reportlab",),
    "export": ("export_helper", "node", "sheetjs", "xlrd"),
}


def row(key, status, detail):
    return {"key": key, "status": status, "detail": detail}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def make_cad(work):
    import ezdxf
    from inspect_dxf import inspect
    from make_floorplan import read_plan, write_plan

    path = work / "plan.json"
    path.write_text(json.dumps({"units": "m", "outline": [[0, 0], [2, 0], [2, 1], [0, 1]],
                                "exterior_material": "test", "walls": []}), encoding="utf-8")
    write_plan(work, *read_plan(path))
    report = inspect(ezdxf.readfile(work / "walls.dxf"), 0)
    require(report["insunits"] == 4 and any(x["frame"] == "model_space" and x["entities"] == 4
            for x in report["layouts"]["items"]), "回读的毫米单位或四条墙线不符")
    return "随包底图与盘点脚本已生成并重读 2 × 1 m 合成 DXF，核对了毫米单位和四条墙线"


def make_images(work):
    from PIL import Image
    from cad_issue_images import load_source, write_pair

    source = work / "drawing.png"
    with Image.new("RGB", (80, 64), (35, 80, 120)) as image:
        image.save(source)
    with load_source(source) as pixels:
        files = write_pair(pixels, "Q01", (12, 8, 52, 40), work / "issue")
    require(len(files) == 2, "未生成两张图")
    for path in files:
        with Image.open(path) as saved:
            saved.load()
            require(saved.format == "PNG" and (35, 80, 120) in saved.getdata(), "PNG 像素回读失败")
    return "随包截图工具已生成问题总览和裁图，均已重读 PNG 并找到合成原图像素"


def export_docx():
    from audit_export import audit
    from xml.etree.ElementTree import Element, SubElement, tostring

    doc = Element("w:document", {"xmlns:w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"})
    table = SubElement(SubElement(doc, "w:body"), "w:tbl")
    for values in (("材料名称", "材料类型", "材料数量"), ("AP", "SAMPLE", "2")):
        tr = SubElement(table, "w:tr")
        for value in values:
            cell = SubElement(tr, "w:tc")
            SubElement(SubElement(SubElement(cell, "w:p"), "w:r"), "w:t").text = value
    document = BytesIO()
    with ZipFile(document, "w") as package:
        package.writestr("word/document.xml", tostring(doc, encoding="utf-8"))
    data = BytesIO()
    with ZipFile(data, "w") as package:
        package.writestr("Probe_20000101000000000_网规报告.docx", document.getvalue())
    data.seek(0)
    result = audit(data)
    require(result["DOCX物料表"] == [{"材料名称": "AP", "材料类型": "SAMPLE", "材料数量": "2"}],
            "合成 DOCX 物料表回读不符")
    return "随包 ZIP 核对脚本已读出合成 DOCX 的物料型号及数量"


def xls_fixture():
    path = Path(__file__).with_name("fixtures") / "toolcheck.xls"
    data = path.read_bytes()
    require(data.startswith(bytes.fromhex("d0cf11e0a1b11ae1")), "随包 XLS 样本缺少 OLE 文件头")
    return data


def make_pdf():
    from reportlab.pdfgen.canvas import Canvas

    output = BytesIO()
    page = Canvas(output)
    page.drawString(20, 50, "WLAN probe")
    page.showPage()
    page.save()
    data = output.getvalue()
    require(data.startswith(b"%PDF-") and data.rstrip().endswith(b"%%EOF"), "PDF 文件边界不符")
    return "ReportLab 已生成单页合成 PDF 并检查文件头尾，尚未验证页面渲染"


def child(tasks, library):
    work = Path.cwd()
    results = {}

    def emit(key, status, detail):
        results[key] = status
        print(json.dumps(row(key, status, detail)), flush=True)

    def probe(key, func, *, missing=None, status="PASS"):
        try:
            detail = func()
        except ModuleNotFoundError as exc:
            emit(key, "MISSING" if missing == exc.name else "FAILED", f"无法加载模块 {exc.name}")
        except Exception as exc:
            emit(key, "FAILED", f"验证失败（{type(exc).__name__}）：{str(exc)[:220]}")
        else:
            emit(key, status, detail)

    emit("python", "PASS" if sys.version_info >= (3, 9) else "FAILED",
         f"已启动 Python {sys.version.split()[0]}，解释器 {sys.executable}")
    if sys.version_info < (3, 9):
        return
    for task, package, capability, helper, check in (
        ("cad", "ezdxf", "ezdxf", "cad_helpers", make_cad),
        ("issues", "PIL", "pillow", "issue_images", make_images),
    ):
        if task in tasks:
            probe(capability, lambda: f"已导入 {package} {import_module(package).__version__}",
                  missing=package, status="DETECTED")
            if results[capability] == "DETECTED":
                probe(helper, lambda: check(work))
            else:
                emit(helper, "UNTESTED", f"依赖 {package} 未通过导入检查")
    if "fonts" in tasks:
        def load_fonttools():
            from fontTools.ttLib import TTFont
            require(callable(TTFont), "缺少 TTFont 接口")
            return "已导入 fontTools.ttLib.TTFont，未检测实际字体文件或中文字形"

        def load_shx():
            from remap_dxf_font import remap
            require(callable(remap), "缺少替换入口")
            return "已加载随包 SHX 替换入口，未检测本机字体或 CAD 显示"

        probe("fonttools", load_fonttools, missing="fontTools", status="DETECTED")
        probe("shx_helper", load_shx, status="DETECTED")
    if "pdf" in tasks:
        probe("reportlab", make_pdf, missing="reportlab")
    if "export" in tasks:
        probe("export_helper", export_docx)
        node = shutil.which("node")
        if node:
            emit("node", "DETECTED", f"PATH 中找到 Node 命令：{node}")
        else:
            emit("node", "MISSING", "PATH 中找不到 Node 命令")
        if not library:
            emit("sheetjs", "UNTESTED", "未指定可信的本地 SheetJS 文件")
        elif not Path(library).is_file():
            emit("sheetjs", "MISSING", "显式指定的本地 SheetJS 文件不存在")
        elif not node:
            emit("sheetjs", "UNTESTED", "已选定本地 SheetJS 文件，因缺少 Node 命令未能试读")
        else:
            def test_sheetjs():
                from audit_export import sheetjs_tables
                tables = sheetjs_tables(xls_fixture(), Path(library))
                require(tables == [["Probe", [["channel"], [36]]]], "BIFF8 工作表或单元格值不符")
                return "显式指定的本地 SheetJS 已读取随包 BIFF8 样本，Probe 表 A1=channel、A2=36"
            probe("sheetjs", test_sheetjs)

        def test_xlrd():
            import xlrd
            book = xlrd.open_workbook(file_contents=xls_fixture())
            try:
                require(book.biff_version == 80 and book.sheet_names() == ["Probe"],
                        "BIFF8 版本或工作表名称不符")
                sheet = book.sheet_by_name("Probe")
                require(sheet.col_values(0) == ["channel", 36], "XLS 单元格值不符")
            finally:
                book.release_resources()
            return "xlrd 已独立读取随包 BIFF8 样本，Probe 表 A1=channel、A2=36"
        probe("xlrd", test_xlrd, missing="xlrd")


def _run_worker(command, work, env):
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="wlan-python-", dir=work) as scratch:
        child_env = dict(env, XDG_CACHE_HOME=scratch, MPLCONFIGDIR=scratch,
                         TEMP=scratch, TMP=scratch, TMPDIR=scratch, PYTHONUTF8="1")
        return subprocess.run(command, capture_output=True, timeout=45, cwd=scratch, env=child_env)


def _collect_rows(result, keys, by_key):
    for line in result.splitlines():
        try:
            item = json.loads(line)
        except (ValueError, UnicodeError):
            continue
        if isinstance(item, dict) and item.get("key") in keys and "detail" in item and "status" in item:
            by_key.setdefault(item["key"], item)


def check_python(executable, tasks, work, env, sheetjs=None):
    """在独立临时目录运行，保留 venv 的解释器路径和成功完成的逐项结果。"""
    keys = ["python"] + [key for task, group in TASK_KEYS.items() if task in tasks for key in group]
    executable = str(executable)
    if os.path.dirname(executable):
        executable = os.path.abspath(executable)
    else:
        executable = shutil.which(executable, path=env.get("PATH", "")) or executable
    worker = [executable, "-B", "-X", "utf8", str(Path(__file__).resolve()), "--worker"]
    library = os.path.abspath(sheetjs) if sheetjs else ""
    pending = set(tasks)
    by_key = {}
    failure = "FAILED"
    for attempt in range(2):
        reason = "解释器未完成该项检查"
        command = worker + [",".join(sorted(pending)), library if "sheetjs" not in by_key else ""]
        try:
            run = _run_worker(command, work, env)
        except subprocess.TimeoutExpired as exc:
            _collect_rows(exc.stdout or b"", keys, by_key)
            reason = "解释器或探测步骤超时"
            # Only retry unfinished task groups. Keep every reported result, including failures.
            pending = {task for task in pending if any(k not in by_key for k in TASK_KEYS[task])}
            if not pending or ("python" in by_key and by_key["python"]["status"] != "PASS"):
                break
            continue
        except FileNotFoundError:
            failure, reason = "MISSING", "找不到指定解释器或其启动所需文件"
        except OSError as exc:
            reason = f"无法运行探测（{type(exc).__name__}）"
        else:
            _collect_rows(run.stdout, keys, by_key)
            if run.returncode:
                reason = f"解释器未正常完成，退出码 {run.returncode}"
        break
    found = by_key.setdefault("python", row("python", failure, reason))
    found["path"] = executable
    if attempt:
        found["detail"] = f"{found['detail']}（首次探测超时，已重试一次）"
    if found["status"] != "PASS":
        reason = "所选 Python 解释器未通过启动或版本检查（需要 3.9+）"
    return [by_key.get(key, row(key, "UNTESTED", reason)) for key in keys]


if __name__ == "__main__" and len(sys.argv) == 4 and sys.argv[1] == "--worker":
    child(set(sys.argv[2].split(",")), sys.argv[3])
