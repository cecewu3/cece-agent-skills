# 华为企业网 6 大高频故障 L1→L7 根因定位决策树

结合 `scripts/parse_diag.py` 的解析摘要，按故障特征选择对应排查树：

---

## 1. 园区二层环路 / 广播风暴 / MAC 漂移 / 高 CPU
- **典型日志特征**：`%%01L2IFPPI/4/MFLPVC`（MAC 漂移）、`MSTP/4/TC` 激增、`DEFD/4/CPCAR_DROP_MPU`、CPU > 80%。
- **定位步骤**：
  1. `display mac-address flapping record` 锁定漂移 VLAN 与涉事双端口；
  2. `display stp tc-bpdu statistics` 追踪 TC 报文来源接口（逐跳向接入侧收敛）；
  3. `display cpu-defend statistics all` 识别冲击控制面的协议类型（ARP/DHCP/BPDU/未知单播）；
  4. 临时止血：先核对环路下游端口与影响范围，由负责人评估隔离及回退措施，或确认 `loopback-detect` / `stp bpdu-protection` 生效。

## 2. 光衰越限 / CRC 错包 / 业务间歇丢包
- **典型日志特征**：`CRC` / `InputError` 持续增长、`Rx Power < -20 dBm` 或 `Low Alarm`、接口反复 `UP/DOWN`。
- **定位步骤**：
  1. `display transceiver diagnosis interface <intf>` 核对收发光功率与门限（`Low Alarm`/`High Alarm`）；
  2. `display interface <intf>` 连续观测 2 次（间隔 10 秒）确认 `CRC` / `Input` / `Discard` 是否仍在增长；
  3. 排查两端光模块波长/单多模是否混插、尾纤端面污损、弯折半径过小或 SFP 老化。

## 3. OSPF / BGP 邻居翻动或路由黑洞
- **典型日志特征**：`OSPF/4/NBR_CHANGE_E`、`BGP/4/STATE_CHANGE`、`Dead Timer Expired`、`Hold Timer Expired`。
- **定位步骤**：
  1. `display ospf error` 排查 MTU 不一致、Area ID/认证/Hello-Dead 时间不匹配；
  2. `display bgp peer verbose` 查看 `Last Error` 通知码与 TCP 179 连通性；
  3. 若伴随接口 CRC 或 CPU-Defend 丢弃 OSPF/BGP 协议报文，先解决底层 L1 丢包或 CPCAR 限速问题。

## 4. 数据中心 M-LAG / CSS / iStack 双活异常或流量黑洞
- **典型日志特征**：`M-LAG` 成员状态 `inactive`、Peer-Link 震荡、DAD 心跳超时、`consistency-check` 不一致。
- **定位步骤**：
  1. `display m-lag`、`display dfs-group 1 m-lag`、`display m-lag consistency-check` 核查双主/脑裂与 VLAN/STP/MAC 同步差异；
  2. 确认 Peer-Link 与独立 DAD 心跳链路物理均 `Up` 且未共路由；
  3. 若触发 Error-Down 保护，先恢复 Peer-Link 再排查自动恢复或人工清除。

## 5. USG 防火墙业务丢包 / NAT 失效 / HRP 倒换异常
- **典型日志特征**：业务 Ping/TCP 不通、单向流量中断、`HRP` 频繁倒换。
- **定位步骤**：
  1. `display firewall session table verbose source global <src-ip> destination global <dst-ip>` 查是否建表及命中策略名；
  2. `display firewall statistic system discard` 定位丢包原因（安全策略拒绝、逆向路由检查 RPF、状态检测首包非 SYN、会话表满）；
  3. `display hrp state verbose` 确认主备心跳与会话镜像一致。

## 6. 无线 WLAN AP 离线 / 卡顿 / 漫游掉线
- **典型日志特征**：AP 频繁 CAPWAP 断连、`AP_OFFLINE`、高重传/同频干扰。
- **定位步骤**：
  1. `display ap offline-record all` 查看 AP 离线原因（PoE 供电不足重启、CAPWAP 心跳超时、DHCP 租期异常）；
  2. `display radio all` 核查信道利用率与底噪；
  3. 结合 `huawei-datacom-advisor` 核查 AC-AP 版本配套与 PoE 预算。
