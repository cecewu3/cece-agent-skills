#!/usr/bin/env python3
"""Pre-flight local environment checker for huawei-boq-review.

Uses Python standard library only. Verifies Python 3.8+, bundled review_boq.py,
companion huawei-datacom-advisor skill, optional Excel viewers, and optional BOQ path.
"""

from __future__ import annotations

import argparse
import pathlib
import platform
import shutil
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
        description="Check local environment readiness for huawei-boq-review."
    )
    parser.add_argument("--boq", help="Optional path to a .xlsx or .csv BOQ file to pre-validate.")
    args = parser.parse_args()

    results: list[tuple[str, str, str, str]] = []
    required_failed = False

    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    if sys.version_info >= (3, 8):
        results.append(("PASS", "REQ", "Python 3 (>=3.8)", py_ver))
    else:
        required_failed = True
        results.append(("FAIL", "REQ", "Python 3 (>=3.8)", f"Found {py_ver}; requires Python 3.8+"))

    if not pathlib.Path(__file__).with_name("reuse.py").is_file():
        results.append(("FAIL", "REQ", "reuse.py", "Missing offline tool. Review package contents."))
        required_failed = True

    reviewer = pathlib.Path(__file__).resolve().parent / "review_boq.py"
    if reviewer.is_file():
        results.append(("PASS", "REQ", "review_boq.py", str(reviewer)))
    else:
        required_failed = True
        results.append(("FAIL", "REQ", "review_boq.py", "Missing bundled scripts/review_boq.py"))

    if args.boq:
        bp = pathlib.Path(args.boq).expanduser().resolve()
        if not bp.is_file():
            required_failed = True
            results.append(("FAIL", "REQ", "BOQ file", f"Not found: {bp}"))
        elif bp.suffix.lower() == ".xlsx":
            if zipfile.is_zipfile(bp):
                results.append(("PASS", "REQ", "BOQ .xlsx file", f"{bp.name} ({bp.stat().st_size / 1024:.1f} KB, valid zip)"))
            else:
                required_failed = True
                results.append(("FAIL", "REQ", "BOQ .xlsx file", f"{bp.name} is not a valid OpenXML .xlsx archive"))
        elif bp.suffix.lower() == ".csv":
            results.append(("PASS", "REQ", "BOQ .csv file", f"{bp.name} ({bp.stat().st_size / 1024:.1f} KB)"))
        else:
            required_failed = True
            results.append(("FAIL", "REQ", "BOQ file format", f"Unsupported extension '{bp.suffix}'; use .xlsx or .csv"))

    for sname in ("huawei-datacom-advisor", "huawei-campus-network-planning", "huawei-dcn-network-planning", "huawei-ftto-network-planning"):
        found = find_skill(sname)
        results.append(("PASS" if found else "INFO", "OPT", f"Skill: {sname}", str(found) if found else "Not installed (optional)"))

    ego = shutil.which("ego-browser")
    results.append(("PASS" if ego else "INFO", "OPT", "ego-browser (for live Info-Finder)", ego or "Not in PATH (offline BOQ review still works)"))

    print(f"=== huawei-boq-review Environment Check ({platform.system()} {platform.machine()}) ===")
    for status, level, item, detail in results:
        print(f"[{status:4s}] ({level}) {item:36s} : {detail}")

    print("\nGuardrails:")
    print("  - Offline structural checks run locally; chain to huawei-datacom-advisor for live power/optics/License/EoX ground truth.")
    print("  - Never commit customer commercial BOQ files containing pricing to Git.")

    if required_failed:
        print("\nRESULT: BLOCKED — fix FAIL (REQ) items above before reviewing BOQ.")
        return 1
    print("\nRESULT: READY — all required local checks passed.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
