#!/usr/bin/env python3
"""Pre-flight environment & local collection package checker for huawei-network-inspection.

Use --skip-network --package FILE to validate a local collection package only.
Otherwise check tools for O3 CLI automation, with optional HTTPS probes.
Uses Python standard library only.
"""

from __future__ import annotations

import argparse
import csv
import io
import pathlib
import platform
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
import zipfile


def run_cmd(cmd: list[str], timeout: int = 8) -> tuple[bool, str]:
    try:
        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=timeout,
            check=False,
        )
        out = (proc.stdout or "").strip().splitlines()
        first_line = out[0].strip() if out else ""
        return proc.returncode == 0, first_line
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)


def check_url(url: str, timeout: int = 8) -> tuple[bool, str]:
    req = urllib.request.Request(
        url,
        method="HEAD",
        headers={"User-Agent": "Mozilla/5.0 (huawei-network-inspection-preflight)"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return True, f"HTTP {resp.status}"
    except urllib.error.HTTPError as exc:
        if exc.code < 500:
            return True, f"HTTP {exc.code} (reachable)"
        return False, f"HTTP {exc.code}"
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)


def find_skill(name: str) -> pathlib.Path | None:
    home = pathlib.Path.home()
    candidates = [
        home / ".agents" / "skills" / name / "SKILL.md",
        home / ".claude" / "skills" / name / "SKILL.md",
        home / ".codex" / "skills" / name / "SKILL.md",
        home / ".gemini" / "config" / "skills" / name / "SKILL.md",
    ]
    for p in candidates:
        if p.exists():
            return p
    return None


def detect_office_apps() -> list[str]:
    found: list[str] = []
    system = platform.system()
    if system == "Darwin":
        app_dirs = [pathlib.Path("/Applications"), pathlib.Path.home() / "Applications"]
        targets = [
            "Microsoft Excel.app",
            "Microsoft Word.app",
            "WPS Office.app",
            "wpsoffice.app",
            "LibreOffice.app",
            "Numbers.app",
        ]
        for d in app_dirs:
            for t in targets:
                if (d / t).exists() and t[:-4] not in found:
                    found.append(t[:-4])
    else:
        for exe, label in [
            ("soffice", "LibreOffice"),
            ("libreoffice", "LibreOffice"),
            ("wps", "WPS Office"),
            ("et", "WPS Spreadsheets"),
        ]:
            if shutil.which(exe) and label not in found:
                found.append(label)
    return found


def inspect_package(pkg_path: pathlib.Path) -> list[tuple[str, str, str]]:
    """Check a .nic, datacom capture ZIP, or single .prj/.txt/.log/.gz file."""
    checks: list[tuple[str, str, str]] = []  # (status, item, detail)
    if not pkg_path.exists():
        return [("FAIL", "Package exists", f"Path not found: {pkg_path}")]
    if not pkg_path.is_file():
        return [("FAIL", "Package file", f"Expected a file, got directory: {pkg_path}")]

    ext = pkg_path.suffix.lower()
    size_mb = pkg_path.stat().st_size / (1024 * 1024)
    allowed_exts = {".nic", ".prj", ".zip", ".txt", ".log", ".gz"}
    if ext not in allowed_exts:
        checks.append(("WARN", "File extension", "Unexpected extension; expected .nic/.prj/.zip/.txt/.log/.gz"))
    else:
        checks.append(("PASS", "File extension", f"{ext} ({size_mb:.2f} MB)"))

    if size_mb > 5000:
        checks.append(("FAIL", "File size limit", f"{size_mb:.1f} MB exceeds 5 GB cloud limit"))
        return checks
    elif size_mb > 1000:
        checks.append(
            ("WARN", "File size limit", f"{size_mb:.1f} MB > 1000 MB (older FAQ cap; newer portal allows up to 5 GB)")
        )
    else:
        checks.append(("PASS", "File size limit", f"{size_mb:.2f} MB (within 1000 MB / 5 GB caps)"))

    if ext == ".nic":
        # Per Official FAQ #16 & #17: .nic is a ZIP archive; check resultList.csv for status=SUCCESS
        try:
            with zipfile.ZipFile(pkg_path, "r") as zf:
                names = zf.namelist()
                result_files = [n for n in names if pathlib.PurePosixPath(n).name.lower() == "resultlist.csv"]
                if not result_files:
                    checks.append(
                        ("WARN", ".nic structure", f"ZIP readable ({len(names)} entries), but resultList.csv not found")
                    )
                else:
                    raw = zf.read(result_files[0]).decode("utf-8-sig", errors="replace")
                    reader = csv.DictReader(io.StringIO(raw))
                    rows = list(reader)
                    if not rows:
                        checks.append(("FAIL", "resultList.csv", "Empty device list — cloud parsing will show 0 devices"))
                    else:
                        status_key = next((k for k in (reader.fieldnames or []) if k and "status" in k.lower()), None)
                        if status_key:
                            ok_cnt = sum(1 for r in rows if (r.get(status_key) or "").strip().upper() == "SUCCESS")
                            fail_cnt = len(rows) - ok_cnt
                            st = "PASS" if ok_cnt > 0 and fail_cnt == 0 else ("WARN" if ok_cnt > 0 else "FAIL")
                            checks.append(
                                (st, "resultList.csv", f"Total {len(rows)} devices: {ok_cnt} SUCCESS, {fail_cnt} non-SUCCESS")
                            )
                        else:
                            checks.append(("WARN", "resultList.csv", f"Found {len(rows)} rows; device status unverified (no status column)"))
        except zipfile.BadZipFile:
            checks.append(("FAIL", ".nic integrity", "Not a valid ZIP-formatted .nic archive (possibly corrupted)"))

    elif ext == ".zip":
        # Per Official FAQ #27 & #1.4.1: offline inspection ZIP must pack flat TXT/LOG files without nested folders, <= 500
        try:
            with zipfile.ZipFile(pkg_path, "r") as zf:
                entries = [
                    info.filename
                    for info in zf.infolist()
                    if not info.is_dir() and not info.filename.startswith("__MACOSX/")
                ]
                nested = sum("/" in entry.strip("/") for entry in entries)
                if nested:
                    checks.append(
                        (
                            "WARN",
                            "ZIP flat-pack check",
                            f"Detected {nested} non-flat paths; use top-level capture files.",
                        )
                    )
                else:
                    checks.append(("PASS", "ZIP flat-pack check", f"{len(entries)} top-level files (no nested folders)"))
                if len(entries) > 500:
                    checks.append(("FAIL", "ZIP file count", f"{len(entries)} files > 500 offline inspection limit"))
                elif len(entries) == 0:
                    checks.append(("FAIL", "ZIP file count", "Archive contains 0 files"))
                else:
                    checks.append(("PASS", "ZIP file count", f"{len(entries)} files (<= 500 limit)"))
        except zipfile.BadZipFile:
            checks.append(("FAIL", "ZIP integrity", "Corrupted or invalid .zip file"))

    return checks


def report_package(path: str) -> str:
    print("\n=== Local Collection Package Pre-Check ===")
    try:
        checks = inspect_package(pathlib.Path(path).expanduser())
    except (OSError, RuntimeError, EOFError, csv.Error, zipfile.BadZipFile):
        checks = [("FAIL", "Package read", "Unable to read the selected file or its collection index")]
    for status, item, detail in checks:
        print(f"[{status:4s}] (PKG) {item:24s} : {detail}")
    statuses = {status for status, _, _ in checks}
    if "FAIL" in statuses:
        return "FAIL"
    return "WARN" if "WARN" in statuses else "PASS"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check local environment readiness (and optional collection package) for huawei-network-inspection."
    )
    parser.add_argument(
        "--skip-network",
        action="store_true",
        help="Skip HTTPS probes. With --package, check only the local file and skip all tool and cloud probes.",
    )
    parser.add_argument(
        "--package",
        type=str,
        default=None,
        help="Add a .nic, datacom capture ZIP, or .prj/.txt/.log/.gz file. Add --skip-network for file-only checks.",
    )
    parser.add_argument("--offline", action="store_true",
                        help="Local checks only. Skip the browser CLI and HTTPS probes.")
    args = parser.parse_args(argv)

    if (args.skip_network or args.offline) and args.package is not None:
        if sys.version_info < (3, 8):
            print("RESULT: BLOCKED — local package checks require Python 3.8+.")
            return 1
        status = report_package(args.package)
        print("[UNTESTED] O3 session and project permissions (offline package mode).")
        print(f"RESULT: LOCAL PACKAGE {status} — see individual checks for scope.")
        return 1 if status == "FAIL" else 0

    results: list[tuple[str, str, str, str]] = []  # (status, level, item, detail)
    required_failed = False

    # 1. Python version (Required)
    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    if sys.version_info >= (3, 8):
        results.append(("PASS", "REQ", "Python 3 (>=3.8)", py_ver))
    else:
        required_failed = True
        results.append(("FAIL", "REQ", "Python 3 (>=3.8)", f"Found {py_ver}; please install Python 3.8+"))

    # Only the explicit automation route needs the CLI.
    if args.offline:
        results.append(("SKIP", "OPT", "ego-browser CLI", "Offline review"))
    else:
        ego_bin = shutil.which("ego-browser")
        ok, ver = run_cmd([ego_bin, "--version"]) if ego_bin else (False, "")
        if ok and re.search(r"\d+\.\d+", ver):
            results.append(("PASS", "REQ", "ego-browser CLI version", "Version probe succeeded"))
        else:
            required_failed = True
            reason = "Version probe failed" if ego_bin else "Not found in PATH"
            results.append(("FAIL", "REQ", "ego-browser CLI version",
                            reason + ". Check Ego Lite or choose manual browsing / --offline."))

    # 3. Network reachability (Required unless skipped)
    if args.offline or args.skip_network:
        results.append(("SKIP", "REQ", "Huawei O3/NetCare Net", "Skipped by request"))
    else:
        for label, url in [
            ("O3 Community HTTPS", "https://cn.o3community.huawei.com/"),
            ("Huawei Uniportal HTTPS", "https://uniportal.huawei.com/"),
            ("NetCareCloud HTTPS", "https://netcare.huawei.com/"),
        ]:
            ok, detail = check_url(url)
            if ok:
                results.append(("REACHABLE", "REQ", label, detail))
            else:
                required_failed = True
                results.append(("FAIL", "REQ", label, f"HTTPS probe failed ({detail})."))

    # 4. Optional: ego-browser & grilling skills
    ego_skill = find_skill("ego-browser")
    if ego_skill:
        results.append(("DETECTED", "OPT", "ego-browser skill", str(ego_skill)))
    else:
        results.append(("WARN", "OPT", "ego-browser skill", "Not found; run `ego-browser skill` directly for usage."))

    grilling_skill = find_skill("grilling") or find_skill("grill-me")
    if grilling_skill:
        results.append(("DETECTED", "OPT", "grilling skill", str(grilling_skill)))
    else:
        results.append(
            ("INFO", "OPT", "grilling skill", "Not installed; built-in 4-round interview in SKILL.md will be used.")
        )

    # 5. Optional: Git & Git LFS
    in_git_repo = pathlib.Path(".git").exists() or run_cmd(["git", "rev-parse", "--is-inside-work-tree"])[0]
    git_bin = shutil.which("git")
    if git_bin:
        git_ok, gver = run_cmd(["git", "--version"])
        lfs_ok, lfs_ver = run_cmd(["git", "lfs", "version"])
        if git_ok and gver and lfs_ok and lfs_ver:
            results.append(("PASS", "OPT", "Git + Git LFS", f"{gver} | {lfs_ver}"))
        else:
            status = "WARN" if in_git_repo else "INFO"
            results.append(
                (status, "OPT", "Git + Git LFS", "Could not confirm both versions (only needed for repo archival).")
            )
    else:
        results.append(("INFO", "OPT", "Git + Git LFS", "git not found (only needed for repo archival)"))

    # 6. Optional: Local Office viewers
    apps = detect_office_apps()
    if apps:
        results.append(("DETECTED", "OPT", "Local Office apps", ", ".join(apps)))
    else:
        results.append(
            (
                "INFO",
                "OPT",
                "Local Office apps",
                "None auto-detected; install Excel/WPS/LibreOffice to inspect exported Word/Excel reports.",
            )
        )

    print(f"=== huawei-network-inspection Environment Check ({platform.system()} {platform.machine()}) ===")
    for status, level, item, detail in results:
        print(f"[{status:4s}] ({level}) {item:24s} : {detail}")

    if args.package is not None:
        package_status = report_package(args.package)
        print(f"LOCAL PACKAGE: {package_status}")
        if package_status == "FAIL":
            required_failed = True

    if args.offline:
        print("RESULT: LOCAL BLOCKED" if required_failed else "RESULT: LOCAL READY (browser and network untested)")
        return int(required_failed)

    print("\n[UNTESTED] O3 session and project permissions — verify in the authorized browser.")
    print("\nManual prerequisites (verify with user):")
    print("  - Valid Huawei Uniportal / O3 account with access to:")
    print("      * Mode A: 企业网络巡检 (GT2021113008 / NetCareCloud)")
    print("      * Mode B: 工程质量检查@eN Master (GT202312050001)")
    print("  - Formal customer authorization (eRight / signed customer authorization letter) before uploading real customer data.")
    print("  - Local collection package ready from eDesk Pro (.nic), ON Toolkit / uFAD / SmartKit, or offline CLI (.txt/.zip).")

    if required_failed:
        print("\nRESULT: BLOCKED — fix FAIL items above before running O3 automation.")
        return 1
    print("\nRESULT: READY — required CLI version and requested probes passed. See any package warnings.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
