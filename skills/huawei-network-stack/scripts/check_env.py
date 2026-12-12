#!/usr/bin/env python3
"""Offline Stack preflight. Both standalone entry ZIPs carry this exact file."""

import argparse
import hashlib
import importlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time


HERE = Path(__file__).resolve().parents[1]
NETWORK = "huawei-network-stack"
SECURITY = "huawei-security-stack"
WLAN = "huawei-wlan-planner"
# Only these names can be looked up. Never import code from a discovered skill.
SECURITY_TOOLS = {
    "huawei-security-advisor": "format_sec_dossier.py",
    "huawei-usg-vpn-engineering": "vpn_validator.py",
    "huawei-usg-nat-routing-ha": "usg_flow_checker.py",
    "huawei-mlps-security-architecture": "mlps_sizer.py",
    "huawei-antiddos-deployment": "antiddos_check.py",
    "huawei-nip-asg-content-security": "dpi_policy_helper.py",
    "huawei-hisec-threat-ops": "secops_log_triage.py",
    "huawei-nac-zerotrust-security": "nac_config_auditor.py",
}
TOOLS = {
    "huawei-datacom-advisor": "check_env.py",
    "huawei-boq-review": "review_boq.py",
    "huawei-campus-network-planning": "campus_capacity.py",
    "huawei-ip-planning": "plan_ip.py",
    "huawei-network-topology": "topology.py",
    WLAN: "check_tools.py",
    "huawei-dcn-network-planning": "check_env.py",
    "huawei-cloudfabric-dcn-planning": "calc_fabric_plan.py",
    "huawei-ftto-network-planning": "check_env.py",
    "huawei-sdwan-network-planning": "check_env.py",
    "huawei-config-translation": "audit_translation.py",
    "huawei-lld-to-config": "lld_to_cfg.py",
    "huawei-config-security-audit": "audit_config.py",
    "huawei-cutover-and-diff": "diff_cutover.py",
    "huawei-device-upgrade": "check_upgrade_readiness.py",
    "huawei-netops-collector": "collect_and_pack.py",
    "huawei-network-inspection": "check_env.py",
    "huawei-network-troubleshooting": "parse_diag.py",
    "huawei-nce-api-ops": "nce_client.py",
    **SECURITY_TOOLS,
    NETWORK: "check_env.py",
    SECURITY: "check_env.py",
}
DOC_MODULES = {"python-docx": "docx", "openpyxl": "openpyxl", "XlsxWriter": "xlsxwriter",
               "PyMuPDF": "fitz", "lxml": "lxml.etree"}


DOC_TASKS = ("excel", "word", "pdf")
# task -> (distribution, module, expected API). Do not execute discovered skill code.
LOCAL_TASKS = {
    "ip-xlsx": ("openpyxl", "openpyxl", "Workbook"),
    "cad": ("ezdxf", "ezdxf", "new"),
    "issues": ("Pillow", "PIL.Image", "new"),
    "cad-fonts": ("fonttools", "fontTools.ttLib", "TTFont"),
    "export": ("xlrd", "xlrd", "open_workbook"),
    "wlan-pdf": ("reportlab", "reportlab.pdfgen.canvas", "Canvas"),
    "collect": ("netmiko", "netmiko", "ConnectHandler"),
}
TASKS = (*DOC_TASKS, *LOCAL_TASKS, "dwg", "cjk")


def tool_version(name, option):
    exe = shutil.which(name)
    if not exe:
        return False
    try:
        result = subprocess.run([exe, option], timeout=8, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        return result.returncode == 0 and bool(re.search(rb"\d+\.\d+", result.stdout))
    except (OSError, subprocess.TimeoutExpired):
        return False


def chinese_fonts(add):
    # Use the system font inventory when available. Unknown is different from missing.
    fc = shutil.which("fc-list")
    if fc:
        try:
            result = subprocess.run([fc, ":lang=zh", "family"], timeout=8, stdin=subprocess.DEVNULL,
                                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            if result.returncode == 0:
                if result.stdout.strip():
                    add("DETECTED", "中文字体", "系统字体库有中文字体，正式文件仍需核对字形。")
                else:
                    add("FAIL", "中文字体", "字体库未找到中文字体，请安装许可允许的中文字体。")
                return
        except (OSError, subprocess.TimeoutExpired):
            pass
    candidates = [Path("/System/Library/Fonts/PingFang.ttc"),
                  Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts/msyh.ttc",
                  Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")]
    if any(f.is_file() for f in candidates):
        add("DETECTED", "中文字体", "找到常用中文字体文件。")
    else:
        add("UNTESTED", "中文字体", "请在系统字体设置中核实，或运行 Word / PDF 样本检查。")


def local_tools(tasks, add):
    for task, (package, module, api) in LOCAL_TASKS.items():
        if task in tasks:
            try:
                getattr(importlib.import_module(module), api)
            except Exception:
                add("FAIL", package, "依赖缺失或无法导入。可使用独立环境，或先手工核对已有材料。")
            else:
                add("PASS", package, "所需接口可导入。")
    if "dwg" in tasks:
        if any(tool_version(name, "--version") for name in ("dwgread", "dwg2dxf")):
            add("PASS", "LibreDWG", "版本命令通过，实际读图请用 WLAN 专项检查。")
        else:
            add("FAIL", "LibreDWG", "检查命令路径，也可用已授权 CAD 另存 DXF。")
    if "wlan-pdf" in tasks:
        if all(tool_version(name, "-v") for name in ("pdftoppm", "pdftotext", "pdfinfo")):
            add("PASS", "Poppler", "渲染、读字和页数工具版本命令通过。")
        else:
            add("FAIL", "Poppler", "检查 Poppler 工具，也可用系统 PDF 查看器复核。")
    if "cjk" in tasks:
        chinese_fonts(add)


def skill_roots(extra):
    # The active installation takes precedence. Avoid scanning arbitrary directories.
    root = HERE.parent
    yield root
    if extra:
        yield from (p.expanduser() for p in extra)
        return
    if root.name == "skills" and root.parent.name in ("huawei", "huawei-security"):
        other = "huawei-security" if root.parent.name == "huawei" else "huawei"
        yield root.parent.parent / other / "skills"
    try:
        bases = (Path.cwd(), Path.home())
    except (OSError, RuntimeError):
        return
    for base in bases:
        for client in (".agents", ".claude", ".codex", ".cursor", ".gemini", ".opencode"):
            yield base / client / "skills"


def locate(roots, name):
    for root in roots:
        folder = root / name
        marker = folder / "SKILL.md"
        try:
            if marker.is_file():
                with marker.open(encoding="utf-8-sig") as stream:
                    header, end, _ = stream.read(8192).partition("\n---")
                if end and header.startswith("---\n") and "name: " + name in header.splitlines():
                    return folder
        except (OSError, UnicodeError):
            continue
    return None


def check_browser(mode, add):
    if mode == "offline":
        return
    if mode in ("ego", "detect"):
        if mode == "detect":
            exe = shutil.which("ego-browser")
            add("DETECTED" if exe else "INFO", "ego-browser",
                "找到命令，选用后请用 --mode ego 验证。" if exe else "未找到命令。可选择客户端浏览器、人工或离线。")
        elif tool_version("ego-browser", "--version"):
            add("PASS", "ego-browser", "版本命令可用。")
        else:
            add("FAIL", "ego-browser", "请检查 Ego Lite 安装及 PATH，或改用 agent、manual、offline。")
    add("UNTESTED", "在线权限", "开始在线任务前在所选浏览器核对会话、目标工程及上传下载权限。")


def office_binary():
    for name in (os.environ.get("SOFFICE"), shutil.which("soffice"), shutil.which("libreoffice"),
                 "/Applications/LibreOffice.app/Contents/MacOS/soffice",
                 r"C:\Program Files\LibreOffice\program\soffice.exe"):
        if name and Path(name).is_file():
            return Path(name).resolve()
    return None


def stamp(path):
    stat = path.stat()
    return (str(path), stat.st_size, stat.st_mtime_ns)


def cache_key(office, modules):
    # Only a digest and a timestamp leave memory. Recheck imports and paths on every invocation.
    files = [Path(__file__), Path(sys.executable), office, *(Path(m.__file__) for m in modules.values())]
    fonts = [Path("/usr/share/fonts"), Path("/Library/Fonts"), Path("/System/Library/Fonts"),
             Path.home() / ".local/share/fonts", Path.home() / "Library/Fonts"]
    if os.name == "nt":
        fonts.append(Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts")
    fingerprint = [platform.platform(), sys.version, os.environ.get("FONTCONFIG_FILE"),
                   [getattr(m, "__version__", None) for m in modules.values()],
                   [stamp(f) for f in files + fonts if f.exists()]]
    return hashlib.sha256(json.dumps(fingerprint).encode()).hexdigest()


def recent(path, key):
    try:
        if path.is_file() and not path.is_symlink() and path.stat().st_size < 512:
            saved = json.loads(path.read_text(encoding="utf-8"))
            return saved["key"] == key and 0 <= time.time() - saved["time"] < 900
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return False


def remember(path, key):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        pending = Path(tmp) / "result.json"
        pending.write_text(json.dumps({"key": key, "time": time.time()}), encoding="utf-8")
        pending.replace(path)


def writer_probe(office, modules):
    # Use synthetic data and a temporary profile. No project document is read.
    with tempfile.TemporaryDirectory(prefix="huawei-writer-") as tmp:
        folder = Path(tmp).resolve()
        sample = folder / "check.docx"
        doc = modules["python-docx"].Document()
        doc.add_paragraph("中文交付")
        doc.save(str(sample))
        subprocess.run([str(office), "-env:UserInstallation=" + (folder / "profile").as_uri(),
                        "--headless", "--norestore", "--convert-to", "pdf", "--outdir",
                        str(folder), str(sample)], cwd=folder, timeout=45, check=True,
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with modules["PyMuPDF"].open(str(sample.with_suffix(".pdf"))) as pdf:
            page = pdf[0]
            visible = {chr(char[0]) for span in page.get_texttrace() for char in span["chars"]
                       if char[1] > 0 and 0 <= char[0] <= 0x10ffff}
            return "中文交付" in "".join(page.get_text().split()) and set("中文交付") <= visible


def check_documents(roots, tasks, cache, refresh, add):
    network = locate(roots, NETWORK)
    required = ("scripts/proposal/delivery.py", "scripts/proposal/build.py", "scripts/proposal/registers.py",
                "scripts/proposal/requirements.txt", "assets/proposal/profiles.json", "assets/proposal/catalog.json",
                "assets/proposal/experts.json", "assets/proposal/交付设置示例.json")
    if not network or not all((network / rel).is_file() for rel in required):
        add("FAIL", NETWORK, "请补装同版数通入口及其文档工具。可先按模板整理文字稿。")
        return
    add("DETECTED", NETWORK, "已找到文档工具，请确认两套入口版本一致。")
    modules = {}
    for package, module in DOC_MODULES.items():
        try:
            imported = importlib.import_module(module)
            if module == "fitz" and not hasattr(imported, "open"):
                raise ImportError("PyMuPDF required")
            modules[package] = imported
        except Exception:
            add("FAIL", package, "导入失败。请在数通入口目录按 scripts/proposal/requirements.txt 补齐依赖。")
        else:
            add("PASS", package, "可以导入。")
    needs_writer = bool(tasks.intersection({"word", "pdf"}))
    office = office_binary() if needs_writer else None
    if needs_writer and not office:
        add("FAIL", "LibreOffice Writer", "请安装 Writer 或设置 SOFFICE 指向可信程序。可先交付文字稿。")
    if needs_writer and "cjk" not in tasks and (not office or len(modules) != len(DOC_MODULES)):
        chinese_fonts(add)
    if len(modules) != len(DOC_MODULES):
        return
    if "excel" in tasks:
        try:
            from io import BytesIO
            stream = BytesIO()
            with modules["XlsxWriter"].Workbook(stream, {"in_memory": True}) as workbook:
                workbook.add_worksheet().write(0, 0, "台账")
            stream.seek(0)
            book = modules["openpyxl"].load_workbook(stream)
            value = book.active["A1"].value
            book.close()
            if value != "台账":
                raise ValueError
        except Exception:
            add("FAIL", "Excel", "示例工作簿写入或读回失败，请核对表格依赖。")
        else:
            add("PASS", "Excel", "中文单元格写入和读回成功。")
    if not office:
        return
    path = None
    if cache:
        try:
            path = cache.expanduser() / "huawei-writer-v1.json"
            key = cache_key(office, modules)
            if not refresh and recent(path, key):
                add("CACHED", "Word / PDF", "15 分钟内的中文样本转换已通过。换字体后加 --refresh。")
                return
            if refresh and recent(path, key):
                # Revoke the previous success before an explicit retest.
                path.unlink()
        except (OSError, RuntimeError, TypeError):
            path = None
            add("INFO", "缓存", "本次直接复检。")
    try:
        readable = writer_probe(office, modules)
    except Exception:
        add("FAIL", "Word / PDF", "导出失败。请核对 Writer、文档依赖和临时目录权限。")
        return
    if not readable:
        add("FAIL", "中文字体", "PDF 未能读回完整中文，请安装可用的中文字体后复检。")
        return
    add("PASS", "Word / PDF", "中文样本可导出并读回，正式交付仍需检查字形与分页。")
    if path:
        try:
            remember(path, key)
        except OSError:
            add("INFO", "缓存", "写入失败，本次结果仍有效。")


def main(argv=None):
    parser = argparse.ArgumentParser(description="在 Agent 实际运行环境按任务离线预检。")
    parser.add_argument("--expert", "--skill", action="append", choices=sorted(TOOLS), default=[],
                        metavar="NAME", help="本次需要的专家或入口，可重复")
    parser.add_argument("--inventory", action="store_true", help="列出两套 Stack 的本地文件，未选成员不阻断")
    parser.add_argument("--skills-dir", type=Path, action="append", help="其他已审核的 skills 目录，可重复")
    parser.add_argument("--mode", choices=("offline", "detect", "ego", "agent", "manual"), default="offline")
    parser.add_argument("--task", action="append", choices=TASKS, default=[])
    parser.add_argument("--cache-dir", type=Path, help="可选，指定个人缓存目录，只复用成功的 Writer 检测")
    parser.add_argument("--refresh", action="store_true", help="忽略旧缓存")
    parser.add_argument("--format", choices=("json", "text"), default="text")
    args = parser.parse_args(argv)
    checks = []

    def add(status, item, detail):
        checks.append(dict(status=status, item=item, detail=detail))

    roots = list(dict.fromkeys(skill_roots(args.skills_dir)))
    tasks = set(args.task)
    minimum = (3, 9) if WLAN in args.expert or tasks.intersection(LOCAL_TASKS) else (3, 8)
    if tasks.intersection(DOC_TASKS) or set(args.expert).intersection(SECURITY_TOOLS):
        minimum = (3, 10)
    if sys.version_info < minimum:
        add("FAIL", "Python", f"所选本地工具需要 Python 3.{minimum[1]}+，可先按文字材料复核。")
    else:
        add("PASS", "Python", platform.system() + " " + platform.python_version())
    selected = set(args.expert)
    for name in (TOOLS if args.inventory else dict.fromkeys(args.expert)):
        folder = locate(roots, name)
        checker = "check_tools.py" if name == WLAN else "check_env.py"
        if folder and all((folder / "scripts" / f).is_file() for f in {TOOLS[name], checker}):
            add("DETECTED", name, "找到本地文件，客户端加载状态待核实。")
        elif name in selected:
            add("FAIL", name, "未找到完整目录。请确认已安装同版技能，或用 --skills-dir 指定所在目录。")
        else:
            add("INFO", name, "未找到完整目录，本次未指定。")
    check_browser(args.mode, add)
    local_tools(tasks, add)
    if tasks.intersection(DOC_TASKS) and sys.version_info >= (3, 10):
        check_documents(roots, tasks, args.cache_dir, args.refresh, add)
    failed = any(c["status"] == "FAIL" for c in checks)
    status = "BLOCKED" if failed else "READY"
    if args.format == "json":
        print(json.dumps(dict(status=status, checks=checks), ensure_ascii=False))
    else:
        print("华为 Stack · 本地环境检查")
        for row in checks:
            print("[{status}] {item}  {detail}".format(**row))
        print(status, "仅针对本次所选本地检查，不代表在线授权或实际交付完成。")
        if failed:
            print("如需补齐依赖，按原任务运行 scripts/setup_env.py 预览方案。预检不会安装。")
    return int(failed)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
