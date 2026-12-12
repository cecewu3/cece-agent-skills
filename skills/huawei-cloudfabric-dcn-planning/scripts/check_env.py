#!/usr/bin/env python3
"""Pre-flight local environment checker for huawei-cloudfabric-dcn-planning.

Uses Python standard library only. Verifies Python 3.8+, bundled calc_fabric_plan.py,
and optional companion Huawei skills.
"""

from __future__ import annotations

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
    results: list[tuple[str, str, str, str]] = []
    required_failed = False

    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    if sys.version_info >= (3, 8):
        results.append(("PASS", "REQ", "Python 3 (>=3.8)", py_ver))
    else:
        required_failed = True
        results.append(("FAIL", "REQ", "Python 3 (>=3.8)", f"Found {py_ver}; requires Python 3.8+"))

    calc = pathlib.Path(__file__).resolve().parent / "calc_fabric_plan.py"
    if calc.is_file():
        results.append(("PASS", "REQ", "calc_fabric_plan.py", str(calc)))
    else:
        required_failed = True
        results.append(("FAIL", "REQ", "calc_fabric_plan.py", "Missing bundled scripts/calc_fabric_plan.py"))

    for sname in ("huawei-datacom-advisor", "huawei-dcn-network-planning", "huawei-boq-review", "huawei-lld-to-config", "huawei-config-security-audit"):
        found = find_skill(sname)
        results.append(("PASS" if found else "INFO", "OPT", f"Skill: {sname}", str(found) if found else "Not installed (optional)"))

    print(f"=== huawei-cloudfabric-dcn-planning Environment Check ({platform.system()} {platform.machine()}) ===")
    for status, level, item, detail in results:
        print(f"[{status:4s}] ({level}) {item:34s} : {detail}")

    print("\nDesign guardrails:")
    print("  - Verify CloudEngine port counts, breakout limits, optics & RoCEv2 ECN thresholds via huawei-datacom-advisor & Support Bookshelf.")
    print("  - For traditional L2 M-LAG / pure-routing IP DCN (O3 GT2021113004), use huawei-dcn-network-planning instead.")

    if required_failed:
        print("\nRESULT: BLOCKED — fix FAIL (REQ) items above before proceeding.")
        return 1
    print("\nRESULT: READY — all required local checks passed.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
