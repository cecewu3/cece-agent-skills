#!/usr/bin/env python3
"""Check local Huawei AntiDDoS design inputs and list remaining acceptance evidence."""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import ipaddress
import json
import pathlib
import re
import sys
from typing import Any


SEVERITY_ORDER = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}

SECRET_PATTERNS = [
    re.compile(r"(password\s+(?:simple|cipher)\s+)\S+", re.IGNORECASE),
    re.compile(r"(community\s+(?:read|write)\s+)\S+", re.IGNORECASE),
    re.compile(r"(pre-shared-key\s+)\S+", re.IGNORECASE),
]


@dataclass
class Finding:
    severity: str
    category: str
    rule_id: str
    title: str
    evidence: str
    remediation: str


def mask_secrets(text: str) -> str:
    masked = text
    for pat in SECRET_PATTERNS:
        masked = pat.sub(r"\1<REDACTED>", masked)
    return masked


def default_spec_template() -> dict[str, Any]:
    return {
        "project_name": "DC-Internet-Edge-AntiDDoS-OffPath",
        "deployment_mode": "off-path",
        "models": {
            "detector": "AntiDDoS1900-D (or NFA2000V / NetStream)",
            "cleaner": "AntiDDoS12000 / AntiDDoS1900",
            "controller": "SecoManager",
        },
        "capacity": {
            "isp_uplink_gbps": 40,
            "cleaner_scrubbing_gbps": 80,
            "cleaner_pps_mpps": 60,
            "expected_peak_attack_gbps": 50,
            "https_cc_protection_enabled": True,
            "tls_offload_or_cert_ready": True,
        },
        "detection": {
            "source": "netstream",
            "sampling_ratio": 1000,
            "optical_tap_bidirectional": False,
            "collector_redundant": True,
            "baseline_learning_days": 14,
            "isp_links_count": 2,
            "asymmetric_routing_present": True,
            "cleaner_cluster_state_sync": True,
        },
        "diversion": {
            "protocol": "bgp",
            "divert_prefix_length": 32,
            "local_as": 65100,
            "cleaner_as": 65100,
            "border_router_id": "192.0.2.1",
            "bgp_next_hop": "192.0.2.2",
            "bgp_communities": ["no-export", "65100:666"],
            "as_path_hygiene_checked": True,
            "max_prefix_limit": 2000,
            "bgp_blackhole_enabled": True,
            "bgp_blackhole_community": "65100:999",
            "bgp_flowspec_enabled": False,
            "flowspec_validation_enabled": True,
            "diversion_vrf": "global",
            "protected_prefixes": ["203.0.113.0/24"],
        },
        "reinjection": {
            "method": "vrf",
            "reinjection_vrf": "VPN-CLEAN",
            "pbr_applied_on_ingress": False,
            "pbr_next_hop": "",
            "tunnel_type": "none",
            "clean_vlan_or_subif": "Eth-Trunk10.100",
            "clean_next_hop": "192.0.2.129",
            "shares_diversion_routing_table": False,
            "route_leak_filter_present": True,
            "mtu_bytes": 1500,
        },
        "control_plane_ha": {
            "secomanager_ha_mode": "active-standby",
            "oob_mgmt_isolated": True,
            "mgmt_subnet": "198.51.100.0/24",
            "ntp_synced": True,
            "syslog_enabled": True,
            "detector_cleaner_heartbeat_checked": True,
            "inline_hardware_bypass": "not-applicable",
            "fail_open_verified": True,
            "cleaner_ha_mode": "cluster-n-plus-1",
        },
        "mitigation_policy": {
            "syn_flood_mode": "syn-cookie-or-source-auth",
            "udp_fingerprint_enabled": True,
            "dns_ntp_reflection_limit_enabled": True,
            "http_cc_challenge_mode": "302-or-js-challenge",
            "whitelist_configured": True,
            "drill_rollback_window_defined": True,
        },
    }


def _norm(val: Any) -> str:
    return str(val or "").strip().lower()


def _as_bool(val: Any, default: bool = False) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        return val.strip().lower() in {"true", "yes", "1", "enabled", "on"}
    if isinstance(val, (int, float)):
        return bool(val)
    return default


def _as_int(val: Any, default: int = 0) -> int:
    try:
        return int(val)
    except (TypeError, ValueError):
        return default


def _as_float(val: Any, default: float = 0.0) -> float:
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def _validate_prefixes(prefixes: Any) -> list[str]:
    invalid: list[str] = []
    if not isinstance(prefixes, list):
        return ["protected_prefixes is not a list"]
    for item in prefixes:
        try:
            ipaddress.ip_network(str(item), strict=False)
        except ValueError:
            invalid.append(str(item))
    return invalid


def evaluate_spec(spec: dict[str, Any]) -> dict[str, Any]:
    findings: list[Finding] = []

    project_name = str(spec.get("project_name") or "Unnamed-AntiDDoS-Project")
    mode = _norm(spec.get("deployment_mode") or "off-path")
    if mode not in {"off-path", "inline", "hybrid"}:
        findings.append(
            Finding(
                severity="P1",
                category="Architecture",
                rule_id="ARCH-001",
                title=f"Unrecognized deployment_mode '{mode}'",
                evidence=f"deployment_mode={mode}",
                remediation="Set deployment_mode to 'off-path', 'inline', or 'hybrid'.",
            )
        )

    models = spec.get("models") or {}
    cap = spec.get("capacity") or {}
    det = spec.get("detection") or {}
    div = spec.get("diversion") or {}
    reinj = spec.get("reinjection") or {}
    ha = spec.get("control_plane_ha") or {}
    pol = spec.get("mitigation_policy") or {}

    is_off_path = mode in {"off-path", "hybrid"}
    is_inline = mode in {"inline", "hybrid"}

    # ------------------------------------------------------------------
    # 1. Diversion & Reinjection Anti-Loop Safety (Off-Path / Hybrid)
    # ------------------------------------------------------------------
    if is_off_path:
        div_proto = _norm(div.get("protocol") or "bgp")
        div_vrf = _norm(div.get("diversion_vrf") or "global")
        reinj_method = _norm(reinj.get("method"))
        reinj_vrf = _norm(reinj.get("reinjection_vrf"))
        shares_table = _as_bool(reinj.get("shares_diversion_routing_table"), False)
        pbr_applied = _as_bool(reinj.get("pbr_applied_on_ingress"), False)
        pbr_nh = str(reinj.get("pbr_next_hop") or "").strip()
        bgp_nh = str(div.get("bgp_next_hop") or "").strip()
        tunnel_type = _norm(reinj.get("tunnel_type"))
        clean_vlan = str(reinj.get("clean_vlan_or_subif") or "").strip()
        clean_nh = str(reinj.get("clean_next_hop") or "").strip()
        route_leak_filter = _as_bool(reinj.get("route_leak_filter_present"), False)
        mtu = _as_int(reinj.get("mtu_bytes"), 1500)

        valid_reinj_methods = {"vrf", "vpn-instance", "pbr", "gre", "mpls", "mpls-vpn", "clean-vlan", "dedicated-port"}

        if shares_table or reinj_method in {"", "none", "same-table", "global", "global-routing", "default"}:
            findings.append(
                Finding(
                    severity="P0",
                    category="Anti-Loop",
                    rule_id="LOOP-001",
                    title="Off-path clean reinjection loops back into the diversion routing table",
                    evidence=(
                        f"deployment_mode={mode}, reinjection.method='{reinj_method or 'missing'}', "
                        f"shares_diversion_routing_table={shares_table}"
                    ),
                    remediation=(
                        "Isolate the reinjection forwarding path from the BGP/OSPF diversion FIB using a dedicated "
                        "clean VRF (`ip vpn-instance`), ingress PBR next-hop override on the cleaner-facing interface, "
                        "a GRE/MPLS LSP tunnel directly to the downstream firewall/core, or a dedicated clean VLAN/port "
                        "bypassing the border router's diverted table."
                    ),
                )
            )
        elif reinj_method not in valid_reinj_methods:
            findings.append(
                Finding(
                    severity="P0",
                    category="Anti-Loop",
                    rule_id="LOOP-001B",
                    title=f"Unsupported or ambiguous reinjection method '{reinj_method}'",
                    evidence=f"reinjection.method='{reinj_method}'",
                    remediation="Specify one of: vrf, pbr, gre, mpls, mpls-vpn, clean-vlan, or dedicated-port.",
                )
            )

        if reinj_method in {"vrf", "vpn-instance"}:
            if not reinj_vrf or reinj_vrf == div_vrf:
                findings.append(
                    Finding(
                        severity="P0",
                        category="Anti-Loop",
                        rule_id="LOOP-002",
                        title="Clean reinjection VRF is empty or identical to diversion VRF (guaranteed L3 loop)",
                        evidence=f"diversion_vrf='{div_vrf}', reinjection_vrf='{reinj_vrf or 'empty'}'",
                        remediation=(
                            "Create a distinct `ip vpn-instance VPN-CLEAN` (different from the diversion table) "
                            "on the border router for the cleaner-return sub-interface and downstream peering."
                        ),
                    )
                )
            if not route_leak_filter:
                findings.append(
                    Finding(
                        severity="P0",
                        category="Anti-Loop",
                        rule_id="LOOP-003",
                        title="Missing route-leak filter between diversion table and clean reinjection VRF",
                        evidence=f"reinjection_vrf='{reinj_vrf}', route_leak_filter_present=False",
                        remediation=(
                            "Block /32 diverted BGP routes (e.g., match community or prefix-length 32 deny) from "
                            "leaking into the clean VRF; leak only aggregate downstream routes to VPN-CLEAN."
                        ),
                    )
                )

        if reinj_method == "pbr":
            if not pbr_applied or not pbr_nh:
                findings.append(
                    Finding(
                        severity="P0",
                        category="Anti-Loop",
                        rule_id="LOOP-004",
                        title="PBR reinjection missing ingress policy application or clean next-hop",
                        evidence=f"pbr_applied_on_ingress={pbr_applied}, pbr_next_hop='{pbr_nh}'",
                        remediation=(
                            "Bind `traffic-policy` / `ip policy route-policy` inbound on the border router's "
                            "cleaner-return interface to force clean traffic to the downstream firewall/core next-hop "
                            "(with NQA/BFD track fallback)."
                        ),
                    )
                )
            elif bgp_nh and pbr_nh == bgp_nh:
                findings.append(
                    Finding(
                        severity="P0",
                        category="Anti-Loop",
                        rule_id="LOOP-004B",
                        title="PBR reinjection next-hop equals BGP diversion next-hop (direct forwarding loop)",
                        evidence=f"pbr_next_hop={pbr_nh} == diversion.bgp_next_hop={bgp_nh}",
                        remediation="Point `pbr_next_hop` to the downstream clean gateway (firewall/core), never back to the cleaner.",
                    )
                )

        if reinj_method in {"gre", "mpls", "mpls-vpn"}:
            if tunnel_type in {"", "none"} or not clean_nh:
                findings.append(
                    Finding(
                        severity="P0",
                        category="Anti-Loop",
                        rule_id="LOOP-005",
                        title=f"Tunnel reinjection ('{reinj_method}') missing tunnel_type or clean_next_hop",
                        evidence=f"method={reinj_method}, tunnel_type='{tunnel_type}', clean_next_hop='{clean_nh}'",
                        remediation="Define explicit GRE/MPLS tunnel encapsulation parameters and downstream tunnel endpoint IP.",
                    )
                )
            if reinj_method == "gre" and mtu <= 1500:
                findings.append(
                    Finding(
                        severity="P2",
                        category="Reinjection-MTU",
                        rule_id="LOOP-010",
                        title="GRE reinjection with standard 1500-byte MTU risks clean-packet fragmentation",
                        evidence=f"method=gre, mtu_bytes={mtu}",
                        remediation=(
                            "Raise underlay transit MTU to >=1524 (or jumbo 9000) or apply `tcp adjust-mss 1360` "
                            "on the GRE tunnel / edge interfaces to prevent PMTUD blackholing."
                        ),
                    )
                )

        if reinj_method in {"clean-vlan", "dedicated-port"} and not clean_vlan:
            findings.append(
                Finding(
                    severity="P1",
                    category="Anti-Loop",
                    rule_id="LOOP-006",
                    title="Dedicated clean VLAN/port reinjection missing interface/VLAN identifier",
                    evidence=f"method={reinj_method}, clean_vlan_or_subif='{clean_vlan}'",
                    remediation="Document the dedicated L2 VLAN / physical bypass interface directly reaching the downstream core/FW.",
                )
            )

        if clean_nh and bgp_nh and clean_nh == bgp_nh:
            findings.append(
                Finding(
                    severity="P0",
                    category="Anti-Loop",
                    rule_id="LOOP-007",
                    title="clean_next_hop is identical to diversion bgp_next_hop",
                    evidence=f"clean_next_hop={clean_nh}, bgp_next_hop={bgp_nh}",
                    remediation="Ensure clean reinjection points strictly downstream, distinct from the cleaner diversion next-hop.",
                )
            )

        # BGP hygiene checks
        if div_proto == "bgp":
            communities = [str(c).strip().lower() for c in (div.get("bgp_communities") or [])]
            has_no_export = any(c in {"no-export", "no-advertise", "65535:65281", "65535:65282"} for c in communities)
            if not has_no_export:
                findings.append(
                    Finding(
                        severity="P0",
                        category="BGP-Hygiene",
                        rule_id="BGP-001",
                        title="BGP diversion route lacks 'no-export' / 'no-advertise' community",
                        evidence=f"bgp_communities={div.get('bgp_communities')}",
                        remediation=(
                            "Attach `no-export` (and/or `no-advertise`) via route-policy on both Cleaner/SecoManager "
                            "and border router inbound BGP import policy to prevent /32 diversion routes leaking to eBGP ISPs."
                        ),
                    )
                )

            prefix_len = _as_int(div.get("divert_prefix_length"), 32)
            if prefix_len != 32:
                findings.append(
                    Finding(
                        severity="P1",
                        category="BGP-Hygiene",
                        rule_id="BGP-002",
                        title=f"Diversion prefix length is /{prefix_len} instead of /32 host route",
                        evidence=f"divert_prefix_length=/{prefix_len}",
                        remediation=(
                            "Use `/32` host-route diversion for targeted IP scrubbing so unaffected hosts in the same "
                            "subnet remain on the normal forwarding path."
                        ),
                    )
                )

            if not _as_bool(div.get("as_path_hygiene_checked"), False):
                findings.append(
                    Finding(
                        severity="P1",
                        category="BGP-Hygiene",
                        rule_id="BGP-003",
                        title="BGP AS-Path filter & prefix-list hygiene not verified",
                        evidence="as_path_hygiene_checked=False",
                        remediation=(
                            "Apply strict `ip ip-prefix` (permit only customer protected CIDR ge 32 le 32) and "
                            "`ip as-path-filter` on border router BGP peering with AntiDDoS/SecoManager."
                        ),
                    )
                )

            max_pfx = _as_int(div.get("max_prefix_limit"), 0)
            if max_pfx <= 0 or max_pfx > 10000:
                findings.append(
                    Finding(
                        severity="P1",
                        category="BGP-Hygiene",
                        rule_id="BGP-004",
                        title=f"BGP diversion peer route-limit unsafe or unset ({max_pfx})",
                        evidence=f"max_prefix_limit={max_pfx}",
                        remediation="Configure `peer <cleaner> route-limit <N>` (typically 500–4000) to prevent FIB exhaustion from runaway route injection.",
                    )
                )

            if _as_bool(div.get("bgp_blackhole_enabled"), False) and not str(div.get("bgp_blackhole_community") or "").strip():
                findings.append(
                    Finding(
                        severity="P1",
                        category="BGP-Hygiene",
                        rule_id="BGP-005",
                        title="BGP Blackhole (RTBH) enabled without community tag",
                        evidence="bgp_blackhole_enabled=True, bgp_blackhole_community=''",
                        remediation="Define the exact ISP/internal RTBH community (e.g., `65100:999` or ISP well-known `65535:666`) and verify upstream ISP acceptance.",
                    )
                )

            if _as_bool(div.get("bgp_flowspec_enabled"), False) and not _as_bool(div.get("flowspec_validation_enabled"), True):
                findings.append(
                    Finding(
                        severity="P1",
                        category="BGP-Hygiene",
                        rule_id="BGP-006",
                        title="BGP FlowSpec enabled with RFC 8955 validation disabled",
                        evidence="bgp_flowspec_enabled=True, flowspec_validation_enabled=False",
                        remediation="Keep FlowSpec origin/AS validation enabled and restrict FlowSpec peering to authenticated SecoManager/controller sessions.",
                    )
                )

        bad_pfx = _validate_prefixes(div.get("protected_prefixes"))
        if bad_pfx:
            findings.append(
                Finding(
                    severity="P2",
                    category="BGP-Hygiene",
                    rule_id="BGP-007",
                    title="Invalid CIDR format in diversion.protected_prefixes",
                    evidence=f"invalid_prefixes={bad_pfx}",
                    remediation="Provide valid IPv4/IPv6 CIDRs (e.g., `203.0.113.0/24`) for prefix-list generation.",
                )
            )

    # ------------------------------------------------------------------
    # 2. Detection Source, Capacity & Asymmetric Path Risk
    # ------------------------------------------------------------------
    det_src = _norm(det.get("source"))
    sampling = _as_int(det.get("sampling_ratio"), 0)
    tap_bidir = _as_bool(det.get("optical_tap_bidirectional"), False)
    collector_red = _as_bool(det.get("collector_redundant"), False)
    learn_days = _as_int(det.get("baseline_learning_days"), 0)
    isp_links = _as_int(det.get("isp_links_count"), 1)
    asym = _as_bool(det.get("asymmetric_routing_present"), False) or isp_links > 1
    state_sync = _as_bool(det.get("cleaner_cluster_state_sync"), False)

    syn_mode = _norm(pol.get("syn_flood_mode"))
    http_cc = _norm(pol.get("http_cc_challenge_mode"))

    if is_off_path and det_src in {"", "none"}:
        findings.append(
            Finding(
                severity="P0",
                category="Detection",
                rule_id="DET-001",
                title="Off-path deployment has no traffic detection source configured",
                evidence=f"deployment_mode={mode}, detection.source='{det_src}'",
                remediation="Configure NetStream/sFlow export from border routers or bidirectional Optical Splitter/SPAN tap to the Detector.",
            )
        )

    if det_src in {"netstream", "sflow", "netflow"}:
        if sampling <= 0 or sampling > 4096:
            findings.append(
                Finding(
                    severity="P1",
                    category="Detection",
                    rule_id="DET-002",
                    title=f"NetStream/sFlow sampling ratio 1:{sampling} is outside safe detection range (1:100–1:4096)",
                    evidence=f"source={det_src}, sampling_ratio={sampling}",
                    remediation=(
                        "Set sampling ratio to 1:500–1:2000 for 10G–100G edge links (verify exact router linecard "
                        "limits via Info-Finder speccenter) so short bursts and CC floods are detected promptly."
                    ),
                )
            )
        elif sampling < 100 and _as_float(cap.get("isp_uplink_gbps"), 0) >= 40:
            findings.append(
                Finding(
                    severity="P2",
                    category="Detection",
                    rule_id="DET-002B",
                    title=f"Aggressive sampling ratio 1:{sampling} on >=40Gbps uplink may overload border router CPU/export",
                    evidence=f"sampling_ratio={sampling}, isp_uplink_gbps={cap.get('isp_uplink_gbps')}",
                    remediation="Tune NetStream sampling to 1:1000–1:2000 or offload detection to an Optical Splitter + AntiDDoS Detector.",
                )
            )

    if det_src in {"optical-tap", "splitter", "mirror", "span"} and not tap_bidir:
        findings.append(
            Finding(
                severity="P1",
                category="Detection",
                rule_id="DET-003",
                title="Optical tap / port mirror is unidirectional (missing bidirectional visibility)",
                evidence=f"source={det_src}, optical_tap_bidirectional=False",
                remediation="Tap both Rx and Tx fibers (or bidirectional SPAN) so Detector correlates inbound SYN with outbound SYN-ACK/response baselines.",
            )
        )

    if is_off_path and not collector_red:
        findings.append(
            Finding(
                severity="P2",
                category="Detection",
                rule_id="DET-004",
                title="Single NetStream/tap detection collector without redundancy",
                evidence="collector_redundant=False",
                remediation="Export NetStream to dual Detectors or deploy dual optical-tap ports across redundant Detector appliances.",
            )
        )

    # Asymmetric multi-ISP return path check
    stateful_modes = {"syn-proxy", "tcp-stateful", "source-auth-strict", "proxy"}
    if asym and not state_sync:
        needs_symmetry = any(k in syn_mode for k in stateful_modes) or (http_cc not in {"", "none", "disabled"})
        sev = "P0" if needs_symmetry else "P1"
        findings.append(
            Finding(
                severity=sev,
                category="Asymmetric-Path",
                rule_id="DET-005",
                title="Multi-ISP / asymmetric routing path without cleaner session state sync",
                evidence=(
                    f"isp_links_count={isp_links}, asymmetric_routing_present={asym}, "
                    f"cleaner_cluster_state_sync={state_sync}, syn_flood_mode='{syn_mode}', http_cc='{http_cc}'"
                ),
                remediation=(
                    "Enable inter-cleaner session state synchronization (cluster HRP/session-sync) or guarantee "
                    "symmetric forwarding through the same scrubbing cluster; otherwise disable stateful TCP/HTTP proxy "
                    "modes and use stateless SYN-Cookie / 1st-packet-drop / asymmetric-tolerant source-auth."
                ),
            )
        )

    if learn_days < 7:
        findings.append(
            Finding(
                severity="P2",
                category="Baseline-Tuning",
                rule_id="DET-006",
                title=f"Baseline auto-learning window ({learn_days} days) is shorter than recommended 7–14 days",
                evidence=f"baseline_learning_days={learn_days}",
                remediation="Run Detector in monitor/alert-only auto-learning mode for 7–14 days (covering weekday/weekend peaks) before enabling automatic diversion.",
            )
        )

    # Capacity & HTTPS TLS checks
    uplink = _as_float(cap.get("isp_uplink_gbps"), 0)
    scrub = _as_float(cap.get("cleaner_scrubbing_gbps"), 0)
    peak = _as_float(cap.get("expected_peak_attack_gbps"), 0)
    rtbh_on = _as_bool(div.get("bgp_blackhole_enabled"), False)

    if scrub <= 0:
        findings.append(
            Finding(
                severity="P1",
                category="Capacity",
                rule_id="CAP-001",
                title="Cleaner scrubbing capacity (Gbps) not specified",
                evidence=f"cleaner_scrubbing_gbps={scrub}",
                remediation="Query exact AntiDDoS model scrubbing throughput & PPS via Huawei Info-Finder speccenter and populate capacity fields.",
            )
        )
    elif (peak > scrub or uplink > scrub) and not rtbh_on:
        findings.append(
            Finding(
                severity="P1",
                category="Capacity",
                rule_id="CAP-002",
                title="Expected attack / uplink bandwidth exceeds cleaner capacity without BGP Blackhole (RTBH) fallback",
                evidence=f"isp_uplink={uplink}G, peak_attack={peak}G, cleaner={scrub}G, bgp_blackhole_enabled=False",
                remediation="Enable SecoManager-triggered upstream ISP BGP Blackhole (RTBH) or cloud-scrubbing linkage when volume exceeds local cleaner capacity.",
            )
        )

    if _as_bool(cap.get("https_cc_protection_enabled"), False) and not _as_bool(cap.get("tls_offload_or_cert_ready"), False):
        findings.append(
            Finding(
                severity="P1",
                category="L7-HTTPS",
                rule_id="CAP-003",
                title="HTTPS CC protection requested without TLS certificate import or SSL offload readiness",
                evidence="https_cc_protection_enabled=True, tls_offload_or_cert_ready=False",
                remediation="Prepare TLS certificate/key import (with HSM/secure governance) on AntiDDoS or terminate TLS upstream at SLB/WAF before L7 CC inspection.",
            )
        )

    # ------------------------------------------------------------------
    # 3. SecoManager Control Plane, OOB Management & HA / Bypass
    # ------------------------------------------------------------------
    if not _as_bool(ha.get("oob_mgmt_isolated"), False):
        findings.append(
            Finding(
                severity="P0",
                category="Control-Plane-HA",
                rule_id="HA-001",
                title="SecoManager / AntiDDoS management plane is NOT isolated out-of-band (OOB)",
                evidence=f"oob_mgmt_isolated=False, mgmt_subnet='{ha.get('mgmt_subnet')}'",
                remediation=(
                    "Place SecoManager, Detector, and Cleaner management interfaces (MEth/Mgmt VRF) on a dedicated "
                    "out-of-band network completely decoupled from internet data-plane links so volumetric floods "
                    "never cut off diversion/rollback control."
                ),
            )
        )

    bypass_val = _norm(ha.get("inline_hardware_bypass"))
    fail_open = _as_bool(ha.get("fail_open_verified"), False)
    if is_inline and (bypass_val in {"", "none", "disabled", "false", "not-applicable"} or not fail_open):
        findings.append(
            Finding(
                severity="P0",
                category="Inline-Availability",
                rule_id="HA-002",
                title="Inline AntiDDoS deployment lacks verified optical/electrical hardware Bypass (fail-open)",
                evidence=f"deployment_mode={mode}, inline_hardware_bypass='{bypass_val}', fail_open_verified={fail_open}",
                remediation=(
                    "Install an external optical Bypass switch or verified hardware Bypass interface card "
                    "(verify BOM via Info-Finder hardwarecenter) and execute a power-off fail-open test before cutover."
                ),
            )
        )

    seco_ha = _norm(ha.get("secomanager_ha_mode"))
    if seco_ha in {"", "none", "single", "standalone"}:
        findings.append(
            Finding(
                severity="P1",
                category="Control-Plane-HA",
                rule_id="HA-003",
                title="SecoManager deployed as single node without Active-Standby HA",
                evidence=f"secomanager_ha_mode='{seco_ha or 'missing'}'",
                remediation="Deploy SecoManager in Active-Standby HA (with automated DB/policy sync) so control-plane failures do not stall auto-diversion.",
            )
        )

    if not _as_bool(ha.get("detector_cleaner_heartbeat_checked"), False):
        findings.append(
            Finding(
                severity="P1",
                category="Control-Plane-HA",
                rule_id="HA-004",
                title="SecoManager-to-Detector/Cleaner heartbeat & TLS/BGP session checklist not verified",
                evidence="detector_cleaner_heartbeat_checked=False",
                remediation="Verify SecoManager communication channels (management TLS/NETCONF/SNMP, Detector flow alerts, Cleaner BGP diversion session) and configure disconnect alarms.",
            )
        )

    if not _as_bool(ha.get("ntp_synced"), False) or not _as_bool(ha.get("syslog_enabled"), False):
        findings.append(
            Finding(
                severity="P2",
                category="Observability",
                rule_id="HA-005",
                title="NTP synchronization or centralized Syslog missing on AntiDDoS components",
                evidence=f"ntp_synced={ha.get('ntp_synced')}, syslog_enabled={ha.get('syslog_enabled')}",
                remediation="Sync Border Routers, Detector, Cleaner, and SecoManager to the same NTP source and ship attack/diversion logs to SIEM/Syslog.",
            )
        )

    cleaner_ha = _norm(ha.get("cleaner_ha_mode"))
    if cleaner_ha in {"", "none", "single", "standalone"}:
        findings.append(
            Finding(
                severity="P2",
                category="Data-Plane-HA",
                rule_id="HA-006",
                title="Single scrubbing cleaner without N+1 / Active-Active redundancy",
                evidence=f"cleaner_ha_mode='{cleaner_ha or 'missing'}'",
                remediation="Plan dual/N+1 AntiDDoS Cleaners (ECMP BGP next-hop or active-standby) to eliminate single-box scrubbing maintenance windows.",
            )
        )

    # ------------------------------------------------------------------
    # 4. Mitigation Policy & Drill Readiness
    # ------------------------------------------------------------------
    if not _as_bool(pol.get("whitelist_configured"), False):
        findings.append(
            Finding(
                severity="P1",
                category="Mitigation-Policy",
                rule_id="POL-001",
                title="Critical business IP/ASN whitelist not pre-configured",
                evidence="whitelist_configured=False",
                remediation="Pre-populate whitelists for CDN origin pull IPs, payment/partner gateways, health-check probes, and internal DNS resolvers to prevent false-positive drops.",
            )
        )

    if not _as_bool(pol.get("drill_rollback_window_defined"), False):
        findings.append(
            Finding(
                severity="P1",
                category="Drill-SOP",
                rule_id="POL-002",
                title="Acceptance evidence window and rollback plan not recorded",
                evidence="drill_rollback_window_defined=False",
                remediation="Define maintenance window, emergency `undo` BGP diversion withdrawal procedure, and traceroute/service rollback verification criteria before enabling auto-mitigation.",
            )
        )

    if not _as_bool(pol.get("udp_fingerprint_enabled"), False) or not _as_bool(pol.get("dns_ntp_reflection_limit_enabled"), False):
        findings.append(
            Finding(
                severity="P2",
                category="Mitigation-Policy",
                rule_id="POL-003",
                title="UDP fingerprint or DNS/NTP amplification rate-limit not enabled in baseline policy",
                evidence=(
                    f"udp_fingerprint_enabled={pol.get('udp_fingerprint_enabled')}, "
                    f"dns_ntp_reflection_limit_enabled={pol.get('dns_ntp_reflection_limit_enabled')}"
                ),
                remediation="Enable dynamic UDP fingerprint learning and explicit source-port 53/123/1900/389 reflection limits in protection zone templates.",
            )
        )

    findings.sort(key=lambda f: (SEVERITY_ORDER.get(f.severity, 9), f.rule_id))
    counts = {sev: sum(1 for f in findings if f.severity == sev) for sev in ("P0", "P1", "P2", "P3")}
    verdict = "FAIL (BLOCKED)" if counts["P0"] > 0 else ("WARN" if counts["P1"] > 0 else "PASS")

    return {
        "project_name": project_name,
        "deployment_mode": mode,
        "models": models,
        "verdict": verdict,
        "counts": counts,
        "findings": [asdict(f) for f in findings],
        "spec_summary": {
            "isp_uplink_gbps": uplink,
            "cleaner_scrubbing_gbps": scrub,
            "expected_peak_attack_gbps": peak,
            "detection_source": det_src,
            "diversion_protocol": _norm(div.get("protocol")),
            "reinjection_method": _norm(reinj.get("method")),
            "reinjection_vrf": str(reinj.get("reinjection_vrf") or ""),
            "bgp_next_hop": str(div.get("bgp_next_hop") or ""),
            "clean_next_hop": str(reinj.get("clean_next_hop") or ""),
            "local_as": _as_int(div.get("local_as"), 65100),
            "cleaner_as": _as_int(div.get("cleaner_as"), 65100),
            "bgp_communities": div.get("bgp_communities") or ["no-export"],
            "bgp_blackhole_community": str(div.get("bgp_blackhole_community") or ""),
            "max_prefix_limit": _as_int(div.get("max_prefix_limit"), 2000),
            "protected_prefixes": div.get("protected_prefixes") or ["203.0.113.0/24"],
            "clean_vlan_or_subif": str(reinj.get("clean_vlan_or_subif") or "Eth-Trunk10.100"),
            "pbr_next_hop": str(reinj.get("pbr_next_hop") or "<DOWNSTREAM_FW_OR_CORE_IP>"),
        },
    }




def render_markdown(result: dict[str, Any]) -> str:
    c = result["counts"]
    s = result["spec_summary"]
    models = result.get("models") or {}

    out = [
        f"# 华为 AntiDDoS 部署架构与防环路校验报告 — {result['project_name']}",
        "",
        f"- **部署模式**：`{result['deployment_mode']}` | **总体结论**：**{result['verdict']}**",
        f"- **设备规划**：检测 `{models.get('detector', 'N/A')}` | 清洗 `{models.get('cleaner', 'N/A')}` | 管理中心 `{models.get('controller', 'SecoManager')}`",
        f"- **风险汇总**：🔴 P0 阻断 `{c['P0']}` | 🟠 P1 高危 `{c['P1']}` | 🟡 P2 中危 `{c['P2']}` | 🔵 P3 建议 `{c['P3']}`",
        f"- **关键参数**：出口带宽 `{s['isp_uplink_gbps']} Gbps` | 清洗能力 `{s['cleaner_scrubbing_gbps']} Gbps` | 检测源 `{s['detection_source']}` | 引流 `{s['diversion_protocol']}` | 回注 `{s['reinjection_method']}`",
        "",
        "## 1. 风险发现与整改清单",
    ]

    if not result["findings"]:
        out.append("- ✅ 未检出防环路、不对称路径、控制面或策略基线违规项，请结合现场证据和业务验收范围复核。\n")
    else:
        out.extend(
            [
                "| 级别 | 规则编号 | 类别 | 风险描述 | 检出证据 | 整改建议 |",
                "| --- | --- | --- | --- | --- | --- |",
            ]
        )
        for f in result["findings"]:
            ev = mask_secrets(str(f["evidence"])).replace("|", "\\|")
            rem = str(f["remediation"]).replace("|", "\\|")
            out.append(
                f"| **{f['severity']}** | `{f['rule_id']}` | {f['category']} | {f['title']} | `{ev}` | {rem} |"
            )
        out.append("")

    out.extend([
        "## 2. 验收证据与待核项",
        "",
        "- 核对适用型号、版本、License、出口带宽和清洗容量的出处。",
        "- 核对已取得的引流与回注路径、路由传播范围、告警时间和正常业务指标。",
        "- 使用已取得的前后快照及业务记录，向负责人报告回退和可用性的证据缺口。",
        "",
    ])
    return "\n".join(out)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="Validate Huawei AntiDDoS design from local input and report findings and evidence gaps."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--init-spec",
        metavar="OUT_JSON",
        help="Generate a clean starter AntiDDoS deployment spec JSON template.",
    )
    group.add_argument(
        "--spec",
        metavar="SPEC_JSON",
        help="Path to a Huawei AntiDDoS deployment spec JSON file to validate.",
    )
    parser.add_argument(
        "-o",
        "--output",
        metavar="REPORT_MD",
        help="Optional output path for the Markdown validation report.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print structured JSON validation results to stdout.",
    )
    parser.add_argument(
        "--fail-on-p0",
        action="store_true",
        help="Exit with code 2 when one or more P0 blockers are found.",
    )
    args = parser.parse_args(argv[1:])

    if args.init_spec:
        out_path = pathlib.Path(args.init_spec).expanduser().resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("x", encoding="utf-8") as report_file:
            report_file.write(json.dumps(default_spec_template(), ensure_ascii=False, indent=2) + "\n")
        print(f"Wrote starter AntiDDoS deployment spec template to {out_path}")
        return 0

    spec_path = pathlib.Path(args.spec).expanduser().resolve()
    if not spec_path.is_file():
        print(f"[ERROR] Spec file not found: {spec_path}", file=sys.stderr)
        return 1

    try:
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
        if not isinstance(spec, dict):
            raise ValueError("Top-level JSON must be an object")
    except Exception as exc:  # noqa: BLE001
        print(f"[ERROR] Failed to parse spec JSON ({spec_path}): {exc}", file=sys.stderr)
        return 1

    result = evaluate_spec(spec)
    md_report = render_markdown(result)

    if args.output:
        report_path = pathlib.Path(args.output).expanduser().resolve()
        report_path.parent.mkdir(parents=True, exist_ok=True)
        with report_path.open("x", encoding="utf-8") as report_file:
            report_file.write(md_report)
        print(f"Wrote AntiDDoS validation report to {report_path}", file=sys.stderr if args.json else sys.stdout)

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif not args.output:
        print(md_report)

    if args.fail_on_p0 and result["counts"]["P0"] > 0:
        return 2
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        exit_code = main(sys.argv)
    except FileExistsError:
        print("The requested output already exists. Choose a new file.", file=sys.stderr)
        exit_code = 1
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        print(f"Unable to process local input or output ({type(exc).__name__}). Check the input format and paths.", file=sys.stderr)
        exit_code = 1
    raise SystemExit(exit_code)
