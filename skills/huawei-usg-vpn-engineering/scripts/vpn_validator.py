#!/usr/bin/env python3
"""Deterministic Huawei USG VPN parameter validator, sanitized CLI generator, and .cfg auditor.

Zero external dependencies (Python 3.8+ standard library only).

Modes:
  1. --validate <spec.json>     Validate bilateral IKEv1/IKEv2 + IPsec parameters, crypto strength,
                                proxy-ID symmetry, NAT exemption, MTU/TCP-MSS, and HRP+IPsec HA.
  2. --generate-cli <spec.json> Generate sanitized Huawei USG CLI draft (route-based or policy-based)
                                with <SET_STRONG_PSK> placeholder, required security-policy/no-nat,
                                and side-by-side multi-vendor peer alignment table.
  3. --audit-cfg <usg.cfg>      Audit an existing Huawei USG .cfg for weak IKE/IPsec crypto, missing
                                NAT-T/DPD, missing local<->untrust UDP 500/4500/ESP rules, missing
                                NAT exemption, HRP+IPsec risks, and SSL-VPN hygiene.
  4. --print-schema             Print canonical JSON spec example for --validate / --generate-cli.
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import pathlib
import re
import sys
from dataclasses import asdict, dataclass
from typing import Any


WEAK_ENC_P0 = {"des", "des-cbc", "null", "rc4"}
WEAK_ENC_P1 = {"3des", "3des-cbc", "triple-des"}
AEAD_ENC = {"aes-gcm-128", "aes-gcm-192", "aes-gcm-256", "aes-128-gcm", "aes-192-gcm", "aes-256-gcm"}
STRONG_ENC = {"aes-128", "aes-192", "aes-256", "aes-cbc-128", "aes-cbc-192", "aes-cbc-256", "sm4"} | AEAD_ENC

WEAK_HASH_P0 = {"md5", "hmac-md5", "md5-96", "null", "none"}
WEAK_HASH_P1 = {"sha1", "sha-1", "sha", "hmac-sha1", "sha1-96"}
STRONG_HASH = {
    "sha2-256",
    "sha256",
    "hmac-sha2-256",
    "sha2-384",
    "sha384",
    "hmac-sha2-384",
    "sha2-512",
    "sha512",
    "hmac-sha2-512",
    "sm3",
}

WEAK_DH_P0 = {"group1", "group2", "dh1", "dh2", "1", "2", "modp768", "modp1024"}
WEAK_DH_P1 = {"group5", "dh5", "5", "modp1536"}
STRONG_DH = {
    "group14",
    "group15",
    "group16",
    "group18",
    "group19",
    "group20",
    "group21",
    "dh14",
    "dh15",
    "dh16",
    "dh18",
    "dh19",
    "dh20",
    "dh21",
    "14",
    "15",
    "16",
    "18",
    "19",
    "20",
    "21",
}

VENDOR_NOTES: dict[str, list[str]] = {
    "cisco-asa": [
        "Cisco ASA/FTD defaults to 4608000 KB IPsec lifetime vs Huawei 1843200 KB; align traffic lifetime or disable KB-based rekey on both ends.",
        "Cisco ASA policy-based IPsec creates one Child SA per ACL ACE; ensure Huawei ACL rules mirror Cisco crypto ACL subnets 1:1.",
        "On Cisco ASA IKEv2, explicitly verify PRF matches Huawei `prf` (default SHA2-256).",
    ],
    "fortinet": [
        "FortiGate defaults to route-based IPsec with 0.0.0.0/0 selectors; pair with Huawei Route-Based (`interface Tunnel` + `ipsec profile`) or configure explicit FortiGate Phase 2 quick-mode selectors.",
        "Align DPD mode: FortiGate `dpd on-idle` vs Huawei `dpd type periodic`.",
        "Verify FortiGate `net-device enable` when running dynamic routing (BGP/OSPF) over IPsec tunnels.",
    ],
    "paloalto": [
        "Palo Alto PAN-OS is strictly route-based (`tunnel.X`); prefer Huawei `interface Tunnel` + `ipsec profile` (only add PAN-OS Proxy IDs if interoperating with Huawei policy-based IPsec).",
        "PAN-OS defaults to IKEv1/v2 passive/auto responder behavior; confirm `exchange-mode` and DH/PFS match exactly.",
    ],
    "h3c": [
        "H3C Comware V7 uses `ike keychain` + `ike profile` + `ipsec transform-set`; ensure H3C `match remote identity address` matches Huawei `local-id`.",
        "Verify H3C `dpd` interval and PFS group (`pfs dh-group14`) match Huawei `ipsec policy/profile`.",
    ],
    "hillstone": [
        "Hillstone StoneOS (`isakmp peer` + `tunnel ipsec`) requires matching `auto-connect` / `dpd` and explicit proxy-IDs in policy mode.",
        "Check StoneOS `interface tunnelX` MTU & `tcp-mss` alignment with Huawei USG.",
    ],
    "sangfor": [
        "Sangfor AF/NGAF IPsec UI defaults to IKEv1 or vendor-specific presets; switch explicitly to standard IKEv2 + AES-256 + SHA2-256 + DH14.",
        "Confirm Sangfor outbound SNAT exclusion rules are placed above default internet SNAT.",
    ],
    "strongswan": [
        "Linux strongSwan (`swanctl.conf` / `ipsec.conf`): set `mobike = no` to prevent unexpected IKEv2 MOBIKE address-update incompatibility with Huawei USG.",
        "Map exact cipher notation: Huawei `aes-256` + `sha2-256` + `group14` -> strongSwan `aes256-sha256-modp2048` (add explicit `prfsha256` if needed).",
    ],
    "aws": [
        "AWS Site-to-Site VPN provides 2 redundant tunnels with `169.254.x.x/30` link-local tunnel IPs and BGP (recommended) or static routing; MUST use Huawei Route-Based (`interface Tunnel` + `ipsec profile`).",
        "AWS supports a single SA pair per tunnel (`0.0.0.0/0` selector in route-based mode); set `mtu 1400`, `tcp-mss 1360`, and DPD 10s / 3 retries.",
    ],
    "aliyun": [
        "Aliyun VPN Gateway: for route-based mode (`路由模式`), pair with Huawei `interface Tunnel` + `ipsec profile` (`0.0.0.0/0` selectors); for policy-based mode (`策略模式`), match exact CIDR pairs.",
        "Confirm Aliyun IKEv2 `LocalId`/`RemoteId` matches Huawei `remote-id`/`local-id` (critical when USG sits behind NAT).",
    ],
    "huaweicloud": [
        "Huawei Cloud Enterprise VPN supports dual-AZ Active-Active / Active-Standby gateways with BGP over IPsec; use Huawei USG Route-Based `Tunnel` interfaces with `bgp` and `bfd` or fast DPD.",
    ],
    "huawei-usg": [
        "Huawei USG-to-USG: verify both ends run compatible V600R007 vs V600R022/R023 IKEv2 defaults (`integrity-algorithm` vs `authentication-algorithm`).",
    ],
}


@dataclass
class Finding:
    severity: str  # P0, P1, P2, P3
    code: str
    category: str
    message: str
    remediation: str
    line: int | None = None
    evidence: str | None = None


def norm_token(value: Any) -> str:
    if value is None:
        return ""
    return re.sub(r"[\s_]+", "-", str(value).strip().lower())


def norm_dh(value: Any) -> str:
    t = norm_token(value)
    if not t or t in {"none", "off", "disabled", "false"}:
        return "none"
    m = re.match(r"^(?:dh-?group|dh|group|modp-?)?(\d+)$", t)
    if m:
        num = m.group(1)
        modp_map = {"768": "1", "1024": "2", "1536": "5", "2048": "14", "3072": "15", "4096": "16", "8192": "18"}
        num = modp_map.get(num, num)
        return f"group{num}"
    if t.startswith("ecp"):
        ecp_map = {"ecp256": "group19", "ecp384": "group20", "ecp521": "group21"}
        return ecp_map.get(t.replace("-", ""), t)
    return t


def norm_enc(value: Any) -> str:
    t = norm_token(value)
    aliases = {
        "aes128": "aes-128",
        "aes-cbc-128": "aes-128",
        "aes192": "aes-192",
        "aes-cbc-192": "aes-192",
        "aes256": "aes-256",
        "aes-cbc-256": "aes-256",
        "aes-128-gcm": "aes-gcm-128",
        "aes128-gcm": "aes-gcm-128",
        "aes-192-gcm": "aes-gcm-192",
        "aes-256-gcm": "aes-gcm-256",
        "aes256-gcm": "aes-gcm-256",
        "triple-des": "3des",
        "3des-cbc": "3des",
        "des-cbc": "des",
    }
    return aliases.get(t, t)


def norm_hash(value: Any) -> str:
    t = norm_token(value)
    aliases = {
        "sha256": "sha2-256",
        "hmac-sha2-256": "sha2-256",
        "hmac-sha256": "sha2-256",
        "sha-256": "sha2-256",
        "sha384": "sha2-384",
        "hmac-sha2-384": "sha2-384",
        "sha-384": "sha2-384",
        "sha512": "sha2-512",
        "hmac-sha2-512": "sha2-512",
        "sha-512": "sha2-512",
        "sha-1": "sha1",
        "sha": "sha1",
        "hmac-sha1": "sha1",
        "sha1-96": "sha1",
        "hmac-md5": "md5",
        "md5-96": "md5",
        "none": "none",
        "null": "none",
    }
    return aliases.get(t, t)


def sanitize_slug(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", text.strip()).strip("_")
    return slug[:24] or "peer1"


def parse_cidrs(items: list[str], label: str, findings: list[Finding]) -> list[ipaddress.IPv4Network]:
    nets: list[ipaddress.IPv4Network] = []
    for raw in items:
        try:
            net = ipaddress.ip_network(str(raw).strip(), strict=False)
            if isinstance(net, ipaddress.IPv4Network):
                nets.append(net)
        except ValueError:
            findings.append(
                Finding(
                    "P0",
                    "CIDR-INVALID",
                    "Addressing",
                    f"Invalid CIDR '{raw}' in {label}.",
                    "Fix the subnet notation to valid IPv4 CIDR (e.g., 192.0.2.0/26).",
                )
            )
    return nets


def is_placeholder_secret(val: Any) -> bool:
    if val is None:
        return True
    s = str(val).strip()
    if not s:
        return True
    if (s.startswith("<") and s.endswith(">")) or s.upper() in {"REDACTED", "PLACEHOLDER", "TBD", "CHANGEME"}:
        return True
    return False


def validate_spec(spec: dict[str, Any]) -> tuple[list[Finding], dict[str, Any]]:
    findings: list[Finding] = []
    mode = norm_token(spec.get("mode", "route-based"))
    if mode not in {"route-based", "policy-based"}:
        findings.append(
            Finding(
                "P0",
                "MODE-INVALID",
                "Architecture",
                f"Unsupported VPN mode '{mode}'.",
                "Set mode to 'route-based' (recommended) or 'policy-based'.",
            )
        )

    local = spec.get("local") or {}
    remote = spec.get("remote") or {}
    net_cfg = spec.get("network") or {}
    hrp_cfg = spec.get("hrp") or {}
    vendor = norm_token(spec.get("remote_vendor", "other"))

    l_ike = local.get("ike") or {}
    r_ike = remote.get("ike") or {}
    l_ipsec = local.get("ipsec") or {}
    r_ipsec = remote.get("ipsec") or {}

    # 1. Secret hygiene check
    for side_name, side_ike in (("local", l_ike), ("remote", r_ike)):
        for secret_key in ("psk", "pre_shared_key", "psk_placeholder"):
            if secret_key in side_ike and not is_placeholder_secret(side_ike[secret_key]):
                findings.append(
                    Finding(
                        "P0",
                        "SECRET-EXPOSED",
                        "Security",
                        f"Plaintext PSK detected in {side_name}.ike.{secret_key}. Never store live secrets in JSON specs or Git.",
                        "Replace with '<SET_STRONG_PSK>' and rotate the exposed key before deployment.",
                    )
                )

    # 2. IKE version & mode
    l_ver = norm_token(l_ike.get("version", "ikev2"))
    r_ver = norm_token(r_ike.get("version", l_ver))
    if l_ver != r_ver:
        findings.append(
            Finding(
                "P0",
                "IKE-VER-MISMATCH",
                "Phase1-IKE",
                f"IKE version mismatch: local={l_ver} vs remote={r_ver}.",
                "Align both peers to IKEv2 (preferred) or IKEv1.",
            )
        )
    if l_ver == "ikev1" or r_ver == "ikev1":
        findings.append(
            Finding(
                "P2",
                "IKE-V1-LEGACY",
                "Phase1-IKE",
                "IKEv1 is legacy; prefer IKEv2 unless peer hardware strictly lacks IKEv2 support.",
                "Upgrade both peers to IKEv2 for faster convergence, native NAT-T, and better DoS resistance.",
            )
        )
        l_ex = norm_token(l_ike.get("exchange_mode", "main"))
        r_ex = norm_token(r_ike.get("exchange_mode", l_ex))
        if l_ex != r_ex:
            findings.append(
                Finding(
                    "P0",
                    "IKEV1-MODE-MISMATCH",
                    "Phase1-IKE",
                    f"IKEv1 exchange mode mismatch: local={l_ex} vs remote={r_ex}.",
                    "Align both sides to 'main' mode (or 'aggressive' only if dynamic IP peer requires it).",
                )
            )
        if ("aggressive" in (l_ex, r_ex)) and norm_token(l_ike.get("auth_method", "pre-share")) == "pre-share":
            findings.append(
                Finding(
                    "P1",
                    "IKEV1-AGGRESSIVE-PSK",
                    "Crypto",
                    "IKEv1 Aggressive Mode with Pre-Shared Key exposes PSK hash to offline brute-force attacks.",
                    "Switch to IKEv2 (strongly recommended) or IKEv1 Main Mode with strong >=24-char PSK or certificates.",
                )
            )

    # 3. IKE auth method
    l_authm = norm_token(l_ike.get("auth_method", "pre-share"))
    r_authm = norm_token(r_ike.get("auth_method", l_authm))
    if l_authm != r_authm:
        findings.append(
            Finding(
                "P0",
                "IKE-AUTH-MISMATCH",
                "Phase1-IKE",
                f"IKE authentication method mismatch: local={l_authm} vs remote={r_authm}.",
                "Configure matching authentication methods (e.g., pre-share or rsa-signature/ecdsa) on both peers.",
            )
        )

    # 4. IKE Crypto (Encryption, Integrity, PRF, DH)
    l_ike_enc = norm_enc(l_ike.get("encryption", "aes-256"))
    r_ike_enc = norm_enc(r_ike.get("encryption", l_ike_enc))
    if l_ike_enc != r_ike_enc:
        findings.append(
            Finding(
                "P0",
                "IKE-ENC-MISMATCH",
                "Phase1-IKE",
                f"IKE encryption mismatch: local={l_ike_enc} vs remote={r_ike_enc}.",
                "Align both ends to AES-256 or AES-128 (or AES-GCM-256).",
            )
        )
    for side, enc in (("local", l_ike_enc), ("remote", r_ike_enc)):
        if enc in WEAK_ENC_P0:
            findings.append(
                Finding(
                    "P0",
                    "IKE-ENC-WEAK-CRITICAL",
                    "Crypto",
                    f"Critically weak IKE encryption '{enc}' on {side}.",
                    "Replace immediately with aes-256 or aes-128 (or aes-gcm-256).",
                )
            )
        elif enc in WEAK_ENC_P1:
            findings.append(
                Finding(
                    "P1",
                    "IKE-ENC-WEAK",
                    "Crypto",
                    f"Deprecated IKE encryption '{enc}' on {side} (vulnerable to Sweet32).",
                    "Upgrade to aes-256 or aes-128.",
                )
            )

    l_ike_hash = norm_hash(l_ike.get("integrity", l_ike.get("authentication", "sha2-256")))
    r_ike_hash = norm_hash(r_ike.get("integrity", r_ike.get("authentication", l_ike_hash)))
    if l_ike_enc not in AEAD_ENC or r_ike_enc not in AEAD_ENC:
        if l_ike_hash != r_ike_hash:
            findings.append(
                Finding(
                    "P0",
                    "IKE-HASH-MISMATCH",
                    "Phase1-IKE",
                    f"IKE integrity/hash mismatch: local={l_ike_hash} vs remote={r_ike_hash}.",
                    "Align both ends to sha2-256 (or sha2-384 / sha2-512).",
                )
            )
        for side, hsh in (("local", l_ike_hash), ("remote", r_ike_hash)):
            if hsh in WEAK_HASH_P0:
                findings.append(
                    Finding(
                        "P0",
                        "IKE-HASH-WEAK-CRITICAL",
                        "Crypto",
                        f"Critically weak IKE integrity algorithm '{hsh}' on {side}.",
                        "Upgrade to sha2-256 or sha2-384.",
                    )
                )
            elif hsh in WEAK_HASH_P1:
                findings.append(
                    Finding(
                        "P1",
                        "IKE-HASH-WEAK",
                        "Crypto",
                        f"Deprecated IKE integrity algorithm '{hsh}' on {side}.",
                        "Upgrade from SHA1 to sha2-256.",
                    )
                )

    if l_ver == "ikev2":
        l_prf = norm_hash(l_ike.get("prf", l_ike_hash if l_ike_hash != "none" else "sha2-256"))
        r_prf = norm_hash(r_ike.get("prf", r_ike_hash if r_ike_hash != "none" else l_prf))
        if l_prf != r_prf:
            findings.append(
                Finding(
                    "P0",
                    "IKEV2-PRF-MISMATCH",
                    "Phase1-IKE",
                    f"IKEv2 PRF mismatch: local={l_prf} vs remote={r_prf}.",
                    "Align IKEv2 PRF on both peers (e.g., hmac-sha2-256).",
                )
            )
        if l_prf in WEAK_HASH_P0 | WEAK_HASH_P1:
            findings.append(
                Finding(
                    "P1",
                    "IKEV2-PRF-WEAK",
                    "Crypto",
                    f"Weak IKEv2 PRF '{l_prf}'.",
                    "Use sha2-256 or sha2-384 for IKEv2 PRF.",
                )
            )

    l_dh = norm_dh(l_ike.get("dh_group", "group14"))
    r_dh = norm_dh(r_ike.get("dh_group", l_dh))
    if l_dh != r_dh:
        findings.append(
            Finding(
                "P0",
                "IKE-DH-MISMATCH",
                "Phase1-IKE",
                f"IKE DH group mismatch: local={l_dh} vs remote={r_dh}.",
                "Configure identical DH groups (group14 or group19/20 ECDH) on both peers.",
            )
        )
    for side, dh in (("local", l_dh), ("remote", r_dh)):
        if dh in WEAK_DH_P0:
            findings.append(
                Finding(
                    "P0",
                    "IKE-DH-WEAK-CRITICAL",
                    "Crypto",
                    f"Critically weak IKE DH group '{dh}' on {side} (<=1024-bit MODP).",
                    "Upgrade to at least group14 (2048-bit) or group19/20 (ECDH).",
                )
            )
        elif dh in WEAK_DH_P1:
            findings.append(
                Finding(
                    "P1",
                    "IKE-DH-WEAK",
                    "Crypto",
                    f"Weak IKE DH group '{dh}' on {side} (1536-bit MODP).",
                    "Upgrade to group14 or group19/20.",
                )
            )

    # IKE SA lifetime
    l_ike_life = int(l_ike.get("lifetime_sec", 86400))
    r_ike_life = int(r_ike.get("lifetime_sec", l_ike_life))
    if l_ike_life != r_ike_life:
        findings.append(
            Finding(
                "P2",
                "IKE-LIFETIME-DIFF",
                "Phase1-IKE",
                f"IKE SA lifetime differs: local={l_ike_life}s vs remote={r_ike_life}s (IKEv2 allows asymmetric rekey, IKEv1 negotiates minimum).",
                "Align both peers to 28800s or 86400s to avoid frequent/unexpected rekey collisions.",
            )
        )
    if l_ike_life < 1800 or l_ike_life > 86400:
        findings.append(
            Finding(
                "P2",
                "IKE-LIFETIME-BOUNDS",
                "Phase1-IKE",
                f"Local IKE SA lifetime ({l_ike_life}s) outside typical engineering range (3600s–86400s).",
                "Set IKE SA lifetime to 28800s (8h) or 86400s (24h).",
            )
        )

    # 5. Phase 2 IPsec Parameters
    l_proto = norm_token(l_ipsec.get("protocol", "esp"))
    r_proto = norm_token(r_ipsec.get("protocol", l_proto))
    if l_proto != r_proto:
        findings.append(
            Finding(
                "P0",
                "IPSEC-PROTO-MISMATCH",
                "Phase2-IPsec",
                f"IPsec security protocol mismatch: local={l_proto} vs remote={r_proto}.",
                "Align both ends to 'esp'.",
            )
        )
    if "ah" in (l_proto, r_proto):
        findings.append(
            Finding(
                "P1",
                "IPSEC-AH-RISK",
                "Phase2-IPsec",
                "IPsec AH provides no payload encryption and breaks across NAT devices.",
                "Switch to 'esp' (Encapsulating Security Payload).",
            )
        )

    l_encap = norm_token(l_ipsec.get("encap_mode", "tunnel"))
    r_encap = norm_token(r_ipsec.get("encap_mode", l_encap))
    if l_encap != r_encap:
        findings.append(
            Finding(
                "P0",
                "IPSEC-ENCAP-MISMATCH",
                "Phase2-IPsec",
                f"IPsec encapsulation mode mismatch: local={l_encap} vs remote={r_encap}.",
                "Align both peers to 'tunnel' (or 'transport' strictly for GRE-over-IPsec).",
            )
        )

    l_p2_enc = norm_enc(l_ipsec.get("encryption", "aes-256"))
    r_p2_enc = norm_enc(r_ipsec.get("encryption", l_p2_enc))
    if l_p2_enc != r_p2_enc:
        findings.append(
            Finding(
                "P0",
                "IPSEC-ENC-MISMATCH",
                "Phase2-IPsec",
                f"IPsec ESP encryption mismatch: local={l_p2_enc} vs remote={r_p2_enc}.",
                "Align both ends to aes-256, aes-128, or aes-gcm-256.",
            )
        )
    for side, enc in (("local", l_p2_enc), ("remote", r_p2_enc)):
        if enc in WEAK_ENC_P0:
            findings.append(
                Finding(
                    "P0",
                    "IPSEC-ENC-WEAK-CRITICAL",
                    "Crypto",
                    f"Critically weak IPsec ESP encryption '{enc}' on {side}.",
                    "Replace with aes-256, aes-128, or aes-gcm-256.",
                )
            )
        elif enc in WEAK_ENC_P1:
            findings.append(
                Finding(
                    "P1",
                    "IPSEC-ENC-WEAK",
                    "Crypto",
                    f"Deprecated IPsec ESP encryption '{enc}' on {side}.",
                    "Upgrade from 3DES to aes-256 or aes-128.",
                )
            )

    l_p2_auth = norm_hash(l_ipsec.get("authentication", "none" if l_p2_enc in AEAD_ENC else "sha2-256"))
    r_p2_auth = norm_hash(r_ipsec.get("authentication", l_p2_auth))
    if l_p2_enc in AEAD_ENC and r_p2_enc in AEAD_ENC:
        if l_p2_auth not in {"none", ""} or r_p2_auth not in {"none", ""}:
            findings.append(
                Finding(
                    "P2",
                    "IPSEC-AEAD-EXTRA-AUTH",
                    "Phase2-IPsec",
                    f"AEAD cipher ({l_p2_enc}) provides built-in integrity; separate esp authentication-algorithm should be omitted.",
                    "Do not configure `esp authentication-algorithm` when using AES-GCM.",
                )
            )
    else:
        if l_p2_auth != r_p2_auth:
            findings.append(
                Finding(
                    "P0",
                    "IPSEC-AUTH-MISMATCH",
                    "Phase2-IPsec",
                    f"IPsec ESP authentication mismatch: local={l_p2_auth} vs remote={r_p2_auth}.",
                    "Align both peers to sha2-256 (or sha2-384 / sha2-512).",
                )
            )
        for side, hsh in (("local", l_p2_auth), ("remote", r_p2_auth)):
            if hsh in WEAK_HASH_P0:
                findings.append(
                    Finding(
                        "P0",
                        "IPSEC-AUTH-WEAK-CRITICAL",
                        "Crypto",
                        f"Critically weak IPsec ESP authentication '{hsh}' on {side}.",
                        "Upgrade to sha2-256.",
                    )
                )
            elif hsh in WEAK_HASH_P1:
                findings.append(
                    Finding(
                        "P1",
                        "IPSEC-AUTH-WEAK",
                        "Crypto",
                        f"Deprecated IPsec ESP authentication '{hsh}' on {side}.",
                        "Upgrade from SHA1 to sha2-256.",
                    )
                )

    # PFS
    l_pfs = norm_dh(l_ipsec.get("pfs_group", "group14"))
    r_pfs = norm_dh(r_ipsec.get("pfs_group", l_pfs))
    if l_pfs != r_pfs:
        findings.append(
            Finding(
                "P0",
                "IPSEC-PFS-MISMATCH",
                "Phase2-IPsec",
                f"IPsec PFS DH group mismatch: local={l_pfs} vs remote={r_pfs}. Phase 2 Quick Mode / CREATE_CHILD_SA will fail.",
                "Set identical PFS groups (e.g., group14) on both sides.",
            )
        )
    elif l_pfs == "none":
        findings.append(
            Finding(
                "P2",
                "IPSEC-PFS-DISABLED",
                "Crypto",
                "Perfect Forward Secrecy (PFS) is disabled.",
                "Enable PFS (`pfs dh-group14` or `dh-group19`) on both peers.",
            )
        )
    elif l_pfs in WEAK_DH_P0:
        findings.append(
            Finding(
                "P0",
                "IPSEC-PFS-WEAK-CRITICAL",
                "Crypto",
                f"Critically weak PFS DH group '{l_pfs}'.",
                "Upgrade PFS to group14 or group19.",
            )
        )
    elif l_pfs in WEAK_DH_P1:
        findings.append(
            Finding(
                "P1",
                "IPSEC-PFS-WEAK",
                "Crypto",
                f"Weak PFS DH group '{l_pfs}'.",
                "Upgrade PFS to group14 or group19.",
            )
        )

    # IPsec SA lifetime
    l_p2_sec = int(l_ipsec.get("lifetime_sec", 3600))
    r_p2_sec = int(r_ipsec.get("lifetime_sec", l_p2_sec))
    if l_p2_sec != r_p2_sec:
        findings.append(
            Finding(
                "P2",
                "IPSEC-LIFETIME-SEC-DIFF",
                "Phase2-IPsec",
                f"IPsec SA time lifetime differs: local={l_p2_sec}s vs remote={r_p2_sec}s.",
                "Align both peers (recommended 3600s) to ensure predictable rekeying.",
            )
        )
    l_p2_kb = int(l_ipsec.get("lifetime_kb", 0) or 0)
    r_p2_kb = int(r_ipsec.get("lifetime_kb", 0) or 0)
    if (l_p2_kb > 0 or r_p2_kb > 0) and l_p2_kb != r_p2_kb:
        findings.append(
            Finding(
                "P2",
                "IPSEC-LIFETIME-KB-DIFF",
                "Phase2-IPsec",
                f"IPsec SA traffic lifetime differs: local={l_p2_kb}KB vs remote={r_p2_kb}KB (common Cisco/Huawei default mismatch).",
                "Align KB lifetime on both peers or rely solely on time-based rekey (3600s) on high-throughput links.",
            )
        )

    # 6. DPD & NAT-T & IDs
    l_dpd = local.get("dpd") or {}
    r_dpd = remote.get("dpd") or {}
    l_dpd_en = bool(l_dpd.get("enabled", True))
    r_dpd_en = bool(r_dpd.get("enabled", True))
    if not l_dpd_en or not r_dpd_en:
        findings.append(
            Finding(
                "P1",
                "DPD-DISABLED",
                "Resilience",
                f"Dead Peer Detection (DPD) disabled (local={l_dpd_en}, remote={r_dpd_en}); stale SAs may blackhole traffic until lifetime expires.",
                "Enable DPD (`dpd type periodic`, e.g., idle-time 30s / retransmit 15s / retry 3) on both peers.",
            )
        )

    l_natt = bool(local.get("nat_traversal", True))
    r_natt = bool(remote.get("nat_traversal", True))
    l_behind_nat = bool(local.get("behind_nat", False))
    r_behind_nat = bool(remote.get("behind_nat", False))
    if l_natt != r_natt:
        findings.append(
            Finding(
                "P1",
                "NATT-MISMATCH",
                "Phase1-IKE",
                f"NAT-Traversal setting mismatch: local={l_natt} vs remote={r_natt}.",
                "Enable `nat traversal` on both peers (and permit UDP 4500 in security-policy).",
            )
        )
    if (l_behind_nat or r_behind_nat) and not (l_natt and r_natt):
        findings.append(
            Finding(
                "P0",
                "NATT-REQUIRED-BEHIND-NAT",
                "Phase1-IKE",
                "At least one peer is behind NAT, but NAT-Traversal (UDP 4500) is disabled.",
                "Enable `nat traversal` on both peers and ensure upstream NAT forwards UDP 500 & UDP 4500.",
            )
        )
    if l_behind_nat and norm_token(local.get("local_id_type", "ip")) == "ip":
        findings.append(
            Finding(
                "P1",
                "NAT-IP-ID-RISK",
                "Phase1-IKE",
                "Local USG is behind NAT while using IP-based `local-id-type`; peer may reject private WAN IP identity.",
                "Switch to `local-id-type fqdn` / `user-fqdn` (or explicitly set public IP as ID) and match on remote peer.",
            )
        )

    # 7. Subnets / Proxy-ID Mirroring & Route-Based Tunnel Checks
    l_subs = parse_cidrs(local.get("subnets") or [], "local.subnets", findings)
    l_rsubs = parse_cidrs(local.get("remote_subnets") or [], "local.remote_subnets", findings)
    r_subs = parse_cidrs(remote.get("subnets") or [], "remote.subnets", findings)
    r_rsubs = parse_cidrs(remote.get("remote_subnets") or [], "remote.remote_subnets", findings)

    l_sub_set = {str(n) for n in l_subs}
    l_rsub_set = {str(n) for n in l_rsubs}
    r_sub_set = {str(n) for n in r_subs}
    r_rsub_set = {str(n) for n in r_rsubs}

    if not l_sub_set or not l_rsub_set:
        findings.append(
            Finding(
                "P1",
                "SUBNETS-EMPTY",
                "Traffic-Selectors",
                "Local or remote business subnets are empty; cannot verify proxy-IDs, routing, or NAT exemption.",
                "Populate `local.subnets` and `local.remote_subnets` (and mirrored `remote.*` lists).",
            )
        )
    else:
        if r_sub_set and l_rsub_set != r_sub_set:
            findings.append(
                Finding(
                    "P0",
                    "PROXY-ID-ASYMMETRIC-REMOTE",
                    "Traffic-Selectors",
                    f"Subnet mirror mismatch: local.remote_subnets={sorted(l_rsub_set)} != remote.subnets={sorted(r_sub_set)}.",
                    "Mirror traffic selectors identically on both sides (Phase 2 TS_UNACCEPTABLE will occur otherwise).",
                )
            )
        if r_rsub_set and l_sub_set != r_rsub_set:
            findings.append(
                Finding(
                    "P0",
                    "PROXY-ID-ASYMMETRIC-LOCAL",
                    "Traffic-Selectors",
                    f"Subnet mirror mismatch: local.subnets={sorted(l_sub_set)} != remote.remote_subnets={sorted(r_rsub_set)}.",
                    "Mirror traffic selectors identically on both sides.",
                )
            )
        for ln in l_subs:
            for rn in l_rsubs:
                if ln.overlaps(rn):
                    findings.append(
                        Finding(
                            "P0",
                            "SUBNET-OVERLAP",
                            "Addressing",
                            f"Overlapping local subnet {ln} and remote subnet {rn}.",
                            "Renumber one side or design explicit NAT-before-IPsec (double NAT) with virtual non-overlapping subnets.",
                        )
                    )

    if mode == "policy-based":
        if "0.0.0.0/0" in l_sub_set or "0.0.0.0/0" in l_rsub_set:
            findings.append(
                Finding(
                    "P1",
                    "POLICY-MODE-ANY-SELECTOR",
                    "Traffic-Selectors",
                    "Policy-based IPsec uses 0.0.0.0/0 selector; risks hijacking all untrust traffic including management/internet.",
                    "Restrict ACL to exact CIDR pairs, or switch to Route-Based (`interface Tunnel` + `ipsec profile`).",
                )
            )
        pair_count = len(l_sub_set) * len(l_rsub_set)
        if pair_count > 1 and vendor in {"aws", "aliyun", "fortinet", "paloalto"}:
            findings.append(
                Finding(
                    "P1",
                    "MULTI-SELECTOR-CLOUD-RISK",
                    "Interop",
                    f"Policy-based mode with {pair_count} subnet pairs against '{vendor}' often triggers single-SA or selector-splitting drops.",
                    "Switch Huawei USG to Route-Based (`interface Tunnel` + `ipsec profile`) with static or BGP routing.",
                )
            )
    else:
        tif = str(local.get("tunnel_interface", "")).strip()
        if not tif or not re.match(r"^Tunnel\d+$", tif, re.IGNORECASE):
            findings.append(
                Finding(
                    "P1",
                    "TUNNEL-IF-MISSING",
                    "Architecture",
                    f"Route-based mode requires a valid Tunnel interface name (got '{tif or 'empty'}').",
                    "Specify e.g. `Tunnel1` and assign it to a security zone (e.g., `untrust` or dedicated `vpn_zone`).",
                )
            )
        l_tip = str(local.get("tunnel_ip", "")).strip()
        r_tip = str(remote.get("tunnel_ip", "")).strip()
        if l_tip and r_tip:
            try:
                li = ipaddress.ip_interface(l_tip)
                ri = ipaddress.ip_interface(r_tip)
                if li.network != ri.network:
                    findings.append(
                        Finding(
                            "P0",
                            "TUNNEL-IP-SUBNET-MISMATCH",
                            "Addressing",
                            f"Tunnel link IPs not in same subnet: local={l_tip} vs remote={r_tip}.",
                            "Assign matching /30 or /31 tunnel peering IPs (e.g., 192.0.2.129/30 and 192.0.2.130/30).",
                        )
                    )
                elif li.ip == ri.ip:
                    findings.append(
                        Finding(
                            "P0",
                            "TUNNEL-IP-CONFLICT",
                            "Addressing",
                            f"Local and remote tunnel IPs are identical ({li.ip}).",
                            "Assign distinct host IPs within the /30 or /31 tunnel subnet.",
                        )
                    )
            except ValueError:
                findings.append(
                    Finding(
                        "P1",
                        "TUNNEL-IP-INVALID",
                        "Addressing",
                        f"Invalid tunnel IP notation: local='{l_tip}', remote='{r_tip}'.",
                        "Use CIDR notation such as `192.0.2.129/30`.",
                    )
                )

    # 8. NAT Exemption Check
    has_snat = bool(net_cfg.get("has_outbound_source_nat", True))
    nat_exempt = bool(net_cfg.get("nat_exemption_configured", False))
    if has_snat and not nat_exempt:
        findings.append(
            Finding(
                "P0",
                "NAT-EXEMPTION-MISSING",
                "NAT-Policy",
                "Outbound source NAT is present on WAN, but IPsec NAT exemption (`action no-nat`) is NOT configured. VPN traffic will be SNATed and fail to match IPsec ACL/selectors!",
                "Add a `nat-policy` rule with `action no-nat` for local->remote VPN subnets and place it ABOVE general internet source-NAT rules.",
            )
        )

    # 9. MTU / TCP-MSS Risk Analysis
    pppoe = bool(net_cfg.get("pppoe", False))
    gre = bool(net_cfg.get("gre_over_ipsec", False))
    overhead = 20 + 56 + (8 if (l_natt or r_natt) else 0) + (8 if pppoe else 0) + (24 if gre else 0)
    safe_mtu = min(1400, 1500 - overhead)
    # Round down conservatively to standard engineering step
    if pppoe and (l_natt or r_natt):
        safe_mtu = min(safe_mtu, 1380)
    if gre:
        safe_mtu = min(safe_mtu, 1360)
    safe_mss = safe_mtu - 40

    cfg_mtu = net_cfg.get("mtu")
    cfg_mss = net_cfg.get("tcp_mss")
    if cfg_mtu is None:
        findings.append(
            Finding(
                "P2",
                "MTU-UNSPECIFIED",
                "MTU-MSS",
                f"Tunnel/interface MTU not specified (estimated safe ceiling <= {safe_mtu} bytes with current encapsulation).",
                f"Configure `mtu {safe_mtu}` on the Tunnel/WAN path to prevent IPsec fragmentation & PMTUD blackholes.",
            )
        )
    elif int(cfg_mtu) > safe_mtu:
        findings.append(
            Finding(
                "P1",
                "MTU-TOO-HIGH",
                "MTU-MSS",
                f"Configured MTU ({cfg_mtu}) exceeds safe IPsec ceiling ({safe_mtu}B; NAT-T={l_natt or r_natt}, PPPoE={pppoe}, GRE={gre}).",
                f"Lower MTU to <= {safe_mtu} to avoid silent ESP packet fragmentation drops.",
            )
        )

    if cfg_mss is None:
        findings.append(
            Finding(
                "P2",
                "TCP-MSS-UNSPECIFIED",
                "MTU-MSS",
                f"TCP-MSS clamping not specified (recommended <= {safe_mss} bytes). Large HTTPS/SSH/RDP flows may hang even when ICMP ping succeeds.",
                f"Configure `firewall tcp-mss {safe_mss}` (or interface `tcp adjust-mss {safe_mss}` depending on USG version).",
            )
        )
    elif int(cfg_mss) > safe_mss:
        findings.append(
            Finding(
                "P1",
                "TCP-MSS-TOO-HIGH",
                "MTU-MSS",
                f"Configured TCP-MSS ({cfg_mss}) exceeds recommended <= {safe_mss} bytes.",
                f"Lower TCP-MSS to <= {safe_mss}.",
            )
        )

    # 10. HRP + IPsec HA Checks
    if bool(hrp_cfg.get("enabled", False)):
        if not bool(hrp_cfg.get("mirror_session_enabled", False)):
            findings.append(
                Finding(
                    "P0",
                    "HRP-MIRROR-MISSING",
                    "HA-HRP",
                    "HRP is enabled with IPsec, but `hrp mirror session enable` is missing; active/standby switchover will drop active IPsec sessions.",
                    "Configure `hrp mirror session enable` on both firewalls and verify IKE/IPsec SA sync via `display hrp state`.",
                )
            )
        if not bool(hrp_cfg.get("local_address_uses_vrrp", False)):
            findings.append(
                Finding(
                    "P0",
                    "HRP-PHYSICAL-IP-BINDING",
                    "HA-HRP",
                    "HRP is enabled, but IPsec/IKE does not bind to a VRRP Virtual IP (`local-address` / Tunnel source). Failover will break peer reachability.",
                    "Bind `ike peer` / `Tunnel` source to the WAN VRRP Virtual IP and align remote peer address to that VIP.",
                )
            )
        vrrp_vip = str(hrp_cfg.get("vrrp_vip", "")).strip()
        local_pub = str(local.get("public_ip", "")).strip()
        if vrrp_vip and local_pub and vrrp_vip != local_pub:
            findings.append(
                Finding(
                    "P1",
                    "HRP-VIP-MISMATCH",
                    "HA-HRP",
                    f"HRP VRRP VIP ({vrrp_vip}) differs from local.public_ip ({local_pub}).",
                    "Ensure remote peer points to the VRRP VIP and local IPsec uses that exact VIP (unless upstream NAT translates it).",
                )
            )
        if not bool(hrp_cfg.get("track_configured", True)):
            findings.append(
                Finding(
                    "P1",
                    "HRP-TRACK-MISSING",
                    "HA-HRP",
                    "HRP interface/VLAN/VRRP tracking is not configured; WAN/LAN link failure may fail to trigger IPsec failover.",
                    "Configure `hrp track interface` / VRRP group binding on uplink and downlink interfaces.",
                )
            )
        if norm_token(hrp_cfg.get("mode", "active-standby")) == "active-active":
            findings.append(
                Finding(
                    "P1",
                    "HRP-ACTIVE-ACTIVE-IPSEC-CAVEAT",
                    "HA-HRP",
                    "HRP Active-Active with IPsec carries high asymmetric routing / ESP anti-replay drop risk.",
                    "Prefer Active-Standby HRP for IPsec gateways, or guarantee symmetric flow pinning via separate VGMP/VRRP groups.",
                )
            )

    summary = {
        "mode": mode,
        "remote_vendor": vendor,
        "safe_mtu": safe_mtu,
        "safe_tcp_mss": safe_mss,
        "counts": {
            sev: sum(1 for f in findings if f.severity == sev)
            for sev in ("P0", "P1", "P2", "P3")
        },
        "pass": all(f.severity != "P0" for f in findings),
    }
    return findings, summary


def format_validation_md(spec: dict[str, Any], findings: list[Finding], summary: dict[str, Any]) -> str:
    title = spec.get("tunnel_name", "Unnamed-VPN")
    lines = [
        f"# Huawei USG VPN Parameter Validation Report — {title}",
        "",
        f"- **Mode**: `{summary['mode']}` | **Remote Vendor**: `{summary['remote_vendor']}`",
        f"- **Target USG**: `{spec.get('usg_model', 'USG6000')}` / `{spec.get('usg_version', 'V600R007/R022/R023')}`",
        f"- **Safe MTU / TCP-MSS Recommendation**: MTU `<= {summary['safe_mtu']}`, TCP-MSS `<= {summary['safe_tcp_mss']}`",
        f"- **Result**: `{'PASS (No P0 blockers)' if summary['pass'] else 'BLOCKED (P0 issues found)'}` "
        f"(P0={summary['counts']['P0']}, P1={summary['counts']['P1']}, P2={summary['counts']['P2']}, P3={summary['counts']['P3']})",
        "",
        "## Findings",
        "",
    ]
    if not findings:
        lines.append("- `[PASS]` All bilateral IKE/IPsec, proxy-ID, NAT exemption, MTU/MSS, and HA checks passed.")
    else:
        order = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
        lines.append("| Severity | Code | Category | Finding | Remediation |")
        lines.append("| --- | --- | --- | --- | --- |")
        for f in sorted(findings, key=lambda x: (order.get(x.severity, 9), x.code)):
            lines.append(f"| **{f.severity}** | `{f.code}` | {f.category} | {f.message} | {f.remediation} |")

    vnotes = VENDOR_NOTES.get(summary["remote_vendor"])
    if vnotes:
        lines.extend(["", f"## Vendor Interoperability Notes (`{summary['remote_vendor']}`)", ""])
        for n in vnotes:
            lines.append(f"- {n}")
    return "\n".join(lines) + "\n"


def _usg_enc_cli(enc: str) -> str:
    mapping = {
        "aes-128": "aes-128",
        "aes-192": "aes-192",
        "aes-256": "aes-256",
        "aes-gcm-128": "aes-gcm-128",
        "aes-gcm-192": "aes-gcm-192",
        "aes-gcm-256": "aes-gcm-256",
        "sm4": "sm4",
        "3des": "3des",
        "des": "des",
    }
    return mapping.get(enc, enc or "aes-256")


def _usg_hash_cli(hsh: str) -> str:
    mapping = {
        "sha2-256": "sha2-256",
        "sha2-384": "sha2-384",
        "sha2-512": "sha2-512",
        "sm3": "sm3",
        "sha1": "sha1",
        "md5": "md5",
    }
    return mapping.get(hsh, hsh or "sha2-256")


def _usg_dh_cli(dh: str, prefix: str = "") -> str:
    num = dh.replace("group", "")
    if prefix:
        return f"{prefix}{num}"
    return f"group{num}"


def _usg_prf_cli(prf: str) -> str:
    if prf.startswith("hmac-"):
        return prf
    return f"hmac-{_usg_hash_cli(prf)}"


def generate_cli_and_matrix(spec: dict[str, Any]) -> tuple[str, str, list[Finding], dict[str, Any]]:
    findings, summary = validate_spec(spec)
    if not summary["pass"]:
        return "", "", findings, summary
    slug = sanitize_slug(spec.get("tunnel_name", "vpn_peer1"))
    mode = summary["mode"]
    usg_model = spec.get("usg_model", "USG6000E/F/G")
    usg_ver = spec.get("usg_version", "V600R007/V600R022/V600R023")
    vendor = summary["remote_vendor"]

    local = spec.get("local") or {}
    remote = spec.get("remote") or {}
    net_cfg = spec.get("network") or {}
    hrp_cfg = spec.get("hrp") or {}

    l_ike = local.get("ike") or {}
    r_ike = remote.get("ike") or {}
    l_ipsec = local.get("ipsec") or {}
    r_ipsec = remote.get("ipsec") or {}

    l_pub = str(local.get("public_ip", "<LOCAL_WAN_PUBLIC_IP>"))
    r_pub = str(remote.get("public_ip", "<REMOTE_PEER_PUBLIC_IP>"))
    wan_if = str(local.get("wan_interface", "GigabitEthernet1/0/1"))
    wan_zone = str(local.get("wan_zone", "untrust"))
    lan_zone = str(local.get("lan_zone", "trust"))
    vpn_zone = str(local.get("vpn_zone", wan_zone))
    tunnel_if = str(local.get("tunnel_interface", "Tunnel1"))
    tunnel_ip = str(local.get("tunnel_ip", "192.0.2.129/30"))
    r_tunnel_ip = str(remote.get("tunnel_ip", "192.0.2.130/30"))

    ike_ver = norm_token(l_ike.get("version", "ikev2"))
    ike_enc = _usg_enc_cli(norm_enc(l_ike.get("encryption", "aes-256")))
    ike_hash = _usg_hash_cli(norm_hash(l_ike.get("integrity", l_ike.get("authentication", "sha2-256"))))
    ike_prf = _usg_prf_cli(norm_hash(l_ike.get("prf", ike_hash)))
    ike_dh = _usg_dh_cli(norm_dh(l_ike.get("dh_group", "group14")))
    ike_life = int(l_ike.get("lifetime_sec", 86400))

    p2_enc = _usg_enc_cli(norm_enc(l_ipsec.get("encryption", "aes-256")))
    p2_auth = _usg_hash_cli(norm_hash(l_ipsec.get("authentication", "none" if p2_enc in AEAD_ENC else "sha2-256")))
    p2_pfs = norm_dh(l_ipsec.get("pfs_group", "group14"))
    p2_sec = int(l_ipsec.get("lifetime_sec", 3600))
    p2_kb = int(l_ipsec.get("lifetime_kb", 0) or 0)

    dpd = local.get("dpd") or {}
    dpd_en = bool(dpd.get("enabled", True))
    dpd_idle = int(dpd.get("interval_sec", 30))
    dpd_retry = int(dpd.get("retry", 3))
    natt = bool(local.get("nat_traversal", True))

    l_subs = [str(n) for n in parse_cidrs(local.get("subnets") or [], "local.subnets", [])]
    r_subs = [str(n) for n in parse_cidrs(local.get("remote_subnets") or [], "local.remote_subnets", [])]

    mtu_val = int(net_cfg.get("mtu") or summary["safe_mtu"])
    mss_val = int(net_cfg.get("tcp_mss") or summary["safe_tcp_mss"])
    hrp_en = bool(hrp_cfg.get("enabled", False))
    vrrp_vip = str(hrp_cfg.get("vrrp_vip", l_pub))

    # Build sanitized Huawei USG CLI
    cli: list[str] = [
        "# =============================================================================",
        f"# Huawei USG VPN Sanitized CLI Draft — {spec.get('tunnel_name', slug)}",
        f"# Target Device : {usg_model} ({usg_ver})",
        f"# VPN Mode      : {mode} | Remote Vendor: {vendor}",
        "# SECURITY NOTE : Replace <SET_STRONG_PSK> during maintenance window. NEVER commit live PSKs.",
        "# VERIFY NOTE   : Confirm version-specific syntax via Info-Finder `commands` before cutover.",
        "# =============================================================================",
        "system-view",
        "#",
        "# 1. IKE Proposal (Phase 1)",
        "ike proposal 10",
        f" encryption-algorithm {ike_enc}",
        f" dh {ike_dh}",
    ]
    if ike_ver == "ikev2":
        cli.append(f" integrity-algorithm hmac-{ike_hash}   # [V600R007/R022/R023: verify `integrity-algorithm` vs `authentication-algorithm` on Info-Finder]")
        cli.append(f" prf {ike_prf}")
    else:
        cli.append(f" authentication-algorithm {ike_hash}")
    cli.extend(
        [
            " authentication-method pre-share",
            f" sa duration {ike_life}",
            "quit",
            "#",
            "# 2. IKE Peer",
            f"ike peer peer_{slug}",
            " undo version 1" if ike_ver == "ikev2" else " undo version 2",
            " ike-proposal 10",
            " pre-shared-key <SET_STRONG_PSK>   # [REQUIRED: Use >=24-char random PSK; device encrypts to cipher on save]",
            f" remote-address {r_pub}",
        ]
    )
    if hrp_en:
        cli.append(f" local-address {vrrp_vip}   # [HRP HA: Bind to WAN VRRP Virtual IP]")
    if local.get("local_id_type") and norm_token(local.get("local_id_type")) != "ip":
        cli.append(f" local-id-type {norm_token(local.get('local_id_type'))}")
        if local.get("local_id"):
            cli.append(f" local-id {local['local_id']}")
    if remote.get("remote_id_type") and norm_token(remote.get("remote_id_type")) != "ip":
        cli.append(f" remote-id-type {norm_token(remote.get('remote_id_type'))}")
        if remote.get("remote_id"):
            cli.append(f" remote-id {remote['remote_id']}")
    if natt:
        cli.append(" nat traversal")
    if dpd_en:
        cli.append(" dpd type periodic")
        cli.append(f" dpd idle-time {dpd_idle}")
        cli.append(f" dpd retry-limit {dpd_retry}")
    cli.extend(
        [
            "quit",
            "#",
            "# 3. IPsec Proposal (Phase 2)",
            f"ipsec proposal prop_{slug}",
            " transform esp",
            f" esp encryption-algorithm {p2_enc}",
        ]
    )
    if p2_enc not in AEAD_ENC:
        cli.append(f" esp authentication-algorithm {p2_auth}")
    cli.extend(["quit", "#"])

    if mode == "route-based":
        try:
            tif_obj = ipaddress.ip_interface(tunnel_ip)
            tif_addr_cli = f"{tif_obj.ip} {tif_obj.netmask}"
        except ValueError:
            tif_addr_cli = "<TUNNEL_IP> <TUNNEL_MASK>"
        try:
            rtif_obj = ipaddress.ip_interface(r_tunnel_ip)
            next_hop_ip = str(rtif_obj.ip)
        except ValueError:
            next_hop_ip = tunnel_if

        cli.extend(
            [
                "# 4. Route-Based IPsec Profile & Tunnel Interface",
                f"ipsec profile prof_{slug}",
                f" ike-peer peer_{slug}",
                f" proposal prop_{slug}",
            ]
        )
        if p2_pfs != "none":
            cli.append(f" pfs {_usg_dh_cli(p2_pfs, prefix='dh-group')}")
        cli.append(f" sa duration time-based {p2_sec}")
        if p2_kb > 0:
            cli.append(f" sa duration traffic-based {p2_kb}")
        cli.extend(
            [
                "quit",
                "#",
                f"interface {tunnel_if}",
                f" description IPsec-Tunnel-to-{slug}",
                " tunnel-protocol ipsec",
                f" ip address {tif_addr_cli}",
                f" source {vrrp_vip if hrp_en else wan_if}",
                f" destination {r_pub}",
                f" ipsec profile prof_{slug}",
                f" mtu {mtu_val}",
                "quit",
                "#",
                f"firewall zone {vpn_zone}",
                f" add interface {tunnel_if}",
                "quit",
                "#",
                "# 5. Static Routes to Remote Subnets (replace with BGP/OSPF if dynamic routing)",
            ]
        )
        for rs in r_subs:
            rn = ipaddress.ip_network(rs, strict=False)
            cli.append(f"ip route-static {rn.network_address} {rn.netmask} {tunnel_if} {next_hop_ip}")
        cli.append("#")
    else:
        cli.extend(
            [
                "# 4. Policy-Based IPsec ACL & Policy",
                "acl number 3100",
                f" description IPsec-Interesting-Traffic-{slug}",
            ]
        )
        rule_id = 5
        for ls in l_subs:
            ln = ipaddress.ip_network(ls, strict=False)
            for rs in r_subs:
                rn = ipaddress.ip_network(rs, strict=False)
                cli.append(
                    f" rule {rule_id} permit ip source {ln.network_address} {ln.hostmask} "
                    f"destination {rn.network_address} {rn.hostmask}"
                )
                rule_id += 5
        cli.extend(
            [
                "quit",
                "#",
                f"ipsec policy pol_{slug} 10 isakmp",
                " security acl 3100",
                f" ike-peer peer_{slug}",
                f" proposal prop_{slug}",
            ]
        )
        if p2_pfs != "none":
            cli.append(f" pfs {_usg_dh_cli(p2_pfs, prefix='dh-group')}")
        cli.append(f" sa duration time-based {p2_sec}")
        if p2_kb > 0:
            cli.append(f" sa duration traffic-based {p2_kb}")
        cli.extend(
            [
                "quit",
                "#",
                f"interface {wan_if}",
                f" ipsec policy pol_{slug}",
                "quit",
                "#",
            ]
        )

    # Address sets for clean policies
    cli.extend(
        [
            "# 6. Address Objects & Required Security Policies (Control Plane + Data Plane)",
            f"ip address-set addr_local_{slug} type object",
        ]
    )
    for idx, ls in enumerate(l_subs):
        ln = ipaddress.ip_network(ls, strict=False)
        cli.append(f" address {idx} {ln.network_address} mask {ln.prefixlen}")
    cli.extend(
        [
            "quit",
            f"ip address-set addr_remote_{slug} type object",
        ]
    )
    for idx, rs in enumerate(r_subs):
        rn = ipaddress.ip_network(rs, strict=False)
        cli.append(f" address {idx} {rn.network_address} mask {rn.prefixlen}")
    cli.extend(
        [
            "quit",
            f"ip service-set svc_ipsec_ike_{slug} type object",
            " service 0 protocol udp destination-port 500",
            " service 1 protocol udp destination-port 4500",
            " service 2 protocol esp",
            "quit",
            "#",
            "security-policy",
            f" rule name permit_ike_esp_out_{slug}",
            "  source-zone local",
            f"  destination-zone {wan_zone}",
            f"  destination-address {r_pub} mask 255.255.255.255",
            f"  service svc_ipsec_ike_{slug}",
            "  action permit",
            f" rule name permit_ike_esp_in_{slug}",
            f"  source-zone {wan_zone}",
            "  destination-zone local",
            f"  source-address {r_pub} mask 255.255.255.255",
            f"  service svc_ipsec_ike_{slug}",
            "  action permit",
            f" rule name permit_vpn_out_{slug}",
            f"  source-zone {lan_zone}",
            f"  destination-zone {vpn_zone}",
            f"  source-address address-set addr_local_{slug}",
            f"  destination-address address-set addr_remote_{slug}",
            "  action permit",
            f" rule name permit_vpn_in_{slug}",
            f"  source-zone {vpn_zone}",
            f"  destination-zone {lan_zone}",
            f"  source-address address-set addr_remote_{slug}",
            f"  destination-address address-set addr_local_{slug}",
            "  action permit",
            "quit",
            "#",
            "# 7. NAT Exemption (CRITICAL: MUST sit ABOVE outbound internet source-nat rules!)",
            "nat-policy",
            f" rule name no_nat_vpn_{slug}",
            f"  source-zone {lan_zone}",
            f"  destination-zone {wan_zone}",
            f"  source-address address-set addr_local_{slug}",
            f"  destination-address address-set addr_remote_{slug}",
            "  action no-nat",
            f" rule move no_nat_vpn_{slug} top   # [VERIFY: confirm rule order via `display nat-policy`]",
            "quit",
            "#",
            "# 8. Global TCP-MSS Clamping (prevent PMTUD blackholes)",
            f"firewall tcp-mss {mss_val}   # [V600R007/R022+: verify global vs interface `tcp adjust-mss` syntax on Info-Finder]",
        ]
    )

    if hrp_en:
        cli.extend(
            [
                "#",
                "# 9. HRP + IPsec High Availability Guardrails",
                "hrp mirror session enable",
                f"# Verify VRRP VIP {vrrp_vip} is bound on {wan_if} and tracked via `hrp track interface`.",
            ]
        )

    cli.extend(
        [
            "return",
            "#",
            "# =============================================================================",
            "# Post-Cutover Read-Only Verification Commands",
            "#   display ike sa",
            "#   display ike sa verbose",
            "#   display ipsec sa",
            "#   display ike error-info",
            "#   display firewall session table verbose protocol esp",
            f"#   display security-policy rule name permit_ike_esp_in_{slug}",
            f"#   display nat-policy rule name no_nat_vpn_{slug}",
            "# =============================================================================",
        ]
    )

    # Side-by-side peer alignment Markdown table
    matrix_lines = [
        f"# Bilateral VPN Alignment Matrix — {spec.get('tunnel_name', slug)}",
        "",
        "| Parameter | Huawei USG Local | Remote Peer (`" + vendor + "`) | Alignment / Engineering Note |",
        "| --- | --- | --- | --- |",
        f"| VPN Architecture | `{mode}` (`{tunnel_if if mode == 'route-based' else 'ACL 3100'}`) | `{mode}` | Must align route-based vs policy-based selectors |",
        f"| Public Peer IP | `{l_pub}` | `{r_pub}` | Permit UDP 500/4500 & ESP between peers |",
        f"| Tunnel Link IP | `{tunnel_ip if mode == 'route-based' else 'N/A'}` | `{r_tunnel_ip if mode == 'route-based' else 'N/A'}` | Same `/30` or `/31` in route-based mode |",
        f"| IKE Version | `{ike_ver}` | `{norm_token(r_ike.get('version', ike_ver))}` | Prefer IKEv2 |",
        f"| Auth Method | `{norm_token(l_ike.get('auth_method', 'pre-share'))}` (`<SET_STRONG_PSK>`) | `{norm_token(r_ike.get('auth_method', 'pre-share'))}` (`<SET_STRONG_PSK>`) | Exchange out-of-band; never commit PSK |",
        f"| Phase 1 Encryption | `{ike_enc}` | `{norm_enc(r_ike.get('encryption', ike_enc))}` | AES-256 / AES-128 / AES-GCM-256 |",
        f"| Phase 1 Integrity / PRF | `{ike_hash}` / `{ike_prf}` | `{norm_hash(r_ike.get('integrity', ike_hash))}` / `{norm_hash(r_ike.get('prf', ike_hash))}` | Must match exactly on IKEv2 |",
        f"| Phase 1 DH Group | `{ike_dh}` | `{norm_dh(r_ike.get('dh_group', ike_dh))}` | Minimum DH Group 14 or ECDH 19/20 |",
        f"| Phase 1 Lifetime | `{ike_life}s` | `{r_ike.get('lifetime_sec', ike_life)}s` | Recommended 28800s–86400s |",
        f"| Phase 2 Protocol / Mode | `esp` / `{norm_token(l_ipsec.get('encap_mode', 'tunnel'))}` | `{norm_token(r_ipsec.get('protocol', 'esp'))}` / `{norm_token(r_ipsec.get('encap_mode', 'tunnel'))}` | ESP Tunnel mode standard |",
        f"| Phase 2 Encryption / Auth | `{p2_enc}` / `{p2_auth}` | `{norm_enc(r_ipsec.get('encryption', p2_enc))}` / `{norm_hash(r_ipsec.get('authentication', p2_auth))}` | Omit ESP auth if AES-GCM |",
        f"| Phase 2 PFS Group | `{p2_pfs}` | `{norm_dh(r_ipsec.get('pfs_group', p2_pfs))}` | Must match on both ends |",
        f"| Phase 2 Lifetime | `{p2_sec}s` / `{p2_kb}KB` | `{r_ipsec.get('lifetime_sec', p2_sec)}s` / `{r_ipsec.get('lifetime_kb', 0)}KB` | Recommended 3600s; align KB if used |",
        f"| DPD | `enabled={dpd_en}` ({dpd_idle}s/{dpd_retry}) | `enabled={bool((remote.get('dpd') or {}).get('enabled', True))}` | Prevents stale SA blackholes |",
        f"| NAT-Traversal (UDP 4500) | `{natt}` | `{bool(remote.get('nat_traversal', True))}` | Enable whenever Internet/NAT in path |",
        f"| Local -> Remote Subnets | `{', '.join(l_subs) or 'TBD'}` -> `{', '.join(r_subs) or 'TBD'}` | `{', '.join(remote.get('subnets') or r_subs) or 'TBD'}` -> `{', '.join(remote.get('remote_subnets') or l_subs) or 'TBD'}` | Must be exact mirror image |",
        f"| NAT Exemption (`no-nat`) | `no_nat_vpn_{slug}` (top) | Peer SNAT exclusion | Mandatory before internet SNAT |",
        f"| MTU / TCP-MSS | `{mtu_val}` / `{mss_val}` | Match `<= {summary['safe_mtu']}` / `<= {summary['safe_tcp_mss']}` | Avoids ESP fragmentation & HTTPS hangs |",
        f"| HRP HA | `{'Enabled (VIP ' + vrrp_vip + ')' if hrp_en else 'Single Node'}` | Peer HA | Require `hrp mirror session enable` + VRRP VIP |",
    ]
    vnotes = VENDOR_NOTES.get(vendor)
    if vnotes:
        matrix_lines.extend(["", f"## Peer-Specific Interop Checklist (`{vendor}`)", ""])
        for n in vnotes:
            matrix_lines.append(f"- {n}")

    return "\n".join(cli) + "\n", "\n".join(matrix_lines) + "\n", findings, summary


def redact_line(line: str) -> str:
    redacted = re.sub(
        r"(pre-shared-key\s+(?:cipher\s+|simple\s+)?)(\S+)",
        r"\1<REDACTED>",
        line,
        flags=re.IGNORECASE,
    )
    redacted = re.sub(
        r"(password\s+(?:cipher\s+|simple\s+|irreversible-cipher\s+)?)(\S+)",
        r"\1<REDACTED>",
        redacted,
        flags=re.IGNORECASE,
    )
    return redacted.strip()


def audit_usg_cfg(cfg_path: pathlib.Path) -> tuple[list[Finding], dict[str, Any]]:
    raw_lines = cfg_path.read_text(encoding="utf-8", errors="replace").splitlines()
    findings: list[Finding] = []

    # Parse top-level blocks
    blocks: list[tuple[str, int, list[tuple[int, str]]]] = []
    cur_header: str | None = None
    cur_start = 0
    cur_body: list[tuple[int, str]] = []

    for idx, line in enumerate(raw_lines, start=1):
        stripped = line.strip()
        if not stripped or stripped == "#":
            if cur_header is not None:
                blocks.append((cur_header, cur_start, cur_body))
                cur_header = None
                cur_body = []
            continue
        if not line[0].isspace():
            if cur_header is not None:
                blocks.append((cur_header, cur_start, cur_body))
            cur_header = stripped
            cur_start = idx
            cur_body = []
        else:
            if cur_header is not None:
                cur_body.append((idx, stripped))
    if cur_header is not None:
        blocks.append((cur_header, cur_start, cur_body))

    has_ike_or_ipsec = False
    has_hrp = any(re.match(r"^hrp\s+enable\b", ln.strip(), re.I) for ln in raw_lines)
    has_hrp_mirror = any(re.match(r"^hrp\s+mirror\s+session\s+enable\b", ln.strip(), re.I) for ln in raw_lines)
    has_vrrp = any(re.search(r"\bvrrp\s+vrid\b", ln, re.I) for ln in raw_lines)
    has_global_mss = any(re.match(r"^(?:firewall\s+tcp-mss|tcp\s+adjust-mss)\b", ln.strip(), re.I) for ln in raw_lines)

    zone_interfaces: set[str] = set()
    acls: dict[str, list[tuple[int, str]]] = {}
    service_sets: dict[str, list[str]] = {}
    tunnel_ifaces: list[tuple[str, int, list[tuple[int, str]]]] = []
    ike_peers: list[tuple[str, int, list[tuple[int, str]]]] = []
    has_vgateway = False

    # Pass 1: collect zones, ACLs, service-sets
    for header, start, body in blocks:
        hl = header.lower()
        if hl.startswith("firewall zone"):
            for _, b in body:
                m = re.match(r"^add\s+interface\s+(\S+)", b, re.I)
                if m:
                    zone_interfaces.add(m.group(1).lower())
        elif hl.startswith("acl "):
            m = re.match(r"^acl\s+(?:number\s+|name\s+)?(\S+)", header, re.I)
            if m:
                acls[m.group(1).lower()] = body
        elif hl.startswith("ip service-set"):
            m = re.match(r"^ip\s+service-set\s+(\S+)", header, re.I)
            if m:
                service_sets[m.group(1).lower()] = [b.lower() for _, b in body]

    # Pass 2: audit VPN blocks
    for header, start, body in blocks:
        hl = header.lower()

        # IKE proposal
        if hl.startswith("ike proposal"):
            has_ike_or_ipsec = True
            for ln_no, cmd in body:
                cl = cmd.lower()
                m_enc = re.match(r"^encryption-algorithm\s+(\S+)", cl)
                if m_enc:
                    enc = norm_enc(m_enc.group(1))
                    if enc in WEAK_ENC_P0:
                        findings.append(
                            Finding("P0", "CFG-IKE-WEAK-ENC", "Phase1-IKE",
                                    f"Critically weak IKE encryption `{enc}` in `{header}`.",
                                    "Upgrade to `encryption-algorithm aes-256` or `aes-128`.", ln_no, redact_line(cmd))
                        )
                    elif enc in WEAK_ENC_P1:
                        findings.append(
                            Finding("P1", "CFG-IKE-3DES", "Phase1-IKE",
                                    f"Deprecated IKE encryption `{enc}` in `{header}`.",
                                    "Upgrade from 3DES to `aes-256` or `aes-128`.", ln_no, redact_line(cmd))
                        )
                m_auth = re.match(r"^(?:authentication-algorithm|integrity-algorithm|prf)\s+(\S+)", cl)
                if m_auth:
                    hsh = norm_hash(m_auth.group(1))
                    if hsh in WEAK_HASH_P0:
                        findings.append(
                            Finding("P0", "CFG-IKE-WEAK-HASH", "Phase1-IKE",
                                    f"Critically weak IKE hash/PRF `{hsh}` in `{header}`.",
                                    "Upgrade to `sha2-256` / `hmac-sha2-256`.", ln_no, redact_line(cmd))
                        )
                    elif hsh in WEAK_HASH_P1:
                        findings.append(
                            Finding("P1", "CFG-IKE-SHA1", "Phase1-IKE",
                                    f"Deprecated IKE hash/PRF `{hsh}` in `{header}`.",
                                    "Upgrade from SHA1 to `sha2-256` / `hmac-sha2-256`.", ln_no, redact_line(cmd))
                        )
                m_dh = re.match(r"^dh\s+(\S+)", cl)
                if m_dh:
                    dh = norm_dh(m_dh.group(1))
                    if dh in WEAK_DH_P0:
                        findings.append(
                            Finding("P0", "CFG-IKE-WEAK-DH", "Phase1-IKE",
                                    f"Critically weak IKE DH `{dh}` in `{header}`.",
                                    "Upgrade to `dh group14` or `group19`/`group20`.", ln_no, redact_line(cmd))
                        )
                    elif dh in WEAK_DH_P1:
                        findings.append(
                            Finding("P1", "CFG-IKE-DH5", "Phase1-IKE",
                                    f"Weak IKE DH `{dh}` in `{header}`.",
                                    "Upgrade to `dh group14` or `group19`.", ln_no, redact_line(cmd))
                        )

        # IKE peer
        elif hl.startswith("ike peer"):
            has_ike_or_ipsec = True
            ike_peers.append((header, start, body))
            cmds_lower = [c.lower() for _, c in body]
            has_natt = any(re.match(r"^nat\s+traversal\b", c) for c in cmds_lower)
            undo_natt = any(re.match(r"^undo\s+nat\s+traversal\b", c) for c in cmds_lower)
            has_dpd = any(re.match(r"^dpd\b", c) and not c.startswith("undo ") for c in cmds_lower)
            has_undo_v1 = any(re.match(r"^undo\s+version\s+1\b", c) for c in cmds_lower)
            has_undo_v2 = any(re.match(r"^undo\s+version\s+2\b", c) for c in cmds_lower)
            has_local_addr = any(re.match(r"^local-address\b", c) for c in cmds_lower)

            for ln_no, cmd in body:
                cl = cmd.lower()
                if re.match(r"^exchange-mode\s+aggressive\b", cl):
                    findings.append(
                        Finding("P1", "CFG-IKE-AGGRESSIVE", "Phase1-IKE",
                                f"IKEv1 Aggressive Mode configured in `{header}`.",
                                "Migrate to IKEv2 (`undo version 1`) or Main Mode.", ln_no, redact_line(cmd))
                    )
                if re.match(r"^pre-shared-key\s+simple\b", cl):
                    findings.append(
                        Finding("P0", "CFG-PSK-SIMPLE", "Security",
                                f"Plaintext `pre-shared-key simple` found in `{header}`.",
                                "Re-enter PSK so device stores it encrypted (`cipher`) and rotate compromised key.",
                                ln_no, redact_line(cmd))
                    )
            if undo_natt or not has_natt:
                findings.append(
                    Finding("P1", "CFG-NATT-MISSING", "Phase1-IKE",
                            f"`nat traversal` not explicitly enabled in `{header}`.",
                            "Enable `nat traversal` and allow UDP 4500 in `security-policy`.", start, header)
                )
            if not has_dpd:
                findings.append(
                    Finding("P1", "CFG-DPD-MISSING", "Resilience",
                            f"Dead Peer Detection (`dpd`) not configured in `{header}`.",
                            "Configure `dpd type periodic` with appropriate idle-time/retry-limit.", start, header)
                )
            if has_undo_v2 or not has_undo_v1:
                findings.append(
                    Finding("P2", "CFG-IKEV1-ENABLED", "Phase1-IKE",
                            f"IKEv1 remains enabled in `{header}` (`undo version 1` not set).",
                            "Disable IKEv1 (`undo version 1`) once peer supports IKEv2.", start, header)
                )
            if has_hrp and not has_local_addr:
                findings.append(
                    Finding("P1", "CFG-HRP-IKE-NO-LOCAL-ADDR", "HA-HRP",
                            f"HRP is enabled, but `{header}` lacks explicit `local-address` (VRRP VIP).",
                            "Verify IKE binds to the WAN VRRP Virtual IP rather than a physical interface IP.", start, header)
                )

        # IPsec proposal
        elif hl.startswith("ipsec proposal"):
            has_ike_or_ipsec = True
            for ln_no, cmd in body:
                cl = cmd.lower()
                if re.match(r"^transform\s+ah\b", cl):
                    findings.append(
                        Finding("P1", "CFG-IPSEC-AH", "Phase2-IPsec",
                                f"Unencrypted `transform ah` configured in `{header}`.",
                                "Use `transform esp` with AES-256 + SHA2-256 (or AES-GCM-256).", ln_no, redact_line(cmd))
                    )
                m_enc = re.match(r"^esp\s+encryption-algorithm\s+(\S+)", cl)
                if m_enc:
                    enc = norm_enc(m_enc.group(1))
                    if enc in WEAK_ENC_P0:
                        findings.append(
                            Finding("P0", "CFG-IPSEC-WEAK-ENC", "Phase2-IPsec",
                                    f"Critically weak ESP encryption `{enc}` in `{header}`.",
                                    "Upgrade to `esp encryption-algorithm aes-256` or `aes-128`.", ln_no, redact_line(cmd))
                        )
                    elif enc in WEAK_ENC_P1:
                        findings.append(
                            Finding("P1", "CFG-IPSEC-3DES", "Phase2-IPsec",
                                    f"Deprecated ESP encryption `{enc}` in `{header}`.",
                                    "Upgrade from 3DES to `aes-256`.", ln_no, redact_line(cmd))
                        )
                m_auth = re.match(r"^esp\s+authentication-algorithm\s+(\S+)", cl)
                if m_auth:
                    hsh = norm_hash(m_auth.group(1))
                    if hsh in WEAK_HASH_P0:
                        findings.append(
                            Finding("P0", "CFG-IPSEC-WEAK-AUTH", "Phase2-IPsec",
                                    f"Critically weak ESP authentication `{hsh}` in `{header}`.",
                                    "Upgrade to `esp authentication-algorithm sha2-256`.", ln_no, redact_line(cmd))
                        )
                    elif hsh in WEAK_HASH_P1:
                        findings.append(
                            Finding("P1", "CFG-IPSEC-SHA1", "Phase2-IPsec",
                                    f"Deprecated ESP authentication `{hsh}` in `{header}`.",
                                    "Upgrade from SHA1 to `sha2-256`.", ln_no, redact_line(cmd))
                        )

        # IPsec policy / profile
        elif hl.startswith("ipsec policy ") or hl.startswith("ipsec profile "):
            has_ike_or_ipsec = True
            cmds_lower = [c.lower() for _, c in body]
            if not any(re.match(r"^pfs\s+", c) for c in cmds_lower):
                findings.append(
                    Finding("P2", "CFG-IPSEC-NO-PFS", "Phase2-IPsec",
                            f"Perfect Forward Secrecy (`pfs`) not configured in `{header}`.",
                            "Add `pfs dh-group14` (or `dh-group19`) on both peers.", start, header)
                )
            for ln_no, cmd in body:
                m_pfs = re.match(r"^pfs\s+(\S+)", cmd.lower())
                if m_pfs:
                    pfs = norm_dh(m_pfs.group(1))
                    if pfs in WEAK_DH_P0:
                        findings.append(
                            Finding("P0", "CFG-IPSEC-WEAK-PFS", "Phase2-IPsec",
                                    f"Critically weak PFS `{pfs}` in `{header}`.",
                                    "Upgrade to `pfs dh-group14` or `dh-group19`.", ln_no, redact_line(cmd))
                        )
                m_acl = re.match(r"^security\s+acl\s+(\S+)", cmd.lower())
                if m_acl and m_acl.group(1) in acls:
                    for aln, acmd in acls[m_acl.group(1)]:
                        if re.search(r"\bpermit\s+ip\s*$", acmd.strip(), re.I):
                            findings.append(
                                Finding("P1", "CFG-IPSEC-ACL-ANY", "Traffic-Selectors",
                                        f"Policy-based IPsec ACL `{m_acl.group(1)}` has overly broad `permit ip` (any-to-any).",
                                        "Scope IPsec ACL strictly to exact local/remote CIDR pairs or migrate to route-based Tunnel.",
                                        aln, acmd.strip())
                            )

        # Tunnel interfaces
        elif hl.startswith("interface tunnel"):
            if any(re.search(r"tunnel-protocol\s+ipsec", c, re.I) for _, c in body):
                has_ike_or_ipsec = True
                tunnel_ifaces.append((header, start, body))
                ifname = header.split()[1].lower()
                if ifname not in zone_interfaces:
                    findings.append(
                        Finding("P0", "CFG-TUNNEL-NO-ZONE", "Security-Zone",
                                f"IPsec Tunnel interface `{header.split()[1]}` is not bound to any `firewall zone`.",
                                "Add the Tunnel interface to `untrust` or a dedicated VPN security zone.", start, header)
                    )
                if not any(re.match(r"^mtu\s+\d+", c.lower()) for _, c in body):
                    findings.append(
                        Finding("P2", "CFG-TUNNEL-NO-MTU", "MTU-MSS",
                                f"IPsec Tunnel interface `{header.split()[1]}` has no explicit `mtu` configured.",
                                "Set `mtu 1400` (or `<=1380` over PPPoE/NAT-T) and verify TCP-MSS clamping.", start, header)
                    )

        # SSL-VPN virtual-gateway
        elif hl.startswith("v-gateway"):
            has_vgateway = True
            for ln_no, cmd in body:
                cl = cmd.lower()
                if re.search(r"\b(sslv3|tlsv1\.0|tlsv1\.1|tls1\.0|tls1\.1)\b", cl) and not cl.startswith("undo "):
                    findings.append(
                        Finding("P0", "CFG-SSLVPN-WEAK-TLS", "SSL-VPN",
                                f"Weak SSL/TLS protocol enabled in `{header}`.",
                                "Enforce TLS 1.2 / TLS 1.3 only and disable SSLv3/TLS 1.0/1.1.", ln_no, redact_line(cmd))
                    )

    # Pass 3: Security-Policy & NAT-Policy cross-checks (only if IPsec/IKE exists)
    sec_rules: list[dict[str, Any]] = []
    nat_rules: list[dict[str, Any]] = []
    for header, start, body in blocks:
        hl = header.lower()
        if hl == "security-policy":
            cur_rule: dict[str, Any] | None = None
            for ln_no, cmd in body:
                m_rule = re.match(r"^rule\s+name\s+(\S+)", cmd, re.I)
                if m_rule:
                    if cur_rule:
                        sec_rules.append(cur_rule)
                    cur_rule = {"name": m_rule.group(1), "line": ln_no, "src_zones": set(), "dst_zones": set(),
                                "services": [], "action": "", "disabled": False}
                elif cur_rule is not None:
                    cl = cmd.lower()
                    if cl == "disable":
                        cur_rule["disabled"] = True
                    elif cl.startswith("source-zone "):
                        cur_rule["src_zones"].add(cl.split()[1])
                    elif cl.startswith("destination-zone "):
                        cur_rule["dst_zones"].add(cl.split()[1])
                    elif cl.startswith("service "):
                        cur_rule["services"].append(cl[len("service "):].strip())
                    elif cl.startswith("action "):
                        cur_rule["action"] = cl.split()[1]
            if cur_rule:
                sec_rules.append(cur_rule)

        elif hl == "nat-policy":
            cur_nrule: dict[str, Any] | None = None
            for ln_no, cmd in body:
                m_rule = re.match(r"^rule\s+name\s+(\S+)", cmd, re.I)
                if m_rule:
                    if cur_nrule:
                        nat_rules.append(cur_nrule)
                    cur_nrule = {"name": m_rule.group(1), "line": ln_no, "action": "", "disabled": False}
                elif cur_nrule is not None:
                    cl = cmd.lower()
                    if cl == "disable":
                        cur_nrule["disabled"] = True
                    elif cl.startswith("action "):
                        cur_nrule["action"] = cl[len("action "):].strip()
            if cur_nrule:
                nat_rules.append(cur_nrule)

    def _rule_covers_vpn_control(rule: dict[str, Any]) -> tuple[bool, bool, bool]:
        """Return (covers_udp500, covers_udp4500, covers_esp)."""
        if rule["disabled"] or rule["action"] != "permit":
            return False, False, False
        svcs = rule["services"]
        if not svcs:  # USG omits `service` when matching `any`
            return True, True, True
        expanded = " ".join(svcs)
        for s in svcs:
            for tok in s.split():
                if tok in service_sets:
                    expanded += " " + " ".join(service_sets[tok])
        u500 = bool(re.search(r"\b(500|ike|isakmp|any)\b", expanded))
        u4500 = bool(re.search(r"\b(4500|nat-t|ipsec-nat|any)\b", expanded))
        esp = bool(re.search(r"\b(esp|50|ipsec|any)\b", expanded))
        return u500, u4500, esp

    if has_ike_or_ipsec:
        in_500 = in_4500 = in_esp = False
        out_500 = out_4500 = out_esp = False
        for r in sec_rules:
            sz, dz = r["src_zones"], r["dst_zones"]
            c500, c4500, cesp = _rule_covers_vpn_control(r)
            if "local" in dz and ("untrust" in sz or not sz):
                in_500 |= c500
                in_4500 |= c4500
                in_esp |= cesp
            if "local" in sz and ("untrust" in dz or not dz):
                out_500 |= c500
                out_4500 |= c4500
                out_esp |= cesp
            if (not r["disabled"]) and r["action"] == "permit" and "untrust" in sz and "local" in dz and not r["services"]:
                findings.append(
                    Finding("P1", "CFG-UNTRUST-LOCAL-ANY", "Security-Policy",
                            f"Rule `{r['name']}` permits `untrust -> local` with `any` service.",
                            "Restrict `untrust -> local` strictly to peer public IP + UDP 500/4500 + ESP.",
                            r["line"], f"rule name {r['name']}")
                )

        if not (in_500 and out_500):
            findings.append(
                Finding("P0", "CFG-SECPOL-NO-IKE500", "Security-Policy",
                        f"Missing `local <-> untrust` security-policy permitting IKE UDP 500 (in={in_500}, out={out_500}).",
                        "Add scoped `local -> untrust` and `untrust -> local` rules permitting UDP 500, UDP 4500, and ESP.")
            )
        if not (in_4500 and out_4500):
            findings.append(
                Finding("P1", "CFG-SECPOL-NO-NATT4500", "Security-Policy",
                        f"Missing `local <-> untrust` security-policy permitting NAT-T UDP 4500 (in={in_4500}, out={out_4500}).",
                        "Permit UDP 4500 between `local` and `untrust` scoped to VPN peer IPs.")
            )
        if not (in_esp and out_esp):
            findings.append(
                Finding("P0", "CFG-SECPOL-NO-ESP", "Security-Policy",
                        f"Missing `local <-> untrust` security-policy permitting ESP (protocol 50) (in={in_esp}, out={out_esp}).",
                        "Permit `esp` between `local` and `untrust` scoped to VPN peer IPs.")
            )

        # NAT exemption audit
        first_snat_idx = next(
            (i for i, nr in enumerate(nat_rules) if not nr["disabled"] and "source-nat" in nr["action"]),
            None,
        )
        first_nonat_idx = next(
            (i for i, nr in enumerate(nat_rules) if not nr["disabled"] and "no-nat" in nr["action"]),
            None,
        )
        if first_snat_idx is not None and first_nonat_idx is None:
            findings.append(
                Finding("P0", "CFG-NAT-EXEMPT-MISSING", "NAT-Policy",
                        "Outbound `source-nat` exists alongside IPsec, but no `action no-nat` exemption rule was found.",
                        "Add an `action no-nat` rule for local->remote VPN subnets ABOVE general internet source-NAT rules.",
                        nat_rules[first_snat_idx]["line"], f"rule name {nat_rules[first_snat_idx]['name']}")
            )
        elif first_snat_idx is not None and first_nonat_idx is not None and first_nonat_idx > first_snat_idx:
            findings.append(
                Finding("P0", "CFG-NAT-EXEMPT-ORDER", "NAT-Policy",
                        f"`action no-nat` rule (`{nat_rules[first_nonat_idx]['name']}`) appears AFTER `source-nat` rule (`{nat_rules[first_snat_idx]['name']}`).",
                        "Move the `no-nat` VPN exemption rule above general internet `source-nat` rules (`rule move <name> top`).",
                        nat_rules[first_nonat_idx]["line"], f"rule name {nat_rules[first_nonat_idx]['name']}")
            )

        # HRP check
        if has_hrp and not has_hrp_mirror:
            findings.append(
                Finding("P0", "CFG-HRP-NO-MIRROR", "HA-HRP",
                        "HRP (`hrp enable`) is active with IPsec, but `hrp mirror session enable` is missing.",
                        "Enable `hrp mirror session enable` so IPsec/IKE sessions survive active/standby switchover.")
            )
        if has_hrp and not has_vrrp:
            findings.append(
                Finding("P2", "CFG-HRP-NO-VRRP", "HA-HRP",
                        "HRP is active with IPsec, but no `vrrp vrid` was detected in config.",
                        "Confirm how virtual gateway IP is anchored for IPsec failover (VRRP VIP or L3 routed loopback).")
            )
        if not has_global_mss:
            findings.append(
                Finding("P2", "CFG-NO-TCP-MSS", "MTU-MSS",
                        "No global `firewall tcp-mss` or `tcp adjust-mss` detected alongside IPsec.",
                        "Configure `firewall tcp-mss 1360` (or `1320` over PPPoE/GRE) to prevent PMTUD hangs.")
            )

    summary = {
        "file": str(cfg_path),
        "has_ike_or_ipsec": has_ike_or_ipsec,
        "has_sslvpn_vgateway": has_vgateway,
        "has_hrp": has_hrp,
        "counts": {sev: sum(1 for f in findings if f.severity == sev) for sev in ("P0", "P1", "P2", "P3")},
        "pass": all(f.severity != "P0" for f in findings),
    }
    return findings, summary


def format_audit_md(findings: list[Finding], summary: dict[str, Any]) -> str:
    lines = [
        f"# Huawei USG VPN Configuration Audit — `{pathlib.Path(summary['file']).name}`",
        "",
        f"- **IPsec/IKE Detected**: `{summary['has_ike_or_ipsec']}` | **SSL-VPN (`v-gateway`)**: `{summary['has_sslvpn_vgateway']}` | **HRP**: `{summary['has_hrp']}`",
        f"- **Audit Gate**: `{'PASS (No P0 blockers)' if summary['pass'] else 'BLOCKED (P0 issues found)'}` "
        f"(P0={summary['counts']['P0']}, P1={summary['counts']['P1']}, P2={summary['counts']['P2']}, P3={summary['counts']['P3']})",
        "",
        "## Findings",
        "",
    ]
    if not findings:
        lines.append("- `[PASS]` No VPN crypto, control-plane policy, NAT-exemption, or HRP issues detected.")
    else:
        order = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
        lines.append("| Severity | Line | Code | Category | Finding | Remediation |")
        lines.append("| --- | --- | --- | --- | --- | --- |")
        for f in sorted(findings, key=lambda x: (order.get(x.severity, 9), x.line or 0, x.code)):
            ln = str(f.line) if f.line is not None else "-"
            lines.append(f"| **{f.severity}** | {ln} | `{f.code}` | {f.category} | {f.message} | {f.remediation} |")
    return "\n".join(lines) + "\n"


def sample_schema() -> dict[str, Any]:
    return {
        "tunnel_name": "HQ-USG-to-Branch-ASA",
        "mode": "route-based",
        "usg_model": "USG6585E",
        "usg_version": "V600R007C20",
        "remote_vendor": "cisco-asa",
        "local": {
            "public_ip": "203.0.113.10",
            "wan_interface": "GigabitEthernet1/0/1",
            "wan_zone": "untrust",
            "lan_zone": "trust",
            "vpn_zone": "untrust",
            "tunnel_interface": "Tunnel1",
            "tunnel_ip": "192.0.2.129/30",
            "local_id_type": "ip",
            "local_id": "203.0.113.10",
            "behind_nat": False,
            "subnets": ["192.0.2.0/26"],
            "remote_subnets": ["192.0.2.64/26"],
            "ike": {
                "version": "ikev2",
                "exchange_mode": "main",
                "auth_method": "pre-share",
                "psk_placeholder": "<SET_STRONG_PSK>",
                "encryption": "aes-256",
                "integrity": "sha2-256",
                "prf": "sha2-256",
                "dh_group": "group14",
                "lifetime_sec": 86400,
            },
            "ipsec": {
                "protocol": "esp",
                "encap_mode": "tunnel",
                "encryption": "aes-256",
                "authentication": "sha2-256",
                "pfs_group": "group14",
                "lifetime_sec": 3600,
                "lifetime_kb": 0,
            },
            "dpd": {"enabled": True, "type": "periodic", "interval_sec": 30, "retry": 3},
            "nat_traversal": True,
        },
        "remote": {
            "public_ip": "198.51.100.20",
            "tunnel_ip": "192.0.2.130/30",
            "remote_id_type": "ip",
            "remote_id": "198.51.100.20",
            "behind_nat": False,
            "subnets": ["192.0.2.64/26"],
            "remote_subnets": ["192.0.2.0/26"],
            "ike": {
                "version": "ikev2",
                "exchange_mode": "main",
                "auth_method": "pre-share",
                "encryption": "aes-256",
                "integrity": "sha2-256",
                "prf": "sha2-256",
                "dh_group": "group14",
                "lifetime_sec": 86400,
            },
            "ipsec": {
                "protocol": "esp",
                "encap_mode": "tunnel",
                "encryption": "aes-256",
                "authentication": "sha2-256",
                "pfs_group": "group14",
                "lifetime_sec": 3600,
                "lifetime_kb": 0,
            },
            "dpd": {"enabled": True, "type": "periodic", "interval_sec": 30, "retry": 3},
            "nat_traversal": True,
        },
        "network": {
            "has_outbound_source_nat": True,
            "nat_exemption_configured": True,
            "pppoe": False,
            "gre_over_ipsec": False,
            "mtu": 1400,
            "tcp_mss": 1360,
        },
        "hrp": {
            "enabled": False,
            "mode": "active-standby",
            "vrrp_vip": "203.0.113.10",
            "local_address_uses_vrrp": True,
            "mirror_session_enabled": True,
            "track_configured": True,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Huawei USG VPN deterministic parameter validator, sanitized CLI generator, and .cfg auditor."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--validate", metavar="SPEC_JSON", help="Validate bilateral VPN parameters in JSON spec.")
    group.add_argument(
        "--generate-cli",
        metavar="SPEC_JSON",
        help="Generate sanitized Huawei USG CLI draft and bilateral peer alignment table from JSON spec.",
    )
    group.add_argument("--audit-cfg", metavar="USG_CFG", help="Audit an existing Huawei USG .cfg for VPN defects.")
    group.add_argument("--print-schema", action="store_true", help="Print canonical JSON spec example and exit.")

    parser.add_argument("-o", "--output", help="Optional output file path (or directory for --generate-cli).")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON output (for --validate / --audit-cfg).")
    args = parser.parse_args(argv)

    if args.print_schema:
        print(json.dumps(sample_schema(), indent=2, ensure_ascii=False))
        return 0

    if args.validate:
        spec_path = pathlib.Path(args.validate).expanduser().resolve()
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
        findings, summary = validate_spec(spec)
        if args.json:
            out_text = json.dumps({"summary": summary, "findings": [asdict(f) for f in findings]}, indent=2, ensure_ascii=False)
        else:
            out_text = format_validation_md(spec, findings, summary)
        if args.output:
            with pathlib.Path(args.output).open("x", encoding="utf-8") as report_file:
                report_file.write(out_text)
        else:
            print(out_text)
        return 0 if summary["pass"] else 2

    if args.generate_cli:
        spec_path = pathlib.Path(args.generate_cli).expanduser().resolve()
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
        pending = [spec]
        while pending:
            value = pending.pop()
            if isinstance(value, dict):
                pending.extend(value)
                pending.extend(value.values())
            elif isinstance(value, list):
                pending.extend(value)
            elif isinstance(value, str) and value and not value.isprintable():
                print("Use printable, single-line text in a CLI draft specification.", file=sys.stderr)
                return 2
        cli_text, matrix_text, findings, summary = generate_cli_and_matrix(spec)
        val_md = format_validation_md(spec, findings, summary)
        if not summary["pass"]:
            print(val_md)
            print("Resolve the validation findings before generating a draft.", file=sys.stderr)
            return 2
        if args.output:
            out_path = pathlib.Path(args.output).expanduser().resolve()
            if str(args.output).endswith(("/", "\\")):
                out_path.mkdir(parents=True, exist_ok=False)
                slug = sanitize_slug(spec.get("tunnel_name", "usg_vpn"))
                with (out_path / f"{slug}-usg-draft.cfg").open("x", encoding="utf-8") as report_file:
                    report_file.write(cli_text)
                with (out_path / f"{slug}-alignment.md").open("x", encoding="utf-8") as report_file:
                    report_file.write(matrix_text)
                with (out_path / f"{slug}-validation.md").open("x", encoding="utf-8") as report_file:
                    report_file.write(val_md)
                print(f"Wrote CLI draft, alignment table, and validation report to {out_path}")
            else:
                combined = f"{val_md}\n---\n\n{matrix_text}\n---\n\n## Sanitized Huawei USG CLI Draft\n\n```text\n{cli_text}```\n"
                with out_path.open("x", encoding="utf-8") as report_file:
                    report_file.write(combined)
                print(f"Wrote combined deliverable to {out_path}")
        else:
            print(val_md)
            print("---\n")
            print(matrix_text)
            print("---\n")
            print("## Sanitized Huawei USG CLI Draft\n")
            print("```text")
            print(cli_text.rstrip())
            print("```")
        return 0

    if args.audit_cfg:
        cfg_path = pathlib.Path(args.audit_cfg).expanduser().resolve()
        findings, summary = audit_usg_cfg(cfg_path)
        if args.json:
            out_text = json.dumps({"summary": summary, "findings": [asdict(f) for f in findings]}, indent=2, ensure_ascii=False)
        else:
            out_text = format_audit_md(findings, summary)
        if args.output:
            with pathlib.Path(args.output).open("x", encoding="utf-8") as report_file:
                report_file.write(out_text)
        else:
            print(out_text)
        return 0 if summary["pass"] else 2

    return 1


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
