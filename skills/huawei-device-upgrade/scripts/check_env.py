#!/usr/bin/env python3
"""Pre-flight local environment checker for huawei-device-upgrade.

Uses Python standard library only. Verifies Python 3.8+, bundled
check_upgrade_readiness.py, sibling Huawei skills, and optional capture path.
"""

from __future__ import annotations

import argparse
import pathlib
import platform
import sys


def find_skill(name: str) -> pathlib.Path | None:
    home = pathlib.Path.home()
    repo_skills = pathlib.Path(__file__).resolve().parents[2]
    candidates = [
        repo_skills / name / "SKILL.md",
        home / ".agents" / "skills" / name / "SKILL.md",
        home / ".claude" / "skills" / name / "SKILL.md",
        home / ".codex" / "skills" / name / "SKILL.md",
    ]
    for p in candidates:
        if p.exists():
            return p
    return None


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check local environment readiness for huawei-device-upgrade."
    )
    parser.add_argument("--capture", help="Optional pre-upgrade display capture file or directory.")
    args = parser.parse_args()

    results: list[tuple[str, str, str, str]] = []
    required_failed = False

    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    if sys.version_info >= (3, 8):
        results.append(("PASS", "REQ", "Python 3 (>=3.8)", py_ver))
    else:
        required_failed = True
        results.append(("FAIL", "REQ", "Python 3 (>=3.8)", f"Found {py_ver}; requires Python 3.8+"))

    checker = pathlib.Path(__file__).resolve().parent / "check_upgrade_readiness.py"
    if checker.is_file():
        results.append(("PASS", "REQ", "check_upgrade_readiness.py", str(checker)))
    else:
        required_failed = True
        results.append(("FAIL", "REQ", "check_upgrade_readiness.py", "Missing bundled scripts/check_upgrade_readiness.py"))

    if args.capture:
        cp = pathlib.Path(args.capture).expanduser().resolve()
        if not cp.exists():
            required_failed = True
            results.append(("FAIL", "REQ", "Pre-upgrade capture path", f"Not found: {cp}"))
        elif cp.is_file():
            results.append(("PASS", "REQ", "Pre-upgrade capture file", f"{cp.name} ({cp.stat().st_size / 1024:.1f} KB)"))
        elif cp.is_dir():
            cnt = len([f for f in cp.rglob("*") if f.is_file() and f.suffix.lower() in {".txt", ".log"}])
            if cnt:
                results.append(("PASS", "REQ", "Pre-upgrade capture dir", f"{cnt} capture file(s)"))
            else:
                required_failed = True
                results.append(("FAIL", "REQ", "Pre-upgrade capture dir", f"No .txt/.log files in {cp}"))

    for sname in ("huawei-datacom-advisor", "huawei-cutover-and-diff", "huawei-netops-collector", "huawei-network-inspection"):
        found = find_skill(sname)
        results.append(("PASS" if found else "INFO", "OPT", f"Skill: {sname}", str(found) if found else "Not installed (optional)"))

    print(f"=== huawei-device-upgrade Environment Check ({platform.system()} {platform.machine()}) ===")
    for status, level, item, detail in results:
        print(f"[{status:4s}] ({level}) {item:34s} : {detail}")

    print("\nUpgrade safety reminders:")
    print("  - Verify target version, patch, and transition jump path in Huawei Release Notes / Upgrade Guide.")
    print("  - Keep original running .cc package in Flash until post-upgrade verification passes.")

    if required_failed:
        print("\nRESULT: BLOCKED — fix FAIL (REQ) items above before proceeding.")
        return 1
    print("\nRESULT: READY — all required local checks passed.")
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if not stream.isatty() and hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    raise SystemExit(main())
