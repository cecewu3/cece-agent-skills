#!/usr/bin/env python3
"""Pre-flight local environment checker for the huawei-datacom-advisor skill.

Checks required and optional local tools, skills, and HTTPS reachability to
Huawei Info-Finder, O3 Community, and Uniportal before browser queries.
Uses Python standard library only.
"""

from __future__ import annotations

import argparse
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


def check_url(url: str, timeout: int = 10) -> tuple[bool, str]:
    req = urllib.request.Request(
        url,
        method="HEAD",
        headers={"User-Agent": "Mozilla/5.0 (huawei-datacom-advisor-preflight)"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return True, f"HTTP {resp.status}"
    except urllib.error.HTTPError as exc:
        # 3xx/401/403/405 still proves HTTPS host reachability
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


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check local environment readiness for huawei-datacom-advisor."
    )
    parser.add_argument(
        "--skip-network",
        action="store_true",
        help="Skip HTTPS reachability checks to Huawei Info-Finder / O3 / Uniportal.",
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
        results.append(("SKIP", "REQ", "Huawei HTTPS Endpoints", "Skipped by request"))
    else:
        endpoints = [
            ("Info-Finder HTTPS", "https://info.support.huawei.com/info-finder/vue/zh/enterprise/index", True),
            ("O3 Community HTTPS", "https://cn.o3community.huawei.com/", True),
            ("Huawei Uniportal HTTPS", "https://uniportal.huawei.com/", True),
        ]
        for label, url, is_req in endpoints:
            ok, detail = check_url(url)
            level = "REQ" if is_req else "OPT"
            if ok:
                results.append(("PASS", level, label, detail))
            else:
                if is_req:
                    required_failed = True
                results.append(("FAIL", level, label, f"Unreachable ({detail}); check network/proxy."))

    # 4. Optional: ego-browser skill
    ego_skill = find_skill("ego-browser")
    if ego_skill:
        results.append(("PASS", "OPT", "ego-browser skill", str(ego_skill)))
    else:
        results.append(("WARN", "OPT", "ego-browser skill", "Not found; run `ego-browser skill` directly for usage."))

    # 5. Optional: Companion Huawei planning / migration / inspection skills
    companions = [
        "huawei-campus-network-planning",
        "huawei-dcn-network-planning",
        "huawei-ftto-network-planning",
        "huawei-sdwan-network-planning",
        "huawei-config-translation",
        "huawei-network-inspection",
    ]
    installed = [name for name in companions if find_skill(name)]
    if installed:
        results.append(("PASS", "OPT", "Companion Huawei skills", ", ".join(installed)))
    else:
        results.append(
            ("INFO", "OPT", "Companion Huawei skills", "None detected in ~/.agents/skills; standalone lookup works.")
        )

    print(f"=== huawei-datacom-advisor Environment Check ({platform.system()} {platform.machine()}) ===")
    for status, level, item, detail in results:
        print(f"[{status:4s}] ({level}) {item:25s} : {detail}")

    if args.offline:
        print("RESULT: LOCAL BLOCKED" if required_failed else "RESULT: LOCAL READY (browser and network untested)")
        return int(required_failed)

    print("\nAccess tiers (account access untested):")
    print("  - Public / No-Login (lvl=1 on info.support.huawei.com): Info-Finder Specs, Hardware Center / Optical")
    print("    Modules, Hardware Config (power/weight), Stack Assistant, CE Interface Split, AC-AP Mapping,")
    print("    PoE Power Calc, Remote Module Distance Calc, Commands/Alarms/Logs/MIB/License, Product Gallery.")
    print("  - Login Required (Uniportal / O3 partner account): Quick Selector, Product Compare, Recommended Version,")
    print("    Lifecycle (EOM/EOFS/EOS), Parts Compatibility Query, O3 Product Tools Zone (Fault Insights & Script Maker).")

    if required_failed:
        print("\nRESULT: BLOCKED — fix FAIL (REQ) items above before starting official tool lookups.")
        return 1
    print("\nRESULT: READY — all required local checks passed.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
