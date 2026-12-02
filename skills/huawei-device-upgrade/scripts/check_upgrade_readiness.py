#!/usr/bin/env python3
"""Deterministic pre-upgrade readiness auditor for Huawei VRP5 / VRP8 / YunShan devices.

Uses Python standard library only. Parses pre-upgrade capture logs containing
'display version', 'display startup', 'display patch-information', 'dir',
'display device', and HA status ('display stack', 'display css status',
'display m-lag', 'display hrp state') and outputs a GO / NO-GO readiness report.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import re
import sys
from dataclasses import asdict, dataclass
from typing import Any

PAGING_RE = re.compile(r"----\s*More\s*----[\x08\s]*", re.IGNORECASE)
ANSI_RE = re.compile(r"\x1b\[[0-9;]*[a-zA-Z]")


@dataclass
class CheckFinding:
    severity: str  # P0 (NO-GO), P1 (WARN), INFO
    category: str
    title: str
    evidence: str
    action: str


def clean_text(raw: str) -> str:
    return PAGING_RE.sub("\n", ANSI_RE.sub("", raw)).replace("\r\n", "\n")


def parse_free_space_mb(text: str) -> list[tuple[str, float, float]]:
    """Extract (storage_label, total_mb, free_mb) from Huawei 'dir' output lines."""
    results: list[tuple[str, float, float]] = []
    cur_label = "flash:"
    dir_hdr_re = re.compile(r"Directory\s+of\s+(\S+)", re.IGNORECASE)
    # Patterns:
    # 1) 1024000 KB total (412000 KB free)
    # 2) 1,024,000 KB total (412,000 KB free)
    # 3) 2048 MB total (800 MB free)
    # 4) 1048576000 bytes total (209715200 bytes free)
    space_re = re.compile(
        r"([\d,]+(?:\.\d+)?)\s*(KB|MB|GB|bytes?)\s+total\s*\(\s*([\d,]+(?:\.\d+)?)\s*(KB|MB|GB|bytes?)\s+free\s*\)",
        re.IGNORECASE,
    )

    def to_mb(val_s: str, unit: str) -> float:
        val = float(val_s.replace(",", ""))
        u = unit.lower()
        if u.startswith("gb"):
            return val * 1024.0
        if u.startswith("mb"):
            return val
        if u.startswith("kb"):
            return val / 1024.0
        return val / (1024.0 * 1024.0)

    for ln in text.splitlines():
        m_dir = dir_hdr_re.search(ln)
        if m_dir:
            cur_label = m_dir.group(1)
        m_sp = space_re.search(ln)
        if m_sp:
            tot = to_mb(m_sp.group(1), m_sp.group(2))
            free = to_mb(m_sp.group(3), m_sp.group(4))
            results.append((cur_label, tot, free))
    return results


def audit_device_log(name: str, raw_text: str, image_size_mb: float, margin_ratio: float,
                     topology: str = "unknown", confirmed_size: bool = True) -> dict[str, Any]:
    text = clean_text(raw_text)
    lines = text.splitlines()
    findings: list[CheckFinding] = []

    # 1. Version & Sysname
    version = "Unknown"
    m_ver = re.search(r"VRP\s*\(R\)\s*software,\s*Version\s+([^\r\n]+)", text, re.IGNORECASE)
    if not m_ver:
        m_ver = re.search(r"^\s*Version\s+(\d+\.\d+[^\r\n]*)", text, re.MULTILINE | re.IGNORECASE)
    if m_ver:
        version = m_ver.group(1).strip()

    sysname = name
    m_sys = re.search(r"^\s*<([^>]+)>", text, re.MULTILINE)
    if m_sys:
        sysname = m_sys.group(1).strip()

    missing = []
    if version == "Unknown":
        missing.append("running version")
    if not confirmed_size:
        missing.append("actual target image size (--image-size-mb)")
    if topology != "standalone":
        missing.append("topology, member inventory, failover readiness and per-member storage verified by engineer")
    prompts = set(re.findall(r"^\s*<([^<>\r\n]+)>", text, re.MULTILINE))
    if len(prompts) > 1:
        missing.append("one consistent device per capture")

    # 2. Startup consistency
    startup_sw = None
    next_sw = None
    saved_cfg = None
    next_cfg = None
    for ln in lines:
        m1 = re.search(r"^\s*Startup\s+system\s+software\s*:\s*(\S+)", ln, re.IGNORECASE)
        if m1:
            startup_sw = m1.group(1)
        m2 = re.search(r"^\s*Next\s+startup\s+system\s+software\s*:\s*(\S+)", ln, re.IGNORECASE)
        if m2:
            next_sw = m2.group(1)
        m3 = re.search(r"^\s*Startup\s+saved-configuration\s+file\s*:\s*(\S+)", ln, re.IGNORECASE)
        if m3:
            saved_cfg = m3.group(1)
        m4 = re.search(r"^\s*Next\s+startup\s+saved-configuration\s+file\s*:\s*(\S+)", ln, re.IGNORECASE)
        if m4:
            next_cfg = m4.group(1)

    for label, value in (("current startup software", startup_sw), ("next startup software", next_sw),
                         ("current startup config", saved_cfg), ("next startup config", next_cfg)):
        if not value or value.casefold() in {"null", "none", "-", "n/a", "unknown"}:
            missing.append(label)
    if saved_cfg and saved_cfg.lower() in ("null", "none"):
        findings.append(
            CheckFinding(
                "P0",
                "Startup-Config",
                "Current startup saved-configuration is NULL",
                f"Startup saved-configuration file: {saved_cfg}",
                "Run `save` and verify `display startup` before upgrading so config is not lost on reboot.",
            )
        )
    if next_cfg and next_cfg.lower() in ("null", "none"):
        findings.append(
            CheckFinding(
                "P0",
                "Startup-Config",
                "Next startup saved-configuration is NULL",
                f"Next startup saved-configuration file: {next_cfg}",
                "Execute `save` and verify `startup saved-configuration <file.zip/cfg>` before reboot.",
            )
        )
    elif saved_cfg and next_cfg and saved_cfg != next_cfg:
        findings.append(
            CheckFinding(
                "P0",
                "Startup-Config",
                "Current vs Next startup saved-configuration filename mismatch",
                f"current={saved_cfg} vs next={next_cfg}",
                "Confirm intended startup configuration file before rebooting.",
            )
        )
    if startup_sw and next_sw and startup_sw != next_sw:
        findings.append(
            CheckFinding(
                "P1",
                "Startup-Software",
                "Next startup system software already differs from currently running software",
                f"current={startup_sw} vs next={next_sw}",
                "Confirm whether a prior staged upgrade is pending before overwriting next-startup software.",
            )
        )

    # 3. Flash free space check
    required_mb = image_size_mb * margin_ratio
    storages = parse_free_space_mb(text)
    if not storages:
        findings.append(
            CheckFinding(
                "P1",
                "Storage",
                "No 'dir' storage free-space output detected in capture",
                "Missing `dir` / `dir flash:` summary line",
                f"Request offline `dir` evidence from every MPU/member slot and confirm >= {required_mb} MB free before uploading target image.",
            )
        )
    else:
        for label, tot_mb, free_mb in storages:
            if not (0 < tot_mb and required_mb <= free_mb <= tot_mb):
                findings.append(
                    CheckFinding(
                        "P0",
                        "Storage",
                        f"Insufficient free Flash space on {label}",
                        f"free={free_mb} MB < required {required_mb} MB (image={image_size_mb} MB × {margin_ratio})",
                        "Have the authorized operator verify storage on each slot and review an approved space or alternate-storage plan.",
                    )
                )

    # 4. Hardware health ('display device')
    fault_re = re.compile(r"\b(Fault|Unregistered|Offline|Abnormal|Fail|NotPresent|Mismatch)\b", re.IGNORECASE)
    device_section = False
    hardware_observed = False
    for line_number, ln in enumerate(lines, 1):
        low = ln.lower()
        cmd = re.match(r"^\s*(?:<[^<>]+>|\[[^\]]+\])?\s*(display\b.*|dir\b.*)$", low)
        if cmd:
            device_section = cmd.group(1).strip() == "display device"
            continue
        hardware_row = device_section and bool(re.match(r"^\s*\d+\s+\S+", ln))
        if hardware_row and re.search(r"\b(normal|registered|online|present|active|standby)\b", low):
            hardware_observed = True
        if (hardware_row or any(k in low for k in ("slot", "pwr", "fan", "mpu", "lpu", "sfu", "srpu"))) and fault_re.search(ln):
            findings.append(
                CheckFinding(
                    "P0",
                    "Hardware",
                    "Hardware slot / power / fan abnormal state detected",
                    f"Capture line {line_number}",
                    "Resolve hardware fault before upgrading; never upgrade a chassis with degraded MPU/LPU/PSU.",
                )
            )

    if not hardware_observed:
        missing.append("recognized slot health rows from display device")

    # 5. HA sync checks (iStack / CSS / M-LAG / HRP / Switchover)
    for line_number, ln in enumerate(lines, 1):
        low = ln.lower()
        if "hrp" in low and ("abnormal" in low or "invalid" in low or "peer state: down" in low):
            findings.append(
                CheckFinding(
                    "P0",
                    "HA-Sync",
                    "HRP heartbeat or peer state abnormal",
                    f"Capture line {line_number}",
                    "Restore healthy HRP synchronization before starting standby firewall upgrade.",
                )
            )
        if ("m-lag" in low or "dfs" in low) and any(bad in low for bad in ("down", "inactive", "abnormal", "failed")):
            if "interface" not in low:
                findings.append(
                    CheckFinding(
                        "P0",
                        "HA-Sync",
                        "M-LAG / DFS Group abnormal state detected",
                        f"Capture line {line_number}",
                        "Verify M-LAG Peer-Link and DAD heartbeat are healthy before rolling upgrade.",
                    )
                )
        if "switchover" in low and ("not ready" in low or "fail" in low or "disabled" in low):
            findings.append(
                CheckFinding(
                    "P0",
                    "HA-Sync",
                    "MPU switchover / ISSU state not ready",
                    f"Capture line {line_number}",
                    "Wait for standby MPU batch synchronization to reach Ready before initiating ISSU.",
                )
            )

    if missing:
        findings.append(CheckFinding("P1", "Coverage", "Missing or unverified evidence",
                                     ", ".join(missing), "Supply a complete sanitized capture and verify topology-specific prerequisites."))
    p0 = sum(1 for f in findings if f.severity == "P0")
    p1 = sum(1 for f in findings if f.severity == "P1")
    verdict = "NO-GO" if p0 > 0 else ("HOLD" if p1 > 0 else "GO")

    return {
        "device": sysname,
        "file": name,
        "version": version,
        "startup_sw": startup_sw,
        "next_sw": next_sw,
        "saved_cfg": saved_cfg,
        "next_cfg": next_cfg,
        "storages": [{"label": l, "total_mb": t, "free_mb": f} for l, t, f in storages],
        "required_free_mb": required_mb,
        "verdict": verdict,
        "counts": {"P0": p0, "P1": p1},
        "findings": [asdict(f) for f in findings],
    }


def render_markdown(reports: list[dict[str, Any]], image_size_mb: float) -> str:
    nogo = sum(1 for r in reports if r["verdict"] == "NO-GO")
    overall = "NO-GO (BLOCKED)" if nogo > 0 else ("HOLD" if any(r["verdict"] == "HOLD" for r in reports) else "GO (offline checks only)")
    out = [
        "# 华为网络设备版本升级前就绪度自动预检报告",
        "",
        f"- **检查设备数**：`{len(reports)}` | **目标镜像估算大小**：`{image_size_mb} MB` | **总体结论**：**{overall}**",
        "",
        "## 1. 设备就绪总览",
        "| 设备 | 判定 | 当前版本 | 启动软件 (现→下) | 启动配置 (现→下) | Flash 剩余空间 (MB) | P0 | P1 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in reports:
        st_str = ", ".join(f"{s['label']}={s['free_mb']}" for s in r["storages"]) or "未采集"
        out.append(
            f"| `{r['device']}` | **{r['verdict']}** | `{r['version']}` | "
            f"`{r['startup_sw'] or '-'}` → `{r['next_sw'] or '-'}` | "
            f"`{r['saved_cfg'] or '-'}` → `{r['next_cfg'] or '-'}` | `{st_str}` | {r['counts']['P0']} | {r['counts']['P1']} |"
        )
    out.append("")

    for r in reports:
        out.append(f"## 2. 设备明细：`{r['device']}` (`{r['verdict']}`)")
        if not r["findings"]:
            out.append("- 所覆盖的本地检查未见阻断项；正式放行须由获授权工程师核验版本路径、签名、备份及窗口后决定。\n")
            continue
        out.append("| 级别 | 类别 | 问题 | 证据 | 处置要求 |")
        out.append("| --- | --- | --- | --- | --- |")
        for f in r["findings"]:
            ev = f["evidence"].replace("|", "\\|")
            act = f["action"].replace("|", "\\|")
            out.append(f"| **{f['severity']}** | {f['category']} | {f['title']} | `{ev}` | {act} |")
        out.append("")
    return "\n".join(out)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="Audit Huawei pre-upgrade display logs for Flash space, startup consistency, hardware health, and HA sync."
    )
    parser.add_argument("path", help="Pre-upgrade capture file or directory.")
    parser.add_argument("--image-size-mb", type=float, help="Actual target image size in MB; omitted size yields HOLD.")
    parser.add_argument("--margin", type=float, default=1.2, help="Safety multiplier for free Flash space (default: 1.2).")
    parser.add_argument("--json", action="store_true", help="Output JSON instead of Markdown.")
    parser.add_argument("-o", "--output", help="Optional output file path.")
    parser.add_argument("--topology", choices=("standalone", "ha", "unknown"), default="unknown",
                        help="HA and unknown topologies require human verification and yield at least HOLD.")
    args = parser.parse_args(argv[1:])
    if args.image_size_mb is not None and not (math.isfinite(args.image_size_mb) and args.image_size_mb > 0):
        parser.error("--image-size-mb must be finite and positive")
    if not math.isfinite(args.margin) or args.margin < 1.2:
        parser.error("--margin must be finite and at least 1.2")
    estimate = args.image_size_mb or 200.0
    if not math.isfinite(estimate * args.margin):
        parser.error("size multiplied by margin must be finite")
    if pathlib.Path(args.path).expanduser().is_symlink():
        parser.error("expected a regular file or directory, not a symbolic link")

    target = pathlib.Path(args.path).expanduser().resolve()
    if target.is_file():
        files = [target]
    elif target.is_dir():
        entries = list(target.rglob("*"))
        if any(p.is_symlink() for p in entries):
            parser.error("capture directory contains a symbolic link")
        files = sorted(p for p in entries if p.is_file() and p.suffix.lower() in {".txt", ".log"})
    else:
        print(f"[ERROR] Path not found: {target}", file=sys.stderr)
        return 1

    if not files:
        print(f"[ERROR] No .txt/.log capture files found under {target}", file=sys.stderr)
        return 1

    reports = [
        audit_device_log(
            f.stem,
            f.read_text(encoding="utf-8", errors="replace"),
            estimate,
            args.margin,
            args.topology,
            args.image_size_mb is not None,
        )
        for f in files
    ]
    payload = {
        "image_size_mb": args.image_size_mb,
        "advisory_only": True,
        "device_count": len(reports),
        "overall_verdict": (
            "NO-GO"
            if any(r["verdict"] == "NO-GO" for r in reports)
            else ("HOLD" if any(r["verdict"] == "HOLD" for r in reports) else "GO")
        ),
        "devices": reports,
    }
    rendered = json.dumps(payload, ensure_ascii=False, indent=2) if args.json else render_markdown(reports, estimate)

    if args.output:
        out_path = pathlib.Path(args.output).expanduser()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with out_path.open("x", encoding="utf-8") as stream:
                stream.write(rendered)
        except OSError as exc:
            print(f"[ERROR] Cannot create new report: {exc}", file=sys.stderr)
            return 1
        print(f"Wrote upgrade readiness report to {out_path}", file=sys.stderr)
    else:
        print(rendered)
    return 0 if payload["overall_verdict"] == "GO" else 3


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if not stream.isatty() and hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    raise SystemExit(main(sys.argv))
