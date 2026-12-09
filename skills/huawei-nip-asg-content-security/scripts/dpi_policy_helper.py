#!/usr/bin/env python3
"""Deterministic Huawei NIP/IPS & ASG DPI deployment, Bypass, SSL & log-retention helper.

Zero-dependency Python 3.8+ script for huawei-nip-asg-content-security.
Performs:
  1. Inline Bypass & Fail-Open Safety Audit (hardware optical/electrical Bypass, triggers, dual PSU, HA).
  2. Phased IPS Rollout Gate (7-14 day Observe/Alert-only phase, Critical/High escalation, exception governance).
  3. SSL Decryption Privacy & Compliance Validator (finance/banking, healthcare, government/tax, cert-pinned/update
     exemptions, legal/employee privacy notice, enterprise CA distribution, TLS throughput check).
  4. ASG behavior log storage calculator (project retention, compression and headroom).
  5. Live verification queue for isecurity.huawei.com (IPS/SA/URL/Home) and info.support.huawei.com (Info-Finder).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys
from dataclasses import asdict, dataclass
from typing import Any

INLINE_MODES = {
    "inline_virtual_wire",
    "inline_l2_bridge",
    "inline_l3_gateway",
    "inline",
    "bridge",
    "gateway",
    "virtual_wire",
}
OFFPATH_MODES = {"off_path_mirror", "tap_mirror", "mirror", "tap", "span"}
HARDWARE_BYPASS_TYPES = {"optical_bypass", "electrical_bypass", "external_optical_bypass"}
MANDATORY_BYPASS_TRIGGERS = {"power_off", "heartbeat_timeout", "cpu_overload"}
MANDATORY_SSL_EXEMPTIONS = {
    "finance_banking": ("Finance / Online Banking (网银/证券/支付)", "P0"),
    "healthcare": ("Healthcare / Medical Insurance (医疗/医保/健康)", "P0"),
    "government_tax": ("Government / Tax / Social Security (政务/税务/社保)", "P0"),
    "cert_pinned_updates": ("Cert-Pinned Apps & OS/AV/Signature Updates (证书固定应用/系统与特征库升级)", "P1"),
}

SEVERITY_ORDER = {"P0": 0, "P1": 1, "P2": 2, "INFO": 3}

STARTER_SPEC: dict[str, Any] = {
    "project_name": "Example-Enterprise-Perimeter-DPI",
    "environment": "production",
    "devices": [
        {
            "hostname": "EDGE-NIP6000F-01",
            "role": "nip_ips",
            "model": "IPS6000F-X6",
            "deployment_mode": "inline_virtual_wire",
            "link_speed_gbps": 10,
            "media_type": "SMF",
            "ha_mode": "active_standby",
            "dual_psu": True,
            "hardware_bypass_card": "optical_bypass",
            "bypass_triggers": ["power_off", "heartbeat_timeout", "cpu_overload"],
            "bypass_tested_in_lab_or_mw": True,
            "optical_loss_budget_verified": True,
            "asymmetric_routing_checked": True,
        },
        {
            "hostname": "CAMPUS-ASG2600-01",
            "role": "asg",
            "model": "ASG2600",
            "deployment_mode": "inline_l2_bridge",
            "link_speed_gbps": 1,
            "media_type": "copper",
            "deployed_inside_nat": True,
            "ha_mode": "active_standby",
            "dual_psu": True,
            "hardware_bypass_card": "electrical_bypass",
            "bypass_triggers": ["power_off", "heartbeat_timeout", "cpu_overload"],
            "bypass_tested_in_lab_or_mw": True,
            "optical_loss_budget_verified": True,
            "asymmetric_routing_checked": True,
        },
    ],
    "ips_rollout": {
        "enabled": True,
        "is_new_deployment": True,
        "initial_mode": "detect",
        "observation_days": 14,
        "phase2_block_severities": ["critical", "high"],
        "exception_governance": {
            "whitelist_process_defined": True,
            "scoped_exception_preferred": True,
            "vulnerability_scanner_whitelisted": True,
            "signature_update_mode": "online_auto",
            "signature_license_verified": True,
        },
    },
    "asg_policy": {
        "enabled": True,
        "blocking_enabled": True,
        "auth_methods": ["ad_sso", "portal", "ip_mac_binding"],
        "outbound_file_audit_enabled": True,
        "qos_policy_defined": True,
    },
    "ssl_decryption": {
        "enabled": True,
        "exempt_categories": [
            "finance_banking",
            "healthcare",
            "government_tax",
            "cert_pinned_updates",
        ],
        "exempt_domains": [
            "*.icbc.com.cn",
            "*.cmbchina.com",
            "*.chinatax.gov.cn",
            "*.windowsupdate.com",
            "*.apple.com",
            "isecurity.huawei.com",
        ],
        "employee_privacy_notice_signed": True,
        "legal_hr_approved": True,
        "ca_distribution_method": "ad_gpo_and_mdm",
        "ssl_throughput_verified": True,
    },
    "log_retention": {
        "enabled": True,
        "user_count": 2000,
        "avg_logs_per_user_per_day": 1500,
        "avg_raw_log_bytes": 512,
        "compression_ratio": 0.25,
        "headroom_factor": 1.30,
        "retention_days": 180,
        "available_storage_gb": 1000,
        "external_log_server": True,
        "external_log_platform": "Huawei LogCenter / Syslog SIEM",
        "ntp_synced": True,
    },
    "lookup_queue": {
        "ips_queries": ["CVE-2021-44228", "CVE-2023-4966"],
        "app_queries": ["WeChat", "DingTalk", "BaiduNetdisk", "BitTorrent"],
        "url_queries": ["pan.baidu.com", "github.com"],
        "extra_models": [],
    },
}


@dataclass
class Finding:
    rule_id: str
    severity: str
    domain: str
    target: str
    title: str
    detail: str
    recommendation: str


def _norm_str(value: Any, default: str = "") -> str:
    if value is None:
        return default
    return str(value).strip().lower()


def _norm_str_list(values: Any) -> list[str]:
    if not isinstance(values, list):
        return []
    return [str(v).strip().lower() for v in values if str(v).strip()]


def audit_devices_and_bypass(spec: dict[str, Any], findings: list[Finding]) -> list[dict[str, Any]]:
    devices = spec.get("devices", [])
    if not isinstance(devices, list) or not devices:
        findings.append(
            Finding(
                rule_id="BYPASS-000",
                severity="P1",
                domain="Inline Bypass & Fail-Open",
                target="devices",
                title="No NIP/IPS or ASG device inventory declared",
                detail="Spec contains no entries under `devices[]`; hardware Bypass, HA, and PSU fail-open checks cannot be verified.",
                recommendation="Declare each NIP/IPS and ASG node with `model`, `deployment_mode`, `hardware_bypass_card`, `ha_mode`, and `dual_psu`.",
            )
        )
        return []

    summaries: list[dict[str, Any]] = []
    ips_enabled = bool(spec.get("ips_rollout", {}).get("enabled", False))
    ips_blocking_intended = ips_enabled and (
        _norm_str(spec.get("ips_rollout", {}).get("initial_mode")) in {"block", "prevent", "inline_block"}
        or bool(spec.get("ips_rollout", {}).get("phase2_block_severities"))
    )
    asg_blocking_intended = bool(spec.get("asg_policy", {}).get("enabled", False)) and bool(
        spec.get("asg_policy", {}).get("blocking_enabled", False)
    )

    for idx, dev in enumerate(devices, start=1):
        if not isinstance(dev, dict):
            continue
        hostname = str(dev.get("hostname") or f"device-{idx}")
        role = _norm_str(dev.get("role"), "unknown")
        model = str(dev.get("model") or "UNKNOWN_MODEL")
        mode = _norm_str(dev.get("deployment_mode"), "unknown")
        ha_mode = _norm_str(dev.get("ha_mode"), "none")
        dual_psu = bool(dev.get("dual_psu", False))
        bypass_card = _norm_str(dev.get("hardware_bypass_card"), "none")
        triggers = set(_norm_str_list(dev.get("bypass_triggers", [])))
        bypass_tested = bool(dev.get("bypass_tested_in_lab_or_mw", False))
        media_type = _norm_str(dev.get("media_type"), "")
        optical_budget_ok = bool(dev.get("optical_loss_budget_verified", False))
        asym_checked = bool(dev.get("asymmetric_routing_checked", False))
        has_hw_bypass = bypass_card in HARDWARE_BYPASS_TYPES
        is_ha = ha_mode in {"active_standby", "active_active", "cluster", "hrp_active_standby", "hrp_active_active"}

        summaries.append(
            {
                "hostname": hostname,
                "role": role,
                "model": model,
                "deployment_mode": mode,
                "ha_mode": ha_mode,
                "dual_psu": dual_psu,
                "hardware_bypass_card": bypass_card,
                "bypass_triggers": sorted(triggers),
            }
        )

        if mode in INLINE_MODES:
            if not has_hw_bypass and not is_ha:
                findings.append(
                    Finding(
                        rule_id="BYPASS-001",
                        severity="P0",
                        domain="Inline Bypass & Fail-Open",
                        target=hostname,
                        title="Single-point inline DPI device lacks hardware Bypass (Outage Risk)",
                        detail=(
                            f"{hostname} ({model}) is deployed in `{mode}` mode with `ha_mode={ha_mode}` and "
                            f"`hardware_bypass_card={bypass_card}`. Any power outage, board hang, or software crash "
                            "will immediately blackhole the production network link."
                        ),
                        recommendation=(
                            "Install a Huawei hardware optical/electrical Bypass card or external Optical Bypass Switch "
                            "(OBS) verified in Info-Finder `hardwarecenter`, and/or deploy an active-standby HA pair."
                        ),
                    )
                )
            elif not has_hw_bypass and is_ha:
                findings.append(
                    Finding(
                        rule_id="BYPASS-002",
                        severity="P1",
                        domain="Inline Bypass & Fail-Open",
                        target=hostname,
                        title="Inline HA DPI device deployed without hardware Bypass card",
                        detail=(
                            f"{hostname} ({model}) runs inline (`{mode}`) in `{ha_mode}` without hardware Bypass. "
                            "Convergence depends solely on upstream/downstream link failover, and dual-node crash or "
                            "software upgrade mistakes still cause link interruption."
                        ),
                        recommendation=(
                            "Equip inline links with hardware Bypass interface cards or external optical Bypass, and "
                            "validate single-node power-off failover latency during a maintenance window."
                        ),
                    )
                )

            if has_hw_bypass:
                missing_triggers = sorted(MANDATORY_BYPASS_TRIGGERS - triggers)
                if missing_triggers:
                    sev = "P1" if "power_off" in missing_triggers else "P2"
                    findings.append(
                        Finding(
                            rule_id="BYPASS-003",
                            severity=sev,
                            domain="Inline Bypass & Fail-Open",
                            target=hostname,
                            title="Incomplete hardware Bypass failover triggers configured",
                            detail=(
                                f"{hostname} hardware Bypass (`{bypass_card}`) is missing recommended failover triggers: "
                                f"{', '.join(missing_triggers)}."
                            ),
                            recommendation=(
                                "Enable and verify all three triggers: `power_off` (掉电直通), `heartbeat_timeout` "
                                "(宕机/看门狗直通), and `cpu_overload` (CPU过载直通) using Info-Finder `commands` syntax."
                            ),
                        )
                    )
                if not bypass_tested:
                    findings.append(
                        Finding(
                            rule_id="BYPASS-004",
                            severity="P1",
                            domain="Inline Bypass & Fail-Open",
                            target=hostname,
                            title="Hardware Bypass fail-open behavior not scheduled/verified in test",
                            detail=(
                                f"{hostname} has `{bypass_card}` declared, but `bypass_tested_in_lab_or_mw` is false. "
                                "Untested Bypass pairs frequently suffer from reversed Tx/Rx fibers or disabled watchdog."
                            ),
                            recommendation=(
                                "Execute an actual power-off & manual Bypass pull-plug test in lab or maintenance window "
                                "before production cutover and confirm sub-second traffic recovery."
                            ),
                        )
                    )
                if bypass_card in {"optical_bypass", "external_optical_bypass"} and not optical_budget_ok:
                    findings.append(
                        Finding(
                            rule_id="BYPASS-005",
                            severity="P2",
                            domain="Inline Bypass & Fail-Open",
                            target=hostname,
                            title="Optical Bypass insertion loss & fiber mode (SMF/MMF) not verified",
                            detail=(
                                f"{hostname} uses `{bypass_card}` (media=`{media_type or 'unspecified'}`), which adds "
                                "~1.5–2.5 dB optical insertion loss and requires exact SMF/MMF matching."
                            ),
                            recommendation=(
                                "Verify upstream/downstream transceiver Tx/Rx optical power margins and exact SMF/MMF "
                                "Bypass card BOM in Info-Finder `hardwarecenter`."
                            ),
                        )
                    )

            if not dual_psu:
                findings.append(
                    Finding(
                        rule_id="BYPASS-006",
                        severity="P1",
                        domain="Inline Bypass & Fail-Open",
                        target=hostname,
                        title="Inline security appliance lacks redundant dual power supplies",
                        detail=f"{hostname} ({model}) is inline with `dual_psu=false`; a single PSU or PDU failure triggers unplanned failover/bypass.",
                        recommendation="Configure dual redundant PSUs fed from independent A/B rack PDUs.",
                    )
                )

            if not is_ha:
                findings.append(
                    Finding(
                        rule_id="BYPASS-007",
                        severity="P2",
                        domain="Inline Bypass & Fail-Open",
                        target=hostname,
                        title="Single-node inline deployment (no HA pair)",
                        detail=f"{hostname} has `ha_mode={ha_mode}`. Even with Bypass, device failure causes security inspection blind spots until hardware RMA.",
                        recommendation="For mission-critical perimeters or MLPS 2.0 Level 3+, deploy an Active-Standby HA pair.",
                    )
                )

            if not asym_checked:
                findings.append(
                    Finding(
                        rule_id="BYPASS-008",
                        severity="P2",
                        domain="Inline Bypass & Fail-Open",
                        target=hostname,
                        title="Asymmetric routing path risk not verified for inline DPI",
                        detail=(
                            f"{hostname} is inline (`{mode}`) with `asymmetric_routing_checked=false`. Stateful IPS/ASG "
                            "inspection breaks or drops sessions if return traffic bypasses the appliance."
                        ),
                        recommendation="Confirm symmetric ingress/egress routing across the inline pair or enable HA session sync.",
                    )
                )

            if role == "asg" and dev.get("deployed_inside_nat") is False:
                findings.append(
                    Finding(
                        rule_id="ASG-002",
                        severity="P0",
                        domain="ASG Auth & Topology",
                        target=hostname,
                        title="ASG deployed outside egress SNAT (loses real internal user IP)",
                        detail=(
                            f"{hostname} has `deployed_inside_nat=false`. Placing ASG outside the egress NAT firewall "
                            "hides real user private IPs behind public NAT addresses, breaking AD SSO, IP-MAC binding, "
                            "and per-user behavior accountability."
                        ),
                        recommendation="Relocate ASG to the LAN/internal side of the egress NAT firewall (between core switch and USG).",
                    )
                )

        elif mode in OFFPATH_MODES:
            linkage = bool(dev.get("rst_or_firewall_linkage", False))
            if role == "nip_ips" and ips_blocking_intended and not linkage:
                findings.append(
                    Finding(
                        rule_id="BYPASS-009",
                        severity="P1",
                        domain="Inline Bypass & Fail-Open",
                        target=hostname,
                        title="Off-path mirror NIP/IPS cannot enforce inline blocking without linkage",
                        detail=(
                            f"{hostname} is deployed in `{mode}` mode without firewall linkage or TCP RST injection, "
                            "yet the IPS rollout plan expects blocking."
                        ),
                        recommendation=(
                            "Switch to inline virtual-wire/bridge with hardware Bypass for true IPS prevention, "
                            "or set IPS expectation to passive IDS detection + optional firewall/SOC linkage."
                        ),
                    )
                )
            if role == "asg" and asg_blocking_intended and not linkage:
                findings.append(
                    Finding(
                        rule_id="BYPASS-010",
                        severity="P2",
                        domain="Inline Bypass & Fail-Open",
                        target=hostname,
                        title="Off-path mirror ASG has limited blocking capability (no UDP/QUIC/QoS)",
                        detail=(
                            f"{hostname} is in `{mode}` mode while `asg_policy.blocking_enabled=true`. Mirror mode "
                            "cannot enforce bandwidth QoS or drop UDP/QUIC/encrypted flows reliably."
                        ),
                        recommendation="Use inline bridge (with Bypass) or gateway mode when full App/URL blocking and QoS are required.",
                    )
                )
        else:
            findings.append(
                Finding(
                    rule_id="BYPASS-011",
                    severity="P1",
                    domain="Inline Bypass & Fail-Open",
                    target=hostname,
                    title=f"Unrecognized deployment_mode '{mode}'",
                    detail=f"{hostname} declares `deployment_mode='{mode}'`, which cannot be classified as inline or off-path.",
                    recommendation="Use one of: inline_virtual_wire, inline_l2_bridge, inline_l3_gateway, off_path_mirror, tap_mirror.",
                )
            )

    return summaries


def audit_ips_rollout(spec: dict[str, Any], findings: list[Finding]) -> dict[str, Any]:
    ips = spec.get("ips_rollout") or {}
    enabled = bool(ips.get("enabled", False))
    if not enabled:
        return {"enabled": False}

    is_new = bool(ips.get("is_new_deployment", True))
    initial_mode = _norm_str(ips.get("initial_mode"), "unspecified")
    obs_days = int(ips.get("observation_days", 0) or 0)
    phase2_sevs = set(_norm_str_list(ips.get("phase2_block_severities", [])))
    gov = ips.get("exception_governance") or {}
    wl_proc = bool(gov.get("whitelist_process_defined", False))
    scoped_pref = bool(gov.get("scoped_exception_preferred", False))
    scanner_wl = bool(gov.get("vulnerability_scanner_whitelisted", False))
    sig_lic = bool(gov.get("signature_license_verified", False))

    if is_new and initial_mode not in {"detect", "alert", "observe", "alert_only"}:
        findings.append(
            Finding(
                rule_id="IPS-001",
                severity="P0",
                domain="Phased IPS Rollout",
                target="ips_rollout",
                title="New IPS deployment starts directly in Block mode (False-Positive Outage Risk)",
                detail=(
                    f"`is_new_deployment=true` with `initial_mode='{initial_mode}'`. Enabling immediate blocking "
                    "without baselining legacy ERP/OA, custom HTTP headers, and scanners frequently breaks business apps."
                ),
                recommendation=(
                    "Start Phase 1 in `detect` (Alert-Only / 观察模式) for 7–14 days, review top triggered signatures "
                    "against `isecurity.huawei.com/security/wiki/ips`, and whitelist false positives before blocking."
                ),
            )
        )

    if is_new and obs_days < 7:
        findings.append(
            Finding(
                rule_id="IPS-002",
                severity="P1",
                domain="Phased IPS Rollout",
                target="ips_rollout",
                title=f"IPS observation window too short ({obs_days} day(s) < 7-day minimum)",
                detail=(
                    f"Planned observation period is {obs_days} day(s). Less than 7 days misses weekly batch jobs, "
                    "scheduled scans, and peak weekday traffic patterns."
                ),
                recommendation="Set `observation_days` to 7–14 days (14 days recommended for complex enterprise/DC networks).",
            )
        )

    noisy_block = phase2_sevs.intersection({"low", "info", "informational", "medium"})
    if noisy_block:
        sev = "P1" if phase2_sevs.intersection({"low", "info", "informational"}) else "P2"
        findings.append(
            Finding(
                rule_id="IPS-003",
                severity=sev,
                domain="Phased IPS Rollout",
                target="ips_rollout",
                title=f"Phase 2 blocks low/medium/info IPS severities ({', '.join(sorted(noisy_block))})",
                detail=(
                    "Globally switching Medium/Low/Info IPS signatures to Block creates high false-positive rates on "
                    "non-standard internal protocols and web frameworks."
                ),
                recommendation=(
                    "Limit Phase 2 blocking to vetted `critical` and `high` signatures; keep `medium`/`low`/`info` "
                    "on `alert` unless a specific CVE signature is individually verified on `isecurity.huawei.com`."
                ),
            )
        )

    if not wl_proc or not scoped_pref:
        findings.append(
            Finding(
                rule_id="IPS-004",
                severity="P1",
                domain="Phased IPS Rollout",
                target="ips_rollout.exception_governance",
                title="Missing IPS false-positive exception / whitelist governance",
                detail=(
                    f"`whitelist_process_defined={wl_proc}`, `scoped_exception_preferred={scoped_pref}`. Without a "
                    "scoped exception workflow, operators tend to globally disable Critical CVE signatures during incidents."
                ),
                recommendation=(
                    "Define an IPS exception SOP: prefer source/destination IP scoped exceptions over global signature "
                    "disablement, and document approval + expiry review."
                ),
            )
        )

    if not scanner_wl:
        findings.append(
            Finding(
                rule_id="IPS-005",
                severity="P2",
                domain="Phased IPS Rollout",
                target="ips_rollout.exception_governance",
                title="Authorized vulnerability scanners not exempted/scoped",
                detail="Internal vulnerability scanners (Nessus/AWVS/SOC scanners) trigger massive IPS alert storms or auto-blocks if unwhitelisted.",
                recommendation="Create an explicit scoped exception or dedicated scan policy for authorized scanner source IPs.",
            )
        )

    if not sig_lic:
        findings.append(
            Finding(
                rule_id="IPS-006",
                severity="P2",
                domain="Phased IPS Rollout",
                target="ips_rollout.exception_governance",
                title="IPS signature update license not verified",
                detail="Without a valid IPS signature subscription license, the device cannot pull latest CVE signatures from Huawei Security Center.",
                recommendation="Verify IPS/AV/SA/URL update license BOMs via Info-Finder `license-control-items/query` and latest DB versions on `isecurity.huawei.com/security/home`.",
            )
        )

    return {
        "enabled": True,
        "is_new_deployment": is_new,
        "initial_mode": initial_mode,
        "observation_days": obs_days,
        "phase2_block_severities": sorted(phase2_sevs),
    }


def audit_asg_policy(spec: dict[str, Any], findings: list[Finding]) -> dict[str, Any]:
    asg = spec.get("asg_policy") or {}
    if not bool(asg.get("enabled", False)):
        return {"enabled": False}

    auth_methods = set(_norm_str_list(asg.get("auth_methods", [])))
    outbound_audit = bool(asg.get("outbound_file_audit_enabled", False))
    ssl_enabled = bool((spec.get("ssl_decryption") or {}).get("enabled", False))

    if not auth_methods or auth_methods == {"none"}:
        findings.append(
            Finding(
                rule_id="ASG-001",
                severity="P1",
                domain="ASG Auth & Policy",
                target="asg_policy.auth_methods",
                title="No user identity authentication configured (IP-only audit)",
                detail="ASG has no AD SSO, Portal, RADIUS, or IP-MAC binding configured; DHCP leases make IP-only behavior logs impossible to attribute to real users.",
                recommendation="Configure AD SSO for domain PCs, Portal/LDAP/RADIUS for BYOD/guests, and IP-MAC binding for servers/IoT/VIP endpoints.",
            )
        )

    if outbound_audit and not ssl_enabled:
        findings.append(
            Finding(
                rule_id="ASG-003",
                severity="INFO",
                domain="ASG Auth & Policy",
                target="asg_policy.outbound_file_audit_enabled",
                title="Outbound file audit enabled without SSL decryption (HTTPS payload blind spot)",
                detail="Plaintext HTTP/FTP/SMTP file transfers can be audited, but HTTPS webmail/cloud-drive uploads cannot be inspected at payload level without SSL decryption or endpoint DLP.",
                recommendation="Align expectations with stakeholders: either deploy compliant SSL decryption (with mandatory exemptions) or complement ASG with endpoint DLP.",
            )
        )

    return {
        "enabled": True,
        "auth_methods": sorted(auth_methods),
        "outbound_file_audit_enabled": outbound_audit,
        "blocking_enabled": bool(asg.get("blocking_enabled", False)),
    }


def audit_ssl_decryption(spec: dict[str, Any], findings: list[Finding]) -> dict[str, Any]:
    ssl_cfg = spec.get("ssl_decryption") or {}
    enabled = bool(ssl_cfg.get("enabled", False))
    if not enabled:
        findings.append(
            Finding(
                rule_id="SSL-000",
                severity="INFO",
                domain="SSL Decryption Compliance",
                target="ssl_decryption",
                title="SSL decryption disabled (using SNI/Certificate inspection only)",
                detail="HTTPS URL filtering relies on TLS SNI and server certificate CN/SAN without MITM re-signing. Lowest privacy/compatibility risk.",
                recommendation="Verify that SNI-based URL filtering satisfies audit requirements before considering full SSL decryption.",
            )
        )
        return {"enabled": False}

    exempt_cats = set(_norm_str_list(ssl_cfg.get("exempt_categories", [])))
    exempt_domains = ssl_cfg.get("exempt_domains") or []
    notice_signed = bool(ssl_cfg.get("employee_privacy_notice_signed", False))
    legal_hr = bool(ssl_cfg.get("legal_hr_approved", False))
    ca_method = _norm_str(ssl_cfg.get("ca_distribution_method"), "none")
    tput_verified = bool(ssl_cfg.get("ssl_throughput_verified", False))

    missing_cats: list[str] = []
    for key, (label, sev) in MANDATORY_SSL_EXEMPTIONS.items():
        if key not in exempt_cats:
            missing_cats.append(key)
            findings.append(
                Finding(
                    rule_id=f"SSL-EXEMPT-{key.upper()}",
                    severity=sev,
                    domain="SSL Decryption Compliance",
                    target="ssl_decryption.exempt_categories",
                    title=f"Missing mandatory SSL decryption exemption: {label}",
                    detail=(
                        f"SSL decryption is enabled, but `{key}` is absent from `exempt_categories`. Decrypting "
                        f"{label} traffic causes severe privacy/legal violations or breaks certificate-pinned applications."
                    ),
                    recommendation=(
                        f"Add `{key}` category and concrete domain rules (verified via `isecurity.huawei.com/security/wiki/url`) "
                        "to the ASG/NIP SSL Decryption Exemption Policy before enabling decryption."
                    ),
                )
            )

    if not exempt_domains:
        findings.append(
            Finding(
                rule_id="SSL-004",
                severity="P1",
                domain="SSL Decryption Compliance",
                target="ssl_decryption.exempt_domains",
                title="No explicit exempt_domains list declared alongside SSL categories",
                detail="Relying solely on built-in URL categories can miss domestic tax/bank/internal CA-pinned portals or vendor update servers.",
                recommendation="Maintain an explicit custom domain whitelist covering local banking/tax portals, OS/AV updates, and Huawei signature servers.",
            )
        )

    if not notice_signed or not legal_hr:
        findings.append(
            Finding(
                rule_id="SSL-005",
                severity="P0",
                domain="SSL Decryption Compliance",
                target="ssl_decryption",
                title="SSL MITM decryption lacks legal/HR approval or written employee privacy notice",
                detail=(
                    f"`employee_privacy_notice_signed={notice_signed}`, `legal_hr_approved={legal_hr}`. "
                    "Intercepting employee HTTPS traffic without explicit written notification and legal/HR authorization "
                    "violates PRC Personal Information Protection Law (PIPL) and corporate compliance."
                ),
                recommendation="Obtain formal Legal & HR sign-off and publish an acknowledged Acceptable Use / Network Audit Notice before enabling SSL decryption.",
            )
        )

    if ca_method in {"", "none", "manual_only"}:
        findings.append(
            Finding(
                rule_id="SSL-006",
                severity="P1",
                domain="SSL Decryption Compliance",
                target="ssl_decryption.ca_distribution_method",
                title="Enterprise CA certificate distribution not automated (AD GPO / MDM)",
                detail=f"`ca_distribution_method='{ca_method or 'none'}'`. Untrusted proxy CA certificates trigger browser security errors across endpoints.",
                recommendation="Deploy the ASG/NIP decryption Sub-CA certificate via AD GPO (Windows) and MDM (macOS/iOS/Android), and enable Firefox enterprise roots.",
            )
        )

    if not tput_verified:
        findings.append(
            Finding(
                rule_id="SSL-007",
                severity="P2",
                domain="SSL Decryption Compliance",
                target="ssl_decryption.ssl_throughput_verified",
                title="Appliance SSL/TLS decryption throughput penalty not verified",
                detail="Enabling TLS 1.2/1.3 decryption typically reduces effective DPI throughput by 40%–70% depending on hardware crypto acceleration.",
                recommendation="Check official TLS/SSL decryption throughput for each model in Info-Finder `speccenter/query` and scope decryption only to necessary user groups/URL categories.",
            )
        )

    return {
        "enabled": True,
        "exempt_categories": sorted(exempt_cats),
        "missing_mandatory_exemptions": missing_cats,
        "exempt_domain_count": len(exempt_domains),
        "employee_privacy_notice_signed": notice_signed,
        "legal_hr_approved": legal_hr,
        "ca_distribution_method": ca_method,
    }


def calculate_log_retention(spec: dict[str, Any], findings: list[Finding]) -> dict[str, Any]:
    cfg = spec.get("log_retention") or {}
    if not bool(cfg.get("enabled", True)):
        return {"enabled": False}

    user_count = max(0, int(cfg.get("user_count", 0) or 0))
    logs_per_user_day = max(0, int(cfg.get("avg_logs_per_user_per_day", 1500) or 0))
    avg_raw_bytes = max(64, int(cfg.get("avg_raw_log_bytes", 512) or 512))
    compression_ratio = float(cfg.get("compression_ratio", 0.25) or 0.25)
    if not (0.05 <= compression_ratio <= 1.0):
        compression_ratio = 0.25
    headroom_factor = float(cfg.get("headroom_factor", 1.30) or 1.30)
    if headroom_factor < 1.0:
        headroom_factor = 1.0
    retention_days = max(0, int(cfg.get("retention_days", 0) or 0))
    available_gb = cfg.get("available_storage_gb")
    external_log = bool(cfg.get("external_log_server", False))
    ntp_synced = bool(cfg.get("ntp_synced", False))

    daily_events = user_count * logs_per_user_day
    daily_raw_gb = (daily_events * avg_raw_bytes) / (1024 ** 3)
    daily_compressed_gb = daily_raw_gb * compression_ratio

    planned_raw_gb = daily_raw_gb * retention_days
    planned_compressed_gb = daily_compressed_gb * retention_days
    planned_recommended_gb = planned_compressed_gb * headroom_factor

    baseline_180_raw_gb = daily_raw_gb * 180
    baseline_180_compressed_gb = daily_compressed_gb * 180
    baseline_180_recommended_gb = baseline_180_compressed_gb * headroom_factor

    effective_required_gb = planned_recommended_gb
    if available_gb is not None:
        avail_val = float(available_gb)
        if avail_val < effective_required_gb:
            findings.append(
                Finding(
                    rule_id="LOG-002",
                    severity="P1",
                    domain="Project Log Retention",
                    target="log_retention.available_storage_gb",
                    title="Provisioned log storage insufficient for the selected retention period",
                    detail=(
                        f"Provisioned capacity is {avail_val:.1f} GB, below the calculated requirement of "
                        f"{effective_required_gb:.1f} GB ({effective_required_gb / 1024:.2f} TB) for "
                        f"{user_count} users × {logs_per_user_day} logs/user/day × {retention_days} days "
                        f"(compression={compression_ratio:.2f}, headroom={headroom_factor:.2f}x)."
                    ),
                    recommendation=(
                        f"Expand local disk or archive to Huawei LogCenter / external Syslog SIEM with >= "
                        f"{effective_required_gb:.1f} GB usable space."
                    ),
                )
            )

    if not external_log and user_count >= 500:
        findings.append(
            Finding(
                rule_id="LOG-003",
                severity="P2",
                domain="Project Log Retention",
                target="log_retention.external_log_server",
                title="Relying solely on local appliance disk for >=500 users",
                detail=(
                    f"{user_count} users generate ~{daily_compressed_gb:.2f} GB/day compressed logs. Local-only storage "
                    "risks audit log loss during appliance hardware failure or RMA."
                ),
                recommendation="Stream behavior & IPS logs in real time to Huawei LogCenter, SecoManager, or a dedicated Syslog/SIEM server.",
            )
        )

    if not ntp_synced:
        findings.append(
            Finding(
                rule_id="LOG-004",
                severity="P2",
                domain="Project Log Retention",
                target="log_retention.ntp_synced",
                title="NTP clock synchronization not confirmed for audit logs",
                detail="Unsynchronized timestamps prevent correlating ASG user sessions with DHCP, AD, firewall, and NIP/IPS alerts during forensics.",
                recommendation="Configure unified internal NTP servers across ASG, NIP/IPS, AD DC, DHCP, and LogCenter.",
            )
        )

    return {
        "enabled": True,
        "user_count": user_count,
        "avg_logs_per_user_per_day": logs_per_user_day,
        "avg_raw_log_bytes": avg_raw_bytes,
        "compression_ratio": compression_ratio,
        "headroom_factor": headroom_factor,
        "retention_days": retention_days,
        "available_storage_gb": available_gb,
        "external_log_server": external_log,
        "daily_events": daily_events,
        "daily_raw_gb": round(daily_raw_gb, 3),
        "daily_compressed_gb": round(daily_compressed_gb, 3),
        "planned_raw_gb": round(planned_raw_gb, 2),
        "planned_raw_tb": round(planned_raw_gb / 1024.0, 3),
        "planned_compressed_gb": round(planned_compressed_gb, 2),
        "planned_compressed_tb": round(planned_compressed_gb / 1024.0, 3),
        "planned_recommended_gb": round(planned_recommended_gb, 2),
        "planned_recommended_tb": round(planned_recommended_gb / 1024.0, 3),
        "baseline_180_raw_gb": round(baseline_180_raw_gb, 2),
        "baseline_180_raw_tb": round(baseline_180_raw_gb / 1024.0, 3),
        "baseline_180_compressed_gb": round(baseline_180_compressed_gb, 2),
        "baseline_180_compressed_tb": round(baseline_180_compressed_gb / 1024.0, 3),
        "baseline_180_recommended_gb": round(baseline_180_recommended_gb, 2),
        "baseline_180_recommended_tb": round(baseline_180_recommended_gb / 1024.0, 3),
    }


def build_lookup_queue(spec: dict[str, Any]) -> dict[str, Any]:
    lq = spec.get("lookup_queue") or {}
    ips_queries = [str(x).strip() for x in (lq.get("ips_queries") or []) if str(x).strip()]
    app_queries = [str(x).strip() for x in (lq.get("app_queries") or []) if str(x).strip()]
    url_queries = [str(x).strip() for x in (lq.get("url_queries") or []) if str(x).strip()]
    models: list[str] = []
    for dev in spec.get("devices") or []:
        if isinstance(dev, dict) and dev.get("model"):
            m = str(dev["model"]).strip()
            if m and m not in models:
                models.append(m)
    for m in lq.get("extra_models") or []:
        ms = str(m).strip()
        if ms and ms not in models:
            models.append(ms)

    return {
        "isecurity_home": {
            "url": "https://isecurity.huawei.com/security/home",
            "purpose": "Verify latest Huawei IPS / SA / URL / AV signature database release versions & dates",
        },
        "isecurity_ips_wiki": {
            "url": "https://isecurity.huawei.com/security/wiki/ips",
            "queries": ips_queries,
            "purpose": "Verify CVE / Signature ID, severity, default action, target OS/protocol, and false-positive impact before blocking",
        },
        "isecurity_app_wiki": {
            "url": "https://isecurity.huawei.com/security/wiki/application",
            "queries": app_queries,
            "purpose": "Verify exact Huawei SA application names, categories, protocols, and risk levels for ASG/IPS rules",
        },
        "isecurity_url_wiki": {
            "url": "https://isecurity.huawei.com/security/wiki/url",
            "queries": url_queries,
            "purpose": "Verify Huawei URL category classifications and mis-classification appeal requirements",
        },
        "infofinder_tools": {
            "base_url": "https://info.support.huawei.com/info-finder/vue/zh/enterprise/index",
            "models": models,
            "sub_tools": [
                "speccenter/query (real IPS/SSL throughput, concurrent sessions, max users)",
                "hardwarecenter (optical/electrical Bypass cards, transceivers, PSU, heat)",
                "license-control-items/query (IPS/SA/URL/AV signature update license BOMs)",
                "commands / alarms / logs (exact VRP/NIP/ASG Bypass & DPI CLI syntax)",
            ],
        },
    }


def render_markdown(report: dict[str, Any]) -> str:
    lines: list[str] = []
    meta = report["meta"]
    counts = report["summary"]["counts"]
    verdict = report["summary"]["verdict"]

    lines.append(f"# Huawei NIP/IPS & ASG DPI Engineering Audit Report — {meta['project_name']}")
    lines.append("")
    lines.append(f"- **Generated (UTC)**: `{meta['generated_at_utc']}`")
    lines.append(f"- **Environment**: `{meta['environment']}`")
    lines.append(f"- **Overall Gate Verdict**: **{verdict}**")
    lines.append(
        f"- **Findings Breakdown**: `P0={counts['P0']}` | `P1={counts['P1']}` | `P2={counts['P2']}` | `INFO={counts['INFO']}`"
    )
    lines.append("")

    # 1. Findings Table
    lines.append("## 1. Prioritized Risk & Compliance Findings")
    lines.append("")
    findings = report["findings"]
    if not findings:
        lines.append("> No findings from the configured bypass, IPS, TLS policy and project retention checks.")
    else:
        lines.append("| Severity | Rule ID | Domain | Target | Finding | Recommended Action |")
        lines.append("| --- | --- | --- | --- | --- | --- |")
        for f in findings:
            lines.append(
                f"| **{f['severity']}** | `{f['rule_id']}` | {f['domain']} | `{f['target']}` | "
                f"**{f['title']}** — {f['detail']} | {f['recommendation']} |"
            )
    lines.append("")

    # 2. Device & Bypass Summary
    lines.append("## 2. Device Inventory & Hardware Bypass Matrix")
    lines.append("")
    devs = report["devices"]
    if devs:
        lines.append("| Hostname | Role | Model | Deployment Mode | HA Mode | Dual PSU | Hardware Bypass | Bypass Triggers |")
        lines.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
        for d in devs:
            trig = ", ".join(d["bypass_triggers"]) if d["bypass_triggers"] else "*(none)*"
            lines.append(
                f"| `{d['hostname']}` | `{d['role']}` | `{d['model']}` | `{d['deployment_mode']}` | "
                f"`{d['ha_mode']}` | `{'Yes' if d['dual_psu'] else 'No'}` | `{d['hardware_bypass_card']}` | {trig} |"
            )
    else:
        lines.append("*No devices declared in spec.*")
    lines.append("")

    # 3. Log Storage Calculation
    lr = report["log_retention"]
    lines.append("## 3. Project Log Storage Calculation")
    lines.append("")
    if lr.get("enabled"):
        lines.append("| Metric | Value |")
        lines.append("| --- | --- |")
        lines.append(f"| Active Users | `{lr['user_count']:,}` |")
        lines.append(f"| Avg Logs / User / Day | `{lr['avg_logs_per_user_per_day']:,}` ({lr['avg_raw_log_bytes']} B/log raw) |")
        lines.append(f"| Daily Log Events | `{lr['daily_events']:,}` |")
        lines.append(f"| Daily Raw / Compressed Volume | `{lr['daily_raw_gb']:.2f} GB/day` raw / `{lr['daily_compressed_gb']:.2f} GB/day` compressed (ratio `{lr['compression_ratio']:.2f}`) |")
        lines.append(
            f"| Planned Retention (`{lr['retention_days']} days`) | "
            f"Raw `{lr['planned_raw_gb']:.1f} GB` (`{lr['planned_raw_tb']:.2f} TB`) / "
            f"Compressed `{lr['planned_compressed_gb']:.1f} GB` (`{lr['planned_compressed_tb']:.2f} TB`) / "
            f"**Recommended ({lr['headroom_factor']:.2f}x)**: `{lr['planned_recommended_gb']:.1f} GB` (`{lr['planned_recommended_tb']:.2f} TB`) |"
        )
        lines.append(
            f"| Capacity comparison (`180 days`) | "
            f"Raw `{lr['baseline_180_raw_gb']:.1f} GB` (`{lr['baseline_180_raw_tb']:.2f} TB`) / "
            f"Compressed `{lr['baseline_180_compressed_gb']:.1f} GB` (`{lr['baseline_180_compressed_tb']:.2f} TB`) / "
            f"**With headroom ({lr['headroom_factor']:.2f}x)**: `{lr['baseline_180_recommended_gb']:.1f} GB` (`{lr['baseline_180_recommended_tb']:.2f} TB`) |"
        )
        avail = f"{lr['available_storage_gb']} GB" if lr.get("available_storage_gb") is not None else "*(not specified)*"
        lines.append(f"| Provisioned Capacity / External Log Server | `{avail}` / `{'Yes' if lr['external_log_server'] else 'No'}` |")
    else:
        lines.append("*Log retention sizing disabled in spec.*")
    lines.append("")

    # 4. Live Official Verification Queue
    lq = report["lookup_queue"]
    lines.append("## 4. Live Official Verification Queue (`ego-browser`)")
    lines.append("")
    lines.append("Run these live lookups via **`ego-browser`** (call `await task.handOff()` if Huawei WAF/CAPTCHA or Uniportal login appears):")
    lines.append("")
    lines.append(f"1. **Latest Signature Baseline (`isecurity.huawei.com/security/home`)**: {lq['isecurity_home']['url']}")
    ips_q = ", ".join(f"`{q}`" for q in lq["isecurity_ips_wiki"]["queries"]) or "*(add target CVEs / Signature IDs)*"
    lines.append(f"2. **IPS Encyclopedia (`wiki/ips`)**: {lq['isecurity_ips_wiki']['url']} — Queries: {ips_q}")
    app_q = ", ".join(f"`{q}`" for q in lq["isecurity_app_wiki"]["queries"]) or "*(add target SA app names)*"
    lines.append(f"3. **SA Application Encyclopedia (`wiki/application`)**: {lq['isecurity_app_wiki']['url']} — Queries: {app_q}")
    url_q = ", ".join(f"`{q}`" for q in lq["isecurity_url_wiki"]["queries"]) or "*(add target domains/URLs)*"
    lines.append(f"4. **URL Category Encyclopedia (`wiki/url`)**: {lq['isecurity_url_wiki']['url']} — Queries: {url_q}")
    mod_q = ", ".join(f"`{m}`" for m in lq["infofinder_tools"]["models"]) or "*(add exact NIP/IPS/ASG models)*"
    lines.append(
        f"5. **Info-Finder (`info.support.huawei.com`)**: {lq['infofinder_tools']['base_url']} — Models: {mod_q}"
    )
    for st in lq["infofinder_tools"]["sub_tools"]:
        lines.append(f"   - `{st}`")
    lines.append("")

    return "\n".join(lines)


def evaluate_spec(spec: dict[str, Any]) -> dict[str, Any]:
    findings: list[Finding] = []
    dev_summaries = audit_devices_and_bypass(spec, findings)
    ips_summary = audit_ips_rollout(spec, findings)
    asg_summary = audit_asg_policy(spec, findings)
    ssl_summary = audit_ssl_decryption(spec, findings)
    log_summary = calculate_log_retention(spec, findings)
    lookup_queue = build_lookup_queue(spec)

    findings.sort(key=lambda f: (SEVERITY_ORDER.get(f.severity, 9), f.rule_id))
    counts = {"P0": 0, "P1": 0, "P2": 0, "INFO": 0}
    for f in findings:
        counts[f.severity] = counts.get(f.severity, 0) + 1

    if counts["P0"] > 0:
        verdict = "BLOCKED (P0 outage/compliance blockers must be resolved before deployment)"
    elif counts["P1"] > 0:
        verdict = "CONDITIONAL PASS (Resolve P1 high-risk items prior to cutover)"
    elif counts["P2"] > 0:
        verdict = "PASS WITH ADVISORIES (Review P2 engineering recommendations)"
    else:
        verdict = "PASS (No findings from the configured engineering checks)"

    return {
        "meta": {
            "project_name": str(spec.get("project_name") or "Unnamed-DPI-Project"),
            "environment": str(spec.get("environment") or "production"),
            "generated_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        },
        "summary": {
            "verdict": verdict,
            "counts": counts,
        },
        "devices": dev_summaries,
        "ips_rollout": ips_summary,
        "asg_policy": asg_summary,
        "ssl_decryption": ssl_summary,
        "log_retention": log_summary,
        "findings": [asdict(f) for f in findings],
        "lookup_queue": lookup_queue,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic Huawei NIP/IPS & ASG Bypass, IPS Rollout, TLS Policy & Log Storage Helper."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--init-spec",
        metavar="OUT_JSON",
        help="Write a starter DPI deployment spec JSON template to OUT_JSON and exit.",
    )
    group.add_argument(
        "--spec",
        metavar="SPEC_JSON",
        help="Path to the input DPI deployment spec JSON file.",
    )
    parser.add_argument(
        "-o",
        "--output",
        metavar="OUT_MD",
        help="Write the Markdown audit report to OUT_MD (defaults to stdout unless --json stdout is requested).",
    )
    parser.add_argument(
        "--json",
        nargs="?",
        const="-",
        default=None,
        metavar="OUT_JSON",
        help="Emit structured JSON report. Provide a file path to save JSON, or omit path to print JSON to stdout.",
    )
    parser.add_argument(
        "--fail-on-p0",
        action="store_true",
        help="Exit with code 2 if any P0 blocker finding is detected.",
    )
    args = parser.parse_args(argv)

    if args.init_spec:
        out_path = pathlib.Path(args.init_spec).expanduser().resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("x", encoding="utf-8") as report_file:
            report_file.write(json.dumps(STARTER_SPEC, indent=2, ensure_ascii=False) + "\n")
        print(f"Starter spec written to: {out_path}")
        return 0

    spec_path = pathlib.Path(args.spec).expanduser().resolve()
    if not spec_path.is_file():
        print(f"Error: spec file not found: {spec_path}", file=sys.stderr)
        return 1

    try:
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
        if not isinstance(spec, dict):
            raise ValueError("Root JSON value must be an object.")
    except Exception as exc:  # noqa: BLE001
        print(f"Error parsing spec JSON '{spec_path}': {exc}", file=sys.stderr)
        return 1

    report = evaluate_spec(spec)
    md_text = render_markdown(report)

    if args.output:
        md_path = pathlib.Path(args.output).expanduser().resolve()
        md_path.parent.mkdir(parents=True, exist_ok=True)
        with md_path.open("x", encoding="utf-8") as report_file:
            report_file.write(md_text)

    if args.json is not None:
        json_text = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
        if args.json == "-":
            if args.output:
                print(json_text, end="")
            else:
                print(json_text, end="")
        else:
            json_path = pathlib.Path(args.json).expanduser().resolve()
            json_path.parent.mkdir(parents=True, exist_ok=True)
            with json_path.open("x", encoding="utf-8") as report_file:
                report_file.write(json_text)
            if not args.output:
                print(md_text)
    elif not args.output:
        print(md_text)

    if args.fail_on_p0 and report["summary"]["counts"]["P0"] > 0:
        return 2
    return 0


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
