#!/usr/bin/env python3
"""Pre-flight local environment checker for huawei-netops-collector.

Uses Python standard library only. Checks Python 3.8+, bundled collect_and_pack.py,
optional netmiko for live SSH collection, system ssh client, and companion skills.
"""

from __future__ import annotations

import importlib.util
import pathlib
import platform
import shutil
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

    collector = pathlib.Path(__file__).resolve().parent / "collect_and_pack.py"
    if collector.is_file():
        results.append(("PASS", "REQ", "collect_and_pack.py", str(collector)))
    else:
        required_failed = True
        results.append(("FAIL", "REQ", "collect_and_pack.py", "Missing bundled scripts/collect_and_pack.py"))

    for pkg in ("netmiko",):
        found = importlib.util.find_spec(pkg) is not None
        results.append(
            (
                "PASS" if found else "INFO",
                "OPT",
                f"Python pkg: {pkg}",
                "Installed (live SSH collect enabled)" if found else "Not installed (offline render/sanitize/pack-o3 still works)",
            )
        )

    ssh_bin = shutil.which("ssh")
    results.append(("PASS" if ssh_bin else "INFO", "OPT", "System ssh CLI", ssh_bin or "Not found"))

    for sname in ("huawei-network-inspection", "huawei-cutover-and-diff", "huawei-config-security-audit", "huawei-device-upgrade"):
        found = find_skill(sname)
        results.append(("PASS" if found else "INFO", "OPT", f"Skill: {sname}", str(found) if found else "Not installed (optional)"))

    print(f"=== huawei-netops-collector Environment Check ({platform.system()} {platform.machine()}) ===")
    for status, level, item, detail in results:
        print(f"[{status:4s}] ({level}) {item:34s} : {detail}")

    print("\nSecurity guardrails:")
    print("  - Strict read-only non-abbreviated whitelist enforced; write/config/reboot commands are rejected.")
    print("  - Never store passwords in CSV files, CLI flags, or Git; use a trusted local prompt or injected environment.")

    if required_failed:
        print("\nRESULT: BLOCKED — fix FAIL (REQ) items above before proceeding.")
        return 1
    print("\nRESULT: READY — all required local checks passed.")
    return 0


if __name__ == "__main__":
    if not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
