# 华为 AI Fabric（RoCEv2 无损以太网）智算中心设计参考

本参考面向大模型训练/推理及 HPC 智算集群（RDMA over Converged Ethernet v2），汇总架构设计铁律与华为官方 Support Bookshelf 必查项。

---

## 1. 智算网络核心设计原则
1. **1:1 严格无阻塞（Non-Blocking）**：AI 训练的 All-Reduce / All-to-All 集合通信对微突发和尾延迟极其敏感，计算平面 Spine-Leaf 东西向收敛比须为 **`1:1`**（必要时跨 Pod 才考虑低收敛比）；
2. **三网物理隔离**：建议将 **计算参数面（RoCEv2 200G/400G）**、**存储平面**、**业务/带外管理平面** 物理分离，避免管理广播或通用业务流量干扰训练集合通信；
3. **Rail-Optimized（轨道优化）拓扑**：单台 8 卡 GPU 服务器（如 8×400G RoCE 网卡）的 GPU-0..7 分别上联至 8 台不同 Rail Leaf，使同编号 GPU 跨节点通信优先在单跳 Leaf 内闭环，大幅降低跨 Spine 流量。

## 2. 无损以太网三大核心机制（PFC + ECN + iLossless）
- **PFC（Priority Flow Control，基于优先级的流控）**：
  - 在指定无损队列（常见 Priority 3 或 4，**必须与服务器 RoCE 网卡驱动 DSCP→PCP 映射完全一致**）启用 PFC，确保单跳零丢包；
  - **必开 PFC 死锁检测与恢复（PFC Deadlock Detection）**，防止异常网卡持续发 PAUSE 帧引发全网雪崩。
- **ECN（Explicit Congestion Notification）**：
  - 当交换机队列水线达到设定阈值时提前对报文打 ECN 标记，通知接收端回发 CNP 降速报文，在触发 PFC 之前平滑消峰；
  - **严禁凭经验拍脑袋填 ECN 阈值**：不同 CloudEngine 机型（如 `CE16800` / `CE9800` / `CE8855` / `CE6885`）的芯片缓存架构与版本不同，具体 `low-threshold` / `high-threshold` / headroom 参数必须查阅 `support.huawei.com` 对应机型的 **《AI Fabric 智能无损数据中心网络设计/部署指南》**，未查实前一律标注 `[待人工核对]`。
- **iLossless / AI ECN**：
  - 在支持华为 iLossless 智能无损算法的 CloudEngine 机型上，可动态自适应调整 ECN 水线并联动 NCE-Fabric 可视化监控微突发与零丢包 SLA。

## 3. 硬件与光模块核查联动
- 智算集群普遍采用 **400G OSFP / QSFP-DD** 或 **200G/100G** 高速光模块/AOC/DAC，务必调用 **`huawei-datacom-advisor`** 的 **硬件配置工具**（核查单机柜 10kW–40kW+ 功耗/散热）、**接口拆分工具** 与 **硬件中心** 逐一核实 BOM 与兼容性。
