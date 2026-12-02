#!/usr/bin/env python3
"""Deterministic CloudFabric (EVPN-VXLAN) & AI Fabric (RoCEv2) LLD parameter
calculator and conflict validator.

Uses Python standard library only (ipaddress + json + argparse). Computes:
  1. Spine-Leaf link totals, Spine port usage, and East-West oversubscription ratio
  2. Non-overlapping Loopback0 (Router-ID), Loopback1 (VTEP), and /31 or /30 P2P subnets
  3. Collision-free BGP ASN map and Tenant L3-VNI / BD L2-VNI / RD / RT table
  4. AI Fabric RoCEv2 non-blocking & GPU rail-topology checks
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import math
import pathlib
import sys
from typing import Any


def build_plan(cfg: dict[str, Any]) -> dict[str, Any]:
    integer_fields = ("spines", "leaves", "uplinks_per_spine", "downlink_hosts_per_leaf", "host_nics",
                      "tenants", "bds_per_tenant", "p2p_prefix", "spine_asn", "leaf_asn_start",
                      "l3_vni_start", "l2_vni_start", "gpus_per_node", "gpu_nodes", "spine_port_cap")
    for key in integer_fields:
        if key in cfg and (type(cfg[key]) is not int or cfg[key] < (0 if key == "gpu_nodes" else 1)):
            raise ValueError(f"Invalid integer for {key}: {cfg[key]!r}")
    if type(cfg["ai_fabric"]) is not bool:
        raise ValueError("ai_fabric must be true or false")
    spines = int(cfg["spines"])
    leaves = int(cfg["leaves"])
    uplinks_per_spine = int(cfg["uplinks_per_spine"])
    uplink_speed = float(cfg["uplink_speed_gbps"])
    hosts_per_leaf = int(cfg["downlink_hosts_per_leaf"])
    host_nics = int(cfg["host_nics"])
    host_speed = float(cfg["host_speed_gbps"])
    tenants = int(cfg["tenants"])
    bds_per_tenant = int(cfg["bds_per_tenant"])
    p2p_prefix = int(cfg["p2p_prefix"])
    spine_asn = int(cfg["spine_asn"])
    leaf_asn_start = int(cfg["leaf_asn_start"])
    l3_vni_start = int(cfg["l3_vni_start"])
    l2_vni_start = int(cfg["l2_vni_start"])
    ai_fabric = bool(cfg["ai_fabric"])
    gpus_per_node = int(cfg.get("gpus_per_node", 8))
    gpu_nodes = int(cfg.get("gpu_nodes", 0))
    spine_port_cap = int(cfg.get("spine_port_cap", 64))
    if not all(math.isfinite(speed) and speed > 0 for speed in (uplink_speed, host_speed)):
        raise ValueError("Link speeds must be finite and positive")
    if p2p_prefix not in (30, 31):
        raise ValueError("P2P prefix must be 30 or 31")
    if max(spine_asn, leaf_asn_start + leaves - 1) >= 4294967295:
        raise ValueError("ASN outside supported range")
    for reserved in (23456, 65535):
        if spine_asn == reserved or leaf_asn_start <= reserved < leaf_asn_start + leaves:
            raise ValueError(f"Generated ASN range contains reserved AS {reserved}")
    largest_vni = max(l3_vni_start + tenants - 1, l2_vni_start + tenants * bds_per_tenant - 1)
    if largest_vni > 16777215:
        raise ValueError("VNI exceeds 24-bit limit")
    vlan_stride = max(50, bds_per_tenant)
    if 100 + (tenants - 1) * vlan_stride + bds_per_tenant > 4094:
        raise ValueError("Generated VLAN range exceeds 4094; supply a separate VLAN mapping design")

    warnings: list[dict[str, str]] = []

    # 1. Topology & Oversubscription Math
    total_fabric_links = spines * leaves * uplinks_per_spine
    if total_fabric_links > 65536:
        raise ValueError("A single plan supports up to 65,536 explicit fabric links")
    ports_per_spine = leaves * uplinks_per_spine
    uplink_ports_per_leaf = spines * uplinks_per_spine
    downlink_ports_per_leaf = hosts_per_leaf * host_nics

    leaf_uplink_bw_gbps = uplink_ports_per_leaf * uplink_speed
    leaf_downlink_bw_gbps = downlink_ports_per_leaf * host_speed
    oversub_ratio = leaf_downlink_bw_gbps / leaf_uplink_bw_gbps
    if not all(map(math.isfinite, (leaf_uplink_bw_gbps, leaf_downlink_bw_gbps, oversub_ratio))):
        raise ValueError("Calculated bandwidth exceeds the numeric range")

    if ports_per_spine > spine_port_cap:
        warnings.append(
            {
                "severity": "P0",
                "area": "Spine Capacity",
                "message": f"Each Spine requires {ports_per_spine} fabric ports, exceeding configured --spine-port-cap ({spine_port_cap}). Verify Spine port density, Leaf count, and links per pair.",
            }
        )
    if ai_fabric and oversub_ratio > 1.0:
        warnings.append(
            {
                "severity": "P0",
                "area": "AI Fabric Blocking",
                "message": f"AI Fabric East-West oversubscription is {oversub_ratio}:1 (> 1:1 non-blocking target). Increase Spine count or uplink speed/count for lossless RoCEv2 GPU training.",
            }
        )
    elif not ai_fabric and oversub_ratio > 4.0:
        warnings.append(
            {
                "severity": "P1",
                "area": "Oversubscription",
                "message": f"General Cloud oversubscription ratio is {oversub_ratio}:1 (> 4:1 typical enterprise target). Confirm East-West traffic model.",
            }
        )

    # 2. Loopback0 (Router-ID) & Loopback1 (VTEP) Allocation
    lo0_net = ipaddress.IPv4Network(cfg["lo0_cidr"])
    lo1_net = ipaddress.IPv4Network(cfg["lo1_cidr"])
    p2p_net = ipaddress.IPv4Network(cfg["p2p_cidr"])
    if lo0_net.overlaps(lo1_net) or lo0_net.overlaps(p2p_net) or lo1_net.overlaps(p2p_net):
        raise ValueError("Loopback0, VTEP, and P2P address pools overlap")

    total_nodes = spines + leaves
    for pool, needed in ((lo0_net, total_nodes), (lo1_net, leaves)):
        usable = pool.num_addresses if pool.prefixlen >= 31 else pool.num_addresses - 2
        if usable < needed:
            raise ValueError(f"{pool} has {usable} usable addresses, need {needed}")
    lo0_hosts = iter(lo0_net.hosts())
    lo1_hosts = iter(lo1_net.hosts())
    if p2p_net.num_addresses // (1 << (32 - p2p_prefix)) < total_fabric_links:
        raise ValueError(f"{p2p_net} cannot supply {total_fabric_links} /{p2p_prefix} links")
    p2p_subnets = p2p_net.subnets(new_prefix=p2p_prefix)

    nodes: list[dict[str, Any]] = []
    for s in range(1, spines + 1):
        nodes.append(
            {
                "hostname": f"DC-Spine-{s:02d}",
                "role": "Spine",
                "bgp_asn": spine_asn,
                "loopback0": f"{next(lo0_hosts)}/32",
                "loopback1_vtep": "-",
            }
        )

    for l in range(1, leaves + 1):
        asn = leaf_asn_start + (l - 1)
        if asn == spine_asn:
            warnings.append({"severity": "P0", "area": "BGP ASN", "message": f"Leaf-{l:02d} ASN {asn} collides with Spine ASN {spine_asn}."})
        nodes.append(
            {
                "hostname": f"DC-Leaf-{l:02d}",
                "role": "Leaf",
                "bgp_asn": asn,
                "loopback0": f"{next(lo0_hosts)}/32",
                "loopback1_vtep": f"{next(lo1_hosts)}/32",
            }
        )

    # 3. P2P Underlay Links
    p2p_links: list[dict[str, str]] = []
    link_i = 0
    for l in range(1, leaves + 1):
        for s in range(1, spines + 1):
            for u in range(1, uplinks_per_spine + 1):
                sub = next(p2p_subnets)
                link_i += 1
                if p2p_prefix == 31:
                    ip_a, ip_b = str(sub.network_address), str(sub.broadcast_address)
                else:
                    hosts = list(sub.hosts())
                    ip_a, ip_b = str(hosts[0]), str(hosts[1])
                p2p_links.append(
                    {
                        "link_id": f"L{link_i:03d}",
                        "leaf": f"DC-Leaf-{l:02d}",
                        "spine": f"DC-Spine-{s:02d}",
                        "bundle_idx": str(u),
                        "subnet": str(sub),
                        "leaf_ip": f"{ip_a}/{p2p_prefix}",
                        "spine_ip": f"{ip_b}/{p2p_prefix}",
                    }
                )

    # 4. EVPN VNI / RD / RT Matrix
    evpn_plan: list[dict[str, Any]] = []
    used_vnis: set[int] = set()
    cur_l2 = l2_vni_start
    # IPv4-admin RDs and four-octet ASN-admin RTs use a 16-bit local value.
    if largest_vni > 65535:
        warnings.append({"severity": "P1", "area": "RD/RT encoding",
                         "message": "VPN identifiers above 65535 need a separate RD local value; also review RTs when using a four-octet ASN."})

    def rd(vni: int) -> str:
        return f"<Leaf-Lo0>:{vni}" if vni <= 65535 else "<assign-RD>"

    def rt(vni: int) -> str:
        return f"{spine_asn}:{vni}" if spine_asn <= 65535 or vni <= 65535 else "<assign-RT>"
    for t in range(1, tenants + 1):
        l3_vni = l3_vni_start + (t - 1)
        if l3_vni in used_vnis:
            warnings.append({"severity": "P0", "area": "EVPN VNI", "message": f"L3-VNI collision on {l3_vni}."})
        used_vnis.add(l3_vni)
        bds = []
        for b in range(1, bds_per_tenant + 1):
            l2_vni = cur_l2
            cur_l2 += 1
            if l2_vni in used_vnis:
                warnings.append({"severity": "P0", "area": "EVPN VNI", "message": f"L2-VNI collision on {l2_vni}."})
            used_vnis.add(l2_vni)
            bds.append(
                {
                    "bd_id": l2_vni,
                    "l2_vni": l2_vni,
                    "vlan_id": 100 + (t - 1) * vlan_stride + b,
                    "rd": rd(l2_vni),
                    "rt_import_export": rt(l2_vni),
                }
            )
        evpn_plan.append(
            {
                "vpn_instance": f"VPN_Tenant_{t:02d}",
                "l3_vni": l3_vni,
                "l3_rd": rd(l3_vni),
                "l3_rt": rt(l3_vni),
                "bridge_domains": bds,
            }
        )

    # 5. AI Fabric RoCEv2 Section
    ai_section: dict[str, Any] | None = None
    if ai_fabric:
        rail_aligned = leaves >= gpus_per_node and (leaves % gpus_per_node == 0)
        if not rail_aligned:
            warnings.append(
                {
                    "severity": "P1",
                    "area": "GPU Rail Alignment",
                    "message": f"Leaf count ({leaves}) is not a multiple of GPUs/node ({gpus_per_node}); standard Rail-Optimized GPU topology pairs each GPU rail cleanly to dedicated Leaf groups.",
                }
            )
        ai_section = {
            "gpus_per_node": gpus_per_node,
            "gpu_nodes": gpu_nodes,
            "total_gpus": gpus_per_node * gpu_nodes,
            "rail_aligned": rail_aligned,
            "lossless_qos_template": {
                "rocev2_dscp": "26 (AF31) [对齐服务器网卡驱动配置]",
                "pfc_priority": "Priority 3 (Lossless Queue 3)",
                "pfc_deadlock_detect": "Enabled (必开防死锁检测与恢复)",
                "ecn_wred_thresholds": "[待人工核对 — 须按 CloudEngine 实际型号与华为 Support Bookshelf 实测基线填写]",
                "ilossless_ai_ecn": "建议在支持智能无损算法 (iLossless / AI ECN) 的 CE 机型上启用并结合 NCE-Fabric 仿真验证",
            },
        }

    return {
        "mode": "AI-Fabric-RoCEv2" if ai_fabric else "CloudFabric-EVPN-VXLAN",
        "capacity": {
            "spines": spines,
            "leaves": leaves,
            "uplinks_per_leaf_spine_pair": uplinks_per_spine,
            "total_fabric_links": total_fabric_links,
            "fabric_ports_per_spine": ports_per_spine,
            "uplink_ports_per_leaf": uplink_ports_per_leaf,
            "downlink_ports_per_leaf": downlink_ports_per_leaf,
            "leaf_uplink_bw_gbps": leaf_uplink_bw_gbps,
            "leaf_downlink_bw_gbps": leaf_downlink_bw_gbps,
            "oversubscription_ratio": oversub_ratio,
        },
        "warnings": warnings,
        "nodes": nodes,
        "p2p_links_total": len(p2p_links),
        "p2p_links_sample": p2p_links[:24],
        "p2p_links": p2p_links,
        "evpn_plan": evpn_plan,
        "ai_fabric": ai_section,
    }


def render_markdown(plan: dict[str, Any]) -> str:
    cap = plan["capacity"]
    out = [
        f"# 华为 {plan['mode']} 架构容量与资源规划表",
        "",
        "## 1. 拓扑规模与收敛比核算",
        "| 指标 | 数值 |",
        "| --- | --- |",
        f"| Spine / Leaf 数量 | `{cap['spines']}` Spine × `{cap['leaves']}` Leaf |",
        f"| Spine-Leaf 互联总链路数 | `{cap['total_fabric_links']}` 条（每对 Spine-Leaf `{cap['uplinks_per_leaf_spine_pair']}` 条） |",
        f"| 单台 Spine 消耗下行端口数 | `{cap['fabric_ports_per_spine']}` 口 |",
        f"| 单台 Leaf 上行 / 下行端口数 | `{cap['uplink_ports_per_leaf']}` 上行口 / `{cap['downlink_ports_per_leaf']}` 下行口 |",
        f"| 单台 Leaf 上行 / 下行总带宽 | `{cap['leaf_uplink_bw_gbps']:.0f}` Gbps / `{cap['leaf_downlink_bw_gbps']:.0f}` Gbps |",
        f"| **东西向收敛比** | **`{cap['oversubscription_ratio']}:1`** |",
        "",
    ]

    if plan["warnings"]:
        out.append("## 2. 架构风险预警")
        for w in plan["warnings"]:
            out.append(f"- **{w['severity']} [{w['area']}]**：{w['message']}")
        out.append("")

    out.append("## 3. 节点 Loopback 与 BGP ASN 规划")
    out.append("| 设备名称 | 角色 | BGP ASN | Loopback0 (Router-ID) | Loopback1 (VTEP NVE) |")
    out.append("| --- | --- | --- | --- | --- |")
    for n in plan["nodes"]:
        out.append(f"| `{n['hostname']}` | {n['role']} | `{n['bgp_asn']}` | `{n['loopback0']}` | `{n['loopback1_vtep']}` |")
    out.append("")

    out.append(f"## 4. Underlay 互联地址规划（共 {plan['p2p_links_total']} 条，展示前 {len(plan['p2p_links_sample'])} 条）")
    out.append("| 链路编号 | Leaf | Spine | 互联子网 | Leaf IP | Spine IP |")
    out.append("| --- | --- | --- | --- | --- | --- |")
    for lk in plan["p2p_links_sample"]:
        out.append(f"| `{lk['link_id']}` | `{lk['leaf']}` | `{lk['spine']}` | `{lk['subnet']}` | `{lk['leaf_ip']}` | `{lk['spine_ip']}` |")
    out.append("")

    out.append("## 5. EVPN-VXLAN 租户与 VNI / RD / RT 规划")
    out.append("| 租户 VPN 实例 | L3-VNI | L3 RT | BD / L2-VNI | 映射 VLAN | L2 RT |")
    out.append("| --- | --- | --- | --- | --- | --- |")
    for t in plan["evpn_plan"]:
        for bd in t["bridge_domains"]:
            out.append(
                f"| `{t['vpn_instance']}` | `{t['l3_vni']}` | `{t['l3_rt']}` | `{bd['l2_vni']}` | `{bd['vlan_id']}` | `{bd['rt_import_export']}` |"
            )
    out.append("")

    if plan["ai_fabric"]:
        ai = plan["ai_fabric"]
        out.append("## 6. AI Fabric RoCEv2 无损参数基线")
        out.append(f"- **GPU 规模**：`{ai['gpu_nodes']}` 节点 × `{ai['gpus_per_node']}` 卡 = `{ai['total_gpus']}` GPUs | **Rail 对齐**：`{ai['rail_aligned']}`")
        for k, v in ai["lossless_qos_template"].items():
            out.append(f"- **`{k}`**：{v}")
        out.append("")

    return "\n".join(out)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="Calculate Huawei CloudFabric EVPN-VXLAN & AI Fabric RoCEv2 LLD parameters."
    )
    parser.add_argument("--spec", help="Optional JSON spec file overriding CLI parameters.")
    parser.add_argument("--spines", type=int, default=2)
    parser.add_argument("--leaves", type=int, default=4)
    parser.add_argument("--uplinks-per-spine", type=int, default=2)
    parser.add_argument("--uplink-speed-gbps", type=float, default=100.0)
    parser.add_argument("--downlink-hosts-per-leaf", type=int, default=16)
    parser.add_argument("--host-nics", type=int, default=2)
    parser.add_argument("--host-speed-gbps", type=float, default=25.0)
    parser.add_argument("--spine-port-cap", type=int, default=64)
    parser.add_argument("--tenants", type=int, default=2)
    parser.add_argument("--bds-per-tenant", type=int, default=2)
    parser.add_argument("--p2p-cidr", default="192.0.2.0/24")
    parser.add_argument("--p2p-prefix", type=int, choices=(30, 31), default=31)
    parser.add_argument("--lo0-cidr", default="198.51.100.0/24")
    parser.add_argument("--lo1-cidr", default="203.0.113.0/24")
    parser.add_argument("--spine-asn", type=int, default=65000)
    parser.add_argument("--leaf-asn-start", type=int, default=65101)
    parser.add_argument("--l3-vni-start", type=int, default=50001)
    parser.add_argument("--l2-vni-start", type=int, default=10001)
    parser.add_argument("--ai-fabric", action="store_true")
    parser.add_argument("--gpus-per-node", type=int, default=8)
    parser.add_argument("--gpu-nodes", type=int, default=0)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("-o", "--output", help="Optional output file path.")
    args = parser.parse_args(argv[1:])

    cfg = vars(args).copy()
    try:
        if args.spec:
            with pathlib.Path(args.spec).expanduser().open("rb") as spec_file:
                raw = spec_file.read(1024 * 1024 + 1)
            if len(raw) > 1024 * 1024:
                raise ValueError("Spec exceeds 1 MiB")
            spec_data = json.loads(raw)
            if not isinstance(spec_data, dict) or set(spec_data) - (set(cfg) - {"spec", "output", "json"}):
                raise ValueError("Expected a JSON object containing only fabric parameters")
            cfg.update(spec_data)
        plan = build_plan(cfg)
    except Exception as exc:  # noqa: BLE001
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    rendered = json.dumps(plan, ensure_ascii=False, indent=2) if args.json else render_markdown(plan)
    if args.output:
        out_path = pathlib.Path(args.output).expanduser()
        try:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            with out_path.open("x", encoding="utf-8") as output:
                output.write(rendered)
        except OSError as exc:
            print(f"[ERROR] Cannot create new output: {exc}", file=sys.stderr)
            return 1
        print(f"Wrote fabric plan to {out_path}", file=sys.stderr)
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main(sys.argv))
