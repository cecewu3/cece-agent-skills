#!/usr/bin/env python3
"""Deterministic Pre/Post live-state diff engine for Huawei VRP / YunShan cutovers.

Uses Python standard library only. Parses single combined capture files or matched
directories of Pre vs Post Huawei 'display' outputs across interfaces, IP routes,
OSPF/BGP peers, Eth-Trunks, VRRP/HRP/M-LAG HA states, STP, ARP, and MAC tables,
producing a GO / HOLD / ROLLBACK_RECOMMENDED report in Markdown or JSON.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import pathlib
import re
import sys
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any

PAGING_RE = re.compile(r"----\s*More\s*----[\x08\s]*", re.IGNORECASE)
ANSI_RE = re.compile(r"\x1b\[[0-9;]*[a-zA-Z]")

CMD_HEADER_RE = re.compile(
    r"^\s*(?:<(?P<prompt>[^>]+)>|\[[^\]]+\]|#\s*)?\s*(?P<command>display\s+[a-z0-9\- ]+?)\s*$",
    re.IGNORECASE,
)
CAPTURE_SUFFIXES = {".txt", ".log", ".cfg"}
MANIFEST_REQUIRED = {"file", "sha256", "device_id", "change_id", "phase", "captured_at"}
OPAQUE_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
STAMP_RE = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})"
                      r"(?:\.([0-9]+))?(Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])")
NAMED_PROMPT_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}")
ORDINAL_PROMPT_RE = re.compile(r"(?:device|capture)-[0-9]+", re.IGNORECASE)


@dataclass
class DiffItem:
    severity: str  # P0, P1, INFO
    domain: str
    item: str
    pre_state: str
    post_state: str
    detail: str


@dataclass(frozen=True)
class ManifestCapture:
    path: pathlib.Path
    sha256: str
    captured_at: str
    instant: tuple[datetime, str]

    def read(self) -> str:
        if self.path.is_symlink():
            raise ValueError("Capture files must not be symbolic links.")
        data = self.path.read_bytes()
        if hashlib.sha256(data).hexdigest() != self.sha256:
            raise ValueError("Capture SHA-256 does not match the supplied manifest.")
        return data.decode("utf-8-sig")


def clean_log(text: str) -> str:
    text = ANSI_RE.sub("", text)
    text = PAGING_RE.sub("\n", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return text


def split_sections(text: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {}
    cur_cmd: str | None = None
    for raw in clean_log(text).splitlines():
        m = CMD_HEADER_RE.match(raw)
        if m:
            cmd = re.sub(r"\s+", " ", m.group("command").strip().lower())
            cur_cmd = cmd
            sections.setdefault(cur_cmd, [])
            continue
        if cur_cmd is not None:
            sections[cur_cmd].append(raw)
    return sections


def parse_interfaces(lines: list[str]) -> dict[str, tuple[str, str]]:
    """Parse 'display interface brief' or 'display ip interface brief' -> {intf: (phy, proto)}."""
    res: dict[str, tuple[str, str]] = {}
    intf_re = re.compile(
        r"^\s*((?:[A-Za-z]*Ethernet|(?:\d+|X)?GE|Eth-Trunk|Vlanif|LoopBack|MEth|NULL|Tunnel|Serial|Cellular)\d[\w/.-]*)\s+(.+)$",
        re.IGNORECASE,
    )
    for ln in lines:
        m = intf_re.match(ln)
        if not m:
            continue
        name = m.group(1)
        tokens = m.group(2).split()
        # Locate physical/protocol status tokens (up/down/*down/adm/down)
        states = [t.lower().lstrip("*") for t in tokens if t.lower().lstrip("*") in ("up", "down", "adm")]
        if len(states) >= 2:
            res[name] = (states[0], states[1])
    return res


def parse_routes(lines: list[str]) -> dict[str, tuple[str, str]]:
    """Parse 'display ip routing-table' -> {prefix/mask: (proto, nexthop_or_intf)}."""
    res: dict[str, tuple[str, str]] = {}
    route_re = re.compile(
        r"^\s*(\d+\.\d+\.\d+\.\d+/\d+)\s+(\S+)\s+\d+\s+\d+\s+\S+\s+(\d+\.\d+\.\d+\.\d+)\s+(\S+)"
    )
    paths: dict[str, set[tuple[str, str]]] = {}
    for ln in lines:
        m = route_re.match(ln)
        if m:
            prefix, proto, nh, intf = m.groups()
            paths.setdefault(prefix, set()).add((proto, f"{nh} via {intf}"))
    for prefix, hops in paths.items():
        res[prefix] = ("/".join(sorted({proto for proto, _ in hops})),
                       ", ".join(f"{proto} {hop}" for proto, hop in sorted(hops)))
    return res


def parse_ospf_peers(lines: list[str]) -> dict[str, str]:
    """Parse 'display ospf peer brief' -> {peer_router_id_or_intf: state}."""
    res: dict[str, str] = {}
    brief_re = re.compile(
        r"^\s*(\d+\.\d+\.\d+\.\d+)\s+(\S+)\s+(\d+\.\d+\.\d+\.\d+)\s+(Full|2-Way|Init|ExStart|Exchange|Loading|Down|Attempt)\b",
        re.IGNORECASE,
    )
    for ln in lines:
        m = brief_re.match(ln)
        if m:
            key = f"{m.group(3)}@{m.group(2)}"
            res[key] = m.group(4)
    return res


def parse_bgp_peers(lines: list[str]) -> dict[str, tuple[str, int | None]]:
    """Parse 'display bgp peer' -> {peer_ip: (state, pref_rcvd)}."""
    res: dict[str, tuple[str, int | None]] = {}
    bgp_re = re.compile(
        r"^\s*(\d+\.\d+\.\d+\.\d+)\s+\d+\s+\d+\s+\d+\s+\d+\s+\d+\s+\S+\s+(Established|Idle|Active|Connect|OpenSent|OpenConfirm)\b(?:\s+(\d+))?",
        re.IGNORECASE,
    )
    for ln in lines:
        m = bgp_re.match(ln)
        if m:
            pref = int(m.group(3)) if m.group(3) is not None else None
            res[m.group(1)] = (m.group(2), pref)
    return res


def parse_eth_trunks(lines: list[str]) -> dict[str, dict[str, str]]:
    """Parse 'display eth-trunk' -> {Eth-TrunkN: {'_trunk': state, member: state}}."""
    trunks: dict[str, dict[str, str]] = {}
    cur: str | None = None
    for ln in lines:
        m_hdr = re.match(r"^\s*(Eth-Trunk\d+)'s\s+state\s+information", ln, re.IGNORECASE)
        if m_hdr:
            cur = m_hdr.group(1)
            trunks.setdefault(cur, {})
            continue
        if cur is None:
            continue
        m_op = re.search(r"Operate\s+status\s*:\s*(\S+)", ln, re.IGNORECASE)
        if m_op:
            trunks[cur]["_trunk"] = m_op.group(1).lower()
        m_mem = re.match(
            r"^\s*((?:[A-Za-z]*Ethernet|(?:\d+|X)?GE)\d[\w/.-]*)\s+(Up|Down)\b",
            ln,
            re.IGNORECASE,
        )
        if m_mem:
            trunks[cur][m_mem.group(1)] = m_mem.group(2).lower()
    return {name: states for name, states in trunks.items() if states}


def parse_vrrp(lines: list[str]) -> dict[str, str]:
    res: dict[str, str] = {}
    vrrp_re = re.compile(r"^\s*(\S+)\s+(\d+)\s+(Master|Backup|Initialize)\b", re.IGNORECASE)
    for ln in lines:
        m = vrrp_re.match(ln)
        if m:
            res[f"{m.group(1)}/VRID-{m.group(2)}"] = m.group(3).title()
            continue
        m = re.match(r"^\s*(\d+)\s+(Master|Backup|Initialize)\s+(\S+)\s+", ln, re.IGNORECASE)
        if m:
            res[f"{m.group(3)}/VRID-{m.group(1)}"] = m.group(2).title()
    return res


def parse_hrp_mlag(lines: list[str]) -> dict[str, str]:
    res: dict[str, str] = {}
    for ln in lines:
        m_hrp = re.search(r"Role:\s*(active|standby)", ln, re.IGNORECASE)
        if m_hrp:
            res["HRP-Role"] = m_hrp.group(1).lower()
        m_peer = re.search(r"Peer\s+state:\s*(\S+)", ln, re.IGNORECASE)
        if m_peer:
            res["HRP-Peer"] = m_peer.group(1).lower()
        m_mlag = re.search(r"DFS\s+Group\s+ID\s*:\s*(\d+).*?State\s*:\s*(\S+)", ln, re.IGNORECASE)
        if m_mlag:
            res[f"M-LAG-DFS-{m_mlag.group(1)}"] = m_mlag.group(2)
        m_mlag_port = re.match(r"^\s*(\d+)\s+(Eth-Trunk\d+)\s+\S+\s+(active|inactive|down)\s+(active|inactive|down)", ln, re.IGNORECASE)
        if m_mlag_port:
            res[f"M-LAG-{m_mlag_port.group(2)}"] = f"local={m_mlag_port.group(3).lower()},peer={m_mlag_port.group(4).lower()}"
    return res


def parse_stp(lines: list[str]) -> dict[str, str]:
    res: dict[str, str] = {}
    stp_re = re.compile(r"^\s*(\d+)\s+(\S+)\s+(DESI|ROOT|ALTE|BACK|MAST)\s+(FORWARDING|DISCARDING|LEARNING)\b", re.IGNORECASE)
    for ln in lines:
        m = stp_re.match(ln)
        if m:
            res[f"MSTI-{m.group(1)}/{m.group(2)}"] = f"{m.group(3).upper()}/{m.group(4).upper()}"
    return res


def count_arp(lines: list[str]) -> int | None:
    if not lines:
        return None
    for ln in lines:
        m = re.search(r"Total\s*:\s*(\d+)", ln, re.IGNORECASE)
        if m:
            return int(m.group(1))
    count = sum(1 for ln in lines if re.match(r"^\s*\d+\.\d+\.\d+\.\d+\s+[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}\b", ln, re.IGNORECASE))
    return count or None


def count_mac(lines: list[str]) -> int | None:
    if not lines:
        return None
    for ln in lines:
        m = re.search(r"Total\s+items\s+displayed\s*=\s*(\d+)", ln, re.IGNORECASE)
        if m:
            return int(m.group(1))
    count = sum(1 for ln in lines if re.match(r"^\s*[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}\b", ln, re.IGNORECASE))
    return count or None


def diff_device(
    device_name: str,
    pre_text: str,
    post_text: str,
    arp_drop_pct: float,
    mac_drop_pct: float,
    required_commands: tuple[str, ...] = (),
) -> dict[str, Any]:
    pre_sec = split_sections(pre_text)
    post_sec = split_sections(post_text)
    diffs: list[DiffItem] = []

    # Compare only like-for-like commands with evidence on both sides.
    covered: list[str] = []
    scope = set(pre_sec) | set(post_sec)

    def paired_rows(prefixes, parse):
        pre_lines = []
        post_lines = []
        for command in sorted(scope):
            if not any(command == p or command.startswith(p + " ") for p in prefixes):
                continue
            sides = [pre_sec.get(command, []), post_sec.get(command, [])]
            parsed = [parse(lines) for lines in sides]
            usable = [value is not None and value != {} for value in parsed]
            if not all(usable):
                status = ["parsed" if ok else "missing or unparsed" for ok in usable]
                diffs.append(DiffItem("P1", "Coverage", command, *status,
                                      "Collect matching readable output before making a recommendation."))
                continue
            covered.append(command)
            pre_lines.extend(sides[0])
            post_lines.extend(sides[1])
        return parse(pre_lines), parse(post_lines)

    # 1. Interfaces
    pre_if, post_if = paired_rows(("display interface brief", "display ip interface brief"), parse_interfaces)
    for intf in sorted(set(pre_if) | set(post_if)):
        if intf in pre_if and intf not in post_if:
            diffs.append(DiffItem("P0", "Interface", intf, f"{pre_if[intf][0]}/{pre_if[intf][1]}", "MISSING", "Interface disappeared in post capture"))
        elif intf not in pre_if and intf in post_if:
            diffs.append(DiffItem("INFO", "Interface", intf, "MISSING", f"{post_if[intf][0]}/{post_if[intf][1]}", "New interface present in post capture"))
        else:
            p0, p1 = pre_if[intf]
            q0, q1 = post_if[intf]
            if (p0 == "up" and q0 != "up") or (p1 == "up" and q1 != "up"):
                diffs.append(DiffItem("P0", "Interface", intf, f"{p0}/{p1}", f"{q0}/{q1}", "Active interface dropped UP -> DOWN"))
            elif (p0 != "up" and q0 == "up") or (p1 != "up" and q1 == "up"):
                diffs.append(DiffItem("INFO", "Interface", intf, f"{p0}/{p1}", f"{q0}/{q1}", "Interface came UP"))

    # 2. IP Routes
    pre_rt, post_rt = paired_rows(("display ip routing-table",), parse_routes)
    for prefix in sorted(set(pre_rt) | set(post_rt)):
        if prefix in pre_rt and prefix not in post_rt:
            diffs.append(DiffItem("P0", "Routing", prefix, f"{pre_rt[prefix][0]} ({pre_rt[prefix][1]})", "MISSING", "Route disappeared after cutover"))
        elif prefix not in pre_rt and prefix in post_rt:
            diffs.append(DiffItem("INFO", "Routing", prefix, "MISSING", f"{post_rt[prefix][0]} ({post_rt[prefix][1]})", "New route added"))
        elif pre_rt[prefix] != post_rt[prefix]:
            diffs.append(DiffItem("P1", "Routing", prefix, f"{pre_rt[prefix][0]} ({pre_rt[prefix][1]})", f"{post_rt[prefix][0]} ({post_rt[prefix][1]})", "Route protocol or next-hop changed"))

    # 3. OSPF Peers
    pre_ospf, post_ospf = paired_rows(("display ospf peer",), parse_ospf_peers)
    for peer in sorted(set(pre_ospf) | set(post_ospf)):
        if peer in pre_ospf and peer not in post_ospf:
            diffs.append(DiffItem("P0", "OSPF", peer, pre_ospf[peer], "MISSING", "OSPF neighbor disappeared"))
        elif peer not in pre_ospf and peer in post_ospf:
            diffs.append(DiffItem("INFO", "OSPF", peer, "MISSING", post_ospf[peer], "New OSPF neighbor established"))
        elif pre_ospf[peer].lower() == "full" and post_ospf[peer].lower() != "full":
            diffs.append(DiffItem("P0", "OSPF", peer, pre_ospf[peer], post_ospf[peer], "OSPF neighbor regressed from Full"))

    # 4. BGP Peers
    pre_bgp, post_bgp = paired_rows(("display bgp peer",), parse_bgp_peers)
    for peer in sorted(set(pre_bgp) | set(post_bgp)):
        if peer in pre_bgp and peer not in post_bgp:
            diffs.append(DiffItem("P0", "BGP", peer, f"{pre_bgp[peer][0]} (pref={pre_bgp[peer][1]})", "MISSING", "BGP peer disappeared"))
        elif peer not in pre_bgp and peer in post_bgp:
            diffs.append(DiffItem("INFO", "BGP", peer, "MISSING", f"{post_bgp[peer][0]} (pref={post_bgp[peer][1]})", "New BGP peer"))
        else:
            st1, pf1 = pre_bgp[peer]
            st2, pf2 = post_bgp[peer]
            if st1.lower() == "established" and st2.lower() != "established":
                diffs.append(DiffItem("P0", "BGP", peer, st1, st2, "BGP session dropped from Established"))
            elif pf1 is not None and pf2 is not None and pf1 > 0 and ((pf1 - pf2) / pf1) * 100.0 > 20.0:
                diffs.append(DiffItem("P1", "BGP", peer, f"pref={pf1}", f"pref={pf2}", "BGP received prefixes dropped > 20%"))

    # 5. Eth-Trunks
    pre_tr, post_tr = paired_rows(("display eth-trunk",), parse_eth_trunks)
    for tr in sorted(set(pre_tr) | set(post_tr)):
        for member in sorted(set(pre_tr.get(tr, {})) | set(post_tr.get(tr, {}))):
            s1 = pre_tr.get(tr, {}).get(member, "missing")
            s2 = post_tr.get(tr, {}).get(member, "missing")
            if s1 == "up" and s2 != "up":
                diffs.append(DiffItem("P0", "Eth-Trunk", f"{tr}:{member}", s1, s2, "Eth-Trunk or member port dropped"))

    # 6. VRRP / HRP / M-LAG
    pre_vrrp, post_vrrp = paired_rows(("display vrrp",), parse_vrrp)
    for k in sorted(set(pre_vrrp) | set(post_vrrp)):
        s1, s2 = pre_vrrp.get(k, "MISSING"), post_vrrp.get(k, "MISSING")
        if s1 != s2:
            sev = "P0" if s2 in ("MISSING", "Initialize") else "P1"
            diffs.append(DiffItem(sev, "VRRP", k, s1, s2, "VRRP state changed"))

    pre_ha, post_ha = paired_rows(("display hrp", "display m-lag", "display dfs-group"), parse_hrp_mlag)
    for k in sorted(set(pre_ha) | set(post_ha)):
        s1, s2 = pre_ha.get(k, "MISSING"), post_ha.get(k, "MISSING")
        if s1 != s2:
            sev = "P0" if ("down" in s2.lower() or "inactive" in s2.lower() or s2 == "MISSING") else "P1"
            diffs.append(DiffItem(sev, "HA/HRP/M-LAG", k, s1, s2, "HA role or sync state changed"))

    # 7. STP
    pre_stp, post_stp = paired_rows(("display stp brief",), parse_stp)
    for k in sorted(set(pre_stp) | set(post_stp)):
        s1, s2 = pre_stp.get(k, "MISSING"), post_stp.get(k, "MISSING")
        if s1 != s2:
            sev = "P1" if "FORWARDING" in s1 and "FORWARDING" not in s2 else "INFO"
            diffs.append(DiffItem(sev, "STP", k, s1, s2, "STP port role/state changed"))

    # 8. ARP & MAC counts
    pre_arp, post_arp = paired_rows(("display arp",), count_arp)
    if pre_arp is not None and post_arp is not None and pre_arp > 0:
        drop_pct = ((pre_arp - post_arp) / pre_arp) * 100.0
        if drop_pct > arp_drop_pct:
            diffs.append(DiffItem("P0", "ARP", "Total ARP entries", str(pre_arp), str(post_arp), f"ARP count dropped {drop_pct:.1f}% (threshold {arp_drop_pct}%)"))
        elif drop_pct > 0:
            diffs.append(DiffItem("INFO", "ARP", "Total ARP entries", str(pre_arp), str(post_arp), f"ARP count changed -{drop_pct:.1f}% (within threshold)"))

    pre_mac, post_mac = paired_rows(("display mac-address",), count_mac)
    if pre_mac is not None and post_mac is not None and pre_mac > 0:
        drop_pct = ((pre_mac - post_mac) / pre_mac) * 100.0
        if drop_pct > mac_drop_pct:
            diffs.append(DiffItem("P0", "MAC", "Total MAC entries", str(pre_mac), str(post_mac), f"MAC count dropped {drop_pct:.1f}% (threshold {mac_drop_pct}%)"))
        elif drop_pct > 0:
            diffs.append(DiffItem("INFO", "MAC", "Total MAC entries", str(pre_mac), str(post_mac), f"MAC count changed -{drop_pct:.1f}% (within threshold)"))

    incomplete = {item.item for item in diffs if item.domain == "Coverage"}
    for command in sorted(set(required_commands) - set(covered) - incomplete):
        diffs.append(DiffItem("P1", "Coverage", command, "unverified", "unverified",
                              "Required command was absent or unsupported; verify before approval."))
    if not covered and not any(item.domain == "Coverage" for item in diffs):
        diffs.append(DiffItem("P1", "Coverage", "capture", "unparsed", "unparsed",
                              "No supported command with parsed data in both captures."))

    p0 = sum(1 for d in diffs if d.severity == "P0")
    p1 = sum(1 for d in diffs if d.severity == "P1")
    verdict = "ROLLBACK_RECOMMENDED" if p0 > 0 else ("WARN" if p1 > 0 else "PASS")

    return {
        "device": device_name,
        "verdict": verdict,
        "compared_commands": covered,
        "uncompared_commands": sorted(scope - set(covered)),
        "counts": {"P0": p0, "P1": p1, "INFO": sum(1 for d in diffs if d.severity == "INFO")},
        "metrics": {
            "interfaces_pre": len(pre_if),
            "interfaces_post": len(post_if),
            "routes_pre": len(pre_rt),
            "routes_post": len(post_rt),
            "ospf_pre": len(pre_ospf),
            "ospf_post": len(post_ospf),
            "bgp_pre": len(pre_bgp),
            "bgp_post": len(post_bgp),
            "arp_pre": pre_arp,
            "arp_post": post_arp,
            "mac_pre": pre_mac,
            "mac_post": post_mac,
        },
        "diffs": [asdict(d) for d in diffs],
    }


def render_markdown(results: list[dict[str, Any]], overall_verdict: str, change_id: str | None) -> str:
    tot_p0 = sum(r["counts"]["P0"] for r in results)
    tot_p1 = sum(r["counts"]["P1"] for r in results)
    overall = {"WARN": "WARN (HOLD & VERIFY)", "PASS": "PASS (已比对项)"}.get(overall_verdict, overall_verdict)
    evidence = f"按变更 `{change_id}` 的采集清单核对" if change_id else "无采集清单，仅作本地预览"

    out = [
        "# 华为网络割接前后现网状态自动比对报告",
        "",
        f"- **设备记录数**：`{len(results)}` | **离线复核建议**：**{overall}**",
        f"- **配对依据**：{evidence}",
        f"- **异常汇总**：🔴 P0 关键回退/中断项 `{tot_p0}` | 🟠 P1 变更复核项 `{tot_p1}`",
        "",
        "建议仅适用于已比对命令；授权负责人结合计划、采集完整性与业务验证决定放行或回退。",
        "",
        "## 1. 分设备比对总览",
        "| 设备 | 证据状态 | 判定 | 接口 (前→后) | 路由 (前→后) | OSPF (前→后) | BGP (前→后) | ARP (前→后) | MAC (前→后) | P0 | P1 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in results:
        m = r["metrics"]
        c = r["counts"]
        counts = " | ".join(
            "—" if not m else f"{m[f'{key}_pre']}→{m[f'{key}_post']}"
            for key in ("interfaces", "routes", "ospf", "bgp", "arp", "mac")
        )
        out.append(f"| `{r['device']}` | `{r['evidence_status']}` | **{r['verdict']}** | {counts} | {c['P0']} | {c['P1']} |")
    out.append("")

    for r in results:
        out.append(f"## 2. 设备差异明细：`{r['device']}` (`{r['verdict']}`)")
        out.append("已比对命令：" + ("、".join(r["compared_commands"]) or "无") + "\n")
        if r["uncompared_commands"]:
            out.append("采集内未比对命令：" + "、".join(r["uncompared_commands"]) + "\n")
        if not r["diffs"]:
            out.append("- 未检测到状态回归或差异。\n")
            continue
        out.append("| 级别 | 维度 | 对象 | 割接前 | 割接后 | 说明 |")
        out.append("| --- | --- | --- | --- | --- | --- |")
        for d in r["diffs"]:
            out.append(
                f"| **{d['severity']}** | {d['domain']} | `{d['item']}` | `{d['pre_state']}` | `{d['post_state']}` | {d['detail']} |"
            )
        out.append("")

    return "\n".join(out)


def capture_files(path: pathlib.Path) -> dict[str, pathlib.Path]:
    if path.is_symlink():
        raise ValueError("Capture inputs must not be symbolic links.")
    if path.is_file():
        return {path.name: path}
    if not path.is_dir():
        raise ValueError("Supply an existing capture file or directory for each phase.")
    files = {}
    for member in path.iterdir():
        if member.suffix.lower() not in CAPTURE_SUFFIXES:
            continue
        if member.is_symlink():
            raise ValueError("Capture directories must not contain capture symlinks.")
        if member.is_file():
            files[member.name] = member
    if not files:
        raise ValueError("No capture files found in a supplied directory.")
    return files


def require_distinct_files(paths) -> None:
    seen = set()
    for path in paths:
        if path.is_symlink():
            raise ValueError("Evidence inputs must not be symbolic links.")
        info = path.stat()
        identity = (info.st_dev, info.st_ino)
        if identity in seen:
            raise ValueError("Capture evidence must use a separate file for each device and phase.")
        seen.add(identity)


def parse_timestamp(value: str) -> tuple[datetime, str]:
    match = STAMP_RE.fullmatch(value)
    if not match:
        raise ValueError("expected a timestamp with seconds and an explicit timezone")
    base, fraction, offset = match.groups()
    instant = datetime.fromisoformat(base + ("+00:00" if offset == "Z" else offset))
    # Compare subsecond digits separately to retain precision past microseconds.
    return instant, (fraction or "").rstrip("0")


def load_manifest(path: pathlib.Path, files: dict[str, pathlib.Path], phase: str) -> tuple[str, dict[str, ManifestCapture]]:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Supply a regular {phase} manifest file.")
    used_files = set()
    captures = {}
    change_id = ""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        columns = reader.fieldnames or []
        if len(columns) != len(set(columns)) or not MANIFEST_REQUIRED.issubset(columns):
            raise ValueError(f"The {phase} manifest has missing or duplicate columns.")
        for row in reader:
            where = f"The {phase} manifest at line {reader.line_num}"
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"{where} has a malformed row.")
            filename = row["file"]
            if (filename not in files or filename in used_files or "/" in filename or "\\" in filename
                    or pathlib.PureWindowsPath(filename).drive):
                raise ValueError(f"{where} must refer once to a capture basename in the supplied input.")
            device_id, row_change_id = row["device_id"], row["change_id"]
            if (device_id in captures or not OPAQUE_ID_RE.fullmatch(device_id)
                    or not OPAQUE_ID_RE.fullmatch(row_change_id)):
                raise ValueError(f"{where} needs valid change and unique device identifiers.")
            if row["phase"] != phase or (change_id and change_id != row_change_id):
                raise ValueError(f"{where} has an inconsistent phase or change ID.")
            change_id = row_change_id
            digest = row["sha256"].lower()
            if not re.fullmatch(r"[a-f0-9]{64}", digest):
                raise ValueError(f"{where} needs a SHA-256 hex digest.")
            try:
                instant = parse_timestamp(row["captured_at"])
            except ValueError as exc:
                raise ValueError(f"{where} needs a valid capture timestamp with a timezone.") from exc
            captures[device_id] = ManifestCapture(files[filename], digest, row["captured_at"], instant)
            used_files.add(filename)
    if used_files != files.keys():
        raise ValueError(f"The {phase} manifest must cover every supplied capture exactly once.")
    return change_id, captures


def pairing_warning(device: str, status: str, detail: str) -> dict[str, Any]:
    finding = DiffItem("P1", "Evidence", "capture pairing", "unverified", "unverified", detail)
    return {"device": device, "verdict": "WARN", "evidence_status": status, "compared_commands": [],
            "uncompared_commands": [], "counts": {"P0": 0, "P1": 1, "INFO": 0}, "metrics": {},
            "diffs": [asdict(finding)]}


def manifest_results(args, pre: dict[str, pathlib.Path], post: dict[str, pathlib.Path], required_commands):
    change_id, before = load_manifest(args.pre_manifest.expanduser(), pre, "pre")
    post_change_id, after = load_manifest(args.post_manifest.expanduser(), post, "post")
    if change_id != post_change_id:
        raise ValueError("Pre and Post manifests must use the same change ID.")
    results = []
    for device in sorted(before.keys() | after.keys()):
        first, second = before.get(device), after.get(device)
        if first is None or second is None:
            (first or second).read()  # Check the integrity of unmatched captures as well.
            missing = "Pre" if first is None else "Post"
            results.append(pairing_warning(device, "UNMATCHED_CAPTURE", f"No {missing} capture for this stable device ID."))
            continue
        if first.instant >= second.instant:
            raise ValueError("Each Post capture timestamp must be later than its Pre capture timestamp.")
        result = diff_device(device, first.read(), second.read(), args.arp_drop_pct, args.mac_drop_pct, required_commands)
        result.update(evidence_status="MANIFEST_VERIFIED", captured_at={"pre": first.captured_at, "post": second.captured_at})
        results.append(result)
    return change_id, results


def named_prompts(text: str) -> set[str]:
    prompts = set()
    for line in clean_log(text).splitlines():
        header = CMD_HEADER_RE.match(line)
        prompt = header.group("prompt") if header else None
        if prompt and NAMED_PROMPT_RE.fullmatch(prompt) and not ORDINAL_PROMPT_RE.fullmatch(prompt):
            prompts.add(prompt.casefold())
    return prompts


def legacy_result(device: str, first: str, second: str, args, required_commands) -> dict[str, Any]:
    if len(named_prompts(first) | named_prompts(second)) > 1:
        return pairing_warning(device, "IDENTITY_MISMATCH", "Named CLI prompts conflict. Confirm the capture identities before comparison.")
    result = diff_device(device, first, second, args.arp_drop_pct, args.mac_drop_pct, required_commands)
    identity = DiffItem("P1", "Evidence", "capture pairing", "unverified", "unverified",
                        "Legacy inputs provide a preview. Supply both manifests before drawing a change recommendation.")
    result["diffs"].insert(0, asdict(identity))
    for finding in result["diffs"]:
        if finding["severity"] == "P0":
            finding["severity"] = "P1"
            finding["detail"] = "Potential P0 after verification. " + finding["detail"]
    counts = result["counts"]
    counts["P1"] += counts["P0"] + 1
    counts["P0"] = 0
    result.update(verdict="WARN", evidence_status="LEGACY_UNVERIFIED")
    return result


def legacy_results(args, pre: dict[str, pathlib.Path], post: dict[str, pathlib.Path], required_commands):
    if args.pre.is_file() and args.post.is_file():
        pairs = [(args.pre, args.post)]
    else:
        if pre.keys() != post.keys():
            raise ValueError("Unpaired capture filenames in legacy inputs.")
        pairs = [(pre[name], post[name]) for name in sorted(pre)]
    return [legacy_result(first.stem, first.read_text(encoding="utf-8-sig"), second.read_text(encoding="utf-8-sig"),
                          args, required_commands) for first, second in pairs]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="Compare Huawei Pre-cutover vs Post-cutover display logs and generate a GO/ROLLBACK report."
    )
    parser.add_argument("--pre", required=True, type=pathlib.Path, help="Pre-cutover capture file or directory.")
    parser.add_argument("--post", required=True, type=pathlib.Path, help="Post-cutover capture file or directory.")
    parser.add_argument("--pre-manifest", type=pathlib.Path, help="Reviewed CSV manifest for the Pre captures.")
    parser.add_argument("--post-manifest", type=pathlib.Path, help="Reviewed CSV manifest for the Post captures.")
    parser.add_argument("--arp-drop-pct", type=float, default=10.0, help="P0 alert threshold for ARP count drop %% (default: 10.0).")
    parser.add_argument("--mac-drop-pct", type=float, default=10.0, help="P0 alert threshold for MAC count drop %% (default: 10.0).")
    parser.add_argument("--require-command", action="append", default=[],
                        help="Exact display command required for every pair; repeat for additional commands.")
    parser.add_argument("--json", action="store_true", help="Output JSON instead of Markdown.")
    parser.add_argument("-o", "--output", help="Optional output file path.")
    args = parser.parse_args(argv[1:])
    if (args.pre_manifest is None) != (args.post_manifest is None):
        parser.error("Supply both --pre-manifest and --post-manifest, or neither for a preview.")
    args.pre, args.post = args.pre.expanduser(), args.post.expanduser()

    required_commands = tuple(" ".join(value.lower().split()) for value in args.require_command)
    for command in required_commands:
        if not re.fullmatch(r"display [a-z0-9-]+(?: [a-z0-9-]+)*", command):
            parser.error("--require-command expects an exact display command name.")
    for pct in (args.arp_drop_pct, args.mac_drop_pct):
        if not math.isfinite(pct) or not 0 <= pct <= 100:
            parser.error("Drop thresholds must be finite percentages from 0 to 100.")
    try:
        pre, post = capture_files(args.pre), capture_files(args.post)
        paths = (*pre.values(), *post.values())
        change_id = None
        if args.pre_manifest:
            require_distinct_files((*paths, args.pre_manifest.expanduser(), args.post_manifest.expanduser()))
            change_id, results = manifest_results(args, pre, post, required_commands)
        else:
            if args.pre.is_file() != args.post.is_file():
                raise ValueError("Legacy inputs must both be files or both be directories.")
            require_distinct_files(paths)
            results = legacy_results(args, pre, post, required_commands)
    except (OSError, UnicodeError, csv.Error) as exc:
        print(f"[ERROR] Unable to read local evidence ({type(exc).__name__}).", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    payload = {
        "device_count": len(results),
        "advisory_only": True,
        "pairing_mode": "manifest" if change_id else "legacy",
        "overall_verdict": (
            "ROLLBACK_RECOMMENDED"
            if any(r["verdict"] == "ROLLBACK_RECOMMENDED" for r in results)
            else ("WARN" if any(r["verdict"] == "WARN" for r in results) else "PASS")
        ),
        "devices": results,
    }
    if change_id:
        payload["change_id"] = change_id
    rendered = (json.dumps(payload, ensure_ascii=False, indent=2) if args.json
                else render_markdown(results, payload["overall_verdict"], change_id))

    if args.output:
        out_path = pathlib.Path(args.output).expanduser()
        try:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            with out_path.open("x", encoding="utf-8") as report:
                report.write(rendered)
        except OSError as exc:
            print(f"[ERROR] {exc}", file=sys.stderr)
            return 1
        print(f"Wrote cutover diff report to {out_path}")
    else:
        print(rendered)
    return {"PASS": 0, "WARN": 2, "ROLLBACK_RECOMMENDED": 3}[payload["overall_verdict"]]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main(sys.argv))
