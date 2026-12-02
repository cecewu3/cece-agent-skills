# 华为 USG 防火墙策略、NAT 与 HRP 离线审计指南

面向华为 **USG6000E / USG6000F / HiSecEngine** 系列防火墙配置文件（`display current-configuration`），指导在 `scripts/audit_config.py` 初扫基础上进行深度策略与安全合规复核。

---

## 1. 安全策略（`security-policy`）5 大必查项

1. **高危宽放规则（`USG-001` / `USG-002`）**
   - 检查 `source-zone untrust` 且 `destination-address any` / `service any` / `action permit` 的规则；
   - 严禁以“临时排障”名义遗留 `untrust -> trust/dmz any permit` 规则。
2. **高危管理与数据库端口公网暴露（`USG-003`）**
   - 检查从 `untrust` 直接放通 `SSH(22)`、`Telnet(23)`、`SMB(445)`、`RDP(3389)`、`MySQL(3306)`、`SQLServer(1433)`、`Redis(6379)`、`SNMP(161)` 的规则；
   - 建议收敛为仅允许 SSL-VPN / IPsec VPN 或固定源 IP 堡垒机访问。
3. **会话日志与审计合规（`USG-004`）**
   - 等保 2.0 要求记录进出边界网络访问日志；重点放通规则应开启 `session logging`（并配合全局 `info-center` 或日志服务器输出）。
4. **阴影规则与冗余规则（`USG-005`）**
   - USG 按**自上而下首次匹配**原则执行 `security-policy`：
     - **Action 冲突型阴影（P1）**：上方宽放 `permit` 覆盖下方精确 `deny`（导致拒绝策略永远不生效！），或上方宽拒 `deny` 覆盖下方精确 `permit`（导致业务不通）；
     - **同动作冗余（P2）**：上方规则已完全覆盖下方规则，造成策略表膨胀。
   - **清理前必做现网确认**：在设备执行 `display security-policy hit-count` 核验命中数后再删除/重排，避免误伤时间段（`time-range`）或用户组（`user`）限定条件不同的规则。
5. **孤立地址集/服务集对象（`USG-006` / `USG-007`）**
   - `audit_config.py` 会标出未被 `security-policy` 与 `nat-policy` 引用的 `ip address-set` 和 `ip service-set`；
   - 删除前需人工复核是否被 **带宽策略（`bandwidth-policy`）、策略路由（`policy-based-route`）、SSL-VPN 或入侵防御例外**引用。

---

## 2. NAT 与安全策略对齐核查要点

- **NAT Server（目的 NAT）匹配顺序**：华为 USG 防火墙处理入向 `nat server` 流量时，**先查 Server-Map 做目的地址转换，再查路由确定目的安全区域，最后匹配 `security-policy`**；因此安全策略中的 `destination-address` 应填写**转换后的私网内网地址**（`local` 地址），而 `source-zone` 为 `untrust`、`destination-zone` 为内网业务所在区域（如 `dmz`）。
- **Source NAT（`nat-policy`）**：确认 `nat-policy` 中 `action source-nat easy-ip` 或 `address-group` 与 `security-policy` 的 `source-zone` / `destination-zone` 一致，防止“有 NAT 没放通”或“放通了但缺 NAT 导致回包不可达”。

---

## 3. 双机热备（HRP）一致性审计要点

- `USG-008`：启用 `hrp enable` 时必须存在显式 `hrp interface <intf> remote <peer-ip>` 心跳口配置；
- `USG-009`：主备/负载分担且存在潜在来回路径不一致场景时，推荐启用 `hrp mirror session enable`；
- 人工核对要点：
  - 上下行接口/VLAN/VRRP 监控项（`hrp track interface` / `hrp track vlan`）是否在主备两侧对称；
  - 是否存在未通过 HRP 自动同步的本地例外配置（如接口 IP、带外管理路由、主备差异化 `sysname`）。
