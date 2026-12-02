# Huawei CloudFabric / AI Fabric 前置需求采集表（Phase 0）

- **Round 1 — 场景与规模**：
  - [ ] 模式：`CloudFabric 通用云 EVPN-VXLAN` / `AI Fabric RoCEv2 智算无损网络` / `双平面混合`
  - [ ] Spine / Leaf 数量、单 Leaf 下联服务器/GPU 节点数、网卡数与速率（25G/100G/200G/400G）、目标收敛比
- **Round 2 — Underlay & Overlay 参数**：
  - [ ] Underlay 协议（`eBGP` ➡️ 推荐 / `OSPF`）、互联掩码（`/31` ➡️ 推荐 / `/30`）
  - [ ] Loopback0 / Loopback1 (VTEP) / Underlay P2P 地址池 CIDR
  - [ ] 双归模式（`M-LAG` vs `EVPN ESI`）、私网 BGP AS 号段、租户数量与每租户 BD/L2-VNI 数量
- **Round 3 — 控制器、边界安全与无损参数**：
  - [ ] iMaster NCE-Fabric 集群规模与网络平面、Border Leaf 出口对接、Service Leaf 防火墙/LB 引流
  - [ ] *(AI Fabric)* 单机 GPU 卡数、Rail-Optimized 要求、网卡侧 RoCEv2 DSCP/PFC 优先级约定
- **Round 4 — 硬件候选与交付物**：
  - [ ] 候选 CloudEngine 型号（联动 `huawei-datacom-advisor` 实查端口/拆分/光模块/功耗）、输出格式与归档路径
