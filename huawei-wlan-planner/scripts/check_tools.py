#!/usr/bin/env python3
"""Offline capability checks for the workflows in huawei-wlan-planner."""

import argparse
import json
import os
from pathlib import Path
import platform
import shutil
import sys
from tempfile import TemporaryDirectory

# Avoid leaving __pycache__ in the unpacked skill on first use.
sys.dont_write_bytecode = True

from toolcheck_cad import check_cad
from toolcheck_pdf import check_pdf
from toolcheck_python import check_python


TASKS = {
    "dwg": "DWG 读取与转换",
    "cad": "DXF 盘点与草图出图",
    "fonts": "文字样式与字体处理",
    "issues": "客户疑点截图",
    "pdf": "PDF 生成、渲染与文字提取",
    "export": "Planner 原生 ZIP 与 XLS 核对",
    "planner": "浏览器与在线 Planner",
}


def interpreters(requested, env):
    if requested:
        candidates = requested
    else:
        candidates = [sys.executable]
        if env.get("VIRTUAL_ENV"):
            binary = "Scripts/python.exe" if os.name == "nt" else "bin/python"
            active = Path(env["VIRTUAL_ENV"]) / binary
            if active.is_file():
                candidates.append(str(active))
    result = []
    seen = set()
    for candidate in candidates:
        # Preserve the venv path. realpath() can silently switch to base Python.
        path = shutil.which(candidate, path=env["PATH"]) or candidate
        if Path(path).is_file():
            path = os.path.abspath(path)
        key = os.path.normcase(path)
        if key not in seen:
            result.append(path)
            seen.add(key)
    return result


def planner_checks(env):
    path = shutil.which("ego-browser", path=env["PATH"])
    browser = {"key": "ego_browser", "status": "DETECTED" if path else "MISSING",
               "detail": "找到 ego-browser 命令入口。" if path else "在当前搜索路径中未找到 ego-browser。"}
    if path:
        browser["path"] = path
    return [browser, {"key": "planner_session", "status": "UNTESTED",
                      "detail": "在线任务开始时，用用户指定或已连接的浏览器核对登录、目标工程和楼层权限。"}]


def next_steps(tasks, rows):
    passed = {row["key"] for row in rows if row["status"] == "PASS"}
    steps = {}
    if "dwg" in tasks:
        if "dwg2dxf" in passed or "dwgread" in passed:
            steps["dwg"] = "用通过的读取或转换路径盘点原图，在真实工程内复核比例、外参和墙线。"
        else:
            steps["dwg"] = "可用现有原生 CAD 读取 DWG 或另存 DXF；另装位置可通过 --bin-dir 指定后复检。"
    if "cad" in tasks:
        steps["cad"] = ("采用 cad_helpers 为 PASS 的解释器处理 DXF。"
                        if "cad_helpers" in passed else "使用已有 CAD 出图，或用具备 ezdxf 的解释器复检。")
    if "fonts" in tasks:
        steps["fonts"] = "在原图核对样式、实际字体文件与字符。SHX 工具就绪也须另验 CAD 中的字形和换行。"
    if "issues" in tasks:
        steps["issues"] = ("采用 issue_images 为 PASS 的解释器生成定位图与局部图。"
                           if "issue_images" in passed else "可在现有 CAD 或图像工具截取并标注；有 Pillow 的环境可单独复检。")
    if "pdf" in tasks:
        steps["pdf"] = ("可用 pdftoppm 栅格化现有 PDF 并查看实际页面。"
                        if "pdftoppm" in passed else "已有 PDF 可用系统查看器按页核对并截图。")
        if "reportlab" not in passed:
            steps["pdf"] += " 需要出确认单时也可以从现有文档工具打印为 PDF。"
    if "export" in tasks:
        steps["export"] = ("核对 ZIP 和逐台射频表时，采用各项已验证的读取路径。"
                           if {"xlrd", "sheetjs"} & passed else
                           "已有标准库路径可先读取 ZIP、DOCX 和图片清单；旧式 XLS 请用可用表格软件或已验证的读取器核对。")
        if "export_helper" not in passed:
            steps["export"] = "使用现有解压与办公软件核对原厂包，并按报告中的错误定位脚本运行环境。"
    if "planner" in tasks:
        steps["planner"] = "按已有授权使用可用浏览器；仅做本地 CAD 或报告核对时可跳过在线环节。"
    return steps


def collect(args):
    selected = set(args.task or TASKS)
    env = os.environ.copy()
    directories = [str(p.expanduser().absolute()) for p in args.bin_dir]
    env["PATH"] = os.pathsep.join(directories + [env.get("PATH", os.defpath)])
    env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    groups = []
    with TemporaryDirectory(prefix="wlan-toolcheck-") as directory:
        temp = Path(directory)
        env["XDG_CACHE_HOME"] = str(temp / "cache")
        env["MPLCONFIGDIR"] = str(temp / "mpl")
        python_tasks = selected & {"cad", "fonts", "issues", "export", "pdf"}
        if python_tasks:
            for index, executable in enumerate(interpreters(args.python, env)):
                work = temp / ("python-" + str(index))
                work.mkdir()
                rows = check_python(executable, python_tasks, work, env, args.sheetjs)
                groups.append({"name": executable, "checks": rows})
        system = []
        if "dwg" in selected:
            work = temp / "dwg"
            work.mkdir()
            system.extend(check_cad(selected, work, env, args.cad_app))
        if "pdf" in selected:
            work = temp / "pdf"
            work.mkdir()
            system.extend(check_pdf(work, env))
        if "planner" in selected:
            system.extend(planner_checks(env))
        if system:
            groups.append({"name": "本地工具", "checks": system})
    all_rows = [row for group in groups for row in group["checks"]]
    return {"platform": platform.system(), "tasks": [t for t in TASKS if t in selected],
            "groups": groups, "next_steps": next_steps(selected, all_rows)}


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    parser = argparse.ArgumentParser(description="离线检查无线网规的本地可用工具。默认检查所有工作项。")
    parser.add_argument("--task", choices=TASKS, action="append", help="可重复；仅检查选中的步骤")
    parser.add_argument("--python", action="append", metavar="EXE", help="选用指定的可信解释器，可重复")
    parser.add_argument("--bin-dir", type=Path, action="append", default=[], metavar="DIR",
                        help="仅在本次检测中优先搜索该可信工具目录，可重复")
    parser.add_argument("--cad-app", type=Path, metavar="PATH", help="额外检查指定 CAD 应用所在路径")
    parser.add_argument("--sheetjs", type=Path, metavar="FILE", help="在 export 检测中试用指定的可信本地 SheetJS 库")
    parser.add_argument("--format", choices=("text", "json"), default="text", help="输出格式")
    args = parser.parse_args()
    if sys.version_info < (3, 9):
        parser.exit(2, "请用 Python 3.9 或更高版本运行工具自检。\n")
    if args.sheetjs is not None:
        args.sheetjs = args.sheetjs.expanduser().absolute()
    if args.cad_app is not None:
        args.cad_app = args.cad_app.expanduser().absolute()
    for path in args.bin_dir:
        if not path.expanduser().is_dir():
            parser.error("工具目录不存在：" + str(path))
    report = collect(args)
    if args.format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("无线网规本地工具检测 · " + report["platform"])
        for group in report["groups"]:
            print("\n" + group["name"])
            for row in group["checks"]:
                path = "  " + str(row["path"]) if row.get("path") else ""
                print("  {status:8} {key:16} {detail}".format(**row) + path)
        print("\n按任务使用")
        for task, advice in report["next_steps"].items():
            print("  " + TASKS[task] + "  " + advice)


if __name__ == "__main__":
    main()
