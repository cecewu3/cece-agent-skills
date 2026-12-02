# 割接配置翻译差异与人工补全清单

> **声明**：本清单基于华为 O3「企业网络配置翻译@eN Master」（`GT2021113007`）官方导出产物与 Phase 4 AI 深度审查生成。所有配置在正式割接前，仍需经工程负责人复核并在测试环境/仿真平台验证。

## 1. 翻译任务总览

| 项目 | 内容 |
| --- | --- |
| **项目 / 割接批次** | `<ProjectName>` |
| **设备名称（Hostname）** | `<Hostname>` |
| **源设备平台 / 版本** | `<SourceVendor> <SourceModel> (<SourceOS> <SourceVersion>)` |
| **目标华为型号 / 平台版本** | `<TargetHuaweiModel> (<VRP/YunShan> <TargetVersion>)` |
| **官方翻译统计** | 成功翻译：`___` 行（`___%`）\| 可忽略：`___` \| 私有/暂不支持：`___%` \| 不识别：`___%` \| 需确认：`___%` |
| **审查产出文件** | 修正后配置草案：`[Target-<Hostname>-reviewed.cfg]` \| 原始导出包：`[Translation Result-<Timestamp>.zip]` |

---

## 2. 物理接口与安全域映射表（`$$INPUT` 清零核对）

| 源设备接口 / 安全域 | 源属性（速率/优先级） | 目标华为接口 / 安全域 | 目标属性（槽位/优先级） | 核对状态 |
| --- | --- | --- | --- | --- |
| `GigabitEthernet1/0/1` | Access VLAN 10 | `GigabitEthernet0/0/1` | Access VLAN 10 | 已确认 / `[待人工确认]` |

---

## 3. P0 阻断级缺陷与语法修正清单（不修必导致割接失败或安全失效）

| # | 所属模块 | 原始/译后问题行 | 风险说明 | AI 修正后华为命令 | 验证状态 |
| --- | --- | --- | --- | --- | --- |
| 1 | 接口/网关 | `interface Vlanif10` → `shutdown` | 工具误将 `no shutdown` 译为 `shutdown` | `undo shutdown` | 已修正 |

---

## 4. 未翻译 / 不识别 / 友商私有命令行补齐清单

> 来源：`Compare-*_compareResult.xlsm` 黄色（不识别）、蓝/青色（私有/暂不支持）、橘/紫色（需确认/高权限）及 `****`/`@@@@`/`====`/`@@==`/`===>` 标记行。

| # | Excel 行号 | 源配置命令行 | 工具分类 / 专家经验 | 华为等效替代方案（附官方文档依据） | 处置状态 |
| --- | --- | --- | --- | --- | --- |
| 1 | `R055` | `ip name-server 223.5.5.5` | 黄色 · 不识别 | `dns resolve` + `dns server 223.5.5.5` | 已补齐 |
| 2 | `R098` | `spanning-tree bpduguard enable` | 青色 · 私有特性 | 全局 `stp bpdu-protection`（配合边缘端口） | 已补齐 |

---

## 5. 跨厂商协议行为差异与专项核查（7 大工程维度）

- [ ] **物理接口与链路聚合**：所有 `$$INPUT` 已替换为真实板卡端口；`Eth-Trunk` 下已正确配置 `mode lacp-static`，成员口无非法 `mode active` 语法。
- [ ] **二层 VLAN 与 STP**：Access 口 `port default vlan` 完整；Trunk 允许 VLAN 列表已改为空格分隔；VBST/MSTP 模式、根桥优先级及与现网混联互通性已确认。
- [ ] **三层路由与优先级（AD vs Preference）**：已核对静态路由优先级（友商默认 1 vs 华为默认 60）、浮动路由、OSPF `silent-interface`/Area/Router-ID、BGP 策略及广播口下一跳。
- [ ] **ACL / 安全策略 / NAT**：`Vlanif` 入向过滤已按华为 S 系列规范转换为 MQC `traffic-policy`；ACL 末尾默认放行/拒绝语义已核对；防火墙安全域、NAT Server/Policy 与 ALG 已复核。
- [ ] **可靠性与高可用**：VRRP 抢占延时/Track/BFD、堆叠（iStack/CSS）或防火墙 HRP 双机热备配置已手工补齐（工具不自动翻译多数厂商 HA）。
- [ ] **口令、加密算法与管理面加固**：所有不可移植友商密文（如 Cisco `password 5`）已改写为 `irreversible-cipher` 占位符并列入割接换密清单；SNMP 已评估升级至 **SNMPv3（SHA2-256 + AES-256）**；VTY 强制 SSH + `stelnet server enable` + `authentication-mode aaa` + 网管 ACL。
- [ ] **状态说明符归零**：最终 `.cfg` 草案中 `****` / `@@@@` / `====` / `@@==` / `===>` / `$$INPUT` 计数均为 **0**，文件编码为无 BOM UTF-8 / ASCII。

---

## 6. 待人工现场确认与割接前验证项（`[待人工确认]` 汇总）

1. **口令与密钥重置**：割接上线前替换所有 `local-user`、Console/Super、SNMPv3、OSPF/BGP/IPsec 认证密钥为客户生产强口令。
2. **未自动覆盖特性**：（列出 VPN / QoS / HRP / 802.1X / 私有策略等需人工按现网抓包或拓扑补写项）。
3. **预演验证建议**：建议在目标型号测试机或华为仿真环境中逐段粘贴验证无 CLI 报错（`Error:` / `Unrecognized command`），并准备回退预案。
