#!/usr/bin/env python3
"""Offline deterministic security baseline, MLPS 2.0, USG firewall policy, and
engineering reliability auditor for Huawei VRP5 / VRP8 / YunShan / OLT configs.

Uses Python standard library only. Supports single .cfg/.txt files or directories,
outputs Markdown or JSON reports, and optionally emits a lockout-safe hardening
CLI patch draft.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
from local_inputs import ReadBudget, select_files, write_new
from dataclasses import asdict, dataclass, field
from typing import Any

SEVERITY_ORDER = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}

HIGH_RISK_SERVICES = {
    "telnet",
    "ftp",
    "ssh",
    "rdp",
    "smb",
    "ms-sql",
    "mysql",
    "oracle",
    "snmp",
    "icmp",
    "tcp_22",
    "tcp_23",
    "tcp_445",
    "tcp_3389",
    "tcp_1433",
    "tcp_3306",
    "tcp_6379",
}

@dataclass
class Finding:
    severity: str
    category: str
    rule_id: str
    title: str
    line: int
    evidence: str
    remediation: str


@dataclass
class UsgRule:
    name: str
    line: int
    source_zones: set[str] = field(default_factory=set)
    dest_zones: set[str] = field(default_factory=set)
    source_addrs: set[str] = field(default_factory=set)
    dest_addrs: set[str] = field(default_factory=set)
    services: set[str] = field(default_factory=set)
    action: str = ""
    disabled: bool = False
    has_logging: bool = False


def detect_role(text: str, forced_role: str) -> str:
    if forced_role != "auto":
        return forced_role
    low = text.lower()
    if "security-policy" in low or "firewall zone " in low or "\nhrp enable" in low:
        return "firewall"
    if "ont-lineprofile" in low or "sysman service" in low or "board add " in low:
        return "olt"
    if "\nwlan\n" in low or "ap-group name" in low or "vap-profile name" in low:
        return "ac"
    if "isis " in low or "bgp " in low and "port link-type" not in low:
        return "router"
    return "switch"


def parse_usg_firewall(lines: list[str], profile: str) -> tuple[list[Finding], dict[str, Any]]:
    findings: list[Finding] = []
    rules: list[UsgRule] = []
    defined_addr_sets: dict[str, int] = {}
    defined_svc_sets: dict[str, int] = {}
    referenced_addr_sets: set[str] = set()
    referenced_svc_sets: set[str] = set()

    in_sec_policy = False
    in_nat_policy = False
    cur_rule: UsgRule | None = None
    has_hrp_enable = False
    has_hrp_mirror = False
    has_hrp_interface = False

    def flush_rule() -> None:
        nonlocal cur_rule
        if cur_rule is not None:
            rules.append(cur_rule)
            cur_rule = None

    for idx, raw in enumerate(lines, start=1):
        s = raw.strip()
        low = s.lower()

        if re.match(r"^hrp\s+enable\b", low):
            has_hrp_enable = True
        if re.match(r"^hrp\s+mirror\s+session\s+enable\b", low):
            has_hrp_mirror = True
        if re.match(r"^hrp\s+interface\s+", low):
            has_hrp_interface = True

        m_aset = re.match(r"^ip\s+address-set\s+(\S+)\s+type\s+", raw, re.IGNORECASE)
        if m_aset:
            defined_addr_sets[m_aset.group(1)] = idx
        m_sset = re.match(r"^ip\s+service-set\s+(\S+)\s+type\s+", raw, re.IGNORECASE)
        if m_sset:
            defined_svc_sets[m_sset.group(1)] = idx

        if not raw.startswith((" ", "\t")):
            if low == "security-policy":
                flush_rule()
                in_sec_policy = True
                in_nat_policy = False
                continue
            if low == "nat-policy":
                flush_rule()
                in_sec_policy = False
                in_nat_policy = True
                continue
            if s and not s.startswith("#"):
                flush_rule()
                in_sec_policy = False
                in_nat_policy = False
            elif s == "#":
                flush_rule()
                in_sec_policy = False
                in_nat_policy = False

        if in_sec_policy:
            m_rule = re.match(r"^\s+rule\s+name\s+(.+)$", raw, re.IGNORECASE)
            if m_rule:
                flush_rule()
                cur_rule = UsgRule(name=m_rule.group(1).strip().strip('"'), line=idx)
                continue
            if cur_rule is not None:
                if low == "disable":
                    cur_rule.disabled = True
                elif low.startswith("source-zone "):
                    cur_rule.source_zones.add(s.split(None, 1)[1].lower())
                elif low.startswith("destination-zone "):
                    cur_rule.dest_zones.add(s.split(None, 1)[1].lower())
                elif low.startswith("source-address "):
                    rest = s.split(None, 1)[1]
                    cur_rule.source_addrs.add(rest.lower())
                    m_ref = re.match(r"^address-set\s+(\S+)", rest, re.IGNORECASE)
                    if m_ref:
                        referenced_addr_sets.add(m_ref.group(1))
                elif low.startswith("destination-address "):
                    rest = s.split(None, 1)[1]
                    cur_rule.dest_addrs.add(rest.lower())
                    m_ref = re.match(r"^address-set\s+(\S+)", rest, re.IGNORECASE)
                    if m_ref:
                        referenced_addr_sets.add(m_ref.group(1))
                elif low.startswith("service "):
                    rest = s.split(None, 1)[1]
                    cur_rule.services.add(rest.lower())
                    svc_token = rest.split()[0]
                    if svc_token in defined_svc_sets:
                        referenced_svc_sets.add(svc_token)
                elif low.startswith("action "):
                    cur_rule.action = low.split()[1]
                elif "session logging" in low or low == "policy logging":
                    cur_rule.has_logging = True
        elif in_nat_policy:
            m_ref = re.search(r"address-set\s+(\S+)", raw, re.IGNORECASE)
            if m_ref:
                referenced_addr_sets.add(m_ref.group(1))
            m_sref = re.match(r"^\s+service\s+(\S+)", raw, re.IGNORECASE)
            if m_sref:
                referenced_svc_sets.add(m_sref.group(1))

    flush_rule()

    # Also detect service-set references anywhere inside rule lines after full parse
    all_rule_services = {svc.split()[0] for r in rules for svc in r.services}
    for sname in defined_svc_sets:
        if sname.lower() in all_rule_services or sname in referenced_svc_sets:
            referenced_svc_sets.add(sname)

    # Evaluate USG policy rules
    enabled_rules = [r for r in rules if not r.disabled]

    def is_any_set(vals: set[str]) -> bool:
        return not vals or "any" in vals

    if len(enabled_rules) > 1024:
        raise ValueError("Policy set exceeds comparison limit")
    for i, r in enumerate(enabled_rules):
        src_any = is_any_set(r.source_addrs)
        dst_any = is_any_set(r.dest_addrs)
        svc_any = is_any_set(r.services)
        from_untrust = "untrust" in r.source_zones or not r.source_zones

        if r.action == "permit":
            # 1. Untrust broad permit
            if from_untrust and (src_any and dst_any and svc_any):
                findings.append(
                    Finding(
                        severity="P0",
                        category="USG-Policy",
                        rule_id="USG-001",
                        title="High-risk broad permit from untrust (any-to-any)",
                        line=r.line,
                        evidence="Matched configuration block at the indicated line.",
                        remediation="Restrict source/destination IP address-sets and explicit service ports; never leave untrust any-to-any permit in production.",
                    )
                )
            elif from_untrust and (dst_any or svc_any):
                findings.append(
                    Finding(
                        severity="P1",
                        category="USG-Policy",
                        rule_id="USG-002",
                        title="Overly permissive untrust inbound rule (wildcard destination or service)",
                        line=r.line,
                        evidence="Matched configuration block at the indicated line.",
                        remediation="Narrow destination to explicit DMZ/published hosts and restrict service ports to minimum required.",
                    )
                )
            elif from_untrust and any(any(hr in sv for hr in HIGH_RISK_SERVICES) for sv in r.services):
                findings.append(
                    Finding(
                        severity="P1",
                        category="USG-Policy",
                        rule_id="USG-003",
                        title="High-risk management/database port permitted from untrust",
                        line=r.line,
                        evidence="Matched configuration block at the indicated line.",
                        remediation="Remove direct untrust exposure for management/DB ports; require VPN/bastion jump-host with strict source IP whitelist.",
                    )
                )

            # 2. Missing session logging
            if not r.has_logging and profile in ("mlps2", "standard"):
                sev = "P1" if (profile == "mlps2" or from_untrust) else "P2"
                findings.append(
                    Finding(
                        severity=sev,
                        category="USG-Policy",
                        rule_id="USG-004",
                        title="Permit security-policy rule missing session logging",
                        line=r.line,
                        evidence="Matched configuration block at the indicated line.",
                        remediation="Enable `session logging` inside the rule (or policy logging per MLPS 2.0 audit retention requirements).",
                    )
                )

        # 3. Shadowed / redundant rule detection against earlier enabled rules
        for prev in enabled_rules[:i]:
            zones_cover = (
                (not prev.source_zones or (r.source_zones and r.source_zones.issubset(prev.source_zones)))
                and (not prev.dest_zones or (r.dest_zones and r.dest_zones.issubset(prev.dest_zones)))
            )
            src_cover = is_any_set(prev.source_addrs) or (r.source_addrs and r.source_addrs.issubset(prev.source_addrs))
            dst_cover = is_any_set(prev.dest_addrs) or (r.dest_addrs and r.dest_addrs.issubset(prev.dest_addrs))
            svc_cover = is_any_set(prev.services) or (r.services and r.services.issubset(prev.services))
            if zones_cover and src_cover and dst_cover and svc_cover:
                sev = "P1" if prev.action != r.action else "P2"
                kind = "Shadowed (action conflict)" if prev.action != r.action else "Redundant (same action)"
                findings.append(
                    Finding(
                        severity=sev,
                        category="USG-Policy",
                        rule_id="USG-005",
                        title=f"{kind} security-policy rule",
                        line=r.line,
                        evidence=f"Earlier policy L{prev.line} covers the rule at L{r.line}.",
                        remediation="Reorder more specific rule above broader rule, or remove redundant rule after confirming hit counts (`display security-policy hit-count`).",
                    )
                )
                break

    # 4. Orphaned objects
    for name, lnum in defined_addr_sets.items():
        if name not in referenced_addr_sets:
            findings.append(
                Finding(
                    severity="P3",
                    category="USG-Policy",
                    rule_id="USG-006",
                    title="Orphaned ip address-set (defined but unreferenced)",
                    line=lnum,
                    evidence="Matched configuration block at the indicated line.",
                    remediation="Verify whether used by IPS/SSL-VPN/bandwidth policy; if unused, remove to reduce rulebase bloat.",
                )
            )
    for name, lnum in defined_svc_sets.items():
        if name not in referenced_svc_sets:
            findings.append(
                Finding(
                    severity="P3",
                    category="USG-Policy",
                    rule_id="USG-007",
                    title="Orphaned ip service-set (defined but unreferenced)",
                    line=lnum,
                    evidence="Matched configuration block at the indicated line.",
                    remediation="Verify whether referenced outside security/nat-policy; clean up if obsolete.",
                )
            )

    # 5. HRP checks
    if has_hrp_enable:
        if not has_hrp_interface:
            findings.append(
                Finding(
                    severity="P0",
                    category="USG-HA",
                    rule_id="USG-008",
                    title="HRP enabled without explicit 'hrp interface' heartbeat link",
                    line=0,
                    evidence="hrp enable present, no 'hrp interface ...' line found",
                    remediation="Configure dedicated HRP heartbeat interface (`hrp interface <intf> remote <peer-ip>`).",
                )
            )
        if not has_hrp_mirror:
            findings.append(
                Finding(
                    severity="P2",
                    category="USG-HA",
                    rule_id="USG-009",
                    title="HRP enabled without 'hrp mirror session enable'",
                    line=0,
                    evidence="hrp enable present, no 'hrp mirror session enable' found",
                    remediation="Evaluate enabling `hrp mirror session enable` for asymmetric/fast-failover active-standby session continuity.",
                )
            )

    summary = {
        "total_rules": len(rules),
        "enabled_rules": len(enabled_rules),
        "disabled_rules": len(rules) - len(enabled_rules),
        "address_sets": len(defined_addr_sets),
        "service_sets": len(defined_svc_sets),
        "hrp_enabled": has_hrp_enable,
    }
    return findings, summary


def audit_single_config(filename: str, text: str, profile: str, forced_role: str) -> dict[str, Any]:
    if not re.fullmatch(r"device-\d{3}", filename):
        filename = "device-001"
    lines = text.splitlines()
    role = detect_role(text, forced_role)
    findings: list[Finding] = []

    has_stelnet = False
    has_ntp = False
    has_syslog = False
    has_stp_bpdu_prot = False
    has_global_dhcp = False
    has_dhcp_relay = False
    has_vty_block = False
    has_telnet_enabled = False
    has_http_enabled = False
    has_snmpv12 = False

    # Stateful block tracking
    cur_iface: str | None = None
    cur_iface_start = 0
    cur_iface_lines: list[tuple[int, str]] = []

    cur_vty: str | None = None
    cur_vty_start = 0
    cur_vty_lines: list[tuple[int, str]] = []

    def flush_iface() -> None:
        if not cur_iface:
            return
        body = [l.strip().lower() for _, l in cur_iface_lines]
        if cur_iface.lower().startswith("vlanif") and any(b == "shutdown" for b in body):
            findings.append(
                Finding(
                    severity="P0",
                    category="Engineering",
                    rule_id="ENG-001",
                    title="Vlanif gateway interface is administratively shutdown",
                    line=cur_iface_start,
                    evidence="Matched configuration block at the indicated line.",
                    remediation="Confirm admin state; if active gateway, replace with `undo shutdown` before cutover.",
                )
            )
        if any(b == "port link-type access" for b in body) and not any(
            b.startswith("port default vlan") for b in body
        ):
            findings.append(
                Finding(
                    severity="P0" if profile == "pre-cutover" else "P1",
                    category="Engineering",
                    rule_id="ENG-002",
                    title="Access port missing 'port default vlan'",
                    line=cur_iface_start,
                    evidence="Matched configuration block at the indicated line.",
                    remediation="Assign explicit business VLAN (`port default vlan <id>`) instead of leaving traffic in VLAN 1.",
                )
            )

    def flush_vty() -> None:
        if not cur_vty:
            return
        body = [l.strip().lower() for _, l in cur_vty_lines]
        if not any(b.startswith("authentication-mode aaa") for b in body):
            findings.append(
                Finding(
                    severity="P0",
                    category="Mgmt-Auth",
                    rule_id="SEC-004",
                    title="VTY user-interface does not enforce AAA authentication",
                    line=cur_vty_start,
                    evidence="Matched configuration block at the indicated line.",
                    remediation="Configure `authentication-mode aaa` under VTY and bind strong local/RADIUS/TACACS+ accounts.",
                )
            )
        if any(re.match(r"^protocol\s+inbound\s+(telnet|all)\b", b) for b in body):
            findings.append(
                Finding(
                    severity="P0",
                    category="Mgmt-Crypto",
                    rule_id="SEC-001",
                    title="VTY allows cleartext Telnet inbound",
                    line=cur_vty_start,
                    evidence="Matched configuration block at the indicated line.",
                    remediation="Verify SSHv2 login first, then set `protocol inbound ssh` under VTY.",
                )
            )
        if not any(b.startswith("acl ") for b in body):
            findings.append(
                Finding(
                    severity="P1" if profile == "mlps2" else "P2",
                    category="Mgmt-Access",
                    rule_id="SEC-005",
                    title="VTY user-interface missing inbound management ACL",
                    line=cur_vty_start,
                    evidence="Matched configuration block at the indicated line.",
                    remediation="Restrict remote management to jump-host/NMS subnets via `acl <num/name> inbound`.",
                )
            )
        has_idle = any(b.startswith("idle-timeout ") for b in body)
        idle_zero = any(re.match(r"^idle-timeout\s+0(\s+0)?$", b) for b in body)
        if idle_zero or (profile == "mlps2" and not has_idle):
            findings.append(
                Finding(
                    severity="P1" if idle_zero else "P2",
                    category="Mgmt-Access",
                    rule_id="SEC-006",
                    title="VTY idle-timeout disabled or not explicitly hardened",
                    line=cur_vty_start,
                    evidence="Matched configuration block at the indicated line.",
                    remediation="Configure `idle-timeout 10 0` (5–15 minutes per MLPS 2.0).",
                )
            )

    for idx, raw in enumerate(lines, start=1):
        s = raw.strip()
        low = s.lower()

        # Block transitions
        if s == "#" or (s and not raw.startswith((" ", "\t"))):
            if cur_iface is not None and not re.match(r"^interface\s+", low):
                flush_iface()
                cur_iface = None
                cur_iface_lines = []
            if cur_vty is not None and not re.match(r"^user-interface\s+vty\b", low):
                flush_vty()
                cur_vty = None
                cur_vty_lines = []

        m_if = re.match(r"^interface\s+(\S+)", s, re.IGNORECASE)
        if m_if and not raw.startswith((" ", "\t")):
            flush_iface()
            cur_iface = m_if.group(1)
            cur_iface_start = idx
            cur_iface_lines = []
        elif cur_iface is not None and raw.startswith((" ", "\t")):
            cur_iface_lines.append((idx, raw))

        m_vty = re.match(r"^user-interface\s+(vty\s+[\d\s]+)", s, re.IGNORECASE)
        if m_vty and not raw.startswith((" ", "\t")):
            flush_vty()
            has_vty_block = True
            cur_vty = m_vty.group(1).strip()
            cur_vty_start = idx
            cur_vty_lines = []
        elif cur_vty is not None and raw.startswith((" ", "\t")):
            cur_vty_lines.append((idx, raw))

        # Global presence flags
        if re.match(r"^stelnet\s+(ipv4\s+)?server\s+enable\b", low) or re.match(r"^sysman\s+service\s+ssh\s+enable\b", low):
            has_stelnet = True
        if re.match(r"^ntp-service\s+unicast-(server|peer)\b", low) or re.match(r"^ntp-service\s+refclock", low):
            has_ntp = True
        if re.match(r"^info-center\s+loghost\b", low):
            has_syslog = True
        if re.match(r"^stp\s+bpdu-protection\b", low):
            has_stp_bpdu_prot = True
        if re.match(r"^dhcp\s+enable\b", low):
            has_global_dhcp = True
        if re.match(r"^dhcp\s+select\s+relay\b", low):
            has_dhcp_relay = True

        # Line-level security & engineering rules
        if re.match(r"^(telnet\s+(ipv4\s+)?server\s+enable|sysman\s+service\s+telnet\s+enable)\b", low):
            has_telnet_enabled = True
            findings.append(
                Finding(
                    severity="P0",
                    category="Mgmt-Crypto",
                    rule_id="SEC-001",
                    title="Cleartext Telnet server enabled",
                    line=idx,
                    evidence="Matched configuration directive at the indicated line.",
                    remediation="Verify SSHv2 login first, then execute `undo telnet server enable` (OLT: `sysman service telnet disable`).",
                )
            )

        if re.match(r"^http\s+server\s+enable\b", low) or re.match(r"^ftp\s+server\s+enable\b", low):
            has_http_enabled = True
            findings.append(
                Finding(
                    severity="P1",
                    category="Mgmt-Crypto",
                    rule_id="SEC-002",
                    title="Unencrypted HTTP or FTP management service enabled",
                    line=idx,
                    evidence="Matched configuration directive at the indicated line.",
                    remediation="Disable cleartext HTTP/FTP (`undo http server enable` / `undo ftp server enable`) and use HTTPS/SFTP.",
                )
            )

        if re.match(r"^snmp-agent\s+community\s+(read|write)\b", low):
            has_snmpv12 = True
            findings.append(
                Finding(
                    severity="P1",
                    category="SNMP",
                    rule_id="SEC-007",
                    title="Plaintext SNMPv1/v2c community configured",
                    line=idx,
                    evidence="Matched configuration directive at the indicated line.",
                    remediation="Migrate to SNMPv3 (`authentication-mode sha2-256 privacy-mode aes256`) and remove SNMPv1/v2c communities.",
                )
            )

        if re.search(r"\b(authentication-mode\s+(md5|sha)\b|privacy-mode\s+(des56|3des)\b)", low):
            findings.append(
                Finding(
                    severity="P1",
                    category="SNMP",
                    rule_id="SEC-008",
                    title="Weak SNMPv3 cryptographic algorithm (MD5/SHA1/DES/3DES)",
                    line=idx,
                    evidence="Matched configuration directive at the indicated line.",
                    remediation="Upgrade SNMPv3 USM user to `authentication-mode sha2-256` (or `sha2-512`) and `privacy-mode aes256`.",
                )
            )

        if re.search(r"\bpassword\s+(simple|[57])\s+", low):
            findings.append(
                Finding(
                    severity="P0",
                    category="Mgmt-Auth",
                    rule_id="SEC-003",
                    title="Plaintext 'password simple' or invalid legacy Cisco type-5/7 hash",
                    line=idx,
                    evidence="Matched configuration directive at the indicated line.",
                    remediation="Replace with `password irreversible-cipher <strong-password>` and rotate credentials.",
                )
            )

        if re.match(r"^local-user\s+\S+\s+privilege\s+level\s+0\b", low):
            findings.append(
                Finding(
                    severity="P1",
                    category="Engineering",
                    rule_id="ENG-003",
                    title="Local admin user has privilege level 0 (visit-only; common eN Master default)",
                    line=idx,
                    evidence="Matched configuration directive at the indicated line.",
                    remediation="Confirm intended privilege; administrators typically require level `3` (VRP5) or `15` (VRP8/YunShan).",
                )
            )

        if re.match(r"^network\s+\d+\.\d+\.\d+\.\d+\s+0\.0\.0\.0\b", low) and "loopback" not in low:
            findings.append(
                Finding(
                    severity="P1",
                    category="Engineering",
                    rule_id="ENG-004",
                    title="Suspicious OSPF host wildcard 0.0.0.0 (verify against eN Master placeholder)",
                    line=idx,
                    evidence="Matched configuration directive at the indicated line.",
                    remediation="Verify whether a /32 host advertisement is intentional or an unedited eN Master placeholder needing real subnet wildcard.",
                )
            )

        if re.search(r"(\$\$INPUT|\*\*\*\*|@@@@|====|@@==|===>)", raw):
            findings.append(
                Finding(
                    severity="P0",
                    category="Cutover-Gate",
                    rule_id="CUT-001",
                    title="Unresolved eN Master / translator status marker or $$INPUT placeholder",
                    line=idx,
                    evidence="Matched configuration directive at the indicated line.",
                    remediation="Resolve every marker/placeholder and validate syntax before deployment.",
                )
            )

        if re.match(r"^port\s+trunk\s+allow-pass\s+vlan\s+[\d,\-]*,", low):
            findings.append(
                Finding(
                    severity="P0",
                    category="Engineering",
                    rule_id="ENG-005",
                    title="Invalid comma-separated VLAN list in 'port trunk allow-pass vlan'",
                    line=idx,
                    evidence="Matched configuration directive at the indicated line.",
                    remediation="Replace commas with spaces and use `to` for ranges in VRP CLI.",
                )
            )

        if re.match(r"^eth-trunk\s+\d+\s+mode\s+\S+", low):
            findings.append(
                Finding(
                    severity="P0",
                    category="Engineering",
                    rule_id="ENG-006",
                    title="Invalid 'eth-trunk <id> mode ...' syntax under physical member interface",
                    line=idx,
                    evidence="Matched configuration directive at the indicated line.",
                    remediation="Configure `mode lacp-static` under `interface Eth-Trunk<id>` and only `eth-trunk <id>` on member ports.",
                )
            )

        # OLT-specific hazards (observed in FTTO Planner live exports)
        if role == "olt":
            if re.match(r"^sysman\s+server\s+source\s+.*\bany-interface\b", low):
                findings.append(
                    Finding(
                        severity="P0",
                        category="OLT-Security",
                        rule_id="OLT-001",
                        title="OLT management service exposed on 'any-interface'",
                        line=idx,
                        evidence="Matched configuration directive at the indicated line.",
                        remediation="Bind `sysman server source` strictly to the dedicated out-of-band/management `meth0` or management `vlanif`.",
                    )
                )
            if re.match(r"^undo\s+security\s+anti-(ipattack|icmpattack)\b", low):
                findings.append(
                    Finding(
                        severity="P1",
                        category="OLT-Security",
                        rule_id="OLT-002",
                        title="OLT anti-ipattack / anti-icmpattack protection disabled",
                        line=idx,
                        evidence="Matched configuration directive at the indicated line.",
                        remediation="Re-enable `security anti-ipattack enable` and `security anti-icmpattack enable` before production rollout.",
                    )
                )
            if re.match(r"^undo\s+idle-timeout\b", low):
                findings.append(
                    Finding(
                        severity="P1",
                        category="OLT-Security",
                        rule_id="OLT-003",
                        title="OLT session idle-timeout disabled ('undo idle-timeout')",
                        line=idx,
                        evidence="Matched configuration directive at the indicated line.",
                        remediation="Restore `idle-timeout 10` on OLT management sessions.",
                    )
                )

    flush_iface()
    flush_vty()

    # Global cross-line checks
    if not has_stelnet:
        findings.append(
            Finding(
                severity="P1",
                category="Mgmt-Crypto",
                rule_id="SEC-009",
                title="SSH server ('stelnet server enable') not found",
                line=0,
                evidence="Global config missing 'stelnet server enable' / 'sysman service ssh enable'",
                remediation="Enable `stelnet server enable`, generate RSA/ECC local key pair, and configure `ssh user <admin> authentication-type password`.",
            )
        )
    if has_dhcp_relay and not has_global_dhcp:
        findings.append(
            Finding(
                severity="P0",
                category="Engineering",
                rule_id="ENG-007",
                title="DHCP relay configured without global 'dhcp enable'",
                line=0,
                evidence="'dhcp select relay' present without global 'dhcp enable'",
                remediation="Add `dhcp enable` in system-view so DHCP relay packets are processed.",
            )
        )
    if role == "switch" and not has_stp_bpdu_prot:
        findings.append(
            Finding(
                severity="P2",
                category="L2-Hardening",
                rule_id="ENG-008",
                title="Global 'stp bpdu-protection' not configured on switch",
                line=0,
                evidence="Missing 'stp bpdu-protection' in system-view",
                remediation="Enable `stp bpdu-protection` and configure `stp edged-port enable` on user-facing access ports.",
            )
        )
    if not has_ntp:
        findings.append(
            Finding(
                severity="P2",
                category="Logging-Time",
                rule_id="SEC-010",
                title="NTP time synchronization ('ntp-service unicast-server') missing",
                line=0,
                evidence="No NTP server configured",
                remediation="Configure internal NTP server(s) so logs and MLPS 2.0 audit timestamps align across devices.",
            )
        )
    if not has_syslog:
        findings.append(
            Finding(
                severity="P1" if profile == "mlps2" else "P2",
                category="Logging-Time",
                rule_id="SEC-011",
                title="Remote Syslog server ('info-center loghost') missing",
                line=0,
                evidence="No 'info-center loghost' configured",
                remediation="Configure centralized Syslog server (`info-center loghost <ip>`) to retain logs >= 180 days (MLPS 2.0).",
            )
        )
    if not has_vty_block and role in ("switch", "router", "firewall", "ac"):
        findings.append(
            Finding(
                severity="P2",
                category="Mgmt-Access",
                rule_id="SEC-012",
                title="No explicit 'user-interface vty' block found in config",
                line=0,
                evidence="Missing explicit VTY hardening block",
                remediation="Explicitly configure `user-interface vty 0 4` with `authentication-mode aaa`, `protocol inbound ssh`, ACL, and `idle-timeout 10 0`.",
            )
        )

    usg_summary: dict[str, Any] | None = None
    if role == "firewall":
        usg_findings, usg_summary = parse_usg_firewall(lines, profile)
        findings.extend(usg_findings)

    findings.sort(key=lambda f: (SEVERITY_ORDER.get(f.severity, 9), f.line, f.rule_id))

    counts = {sev: sum(1 for f in findings if f.severity == sev) for sev in ("P0", "P1", "P2", "P3")}
    return {
        "file": filename,
        "sysname": filename,
        "role": role,
        "profile": profile,
        "total_lines": len(lines),
        "counts": counts,
        "findings": [asdict(f) for f in findings],
        "usg_summary": usg_summary,
        "flags": {
            "has_telnet_enabled": has_telnet_enabled,
            "has_http_enabled": has_http_enabled,
            "has_snmpv12": has_snmpv12,
            "has_stelnet": has_stelnet,
            "has_ntp": has_ntp,
            "has_syslog": has_syslog,
            "has_stp_bpdu_prot": has_stp_bpdu_prot,
            "has_global_dhcp": has_global_dhcp,
            "has_dhcp_relay": has_dhcp_relay,
        },
    }


def generate_hardening_patch(device_reports: list[dict[str, Any]]) -> str:
    blocks: list[str] = [
        "# ======================================================================",
        "# Huawei Hardening Remediation Patch Draft (REVIEW BEFORE DEPLOYMENT)",
        "# LOCKOUT WARNING: Test SSHv2 login in a NEW terminal BEFORE disabling",
        "# Telnet or applying strict VTY ACLs. Replace all <PLACEHOLDERS>.",
        "# ======================================================================",
        "",
    ]
    for rep in device_reports:
        flags = rep["flags"]
        role = rep["role"]
        blocks.append(f"# --- Device: {rep['sysname']} ({rep['file']}, role={role}) ---")
        blocks.append("system-view")
        if role == "olt":
            blocks.append("# Step 1: Verify SSH access & bind management source strictly to OOB/mgmt interface")
            blocks.append("sysman service ssh enable")
            blocks.append("# sysman server source ssh meth0   ! [待人工核对] Replace with real OOB/mgmt VLANIF")
            blocks.append("idle-timeout 10")
            blocks.append("security anti-ipattack enable")
            blocks.append("security anti-icmpattack enable")
            blocks.append("# Step 2 (ONLY AFTER SSH LOGIN VERIFIED): Disable Telnet")
            blocks.append("# sysman service telnet disable")
        else:
            if not flags["has_stelnet"]:
                blocks.append("# Step 1: Enable SSHv2 and strong AAA admin account (TEST LOGIN FIRST)")
                blocks.append("stelnet server enable")
                blocks.append("ssh server-source -i <MGMT_INTERFACE>   # [待人工核对] VRP5/VRP8 syntax check")
            blocks.append("aaa")
            blocks.append(" local-user <ADMIN_USER> password irreversible-cipher <ROTATE_STRONG_PASSWORD>")
            blocks.append(" local-user <ADMIN_USER> privilege level <MINIMUM_REQUIRED_LEVEL>")
            blocks.append(" local-user <ADMIN_USER> service-type ssh terminal")
            blocks.append("quit")
            blocks.append("user-interface vty 0 4")
            blocks.append(" authentication-mode aaa")
            blocks.append(" protocol inbound ssh")
            blocks.append(" idle-timeout 10 0")
            blocks.append(" # acl 2000 inbound   # [待人工核对] Define management subnet ACL 2000 first")
            blocks.append("quit")
            if flags["has_dhcp_relay"] and not flags["has_global_dhcp"]:
                blocks.append("dhcp enable")
            if role == "switch" and not flags["has_stp_bpdu_prot"]:
                blocks.append("stp bpdu-protection")
            if not flags["has_ntp"]:
                blocks.append("ntp-service unicast-server <NTP_SERVER_IP>")
            if not flags["has_syslog"]:
                blocks.append("info-center enable")
                blocks.append("info-center loghost <SYSLOG_SERVER_IP>")
            if flags["has_snmpv12"]:
                blocks.append("# Migrate SNMPv1/v2c -> SNMPv3 (SHA2-256 + AES-256)")
                blocks.append("snmp-agent sys-info version v3")
                blocks.append("snmp-agent group v3 <SNMP_GROUP> privacy")
                blocks.append(
                    "snmp-agent usm-user v3 <SNMP_USER> group <SNMP_GROUP> authentication-mode sha2-256 privacy-mode aes256"
                )
                blocks.append("# undo snmp-agent community read <OLD_COMMUNITY>")
            if flags["has_telnet_enabled"]:
                blocks.append("# Step 2 (ONLY AFTER SSH LOGIN VERIFIED): Disable Telnet")
                blocks.append("# undo telnet server enable")
            if flags["has_http_enabled"]:
                blocks.append("# undo http server enable")
                blocks.append("# undo ftp server enable")
        blocks.append("# commit   # Required on VRP8 / YunShan (CE switches / NetEngine)")
        blocks.append("return")
        blocks.append("# save")
        blocks.append("")
    return "\n".join("# " + line if line and not line.startswith("#") else line for line in blocks)


def render_markdown(reports: list[dict[str, Any]], profile: str) -> str:
    tot = {s: sum(r["counts"][s] for r in reports) for s in ("P0", "P1", "P2", "P3")}
    verdict = "FAIL (BLOCKED)" if tot["P0"] > 0 else ("WARN" if tot["P1"] > 0 else "NO P0/P1 FLAGGED")
    out = [
        "# 华为网络配置安全基线与工程合规自动审计报告",
        "",
        f"- **审计档位**：`{profile}` | **审计设备数**：`{len(reports)}` | **总体结论**：**{verdict}**",
        f"- **风险汇总**：🔴 P0 阻断/紧急 `{tot['P0']}` | 🟠 P1 高危 `{tot['P1']}` | 🟡 P2 中危 `{tot['P2']}` | 🔵 P3 建议 `{tot['P3']}`",
        "",
        "## 1. 设备审计总览",
        "| 设备代号 | 来源编号 | 识别角色 | 行数 | P0 | P1 | P2 | P3 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in reports:
        c = r["counts"]
        out.append(
            f"| `{r['sysname']}` | `{r['file']}` | `{r['role']}` | {r['total_lines']} | {c['P0']} | {c['P1']} | {c['P2']} | {c['P3']} |"
        )
    out.append("")

    for r in reports:
        out.append(f"## 2. 设备明细：`{r['sysname']}` (`{r['file']}`)")
        if r["usg_summary"]:
            u = r["usg_summary"]
            out.append(
                f"- **USG 策略概览**：总规则 `{u['total_rules']}`（启用 `{u['enabled_rules']}` / 禁用 `{u['disabled_rules']}`）| "
                f"地址集 `{u['address_sets']}` | 服务集 `{u['service_sets']}` | HRP `{u['hrp_enabled']}`"
            )
        if not r["findings"]:
            out.append("- 未检出基线或工程违规项。\n")
            continue
        out.append("")
        out.append("| 级别 | 规则编号 | 分类 | 行号 | 问题描述 | 规则依据及位置 | 整改建议 |")
        out.append("| --- | --- | --- | --- | --- | --- | --- |")
        for f in r["findings"]:
            ln = f"L{f['line']}" if f["line"] else "全局"
            ev = f["evidence"].replace("|", "\\|")
            rem = f["remediation"].replace("|", "\\|")
            out.append(f"| **{f['severity']}** | `{f['rule_id']}` | {f['category']} | {ln} | {f['title']} | `{ev}` | {rem} |")
        out.append("")

    return "\n".join(out)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="Offline security baseline, MLPS 2.0, USG firewall policy, and engineering auditor for Huawei configs."
    )
    parser.add_argument("path", help="Path to a Huawei .cfg/.txt file or a directory of configs.")
    parser.add_argument(
        "--profile",
        choices=("standard", "mlps2", "pre-cutover"),
        default="standard",
        help="Audit strictness profile (default: standard).",
    )
    parser.add_argument(
        "--role",
        choices=("auto", "switch", "router", "firewall", "olt", "ac"),
        default="auto",
        help="Device role override (default: auto).",
    )
    parser.add_argument("--json", action="store_true", help="Output JSON instead of Markdown.")
    parser.add_argument("-o", "--output", help="Optional output file path for report.")
    parser.add_argument("--emit-patch", help="Optional output file path for lockout-safe hardening CLI patch draft.")
    args = parser.parse_args(argv[1:])

    target = pathlib.Path(args.path).expanduser()
    reports = []
    try:
        files = select_files(target, {".cfg", ".txt", ".conf", ".log"})
        if not files:
            raise ValueError("No configurations")
        budget = ReadBudget()
        for index, source in enumerate(files, start=1):
            with source.open("rb") as stream:
                text = "".join(budget.read_lines(stream))
            if not text.strip():
                raise ValueError("Empty configuration")
            reports.append(audit_single_config(f"device-{index:03d}", text, args.profile, args.role))
    except (OSError, ValueError):
        print("无法完整读取输入。请检查 UTF-8 配置格式、大小和符号链接。", file=sys.stderr)
        return 1

    payload = {
        "profile": args.profile,
        "device_count": len(reports),
        "devices": reports,
    }
    rendered = json.dumps(payload, ensure_ascii=False, indent=2) if args.json else render_markdown(reports, args.profile)

    created = []
    try:
        if args.output:
            write_new(args.output, rendered)
            created.append(pathlib.Path(args.output).expanduser())
        if args.emit_patch:
            write_new(args.emit_patch, generate_hardening_patch(reports))
        if not args.output:
            print(rendered)
    except OSError:
        for item in created:
            item.unlink()
        print("无法创建输出。请为每项结果提供现有目录中的新文件名。", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main(sys.argv))
