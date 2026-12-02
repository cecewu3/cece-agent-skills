#!/usr/bin/env python3
"""Memory-efficient streaming diagnostic log parser for Huawei VRP5 / VRP8 / YunShan.

Uses Python standard library only. Streams large 'display diagnostic-information',
'logbuffer', 'trapbuffer', 'display interface', 'display health', and
'display reboot-info' files (.txt/.log/.gz/.zip or directories), extracting:
  - Device identity & reboot forensics
  - CPU / Memory / Temperature / Fan / PSU anomalies
  - Interface CRC / Input-Output error / drop anomalies & Optical Rx/Tx alarms
  - Deduplicated Top-N Huawei alarm/log mnemonics (%%01MODULE/SEV/MNEMONIC)
  - Event category counters & an Info-Finder lookup queue for huawei-datacom-advisor
"""

from __future__ import annotations

import argparse
import gzip
import json
import pathlib
import re
import sys
import zipfile
import zlib

from local_inputs import MAX_BYTES, MAX_ENTRIES, ReadBudget, select_files, write_new
from collections import Counter
from dataclasses import asdict, dataclass
from typing import Any, Iterator

# Standard Huawei syslog/trap pattern: %%01L2IFPPI/4/MFLPVC(l)[...]: or %IFNET/4/LINK_STATE
MNEMONIC_RE = re.compile(r"(%%?\d*[A-Z0-9_]+/\d+/[A-Z0-9_]+)")
TIMESTAMP_RE = re.compile(r"([A-Z][a-z]{2}\s+\d{1,2}\s+\d{4}\s+\d{2}:\d{2}:\d{2}|\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})")
INTF_HDR_RE = re.compile(
    r"^\s*((?:GigabitEthernet|XGigabitEthernet|Ethernet|GE|XGE|10GE|25GE|40GE|100GE|400GE|Eth-Trunk|Vlanif)\d+(?:[/.:]\d+){0,4})"
    r"\s+current\s+state\s*:\s*\S+", re.IGNORECASE
)
# Keep known troubleshooting codes useful without copying arbitrary input strings.
KNOWN_MNEMONICS = {
    "MFLPVC", "MAC_FLAPPING", "LINK_STATE", "PHY_STATUS", "PORT_DOWN", "LINK_DOWN",
    "TC", "TC_RECEIVE", "ROOT_CHANGE", "NBR_CHANGE_E", "NBR_CHANGE", "STATE_CHANGE",
    "CPCAR_DROP_MPU", "AP_OFFLINE", "IF_STATE", "IF_STATE_CHANGE", "IF_DOWN", "IF_UP",
}
KNOWN_MODULES = {"L2IFPPI", "IFNET", "MSTP", "STP", "OSPF", "BGP", "ISIS", "DEFD", "WLAN", "PHY", "LACP", "HRP", "ENTITY"}

EVENT_BUCKETS: list[tuple[str, re.Pattern[str]]] = [
    ("Link Flap / Physical", re.compile(r"(LINK_STATE|IFNET|PHY_STATUS|PORT_DOWN|LINK_DOWN)", re.IGNORECASE)),
    ("MAC Flapping / L2 Loop", re.compile(r"(MFLPVC|MAC_FLAPPING|L2IFPPI|LOOPBACK|LDT)", re.IGNORECASE)),
    ("STP TC / Root Change", re.compile(r"(MSTP|STP_|TC_RECEIVE|ROOT_CHANGE|BPDU)", re.IGNORECASE)),
    ("OSPF / BGP / ISIS Routing", re.compile(r"(OSPF|BGP|ISIS|NBR_CHANGE|STATE_CHANGE|BACKWARD)", re.IGNORECASE)),
    ("Eth-Trunk / LACP / HA (M-LAG/CSS/HRP)", re.compile(r"(LACP|TRUNK|MLAG|M-LAG|DFS|CSS|STACK|HRP|VRRP)", re.IGNORECASE)),
    ("CPU-Defend / ARP / DHCP Attack", re.compile(r"(DEFD|CPCAR|ARP_ANTI|DHCP_SNP|STORM|ATTACK)", re.IGNORECASE)),
    ("Hardware / Optical / Power / Temp", re.compile(r"(ENTITY|OPTICAL|TRANSCEIVER|TEMP|POWER|FAN|HARD)", re.IGNORECASE)),
]


@dataclass
class Anomaly:
    severity: str  # P0, P1, P2
    category: str
    title: str
    detail: str


def iter_lines_from_path(path: pathlib.Path) -> Iterator[tuple[str, Iterator[str]]]:
    files = select_files(path, {".txt", ".log", ".cfg", ".diag", ".gz", ".zip"})
    budget = ReadBudget()
    for file in files:
        if file.stat().st_size > MAX_BYTES:
            raise ValueError("Input is too large")
        if file.suffix.lower() == ".zip":
            with zipfile.ZipFile(file) as archive:
                entries = archive.infolist()
                if len(entries) > MAX_ENTRIES:
                    raise ValueError("Archive is too large")
                for info in entries:
                    if info.is_dir() or pathlib.Path(info.filename).suffix.lower() not in {".txt", ".log", ".cfg", ".diag"}:
                        continue
                    if info.file_size > budget.remaining or info.flag_bits & 1:
                        raise ValueError("Unreadable archive member")
                    with archive.open(info) as stream:
                        yield f"capture-{budget.sources + 1:03d}", budget.read_lines(stream)
        else:
            opener = gzip.open if file.suffix.lower() == ".gz" else open
            with opener(file, "rb") as stream:
                yield f"capture-{budget.sources + 1:03d}", budget.read_lines(stream)


def parse_stream(source_name: str, line_iter: Iterator[str], cpu_warn: float, mem_warn: float, top_n: int) -> dict[str, Any]:
    if not re.fullmatch(r"capture-\d{3}", source_name):
        source_name = "capture-001"
    sysname = source_name
    version = "Unknown"
    uptime = "Unknown"
    reboot_reasons: list[str] = []
    anomalies: list[Anomaly] = []

    mnemonic_counts: Counter[str] = Counter()
    mnemonic_samples: dict[str, dict[str, str]] = {}
    bucket_counts: Counter[str] = Counter()

    max_cpu = None
    max_mem = None
    cur_intf: str | None = None
    intf_locations: dict[str, int] = {}
    intf_errors: dict[str, dict[str, int]] = {}
    optical_alerts: list[dict[str, Any]] = []
    total_lines = 0

    for raw in line_iter:
        total_lines += 1
        ln = raw.rstrip("\r\n")
        low = ln.lower()

        location = f"L{total_lines}"
        if version == "Unknown":
            match = re.search(r"VRP\s*\(R\)\s*software,\s*Version\s+(\d{1,3}\.\d{1,4})(?=\W|$)", ln, re.I)
            if match:
                version = match.group(1)
        if uptime == "Unknown":
            match = re.search(r"uptime\s+is\s+(\d{1,6})\s+(day|week|hour|minute)s?\b", ln, re.I)
            if match:
                uptime = f"{match.group(1)} {match.group(2).lower()}(s)"
        if "reboot reason" in low:
            reason = next((word for word in ("power", "exception", "watchdog", "panic", "crash", "abnormal", "reset") if word in low), None)
            if len(reboot_reasons) < 8:
                reboot_reasons.append(f"{location} – {reason or 'unspecified'}")
            if reason:
                anomalies.append(Anomaly("P1", "Reboot", "Abnormal/power reboot recorded", location))

        # CPU usage
        m_cpu = re.search(r"CPU\s+Usage\s*(?::|is)\s*(\d+(?:\.\d+)?)%", ln, re.IGNORECASE)
        if not m_cpu and "cpu" in low and "%" in ln:
            m_cpu = re.search(r"CPU\s+usage\s+for\s+five\s+seconds\s*:\s*(\d+(?:\.\d+)?)%", ln, re.IGNORECASE)
        if m_cpu:
            val = float(m_cpu.group(1))
            if not 0 <= val <= 100:
                raise ValueError("Invalid CPU percentage")
            if max_cpu is None or val > max_cpu:
                max_cpu = val
            if val >= 85.0:
                anomalies.append(Anomaly("P0", "CPU", f"Critical CPU spike ({val:.1f}%)", location))
            elif val >= cpu_warn:
                anomalies.append(Anomaly("P1", "CPU", f"Elevated CPU usage ({val:.1f}%)", location))

        # Memory usage
        m_mem = re.search(r"Memory\s+Using\s+Percentage\s+Is\s*:\s*(\d+(?:\.\d+)?)%", ln, re.IGNORECASE)
        if not m_mem:
            m_mem = re.search(r"Memory\s+Usage\s*:\s*(\d+(?:\.\d+)?)%", ln, re.IGNORECASE)
        if m_mem:
            val = float(m_mem.group(1))
            if not 0 <= val <= 100:
                raise ValueError("Invalid memory percentage")
            if max_mem is None or val > max_mem:
                max_mem = val
            if val >= 90.0:
                anomalies.append(Anomaly("P0", "Memory", f"Critical memory usage ({val:.1f}%)", location))
            elif val >= mem_warn:
                anomalies.append(Anomaly("P1", "Memory", f"Elevated memory usage ({val:.1f}%)", location))

        # Health / Temp / Fan / Power faults
        if any(k in low for k in ("fan", "power", "pwr", "temp")) and any(bad in low for bad in ("fault", "abnormal", "major", "critical", "fail")):
            if len(anomalies) < 200:
                anomalies.append(Anomaly("P0", "Hardware", "Hardware/Environment fault in health/log output", location))

        # Interface context & CRC/error counters
        m_ih = INTF_HDR_RE.match(ln)
        if "current state" in low:
            cur_intf = None
        if m_ih:
            cur_intf = m_ih.group(1)
            intf_locations[cur_intf] = total_lines
            continue

        if cur_intf:
            m_crc = re.search(r"\bCRC\s*:\s*(\d+)", ln, re.IGNORECASE)
            if m_crc and int(m_crc.group(1)) > 0:
                intf_errors.setdefault(cur_intf, {})["CRC"] = max(intf_errors.get(cur_intf, {}).get("CRC", 0), int(m_crc.group(1)))
            m_inerr = re.search(r"Total\s+Error\s*:\s*(\d+)|Input\s+errors?\s*:\s*(\d+)", ln, re.IGNORECASE)
            if m_inerr:
                v = int(m_inerr.group(1) or m_inerr.group(2))
                if v > 0:
                    intf_errors.setdefault(cur_intf, {})["InputError"] = max(intf_errors.get(cur_intf, {}).get("InputError", 0), v)
            m_drop = re.search(r"Discard\s*:\s*(\d+)|Drop\s*:\s*(\d+)", ln, re.IGNORECASE)
            if m_drop:
                v = int(m_drop.group(1) or m_drop.group(2))
                if v > 100:
                    intf_errors.setdefault(cur_intf, {})["Discard"] = max(intf_errors.get(cur_intf, {}).get("Discard", 0), v)

        # Optical transceiver Rx/Tx power
        if ("rx power" in low or "rxpower" in low) and "dbm" in low:
            m_rx = re.search(r"(-?\d+(?:\.\d+)?)\s*dBm", ln, re.IGNORECASE)
            if m_rx:
                rx_val = float(m_rx.group(1))
                if rx_val <= -20.0 or "low" in low or "alarm" in low:
                    sev = "P0" if rx_val <= -30.0 or "alarm" in low else "P1"
                    optical_alerts.append({"interface": cur_intf or "unknown", "rx_dbm": rx_val, "severity": sev, "line": location})

        # Huawei syslog / trap mnemonics
        m_mn = MNEMONIC_RE.search(ln)
        if m_mn:
            code = m_mn.group(1)
            module, level, mnemonic = code.split("/")
            if (module.lstrip("%0123456789") not in KNOWN_MODULES or mnemonic not in KNOWN_MNEMONICS
                    or len(level) != 1 or not re.fullmatch(r"%{1,2}\d{0,2}[A-Z][A-Z0-9_]*", module)):
                code = "UNLISTED"
            mnemonic_counts[code] += 1
            m_ts = TIMESTAMP_RE.search(ln)
            ts = m_ts.group(1) if m_ts else ""
            if code not in mnemonic_samples:
                mnemonic_samples[code] = {"first_seen": ts, "last_seen": ts, "sample": location}
            else:
                if ts:
                    mnemonic_samples[code]["last_seen"] = ts
            for bname, bpat in EVENT_BUCKETS:
                if bpat.search(code) or bpat.search(ln):
                    bucket_counts[bname] += 1

    # Promote interface & optical findings into anomalies
    for intf, errs in sorted(intf_errors.items()):
        crc = errs.get("CRC", 0)
        sev = "P0" if crc >= 100 else "P1"
        anomalies.append(
            Anomaly(
                sev,
                "Interface-Errors",
                f"Non-zero error counters on {intf}",
                f"L{intf_locations[intf]} " + ", ".join(f"{k}={v}" for k, v in errs.items()),
            )
        )
    for opt in optical_alerts[:30]:
        anomalies.append(
            Anomaly(
                opt["severity"],
                "Optical-Power",
                f"Low/Alarm optical Rx power on {opt['interface']} ({opt['rx_dbm']} dBm)",
                opt["line"],
            )
        )

    # Deduplicate exact anomalies
    seen_anom: set[tuple[str, str, str]] = set()
    dedup_anomalies: list[Anomaly] = []
    for a in anomalies:
        key = (a.severity, a.category, a.title)
        if key not in seen_anom:
            seen_anom.add(key)
            dedup_anomalies.append(a)

    sev_rank = {"P0": 0, "P1": 1, "P2": 2}
    dedup_anomalies.sort(key=lambda a: (sev_rank.get(a.severity, 9), a.category, a.title))

    top_mnemonics = [
        {
            "code": code,
            "count": cnt,
            "first_seen": mnemonic_samples[code]["first_seen"],
            "last_seen": mnemonic_samples[code]["last_seen"],
            "sample": mnemonic_samples[code]["sample"],
        }
        for code, cnt in mnemonic_counts.most_common(top_n)
    ]

    if total_lines == 0:
        raise ValueError("Empty capture")
    return {
        "source": source_name,
        "sysname": sysname,
        "version": version,
        "uptime": uptime,
        "total_lines": total_lines,
        "max_cpu_pct": max_cpu,
        "max_mem_pct": max_mem,
        "reboot_reasons": reboot_reasons,
        "anomaly_counts": {s: sum(1 for a in dedup_anomalies if a.severity == s) for s in ("P0", "P1", "P2")},
        "anomalies": [asdict(a) for a in dedup_anomalies],
        "event_buckets": dict(bucket_counts.most_common()),
        "top_mnemonics": top_mnemonics,
        "infofinder_lookup_queue": [m["code"] for m in top_mnemonics if m["code"] != "UNLISTED"][:10],
    }


def render_markdown(reports: list[dict[str, Any]]) -> str:
    out = [
        "# 华为现网诊断日志流式自动解析报告",
        "",
        f"- **解析文件数**：`{len(reports)}`",
        "",
    ]
    for r in reports:
        ac = r["anomaly_counts"]
        out.append(f"## 设备：`{r['sysname']}` (`{r['source']}`)")
        out.append(
            f"- **版本**：`{r['version']}` | **运行时长**：`{r['uptime']}` | **解析总行数**：`{r['total_lines']}`"
        )
        cpu = "未采集" if r["max_cpu_pct"] is None else f"{r['max_cpu_pct']:.1f}%"
        memory = "未采集" if r["max_mem_pct"] is None else f"{r['max_mem_pct']:.1f}%"
        out.append(
            f"- **资源峰值**：CPU `{cpu}` | 内存 `{memory}` | "
            f"**检出异常**：🔴 P0 `{ac['P0']}` / 🟠 P1 `{ac['P1']}` / 🟡 P2 `{ac['P2']}`"
        )
        if r["reboot_reasons"]:
            out.append("- **重启记录**：" + " ; ".join(f"`{x}`" for x in r["reboot_reasons"]))
        out.append("")

        if r["anomalies"]:
            out.append("### 1. 自动检出的关键异常")
            out.append("| 级别 | 类别 | 异常摘要 | 位置与计数 |")
            out.append("| --- | --- | --- | --- |")
            for a in r["anomalies"]:
                det = a["detail"].replace("|", "\\|")
                out.append(f"| **{a['severity']}** | {a['category']} | {a['title']} | `{det}` |")
            out.append("")

        if r["event_buckets"]:
            out.append("### 2. 日志/告警故障域分布")
            out.append("| 故障域 | 命中日志条数 |")
            out.append("| --- | --- |")
            for k, v in r["event_buckets"].items():
                out.append(f"| {k} | {v} |")
            out.append("")

        if r["top_mnemonics"]:
            out.append("### 3. Top-N 告警（UNLISTED 为其余告警的合计，供 `huawei-datacom-advisor` 实查）")
            out.append("| 告警/日志码 | 频次 | 首次出现 | 末次出现 | 首次行号 |")
            out.append("| --- | --- | --- | --- | --- |")
            for m in r["top_mnemonics"]:
                samp = m["sample"].replace("|", "\\|")
                out.append(f"| `{m['code']}` | {m['count']} | `{m['first_seen']}` | `{m['last_seen']}` | `{samp}` |")
            out.append("")

    return "\n".join(out)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="Stream-parse Huawei display diagnostic-information / logbuffer / trapbuffer dumps."
    )
    parser.add_argument("path", help="Diagnostic file (.txt/.log/.gz/.zip) or directory.")
    parser.add_argument("--top", type=int, default=20, help="Top-N alarm/log mnemonics to keep (default: 20).")
    parser.add_argument("--cpu-warn", type=float, default=70.0, help="CPU P1 warning threshold %% (default: 70).")
    parser.add_argument("--mem-warn", type=float, default=80.0, help="Memory P1 warning threshold %% (default: 80).")
    parser.add_argument("--json", action="store_true", help="Output JSON instead of Markdown.")
    parser.add_argument("-o", "--output", help="Optional output file path.")
    args = parser.parse_args(argv[1:])

    if not (0 <= args.cpu_warn <= 100 and 0 <= args.mem_warn <= 100 and 1 <= args.top <= 100):
        parser.error("Thresholds must be 0–100 and --top must be 1–100")
    target = pathlib.Path(args.path).expanduser()
    try:
        reports = [
            parse_stream(src_name, stream, args.cpu_warn, args.mem_warn, args.top)
            for src_name, stream in iter_lines_from_path(target)
        ]
    except (OSError, EOFError, RuntimeError, ValueError, zipfile.BadZipFile, zlib.error):
        print("无法完整读取输入。请检查 UTF-8 日志、压缩格式、大小和符号链接。", file=sys.stderr)
        return 1

    if not reports:
        print("未找到受支持的诊断文件。", file=sys.stderr)
        return 1

    payload = {"file_count": len(reports), "devices": reports}
    rendered = json.dumps(payload, ensure_ascii=False, indent=2) if args.json else render_markdown(reports)

    if args.output:
        try:
            write_new(args.output, rendered)
        except OSError:
            print("无法创建报告，请提供现有目录中的新文件名。", file=sys.stderr)
            return 1
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main(sys.argv))
