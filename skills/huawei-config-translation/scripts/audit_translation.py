#!/usr/bin/env python3
"""Post-export auditor for Huawei O3 '企业网络配置翻译@eN Master' (GT2021113007) results.

Parses an exported Translation Result .zip (or an extracted directory / Target .txt/.cfg file)
using Python standard library only. Extracts:
  1. Target CLI status markers (****, @@@@, ====, @@==, ===>, $$INPUT)
  2. Color-coded comparison rows & expert notes from Compare-*_compareResult.xlsm
  3. Empirically observed VRP syntax, cutover, and security/crypto defects

Outputs a structured Markdown (default) or JSON report to feed Phase 4 AI review.
"""

from __future__ import annotations

import argparse
import io
import json
import pathlib
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from typing import Any

# Official eN Master status markers (UMC / IPMaster 2.0 / GNEEC)
STATUS_MARKERS: list[tuple[str, str]] = [
    ("****", "手工处理 / 空值占位 (Manual conversion required or null value)"),
    ("@@@@", "目标版本不支持 / 可丢弃 (Unsupported by target version / discardable)"),
    ("====", "工具暂未支持转换 (Not yet supported by translator)"),
    ("@@==", "待确认命令行 (Pending engineer confirmation)"),
    ("===>", "配置文件内存在冲突 (Command conflict in output)"),
    ("$$INPUT", "待手工替换参数/接口占位符 (Placeholder requiring manual substitution)"),
]

# RGB fill colors in Compare-*_compareResult.xlsm (observed in IPMaster 2.0)
XLSM_COLOR_MAP: dict[str, str] = {
    "FFFFFF00": "YELLOW_UNRECOGNIZED",       # 不识别命令行 -> 必须人工翻译
    "FF00FFFF": "CYAN_UNSUPPORTED_PRIVATE",  # 华为暂不支持/原始配置私有特性 -> 人工确认替代方案
    "FFFFA500": "ORANGE_CONFIRM",            # 需确认翻译命令行
    "FFFFC000": "ORANGE_CONFIRM",            # 需确认翻译命令行 (alternate amber)
    "FFFF9900": "ORANGE_CONFIRM",            # 需确认翻译命令行 (alternate orange)
    "FF800080": "PURPLE_ADVANCED_PERM",      # 高级特性命令行(需高权限)
    "FF9933FF": "PURPLE_ADVANCED_PERM",      # 高级特性命令行 (alternate purple)
    "FFC0C0C0": "GRAY_IGNORED",              # 可忽略命令行
}

# Empirically verified VRP syntax / cutover / security hazard rules on translated CLI
VRP_HAZARD_RULES: list[tuple[str, str, re.Pattern[str], str]] = [
    (
        "P0_SYNTAX",
        "Duplicate 'add add' in clock timezone",
        re.compile(r"^\s*clock\s+timezone\s+\S+\s+add\s+add\b", re.IGNORECASE),
        "Fix duplicate keyword to `clock timezone <name> add HH:MM:SS`.",
    ),
    (
        "P0_SYNTAX",
        "Comma-separated VLAN list in port trunk allow-pass vlan",
        re.compile(r"^\s*port\s+trunk\s+allow-pass\s+vlan\s+[\d,\-]*,", re.IGNORECASE),
        "VRP uses spaces (or `to` for ranges) in `port trunk allow-pass vlan`, not commas.",
    ),
    (
        "P0_SYNTAX",
        "Invalid 'eth-trunk <id> mode ...' under physical member port",
        re.compile(r"^\s*eth-trunk\s+\d+\s+mode\s+\S+", re.IGNORECASE),
        "VRP configures `mode lacp-static` (or `mode lacp`) under `interface Eth-Trunk<id>`, and only `eth-trunk <id>` on member ports.",
    ),
    (
        "P0_SYNTAX",
        "Cisco MD5/type-5 hash copied into Huawei local-user",
        re.compile(r"^\s*local-user\s+\S+\s+password\s+[57]\s+", re.IGNORECASE),
        "VRP does not accept Cisco `password 5/7` syntax; replace with `password irreversible-cipher <strong-password>` and add `service-type ssh terminal`.",
    ),
    (
        "P0_CUTOVER",
        "Placeholder $$INPUT or status marker still present in CLI",
        re.compile(r"(\$\$INPUT|\*\*\*\*|@@@@|====|@@==|===>)"),
        "Replace physical port/parameter placeholder and strip all status markers before cutover.",
    ),
    (
        "P1_SECURITY",
        "Plaintext SNMPv1/v2c community configured",
        re.compile(r"^\s*snmp-agent\s+community\s+(read|write)\s+", re.IGNORECASE),
        "Prefer SNMPv3 (`snmp-agent usm-user v3 ... authentication-mode sha2-256 privacy-mode aes256`) and rotate any migrated community string.",
    ),
    (
        "P1_SECURITY",
        "Weak crypto/hash algorithm (MD5/SHA1/DES/3DES/Telnet)",
        re.compile(r"\b(authentication-mode\s+(md5|sha)\b|privacy-mode\s+(des56|3des)\b|protocol\s+inbound\s+(telnet|all)\b)", re.IGNORECASE),
        "Upgrade to SHA2-256 / AES-256 and restrict VTY to `protocol inbound ssh`.",
    ),
    (
        "P1_CUTOVER",
        "Spurious ntp-service refclock-master injected",
        re.compile(r"^\s*ntp-service\s+refclock-master\b", re.IGNORECASE),
        "Verify whether this device should actually act as an NTP Stratum master; remove if it is only an NTP client.",
    ),
]


def audit_target_cli(filename: str, text: str) -> dict[str, Any]:
    lines = text.splitlines()
    marker_hits: list[dict[str, Any]] = []
    hazards: list[dict[str, Any]] = []

    # Stateful block checks (e.g., Vlanif shutdown, access port missing port default vlan, dhcp relay without global dhcp enable)
    has_global_dhcp = any(re.match(r"^\s*dhcp\s+enable\b", ln, re.IGNORECASE) for ln in lines)
    has_dhcp_relay = any(re.match(r"^\s*dhcp\s+select\s+relay\b", ln, re.IGNORECASE) for ln in lines)
    has_vty_ssh = any(re.match(r"^\s*protocol\s+inbound\s+ssh\b", ln, re.IGNORECASE) for ln in lines)
    has_stelnet = any(re.match(r"^\s*stelnet\s+server\s+enable\b", ln, re.IGNORECASE) for ln in lines)

    cur_iface: str | None = None
    cur_iface_start = 0
    cur_iface_lines: list[tuple[int, str]] = []

    def flush_iface() -> None:
        if not cur_iface:
            return
        body = [l.strip().lower() for _, l in cur_iface_lines]
        # Check 1: Vlanif has shutdown
        if cur_iface.lower().startswith("vlanif") and any(b == "shutdown" for b in body):
            hazards.append(
                {
                    "severity": "P0_CUTOVER",
                    "rule": "Vlanif interface contains 'shutdown'",
                    "line": cur_iface_start,
                    "text": f"interface {cur_iface} -> shutdown",
                    "advice": "Translator frequently inverts Cisco `no shutdown` into `shutdown` on Vlanif! Confirm admin state and change to `undo shutdown` if gateway must be UP.",
                }
            )
        # Check 2: Access port missing port default vlan
        if any(b == "port link-type access" for b in body) and not any(
            b.startswith("port default vlan") for b in body
        ):
            hazards.append(
                {
                    "severity": "P0_CUTOVER",
                    "rule": "Access port missing 'port default vlan'",
                    "line": cur_iface_start,
                    "text": f"interface {cur_iface} (port link-type access without port default vlan)",
                    "advice": "Verify source `switchport access vlan <id>` and add `port default vlan <id>` explicitly.",
                }
            )
        # Check 3: Duplicate dhcp select relay in same interface
        if sum(1 for b in body if b == "dhcp select relay") > 1:
            hazards.append(
                {
                    "severity": "P2_CLEANUP",
                    "rule": "Duplicate 'dhcp select relay' line in interface",
                    "line": cur_iface_start,
                    "text": f"interface {cur_iface}",
                    "advice": "Remove duplicate `dhcp select relay` statement.",
                }
            )

    for idx, raw in enumerate(lines, start=1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            if stripped == "#":
                flush_iface()
                cur_iface = None
                cur_iface_lines = []
            continue

        m_if = re.match(r"^\s*interface\s+(\S+)", raw, re.IGNORECASE)
        if m_if:
            flush_iface()
            cur_iface = m_if.group(1)
            cur_iface_start = idx
            cur_iface_lines = []
        elif cur_iface is not None:
            if not raw.startswith((" ", "\t")):
                flush_iface()
                cur_iface = None
                cur_iface_lines = []
            else:
                cur_iface_lines.append((idx, raw))

        for marker, desc in STATUS_MARKERS:
            if marker in raw:
                marker_hits.append({"line": idx, "marker": marker, "meaning": desc, "text": stripped})

        for sev, rule_name, pattern, advice in VRP_HAZARD_RULES:
            if pattern.search(raw):
                hazards.append(
                    {"severity": sev, "rule": rule_name, "line": idx, "text": stripped, "advice": advice}
                )

    flush_iface()

    if has_dhcp_relay and not has_global_dhcp:
        hazards.append(
            {
                "severity": "P0_CUTOVER",
                "rule": "DHCP relay used without global 'dhcp enable'",
                "line": 0,
                "text": "Missing `dhcp enable` in system-view",
                "advice": "Add global `dhcp enable` before deploying `dhcp select relay` on Vlanif interfaces.",
            }
        )
    if has_vty_ssh and not has_stelnet:
        hazards.append(
            {
                "severity": "P1_CUTOVER",
                "rule": "VTY allows SSH without 'stelnet server enable'",
                "line": 0,
                "text": "Missing `stelnet server enable` / `authentication-mode aaa` check",
                "advice": "Ensure `stelnet server enable`, RSA/ECC key pair, `ssh user ...`, and `authentication-mode aaa` under `user-interface vty` are configured.",
            }
        )

    return {
        "file": filename,
        "total_lines": len(lines),
        "marker_count": len(marker_hits),
        "markers": marker_hits,
        "hazard_count": len(hazards),
        "hazards": hazards,
    }


def audit_compare_xlsm(filename: str, data: bytes) -> dict[str, Any]:
    ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(io.BytesIO(data)) as x:
        wb = ET.fromstring(x.read("xl/workbook.xml"))
        rels = ET.fromstring(x.read("xl/_rels/workbook.xml.rels"))
        rmap = {r.attrib["Id"]: r.attrib["Target"] for r in rels}
        sst: list[str] = []
        if "xl/sharedStrings.xml" in x.namelist():
            sst = [
                "".join(t.text or "" for t in si.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t"))
                for si in ET.fromstring(x.read("xl/sharedStrings.xml")).findall("s:si", ns)
            ]
        styles = ET.fromstring(x.read("xl/styles.xml"))
        fills: list[str] = []
        for f in styles.findall(".//s:fills/s:fill", ns):
            pf = f.find("s:patternFill", ns)
            fg = pf.find("s:fgColor", ns) if pf is not None else None
            fills.append(fg.attrib.get("rgb", fg.attrib.get("theme", "")) if fg is not None else "")
        xfs = [int(xf.attrib.get("fillId", "0")) for xf in styles.findall(".//s:cellXfs/s:xf", ns)]

        target_sheet = None
        for sh in wb.findall(".//s:sheet", ns):
            if sh.attrib.get("name") in ("转换结果", "Translation Result"):
                rid = sh.attrib["{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"]
                tpath = rmap[rid].lstrip("/")
                target_sheet = tpath if tpath.startswith("xl/") else "xl/" + tpath
                break

        if not target_sheet:
            return {"file": filename, "error": "Sheet '转换结果' not found"}

        sxml = ET.fromstring(x.read(target_sheet))
        unrecognized: list[dict[str, Any]] = []
        unsupported_private: list[dict[str, Any]] = []
        confirm_needed: list[dict[str, Any]] = []
        manual_judge_notes: list[dict[str, Any]] = []
        expert_advisories: list[dict[str, Any]] = []
        gray_ignored_count = 0

        for row in sxml.findall(".//s:row", ns):
            rnum = int(row.attrib.get("r", "0"))
            if rnum < 9:
                continue
            vals: list[str] = []
            colors: set[str] = set()
            for c in row.findall("s:c", ns):
                s_idx = int(c.attrib.get("s", "0"))
                col = fills[xfs[s_idx]] if s_idx < len(xfs) and xfs[s_idx] < len(fills) else ""
                if col and col not in ("", "FFFFFFFF", "00000000"):
                    colors.add(col.upper())
                t = c.attrib.get("t")
                v = c.find("s:v", ns)
                if v is not None:
                    val = sst[int(v.text)] if t == "s" else (v.text or "")
                else:
                    is_el = c.find("s:is", ns)
                    val = (
                        "".join(
                            x2.text or ""
                            for x2 in is_el.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")
                        )
                        if is_el is not None
                        else ""
                    )
                vals.append(val.strip())

            while len(vals) < 5:
                vals.append("")
            src, dst, note, exp1, exp2 = vals[0], vals[1], vals[2], vals[3], vals[4]
            if not any((src, dst, note, exp1, exp2)):
                continue

            entry = {"row": rnum, "source": src, "target": dst, "note": note, "extract_exp": exp1, "gen_exp": exp2}
            mapped = {XLSM_COLOR_MAP[c] for c in colors if c in XLSM_COLOR_MAP}

            if "YELLOW_UNRECOGNIZED" in mapped:
                unrecognized.append(entry)
            elif "CYAN_UNSUPPORTED_PRIVATE" in mapped:
                unsupported_private.append(entry)
            elif "ORANGE_CONFIRM" in mapped or "PURPLE_ADVANCED_PERM" in mapped:
                confirm_needed.append(entry)
            elif "GRAY_IGNORED" in mapped:
                gray_ignored_count += 1
            else:
                if "需人工" in note or "需用户确认" in exp1 or "需人工" in exp1 or "请修改" in exp2:
                    manual_judge_notes.append(entry)
                elif (exp1 or exp2) and src and not src.startswith("#"):
                    expert_advisories.append(entry)

        return {
            "file": filename,
            "summary": {
                "yellow_unrecognized": len(unrecognized),
                "cyan_unsupported_private": len(unsupported_private),
                "orange_or_purple_confirm": len(confirm_needed),
                "manual_judge_notes": len(manual_judge_notes),
                "gray_ignored": gray_ignored_count,
                "other_expert_advisories": len(expert_advisories),
            },
            "unrecognized": unrecognized,
            "unsupported_private": unsupported_private,
            "confirm_needed": confirm_needed,
            "manual_judge_notes": manual_judge_notes,
            "expert_advisories": expert_advisories,
        }


def inspect_path(target: pathlib.Path) -> dict[str, Any]:
    report: dict[str, Any] = {"input": str(target), "cli_audits": [], "xlsm_audits": [], "other_files": []}

    if target.is_file() and target.suffix.lower() == ".zip":
        with zipfile.ZipFile(target) as z:
            for info in z.infolist():
                if info.is_dir():
                    continue
                low = info.filename.lower()
                if low.endswith((".txt", ".cfg", ".conf")) and "readme" not in pathlib.Path(low).name:
                    text = z.read(info.filename).decode("utf-8", errors="replace")
                    report["cli_audits"].append(audit_target_cli(info.filename, text))
                elif low.endswith((".xlsm", ".xlsx")) and "compare" in low:
                    report["xlsm_audits"].append(audit_compare_xlsm(info.filename, z.read(info.filename)))
                else:
                    report["other_files"].append({"file": info.filename, "bytes": info.file_size})
    elif target.is_file():
        if target.suffix.lower() in (".xlsm", ".xlsx"):
            report["xlsm_audits"].append(audit_compare_xlsm(target.name, target.read_bytes()))
        else:
            report["cli_audits"].append(audit_target_cli(target.name, target.read_text(encoding="utf-8", errors="replace")))
    elif target.is_dir():
        for p in sorted(target.rglob("*")):
            if not p.is_file():
                continue
            low = p.name.lower()
            if low.endswith((".txt", ".cfg", ".conf")) and "readme" not in low:
                report["cli_audits"].append(audit_target_cli(str(p.relative_to(target)), p.read_text(encoding="utf-8", errors="replace")))
            elif low.endswith((".xlsm", ".xlsx")) and "compare" in low:
                report["xlsm_audits"].append(audit_compare_xlsm(str(p.relative_to(target)), p.read_bytes()))
            else:
                report["other_files"].append({"file": str(p.relative_to(target)), "bytes": p.stat().st_size})
    else:
        raise FileNotFoundError(f"Input path not found: {target}")

    return report


def render_markdown(report: dict[str, Any]) -> str:
    out: list[str] = [f"# eN Master 配置翻译自动初审报告\n", f"- **输入路径**：`{report['input']}`\n"]

    for cli in report["cli_audits"]:
        out.append(f"## 1. 目标配置文件扫描：`{cli['file']}`")
        out.append(
            f"- 总行数：**{cli['total_lines']}** | 状态/占位符命中：**{cli['marker_count']}** | 规则风险/语法缺陷命中：**{cli['hazard_count']}**\n"
        )
        if cli["markers"]:
            out.append("### 1.1 未清除的状态说明符与占位符（必须逐项清零）")
            out.append("| 行号 | 标记 | 含义 | 命令行内容 |")
            out.append("| --- | --- | --- | --- |")
            for m in cli["markers"]:
                out.append(f"| L{m['line']} | `{m['marker']}` | {m['meaning']} | `{m['text']}` |")
            out.append("")
        if cli["hazards"]:
            out.append("### 1.2 自动检出的 VRP 语法 / 割接 / 安全风险")
            out.append("| 级别 | 行号 | 风险项 | 命中行 | 整改建议 |")
            out.append("| --- | --- | --- | --- | --- |")
            for h in cli["hazards"]:
                ln = f"L{h['line']}" if h["line"] else "全局"
                out.append(f"| **{h['severity']}** | {ln} | {h['rule']} | `{h['text']}` | {h['advice']} |")
            out.append("")

    for xl in report["xlsm_audits"]:
        out.append(f"## 2. 官方对比表解析：`{xl['file']}`")
        if "error" in xl:
            out.append(f"- 解析提示：{xl['error']}\n")
            continue
        s = xl["summary"]
        out.append(
            f"- 黄色(不识别)：**{s['yellow_unrecognized']}** | 蓝/青色(私有/暂不支持)：**{s['cyan_unsupported_private']}** | "
            f"橘/紫色(需确认/高权限)：**{s['orange_or_purple_confirm']}** | 人工判断提示：**{s['manual_judge_notes']}** | "
            f"灰色(可忽略)：**{s['gray_ignored']}**\n"
        )
        sections = [
            ("2.1 黄色 — 不识别命令行（必须人工补齐）", xl["unrecognized"]),
            ("2.2 蓝/青色 — 华为暂不支持/友商私有特性（确认是否需替代）", xl["unsupported_private"]),
            ("2.3 橘/紫色 — 需确认翻译结果或高权限特性", xl["confirm_needed"]),
            ("2.4 白底但标注“需人工判断/请修改”的高风险行", xl["manual_judge_notes"]),
            ("2.5 其他官方专家经验提示（供差异核对）", xl["expert_advisories"]),
        ]
        for title, items in sections:
            if not items:
                continue
            out.append(f"### {title}")
            out.append("| Excel行 | 源配置 | 译后配置 | 备注 / 专家经验 |")
            out.append("| --- | --- | --- | --- |")
            for it in items:
                notes = " / ".join(x for x in (it["note"], it["extract_exp"], it["gen_exp"]) if x).replace("\n", " ")
                src = it["source"].replace("|", "\\|")
                dst = it["target"].replace("|", "\\|")
                out.append(f"| R{it['row']} | `{src}` | `{dst}` | {notes} |")
            out.append("")

    if report["other_files"]:
        out.append("## 3. 归档包内其他文件")
        for f in report["other_files"]:
            out.append(f"- `{f['file']}` ({f['bytes']} bytes)")
        out.append("")

    return "\n".join(out)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="Audit Huawei O3 Config Translation (@eN Master) exported .zip, .xlsm, or .txt/.cfg."
    )
    parser.add_argument("path", help="Path to exported Translation Result .zip, directory, .xlsm, or .txt/.cfg")
    parser.add_argument("--json", action="store_true", help="Print JSON instead of Markdown")
    parser.add_argument("-o", "--output", help="Optional output file path")
    args = parser.parse_args(argv[1:])

    try:
        report = inspect_path(pathlib.Path(args.path).expanduser().resolve())
    except Exception as exc:  # noqa: BLE001
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    rendered = json.dumps(report, ensure_ascii=False, indent=2) if args.json else render_markdown(report)
    if args.output:
        out_path = pathlib.Path(args.output).expanduser().resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(rendered, encoding="utf-8")
        print(f"Wrote audit report to {out_path}")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
