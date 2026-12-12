#!/usr/bin/env python3
"""Plan first. Apply only the locally recomputed, explicitly reviewed plan."""

import argparse
import hashlib
import json
import importlib.util
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

# The sibling preflight ships with each entry. Never import from a discovered skill.
HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("stack_preflight", HERE / "check_env.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


PINS = {
    "python-docx": "1.2.0", "openpyxl": "3.1.5", "XlsxWriter": "3.2.9",
    "PyMuPDF": "1.26.6", "lxml": "6.1.1", "ezdxf": "1.4.5", "Pillow": "12.2.0",
    "fonttools": "4.61.1", "xlrd": "2.0.1", "reportlab": "4.4.9", "netmiko": "4.6.0",
}
INDEX = "https://pypi.org/simple"
WRITER = "LibreOffice Writer"
FONTS = "中文字体"
SYSTEM = {WRITER, FONTS, "LibreDWG", "Poppler"}
GUIDES = {
    "Python": "从 Python 官方或系统受信渠道准备 Python 3.10+ 和 venv，再用新解释器预检。",
    "ego-browser": "只按团队批准的 Ego Lite 来源部署。也可改选 agent、manual 或 offline。",
    WRITER: "先指定已有 Writer 的 SOFFICE 路径，或先交付文字稿。",
    FONTS: "核对字形和字体许可，可用系统已有中文字体。",
    "LibreDWG": "也可让有权限的 CAD 用户另存 DXF。",
    "Poppler": "也可用本机 PDF 查看器逐页复查。",
}


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def file_digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            sha.update(block)
    return sha.hexdigest()


def system_commands(missing):
    """Use fixed manager locations and argument lists. Never retry with elevation."""
    system = platform.system()
    if system == "Linux" and os.geteuid() == 0:
        for exe, flags, font in [
            ("/usr/bin/apt-get", ["install", "-y", "--no-remove", "--no-upgrade"], "fonts-noto-cjk"),
            ("/usr/bin/dnf", ["-y", "install"], "google-noto-sans-cjk-vf-fonts"),
        ]:
            if Path(exe).is_file():
                names = {WRITER: "libreoffice-writer", FONTS: font, "Poppler": "poppler-utils"}
                return {k: [exe, *flags, v] for k, v in names.items() if k in missing}
    if system == "Darwin":
        for exe in ("/opt/homebrew/bin/brew", "/usr/local/bin/brew"):
            if Path(exe).is_file():
                args = {WRITER: ["--cask", "libreoffice"], "Poppler": ["poppler"], "LibreDWG": ["libredwg"]}
                return {k: [exe, "install", *v] for k, v in args.items() if k in missing}
    if system == "Windows":
        exe = Path.home() / "AppData/Local/Microsoft/WindowsApps/winget.exe"
        if exe.is_file():
            ids = {WRITER: "TheDocumentFoundation.LibreOffice", "Poppler": "oschwartz10612.Poppler"}
            return {k: [str(exe), "install", "--id", v, "--exact", "--source", "winget",
                        "--scope", "user", "--no-upgrade", "--disable-interactivity"]
                    for k, v in ids.items() if k in missing}
    return {}


def environment():
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("PIP_", "PYTHON"))}
    env.update(PIP_CONFIG_FILE=os.devnull, HOMEBREW_NO_AUTO_UPDATE="1",
               HOMEBREW_NO_INSTALL_CLEANUP="1", HOMEBREW_NO_ANALYTICS="1")
    return env


def preflight(python, flags):
    with tempfile.TemporaryDirectory(prefix="huawei-check-") as tmp:
        proc = subprocess.run([python, "-I", "-B", str(HERE / "check_env.py"),
                               "--refresh", "--format", "json", *flags],
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              timeout=150, env=dict(environment(), XDG_CACHE_HOME=tmp))
        result = json.loads(proc.stdout.decode("utf-8"))
        if (proc.returncode not in (0, 1) or not result.get("checks") or
                result.get("status") != ("BLOCKED" if proc.returncode else "READY")):
            raise ValueError("preflight")
        return result


def python_packages(tasks):
    selected = {check.LOCAL_TASKS[t][0] for t in tasks if t in check.LOCAL_TASKS}
    if set(check.DOC_TASKS).intersection(tasks):
        selected.update(check.DOC_MODULES)
    return sorted(selected)


def venv_python(folder):
    return str(folder / ("Scripts/python.exe" if os.name == "nt" else "bin/python"))


def plan(args, tasks, flags, before):
    failed = {r["item"]: r["detail"] for r in before["checks"] if r["status"] == "FAIL"}
    instructions = {}
    packages = python_packages(tasks)
    if check.NETWORK in failed:
        packages = [name for name in packages if name not in check.DOC_MODULES]
    system = system_commands(failed) if args.system else {}
    install = None
    if failed.keys() & (set(packages) | {"Excel"}) and "Python" not in failed:
        # Install the whole selected set in the new environment, including previously available imports.
        pins = [f"{name}=={PINS[name]}" for name in packages]
        folder = args.venv or Path.home() / ".local/share/cece-agent-skills" / ("huawei-" + digest(pins)[:12])
        folder = folder.expanduser().absolute()
        folder = folder.parent.resolve() / folder.name
        source = INDEX
        if sys.version_info < (3, 10):
            instructions["Python"] = GUIDES["Python"]
        elif folder.exists() or folder.is_symlink():
            instructions["venv"] = ("不覆盖现有路径。请核实已有环境后用 " + venv_python(folder)
                                    + " 重新检查，或指定新的 --venv 目录。")
        elif any((p / ".git").is_file() or (p / ".git/HEAD").is_file() or (p / "SKILL.md").is_file()
                 for p in folder.resolve().parents):
            instructions["venv"] = "请用 --venv 指定仓库和技能目录以外的新路径。"
        else:
            if args.wheels:
                wheels = args.wheels.expanduser().resolve(strict=True)
                if not wheels.is_dir() or not any(wheels.glob("*.whl")) or any(
                        not p.is_file() or p.is_symlink() or p.suffix != ".whl" for p in wheels.iterdir()):
                    raise ValueError("wheel directory")
                source = {"directory": str(wheels), "sha256": {p.name: file_digest(p) for p in wheels.iterdir()}}
            install = dict(venv=str(folder), python=venv_python(folder), requirements=pins, source=source)
    for name, detail in failed.items():
        if name in system or (install and name in packages + ["Excel"]):
            continue
        if name in check.TOOLS:
            instructions[name] = "先核对 --skills-dir 和版本，缺件按受控安装流程扫描、复核后补装。"
        else:
            instructions[name] = GUIDES.get(name, detail)
            if name in SYSTEM:
                instructions[name] += (" 当前无适用的自动安装方式。" if args.system
                                       else " 如需尝试系统安装，请加 --system 重新预览。")
    return dict(platform=platform.system(), interpreter=sys.executable, version=platform.python_version(),
                entry=str(HERE), user_system_install=args.system,
                scripts=[file_digest(HERE / name) for name in ("setup_env.py", "check_env.py")],
                flags=flags, missing=sorted(failed), python_install=install, system_install=system,
                manual=instructions)


def run_step(command):
    with tempfile.TemporaryDirectory(prefix="huawei-install-") as tmp:
        subprocess.run(command, cwd=tmp, env=environment(), stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600, check=True)


def install_python(item):
    folder = Path(item["venv"])
    folder.mkdir(parents=True, mode=0o700, exist_ok=False)
    run_step([sys.executable, "-I", "-m", "venv", str(folder)])
    pip = [item["python"], "-I", "-m", "pip", "--isolated", "--disable-pip-version-check", "--no-input"]
    source = item["source"]
    location = (["--index-url", INDEX] if source == INDEX else
                ["--no-index", "--find-links", Path(source["directory"]).as_uri()])
    run_step([*pip, "install", "--only-binary=:all:", "--no-cache-dir", *location, *item["requirements"]])
    run_step([*pip, "check"])


def execute(actions, flags):
    python = sys.executable
    failures = {}
    item = actions["python_install"]
    if item:
        try:
            install_python(item)
            python = item["python"]
        except (OSError, subprocess.SubprocessError):
            failures["venv"] = ("环境创建或安装失败。检查 venv、目录权限、网络及兼容 wheel。"
                                "目标若已创建请人工核对，重试请用新路径。")
    for name, command in actions["system_install"].items():
        try:
            run_step(command)
        except (OSError, subprocess.SubprocessError):
            failures[name] = "安装未完成，请核对权限和系统软件源。" + GUIDES[name]
    try:
        after = preflight(python, flags)
    except (OSError, ValueError, subprocess.SubprocessError):
        after = dict(status="BLOCKED", checks=[dict(item="复检", status="FAIL", detail="无法复检，请人工核实。")])
    return dict(status="BLOCKED" if failures else after["status"], failures=failures, python=python, after=after)


def prepare(args):
    tasks = sorted(set(check.TASKS if args.all else args.task))
    flags = ["--mode", args.mode]
    for key, values in [("--task", tasks), ("--expert", sorted(set(args.expert))),
                        ("--skills-dir", [str(p.expanduser().resolve()) for p in args.skills_dir])]:
        for value in values:
            flags.extend([key, value])
    before = preflight(sys.executable, flags)
    actions = plan(args, tasks, flags, before)
    actionable = bool(actions["python_install"] or actions["system_install"])
    report = dict(status="PLANNED" if actionable else before["status"], before=before, plan=actions)
    if actionable:
        report["plan_id"] = digest(actions)
    if args.apply is not None:
        if not actionable or args.apply != report["plan_id"]:
            report.update(status="REFUSED", error="计划已变化或无可执行项，请重新预览并确认。")
        else:
            report.update(execute(actions, flags))
    return report


def display(report):
    print("华为 Stack · 仅检查所选本地能力")
    if "error" in report:
        print(report["error"])
    if "plan" in report:
        actions = report["plan"]
        print(actions["platform"], actions["interpreter"], *actions["flags"])
        for row in report.get("after", report["before"])["checks"]:
            print("[{status}] {item}  {detail}".format(**row))
        if report["status"] == "PLANNED":
            item = actions["python_install"]
            if item:
                source = item["source"]
                print("新建独立环境", item["venv"], "从", source if source == INDEX else source["directory"],
                      "安装以下包和所需间接依赖", *item["requirements"])
            for cmd in actions["system_install"].values():
                print("系统安装及其依赖", json.dumps(cmd, ensure_ascii=False))
            print("尚未安装。用户核对并同意后，在相同命令后加 --apply", report["plan_id"])
        for key, detail in actions["manual"].items():
            if "after" not in report or any(c["item"] == key and c["status"] == "FAIL"
                                            for c in report["after"]["checks"]):
                print("需另行处理", key, detail)
    for key, detail in report.get("failures", {}).items():
        print("未完成", key, detail)
    if "python" in report:
        print("复检与后续任务解释器", report["python"])
    print(report["status"], "在线会话、设备和授权须另行核实。")


def main(argv=None):
    parser = argparse.ArgumentParser(description="按任务预览缺项和部署方案。默认不安装。", allow_abbrev=False)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--task", action="append", default=[], choices=check.TASKS)
    group.add_argument("--all", action="store_true", help="选择全部本地工具，不自动选择在线浏览器或安装技能")
    parser.add_argument("--expert", "--skill", action="append", default=[], choices=sorted(check.TOOLS), metavar="NAME")
    parser.add_argument("--skills-dir", type=Path, action="append", default=[])
    parser.add_argument("--mode", choices=("offline", "detect", "ego", "agent", "manual"), default="offline")
    parser.add_argument("--system", action="store_true", help="将适用的系统软件安装加入预览")
    parser.add_argument("--venv", type=Path, help="新的独立环境路径，不覆盖已有目录")
    parser.add_argument("--wheels", type=Path, help="已审核的纯 wheel 目录，禁用在线 Python 索引")
    parser.add_argument("--apply", metavar="PLAN_ID", help="只在用户确认后传入本次计划摘要")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args(argv)
    try:
        report = prepare(args)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError):
        report = dict(status="BLOCKED", error="检查未完成。请核实解释器、随包脚本、目录权限及 wheel 来源。")
    if args.format == "json":
        print(json.dumps(report, ensure_ascii=False))
    else:
        display(report)
    return int(report["status"] != "READY")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
