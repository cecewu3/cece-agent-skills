#!/usr/bin/env python3
"""Pre-flight local environment & optional CAD drawing checker for huawei-ftto-network-planning.

Checks required and optional tools, skills, and HTTPS reachability to Huawei
O3 Community, FTTO Planner Portal, Uniportal, and Optical Info-Finder before
starting the Phase 0 interview or browser automation. Optionally validates local
DXF/DWG/PDF floorplans against FTTO Planner's official CAD import checklist
(AutoCAD 2007+ AC1021 version and coordinate bounds [-20037508.34, 20037508.34]).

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

ACAD_VERSION_MAP = {
    "AC1009": ("AutoCAD R11/R12", False),
    "AC1012": ("AutoCAD R13", False),
    "AC1014": ("AutoCAD R14", False),
    "AC1015": ("AutoCAD 2000/2002", False),
    "AC1018": ("AutoCAD 2004/2005/2006", False),
    "AC1021": ("AutoCAD 2007/2008/2009", True),
    "AC1024": ("AutoCAD 2010/2011/2012", True),
    "AC1027": ("AutoCAD 2013-2017", True),
    "AC1032": ("AutoCAD 2018+", True),
}
MAX_COORD_ABS = 20037508.34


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
        headers={"User-Agent": "Mozilla/5.0 (huawei-ftto-network-planning-preflight)"},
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


def detect_local_apps() -> list[str]:
    found: list[str] = []
    system = platform.system()
    if system == "Darwin":
        app_dirs = [pathlib.Path("/Applications"), pathlib.Path.home() / "Applications"]
        targets = [
            "Microsoft Excel.app",
            "WPS Office.app",
            "wpsoffice.app",
            "LibreOffice.app",
            "AutoCAD.app",
            "AutoCAD LT.app",
            "LibreCAD.app",
            "QCAD.app",
            "DraftSight.app",
            "Preview.app",
        ]
        for d in app_dirs:
            for t in targets:
                if (d / t).exists() and t[:-4] not in found:
                    found.append(t[:-4])
        if pathlib.Path("/System/Applications/Preview.app").exists() and "Preview" not in found:
            found.append("Preview")
    else:
        for exe, label in [
            ("soffice", "LibreOffice"),
            ("libreoffice", "LibreOffice"),
            ("librecad", "LibreCAD"),
            ("qcad", "QCAD"),
            ("wps", "WPS Office"),
            ("et", "WPS Spreadsheets"),
        ]:
            if shutil.which(exe) and label not in found:
                found.append(label)
    return found


def check_drawing_file(path_str: str) -> list[tuple[str, str, str, str]]:
    """Validate local DXF/DWG/PDF floorplan against FTTO Planner import rules."""
    p = pathlib.Path(path_str).expanduser().resolve()
    out: list[tuple[str, str, str, str]] = []
    if not p.is_file():
        return [("FAIL", "CAD", "Drawing file", f"Not found: {p}")]

    ext = p.suffix.lower()
    if ext not in {".dxf", ".dwg", ".pdf"}:
        return [
            (
                "FAIL",
                "CAD",
                "Drawing format",
                f"Unsupported extension '{ext}' (FTTO Planner supports .dxf, .dwg, and .pdf).",
            )
        ]
    out.append(("PASS", "CAD", "Drawing format", f"{p.name} ({p.stat().st_size:,} bytes)"))

    if ext == ".pdf":
        out.append(
            (
                "INFO",
                "CAD",
                "PDF scale check",
                "Supported (2026Q1+); verify floor scale bar manually after upload in FTTO Planner.",
            )
        )
        return out

    raw = p.read_bytes()
    if ext == ".dwg":
        code = raw[:6].decode("ascii", errors="ignore")
    else:
        m = re.search(rb"\$ACADVER\s+1\s+(AC\d{4})", raw[:65536])
        code = m.group(1).decode("ascii") if m else ""

    if code in ACAD_VERSION_MAP:
        label, supported = ACAD_VERSION_MAP[code]
        if supported:
            out.append(("PASS", "CAD", "CAD $ACADVER", f"{code} ({label}, >= AutoCAD 2007)"))
        else:
            out.append(
                (
                    "FAIL",
                    "CAD",
                    "CAD $ACADVER",
                    f"{code} ({label}) < AutoCAD 2007 (AC1021); re-save as CAD 2007+ to avoid garbled Chinese text.",
                )
            )
    elif code:
        out.append(("WARN", "CAD", "CAD $ACADVER", f"Unrecognized version code '{code}'; verify CAD 2007+ manually."))
    else:
        out.append(("WARN", "CAD", "CAD $ACADVER", "Could not detect $ACADVER header; verify CAD 2007+ manually."))

    if ext == ".dxf":
        try:
            lines = raw.decode("utf-8", errors="ignore").splitlines()
            max_abs = 0.0
            checked = 0
            for i in range(0, len(lines) - 1, 2):
                gc = lines[i].strip()
                if gc in {"10", "20", "11", "21"}:
                    try:
                        val = abs(float(lines[i + 1].strip()))
                        checked += 1
                        if val > max_abs:
                            max_abs = val
                    except ValueError:
                        pass
            if checked == 0:
                out.append(("INFO", "CAD", "DXF coordinates", "No 2D entity coordinates parsed; verify in CAD."))
            elif max_abs <= MAX_COORD_ABS:
                out.append(
                    (
                        "PASS",
                        "CAD",
                        "DXF coordinates",
                        f"Max |coord|={max_abs:,.2f} within [-{MAX_COORD_ABS:,.2f}, {MAX_COORD_ABS:,.2f}] ({checked} values)",
                    )
                )
            else:
                out.append(
                    (
                        "FAIL",
                        "CAD",
                        "DXF coordinates",
                        f"Max |coord|={max_abs:,.2f} exceeds {MAX_COORD_ABS:,.2f}; shift all layers toward origin (0,0) in CAD.",
                    )
                )
        except Exception as exc:  # noqa: BLE001
            out.append(("WARN", "CAD", "DXF coordinates", f"Could not scan coordinates ({exc})"))

    return out


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check local environment readiness (and optional CAD floorplan) for huawei-ftto-network-planning."
    )
    parser.add_argument(
        "--skip-network",
        action="store_true",
        help="Skip HTTPS reachability checks to Huawei O3 / FTTO Planner / Uniportal.",
    )
    parser.add_argument(
        "--check-drawing",
        metavar="PATH",
        help="Optional path to a .dxf/.dwg/.pdf floorplan to validate against FTTO Planner's CAD checklist.",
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

    # 3. Network reachability
    if args.offline or args.skip_network:
        results.append(("SKIP", "REQ", "Huawei O3 / FTTO Net", "Skipped by request"))
    else:
        req_urls = [
            ("O3 Community HTTPS", "https://cn.o3community.huawei.com/"),
            ("FTTO Planner Portal", "https://fttoplanner.partner.huawei.com/"),
            ("Huawei Uniportal HTTPS", "https://uniportal.huawei.com/"),
        ]
        for label, url in req_urls:
            ok, detail = check_url(url)
            if ok:
                results.append(("PASS", "REQ", label, detail))
            else:
                required_failed = True
                results.append(("FAIL", "REQ", label, f"Unreachable ({detail}); check network/proxy."))

        ok_info, detail_info = check_url("https://info.support.huawei.com/")
        results.append(
            (
                "PASS" if ok_info else "WARN",
                "OPT",
                "Optical Info-Finder",
                detail_info if ok_info else f"Unreachable ({detail_info}); needed only for PON链路预算器 cross-checks.",
            )
        )

    # 4. Optional skills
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

    # 5. Optional Git & Git LFS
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
                (
                    status,
                    "OPT",
                    "Git + Git LFS",
                    f"{gver} | git-lfs missing (needed if committing .xlsx/.dwg/.zip to LFS repo)",
                )
            )
    else:
        results.append(("INFO", "OPT", "Git + Git LFS", "git not found (only needed for repo archival)"))

    # 6. Optional local viewers (Office / CAD / PDF)
    apps = detect_local_apps()
    if apps:
        results.append(("PASS", "OPT", "Local Office/CAD apps", ", ".join(apps)))
    else:
        results.append(
            (
                "INFO",
                "OPT",
                "Local Office/CAD apps",
                "None auto-detected; install Excel/WPS/LibreOffice & AutoCAD/LibreCAD to inspect HLD/LLD & CAD exports.",
            )
        )

    # 7. Optional CAD drawing pre-check
    if args.check_drawing:
        cad_results = check_drawing_file(args.check_drawing)
        results.extend(cad_results)
        if any(st == "FAIL" for st, _, _, _ in cad_results):
            required_failed = True

    print(f"=== huawei-ftto-network-planning Environment Check ({platform.system()} {platform.machine()}) ===")
    for status, level, item, detail in results:
        print(f"[{status:4s}] ({level}) {item:24s} : {detail}")

    if args.offline:
        print("RESULT: LOCAL BLOCKED" if required_failed else "RESULT: LOCAL READY (browser and network untested)")
        return int(required_failed)

    print("\nManual prerequisites (verify with user):")
    print("  - Valid Huawei Uniportal / O3 account with FTTO Planner@eN Master (GT202511100001) permission.")
    print("    (If access is denied, use the official support channel on the O3 tool detail page.)")
    print("  - Customer data authorization before uploading real customer floorplans or network data.")

    if required_failed:
        print("\nRESULT: BLOCKED — fix FAIL items above before running FTTO Planner automation.")
        return 1
    print("\nRESULT: READY — all required local checks passed.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
