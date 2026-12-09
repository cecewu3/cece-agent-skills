#!/usr/bin/env python3
"""Deterministic Huawei USG Firewall NAT, Server-Map, Multi-ISP PBR, HRP & vsys Checker.

Uses Python 3.8+ standard library only. Parses Huawei USG6000E/F/G/12000/9500/XH6000
configuration files (.cfg/.txt), including optional paired Active/Standby peer configs,
to catch high-impact forwarding and high-availability defects:

1. NAT Server vs Security Policy alignment (Huawei USG forwarding order:
   Server-Map Dest-NAT -> Route Lookup -> Security Policy on POST-NAT inside IP -> Source NAT)
2. Multi-ISP reverse-route (源进源出) & healthcheck (健康检查) gaps
3. Hairpin / Intra-zone NAT reflection hints (untrust-published DMZ/Trust servers)
4. HRP Active/Standby & Active/Active integrity and cross-peer symmetry (--peer)
5. Virtual System (vsys) resource-class quota & interface assignment audit
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import pathlib
import re
import sys
from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Finding:
    rule_id: str
    severity: str  # P0, P1, P2, INFO
    category: str
    device: str
    line: int
    summary: str
    evidence: str
    remediation: str


@dataclass
class NatServerEntry:
    line: int
    name: str
    protocol: str
    global_ip: str
    global_port: str
    inside_ip: str
    inside_port: str
    no_reverse: bool
    vrrp: str
    raw: str


@dataclass
class SecurityRule:
    line: int
    name: str
    action: str = "unknown"
    disabled: bool = False
    src_zones: list[str] = field(default_factory=list)
    dst_zones: list[str] = field(default_factory=list)
    src_addrs: list[str] = field(default_factory=list)
    dst_addrs: list[str] = field(default_factory=list)
    services: list[str] = field(default_factory=list)


@dataclass
class NatPolicyRule:
    line: int
    name: str
    src_zones: list[str] = field(default_factory=list)
    dst_zones: list[str] = field(default_factory=list)
    dst_addrs: list[str] = field(default_factory=list)
    action: str = ""


@dataclass
class ParsedUsgConfig:
    filename: str
    sysname: str = "UNKNOWN"
    interfaces: dict[str, dict[str, Any]] = field(default_factory=dict)
    zones: dict[str, list[str]] = field(default_factory=dict)
    address_sets: dict[str, list[str]] = field(default_factory=dict)
    nat_servers: list[NatServerEntry] = field(default_factory=list)
    security_rules: list[SecurityRule] = field(default_factory=list)
    nat_policy_rules: list[NatPolicyRule] = field(default_factory=list)
    healthchecks: list[tuple[int, str]] = field(default_factory=list)
    pbr_rules: list[tuple[int, str, bool]] = field(default_factory=list)  # (line, name, has_healthcheck)
    multi_linkif_used: bool = False
    isp_links: list[tuple[int, str, bool, bool]] = field(default_factory=list)  # (line, intf, reverse_route, healthcheck)
    hrp_enabled: bool = False
    hrp_line: int = 0
    hrp_interfaces: list[tuple[int, str, str]] = field(default_factory=list)
    hrp_mirror_session: bool = False
    hrp_mirror_config: bool = False
    hrp_tracks: list[tuple[int, str]] = field(default_factory=list)
    vrrp_vrids: list[tuple[int, str, str, str]] = field(default_factory=list)  # (line, intf, vrid, mode)
    vsys_enabled: bool = False
    vsys_list: dict[str, dict[str, Any]] = field(default_factory=dict)
    static_default_routes: list[tuple[int, str, bool]] = field(default_factory=list)  # (line, nh_or_intf, has_track)


IP_RE = re.compile(r"\b(\d{1,3}(?:\.\d{1,3}){3})\b")


def is_valid_ipv4(val: str) -> bool:
    try:
        ipaddress.IPv4Address(val)
        return True
    except ValueError:
        return False


def is_private_ip(val: str) -> bool:
    try:
        ip = ipaddress.IPv4Address(val)
        return ip.is_private or ip.is_loopback or ip.is_link_local
    except ValueError:
        return False


def parse_usg_config(path: pathlib.Path) -> ParsedUsgConfig:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    cfg = ParsedUsgConfig(filename=path.name)

    section: str | None = None
    cur_intf: str | None = None
    cur_zone: str | None = None
    cur_addrset: str | None = None
    cur_sec_rule: SecurityRule | None = None
    cur_nat_rule: NatPolicyRule | None = None
    cur_pbr_rule: str | None = None
    cur_pbr_line: int = 0
    cur_pbr_hc: bool = False
    cur_vsys: str | None = None

    def flush_subblock() -> None:
        nonlocal cur_sec_rule, cur_nat_rule, cur_pbr_rule, cur_pbr_line, cur_pbr_hc
        if cur_sec_rule is not None:
            cfg.security_rules.append(cur_sec_rule)
            cur_sec_rule = None
        if cur_nat_rule is not None:
            cfg.nat_policy_rules.append(cur_nat_rule)
            cur_nat_rule = None
        if cur_pbr_rule is not None:
            cfg.pbr_rules.append((cur_pbr_line, cur_pbr_rule, cur_pbr_hc))
            cur_pbr_rule = None
            cur_pbr_hc = False

    for idx, raw in enumerate(lines, start=1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            if stripped == "#":
                flush_subblock()
                section = None
                cur_intf = None
                cur_zone = None
                cur_addrset = None
                cur_vsys = None
            continue

        indent = len(raw) - len(raw.lstrip(" "))

        if indent == 0:
            flush_subblock()
            cur_intf = None
            cur_zone = None
            cur_addrset = None
            cur_vsys = None
            section = None

            m_sys = re.match(r"^sysname\s+(\S+)", stripped)
            if m_sys:
                cfg.sysname = m_sys.group(1)
                continue

            m_if = re.match(r"^interface\s+(\S+)", stripped)
            if m_if:
                section = "interface"
                cur_intf = m_if.group(1)
                cfg.interfaces.setdefault(
                    cur_intf,
                    {
                        "line": idx,
                        "ips": [],
                        "reverse_route": False,
                        "gateway": "",
                        "healthcheck": "",
                        "vrrp": [],
                        "shutdown": False,
                    },
                )
                continue

            m_z = re.match(r"^firewall zone(?:\s+name)?\s+(\S+)", stripped)
            if m_z:
                section = "zone"
                cur_zone = m_z.group(1).lower()
                cfg.zones.setdefault(cur_zone, [])
                continue

            m_as = re.match(r"^ip address-set\s+(\S+)\s+type", stripped)
            if m_as:
                section = "address-set"
                cur_addrset = m_as.group(1)
                cfg.address_sets.setdefault(cur_addrset, [])
                continue

            if stripped == "security-policy":
                section = "security-policy"
                continue
            if stripped == "nat-policy":
                section = "nat-policy"
                continue
            if stripped == "policy-based-route":
                section = "pbr"
                continue
            if stripped == "multi-linkif":
                section = "multi-linkif"
                cfg.multi_linkif_used = True
                continue

            m_hc = re.match(r"^healthcheck\s+name\s+(\S+)", stripped)
            if m_hc:
                cfg.healthchecks.append((idx, m_hc.group(1)))
                section = "healthcheck"
                continue

            if stripped == "hrp enable":
                cfg.hrp_enabled = True
                cfg.hrp_line = idx
                continue
            m_hrp_if = re.match(r"^hrp interface\s+(\S+)\s+remote\s+(\S+)", stripped)
            if m_hrp_if:
                cfg.hrp_interfaces.append((idx, m_hrp_if.group(1), m_hrp_if.group(2)))
                continue
            if stripped == "hrp mirror session enable":
                cfg.hrp_mirror_session = True
                continue
            if stripped == "hrp mirror config enable":
                cfg.hrp_mirror_config = True
                continue
            m_trk = re.match(r"^hrp track\s+(.+)", stripped)
            if m_trk:
                cfg.hrp_tracks.append((idx, m_trk.group(1).strip()))
                continue

            if stripped == "vsys enable":
                cfg.vsys_enabled = True
                continue
            m_vs = re.match(r"^vsys name\s+(\S+)", stripped)
            if m_vs:
                section = "vsys"
                cur_vsys = m_vs.group(1)
                cfg.vsys_list.setdefault(cur_vsys, {"line": idx, "resource_class": "", "interfaces": []})
                continue

            m_ns = re.match(r"^nat server\s+(?:(\S+)\s+)?(.+)", stripped)
            if m_ns and "global" in stripped and "inside" in stripped:
                name_tok = ""
                body = stripped
                m_named = re.match(r"^nat server\s+(?!protocol\b|global\b|zone\b)(\S+)\s+(.+)", stripped)
                if m_named:
                    name_tok = m_named.group(1)
                    body = m_named.group(2)
                m_proto = re.search(r"\bprotocol\s+(\S+)", body)
                m_glob = re.search(r"\bglobal\s+(\d{1,3}(?:\.\d{1,3}){3}|current-interface)(?:\s+(\S+))?", body)
                m_ins = re.search(r"\binside\s+(\d{1,3}(?:\.\d{1,3}){3})(?:\s+(\S+))?", body)
                m_vrrp = re.search(r"\bvrrp\s+(\d+)", body)
                if m_glob and m_ins:
                    g_port = m_glob.group(2) or ""
                    if g_port in ("inside", "no-reverse", "unr-route", "vrrp"):
                        g_port = ""
                    i_port = m_ins.group(2) or ""
                    if i_port in ("no-reverse", "unr-route", "vrrp"):
                        i_port = ""
                    cfg.nat_servers.append(
                        NatServerEntry(
                            line=idx,
                            name=name_tok or f"line-{idx}",
                            protocol=m_proto.group(1) if m_proto else "any",
                            global_ip=m_glob.group(1),
                            global_port=g_port,
                            inside_ip=m_ins.group(1),
                            inside_port=i_port,
                            no_reverse="no-reverse" in body,
                            vrrp=m_vrrp.group(1) if m_vrrp else "",
                            raw=stripped,
                        )
                    )
                continue

            m_rt = re.match(r"^ip route-static\s+0\.0\.0\.0\s+0(?:\.0\.0\.0)?\s+(.+)", stripped)
            if m_rt:
                rest = m_rt.group(1)
                has_track = "track " in rest or "healthcheck" in rest
                cfg.static_default_routes.append((idx, rest.strip(), has_track))
                continue

            continue

        # Indented lines inside sections
        if section == "interface" and cur_intf:
            info = cfg.interfaces[cur_intf]
            m_ip = re.match(r"^ip address\s+(\d{1,3}(?:\.\d{1,3}){3})\s+(\S+)", stripped)
            if m_ip:
                info["ips"].append(f"{m_ip.group(1)}/{m_ip.group(2)}")
            elif stripped == "reverse-route enable":
                info["reverse_route"] = True
            elif stripped.startswith("gateway "):
                info["gateway"] = stripped.split(None, 1)[1]
            elif "healthcheck" in stripped:
                info["healthcheck"] = stripped
            elif stripped == "shutdown":
                info["shutdown"] = True
            else:
                m_vrrp = re.match(r"^vrrp vrid\s+(\d+)\s+virtual-ip\s+\S+(?:\s+(active|standby))?", stripped)
                if m_vrrp:
                    vrid = m_vrrp.group(1)
                    mode = m_vrrp.group(2) or "unspecified"
                    info["vrrp"].append((idx, vrid, mode))
                    cfg.vrrp_vrids.append((idx, cur_intf, vrid, mode))

        elif section == "zone" and cur_zone:
            m_add = re.match(r"^add interface\s+(\S+)", stripped)
            if m_add:
                cfg.zones[cur_zone].append(m_add.group(1))

        elif section == "address-set" and cur_addrset:
            ips = IP_RE.findall(stripped)
            for ip in ips:
                if is_valid_ipv4(ip):
                    cfg.address_sets[cur_addrset].append(ip)

        elif section == "security-policy":
            m_rule = re.match(r"^rule name\s+(.+)", stripped)
            if m_rule:
                flush_subblock()
                cur_sec_rule = SecurityRule(line=idx, name=m_rule.group(1).strip())
            elif cur_sec_rule is not None:
                if stripped == "disable":
                    cur_sec_rule.disabled = True
                elif stripped.startswith("source-zone "):
                    cur_sec_rule.src_zones.append(stripped.split(None, 1)[1].lower())
                elif stripped.startswith("destination-zone "):
                    cur_sec_rule.dst_zones.append(stripped.split(None, 1)[1].lower())
                elif stripped.startswith("source-address "):
                    cur_sec_rule.src_addrs.append(stripped.split(None, 1)[1])
                elif stripped.startswith("destination-address "):
                    cur_sec_rule.dst_addrs.append(stripped.split(None, 1)[1])
                elif stripped.startswith("service "):
                    cur_sec_rule.services.append(stripped.split(None, 1)[1])
                elif stripped.startswith("action "):
                    cur_sec_rule.action = stripped.split(None, 1)[1].lower()

        elif section == "nat-policy":
            m_rule = re.match(r"^rule name\s+(.+)", stripped)
            if m_rule:
                flush_subblock()
                cur_nat_rule = NatPolicyRule(line=idx, name=m_rule.group(1).strip())
            elif cur_nat_rule is not None:
                if stripped.startswith("source-zone "):
                    cur_nat_rule.src_zones.append(stripped.split(None, 1)[1].lower())
                elif stripped.startswith("destination-zone "):
                    cur_nat_rule.dst_zones.append(stripped.split(None, 1)[1].lower())
                elif stripped.startswith("destination-address "):
                    cur_nat_rule.dst_addrs.append(stripped.split(None, 1)[1])
                elif stripped.startswith("action "):
                    cur_nat_rule.action = stripped.split(None, 1)[1].lower()

        elif section == "pbr":
            m_rule = re.match(r"^rule name\s+(.+)", stripped)
            if m_rule:
                flush_subblock()
                cur_pbr_rule = m_rule.group(1).strip()
                cur_pbr_line = idx
                cur_pbr_hc = False
            elif cur_pbr_rule is not None and ("healthcheck" in stripped or "track " in stripped or "smart-link" in stripped):
                cur_pbr_hc = True

        elif section == "vsys" and cur_vsys:
            m_rc = re.match(r"^assign resource-class\s+(\S+)", stripped)
            if m_rc:
                cfg.vsys_list[cur_vsys]["resource_class"] = m_rc.group(1)
            m_vi = re.match(r"^assign interface\s+(\S+)", stripped)
            if m_vi:
                cfg.vsys_list[cur_vsys]["interfaces"].append(m_vi.group(1))

    flush_subblock()

    # Summarize untrust/ISP interfaces
    untrust_intfs = set(cfg.zones.get("untrust", []))
    for zname, intfs in cfg.zones.items():
        if "isp" in zname or "wan" in zname or "untrust" in zname:
            untrust_intfs.update(intfs)
    for intf in sorted(untrust_intfs):
        info = cfg.interfaces.get(intf)
        if info and not info.get("shutdown"):
            cfg.isp_links.append(
                (info["line"], intf, bool(info["reverse_route"]), bool(info["healthcheck"]))
            )

    return cfg


def rule_matches_ip(rule_addrs: list[str], target_ip: str, addr_sets: dict[str, list[str]]) -> bool:
    if not rule_addrs:
        return True  # implicit any in USG when omitted
    for expr in rule_addrs:
        if expr.strip().lower() == "any":
            return True
        if target_ip in expr:
            return True
        m_as = re.match(r"^address-set\s+(\S+)", expr)
        if m_as and target_ip in addr_sets.get(m_as.group(1), []):
            return True
        # Check CIDR / subnet match
        m_sub = re.match(r"^(\d{1,3}(?:\.\d{1,3}){3})\s+(?:mask\s+)?(\d{1,3}(?:\.\d{1,3}){3}|\d{1,2})", expr)
        if m_sub:
            try:
                net = ipaddress.IPv4Network(f"{m_sub.group(1)}/{m_sub.group(2)}", strict=False)
                if ipaddress.IPv4Address(target_ip) in net:
                    return True
            except ValueError:
                pass
    return False


def analyze_single(cfg: ParsedUsgConfig) -> list[Finding]:
    findings: list[Finding] = []
    dev = cfg.sysname if cfg.sysname != "UNKNOWN" else cfg.filename
    active_permit_rules = [r for r in cfg.security_rules if not r.disabled and r.action == "permit"]

    # 1. NAT Server vs Security Policy (Forwarding order: Server-Map -> Route -> Security Policy [POST-NAT IP!] -> Source NAT)
    for ns in cfg.nat_servers:
        inbound_rules = [
            r
            for r in active_permit_rules
            if (not r.src_zones or any("untrust" in z or "isp" in z or "wan" in z for z in r.src_zones))
        ]
        matched_inside = any(rule_matches_ip(r.dst_addrs, ns.inside_ip, cfg.address_sets) for r in inbound_rules)
        matched_global_only = (
            ns.global_ip != "current-interface"
            and is_valid_ipv4(ns.global_ip)
            and any(
                rule_matches_ip(r.dst_addrs, ns.global_ip, cfg.address_sets)
                and not rule_matches_ip(r.dst_addrs, ns.inside_ip, cfg.address_sets)
                for r in inbound_rules
            )
        )

        if matched_global_only and not matched_inside:
            findings.append(
                Finding(
                    rule_id="NAT-001",
                    severity="P0",
                    category="NAT Server / Security Policy Alignment",
                    device=dev,
                    line=ns.line,
                    summary=f"NAT Server '{ns.name}' ({ns.global_ip} -> {ns.inside_ip}) 的入向安全策略误填公网 Global IP，未放通转换后的私网 Inside IP",
                    evidence=ns.raw,
                    remediation=(
                        f"华为 USG 转发顺序为 Server-Map 目的 NAT -> 查路由 -> 安全策略。请将入向安全策略 "
                        f"destination-address 改为转换后的内网地址 {ns.inside_ip}（目的域为内网业务域如 dmz/trust），并在 Info-Finder 核对版本行为。"
                    ),
                )
            )
        elif not matched_inside:
            findings.append(
                Finding(
                    rule_id="NAT-002",
                    severity="P1",
                    category="NAT Server / Security Policy Alignment",
                    device=dev,
                    line=ns.line,
                    summary=f"NAT Server '{ns.name}' ({ns.global_ip} -> {ns.inside_ip}) 未检测到匹配的入向 permit 安全策略",
                    evidence=ns.raw,
                    remediation=(
                        f"核查是否存在 untrust -> <业务域>、destination-address {ns.inside_ip} 的放通策略；"
                        f"若属已下线映射，请清理冗余 nat server 避免公网端口暴露。"
                    ),
                )
            )

        # Hairpin / Bidirectional NAT hint
        has_internal_nat_reflection = any(
            (any(z in ("trust", "dmz", "internal") for z in nr.src_zones) and any(z in ("trust", "dmz", "internal") for z in nr.dst_zones))
            for nr in cfg.nat_policy_rules
        )
        if ns.global_ip != "current-interface" and not has_internal_nat_reflection:
            findings.append(
                Finding(
                    rule_id="NAT-003",
                    severity="INFO",
                    category="Hairpin / Bidirectional NAT",
                    device=dev,
                    line=ns.line,
                    summary=f"NAT Server '{ns.name}' 发布了公网映射 {ns.global_ip} -> {ns.inside_ip}，未检测到内网域间/域内回流源 NAT",
                    evidence=ns.raw,
                    remediation=(
                        "若内网用户需通过公网 IP/公网域名访问同网段或 DMZ 服务器，请规划 DNS 内部解析（Split-DNS）"
                        "或在 USG 配置域内双向 NAT（源 NAT 转换为防火墙接口/地址池 IP）以防三层异步回包失败。"
                    ),
                )
            )

    # 2. Multi-ISP Reverse-Route & Healthcheck
    is_multi_isp = len(cfg.isp_links) >= 2 or len(cfg.static_default_routes) >= 2 or cfg.multi_linkif_used
    if is_multi_isp:
        missing_rr = [item for item in cfg.isp_links if not item[2]]
        if missing_rr:
            intf_list = ", ".join(x[1] for x in missing_rr)
            findings.append(
                Finding(
                    rule_id="ISP-001",
                    severity="P0",
                    category="Multi-ISP Routing",
                    device=dev,
                    line=missing_rr[0][0],
                    summary=f"多运营商/多出口场景下，外网接口 ({intf_list}) 未开启 reverse-route enable（源进源出）",
                    evidence=f"Untrust/ISP active interfaces: {[x[1] for x in cfg.isp_links]}",
                    remediation=(
                        "在每个外网 ISP 接口视图下配置 gateway <isp-gw> 与 reverse-route enable，"
                        "避免从运营商 B 进入的入向访问/NAT Server 回包走默认路由从运营商 A 发出导致异步丢包。"
                    ),
                )
            )

        if not cfg.healthchecks:
            findings.append(
                Finding(
                    rule_id="ISP-002",
                    severity="P1",
                    category="Multi-ISP Healthcheck",
                    device=dev,
                    line=cfg.isp_links[0][0] if cfg.isp_links else 1,
                    summary="多出口/多默认路由场景未配置 healthcheck 健康检查模板",
                    evidence=f"ISP links={len(cfg.isp_links)}, default routes={len(cfg.static_default_routes)}, healthchecks=0",
                    remediation=(
                        "配置 healthcheck（ICMP/TCP/DNS 探测运营商上游核心或双目标 IP）并绑定到静态默认路由或智能选路/PBR，"
                        "防止运营商光猫在线但上游断网形成路由黑洞。"
                    ),
                )
            )
        else:
            untracked_routes = [r for r in cfg.static_default_routes if not r[2]]
            if len(cfg.static_default_routes) >= 2 and untracked_routes:
                findings.append(
                    Finding(
                        rule_id="ISP-003",
                        severity="P1",
                        category="Multi-ISP Healthcheck",
                        device=dev,
                        line=untracked_routes[0][0],
                        summary="存在多条静态默认路由但部分未绑定 track healthcheck",
                        evidence=f"Untracked default route(s): {[r[1] for r in untracked_routes]}",
                        remediation="为所有出口静态默认路由绑定对应的 healthcheck 或改用智能选路（multi-linkif）统一管理。",
                    )
                )

    for line, rname, has_hc in cfg.pbr_rules:
        if not has_hc and not cfg.healthchecks:
            findings.append(
                Finding(
                    rule_id="PBR-001",
                    severity="P1",
                    category="Policy-Based Routing",
                    device=dev,
                    line=line,
                    summary=f"策略路由规则 '{rname}' 未检测到联动健康检查（healthcheck）",
                    evidence=f"policy-based-route rule name {rname}",
                    remediation="为 PBR 下一跳/出接口绑定 healthcheck，确保主链路故障时自动回退至备用链路或普通路由表。",
                )
            )

    # 3. HRP High Availability Integrity
    if cfg.hrp_enabled:
        if not cfg.hrp_interfaces:
            findings.append(
                Finding(
                    rule_id="HRP-001",
                    severity="P0",
                    category="HRP High Availability",
                    device=dev,
                    line=cfg.hrp_line,
                    summary="已启用 hrp enable 但缺失 hrp interface <intf> remote <peer-ip> 心跳口配置",
                    evidence="hrp enable (no hrp interface found)",
                    remediation="配置独立心跳口（推荐双物理口 Eth-Trunk 冗余）及对端心跳 IP，防止脑裂。",
                )
            )
        if not cfg.hrp_mirror_session:
            findings.append(
                Finding(
                    rule_id="HRP-002",
                    severity="P1",
                    category="HRP High Availability",
                    device=dev,
                    line=cfg.hrp_line,
                    summary="未启用 hrp mirror session enable（会话快速备份）",
                    evidence="hrp enable without hrp mirror session enable",
                    remediation="在负载分担或存在潜在来回路径不一致的组网中开启 hrp mirror session enable，防止切换或异步流量丢包。",
                )
            )
        if not cfg.hrp_tracks and not cfg.vrrp_vrids:
            findings.append(
                Finding(
                    rule_id="HRP-003",
                    severity="P0",
                    category="HRP High Availability",
                    device=dev,
                    line=cfg.hrp_line,
                    summary="HRP 双机未配置任何 hrp track（接口/VLAN/VRRP）上行下行故障联动",
                    evidence="hrp_tracks=0, vrrp_vrids=0",
                    remediation="按组网模式配置 VRRP（active/standby）或 hrp track interface/vlan，否则上下行业务口断纤不会触发主备倒换！",
                )
            )
        if cfg.vrrp_vrids:
            unmarked_vrrp = [v for v in cfg.vrrp_vrids if v[3] == "unspecified"]
            if unmarked_vrrp:
                findings.append(
                    Finding(
                        rule_id="HRP-004",
                        severity="P1",
                        category="HRP High Availability",
                        device=dev,
                        line=unmarked_vrrp[0][0],
                        summary="HRP 环境下部分 VRRP 组未显式指定 active/standby 角色参数",
                        evidence=", ".join(f"{v[1]} vrid {v[2]}" for v in unmarked_vrrp),
                        remediation="华为 USG HRP 联动 VRRP 需在 virtual-ip 后显式指定 active 或 standby，使 VRRP 状态受 VGMP 统一接管。",
                    )
                )

    # 4. Virtual Systems (vsys)
    if cfg.vsys_enabled or cfg.vsys_list:
        for vname, vinfo in cfg.vsys_list.items():
            if not vinfo.get("resource_class"):
                findings.append(
                    Finding(
                        rule_id="VSYS-001",
                        severity="P1",
                        category="Virtual System (vsys)",
                        device=dev,
                        line=vinfo["line"],
                        summary=f"虚拟系统 vsys '{vname}' 未显式绑定 resource-class 资源配额",
                        evidence=f"vsys name {vname}",
                        remediation="为每个生产 vsys 分配独立 resource-class（会话/新建/策略/带宽上限），防止单一租户流量打满整机资源。",
                    )
                )

    return findings


def compare_hrp_peers(primary: ParsedUsgConfig, peer: ParsedUsgConfig) -> list[Finding]:
    findings: list[Finding] = []
    pair_label = f"{primary.sysname} <-> {peer.sysname}"

    if primary.hrp_enabled != peer.hrp_enabled:
        findings.append(
            Finding(
                rule_id="HRP-PEER-001",
                severity="P0",
                category="HRP Peer Symmetry",
                device=pair_label,
                line=1,
                summary=f"主备两侧 hrp enable 状态不一致（{primary.sysname}={primary.hrp_enabled}, {peer.sysname}={peer.hrp_enabled}）",
                evidence=f"primary={primary.hrp_enabled}, peer={peer.hrp_enabled}",
                remediation="确认主备两侧均启用 hrp enable 并已完成心跳互通验证。",
            )
        )

    p_tracks = {t[1] for t in primary.hrp_tracks}
    s_tracks = {t[1] for t in peer.hrp_tracks}
    if p_tracks != s_tracks:
        only_p = sorted(p_tracks - s_tracks)
        only_s = sorted(s_tracks - p_tracks)
        findings.append(
            Finding(
                rule_id="HRP-PEER-002",
                severity="P0",
                category="HRP Peer Symmetry",
                device=pair_label,
                line=1,
                summary="主备两侧 hrp track 监控对象不对称，故障切换时 VGMP 优先级扣减将失衡",
                evidence=f"仅在 {primary.sysname}: {only_p or '无'}; 仅在 {peer.sysname}: {only_s or '无'}",
                remediation="确保主备两侧监控对等的上下行业务接口或 VLAN（如对称槽位/端口号）。",
            )
        )

    if primary.hrp_mirror_session != peer.hrp_mirror_session:
        findings.append(
            Finding(
                rule_id="HRP-PEER-003",
                severity="P1",
                category="HRP Peer Symmetry",
                device=pair_label,
                line=1,
                summary="主备两侧 hrp mirror session enable 配置不一致",
                evidence=f"{primary.sysname}={primary.hrp_mirror_session}, {peer.sysname}={peer.hrp_mirror_session}",
                remediation="在双机两端统一开启 hrp mirror session enable。",
            )
        )

    p_vrids = {(v[1], v[2]): v[3] for v in primary.vrrp_vrids}
    s_vrids = {(v[1], v[2]): v[3] for v in peer.vrrp_vrids}
    for key in sorted(set(p_vrids) | set(s_vrids)):
        pm = p_vrids.get(key)
        sm = s_vrids.get(key)
        if pm is None or sm is None:
            findings.append(
                Finding(
                    rule_id="HRP-PEER-004",
                    severity="P0",
                    category="HRP Peer Symmetry",
                    device=pair_label,
                    line=1,
                    summary=f"VRRP 组 {key[0]} vrid {key[1]} 仅存在于单侧设备（{primary.sysname}={pm}, {peer.sysname}={sm}）",
                    evidence=f"interface={key[0]}, vrid={key[1]}",
                    remediation="主备防火墙接口需成对配置相同 VRID，且主备角色互补（一侧 active、一侧 standby）。",
                )
            )
        elif pm == sm and pm in ("active", "standby"):
            findings.append(
                Finding(
                    rule_id="HRP-PEER-005",
                    severity="P0",
                    category="HRP Peer Symmetry",
                    device=pair_label,
                    line=1,
                    summary=f"VRRP 组 {key[0]} vrid {key[1]} 双侧均配置为 '{pm}'（双主/双备冲突）",
                    evidence=f"{primary.sysname}={pm}, {peer.sysname}={sm}",
                    remediation="主备模式应保证一侧 active、另一侧 standby；负载分担模式亦应分 VRID 错位配对。",
                )
            )

    if len(primary.security_rules) != len(peer.security_rules) or len(primary.nat_servers) != len(peer.nat_servers):
        findings.append(
            Finding(
                rule_id="HRP-PEER-006",
                severity="P1",
                category="HRP Peer Symmetry",
                device=pair_label,
                line=1,
                summary="主备两侧安全策略或 NAT Server 条目数量不一致，疑似 HRP 自动同步异常或存在手工漂移",
                evidence=(
                    f"security-policy: {len(primary.security_rules)} vs {len(peer.security_rules)}; "
                    f"nat-server: {len(primary.nat_servers)} vs {len(peer.nat_servers)}"
                ),
                remediation="在主墙执行 display hrp state 与 hrp sync config 检查同步状态，排除版本差异或配置锁定问题。",
            )
        )

    return findings


def render_markdown(
    primary: ParsedUsgConfig, peer: ParsedUsgConfig | None, findings: list[Finding]
) -> str:
    counts = {sev: sum(1 for f in findings if f.severity == sev) for sev in ("P0", "P1", "P2", "INFO")}
    verdict = "FAIL (BLOCKED - 存在 P0 转发/高可用阻断风险)" if counts["P0"] else (
        "WARN (存在 P1 优化项)" if counts["P1"] else "PASS (未发现阻断级缺陷)"
    )

    lines = [
        "# 华为 USG 防火墙 NAT / 智能选路 / PBR / HRP & vsys 工程校验报告",
        "",
        f"- **主墙设备**：`{primary.sysname}` (`{primary.filename}`)",
    ]
    if peer:
        lines.append(f"- **备墙设备**：`{peer.sysname}` (`{peer.filename}`)")
    lines.extend(
        [
            f"- **总体判定**：**{verdict}**",
            f"- **问题汇总**：P0={counts['P0']} | P1={counts['P1']} | P2={counts['P2']} | INFO={counts['INFO']}",
            "",
            "## 1. 配置对象概览",
            "",
            "| 维度 | 主墙 (`" + primary.sysname + "`) |" + (f" 备墙 (`{peer.sysname}`) |" if peer else ""),
            "| --- | --- |" + (" --- |" if peer else ""),
            f"| NAT Server 映射数 | {len(primary.nat_servers)} |" + (f" {len(peer.nat_servers)} |" if peer else ""),
            f"| 安全策略条数 | {len(primary.security_rules)} |" + (f" {len(peer.security_rules)} |" if peer else ""),
            f"| 源 NAT 策略条数 | {len(primary.nat_policy_rules)} |" + (f" {len(peer.nat_policy_rules)} |" if peer else ""),
            f"| 外网/ISP 活跃接口数 | {len(primary.isp_links)} |" + (f" {len(peer.isp_links)} |" if peer else ""),
            f"| Healthcheck 模板数 | {len(primary.healthchecks)} |" + (f" {len(peer.healthchecks)} |" if peer else ""),
            f"| PBR 规则条数 | {len(primary.pbr_rules)} |" + (f" {len(peer.pbr_rules)} |" if peer else ""),
            f"| HRP 双机热备 | {'启用' if primary.hrp_enabled else '未启用'} (mirror_session={primary.hrp_mirror_session}) |"
            + (f" {'启用' if peer.hrp_enabled else '未启用'} (mirror_session={peer.hrp_mirror_session}) |" if peer else ""),
            f"| 虚拟系统 (vsys) 数 | {len(primary.vsys_list)} |" + (f" {len(peer.vsys_list)} |" if peer else ""),
            "",
            "## 2. 转发顺序与高可用校验明细",
            "",
        ]
    )

    if not findings:
        lines.append("未检出 NAT/PBR/HRP/vsys 工程缺陷。建议结合华为 Info-Finder 复核目标软件版本命令差异。")
    else:
        sev_order = {"P0": 0, "P1": 1, "P2": 2, "INFO": 3}
        for f in sorted(findings, key=lambda x: (sev_order.get(x.severity, 9), x.rule_id)):
            lines.extend(
                [
                    f"### [{f.severity}] {f.rule_id} — {f.summary}",
                    f"- **分类**：{f.category} | **设备**：`{f.device}` | **行号**：L{f.line}",
                    f"- **配置证据**：`{f.evidence}`",
                    f"- **整改建议**：{f.remediation}",
                    "",
                ]
            )

    lines.extend(
        [
            "## 3. 华为官方 Info-Finder 在线复核清单（建议通过 `ego-browser` 核实）",
            "",
            "- [ ] `commands` (`https://info.support.huawei.com/info-finder/tool/zh/enterprise/commands`)：核对目标 USG 型号及软件版本（VRP `V600R007` vs 云杉 `V600R022`/`V600R023`）的 `nat server`、`reverse-route`、`healthcheck`、`multi-linkif`、`hrp track` 精确语法。",
            "- [ ] `speccenter/query` (`https://info.support.huawei.com/info-finder/vue/tool/zh/enterprise/speccenter/query`)：核对最大 NAT 并发会话、最大 `vsys` 数量与 PBR/安全策略上限。",
            "- [ ] `hardwarecenter` (`https://info.support.huawei.com/info-finder/vue/tool/zh/enterprise/hardwarecenter`)：核对双机 HRP 心跳口（含独立心跳/Bypass 槽位）与光模块匹配。",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic Huawei USG NAT / Server-Map / Multi-ISP PBR / HRP & vsys checker."
    )
    parser.add_argument("config", help="Path to primary/Active Huawei USG .cfg/.txt file.")
    parser.add_argument("--peer", help="Optional path to paired Standby/Peer Huawei USG .cfg/.txt file.")
    parser.add_argument("-o", "--output", help="Write Markdown report to this file path.")
    parser.add_argument("--json", dest="json_out", help="Write machine-readable JSON findings to this file path.")
    parser.add_argument(
        "--fail-on-p0",
        action="store_true",
        help="Exit with code 2 when any P0 blocking finding is detected.",
    )
    args = parser.parse_args()

    primary_path = pathlib.Path(args.config).expanduser().resolve()
    if not primary_path.is_file():
        print(f"Error: file not found: {primary_path}", file=sys.stderr)
        return 1

    primary_cfg = parse_usg_config(primary_path)
    findings = analyze_single(primary_cfg)

    peer_cfg: ParsedUsgConfig | None = None
    if args.peer:
        peer_path = pathlib.Path(args.peer).expanduser().resolve()
        if not peer_path.is_file():
            print(f"Error: peer file not found: {peer_path}", file=sys.stderr)
            return 1
        peer_cfg = parse_usg_config(peer_path)
        findings.extend(analyze_single(peer_cfg))
        findings.extend(compare_hrp_peers(primary_cfg, peer_cfg))

    md = render_markdown(primary_cfg, peer_cfg, findings)
    if args.output:
        out_p = pathlib.Path(args.output).expanduser().resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        with out_p.open("x", encoding="utf-8") as report_file:
            report_file.write(md)
        print(f"Wrote Markdown report: {out_p}")
    else:
        print(md)

    if args.json_out:
        jp = pathlib.Path(args.json_out).expanduser().resolve()
        jp.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "primary": primary_cfg.sysname,
            "peer": peer_cfg.sysname if peer_cfg else None,
            "summary": {
                sev: sum(1 for f in findings if f.severity == sev) for sev in ("P0", "P1", "P2", "INFO")
            },
            "findings": [asdict(f) for f in findings],
        }
        with jp.open("x", encoding="utf-8") as report_file:
            report_file.write(json.dumps(payload, ensure_ascii=False, indent=2))
        print(f"Wrote JSON report: {jp}")

    has_p0 = any(f.severity == "P0" for f in findings)
    return 2 if (args.fail_on_p0 and has_p0) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        exit_code = main()
    except FileExistsError:
        print("The requested output already exists. Choose a new file.", file=sys.stderr)
        exit_code = 1
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        print(f"Unable to process local input or output ({type(exc).__name__}). Check the input format and paths.", file=sys.stderr)
        exit_code = 1
    raise SystemExit(exit_code)
