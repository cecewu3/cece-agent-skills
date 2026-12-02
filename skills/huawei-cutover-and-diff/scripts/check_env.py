#!/usr/bin/env python3
"""Pre-flight local environment checker for huawei-cutover-and-diff.

Uses Python standard library only. Verifies Python 3.8+, bundled diff_cutover.py,
optional Pre/Post capture paths, and sibling Huawei skills.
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
        description="Check local environment readiness for huawei-cutover-and-diff."
    )
    parser.add_argument("--pre", help="Optional Pre-cutover capture file or directory to verify.")
    parser.add_argument("--post", help="Optional Post-cutover capture file or directory to verify.")
    args = parser.parse_args()

    results: list[tuple[str, str, str, str]] = []
    required_failed = False

    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    if sys.version_info >= (3, 8):
        results.append(("PASS", "REQ", "Python 3 (>=3.8)", py_ver))
    else:
        required_failed = True
        results.append(("FAIL", "REQ", "Python 3 (>=3.8)", f"Found {py_ver}; requires Python 3.8+"))

    diff_script = pathlib.Path(__file__).resolve().parent / "diff_cutover.py"
    if diff_script.is_file():
        results.append(("PASS", "REQ", "diff_cutover.py", str(diff_script)))
    else:
        required_failed = True
        results.append(("FAIL", "REQ", "diff_cutover.py", "Missing bundled scripts/diff_cutover.py"))

    for label, raw_path in (("Pre-cutover path", args.pre), ("Post-cutover path", args.post)):
        if not raw_path:
            continue
        p = pathlib.Path(raw_path).expanduser().resolve()
        if not p.exists():
            required_failed = True
            results.append(("FAIL", "REQ", label, f"Not found: {p}"))
        elif p.is_file():
            results.append(("PASS", "REQ", label, f"File {p.name} ({p.stat().st_size / 1024:.1f} KB)"))
        elif p.is_dir():
            cnt = len([f for f in p.iterdir() if f.is_file() and f.suffix.lower() in {".txt", ".log", ".cfg"}])
            if cnt:
                results.append(("PASS", "REQ", label, f"Directory with {cnt} capture file(s)"))
            else:
                required_failed = True
                results.append(("FAIL", "REQ", label, f"No .txt/.log/.cfg files in {p}"))

        else:
            required_failed = True
            results.append(("FAIL", "REQ", label, "Expected a regular capture file or directory."))

    for sname in ("huawei-config-security-audit", "huawei-config-translation", "huawei-netops-collector", "huawei-network-inspection"):
        found = find_skill(sname)
        results.append(("PASS" if found else "INFO", "OPT", f"Skill: {sname}", str(found) if found else "Not installed (optional)"))

    print(f"=== huawei-cutover-and-diff Environment Check ({platform.system()} {platform.machine()}) ===")
    for status, level, item, detail in results:
        print(f"[{status:4s}] ({level}) {item:34s} : {detail}")

    print("\nCutover safety reminders:")
    print("  - Always archive Pre-cutover baseline captures BEFORE touching live production devices.")
    print("  - Use sanitized copies in an authorized local directory. Keep customer captures out of Git.")

    if required_failed:
        print("\nRESULT: BLOCKED — fix FAIL (REQ) items above before proceeding.")
        return 1
    print("\nRESULT: READY — all required local checks passed.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
