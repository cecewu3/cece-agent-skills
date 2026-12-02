# 华为 CloudFabric EVPN-VXLAN 架构设计参考

本参考面向华为 **CloudFabric 云数据中心方案（iMaster NCE-Fabric + CloudEngine 16800/9800/8800/6800）**，总结 Underlay、Overlay、网关、双活与控制器纳管的关键工程设计原则。

---

## 1. Underlay 网络设计
- **拓扑结构**：标准二层 Spine-Leaf 无环三层互联（Clos 架构），所有 Spine-Leaf 互联链路跑纯三层路由，彻底消除数据中心核心二层 STP 阻塞；
- **路由协议选择**：
  - **中小规模单 Pod**：OSPF（Area 0，接口网络类型 `p2p` 加快收敛，配合 BFD）；
  - **中大规模/多 Pod**：**Underlay eBGP**（所有 Spine 共享同一私网 AS 号如 `65000`，每个 Leaf 或 M-LAG 组分配独立私网 AS 号如 `65101+`，天然防环且易于扩展）；
- **MTU 与地址池**：Underlay 接口 MTU 至少调整至 **9000–9216 字节**（容纳 VXLAN 50+ 字节外层封装开销）；互联地址优先采用 `/31`（RFC 3021）节约地址空间。

## 2. Overlay MP-BGP EVPN-VXLAN 设计
- **控制面**：Spine 兼任或独立部署 EVPN RR（Route Reflector），Leaf 作为 VTEP（NVE 源地址 `Loopback1`）通过 MP-BGP EVPN 交互：
  - Type-2（MAC/IP 路由与 ARP 抑制）；
  - Type-3（BUM 流量头端复制列表）；
  - Type-5（IP 前缀路由，用于外部/跨租户三层互通）。
- **分布式任播网关（Distributed Anycast Gateway）**：所有 Compute Leaf 上同一 BD 的 `Vbdif` 配置相同的网关 IP 与虚拟 MAC，彻底消除东西向流量次优路径，天然支持虚拟机/容器跨机架无缝迁移。
- **服务器双归接入**：
  - **M-LAG 双活接入**（华为现网最成熟主流，Leaf 成对共享 VTEP 任播地址，需规划 Peer-Link 与 DAD 心跳）；
  - **EVPN ESI 多活接入**（去 Peer-Link，依赖全网 EVPN Type-1/Type-4 路由，须确认目标 CE 型号及 NCE-Fabric 版本支持性 `[待人工核对]`）。

## 3. Border Leaf、Service Leaf 与 iMaster NCE-Fabric
- **Border Leaf**：承载数据中心东西/南北出口，通过 eBGP/OSPF 对接核心路由器或 DCI 骨干网；
- **Service Leaf**：旁挂 USG 防火墙（HRP 双机）与负载均衡（LB），结合 NCE-Fabric 服务链（Service Chain）实现租户间东西向安全引流；
- **控制器交接**：交付 LLD 参数及拟验证项。授权的实施人员在独立变更窗口核对目标租户、设备和回滚条件，执行约定的变更前仿真与 ZTP 校核。当前技能只生成离线规划参数。
