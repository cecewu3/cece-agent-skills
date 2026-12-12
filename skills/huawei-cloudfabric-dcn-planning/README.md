# 华为 CloudFabric 与智算数据中心规划

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

基于 [Agent Skills 规范](https://agentskills.io/specification) 编写的**华为 CloudFabric 云数据中心（EVPN-VXLAN / iMaster NCE-Fabric）与 AI Fabric 智算无损网络（RoCEv2）规划设计 Skill**，精准补齐传统 IP DCN Skill（`huawei-dcn-network-planning`）未覆盖的云化 SDN 与智算中心场景。

---

### 目录结构

```text
huawei-cloudfabric-dcn-planning/
├── SKILL.md                                     # Agent 技能主规范（4 轮访谈、确定性算力/资源规划与官参核验闭环）
├── UPSTREAM.md                                  # 来源与改编说明
├── LICENSE                                      # 包内许可
├── README.md                                    # 人类阅读版安装与使用说明
├── scripts/
│   ├── check_env.py                             # 零依赖 Python 本地环境预检脚本
│   └── calc_fabric_plan.py                      # 零依赖 Spine-Leaf 收敛比、Underlay/Loopback、ASN/VNI/RD/RT 与 RoCEv2 计算器
├── references/
│   ├── evpn-vxlan-design-guide.md               # CloudFabric EVPN-VXLAN Underlay/Overlay/ESI/M-LAG 与 NCE-Fabric 设计指南
│   └── ai-fabric-rocev2-guide.md                # AI Fabric RoCEv2 无损以太网、PFC/ECN/iLossless 与 Rail-Optimized 智算指南
└── assets/
    ├── cloudfabric-intake-template.md           # Phase 0 4 轮需求采集表
    └── cloudfabric-lld-checklist.md             # 交付前 CloudFabric / AI Fabric LLD 质量自查清单
```

---

## 如何使用

首次用本地工具或切换环境时，在技能目录运行 `python3 scripts/check_env.py`。纯问答可跳过。没有终端或 Python 时标明未检测，先做人工复核。

点名 `huawei-cloudfabric-dcn-planning`，说明是 EVPN-VXLAN 云数据中心还是 RoCEv2 智算网络，给出设备数量、互联方式、上下联速率及地址池。普通对话可以整理需求与缺项。有 Python 时可运行 `python3 scripts/check_env.py` 及下列离线计算器。控制器仿真、ZTP 与上线需交给获独立变更授权的实施人员。

以下命令从技能目录执行，需要 Python 3.8+ 标准库，Windows 可将 `python3` 改为 `py` 或 `python`。

### 独立使用确定性 Fabric 参数计算器

缺省地址为 RFC 5737 文档网段。正式规划须采用经批准的地址池，与现网台账逐项比对标识。单次最多展开 65,536 条互联，Markdown 展示前 24 条，JSON 保留所有链路。

```bash
# 通用云 EVPN-VXLAN Spine-Leaf 规划（自动校验 CIDR 容量、收敛比并生成 IP/ASN/VNI/RD/RT 草表并列出冲突或待复核项）
python3 scripts/calc_fabric_plan.py \
  --spines 2 --leaves 8 --uplinks-per-spine 2 --uplink-speed-gbps 400 \
  --downlink-hosts-per-leaf 24 --host-nics 2 --host-speed-gbps 25 \
  --tenants 4 --bds-per-tenant 3 -o cloudfabric_plan.md

# AI Fabric RoCEv2 无损智算集群（计算 1:1 目标带宽与 Leaf/GPU 数量的对齐条件）
python3 scripts/calc_fabric_plan.py \
  --ai-fabric --gpus-per-node 8 --gpu-nodes 16 \
  --spines 4 --leaves 8 --uplinks-per-spine 4 --uplink-speed-gbps 400 \
  --downlink-hosts-per-leaf 16 --host-nics 1 --host-speed-gbps 400 \
  -o aifabric_plan.md
```

指定 `-o` 时请给新的文件名，已有目标文件会受到保护。

## 使用案例

```text
使用 huawei-cloudfabric-dcn-planning 离线核算一个合成 EVPN-VXLAN 网络。
2 台 Spine、4 台 Leaf，每一对 Spine 与 Leaf 之间有 1 条 100 Gbps 链路。每台 Leaf 接 8 个 25 Gbps 下联口；有 2 个租户，每个租户 2 个 BD。
给出端口与带宽表、/31 互联数量、L2/L3 VNI 和待查项。使用工具的文档示例地址池，本次不连接控制器。
```

应算出总计 8 条互联，每台 Spine 用 4 个端口，每台 Leaf 上行、下行均为 200 Gbps，容量比为 1:1。应有 2 个 L3 VNI、4 个 L2 VNI。实际丢包、时延、设备兼容性需要另外核验。
