#!/usr/bin/env python3
"""Deterministic Pre/Post live-state diff engine for Huawei VRP / YunShan cutovers.

Uses Python standard library only. Parses single combined capture files or matched
directories of Pre vs Post Huawei 'display' outputs across interfaces, IP routes,
OSPF/BGP peers, Eth-Trunks, VRRP/HRP/M-LAG HA states, STP, ARP, and MAC tables,
producing a GO / HOLD / ROLLBACK_RECOMMENDED report in Markdown or JSON.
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

CMD_HEADER_RE = re.compile(
    r"^\s*(?:<[^>]+>|\[[^\]]+\]|#\s*)?\s*(display\s+[a-z0-9\- ]+?)\s*$",
    re.IGNORECASE,
)


@dataclass
class DiffItem:
    severity: str  # P0, P1, INFO
    domain: str
    item: str
    pre_state: str
    post_state: str
    detail: str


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
            cmd = re.sub(r"\s+", " ", m.group(1).strip().lower())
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


def render_markdown(results: list[dict[str, Any]]) -> str:
    tot_p0 = sum(r["counts"]["P0"] for r in results)
    tot_p1 = sum(r["counts"]["P1"] for r in results)
    overall = "ROLLBACK_RECOMMENDED" if tot_p0 > 0 else ("WARN (HOLD & VERIFY)" if tot_p1 > 0 else "PASS (已比对项)")

    out = [
        "# 华为网络割接前后现网状态自动比对报告",
        "",
        f"- **比对设备数**：`{len(results)}` | **离线复核建议**：**{overall}**",
        f"- **异常汇总**：🔴 P0 关键回退/中断项 `{tot_p0}` | 🟠 P1 变更复核项 `{tot_p1}`",
        "",
        "建议仅适用于已比对命令；授权负责人结合计划、采集完整性与业务验证决定放行或回退。",
        "",
        "## 1. 分设备比对总览",
        "| 设备 | 判定 | 接口 (前→后) | 路由 (前→后) | OSPF (前→后) | BGP (前→后) | ARP (前→后) | MAC (前→后) | P0 | P1 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in results:
        m = r["metrics"]
        c = r["counts"]
        out.append(
            f"| `{r['device']}` | **{r['verdict']}** | {m['interfaces_pre']}→{m['interfaces_post']} | "
            f"{m['routes_pre']}→{m['routes_post']} | {m['ospf_pre']}→{m['ospf_post']} | {m['bgp_pre']}→{m['bgp_post']} | "
            f"{m['arp_pre']}→{m['arp_post']} | {m['mac_pre']}→{m['mac_post']} | {c['P0']} | {c['P1']} |"
        )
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


def pair_inputs(pre_path: pathlib.Path, post_path: pathlib.Path) -> list[tuple[str, pathlib.Path, pathlib.Path]]:
    if pre_path == post_path or (pre_path.exists() and post_path.exists() and pre_path.samefile(post_path)):
        raise ValueError("Supply separate Pre and Post captures.")
    if pre_path.is_file() and post_path.is_file():
        return [(pre_path.stem, pre_path, post_path)]
    if pre_path.is_dir() and post_path.is_dir():
        pre_files = {p.name: p for p in pre_path.iterdir() if p.is_file() and p.suffix.lower() in {".txt", ".log", ".cfg"}}
        post_files = {p.name: p for p in post_path.iterdir() if p.is_file() and p.suffix.lower() in {".txt", ".log", ".cfg"}}
        if set(pre_files) != set(post_files):
            raise ValueError("Unpaired capture filenames: " + ", ".join(sorted(set(pre_files) ^ set(post_files))))
        common = sorted(pre_files)
        if not common:
            raise ValueError("No matching filenames found between --pre and --post directories.")
        for name in common:
            if pre_files[name].is_symlink() or post_files[name].is_symlink() or pre_files[name].samefile(post_files[name]):
                raise ValueError("Capture pair must contain separate regular files: " + name)
        return [(pathlib.Path(name).stem, pre_files[name], post_files[name]) for name in common]
    raise ValueError("--pre and --post must both be files or both be directories.")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="Compare Huawei Pre-cutover vs Post-cutover display logs and generate a GO/ROLLBACK report."
    )
    parser.add_argument("--pre", required=True, help="Pre-cutover capture file or directory.")
    parser.add_argument("--post", required=True, help="Post-cutover capture file or directory.")
    parser.add_argument("--arp-drop-pct", type=float, default=10.0, help="P0 alert threshold for ARP count drop %% (default: 10.0).")
    parser.add_argument("--mac-drop-pct", type=float, default=10.0, help="P0 alert threshold for MAC count drop %% (default: 10.0).")
    parser.add_argument("--require-command", action="append", default=[],
                        help="Exact display command required for every pair; repeat for additional commands.")
    parser.add_argument("--json", action="store_true", help="Output JSON instead of Markdown.")
    parser.add_argument("-o", "--output", help="Optional output file path.")
    args = parser.parse_args(argv[1:])

    required_commands = tuple(" ".join(value.lower().split()) for value in args.require_command)
    for command in required_commands:
        if not re.fullmatch(r"display [a-z0-9-]+(?: [a-z0-9-]+)*", command):
            parser.error("--require-command expects an exact display command name.")
    for pct in (args.arp_drop_pct, args.mac_drop_pct):
        if not math.isfinite(pct) or not 0 <= pct <= 100:
            parser.error("Drop thresholds must be finite percentages from 0 to 100.")
    try:
        pairs = pair_inputs(
            pathlib.Path(args.pre).expanduser().resolve(),
            pathlib.Path(args.post).expanduser().resolve(),
        )
        results = []
        for dev, p_pre, p_post in pairs:
            res = diff_device(
                dev,
                p_pre.read_text(encoding="utf-8", errors="strict"),
                p_post.read_text(encoding="utf-8", errors="strict"),
                args.arp_drop_pct,
                args.mac_drop_pct,
                required_commands,
            )
            results.append(res)

    except (OSError, UnicodeError, ValueError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    payload = {
        "device_count": len(results),
        "advisory_only": True,
        "overall_verdict": (
            "ROLLBACK_RECOMMENDED"
            if any(r["verdict"] == "ROLLBACK_RECOMMENDED" for r in results)
            else ("WARN" if any(r["verdict"] == "WARN" for r in results) else "PASS")
        ),
        "devices": results,
    }
    rendered = json.dumps(payload, ensure_ascii=False, indent=2) if args.json else render_markdown(results)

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
