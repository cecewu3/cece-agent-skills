#!/usr/bin/env python3
"""Pre-flight local environment checker for huawei-nce-api-ops.

Uses Python standard library only. Checks Python 3.8+, SSL/TLS support,
bundled nce_client.py,
and companion Huawei skills.
"""

from __future__ import annotations

import argparse
import pathlib
import platform
import ssl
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
        description="Check local environment readiness for huawei-nce-api-ops."
    )
    parser.parse_args()

    results: list[tuple[str, str, str, str]] = []
    required_failed = False

    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    if sys.version_info >= (3, 8):
        results.append(("PASS", "REQ", "Python 3 (>=3.8)", py_ver))
    else:
        required_failed = True
        results.append(("FAIL", "REQ", "Python 3 (>=3.8)", f"Found {py_ver}; requires Python 3.8+"))

    results.append(("PASS", "REQ", "SSL/TLS stdlib", ssl.OPENSSL_VERSION))

    client = pathlib.Path(__file__).resolve().parent / "nce_client.py"
    if client.is_file():
        results.append(("PASS", "REQ", "nce_client.py", str(client)))
    else:
        required_failed = True
        results.append(("FAIL", "REQ", "nce_client.py", "Missing bundled scripts/nce_client.py"))

    for sname in ("huawei-campus-network-planning", "huawei-sdwan-network-planning", "huawei-cloudfabric-dcn-planning", "huawei-boq-review"):
        found = find_skill(sname)
        results.append(("PASS" if found else "INFO", "OPT", f"Skill: {sname}", str(found) if found else "Not installed (optional)"))

    print(f"=== huawei-nce-api-ops Environment Check ({platform.system()} {platform.machine()}) ===")
    for status, level, item, detail in results:
        print(f"[{status:4s}] ({level}) {item:34s} : {detail}")

    print("Controller access and tenant authorization are checked by the operator separately.")

    if required_failed:
        print("\nRESULT: BLOCKED — fix FAIL (REQ) items above before proceeding.")
        return 1
    print("\nRESULT: READY — all required local checks passed.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
