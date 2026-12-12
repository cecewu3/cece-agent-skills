---
name: huawei-cloudfabric-dcn-planning
description: Plan Huawei CloudFabric SDN Data Center Networks (EVPN-VXLAN with iMaster NCE-Fabric) and AI Fabric lossless Ethernet (RoCEv2 with PFC/ECN/iLossless for GPU clusters) through a structured 4-round requirements interview, deterministic Spine-Leaf oversubscription, Underlay IP/Loopback, BGP ASN, EVPN L2/L3 VNI/RD/RT, and GPU rail-topology calculations, plus hardware & buffer verification handoffs via huawei-datacom-advisor and Huawei Support CloudFabric Bookshelf. Trigger whenever the user asks to design a Huawei CloudFabric SDN DCN, EVPN-VXLAN Spine-Leaf fabric, iMaster NCE-Fabric underlay/overlay LLD, or AI/HPC RoCEv2 lossless GPU network on CloudEngine 16800/9800/6800 switches. Do NOT use for traditional partitioned L2 M-LAG / pure-routing IP DCN via O3 GT2021113004 (use huawei-dcn-network-planning instead).
compatibility: Requires Python 3.8+ (standard library only for calc_fabric_plan.py). Composes with huawei-datacom-advisor (for CE hardware/interface-split/optics specs), huawei-boq-review, huawei-lld-to-config, and huawei-config-security-audit.
metadata:
  author: wuchenchen
  version: "1.0.0"
  platform: huawei-cloudfabric-nce-fabric
license: MIT
---

# Huawei CloudFabric SDN (EVPN-VXLAN) & AI Fabric (RoCEv2) DCN Planning

[使用说明](README.md) · [来源与改编说明](UPSTREAM.md)

首次用本地工具或切换环境时，在技能目录运行 `python3 scripts/check_env.py`。纯问答可跳过。没有终端或 Python 时标明未检测，先做人工复核。

缺环境时先找已有解释器。获准后从可信来源补齐 Python，缺随包文件则复核同版技能后补装。完成后重跑本项检查。需要文档依赖时可从已装的华为 Stack 入口用 `scripts/setup_env.py` 预览。

Use this skill to design **Huawei CloudFabric SDN Data Center Networks** (**MP-BGP EVPN-VXLAN + iMaster NCE-Fabric**) and **AI Fabric lossless Ethernet (RoCEv2)** GPU/HPC fabrics, complementing **`huawei-dcn-network-planning`** (which is strictly scoped to traditional/partitioned IP DCN via O3 `GT2021113004`).

## Skill Boundaries & Handoff Matrix

| DCN Architecture | Route To |
| --- | --- |
| **CloudFabric SDN** (EVPN-VXLAN, Distributed Anycast Gateway, iMaster NCE-Fabric) or **AI Fabric** (RoCEv2 / PFC / ECN / GPU Rail-Optimized) | **This skill (`huawei-cloudfabric-dcn-planning`)** |
| **Traditional / Partitioned IP DCN** (Two-tier M-LAG VLAN or Spine-Leaf pure L3 via O3 `GT2021113004`) | `huawei-dcn-network-planning` |
| CloudEngine port counts, 100G/400G breakout (`接口拆分`), optical transceivers, power/heat specs | `huawei-datacom-advisor` |
| BOQ completeness check before procurement | `huawei-boq-review` |
| Batch `.cfg` rendering & security audit from finalized LLD | `huawei-lld-to-config` → `huawei-config-security-audit` |

## Zero-Hallucination & Engineering Guardrails

1. **Never Fabricate Hardware Buffer Sizes, Port Capacities, or Model-Specific ECN Thresholds**: CloudEngine switch models (`CE16800` / `CE9800` / `CE8800` / `CE6800`), line-card port counts, breakout rules, and **exact model/version ECN/WRED/PFC headroom buffer thresholds** MUST be verified via **`huawei-datacom-advisor`** (`hardwarecenter`, `interface_split_tool`, `speccenter`) and the official **CloudFabric Data Center Network Solution Bookshelf** on `support.huawei.com`. Always mark unverified hardware/buffer values explicitly as **`[待人工核对]`**.
2. **AI Fabric Non-Blocking Redline**: GPU training fabrics (RoCEv2) target **1:1 non-blocking** East-West bandwidth (`oversubscription <= 1.0`) and strict **NIC-to-Switch DSCP/CoS/PFC priority alignment**. Surface any oversubscription `> 1.0` as a P0 architectural warning.
3. **NCE-Fabric Simulation Before Rollout**: In CloudFabric deployments managed by iMaster NCE-Fabric, record the simulation and ZTP checks for a separately authorized change. Planning approval covers the local design. Never contact the controller, import designs, push configurations or claim a hardware simulation result as part of this calculation.

---

## End-to-End Workflow

### Pre-Flight: Local Tools

```bash
python3 scripts/check_env.py
```

When using the Python helper, confirm all **`REQ`** items (`Python >= 3.8`, `scripts/calc_fabric_plan.py`) report `PASS`.

---

### Phase 0: 4-Round Dependency-Tree Interview Gate (`grilling` Protocol)

Use only the files identified for this project, such as an approved BOQ or rack/server/GPU inventory. Keep topology and addressing local unless the user approves transfer to a named destination. Ask only unresolved frontier questions (numbered, with `➡️` defaults; see [assets/cloudfabric-intake-template.md](assets/cloudfabric-intake-template.md)):

- **Round 1 — Fabric Mode & Scale**: General Cloud **EVPN-VXLAN** vs **AI Fabric (RoCEv2 GPU cluster)** vs Dual-Plane; Spine count, Leaf count (Compute / Border / Service Leaf), server/GPU node count, NIC count & speed per host (`25G`/`100G`/`200G`/`400G`), Spine-Leaf uplink speed & links per Leaf-Spine pair, target oversubscription (`<= 3:1` general cloud; `1:1` AI Fabric).
- **Round 2 — Underlay & Overlay Architecture**: Underlay protocol (`eBGP` ➡️ default for large multi-pod vs `OSPF`), Underlay P2P mask (`/31` ➡️ default vs `/30`), Loopback0 (Router-ID) & Loopback1 (VTEP) CIDRs, multi-homing (`M-LAG` vs `EVPN ESI`), private BGP ASN allocation strategy (shared Spine ASN + per-Leaf/pair 4-byte ASN), Tenant L3-VNI / BD L2-VNI counts & RD/RT scheme.
- **Round 3 — Controller, Security & AI Lossless QoS**: iMaster NCE-Fabric deployment mode (3-node HA cluster, Southbound/Northbound/Internal planes), Border Leaf WAN/DCI peering, Service Leaf FW/LB service-chaining; *(AI Fabric only)*: GPUs per node (e.g., 8), rail-optimized vs standard Fat-Tree, RoCEv2 DSCP/PFC priority class (e.g., DSCP 26 / Priority 3 or 4 — align with NIC driver!), PFC deadlock detection, and ECN/iLossless verification target.
- **Round 4 — Hardware Models & Deliverables**: Candidate CloudEngine Spine/Leaf models (to cross-check via `huawei-datacom-advisor`), desired outputs (Markdown/JSON Fabric Plan, LLD QA Checklist, BOQ verification handoff).

Print a concise **《CloudFabric / AI Fabric 架构参数确认表》** and confirm before proceeding.

---

### Phase 1: Deterministic Capacity, IP/ASN/VNI Calculation (`scripts/calc_fabric_plan.py`)

Run the bundled zero-dependency Python fabric calculator:

```bash
# General Cloud EVPN-VXLAN example:
python3 scripts/calc_fabric_plan.py \
  --spines 2 --leaves 8 \
  --uplinks-per-spine 2 --uplink-speed-gbps 400 \
  --downlink-hosts-per-leaf 24 --host-nics 2 --host-speed-gbps 25 \
  --tenants 4 --bds-per-tenant 3 \
  --p2p-cidr 192.0.2.0/24 --lo0-cidr 198.51.100.0/24 --lo1-cidr 203.0.113.0/24 \
  -o "cloudfabric_lld_plan.md"

# AI Fabric RoCEv2 non-blocking GPU cluster example:
python3 scripts/calc_fabric_plan.py \
  --ai-fabric --gpus-per-node 8 --gpu-nodes 16 \
  --spines 4 --leaves 8 \
  --uplinks-per-spine 4 --uplink-speed-gbps 400 \
  --downlink-hosts-per-leaf 16 --host-nics 1 --host-speed-gbps 400 \
  --tenants 1 --bds-per-tenant 1 \
  -o "aifabric_rocev2_plan.md"
```

*(Also supports `--spec <plan.json>` and `--json` output.)*

What `calc_fabric_plan.py` deterministically computes & validates:
1. Total Spine-Leaf links, Spine port consumption per Spine, Leaf uplink vs downlink bandwidth, and **East-West oversubscription ratio** (flags P0 warning if `--ai-fabric` oversubscription `> 1.0`);
2. In-plan allocations of `Loopback0` (Router-ID), `Loopback1` (VTEP NVE), and `/31` (or `/30`) Underlay P2P link IP allocations (validating CIDR capacity via `ipaddress`);
3. BGP ASN map (Spine shared ASN + per-Leaf ASN), collision warnings and a draft **Tenant L3-VNI / BD L2-VNI / RD / Import-Export RT** matrix;
4. *(AI Fabric mode)* Leaf-count/GPU-count divisibility check; verify actual NIC cabling separately and lossless RoCEv2 QoS planning table with explicit `[待人工核对]` markers for model-specific ECN/WRED buffer thresholds.

---

### Phase 2: Hardware & Official Bookshelf Ground-Truth Cross-Check

Consult [references/evpn-vxlan-design-guide.md](references/evpn-vxlan-design-guide.md) and [references/ai-fabric-rocev2-guide.md](references/ai-fabric-rocev2-guide.md), then chain to **`huawei-datacom-advisor`** to verify:
- CloudEngine Spine/Leaf port density, power/heat (`hardware-configuration-tool`), breakout constraints (`interface_split_tool`), and high-speed optical transceivers (`hardwarecenter`);
- Target VRP8/YunShan & iMaster NCE-Fabric version compatibility and exact RoCEv2 ECN/PFC thresholds from `support.huawei.com` CloudFabric Bookshelf.

---

### Phase 3: QA Sign-Off & Downstream Delivery Handoff

1. Verify every item in [assets/cloudfabric-lld-checklist.md](assets/cloudfabric-lld-checklist.md).
2. Deliver the complete HLD/LLD parameter package + `huawei-datacom-advisor` verified constraints (explicitly marking any unverified buffer/model specs as `[待人工核对]`).
3. Hand off downstream as needed: BOQ check (`huawei-boq-review`), batch CLI generation (`huawei-lld-to-config`), or pre-deployment audit (`huawei-config-security-audit`).

---

## References, Scripts & Assets

- [scripts/check_env.py](scripts/check_env.py) — Zero-dependency Python pre-flight checker.
- [scripts/calc_fabric_plan.py](scripts/calc_fabric_plan.py) — Deterministic Spine-Leaf oversubscription, Underlay `/31` & Loopback allocator, BGP ASN / EVPN VNI-RD-RT planner, and AI Fabric RoCEv2 calculator.
- [references/evpn-vxlan-design-guide.md](references/evpn-vxlan-design-guide.md) — CloudFabric EVPN-VXLAN Underlay/Overlay, Distributed Anycast Gateway, M-LAG vs ESI, Border/Service Leaf, and iMaster NCE-Fabric guide.
- [references/ai-fabric-rocev2-guide.md](references/ai-fabric-rocev2-guide.md) — AI Fabric lossless RoCEv2, PFC/ECN/iLossless, Rail-Optimized GPU fabric design, and Support Bookshelf verification checklist.
- [assets/cloudfabric-intake-template.md](assets/cloudfabric-intake-template.md) — Phase 0 4-round intake template.
- [assets/cloudfabric-lld-checklist.md](assets/cloudfabric-lld-checklist.md) — Post-design CloudFabric & AI Fabric QA checklist.

## 客户文件选用

Fabric 评审用 B10，按适用范围填写双归、控制器版本和无损业务依据，传统 IP DCN 另核对拓扑。

只做问答时直接回答。需要交付文件时，在已安装的 `huawei-network-stack` 中按 `references/proposal-delivery.md` 选用模板。常用组合为 `--expert huawei-cloudfabric-dcn-planning`，特定阶段用 `--pick` 限定编号。将获准证据和待核项交给主会话统一填写，原厂导出件保留原样。缺少文档组件时给出同字段的文字稿并说明缺口。
