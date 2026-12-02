# 华为网络割接标准 SOP、采集命令清单与止损回退红线

---

以下为变更团队编制实施和回退草案的参考。设备操作和数据采集由获授权的现场人员实施；Agent 使用已有脱敏副本分析，正式放行、配置下发、重启与回退由变更负责人组织。

## 1. 全周期割接四阶段（T-7d → T+1d）

### 阶段 1：T-7d ~ T-2d 方案与预演
- 确认目标设备配置已通过 `huawei-config-security-audit --profile pre-cutover`（无残留 `****`/`$$INPUT`，无误关 `Vlanif`）；
- 新设备完成上架加电、光模块烤机、版本核对与物理跳线标签粘贴；
- 明确业务窗口起止时间、**最晚止损回退时刻（保留 ≥30% 窗口用于回退）**、带外 Console/iBMC 应急路径及客户业务验证联系人。

### 阶段 2：T-1d / 窗口开始前 30 分钟（割接前基线采集）
在所有受影响核心/汇聚/出口设备上执行非缩写只读命令并保存为 `pre/<Hostname>.log`（可使用 `huawei-netops-collector --profile cutover` 自动采集）：
```text
screen-length 0 temporary
display current-configuration
display version
display device
display interface brief
display ip interface brief
display eth-trunk
display stp brief
display ip routing-table
display ospf peer brief
display bgp peer
display vrrp brief
display hrp state
display m-lag
display arp
display mac-address
display lldp neighbor brief
```

### 阶段 3：T-0 窗口分步割接与秒级对比验证
- **双机高可用顺序**：M-LAG / VRRP / USG HRP 双机割接坚持 **“先备机、验证同步与业务承载 → 再主机”**；
- **VRP8 / 云杉防失联**：远程变更管理路由/ACL 时优先使用 `commit trial 300`；
- **割接后采集**：使用与割接前完全一致的命令集保存 `post/<Hostname>.log`，立即运行 `scripts/diff_cutover.py --pre pre/ --post post/`。

### 阶段 4：T+1d 观察与收尾
- 次日业务高峰期复核接口错包、光衰与 CPU/内存，归档割接后最终 `save` 配置；
- 安排 `huawei-network-inspection` 执行割接后健康巡检或工程质检闭环。

---

## 2. 止损触发红线（提交负责人评估）

1. 核心互联接口或上联 Eth-Trunk 出现无法在 10 分钟内定位的 `UP -> DOWN`；
2. OSPF `Full` 或 BGP `Established` 邻居缺失且核心业务路由不可达；
3. 防火墙 HRP 或核心 M-LAG 出现双主/脑裂或业务流量黑洞；
4. `diff_cutover.py` 检出核心网段 ARP/MAC 掉量超过阈值且经客户业务抽测验证不通；
5. 距离维护窗口结束仅剩 **30% 回退预留时间** 仍未消除 P0 阻断故障 → **立即通知授权负责人按已审批预案决定是否回退**。
