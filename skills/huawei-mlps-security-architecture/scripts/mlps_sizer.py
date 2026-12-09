#!/usr/bin/env python3
"""Deterministic MLPS 2.0 (等保 2.0) Security Sizing & Gap-Matrix Engine.

Zero-dependency Python 3.8+ script for huawei-mlps-security-architecture.

Calculates:
1. Required peak NGFW / Threat-Protection (IPS+AV+URL) / SSL-Decryption effective
   throughput for North-South perimeter & East-West security resource pool
   (transparent engineering headroom, NEVER hardcoding fake Huawei model throughput).
2. Project-specific centralized log audit & SIEM storage sizing (raw, compressed archive,
   indexed hot/warm search, RAID/replica overhead in TB).
3. MLPS 2.0 ("一个中心、三重防护", GB/T 22239-2019) Level 2/3/4 control gap matrix
   mapped to Huawei 2026 official product families and non-Huawei ecosystem items.
4. Ready-to-run Info-Finder & iSecurity live verification queue for ego-browser.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys
from dataclasses import asdict, dataclass
from typing import Any

# ==============================================================================
# Canonical Feature & Existing Control Normalization
# ==============================================================================

FEATURE_ALIASES: dict[str, str] = {
    "ips": "ips",
    "ids": "ips",
    "av": "av",
    "antivirus": "av",
    "ssl": "ssl-decrypt",
    "ssl-decrypt": "ssl-decrypt",
    "tls": "ssl-decrypt",
    "tls-decrypt": "ssl-decrypt",
    "https": "ssl-decrypt",
    "url": "url",
    "url-filter": "url",
    "sandbox": "sandbox",
    "apt": "sandbox",
    "waf": "waf",
    "ddos": "ddos",
    "antiddos": "ddos",
}

CONTROL_ALIASES: dict[str, str] = {
    "fw": "fw",
    "ngfw": "fw",
    "firewall": "fw",
    "usg": "fw",
    "防火墙": "fw",
    "ips": "ips",
    "nip": "ips",
    "入侵防御": "ips",
    "av": "av",
    "防病毒": "av",
    "ddos": "ddos",
    "antiddos": "ddos",
    "抗d": "ddos",
    "waf": "waf",
    "web防护": "waf",
    "asg": "asg",
    "上网行为": "asg",
    "sandbox": "sandbox",
    "apt": "sandbox",
    "firehunter": "sandbox",
    "沙箱": "sandbox",
    "log": "log_audit",
    "logaudit": "log_audit",
    "log_audit": "log_audit",
    "logauditor": "log_audit",
    "日志审计": "log_audit",
    "siem": "siem",
    "soc": "siem",
    "hisec": "siem",
    "态势感知": "siem",
    "edr": "edr",
    "endpoint": "edr",
    "终端安全": "edr",
    "nac": "nac",
    "802.1x": "nac",
    "准入": "nac",
    "bastion": "bastion",
    "堡垒机": "bastion",
    "vscan": "vscan",
    "vuln": "vscan",
    "漏扫": "vscan",
    "漏洞扫描": "vscan",
    "das": "das",
    "db_audit": "das",
    "数据库审计": "das",
    "hsm": "crypto",
    "crypto": "crypto",
    "密码机": "crypto",
    "密评": "crypto",
    "secomanager": "orch",
    "orch": "orch",
    "安全编排": "orch",
    "oob": "oob_mgmt",
    "oob_mgmt": "oob_mgmt",
    "带外管理": "oob_mgmt",
    "mfa": "mfa",
    "2fa": "mfa",
    "双因素": "mfa",
    "ew_pool": "ew_pool",
    "east_west": "ew_pool",
    "安全资源池": "ew_pool",
    "微隔离": "ew_pool",
    "vpn": "link_crypto",
    "ipsec": "link_crypto",
    "macsec": "link_crypto",
    "链路加密": "link_crypto",
    "ha": "net_redundancy",
    "redundancy": "net_redundancy",
    "冗余": "net_redundancy",
}

# ==============================================================================
# MLPS 2.0 (GB/T 22239-2019) Control Catalog — "一个中心、三重防护"
# ==============================================================================

# requirement values per level: "MANDATORY" (必选), "RECOMMENDED" (建议), "OPTIONAL" (按需)
MLPS_CONTROLS: list[dict[str, Any]] = [
    # --- 1. 安全通信网络 (Secure Communication Network) ---
    {
        "id": "SCN-01",
        "domain": "安全通信网络",
        "control": "网络架构冗余与带宽保障（双链路/核心双机热备）",
        "key": "net_redundancy",
        "levels": {2: "RECOMMENDED", 3: "MANDATORY", 4: "MANDATORY"},
        "huawei_products": "CloudEngine / NetEngine / USG 双机热备 (HRP / M-LAG / CSS)",
        "ecosystem": False,
        "notes": "三级及以上要求主要网络设备与通信线路具备硬件冗余，避免单点故障。",
    },
    {
        "id": "SCN-02",
        "domain": "安全通信网络",
        "control": "通信传输保密性与完整性（跨域 IPsec/SSL VPN、MACsec/国密隧道）",
        "key": "link_crypto",
        "levels": {2: "RECOMMENDED", 3: "MANDATORY", 4: "MANDATORY"},
        "huawei_products": "USG6000G/6000F/12000 (IPsec/SSL VPN 国密支持) / NetEngine / CloudEngine (MACsec)",
        "ecosystem": False,
        "notes": "三级及以上跨广域网或敏感业务传输需采用密码技术保障完整性与保密性（结合密评 SM2/SM3/SM4）。",
    },
    {
        "id": "SCN-03",
        "domain": "安全通信网络",
        "control": "安全区域划分与 VLAN/VRF/VPC 隔离（Untrust/DMZ/Trust/Core/OOB）",
        "key": "fw",
        "levels": {2: "MANDATORY", 3: "MANDATORY", 4: "MANDATORY"},
        "huawei_products": "USG6000G/6000F/12000 + CloudEngine 园区/DCN 交换机",
        "ecosystem": False,
        "notes": "依据业务重要程度划分安全域，重要业务网段不得直接暴露于外部网络。",
    },
    # --- 2. 安全区域边界 (Secure Area Boundary) ---
    {
        "id": "SAB-01",
        "domain": "安全区域边界",
        "control": "边界访问控制（南北向默认拒绝白名单与精细化状态检测）",
        "key": "fw",
        "levels": {2: "MANDATORY", 3: "MANDATORY", 4: "MANDATORY"},
        "huawei_products": "HiSecEngine USG6000G / USG6000F / USG12000 系列 NGFW",
        "ecosystem": False,
        "notes": "需按业务端口/应用最小化放行，三级及以上建议开启基于应用与用户的策略控制。",
    },
    {
        "id": "SAB-02",
        "domain": "安全区域边界",
        "control": "边界入侵防范与恶意代码防护（IPS + AV + URL 过滤）",
        "key": "ips",
        "levels": {2: "MANDATORY", 3: "MANDATORY", 4: "MANDATORY"},
        "huawei_products": "USG6000G/6000F/12000 (IPS+AV 订阅) 或独立 HiSecEngine IPS6000F / IPS12000",
        "ecosystem": False,
        "notes": "二级可由 NGFW 一体化承载；三级大流量/四级建议边界部署独立专业 IPS6000F/12000 降低单点性能瓶颈。",
    },
    {
        "id": "SAB-03",
        "domain": "安全区域边界",
        "control": "Web 应用安全防护（OWASP Top10 / SQL 注入 / XSS / API 防护）",
        "key": "waf",
        "levels": {2: "RECOMMENDED", 3: "MANDATORY", 4: "MANDATORY"},
        "huawei_products": "HiSecEngine WAF / 云 WAF（面向公网暴露 Web/API 时必配）",
        "ecosystem": False,
        "notes": "存在互联网暴露 Web 业务或 API 门户时，三级/四级为实质性必配项。",
    },
    {
        "id": "SAB-04",
        "domain": "安全区域边界",
        "control": "抗 DDoS 流量清洗（边界防 SYN/UDP/HTTP Flood 攻击）",
        "key": "ddos",
        "levels": {2: "OPTIONAL", 3: "RECOMMENDED", 4: "MANDATORY"},
        "huawei_products": "HiSecEngine AntiDDoS8000 / AntiDDoS12000（或运营商云清洗联动）",
        "ecosystem": False,
        "notes": "高价值互联网入口、金融/政务/医疗三级及以上与所有四级系统建议具备近源或本地清洗能力。",
    },
    {
        "id": "SAB-05",
        "domain": "安全区域边界",
        "control": "高级持续性威胁检测（APT 未知威胁沙箱与加密流量威胁分析）",
        "key": "sandbox",
        "levels": {2: "OPTIONAL", 3: "RECOMMENDED", 4: "MANDATORY"},
        "huawei_products": "HiSecEngine FireHunter6000（APT 沙箱，支持与 USG/HiSec Insight 联动）",
        "ecosystem": False,
        "notes": "四级必选；三级应对勒索病毒与未知样本攻击强烈建议旁路部署 FireHunter6000。",
    },
    {
        "id": "SAB-06",
        "domain": "安全区域边界",
        "control": "上网行为审计与非授权外联管控",
        "key": "asg",
        "levels": {2: "MANDATORY", 3: "MANDATORY", 4: "MANDATORY"},
        "huawei_products": "HiSecEngine ASG（上网行为管理）或 USG 上网行为/URL 审计模块",
        "ecosystem": False,
        "notes": "核对网络访问行为可追溯性、非授权外联阻断及适用留存要求。",
    },
    {
        "id": "SAB-07",
        "domain": "安全区域边界",
        "control": "东西向安全域隔离与安全资源池（Service Chain / 微隔离引流）",
        "key": "ew_pool",
        "levels": {2: "OPTIONAL", 3: "MANDATORY", 4: "MANDATORY"},
        "huawei_products": "USG6000F/12000 + IPS6000F/12000 安全资源池 + SecoManager + CloudFabric/NCE-Fabric",
        "ecosystem": False,
        "notes": "防止攻击者在数据中心内部横向移动；三/四级 DCN 需对跨业务区/跨 VPC 东西向流量进行策略引流与检测。",
    },
    {
        "id": "SAB-08",
        "domain": "安全区域边界",
        "control": "可信网络准入控制（园区有线/无线 802.1X / 终端合规检查）",
        "key": "nac",
        "levels": {2: "RECOMMENDED", 3: "MANDATORY", 4: "MANDATORY"},
        "huawei_products": "iMaster NCE-Campus（准入控制 NAC）+ CloudEngine 园区交换机 + AirEngine AP",
        "ecosystem": False,
        "notes": "阻止非授权终端私接内网，联动 HiSec Endpoint 实施零信任动态隔离。",
    },
    # --- 3. 安全计算环境 (Secure Computing Environment) ---
    {
        "id": "SCE-01",
        "domain": "安全计算环境",
        "control": "终端与主机恶意代码防范及 EDR 威胁检测响应",
        "key": "edr",
        "levels": {2: "MANDATORY", 3: "MANDATORY", 4: "MANDATORY"},
        "huawei_products": "HiSec Endpoint（华为终端安全 EDR，支持与 HiSec Insight / NCE-Campus 联动）",
        "ecosystem": False,
        "notes": "覆盖办公终端与服务器主机，防范勒索软件与主机层横向渗透。",
    },
    {
        "id": "SCE-02",
        "domain": "安全计算环境",
        "control": "身份双因素鉴别（管理员/运维/远程接入 MFA/双因子）",
        "key": "mfa",
        "levels": {2: "RECOMMENDED", 3: "MANDATORY", 4: "MANDATORY"},
        "huawei_products": "iMaster NCE-Campus / USG 结合动态令牌/数字证书（或客户统一 IAM/MFA 平台）",
        "ecosystem": True,
        "notes": "三级及以上对网络设备、安全设备、服务器和核心业务管理员登录强制要求双因素认证。",
    },
    {
        "id": "SCE-03",
        "domain": "安全计算环境",
        "control": "运维安全审计与特权访问管控（堡垒机单点运维入口）",
        "key": "bastion",
        "levels": {2: "RECOMMENDED", 3: "MANDATORY", 4: "MANDATORY"},
        "huawei_products": "[生态/第三方或按客户选型确认] 独立堡垒机（如客户未采用华为云/生态 UMA 方案，需外购并纳入带外管理区）",
        "ecosystem": True,
        "notes": "收敛 SSH/RDP/数据库运维入口，实现操作录像审计与命令阻断。",
    },
    {
        "id": "SCE-04",
        "domain": "安全计算环境",
        "control": "数据库安全审计（独立于数据库自身的细粒度 SQL 行为审计）",
        "key": "das",
        "levels": {2: "OPTIONAL", 3: "MANDATORY", 4: "MANDATORY"},
        "huawei_products": "[生态/第三方或按客户选型确认] 独立数据库审计系统（DAS，旁路镜像核心数据库区流量）",
        "ecosystem": True,
        "notes": "根据项目适用的测评范围，复核数据库访问审计的采集范围和留存期。",
    },
    {
        "id": "SCE-05",
        "domain": "安全计算环境",
        "control": "系统漏洞定期扫描与基线核查（主机/Web/网络设备漏扫）",
        "key": "vscan",
        "levels": {2: "RECOMMENDED", 3: "MANDATORY", 4: "MANDATORY"},
        "huawei_products": "[生态/第三方或按客户选型确认] 漏洞扫描系统（VSCAN）+ 华为设备离线基线核查（huawei-config-security-audit）",
        "ecosystem": True,
        "notes": "定期开展系统漏洞与安全配置基线核查并形成闭环整改记录。",
    },
    {
        "id": "SCE-06",
        "domain": "安全计算环境",
        "control": "商用密码应用与数据加密（SM2/SM3/SM4、密码机/签名验签服务器）",
        "key": "crypto",
        "levels": {2: "OPTIONAL", 3: "RECOMMENDED", 4: "MANDATORY"},
        "huawei_products": "[生态/第三方商密认证产品 + 华为国密 VPN/防火墙] 服务器密码机(HSM)/签名验签/密钥管理系统",
        "ecosystem": True,
        "notes": "三级及以上同步涉及商用密码应用安全性评估（密评 GB/T 39786）时需提前规划商密资质硬件。",
    },
    # --- 4. 安全管理中心 (Security Management Center) ---
    {
        "id": "SMC-01",
        "domain": "安全管理中心",
        "control": "集中日志审计与留存",
        "key": "log_audit",
        "levels": {2: "MANDATORY", 3: "MANDATORY", 4: "MANDATORY"},
        "huawei_products": "华为 LogAuditor（日志审计）或 SecoManager LogCenter / HiSec Insight",
        "ecosystem": False,
        "notes": "按项目适用规定、合同和测评范围确认留存天数。",
    },
    {
        "id": "SMC-02",
        "domain": "安全管理中心",
        "control": "集中安全态势感知、关联分析与威胁响应（SIEM / SOC）",
        "key": "siem",
        "levels": {2: "OPTIONAL", 3: "MANDATORY", 4: "MANDATORY"},
        "huawei_products": "HiSec Insight（华为安全态势感知 / NG-SIEM，支持全网探针/防火墙/EDR 联动处置）",
        "ecosystem": False,
        "notes": "三级/四级安全管理中心核心，提供跨设备日志关联、威胁溯源与自动/半自动阻断。",
    },
    {
        "id": "SMC-03",
        "domain": "安全管理中心",
        "control": "安全策略统一编排与安全资源池集中运维（三权分立）",
        "key": "orch",
        "levels": {2: "RECOMMENDED", 3: "MANDATORY", 4: "MANDATORY"},
        "huawei_products": "SecoManager（华为安全控制器：统一管理 USG/IPS/AntiDDoS 及东西向安全资源池策略）",
        "ecosystem": False,
        "notes": "实现系统管理员、安全管理员、安全审计员三权分立与全网安全策略一致性审计。",
    },
    {
        "id": "SMC-04",
        "domain": "安全管理中心",
        "control": "独立带外安全管理网段（OOB-Mgmt 隔离，禁止业务区直连管理口）",
        "key": "oob_mgmt",
        "levels": {2: "RECOMMENDED", 3: "MANDATORY", 4: "MANDATORY"},
        "huawei_products": "独立带外管理交换机（CloudEngine）+ 专属管理区防火墙策略 + 堡垒机统一接入",
        "ecosystem": False,
        "notes": "三级及以上强制要求通过独立管理通道（带外网段或独立加密通道）对设备进行集中管控。",
    },
]

# ==============================================================================
# Deterministic Calculation Models
# ==============================================================================


@dataclass
class SizingInput:
    level: int
    egress_gbps: float
    east_west_gbps: float
    endpoints: int
    servers: int
    features: list[str]
    retention_days: int
    eps_per_device: float | None
    existing_controls: list[str]
    ssl_ratio: float
    headroom: float


def normalize_list(raw: str | list[str] | None, alias_map: dict[str, str]) -> list[str]:
    if not raw:
        return []
    items = raw.split(",") if isinstance(raw, str) else list(raw)
    out: list[str] = []
    for item in items:
        token = str(item).strip().lower()
        if not token:
            continue
        mapped = alias_map.get(token, token)
        if mapped not in out:
            out.append(mapped)
    return out


def default_headroom_for_level(level: int) -> float:
    return {2: 1.4, 3: 1.5, 4: 1.6}.get(level, 1.5)


def compute_throughput_sizing(inp: SizingInput) -> dict[str, Any]:
    """Compute required effective throughput targets (NOT hardcoded model specs).

    Uses transparent engineering headroom and warns explicitly that every candidate
    Huawei device's real L4 FW / Threat Protection (IPS+AV) / SSL Decryption throughput
    and Concurrent Sessions MUST be verified live on Info-Finder speccenter/query.
    """
    features = set(inp.features)
    has_threat = bool(features & {"ips", "av", "url", "sandbox"})
    has_ssl = "ssl-decrypt" in features

    # North-South effective throughput targets (per active path / single-node HA survival)
    ns_l4_req = round(inp.egress_gbps * inp.headroom, 2)
    ns_threat_req = round(inp.egress_gbps * inp.headroom, 2) if has_threat else 0.0
    ns_ssl_req = round(inp.egress_gbps * inp.ssl_ratio * inp.headroom, 2) if has_ssl else 0.0

    # East-West security resource pool effective throughput targets
    ew_active = inp.east_west_gbps > 0
    ew_l4_req = round(inp.east_west_gbps * inp.headroom, 2) if ew_active else 0.0
    # East-West threat inspection typically applies IPS/AV across inter-zone traffic
    ew_threat_req = round(inp.east_west_gbps * inp.headroom, 2) if (ew_active and (has_threat or inp.level >= 3)) else 0.0
    ew_ssl_req = round(inp.east_west_gbps * min(inp.ssl_ratio, 0.5) * inp.headroom, 2) if (ew_active and has_ssl) else 0.0

    # Engineering estimate for concurrent sessions & new connections per second (CPS)
    # Typical enterprise baseline: ~80 sessions/endpoint, ~400 sessions/server, plus bandwidth floor
    est_sessions_users = inp.endpoints * 80 + inp.servers * 400
    est_sessions_bw = int((inp.egress_gbps + inp.east_west_gbps) * 150_000)
    est_concurrent_sessions = int(max(est_sessions_users, est_sessions_bw, 100_000) * inp.headroom)
    est_new_cps = int(max(est_concurrent_sessions * 0.05, 10_000))

    ha_mode = (
        "Active/Standby 双机热备 (HRP) — 单台设备有效性能须满足 >= 100% 峰值指标"
        if inp.level <= 3
        else "Active/Standby 双机热备或 N+1 安全资源池（单节点故障无性能降级，南北向与东西向物理隔离）"
    )

    if inp.egress_gbps <= 2.0 and not has_ssl:
        ns_family_hint = "HiSecEngine USG6000G / USG6000F 中低端系列（具体型号须在 Info-Finder speccenter 实查威胁防护吞吐）"
    elif inp.egress_gbps <= 20.0:
        ns_family_hint = "HiSecEngine USG6000F 中高端系列（若开启 SSL 解密 + IPS/AV，须按 Info-Finder 实测 SSL 解密吞吐选型，避免按 L4 吞吐误配）"
    else:
        ns_family_hint = "HiSecEngine USG12000 框式高端防火墙 + 独立 IPS12000（按 Info-Finder 单板实测威胁防护与 SSL 吞吐核算槽位数）"

    ew_family_hint = (
        "未规划东西向流量（若为等保三级/四级数据中心，建议补充跨区/跨 VPC 东西向带宽以核算安全资源池）"
        if not ew_active
        else (
            "HiSecEngine USG6000F / USG12000 + IPS6000F / IPS12000 安全资源池 + SecoManager 统一编排"
            if inp.east_west_gbps >= 10.0 or inp.level >= 3
            else "HiSecEngine USG6000F 旁挂核心交换机（PBR/VRF 引流）或融合部署"
        )
    )

    derating_warnings: list[str] = [
        "【严禁按 L4 吞吐选型】防火墙标称 FW（大包/UDP）吞吐远高于开启 IPS+AV+URL 后的威胁防护（Threat Protection）吞吐；选型必须以 Info-Finder 中 Threat Protection / IPS+AV 实测指标 >= 需求有效吞吐为准。"
    ]
    if has_ssl:
        derating_warnings.append(
            f"【SSL/TLS 解密强降速警告】已启用 ssl-decrypt（按 {int(inp.ssl_ratio * 100)}% 加密流量比例估算）；开启 TLS 1.3/HTTPS 解密检测通常带来显著性能衰减，必须在 Info-Finder `speccenter/query` 单独核查候选型号的 SSL 解密吞吐（SSL Inspection Throughput），必要时拆分独立 IPS 或升级高端型号。"
        )
    if "sandbox" in features:
        derating_warnings.append(
            "【APT 沙箱旁路容量】启用 sandbox 时，需将可疑文件还原后送检至 FireHunter6000；需在 Info-Finder 核查 FireHunter6000 的日均样本检测数与峰值带宽匹配度。"
        )

    return {
        "headroom_factor": inp.headroom,
        "ssl_inspection_ratio": inp.ssl_ratio if has_ssl else 0.0,
        "enabled_features": sorted(features),
        "ha_sizing_policy": ha_mode,
        "north_south": {
            "input_egress_gbps": inp.egress_gbps,
            "required_l4_fw_gbps": ns_l4_req,
            "required_threat_protection_gbps": ns_threat_req,
            "required_ssl_decrypt_gbps": ns_ssl_req,
            "candidate_huawei_family": ns_family_hint,
        },
        "east_west_pool": {
            "enabled": ew_active,
            "input_east_west_gbps": inp.east_west_gbps,
            "required_l4_fw_gbps": ew_l4_req,
            "required_threat_protection_gbps": ew_threat_req,
            "required_ssl_decrypt_gbps": ew_ssl_req,
            "candidate_huawei_family": ew_family_hint,
        },
        "session_baseline_estimate": {
            "estimated_concurrent_sessions": est_concurrent_sessions,
            "estimated_new_cps": est_new_cps,
            "note": "工程规划估算值（终端×80 + 服务器×400 与带宽基线取大值再乘冗余系数），须与 Info-Finder 并发连接数/新建连接速率核对。",
        },
        "derating_warnings": derating_warnings,
    }


def compute_log_sizing(inp: SizingInput) -> dict[str, Any]:
    """Compute Project-specific centralized log audit & SIEM storage sizing."""
    effective_days = inp.retention_days

    # Estimate security/network infrastructure log sources
    base_sec_net_devices = {2: 12, 3: 30, 4: 60}.get(inp.level, 30)
    scaled_net_devices = base_sec_net_devices + math.ceil(inp.endpoints / 150) + math.ceil(inp.servers / 25)
    total_log_sources = inp.servers + scaled_net_devices + math.ceil(inp.endpoints * 0.1)

    # EPS calculation
    if inp.eps_per_device is not None and inp.eps_per_device > 0:
        avg_eps = round(total_log_sources * inp.eps_per_device, 1)
        eps_formula = f"自定义 EPS: {total_log_sources} 个等效日志源 × {inp.eps_per_device} EPS/源"
    else:
        # Transparent engineering defaults:
        # - Network/Security devices (FW/IPS/WAF/Switch/NAC): ~15 EPS avg (higher under L3/L4 inspection)
        # - Servers (OS + DB + App audit): ~5 EPS avg
        # - Endpoints (EDR/NAC summary events): ~0.3 EPS avg
        # - Traffic-driven firewall session logs: ~120 EPS per Gbps of inspected traffic
        sec_eps_unit = {2: 10.0, 3: 18.0, 4: 28.0}.get(inp.level, 18.0)
        srv_eps_unit = {2: 3.0, 3: 5.0, 4: 8.0}.get(inp.level, 5.0)
        ep_eps_unit = 0.25 if inp.level == 2 else 0.4
        traffic_eps = (inp.egress_gbps + inp.east_west_gbps) * (100.0 if inp.level == 2 else 160.0)
        avg_eps = round(
            scaled_net_devices * sec_eps_unit
            + inp.servers * srv_eps_unit
            + inp.endpoints * ep_eps_unit
            + traffic_eps,
            1,
        )
        eps_formula = (
            f"安全/网络设备({scaled_net_devices}×{sec_eps_unit}) + 服务器({inp.servers}×{srv_eps_unit}) "
            f"+ 终端({inp.endpoints}×{ep_eps_unit}) + 流量会话日志({inp.egress_gbps + inp.east_west_gbps:.1f}Gbps)"
        )

    peak_eps = round(avg_eps * 3.0, 1)
    avg_event_bytes = 550  # typical syslog/CEF/JSON normalized security event size

    daily_raw_gb = (avg_eps * 86400 * avg_event_bytes) / (1024**3)
    total_raw_tb = (daily_raw_gb * effective_days) / 1024.0

    # Compression & indexing assumptions:
    # - Cold/Archive compressed raw logs (gzip/zstd ~ 5:1 => 0.20x raw) retained full retention_days
    # - Hot/Warm SIEM indexed search (~ 1.4x raw, retained 30 days for L2, 60 days for L3, 90 days for L4)
    hot_days = {2: 30, 3: 60, 4: 90}.get(inp.level, 60)
    hot_days = min(hot_days, effective_days)
    compressed_archive_tb = total_raw_tb * 0.20
    indexed_hot_tb = ((daily_raw_gb * hot_days) / 1024.0) * 1.40

    usable_storage_tb = (compressed_archive_tb + indexed_hot_tb) * 1.25  # +25% filesystem/headroom
    # RAID/Replica overhead (e.g. RAID10 or 2-copy replica => 2.0x raw disk)
    replica_factor = 2.0
    raw_disk_tb = usable_storage_tb * replica_factor

    if inp.level == 2 and avg_eps < 2000:
        recommended_platform = "华为 LogAuditor 日志审计（或 SecoManager LogCenter）作为待核对的日志归档选项"
    elif inp.level == 3:
        recommended_platform = "华为 HiSec Insight（安全态势感知/NG-SIEM）+ LogAuditor 合规归档（核查 EPS License 与存储扩展）"
    else:
        recommended_platform = "华为 HiSec Insight 分布式集群（多节点高可用 + 热温冷分层存储）+ 独立合规日志归档"

    retention_note = f"按项目输入 {effective_days} 天估算，适用的留存依据由项目负责人核实。"

    return {
        "requested_retention_days": inp.retention_days,
        "effective_retention_days": effective_days,
        "retention_note": retention_note,
        "estimated_sec_net_devices": scaled_net_devices,
        "estimated_avg_eps": avg_eps,
        "estimated_peak_eps": peak_eps,
        "eps_formula": eps_formula,
        "avg_event_bytes": avg_event_bytes,
        "daily_raw_gb": round(daily_raw_gb, 2),
        "total_raw_tb": round(total_raw_tb, 2),
        "hot_index_days": hot_days,
        "compressed_archive_tb": round(compressed_archive_tb, 2),
        "indexed_hot_tb": round(indexed_hot_tb, 2),
        "usable_storage_tb": round(max(usable_storage_tb, 2.0), 2),
        "replica_raid_factor": replica_factor,
        "recommended_raw_disk_tb": round(max(raw_disk_tb, 4.0), 2),
        "recommended_platform": recommended_platform,
    }


def compute_gap_matrix(inp: SizingInput) -> dict[str, Any]:
    """Evaluate MLPS 2.0 controls against existing controls and classify gaps."""
    existing = set(inp.existing_controls)
    # Infer partial coverage if user specified features on an existing FW
    rows: list[dict[str, Any]] = []
    summary = {
        "mandatory_total": 0,
        "mandatory_covered": 0,
        "mandatory_gap": 0,
        "mandatory_ecosystem_gaps": 0,
        "recommended_total": 0,
        "recommended_gap": 0,
        "recommended_ecosystem_gaps": 0,
        "ecosystem_gaps_total": 0,
    }

    for ctrl in MLPS_CONTROLS:
        req = ctrl["levels"][inp.level]
        covered = ctrl["key"] in existing
        if req == "MANDATORY":
            summary["mandatory_total"] += 1
            if covered:
                summary["mandatory_covered"] += 1
                status = "已覆盖 (Covered)"
                priority = "-"
            else:
                summary["mandatory_gap"] += 1
                status = "缺口 (GAP)"
                priority = "P0-必补"
                if ctrl["ecosystem"]:
                    summary["mandatory_ecosystem_gaps"] += 1
                    summary["ecosystem_gaps_total"] += 1
        elif req == "RECOMMENDED":
            summary["recommended_total"] += 1
            if covered:
                status = "已覆盖 (Covered)"
                priority = "-"
            else:
                summary["recommended_gap"] += 1
                status = "建议补齐 (Recommended Gap)"
                priority = "P1-建议"
                if ctrl["ecosystem"]:
                    summary["recommended_ecosystem_gaps"] += 1
                    summary["ecosystem_gaps_total"] += 1
        else:
            status = "已覆盖 (Covered)" if covered else "按需评估 (Optional)"
            priority = "-" if covered else "P2-按需"

        rows.append(
            {
                "id": ctrl["id"],
                "domain": ctrl["domain"],
                "control": ctrl["control"],
                "control_key": ctrl["key"],
                "requirement": req,
                "status": status,
                "priority": priority,
                "huawei_products": ctrl["huawei_products"],
                "is_ecosystem_or_third_party": ctrl["ecosystem"],
                "notes": ctrl["notes"],
            }
        )

    return {"summary": summary, "controls": rows}


def build_verification_queue(
    inp: SizingInput,
    throughput: dict[str, Any],
    log_sizing: dict[str, Any],
    gap_matrix: dict[str, Any],
) -> list[dict[str, str]]:
    """Generate a live Info-Finder & iSecurity verification queue for ego-browser."""
    queue: list[dict[str, str]] = []
    gap_keys = {c["control_key"] for c in gap_matrix["controls"] if "缺口" in c["status"] or "建议" in c["status"]}
    features = set(inp.features)

    # 1. NGFW perimeter specs
    queue.append(
        {
            "id": "VQ-01",
            "category": "南北向边界防火墙性能规格",
            "candidate_families": throughput["north_south"]["candidate_huawei_family"],
            "portal": "Info-Finder 规格查询 (speccenter/query)",
            "url": "https://info.support.huawei.com/info-finder/vue/zh/enterprise/speccenter/query",
            "verify_metrics": (
                f"实查候选型号的 FW吞吐(>={throughput['north_south']['required_l4_fw_gbps']}Gbps)、"
                f"Threat Protection/IPS+AV吞吐(>={throughput['north_south']['required_threat_protection_gbps']}Gbps)、"
                f"SSL解密吞吐(>={throughput['north_south']['required_ssl_decrypt_gbps']}Gbps)、"
                f"并发连接数(>={throughput['session_baseline_estimate']['estimated_concurrent_sessions']:,}) 与新建连接速率"
            ),
        }
    )

    # 2. East-West security resource pool / Independent IPS
    if throughput["east_west_pool"]["enabled"] or "ips" in gap_keys or inp.level >= 3:
        queue.append(
            {
                "id": "VQ-02",
                "category": "东西向安全资源池与独立 IPS 规格",
                "candidate_families": "HiSecEngine IPS6000F / IPS12000 & USG6000F / USG12000 (资源池节点)",
                "portal": "Info-Finder 规格查询 & 硬件中心 (speccenter/query & hardwarecenter)",
                "url": "https://info.support.huawei.com/info-finder/vue/zh/enterprise/hardwarecenter",
                "verify_metrics": (
                    f"实查东西向有效检测吞吐(>={throughput['east_west_pool']['required_threat_protection_gbps']}Gbps)、"
                    "接口板/光模块兼容性、Bypass 旁路掉电保护板卡、功耗(W)与整机尺寸"
                ),
            }
        )

    # 3. AntiDDoS / WAF / FireHunter / ASG based on gaps & features
    extra_families: list[str] = []
    if "ddos" in gap_keys or "ddos" in features or inp.level == 4:
        extra_families.append("AntiDDoS8000/12000")
    if "waf" in gap_keys or "waf" in features:
        extra_families.append("HiSecEngine WAF")
    if "sandbox" in gap_keys or "sandbox" in features:
        extra_families.append("FireHunter6000")
    if "asg" in gap_keys:
        extra_families.append("HiSecEngine ASG")

    if extra_families:
        queue.append(
            {
                "id": "VQ-03",
                "category": "专项安全组件规格核验（抗D/WAF/沙箱/行为审计）",
                "candidate_families": " / ".join(extra_families),
                "portal": "Info-Finder 规格与硬件中心",
                "url": "https://info.support.huawei.com/info-finder/vue/zh/enterprise/speccenter/query",
                "verify_metrics": "核查清洗吞吐/HTTP并发/日均样本检测数/旁路镜像口速率及整机功耗与机架位(U)",
            }
        )

    # 4. LogAuditor / HiSec Insight / SecoManager
    queue.append(
        {
            "id": "VQ-04",
            "category": "安全管理中心（态势感知 / 日志审计 / 策略编排）规格",
            "candidate_families": "HiSec Insight / LogAuditor / SecoManager",
            "portal": "Info-Finder 规格查询 (speccenter/query)",
            "url": "https://info.support.huawei.com/info-finder/vue/zh/enterprise/speccenter/query",
            "verify_metrics": (
                f"核查平均 EPS({log_sizing['estimated_avg_eps']})/峰值 EPS({log_sizing['estimated_peak_eps']}) 处理能力、"
                f"磁盘扩容上限(>={log_sizing['recommended_raw_disk_tb']} TB 裸容量)、纳管安全设备上限及集群高可用形态"
            ),
        }
    )

    # 5. License BOM verification
    queue.append(
        {
            "id": "VQ-05",
            "category": "安全特性 License 与特征库订阅核验",
            "candidate_families": "USG / IPS / FireHunter / HiSec Insight / SecoManager / iMaster NCE-Campus",
            "portal": "Info-Finder License 控制项查询 (license-control-items/query)",
            "url": "https://info.support.huawei.com/info-finder/vue/zh/enterprise/license-control-items/query",
            "verify_metrics": (
                "核查 IPS/AV/URL/沙箱联动/SSL解密/虚拟系统(VSYS)/IPsec 国密/HiSec Insight EPS 授权/SecoManager 设备纳管 RTU 控制项与年限（1/3/5年）"
            ),
        }
    )

    # 6. iSecurity signature & threat intelligence capability check
    queue.append(
        {
            "id": "VQ-06",
            "category": "特征库更新周期与威胁情报能力核验",
            "candidate_families": "Huawei SecCenter / iSecurity 安全中心（IPS/AV/URL/沙箱/勒索专题库）",
            "portal": "华为安全中心 (isecurity.huawei.com)",
            "url": "https://isecurity.huawei.com/security/home",
            "verify_metrics": "确认目标产品对应特征库版本支持范围、离线特征库更新包获取路径（内网隔离场景）及最新高危漏洞防护覆盖度",
        }
    )

    return queue


def render_markdown(report: dict[str, Any]) -> str:
    inp = report["input"]
    tp = report["throughput_sizing"]
    lg = report["log_storage_sizing"]
    gm = report["mlps_gap_matrix"]
    vq = report["infofinder_verification_queue"]

    level_zh = {2: "二级（指导保护级）", 3: "三级（监督保护级）", 4: "四级（强制保护级）"}[inp["level"]]
    lines: list[str] = [
        f"# 华为等保 2.0 {level_zh} 安全容量估算与合规缺口分析",
        "",
        "## 1. 输入参数摘要",
        "",
        "| 参数项 | 取值 | 说明 |",
        "| --- | --- | --- |",
        f"| 等保级别 | 等保 2.0 {level_zh} | 依据 GB/T 22239-2019 |",
        f"| 南北向出口带宽 | {inp['egress_gbps']} Gbps | 互联网/外联边界峰值带宽 |",
        f"| 东西向检测带宽 | {inp['east_west_gbps']} Gbps | DCN 跨区/跨 VPC 安全资源池引流带宽 |",
        f"| 终端 / 服务器规模 | {inp['endpoints']} 终端 / {inp['servers']} 服务器 | 用于会话基线与日志源估算 |",
        f"| 启用的安全检测特性 | {', '.join(inp['features']) if inp['features'] else '基础状态防火墙'} | 决定性能降速与 License 需求 |",
        f"| 日志留存要求 | {inp['retention_days']} 天 | 按项目需求核实 |",
        f"| 既有安全控制措施 | {', '.join(inp['existing_controls']) if inp['existing_controls'] else '无（新建/全量评估）'} | 用于识别缺口项 |",
        "",
        "## 2. 南北向与东西向安全有效吞吐量核算",
        "",
        f"- **工程冗余系数**: `{tp['headroom_factor']}x`（高可用原则：{tp['ha_sizing_policy']}）",
        f"- **估算并发连接 / 新建速率基线**: `{tp['session_baseline_estimate']['estimated_concurrent_sessions']:,}` 并发会话 / `{tp['session_baseline_estimate']['estimated_new_cps']:,}` CPS（{tp['session_baseline_estimate']['note']}）",
        "",
        "| 流量平面 | 输入带宽 (Gbps) | 需满足 L4 FW 吞吐 (Gbps) | 需满足威胁防护 IPS+AV 吞吐 (Gbps) | 需满足 SSL 解密吞吐 (Gbps) | 候选华为产品族（须 Info-Finder 实查选型） |",
        "| --- | ---: | ---: | ---: | ---: | --- |",
        f"| **南北向边界** | {tp['north_south']['input_egress_gbps']} | {tp['north_south']['required_l4_fw_gbps']} | {tp['north_south']['required_threat_protection_gbps']} | {tp['north_south']['required_ssl_decrypt_gbps']} | {tp['north_south']['candidate_huawei_family']} |",
        f"| **东西向安全资源池** | {tp['east_west_pool']['input_east_west_gbps']} | {tp['east_west_pool']['required_l4_fw_gbps']} | {tp['east_west_pool']['required_threat_protection_gbps']} | {tp['east_west_pool']['required_ssl_decrypt_gbps']} | {tp['east_west_pool']['candidate_huawei_family']} |",
        "",
        "### 选型降速与防幻觉提示",
        "",
    ]
    for warn in tp["derating_warnings"]:
        lines.append(f"- {warn}")

    lines.extend(
        [
            "",
            "## 3. 集中日志审计与态势感知存储核算",
            "",
            f"- **留存口径**：{lg['retention_note']}",
            f"- **EPS 计算口径**: `{lg['eps_formula']}`",
            "",
            "| 指标项 | 估算值 | 说明 |",
            "| --- | --- | --- |",
            f"| 等效安全/网络日志源数量 | {lg['estimated_sec_net_devices']} 台 | 含边界/东西向安全设备、交换机、准入等 |",
            f"| 平均 EPS / 峰值 EPS (3x) | {lg['estimated_avg_eps']} / {lg['estimated_peak_eps']} EPS | 用于核算 HiSec Insight / LogAuditor 吞吐与 License |",
            f"| 单日原始日志量 | {lg['daily_raw_gb']} GB/天 | 按单条事件 {lg['avg_event_bytes']} Bytes 估算 |",
            f"| {lg['effective_retention_days']} 天原始日志总量 | {lg['total_raw_tb']} TB | 未压缩基准量 |",
            f"| 压缩归档容量 (5:1) | {lg['compressed_archive_tb']} TB | 全周期 {lg['effective_retention_days']} 天不可篡改归档 |",
            f"| 热/温索引检索容量 ({lg['hot_index_days']} 天, 1.4x) | {lg['indexed_hot_tb']} TB | 支持秒级检索与关联分析 |",
            f"| 建议可用存储容量 (含 25% 余量) | **{lg['usable_storage_tb']} TB** | 逻辑可用空间下限 |",
            f"| 建议裸盘存储容量 (含 {lg['replica_raid_factor']}x RAID/副本) | **{lg['recommended_raw_disk_tb']} TB** | 采购/扩容物理磁盘参考下限 |",
            f"| 推荐华为平台 | {lg['recommended_platform']} | 实机磁盘上限须在 Info-Finder 实查 |",
            "",
            "## 4. 等保 2.0“一个中心、三重防护”合规矩阵与缺口分析",
            "",
            (
                f"- **缺口统计**: 必选项总计 `{gm['summary']['mandatory_total']}` 项，"
                f"已覆盖 `{gm['summary']['mandatory_covered']}` 项，"
                f"**P0 必补缺口 `{gm['summary']['mandatory_gap']}` 项**"
                f"（其中非华为自有/生态外购类 `{gm['summary']['mandatory_ecosystem_gaps']}` 项）；"
                f"P1 建议补齐 `{gm['summary']['recommended_gap']}` 项"
                f"（含生态外购类 `{gm['summary']['recommended_ecosystem_gaps']}` 项）。"
            ),
            "",
            "| 编号 | 防护域 | 控制要求 | 本级别要求 | 状态 | 优先级 | 华为 2026 产品族 / 生态映射 |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
    )

    req_zh = {"MANDATORY": "必选", "RECOMMENDED": "建议", "OPTIONAL": "按需"}
    for row in gm["controls"]:
        lines.append(
            f"| {row['id']} | {row['domain']} | {row['control']} | {req_zh[row['requirement']]} | "
            f"{row['status']} | {row['priority']} | {row['huawei_products']} |"
        )

    lines.extend(
        [
            "",
            "## 5. Info-Finder & iSecurity 实查验证队列（供 `ego-browser` 执行）",
            "",
            "> **执行纪律**：严禁凭记忆估算具体型号吞吐或 License 编码；请使用 `ego-browser` 逐项核查下表并回填实测数据，遇登录/WAF/验证码立即 `handOff()`。",
            "",
            "| 队列号 | 核验类别 | 候选产品族 | 官方工具入口 | 必查指标 |",
            "| --- | --- | --- | --- | --- |",
        ]
    )
    for item in vq:
        lines.append(
            f"| {item['id']} | {item['category']} | {item['candidate_families']} | "
            f"[{item['portal']}]({item['url']}) | {item['verify_metrics']} |"
        )

    lines.append("")
    return "\n".join(lines)


def parse_args(argv: list[str]) -> tuple[SizingInput, bool, str | None]:
    parser = argparse.ArgumentParser(
        description="Deterministic Huawei MLPS 2.0 (等保 2.0) security sizing & gap-matrix engine."
    )
    parser.add_argument("--input", help="Optional JSON file containing sizing parameters (overridden by explicit CLI flags).")
    parser.add_argument("--level", type=int, choices=[2, 3, 4], help="MLPS 2.0 protection level (2, 3, or 4).")
    parser.add_argument("--egress-gbps", type=float, help="North-South peak egress bandwidth in Gbps.")
    parser.add_argument("--east-west-gbps", type=float, help="East-West DCN inter-zone inspection bandwidth in Gbps.")
    parser.add_argument("--endpoints", type=int, help="Number of office/campus endpoints.")
    parser.add_argument("--servers", type=int, help="Number of physical servers / VMs / core workloads.")
    parser.add_argument(
        "--features",
        help="Comma-separated inspection features (e.g. ips,av,ssl-decrypt,url,sandbox,waf,ddos).",
    )
    parser.add_argument("--retention-days", type=int, help="Project log retention target in days.")
    parser.add_argument("--eps-per-device", type=float, help="Optional override for average EPS per log source.")
    parser.add_argument(
        "--existing-controls",
        help="Comma-separated already deployed controls (e.g. fw,bastion,edr,log_audit).",
    )
    parser.add_argument(
        "--ssl-ratio",
        type=float,
        help="Fraction of traffic requiring SSL/TLS decryption when ssl-decrypt is enabled (default: 0.60).",
    )
    parser.add_argument(
        "--headroom",
        type=float,
        help="Peak/growth headroom multiplier (default: 1.4 for L2, 1.5 for L3, 1.6 for L4).",
    )
    parser.add_argument("--json", action="store_true", help="Output structured JSON instead of Markdown.")
    parser.add_argument("-o", "--output", help="Optional output file path.")

    args = parser.parse_args(argv)

    data: dict[str, Any] = {}
    if args.input:
        data = json.loads(pathlib.Path(args.input).read_text(encoding="utf-8"))

    level = args.level if args.level is not None else int(data.get("level", 3))
    if level not in (2, 3, 4):
        raise SystemExit("ERROR: --level must be 2, 3, or 4.")

    egress_gbps = args.egress_gbps if args.egress_gbps is not None else float(data.get("egress_gbps", 1.0))
    east_west_gbps = args.east_west_gbps if args.east_west_gbps is not None else float(data.get("east_west_gbps", 0.0))
    endpoints = args.endpoints if args.endpoints is not None else int(data.get("endpoints", 200))
    servers = args.servers if args.servers is not None else int(data.get("servers", 30))

    raw_features = args.features if args.features is not None else data.get("features", "ips,av,url")
    features = normalize_list(raw_features, FEATURE_ALIASES)

    retention_days = args.retention_days if args.retention_days is not None else int(data.get("retention_days", 180))
    eps_per_device = args.eps_per_device if args.eps_per_device is not None else data.get("eps_per_device")
    if eps_per_device is not None:
        eps_per_device = float(eps_per_device)

    raw_existing = args.existing_controls if args.existing_controls is not None else data.get("existing_controls", "")
    existing_controls = normalize_list(raw_existing, CONTROL_ALIASES)

    ssl_ratio = args.ssl_ratio if args.ssl_ratio is not None else float(data.get("ssl_ratio", 0.60))
    if not (0.0 <= ssl_ratio <= 1.0):
        raise SystemExit("ERROR: --ssl-ratio must be between 0.0 and 1.0.")

    headroom = args.headroom if args.headroom is not None else float(data.get("headroom", default_headroom_for_level(level)))
    if headroom < 1.0:
        raise SystemExit("ERROR: --headroom must be >= 1.0.")

    if egress_gbps < 0 or east_west_gbps < 0 or endpoints < 0 or servers < 0 or retention_days <= 0:
        raise SystemExit("ERROR: bandwidth/endpoints/servers must be >= 0 and retention-days must be > 0.")

    sizing_input = SizingInput(
        level=level,
        egress_gbps=egress_gbps,
        east_west_gbps=east_west_gbps,
        endpoints=endpoints,
        servers=servers,
        features=features,
        retention_days=retention_days,
        eps_per_device=eps_per_device,
        existing_controls=existing_controls,
        ssl_ratio=ssl_ratio,
        headroom=headroom,
    )
    return sizing_input, args.json, args.output


def main(argv: list[str] | None = None) -> int:
    inp, as_json, output_path = parse_args(sys.argv[1:] if argv is None else argv)

    throughput = compute_throughput_sizing(inp)
    log_sizing = compute_log_sizing(inp)
    gap_matrix = compute_gap_matrix(inp)
    verif_queue = build_verification_queue(inp, throughput, log_sizing, gap_matrix)

    report = {
        "schema_version": "1.0.0",
        "standard": "GB/T 22239-2019 (MLPS 2.0 / 等保 2.0)",
        "input": asdict(inp),
        "throughput_sizing": throughput,
        "log_storage_sizing": log_sizing,
        "mlps_gap_matrix": gap_matrix,
        "infofinder_verification_queue": verif_queue,
    }

    rendered = json.dumps(report, ensure_ascii=False, indent=2) if as_json else render_markdown(report)
    if output_path:
        out_p = pathlib.Path(output_path)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        with out_p.open("x", encoding="utf-8") as report_file:
            report_file.write(rendered)
        print(f"Wrote MLPS 2.0 sizing report to {out_p}")
    else:
        print(rendered)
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
