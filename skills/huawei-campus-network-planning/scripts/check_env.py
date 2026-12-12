#!/usr/bin/env python3
"""Pre-flight local environment checker for the huawei-campus-network-planning skill.

Checks required and optional tools, skills, and network reachability to Huawei
O3 Community before starting the planning interview or browser automation.
Uses Python standard library only.
"""

from __future__ import annotations

import argparse
import os
import pathlib
import platform
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request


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
        headers={"User-Agent": "Mozilla/5.0 (huawei-campus-network-planning-preflight)"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return True, f"HTTP {resp.status}"
    except urllib.error.HTTPError as exc:
        # 3xx/401/403/405 still proves the host is reachable over HTTPS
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


def detect_office_and_visio_apps() -> list[str]:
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
            "draw.io.app",
            "OmniGraffle.app",
        ]
        for d in app_dirs:
            for t in targets:
                if (d / t).exists() and t[:-4] not in found:
                    found.append(t[:-4])
    else:
        for exe, label in [
            ("soffice", "LibreOffice"),
            ("libreoffice", "LibreOffice"),
            ("drawio", "draw.io"),
            ("wps", "WPS Office"),
            ("et", "WPS Spreadsheets"),
        ]:
            if shutil.which(exe) and label not in found:
                found.append(label)
    return found


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check local environment readiness for huawei-campus-network-planning."
    )
    parser.add_argument(
        "--skip-network",
        action="store_true",
        help="Skip HTTPS reachability checks to Huawei O3 / Uniportal.",
    )
    parser.add_argument("--offline", action="store_true",
                        help="Local checks only. Skip the browser CLI and HTTPS probes.")
    args = parser.parse_args()

    results: list[tuple[str, str, str, str]] = []  # (status, level, item, detail)
    required_failed = False

    # 1. Python version (Required)
    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    if sys.version_info >= (3, 8):
        results.append(("PASS", "REQ", "Python 3 (>=3.8)", py_ver))
    else:
        required_failed = True
        results.append(("FAIL", "REQ", "Python 3 (>=3.8)", f"Found {py_ver}; please install Python 3.8+"))

    if not pathlib.Path(__file__).with_name("campus_capacity.py").is_file():
        results.append(("FAIL", "REQ", "campus_capacity.py", "Missing offline tool. Review package contents."))
        required_failed = True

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
        results.append(("SKIP", "REQ", "Huawei O3 Network", "Skipped by request"))
    else:
        for label, url in [
            ("O3 Community HTTPS", "https://cn.o3community.huawei.com/"),
            ("Huawei Uniportal HTTPS", "https://uniportal.huawei.com/"),
        ]:
            ok, detail = check_url(url)
            if ok:
                results.append(("PASS", "REQ", label, detail))
            else:
                required_failed = True
                results.append(("FAIL", "REQ", label, f"Unreachable ({detail}); check network/proxy."))

    # 4. Optional: ego-browser & grilling skills
    ego_skill = find_skill("ego-browser")
    if ego_skill:
        results.append(("PASS", "OPT", "ego-browser skill", str(ego_skill)))
    else:
        results.append(("WARN", "OPT", "ego-browser skill", "Not found; run `ego-browser skill` directly for usage."))

    grilling_skill = find_skill("grilling") or find_skill("grill-me")
    if grilling_skill:
        results.append(("PASS", "OPT", "grilling skill", str(grilling_skill)))
    else:
        results.append(
            ("INFO", "OPT", "grilling skill", "Not installed; built-in 4-round interview in SKILL.md will be used.")
        )

    # 5. Optional: Git & Git LFS (important if archiving to project-template repo)
    in_git_repo = pathlib.Path(".git").exists() or run_cmd(["git", "rev-parse", "--is-inside-work-tree"])[0]
    git_bin = shutil.which("git")
    if git_bin:
        _, gver = run_cmd(["git", "--version"])
        lfs_ok, lfs_ver = run_cmd(["git", "lfs", "version"])
        if lfs_ok:
            results.append(("PASS", "OPT", "Git + Git LFS", f"{gver} | {lfs_ver}"))
        else:
            status = "WARN" if in_git_repo else "INFO"
            results.append(
                (status, "OPT", "Git + Git LFS", f"{gver} | git-lfs missing (needed if committing .xlsx/.vsdx to LFS repo)")
            )
    else:
        results.append(("INFO", "OPT", "Git + Git LFS", "git not found (only needed for repo archival)"))

    # 6. Optional: Local viewers for Excel/Word/Visio outputs
    apps = detect_office_and_visio_apps()
    if apps:
        results.append(("PASS", "OPT", "Local Office/Visio apps", ", ".join(apps)))
    else:
        results.append(
            (
                "INFO",
                "OPT",
                "Local Office/Visio apps",
                "None auto-detected; install Excel/WPS/LibreOffice & draw.io/Visio to view exported LLD & .vsdx.",
            )
        )

    # Print formatted report
    print(f"=== huawei-campus-network-planning Environment Check ({platform.system()} {platform.machine()}) ===")
    for status, level, item, detail in results:
        print(f"[{status:4s}] ({level}) {item:24s} : {detail}")

    if args.offline:
        print("RESULT: LOCAL BLOCKED" if required_failed else "RESULT: LOCAL READY (browser and network untested)")
        return int(required_failed)

    print("\nManual prerequisites (verify with user):")
    print("  - Valid Huawei Uniportal / O3 Community account with access to 园区网规划设计@eN Master (GT2021113011).")
    print("  - Customer data authorization document if uploading real customer network data.")

    if required_failed:
        print("\nRESULT: BLOCKED — fix FAIL (REQ) items above before running O3 automation.")
        return 1
    print("\nRESULT: READY — all required local checks passed.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
