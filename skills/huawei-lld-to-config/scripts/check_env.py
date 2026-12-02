#!/usr/bin/env python3
"""Pre-flight local environment checker for huawei-lld-to-config.

Uses Python standard library only. Verifies Python 3.8+, bundled lld_to_cfg.py,
optional LLD .xlsx or CSV directory, and companion Huawei skills.
"""

from __future__ import annotations

import argparse
import pathlib
import platform
import sys
import zipfile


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
        description="Check local environment readiness for huawei-lld-to-config."
    )
    parser.add_argument("--lld", help="Optional path to an LLD .xlsx file or CSV directory.")
    args = parser.parse_args()

    results: list[tuple[str, str, str, str]] = []
    required_failed = False

    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    if sys.version_info >= (3, 8):
        results.append(("PASS", "REQ", "Python 3 (>=3.8)", py_ver))
    else:
        required_failed = True
        results.append(("FAIL", "REQ", "Python 3 (>=3.8)", f"Found {py_ver}; requires Python 3.8+"))

    gen_script = pathlib.Path(__file__).resolve().parent / "lld_to_cfg.py"
    if gen_script.is_file():
        results.append(("PASS", "REQ", "lld_to_cfg.py", str(gen_script)))
    else:
        required_failed = True
        results.append(("FAIL", "REQ", "lld_to_cfg.py", "Missing bundled scripts/lld_to_cfg.py"))

    if args.lld:
        lp = pathlib.Path(args.lld).expanduser().resolve()
        if not lp.exists():
            required_failed = True
            results.append(("FAIL", "REQ", "LLD input path", f"Not found: {lp}"))
        elif lp.is_file() and lp.suffix.lower() == ".xlsx":
            if zipfile.is_zipfile(lp):
                results.append(("PASS", "REQ", "LLD .xlsx workbook", f"{lp.name} ({lp.stat().st_size / 1024:.1f} KB)"))
            else:
                required_failed = True
                results.append(("FAIL", "REQ", "LLD .xlsx workbook", "Invalid .xlsx archive"))
        elif lp.is_dir():
            csvs = list(lp.glob("*.csv"))
            if csvs:
                results.append(("PASS", "REQ", "LLD CSV directory", f"{len(csvs)} CSV file(s)"))
            else:
                required_failed = True
                results.append(("FAIL", "REQ", "LLD CSV directory", f"No .csv files in {lp}"))
        else:
            required_failed = True
            results.append(("FAIL", "REQ", "LLD input path", "Expected .xlsx file or directory of .csv files"))

    for sname in ("huawei-config-security-audit", "huawei-campus-network-planning", "huawei-dcn-network-planning", "huawei-cutover-and-diff"):
        found = find_skill(sname)
        results.append(("PASS" if found else "INFO", "OPT", f"Skill: {sname}", str(found) if found else "Not installed (optional)"))

    print(f"=== huawei-lld-to-config Environment Check ({platform.system()} {platform.machine()}) ===")
    for status, level, item, detail in results:
        print(f"[{status:4s}] ({level}) {item:34s} : {detail}")

    print("\nCode-generation guardrails:")
    print("  - Generated .cfg files use <ROTATE_STRONG_PASSWORD> placeholders; inject real secrets only at staging.")
    print("  - Always pass generated configs through huawei-config-security-audit before live cutover.")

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
