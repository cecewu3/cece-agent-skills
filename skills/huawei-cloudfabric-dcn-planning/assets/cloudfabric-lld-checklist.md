# CloudFabric / AI Fabric LLD 交付质量自查清单

- [ ] **收敛比与端口容量**：Spine 下行总端口未超候选设备端口上限；AI Fabric 收敛比严格 `<= 1:1`。
- [ ] **地址与标识零冲突**：Loopback0、Loopback1 (VTEP)、Underlay `/31`、BGP ASN、L2-VNI、L3-VNI、RD、RT 已与计算器告警、当前 Fabric 台账和平台可用范围逐项核对。RD/RT 占位值须另行分配。
- [ ] **MTU 与巨帧一致**：Underlay 互联接口 MTU ≥ 9000 字节，避免 VXLAN 封装分片。
- [ ] **硬件与光模块实查**：候选 CloudEngine 机型、100G/400G 拆分规则、光模块 BOM 与机柜功耗散热已通过 `huawei-datacom-advisor` 核验（未查实项均标 `[待人工核对]`）。
- [ ] **无损参数对齐（AI Fabric）**：服务器网卡驱动与交换机侧 DSCP/PFC 优先级一致，已启用 PFC 死锁检测，ECN 水线依据目标型号官方 Support Bookshelf 确认。
- [ ] **仿真与安全门禁**：已规划 iMaster NCE-Fabric 变更前仿真验证，且最终手工/生成配置将经 `huawei-config-security-audit` 审计后再割接。
