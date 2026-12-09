#!/usr/bin/env python3
"""Deterministic Huawei Campus NAC & Fail-Open Escape Config Auditor.

Zero-dependency Python 3.8+ script that parses Huawei Switch (S5700/S6700/S12700,
VRP5 & VRP8/YunShan V600) and WLAN AC (.cfg/.txt) configurations to audit:
  1. P0 Outage Prevention: Fail-Open / Server-Dead Escape VLAN & RADIUS probing
  2. P1 Redundancy & Pre-Auth Safety: Dual RADIUS, Free-Rule/Pre-Auth, MAC Bypass
  3. P1 Security Hygiene: RADIUS shared-key hygiene, source-ip/loopback stability,
     multi-authen vs multi-share/single-terminal, L2 anti-spoofing (DHCP Snooping/IPSG/DAI)
  4. Zero-Trust & Free Mobility Summary: ucl-group, security-group, service-scheme,
     CoA (radius-server authorization), user-sync/TSM, terminal fingerprinting
  5. Info-Finder verification queue (commands / speccenter / license / logs)

Secrets (RADIUS shared keys, Portal keys, local passwords) are ALWAYS redacted.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import pathlib
import re
import sys
from typing import Any

SUPPORTED_SUFFIXES = {".cfg", ".txt", ".conf", ".log"}

WEAK_KEYS = {
    "huawei",
    "huawei123",
    "huawei@123",
    "admin",
    "admin123",
    "admin@123",
    "radius",
    "radius123",
    "123456",
    "12345678",
    "password",
    "secret",
    "testing123",
    "cisco",
    "default",
}

SECRET_LINE_RE = re.compile(
    r"(shared-key\s+(?:simple|cipher)\s+)(\S+)"
    r"|(password\s+(?:simple|cipher|irreversible-cipher)\s+)(\S+)"
    r"|(key\s+(?:simple|cipher)\s+)(\S+)",
    re.IGNORECASE,
)


def redact_line(line: str) -> str:
    """Mask cleartext or cipher secrets before including any snippet in reports."""

    def _repl(match: re.Match[str]) -> str:
        for i in (1, 3, 5):
            if match.group(i):
                return f"{match.group(i)}<REDACTED>"
        return "<REDACTED>"

    return SECRET_LINE_RE.sub(_repl, line)


@dataclasses.dataclass
class Section:
    header: str
    start_line: int
    lines: list[tuple[int, str]]  # (1-based line_no, raw_line)


@dataclasses.dataclass
class Finding:
    rule_id: str
    severity: str  # P0, P1, P2, INFO
    category: str
    device: str
    file: str
    line: int
    title: str
    evidence: str
    impact: str
    remediation: str
    infofinder_cmd: str = ""


def parse_sections(text: str) -> tuple[list[tuple[int, str]], list[Section]]:
    raw_lines = text.splitlines()
    numbered = [(idx + 1, line.rstrip("\r\n")) for idx, line in enumerate(raw_lines)]
    sections: list[Section] = []
    cur_header: str | None = None
    cur_start = 0
    cur_lines: list[tuple[int, str]] = []

    def flush() -> None:
        nonlocal cur_header, cur_start, cur_lines
        if cur_header is not None:
            sections.append(Section(header=cur_header, start_line=cur_start, lines=cur_lines))
        cur_header = None
        cur_start = 0
        cur_lines = []

    for lineno, line in numbered:
        stripped = line.strip()
        if not stripped or stripped == "#" or stripped.startswith("!"):
            flush()
            continue
        if not line[0].isspace():
            flush()
            cur_header = stripped
            cur_start = lineno
            cur_lines = [(lineno, stripped)]
        else:
            if cur_header is not None:
                cur_lines.append((lineno, stripped))
            else:
                cur_header = stripped
                cur_start = lineno
                cur_lines = [(lineno, stripped)]
    flush()
    return numbered, sections


def detect_device_meta(numbered: list[tuple[int, str]], sections: list[Section], filepath: pathlib.Path) -> dict[str, Any]:
    sysname = filepath.stem
    os_family = "VRP5 (assumed)"
    role = "Campus Switch"
    version_hint = "Unknown"

    for _, line in numbered[:120]:
        m = re.match(r"^sysname\s+(\S+)", line.strip(), re.IGNORECASE)
        if m:
            sysname = m.group(1)
        if re.search(r"V600R\d+|V800R\d+|YunShan", line, re.IGNORECASE):
            os_family = "VRP8 / YunShan (V600)"
            vm = re.search(r"(V[68]00R\d+\S*)", line, re.IGNORECASE)
            if vm:
                version_hint = vm.group(1)
        elif re.search(r"V200R\d+|V100R\d+", line, re.IGNORECASE):
            os_family = "VRP5 (V200)"
            vm = re.search(r"(V[12]00R\d+\S*)", line, re.IGNORECASE)
            if vm:
                version_hint = vm.group(1)
        if re.search(r"\bAC6\d{3}\b|\bAirEngine\b", line, re.IGNORECASE):
            role = "WLAN AC"

    has_vap = any(
        s.header.lower() == "wlan" or any(l.lower().startswith("vap-profile ") for _, l in s.lines)
        for s in sections
    )
    if has_vap:
        role = "WLAN AC / Native-AC Switch"

    return {
        "sysname": sysname,
        "os_family": os_family,
        "role": role,
        "version_hint": version_hint,
        "file": str(filepath),
    }


def audit_single_file(filepath: pathlib.Path) -> dict[str, Any]:
    text = filepath.read_text(encoding="utf-8", errors="replace")
    numbered, sections = parse_sections(text)
    meta = detect_device_meta(numbered, sections, filepath)
    sysname = meta["sysname"]
    findings: list[Finding] = []

    # Parsed structures
    auth_profiles: dict[str, dict[str, Any]] = {}
    dot1x_profiles: dict[str, dict[str, Any]] = {}
    mac_profiles: dict[str, dict[str, Any]] = {}
    portal_profiles: dict[str, dict[str, Any]] = {}
    web_auth_servers: dict[str, dict[str, Any]] = {}
    radius_templates: dict[str, dict[str, Any]] = {}
    free_rule_templates: dict[str, dict[str, Any]] = {}
    domains: dict[str, dict[str, Any]] = {}
    service_schemes: dict[str, dict[str, Any]] = {}
    ucl_groups: list[dict[str, Any]] = []
    security_groups: list[dict[str, Any]] = []
    coa_servers: list[dict[str, Any]] = []
    bindings: dict[str, list[dict[str, Any]]] = {}  # profile_name -> list of {target, line, kind}
    legacy_nac_ports: list[tuple[int, str, str]] = []  # (line, intf, detail)

    # Global flags
    global_dhcp_snooping = False
    global_ipsg = False
    global_dai = False
    global_lldp = False
    free_mobility_refs: list[tuple[int, str]] = []
    user_sync_refs: list[tuple[int, str]] = []
    terminal_id_refs: list[tuple[int, str]] = []
    global_radius_dead_detect = False
    global_portal_escape = False

    # Pass 1: Global single-line directives
    for lineno, raw in numbered:
        s = raw.strip()
        sl = s.lower()
        if re.match(r"^dhcp snooping enable\b", sl):
            global_dhcp_snooping = True
        elif re.match(r"^ip source check user-bind enable\b", sl):
            global_ipsg = True
        elif re.match(r"^arp anti-attack check user-bind enable\b", sl):
            global_dai = True
        elif re.match(r"^lldp enable\b", sl):
            global_lldp = True
        elif not raw[0:1].isspace() and re.match(r"^ucl-group\s+name\s+(\S+)", s, re.IGNORECASE):
            m = re.match(r"^ucl-group\s+name\s+(\S+)(?:\s+(\d+))?", s, re.IGNORECASE)
            if m:
                ucl_groups.append({"name": m.group(1), "id": m.group(2) or "-", "line": lineno})
        elif not raw[0:1].isspace() and re.match(r"^security-group\s+(?:name\s+)?(\S+)", s, re.IGNORECASE):
            m = re.match(r"^security-group\s+(?:name\s+)?(\S+)", s, re.IGNORECASE)
            if m:
                security_groups.append({"name": m.group(1), "line": lineno})
        elif re.match(r"^radius-server authorization\s+", sl):
            is_simple = bool(re.search(r"shared-key\s+simple\s+", sl))
            coa_servers.append({"line": lineno, "raw": redact_line(s), "simple_key": is_simple})
            if is_simple:
                findings.append(
                    Finding(
                        rule_id="NAC-P1-05",
                        severity="P1",
                        category="Security Hygiene",
                        device=sysname,
                        file=str(filepath),
                        line=lineno,
                        title="RADIUS CoA/DM authorization uses cleartext `shared-key simple`",
                        evidence=redact_line(s),
                        impact="Cleartext RADIUS CoA shared key in config allows attackers with config read access to spoof disconnect/re-auth packets.",
                        remediation="Replace `shared-key simple` with `shared-key cipher <STRONG_KEY>` and rotate the key on both Switch/AC and iMaster NCE-Campus.",
                        infofinder_cmd="radius-server authorization",
                    )
                )
        elif re.search(r"\b(free-mobility|ucl-rule|policy-enforcement)\b", sl):
            free_mobility_refs.append((lineno, redact_line(s)))
        elif re.search(r"\b(user-sync|user-manage|agile-controller|tsm\b|user-table\s+sync)\b", sl):
            user_sync_refs.append((lineno, redact_line(s)))
        elif re.search(r"\b(device-profile|terminal-identify|dhcp-option|user-agent|mdns-snooping)\b", sl):
            terminal_id_refs.append((lineno, redact_line(s)))
        elif re.match(r"^radius-server\s+(dead-interval|dead-count|detect-server)", sl):
            global_radius_dead_detect = True
        elif re.search(r"portal-server-down-action|web-auth-server\s+server-detect", sl):
            global_portal_escape = True

    # Pass 2: Section-level parsing
    for sec in sections:
        hdr = sec.header
        hl = hdr.lower()

        # authentication-profile name <name>
        m_ap = re.match(r"^authentication-profile\s+name\s+(\S+)", hdr, re.IGNORECASE)
        if m_ap:
            pname = m_ap.group(1)
            info: dict[str, Any] = {
                "name": pname,
                "line": sec.start_line,
                "dot1x_profile": None,
                "mac_profile": None,
                "portal_profile": None,
                "access_domain": None,
                "free_rule_template": None,
                "auth_mode": None,
                "max_user": None,
                "mac_bypass": False,
                "server_dead_escape": False,
                "server_dead_line": None,
                "server_dead_detail": "",
                "server_alive_reauthen": False,
                "pre_authen_action": False,
                "portal_dead_escape": False,
            }
            for ln, line in sec.lines[1:]:
                ll = line.lower()
                if m := re.match(r"^dot1x-access-profile\s+(\S+)", line, re.IGNORECASE):
                    info["dot1x_profile"] = m.group(1)
                elif m := re.match(r"^mac-access-profile\s+(\S+)", line, re.IGNORECASE):
                    info["mac_profile"] = m.group(1)
                elif m := re.match(r"^portal-access-profile\s+(\S+)", line, re.IGNORECASE):
                    info["portal_profile"] = m.group(1)
                elif m := re.match(r"^access-domain\s+(\S+)", line, re.IGNORECASE):
                    info["access_domain"] = m.group(1)
                elif m := re.match(r"^free-rule-template\s+(\S+)", line, re.IGNORECASE):
                    info["free_rule_template"] = m.group(1)
                elif m := re.match(r"^authentication\s+mode\s+(\S+)", line, re.IGNORECASE):
                    info["auth_mode"] = m.group(1).lower()
                elif m := re.search(r"\bmax-user\s+(\d+)", ll):
                    info["max_user"] = int(m.group(1))
                elif re.search(r"\b(dot1x-mac-bypass|dot1x\s+mac-bypass|mac-bypass)\b", ll):
                    info["mac_bypass"] = True
                elif re.search(
                    r"authentication\s+event\s+server\s+dead\s+action\s+(authorize|re-authen)"
                    r"|escape\s+vlan\s+\d+",
                    ll,
                ):
                    info["server_dead_escape"] = True
                    info["server_dead_line"] = ln
                    info["server_dead_detail"] = line
                elif re.search(r"authentication\s+event\s+server\s+alive\s+action\s+re-authen", ll):
                    info["server_alive_reauthen"] = True
                elif re.search(r"authentication\s+event\s+pre-authen\s+action\s+authorize", ll):
                    info["pre_authen_action"] = True
                elif re.search(r"portal-server\s+dead\s+action\s+authorize|portal-server-down-action", ll):
                    info["portal_dead_escape"] = True
            auth_profiles[pname] = info
            continue

        # dot1x-access-profile name <name>
        if m := re.match(r"^dot1x-access-profile\s+name\s+(\S+)", hdr, re.IGNORECASE):
            dinfo = {"name": m.group(1), "line": sec.start_line, "method": None, "mac_bypass": False, "auth_mode": None, "max_user": None}
            for _, line in sec.lines[1:]:
                ll = line.lower()
                if mm := re.match(r"^dot1x\s+authentication-method\s+(\S+)", ll):
                    dinfo["method"] = mm.group(1)
                if re.search(r"\bmac-bypass\b", ll):
                    dinfo["mac_bypass"] = True
                if mm := re.match(r"^authentication\s+mode\s+(\S+)", ll):
                    dinfo["auth_mode"] = mm.group(1)
                if mm := re.search(r"\bmax-user\s+(\d+)", ll):
                    dinfo["max_user"] = int(mm.group(1))
            dot1x_profiles[dinfo["name"]] = dinfo
            continue

        # mac-access-profile name <name>
        if m := re.match(r"^mac-access-profile\s+name\s+(\S+)", hdr, re.IGNORECASE):
            minfo = {"name": m.group(1), "line": sec.start_line, "max_user": None}
            for _, line in sec.lines[1:]:
                if mm := re.search(r"\bmax-user\s+(\d+)", line.lower()):
                    minfo["max_user"] = int(mm.group(1))
            mac_profiles[minfo["name"]] = minfo
            continue

        # portal-access-profile name <name>
        if m := re.match(r"^portal-access-profile\s+name\s+(\S+)", hdr, re.IGNORECASE):
            pinfo = {"name": m.group(1), "line": sec.start_line, "web_auth_server": None, "server_detect": False, "down_escape": False}
            for _, line in sec.lines[1:]:
                ll = line.lower()
                if mm := re.match(r"^web-auth-server\s+(\S+)", line, re.IGNORECASE):
                    pinfo["web_auth_server"] = mm.group(1)
                if re.search(r"server-detect|portal-server\s+detect", ll):
                    pinfo["server_detect"] = True
                if re.search(r"server-down-action\s+permit|portal-server\s+dead\s+action\s+authorize", ll):
                    pinfo["down_escape"] = True
            portal_profiles[pinfo["name"]] = pinfo
            continue

        # web-auth-server <name>
        if m := re.match(r"^web-auth-server\s+(\S+)", hdr, re.IGNORECASE):
            winfo = {"name": m.group(1), "line": sec.start_line, "server_ip": None, "server_detect": False, "simple_key": False}
            for ln, line in sec.lines[1:]:
                ll = line.lower()
                if mm := re.match(r"^server-ip\s+(\S+)", ll):
                    winfo["server_ip"] = mm.group(1)
                if re.search(r"server-detect", ll):
                    winfo["server_detect"] = True
                if re.search(r"shared-key\s+simple\s+", ll):
                    winfo["simple_key"] = True
                    findings.append(
                        Finding(
                            rule_id="NAC-P1-05",
                            severity="P1",
                            category="Security Hygiene",
                            device=sysname,
                            file=str(filepath),
                            line=ln,
                            title=f"Portal server `{winfo['name']}` uses cleartext `shared-key simple`",
                            evidence=redact_line(line),
                            impact="Cleartext Portal shared key enables rogue Portal spoofing if config is exposed.",
                            remediation="Configure `shared-key cipher <STRONG_KEY>` and rotate the key on both AC/Switch and Portal server.",
                            infofinder_cmd="web-auth-server",
                        )
                    )
            web_auth_servers[winfo["name"]] = winfo
            continue

        # radius-server template <name>
        if m := re.match(r"^radius-server\s+template\s+(\S+)", hdr, re.IGNORECASE):
            tname = m.group(1)
            tinfo: dict[str, Any] = {
                "name": tname,
                "line": sec.start_line,
                "auth_servers": [],
                "acct_servers": [],
                "has_source_ip": False,
                "has_detect_server": False,
                "has_dead_interval": False,
                "has_dead_count": False,
                "has_retransmit": False,
                "simple_keys": [],
                "weak_keys": [],
                "cipher_key": False,
            }
            for ln, line in sec.lines[1:]:
                ll = line.lower()
                if mm := re.match(r"^radius-server\s+authentication\s+(\S+)", line, re.IGNORECASE):
                    ip = mm.group(1)
                    if ip not in tinfo["auth_servers"]:
                        tinfo["auth_servers"].append(ip)
                    if re.search(r"\bsource\s+(?:ip-address|interface)\b", ll):
                        tinfo["has_source_ip"] = True
                elif mm := re.match(r"^radius-server\s+accounting\s+(\S+)", line, re.IGNORECASE):
                    ip = mm.group(1)
                    if ip not in tinfo["acct_servers"]:
                        tinfo["acct_servers"].append(ip)
                    if re.search(r"\bsource\s+(?:ip-address|interface)\b", ll):
                        tinfo["has_source_ip"] = True
                elif re.match(r"^radius-server\s+source-(?:ip-address|interface)\s+\S+", ll):
                    tinfo["has_source_ip"] = True
                elif re.match(r"^radius-server\s+detect-(?:server|interval|condition)\b", ll):
                    tinfo["has_detect_server"] = True
                elif re.match(r"^radius-server\s+dead-interval\b", ll):
                    tinfo["has_dead_interval"] = True
                elif re.match(r"^radius-server\s+dead-count\b", ll):
                    tinfo["has_dead_count"] = True
                elif re.match(r"^radius-server\s+retransmit\b", ll):
                    tinfo["has_retransmit"] = True
                elif mm := re.match(r"^radius-server\s+shared-key\s+simple\s+(\S+)", line, re.IGNORECASE):
                    key_val = mm.group(1)
                    tinfo["simple_keys"].append((ln, redact_line(line)))
                    if len(key_val) < 8 or key_val.lower() in WEAK_KEYS:
                        tinfo["weak_keys"].append((ln, redact_line(line)))
                elif re.match(r"^radius-server\s+shared-key\s+cipher\s+\S+", ll):
                    tinfo["cipher_key"] = True
            radius_templates[tname] = tinfo
            continue

        # free-rule-template name <name>
        if m := re.match(r"^free-rule-template\s+name\s+(\S+)", hdr, re.IGNORECASE):
            fname = m.group(1)
            rules = [(ln, line) for ln, line in sec.lines[1:] if re.match(r"^free-rule\s+\d+", line, re.IGNORECASE)]
            free_rule_templates[fname] = {"name": fname, "line": sec.start_line, "rules": rules}
            continue

        # aaa section (domains & service-schemes)
        if hl == "aaa":
            cur_domain: str | None = None
            cur_scheme: str | None = None
            for ln, line in sec.lines[1:]:
                ll = line.lower()
                if mm := re.match(r"^domain\s+(\S+)", line, re.IGNORECASE):
                    cur_domain = mm.group(1)
                    cur_scheme = None
                    domains[cur_domain] = {"name": cur_domain, "line": ln, "radius_server": None, "auth_scheme": None, "service_scheme": None}
                elif mm := re.match(r"^service-scheme\s+(\S+)", line, re.IGNORECASE):
                    cur_scheme = mm.group(1)
                    cur_domain = None
                    service_schemes[cur_scheme] = {"name": cur_scheme, "line": ln, "ucl_group": None, "vlan": None, "acl": None}
                elif re.match(r"^(authentication-scheme|accounting-scheme|authorization-scheme|recording-scheme|local-user)\b", ll):
                    cur_domain = None
                    cur_scheme = None
                elif cur_domain:
                    if mm := re.match(r"^radius-server\s+(\S+)", line, re.IGNORECASE):
                        domains[cur_domain]["radius_server"] = mm.group(1)
                    elif mm := re.match(r"^authentication-scheme\s+(\S+)", line, re.IGNORECASE):
                        domains[cur_domain]["auth_scheme"] = mm.group(1)
                    elif mm := re.match(r"^service-scheme\s+(\S+)", line, re.IGNORECASE):
                        domains[cur_domain]["service_scheme"] = mm.group(1)
                elif cur_scheme:
                    if mm := re.match(r"^ucl-group\s+(?:name\s+)?(\S+)", line, re.IGNORECASE):
                        service_schemes[cur_scheme]["ucl_group"] = mm.group(1)
                    elif mm := re.match(r"^(?:user-)?vlan\s+(\S+)", line, re.IGNORECASE):
                        service_schemes[cur_scheme]["vlan"] = mm.group(1)
                    elif mm := re.match(r"^acl\s+(\S+)", line, re.IGNORECASE):
                        service_schemes[cur_scheme]["acl"] = mm.group(1)
            continue

        # interface / port-group bindings
        if re.match(r"^(interface|port-group)\s+", hl):
            has_ipsg = False
            has_dai = False
            has_dhcp_snoop = False
            intf_max_user = None
            for ln, line in sec.lines[1:]:
                ll = line.lower()
                if mm := re.match(r"^authentication-profile\s+(\S+)", line, re.IGNORECASE):
                    pname = mm.group(1)
                    bindings.setdefault(pname, []).append({"target": hdr, "line": ln, "kind": "port"})
                elif re.match(r"^(dot1x\s+enable|mac-authen\b)", ll):
                    legacy_nac_ports.append((ln, hdr, line))
                elif re.search(r"ip source check user-bind enable", ll):
                    has_ipsg = True
                elif re.search(r"arp anti-attack check user-bind enable", ll):
                    has_dai = True
                elif re.search(r"dhcp snooping enable", ll):
                    has_dhcp_snoop = True
                elif mm := re.search(r"authentication\s+max-user\s+(\d+)", ll):
                    intf_max_user = int(mm.group(1))
            if has_ipsg:
                global_ipsg = True
            if has_dai:
                global_dai = True
            if has_dhcp_snoop:
                global_dhcp_snooping = True
            if intf_max_user is not None:
                for pname, blist in bindings.items():
                    for b in blist:
                        if b["target"] == hdr:
                            b["max_user"] = intf_max_user
            continue

        # wlan section -> vap-profile bindings
        if hl == "wlan":
            cur_vap: str | None = None
            for ln, line in sec.lines[1:]:
                if mm := re.match(r"^vap-profile\s+name\s+(\S+)", line, re.IGNORECASE):
                    cur_vap = f"vap-profile {mm.group(1)}"
                elif re.match(r"^(ssid-profile|security-profile|ap-group|regulatory-domain-profile|rrm-profile)\s+name\s+", line, re.IGNORECASE):
                    cur_vap = None
                elif cur_vap:
                    if mm := re.match(r"^authentication-profile\s+(\S+)", line, re.IGNORECASE):
                        bindings.setdefault(mm.group(1), []).append({"target": cur_vap, "line": ln, "kind": "vap"})
            continue

        # Standalone vap-profile section (some VRP/V600 exports)
        if m := re.match(r"^vap-profile\s+name\s+(\S+)", hdr, re.IGNORECASE):
            vap_label = f"vap-profile {m.group(1)}"
            for ln, line in sec.lines[1:]:
                if mm := re.match(r"^authentication-profile\s+(\S+)", line, re.IGNORECASE):
                    bindings.setdefault(mm.group(1), []).append({"target": vap_label, "line": ln, "kind": "vap"})

    # Determine active authentication profiles & referenced RADIUS templates
    active_radius_templates: set[str] = set()
    for pname, ap in auth_profiles.items():
        dom_name = ap.get("access_domain")
        if dom_name and dom_name in domains and domains[dom_name].get("radius_server"):
            active_radius_templates.add(domains[dom_name]["radius_server"])
    if not active_radius_templates:
        # Fallback: include all radius templates referenced by any domain, or all defined templates
        for dom in domains.values():
            if dom.get("radius_server"):
                active_radius_templates.add(dom["radius_server"])
    if not active_radius_templates:
        active_radius_templates = set(radius_templates.keys())

    nac_present = bool(auth_profiles or legacy_nac_ports or radius_templates)

    # Pass 3: Deterministic Rule Evaluation
    # 1. P0/P1 checks per authentication-profile
    for pname, ap in auth_profiles.items():
        has_access_method = bool(ap["dot1x_profile"] or ap["mac_profile"] or ap["portal_profile"])
        if not has_access_method:
            continue
        bound_targets = bindings.get(pname, [])
        bound_note = (
            f"bound to {len(bound_targets)} target(s), e.g. `{bound_targets[0]['target']}`"
            if bound_targets
            else "defined (not yet bound to an interface/VAP in this snippet)"
        )

        # NAC-P0-01: Missing server-dead fail-open escape
        if not ap["server_dead_escape"]:
            sev = "P0" if bound_targets else "P1"
            findings.append(
                Finding(
                    rule_id="NAC-P0-01",
                    severity=sev,
                    category="P0 Outage Prevention (Fail-Open / Escape)",
                    device=sysname,
                    file=str(filepath),
                    line=ap["line"],
                    title=f"`authentication-profile {pname}` lacks server-dead fail-open escape action",
                    evidence=f"authentication-profile name {pname} ({bound_note}) has no `authentication event server dead action authorize` / escape VLAN.",
                    impact="If iMaster NCE-Campus / RADIUS becomes unreachable (network partition, controller upgrade, DB crash), all authenticating campus endpoints will be denied access, causing a campus-wide outage!",
                    remediation=(
                        f"Configure escape authorization inside `authentication-profile name {pname}`:\n"
                        "  `authentication event server dead action authorize vlan <ESCAPE_VLAN_ID>` (or `ucl-group <ESCAPE_GROUP>`)\n"
                        "  `authentication event server alive action re-authen`"
                    ),
                    infofinder_cmd="authentication event server dead action",
                )
            )
        else:
            # NAC-P1-01: Has server-dead escape, but missing server-alive re-authen
            if not ap["server_alive_reauthen"]:
                findings.append(
                    Finding(
                        rule_id="NAC-P1-01",
                        severity="P1",
                        category="Fail-Open Recovery",
                        device=sysname,
                        file=str(filepath),
                        line=ap["server_dead_line"] or ap["line"],
                        title=f"`authentication-profile {pname}` missing `server alive action re-authen`",
                        evidence=f"Has `{ap['server_dead_detail']}`, but no `authentication event server alive action re-authen`.",
                        impact="When RADIUS/NCE-Campus recovers from an outage, escaped endpoints remain stuck in the Escape VLAN indefinitely without restoring normal business permissions or Free Mobility security groups.",
                        remediation="Add `authentication event server alive action re-authen` under the `authentication-profile` so switches automatically re-authenticate escaped users upon RADIUS recovery.",
                        infofinder_cmd="authentication event server alive action",
                    )
                )

        # NAC-P0-03: Portal escape check
        if ap["portal_profile"]:
            pprof = portal_profiles.get(ap["portal_profile"], {})
            wsrv_name = pprof.get("web_auth_server")
            wsrv = web_auth_servers.get(wsrv_name, {}) if wsrv_name else {}
            has_portal_detect = bool(pprof.get("server_detect") or wsrv.get("server_detect") or global_portal_escape)
            has_portal_escape = bool(ap["portal_dead_escape"] or pprof.get("down_escape") or ap["server_dead_escape"] or global_portal_escape)
            if not (has_portal_detect and has_portal_escape):
                findings.append(
                    Finding(
                        rule_id="NAC-P0-03",
                        severity="P0" if bound_targets else "P1",
                        category="P0 Outage Prevention (Portal Escape)",
                        device=sysname,
                        file=str(filepath),
                        line=ap["line"],
                        title=f"Portal profile `{ap['portal_profile']}` (in `{pname}`) lacks Portal server-detect or down-escape",
                        evidence=f"portal-access-profile `{ap['portal_profile']}`: server_detect={has_portal_detect}, portal_down_escape={has_portal_escape}.",
                        impact="If the Portal server fails while RADIUS is up (or vice versa), browser redirect hangs and users cannot access the network.",
                        remediation="Enable Portal server detection (`server-detect`) and down-action escape (`authentication event portal-server dead action authorize ...` or `portal-server-down-action`; verify exact model/version syntax in Info-Finder `commands`).",
                        infofinder_cmd="portal-access-profile",
                    )
                )

        # NAC-P1-03: Missing Pre-Auth / Free-Rule
        fr_name = ap["free_rule_template"]
        if not fr_name and not ap["pre_authen_action"]:
            findings.append(
                Finding(
                    rule_id="NAC-P1-03",
                    severity="P1",
                    category="Pre-Auth & Reachability Safety",
                    device=sysname,
                    file=str(filepath),
                    line=ap["line"],
                    title=f"`authentication-profile {pname}` lacks `free-rule-template` and `pre-authen` action",
                    evidence=f"No `free-rule-template` or `authentication event pre-authen action authorize` configured in `{pname}`.",
                    impact="Endpoints cannot reach DNS, DHCP, AD Domain Controllers (GPO/Kerberos), CA/CRL, Portal servers, or EDR remediation hosts before authentication completes, breaking 802.1X Machine Auth and Portal redirect.",
                    remediation="Create a least-privilege `free-rule-template` permitting DNS/DHCP/AD/Portal/CA/EDR servers and bind it to `authentication-profile` (or configure a restricted `pre-authen` VLAN/service-scheme).",
                    infofinder_cmd="free-rule-template",
                )
            )
        elif fr_name and fr_name in free_rule_templates and len(free_rule_templates[fr_name]["rules"]) == 0:
            findings.append(
                Finding(
                    rule_id="NAC-P2-04",
                    severity="P2",
                    category="Pre-Auth & Reachability Safety",
                    device=sysname,
                    file=str(filepath),
                    line=free_rule_templates[fr_name]["line"],
                    title=f"`free-rule-template {fr_name}` referenced by `{pname}` has zero `free-rule` entries",
                    evidence=f"free-rule-template name {fr_name} contains 0 `free-rule` statements.",
                    impact="Empty free-rule template provides no pre-authentication reachability to DNS/DHCP/AD/Portal.",
                    remediation="Populate least-privilege `free-rule` entries (DNS UDP 53, DHCP UDP 67/68, Portal/NCE IP, AD/CA/CRL) and avoid broad `any` bypass.",
                    infofinder_cmd="free-rule-template",
                )
            )

        # NAC-P1-04: 802.1X without MAC bypass
        dprof = dot1x_profiles.get(ap["dot1x_profile"], {}) if ap["dot1x_profile"] else {}
        has_mac_bypass = bool(ap["mac_profile"] or ap["mac_bypass"] or dprof.get("mac_bypass"))
        if ap["dot1x_profile"] and not has_mac_bypass:
            findings.append(
                Finding(
                    rule_id="NAC-P1-04",
                    severity="P1",
                    category="Dumb Terminal Compatibility (MAB)",
                    device=sysname,
                    file=str(filepath),
                    line=ap["line"],
                    title=f"`authentication-profile {pname}` enables 802.1X without MAC Bypass (`mac-access-profile` / `dot1x-mac-bypass`)",
                    evidence=f"`dot1x-access-profile {ap['dot1x_profile']}` configured without `mac-access-profile` or `mac-bypass`.",
                    impact="Dumb terminals without 802.1X supplicants (printers, IP phones, CCTV cameras, badge readers, IoT) plugged into these ports will be blocked unless dedicated MAB-only ports are strictly maintained.",
                    remediation="Bind `mac-access-profile` alongside `dot1x-access-profile` (or enable `authentication dot1x-mac-bypass`) and pair with NCE-Campus Terminal Identification + MAC anti-spoofing policies. (If this profile is intentionally 802.1X-only for high-security terminals, document the exception.)",
                    infofinder_cmd="dot1x-access-profile",
                )
            )

        # NAC-P1-07 / NAC-P2-01: Authentication mode check (multi-share vs multi-authen max-user)
        effective_mode = ap["auth_mode"] or dprof.get("auth_mode")
        if effective_mode == "multi-share":
            findings.append(
                Finding(
                    rule_id="NAC-P1-07",
                    severity="P1",
                    category="Security Hygiene (Anti-Piggybacking)",
                    device=sysname,
                    file=str(filepath),
                    line=ap["line"],
                    title=f"`authentication-profile {pname}` uses insecure `authentication mode multi-share`",
                    evidence=f"authentication mode multi-share in `{pname}`.",
                    impact="Once a single user authenticates on a port, ANY rogue device connected behind an unmanaged hub/mini-switch shares the authorized session without authenticating.",
                    remediation="Change to `authentication mode multi-authen` (per-MAC authentication, ideal for IP Phone + PC) with a strict `max-user` cap, or `single-terminal` for single-endpoint ports.",
                    infofinder_cmd="authentication mode",
                )
            )
        elif effective_mode == "multi-authen":
            has_max_user = bool(
                ap["max_user"]
                or dprof.get("max_user")
                or (ap["mac_profile"] and mac_profiles.get(ap["mac_profile"], {}).get("max_user"))
                or any(b.get("max_user") for b in bound_targets)
            )
            if not has_max_user:
                findings.append(
                    Finding(
                        rule_id="NAC-P2-01",
                        severity="P2",
                        category="Security Hygiene (Anti-Hub)",
                        device=sysname,
                        file=str(filepath),
                        line=ap["line"],
                        title=f"`authentication-profile {pname}` uses `multi-authen` without an explicit `max-user` cap",
                        evidence=f"authentication mode multi-authen in `{pname}` with no `max-user` limit detected.",
                        impact="An unauthorized hub/switch plugged into an access port can spawn excessive concurrent authentication sessions, exhausting switch MAC/user tables and NCE admission licenses.",
                        remediation="Configure `authentication max-user <N>` (typically 2–4 for IP Phone + PC desks) on access ports or profiles.",
                        infofinder_cmd="authentication max-user",
                    )
                )

    # Legacy NAC ports without authentication-profile
    if legacy_nac_ports and not auth_profiles:
        first_ln, first_intf, first_cmd = legacy_nac_ports[0]
        findings.append(
            Finding(
                rule_id="NAC-P0-01",
                severity="P0",
                category="P0 Outage Prevention (Legacy NAC Mode)",
                device=sysname,
                file=str(filepath),
                line=first_ln,
                title=f"Legacy port-level NAC (`{first_cmd}`) detected on {len(legacy_nac_ports)} port(s) without Unified `authentication-profile` Escape",
                evidence=f"{first_intf}: `{first_cmd}` (no unified `authentication-profile` with server-dead escape).",
                impact="Legacy non-unified NAC lacks modern `authentication-profile` server-dead Escape VLAN and Free Mobility controls, creating high outage and management risk.",
                remediation="Migrate to Huawei Unified Mode (`authentication unified-mode`) with `authentication-profile` + `server dead action authorize` + `server alive action re-authen` (verify upgrade/migration impact in Info-Finder `commands`).",
                infofinder_cmd="authentication unified-mode",
            )
        )

    # 2. RADIUS template checks (Dead-Detection, Redundancy, Keys, Source-IP, Accounting)
    for tname in sorted(active_radius_templates):
        tpl = radius_templates.get(tname)
        if not tpl:
            continue

        # NAC-P0-02: Missing RADIUS dead detection / probe
        has_probe = tpl["has_detect_server"] or global_radius_dead_detect
        has_dead_timer = tpl["has_dead_interval"] or tpl["has_dead_count"] or global_radius_dead_detect
        if not has_probe and not has_dead_timer:
            findings.append(
                Finding(
                    rule_id="NAC-P0-02",
                    severity="P0" if (bindings or legacy_nac_ports) else "P1",
                    category="P0 Outage Prevention (RADIUS Probe)",
                    device=sysname,
                    file=str(filepath),
                    line=tpl["line"],
                    title=f"RADIUS template `{tname}` lacks server-dead detection (`detect-server` / `dead-interval` / `dead-count`)",
                    evidence=f"radius-server template {tname} has no `radius-server detect-server`, `dead-interval`, or `dead-count`.",
                    impact="Without active probing and tuned dead timers, switches detect NCE-Campus/RADIUS failure too slowly (or fail to trigger `server alive` recovery), causing prolonged campus authentication blackholes.",
                    remediation=(
                        f"Configure RADIUS server detection and dead timers in `radius-server template {tname}`:\n"
                        "  `radius-server dead-interval <15-30>`\n"
                        "  `radius-server dead-count <2-3>`\n"
                        "  `radius-server detect-server interval <30-60>` (verify exact VRP5/V600 command syntax in Info-Finder `commands`)."
                    ),
                    infofinder_cmd="radius-server detect-server",
                )
            )
        elif not has_probe or not has_dead_timer:
            missing_part = "`radius-server detect-server`" if not has_probe else "`dead-interval`/`dead-count`"
            findings.append(
                Finding(
                    rule_id="NAC-P0-02",
                    severity="P1",
                    category="Fail-Open Recovery (RADIUS Probe)",
                    device=sysname,
                    file=str(filepath),
                    line=tpl["line"],
                    title=f"RADIUS template `{tname}` has partial dead-detection (missing {missing_part})",
                    evidence=f"detect_server={has_probe}, dead_timer={has_dead_timer} in `{tname}`.",
                    impact="Incomplete RADIUS probe/dead-timer configuration delays either Escape VLAN failover or automatic `server alive` recovery.",
                    remediation=f"Add {missing_part} to `radius-server template {tname}` so both fast fail-open and automatic alive-probe recovery work deterministically.",
                    infofinder_cmd="radius-server dead-interval",
                )
            )

        # NAC-P1-02: Single RADIUS authentication server
        if len(tpl["auth_servers"]) < 2:
            findings.append(
                Finding(
                    rule_id="NAC-P1-02",
                    severity="P1",
                    category="High Availability (RADIUS Redundancy)",
                    device=sysname,
                    file=str(filepath),
                    line=tpl["line"],
                    title=f"RADIUS template `{tname}` configures only {len(tpl['auth_servers'])} authentication server(s) (no HA pair)",
                    evidence=f"Auth servers in `{tname}`: {', '.join(tpl['auth_servers']) or 'None'}.",
                    impact="Single point of failure: a single NCE-Campus / RADIUS node reboot, patch, or link flap immediately forces endpoints into Escape VLAN or causes auth failures.",
                    remediation="Configure at least two `radius-server authentication <IP> 1812` servers (Primary + Secondary NCE-Campus / RADIUS nodes, or NCE cluster VIP + backup node).",
                    infofinder_cmd="radius-server authentication",
                )
            )

        # NAC-P2-03: RADIUS accounting check
        if len(tpl["acct_servers"]) == 0:
            findings.append(
                Finding(
                    rule_id="NAC-P2-03",
                    severity="P2",
                    category="Visibility & Zero-Trust Identity Sync",
                    device=sysname,
                    file=str(filepath),
                    line=tpl["line"],
                    title=f"RADIUS template `{tname}` has no `radius-server accounting` server configured",
                    evidence=f"0 accounting servers configured in `{tname}`.",
                    impact="Without RADIUS Accounting (UDP 1813), NCE-Campus lacks real-time online terminal IP/session tracking, breaking Free Mobility IP-Group sync and USG User-ID / TSM synchronization.",
                    remediation="Configure redundant `radius-server accounting <IP> 1813` servers and bind an `accounting-scheme` under the AAA `domain`.",
                    infofinder_cmd="radius-server accounting",
                )
            )
        elif len(tpl["acct_servers"]) == 1:
            findings.append(
                Finding(
                    rule_id="NAC-P2-03",
                    severity="P2",
                    category="Visibility & Zero-Trust Identity Sync",
                    device=sysname,
                    file=str(filepath),
                    line=tpl["line"],
                    title=f"RADIUS template `{tname}` configures only 1 accounting server",
                    evidence=f"Accounting servers in `{tname}`: {tpl['acct_servers'][0]}.",
                    impact="Loss of the single accounting node degrades online user visibility and USG User-ID updates.",
                    remediation="Add a secondary `radius-server accounting <IP> 1813` server matching the redundant authentication pair.",
                    infofinder_cmd="radius-server accounting",
                )
            )

        # NAC-P1-05: Cleartext or weak RADIUS shared key
        if tpl["simple_keys"]:
            first_ln, first_ev = tpl["simple_keys"][0]
            weak_note = " (AND matches a known weak/short default!)" if tpl["weak_keys"] else ""
            findings.append(
                Finding(
                    rule_id="NAC-P1-05",
                    severity="P1",
                    category="Security Hygiene (RADIUS Secret)",
                    device=sysname,
                    file=str(filepath),
                    line=first_ln,
                    title=f"RADIUS template `{tname}` uses cleartext `shared-key simple`{weak_note}",
                    evidence=first_ev,
                    impact="Cleartext RADIUS shared key allows attackers with backup/config read access to forge Access-Accept packets or decrypt RADIUS attributes.",
                    remediation="Replace with `radius-server shared-key cipher <16+_CHAR_COMPLEX_KEY>` and rotate identically on iMaster NCE-Campus / RADIUS servers.",
                    infofinder_cmd="radius-server shared-key",
                )
            )

        # NAC-P1-06: Missing source-ip / source-interface
        if not tpl["has_source_ip"]:
            findings.append(
                Finding(
                    rule_id="NAC-P1-06",
                    severity="P1",
                    category="Security Hygiene (NAS-IP Stability)",
                    device=sysname,
                    file=str(filepath),
                    line=tpl["line"],
                    title=f"RADIUS template `{tname}` lacks `radius-server source-ip-address` / `source-interface`",
                    evidence=f"No `source-ip-address` or `source-interface` configured in `{tname}`.",
                    impact="During uplink failover, outbound RADIUS packets may use a different egress interface IP not registered as a NAS device on NCE-Campus, causing sudden authentication rejection across the switch.",
                    remediation="Pin RADIUS egress to a stable management LoopBack/Vlanif: `radius-server source-ip-address <MGMT_IP>` or `radius-server source-interface LoopBack0`.",
                    infofinder_cmd="radius-server source-ip-address",
                )
            )

    # 3. Companion L2 anti-spoofing checks (Switch/NAC present)
    if nac_present and role_is_switch(meta["role"]):
        missing_l2 = []
        if not global_dhcp_snooping:
            missing_l2.append("DHCP Snooping (`dhcp snooping enable`)")
        if not global_ipsg:
            missing_l2.append("IPSG (`ip source check user-bind enable`)")
        if not global_dai:
            missing_l2.append("DAI (`arp anti-attack check user-bind enable`)")
        if missing_l2:
            findings.append(
                Finding(
                    rule_id="NAC-P1-08",
                    severity="P1",
                    category="Security Hygiene (L2 Anti-Spoofing)",
                    device=sysname,
                    file=str(filepath),
                    line=1,
                    title=f"Missing L2 anti-spoofing companion controls: {', '.join(missing_l2)}",
                    evidence=f"dhcp_snooping={global_dhcp_snooping}, ipsg={global_ipsg}, dai={global_dai}.",
                    impact="MAB and 802.1X without DHCP Snooping / IPSG / DAI remain vulnerable to rogue DHCP servers, static IP hijacking, and ARP spoofing/MITM after admission.",
                    remediation="Enable `dhcp snooping enable` globally + on access VLANs (mark uplinks `dhcp snooping trusted`), then enable IPSG and DAI in phased rollout after validating static-IP dumb terminals.",
                    infofinder_cmd="dhcp snooping enable",
                )
            )

    # 4. CoA & Zero-Trust readiness
    if nac_present and not coa_servers:
        findings.append(
            Finding(
                rule_id="NAC-P2-02",
                severity="P2",
                category="Zero-Trust & Dynamic Quarantine (CoA)",
                device=sysname,
                file=str(filepath),
                line=1,
                title="Missing `radius-server authorization` (RADIUS CoA / DM)",
                evidence="No `radius-server authorization <IP> shared-key cipher ...` detected.",
                impact="iMaster NCE-Campus and HiSec Endpoint (EDR) cannot push dynamic CoA re-authorization or Disconnect-Message (DM) to quarantine compromised/non-compliant hosts in real time.",
                remediation="Configure `radius-server authorization <NCE_RADIUS_IP> shared-key cipher <STRONG_KEY>` for each NCE-Campus RADIUS node (UDP 3799).",
                infofinder_cmd="radius-server authorization",
            )
        )

    if nac_present and not global_lldp and role_is_switch(meta["role"]):
        findings.append(
            Finding(
                rule_id="NAC-P2-05",
                severity="P2",
                category="Terminal Identification Readiness",
                device=sysname,
                file=str(filepath),
                line=1,
                title="Global `lldp enable` not detected (reduces dumb terminal fingerprinting accuracy)",
                evidence="No `lldp enable` found in switch config.",
                impact="IP phones, APs, and IoT devices advertise vendor/model/VoIP-VLAN attributes via LLDP; omitting LLDP weakens NCE-Campus terminal identification and anti-spoofing.",
                remediation="Enable `lldp enable` globally and configure NCE-Campus DHCP Option / LLDP / HTTP UA / mDNS terminal identification probes.",
                infofinder_cmd="lldp enable",
            )
        )

    # Sort findings by severity then line
    sev_order = {"P0": 0, "P1": 1, "P2": 2, "INFO": 3}
    findings.sort(key=lambda f: (sev_order.get(f.severity, 9), f.line, f.rule_id))

    # Build Info-Finder verification queue
    cmd_queue = sorted({f.infofinder_cmd for f in findings if f.infofinder_cmd})
    if not cmd_queue and nac_present:
        cmd_queue = ["authentication-profile", "authentication event server dead action", "radius-server detect-server"]

    return {
        "meta": meta,
        "nac_present": nac_present,
        "summary": {
            "P0": sum(1 for f in findings if f.severity == "P0"),
            "P1": sum(1 for f in findings if f.severity == "P1"),
            "P2": sum(1 for f in findings if f.severity == "P2"),
            "auth_profiles": len(auth_profiles),
            "bound_targets": sum(len(v) for v in bindings.values()) + len(legacy_nac_ports),
            "radius_templates": len(radius_templates),
            "coa_servers": len(coa_servers),
        },
        "zerotrust_inventory": {
            "ucl_groups": ucl_groups,
            "security_groups": security_groups,
            "service_schemes": list(service_schemes.values()),
            "coa_servers": [c["raw"] for c in coa_servers],
            "free_mobility_refs": [f"L{ln}: {txt}" for ln, txt in free_mobility_refs[:10]],
            "user_sync_refs": [f"L{ln}: {txt}" for ln, txt in user_sync_refs[:10]],
            "terminal_id_refs": [f"L{ln}: {txt}" for ln, txt in terminal_id_refs[:10]],
            "l2_companions": {
                "dhcp_snooping": global_dhcp_snooping,
                "ipsg": global_ipsg,
                "dai": global_dai,
                "lldp": global_lldp,
            },
        },
        "auth_profiles": list(auth_profiles.values()),
        "bindings": bindings,
        "findings": [dataclasses.asdict(f) for f in findings],
        "infofinder_queue": {
            "commands_url": "https://info.support.huawei.com/info-finder/tool/zh/enterprise/commands",
            "speccenter_url": "https://info.support.huawei.com/info-finder/vue/zh/enterprise/speccenter/query",
            "license_url": "https://info.support.huawei.com/info-finder/vue/zh/enterprise/license-control-items/query",
            "logs_url": "https://info.support.huawei.com/info-finder/tool/zh/enterprise/logs",
            "alarms_url": "https://info.support.huawei.com/info-finder/tool/zh/enterprise/alarms",
            "commands_to_verify": cmd_queue,
            "log_modules_to_check": ["AAA", "RADIUS", "DOT1X", "CM", "WEB"],
        },
    }


def role_is_switch(role: str) -> bool:
    return "switch" in role.lower() or "native-ac" in role.lower()


def render_markdown(reports: list[dict[str, Any]]) -> str:
    total_p0 = sum(r["summary"]["P0"] for r in reports)
    total_p1 = sum(r["summary"]["P1"] for r in reports)
    total_p2 = sum(r["summary"]["P2"] for r in reports)

    lines: list[str] = [
        "# Huawei Campus NAC & Fail-Open Escape Audit Report",
        "",
        "## 1. Executive Summary",
        "",
        f"- **Devices Audited**: {len(reports)}",
        f"- **Findings Totals**: **P0 (Outage Blockers): {total_p0}** | **P1 (High): {total_p1}** | **P2 (Medium): {total_p2}**",
        f"- **Cutover Gate Verdict**: {'🔴 BLOCKED — Fix all P0 Fail-Open Escape findings before enabling/enforcing NAC!' if total_p0 > 0 else ('🟡 CONDITIONAL — Resolve P1 redundancy/hygiene items before Closed Mode.' if total_p1 > 0 else '🟢 READY — Escape safety and core NAC controls verified.')}",
        "",
        "| Device | Role | OS Family | Auth Profiles | Bound Ports/VAPs | P0 | P1 | P2 | CoA |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for r in reports:
        m = r["meta"]
        s = r["summary"]
        lines.append(
            f"| `{m['sysname']}` | {m['role']} | {m['os_family']} | {s['auth_profiles']} | {s['bound_targets']} | {s['P0']} | {s['P1']} | {s['P2']} | {s['coa_servers']} |"
        )

    lines.extend(["", "## 2. Prioritized Findings (P0 -> P1 -> P2)", ""])
    all_findings = [f for r in reports for f in r["findings"]]
    sev_order = {"P0": 0, "P1": 1, "P2": 2, "INFO": 3}
    all_findings.sort(key=lambda f: (sev_order.get(f["severity"], 9), f["device"], f["line"]))

    if not all_findings:
        lines.append("No NAC configuration issues detected across audited device(s).")
    else:
        for idx, f in enumerate(all_findings, start=1):
            lines.extend(
                [
                    f"### {idx}. [{f['severity']}] `{f['rule_id']}` — {f['title']}",
                    f"- **Device / Location**: `{f['device']}` (`{pathlib.Path(f['file']).name}` line {f['line']})",
                    f"- **Category**: {f['category']}",
                    f"- **Evidence**: {f['evidence']}",
                    f"- **Risk / Impact**: {f['impact']}",
                    f"- **Remediation**: {f['remediation']}",
                ]
            )
            if f.get("infofinder_cmd"):
                lines.append(f"- **Info-Finder CLI Verify**: `{f['infofinder_cmd']}`")
            lines.append("")

    lines.extend(["## 3. Zero-Trust, Free Mobility & L2 Companion Inventory", ""])
    for r in reports:
        m = r["meta"]
        zt = r["zerotrust_inventory"]
        l2 = zt["l2_companions"]
        lines.extend(
            [
                f"### Device: `{m['sysname']}` ({m['os_family']})",
                f"- **L2 Anti-Spoofing & Fingerprinting**: DHCP Snooping=`{l2['dhcp_snooping']}`, IPSG=`{l2['ipsg']}`, DAI=`{l2['dai']}`, LLDP=`{l2['lldp']}`",
                f"- **UCL Groups ({len(zt['ucl_groups'])})**: "
                + (", ".join(f"`{g['name']}`(id={g['id']})" for g in zt["ucl_groups"]) or "None"),
                f"- **Security Groups ({len(zt['security_groups'])})**: "
                + (", ".join(f"`{g['name']}`" for g in zt["security_groups"]) or "None"),
                f"- **Service Schemes ({len(zt['service_schemes'])})**: "
                + (
                    ", ".join(
                        f"`{sc['name']}`(ucl={sc['ucl_group'] or '-'}, vlan={sc['vlan'] or '-'})"
                        for sc in zt["service_schemes"]
                    )
                    or "None"
                ),
                f"- **RADIUS CoA Servers ({len(zt['coa_servers'])})**: "
                + ("; ".join(f"`{c}`" for c in zt["coa_servers"]) or "None"),
                f"- **Free Mobility Refs**: {'; '.join(zt['free_mobility_refs']) or 'None detected'}",
                f"- **User-Sync / TSM Refs**: {'; '.join(zt['user_sync_refs']) or 'None detected'}",
                f"- **Terminal ID Refs**: {'; '.join(zt['terminal_id_refs']) or 'None detected'}",
                "",
            ]
        )

    all_cmds = sorted({cmd for r in reports for cmd in r["infofinder_queue"]["commands_to_verify"]})
    lines.extend(
        [
            "## 4. Official Huawei Info-Finder Verification Queue (via `ego-browser`)",
            "",
            "Verify exact model & software version syntax/specs before applying remediation CLI in production:",
            "",
            f"- **Commands (`commands`)**: https://info.support.huawei.com/info-finder/tool/zh/enterprise/commands",
            f"  - Commands to verify: {', '.join(f'`{c}`' for c in all_cmds) if all_cmds else '`authentication-profile`, `radius-server detect-server`'}",
            "- **Concurrent User Specs (`speccenter/query`)**: https://info.support.huawei.com/info-finder/vue/zh/enterprise/speccenter/query",
            "  - Verify Switch/AC max concurrent 802.1X / MAC / Portal users & UCL group capacity.",
            "- **License Control Items (`license-control-items/query`)**: https://info.support.huawei.com/info-finder/vue/zh/enterprise/license-control-items/query",
            "  - Verify iMaster NCE-Campus Admission / Terminal ID / Free Mobility / HiSec Endpoint licenses.",
            "- **Logs & Alarms (`logs` / `alarms`)**: https://info.support.huawei.com/info-finder/tool/zh/enterprise/logs & https://info.support.huawei.com/info-finder/tool/zh/enterprise/alarms",
            "  - Relevant modules: `AAA`, `RADIUS`, `DOT1X`, `CM`, `WEB`.",
            "",
        ]
    )
    return "\n".join(lines)


def collect_files(target: pathlib.Path) -> list[pathlib.Path]:
    if target.is_symlink():
        return []
    candidates = target.iterdir() if target.is_dir() else (target,)
    return sorted(p for p in candidates if p.suffix.lower() in SUPPORTED_SUFFIXES
                  and not p.is_symlink() and p.is_file())


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic Huawei Campus NAC & Fail-Open Escape configuration auditor."
    )
    parser.add_argument("target", help="Path to an approved Huawei Switch/AC configuration or a directory of configs (non-recursive).")
    parser.add_argument("-o", "--output", help="Write Markdown report to this path (default: stdout).")
    parser.add_argument("--json", dest="json_out", help="Optional path to write structured JSON findings.")
    args = parser.parse_args(argv)

    target_path = pathlib.Path(args.target).expanduser()
    files = collect_files(target_path)
    if not files:
        print(f"ERROR: No readable config files (.cfg/.txt/.conf/.log) found at {target_path}", file=sys.stderr)
        return 2

    reports = [audit_single_file(f) for f in files]
    md = render_markdown(reports)

    if args.output:
        out_path = pathlib.Path(args.output).expanduser().resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("x", encoding="utf-8") as report_file:
            report_file.write(md)
        print(f"Wrote Markdown audit report to {out_path}")
    else:
        print(md)

    if args.json_out:
        json_path = pathlib.Path(args.json_out).expanduser().resolve()
        json_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "devices_audited": len(reports),
            "totals": {
                "P0": sum(r["summary"]["P0"] for r in reports),
                "P1": sum(r["summary"]["P1"] for r in reports),
                "P2": sum(r["summary"]["P2"] for r in reports),
            },
            "reports": reports,
        }
        with json_path.open("x", encoding="utf-8") as report_file:
            report_file.write(json.dumps(payload, indent=2, ensure_ascii=False))
        print(f"Wrote JSON audit data to {json_path}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        exit_code = main(sys.argv[1:])
    except FileExistsError:
        print("The requested output already exists. Choose a new file.", file=sys.stderr)
        exit_code = 1
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        print(f"Unable to process local input or output ({type(exc).__name__}). Check the input format and paths.", file=sys.stderr)
        exit_code = 1
    raise SystemExit(exit_code)
