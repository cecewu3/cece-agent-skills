# 华为数通安全基线与等保 2.0（MLPS 2.0）离线审计矩阵

本参考依据华为官方《数通产品安全加固指南》与网络安全等级保护 2.0（二级/三级通用要求），整理面向 **VRP5 / VRP8 / 云杉（YunShan）/ OLT** 的离线配置核查基线。

---

## 1. 管理面与认证授权（Identity & Access Control）

| 规则编号 | 检查维度 | 合规基线要求 | 常见违规配置 | 等保 2.0 对应条款 |
| --- | --- | --- | --- | --- |
| `SEC-001` | 远程登录加密 | 仅允许 SSHv2（`protocol inbound ssh` + `stelnet server enable`），禁用 Telnet | `telnet server enable`、`protocol inbound all/telnet`、OLT `sysman service telnet enable` | 安全计算环境-身份鉴别/访问控制 |
| `SEC-002` | Web/文件传输加密 | 禁用明文 HTTP 与 FTP，改用 HTTPS 与 SFTP | `http server enable`、`ftp server enable` | 通信传输保密性 |
| `SEC-003` | 口令存储强度 | 仅使用不可逆加密 `password irreversible-cipher`；清除历史 Cisco `password 5/7` | `password simple`、`password 5/7` | 身份鉴别复杂度与加密存储 |
| `SEC-004` | VTY 认证方式 | 强制 `authentication-mode aaa`，结合本地强口令或集中 RADIUS/TACACS+ | `authentication-mode password` 或 `none` | 身份鉴别与集中授权 |
| `SEC-005` | 管理源限制 | VTY 绑定 `acl <num/name> inbound` 限制仅堡垒机/网管段接入 | VTY 未挂接 ACL | 管理地址白名单 |
| `SEC-006` | 会话超时 | 显式配置 `idle-timeout 10 0`（5–15 分钟） | `idle-timeout 0 0`、OLT `undo idle-timeout` | 登录失败处理与会话超时 |

---

## 2. 网管协议与安全审计（SNMP / NTP / Syslog）

| 规则编号 | 检查维度 | 合规基线要求 | 常见违规配置 | 说明 |
| --- | --- | --- | --- | --- |
| `SEC-007` | SNMP 版本 | 优先使用 **SNMPv3 AuthPriv**，淘汰 SNMPv1/v2c | `snmp-agent community read/write` | 若遗留网管仅支持 v2c，须叠加 ACL + 只读 + 定期轮换并记录例外 |
| `SEC-008` | SNMPv3 密码算法 | `authentication-mode sha2-256`（或 `sha2-512`）+ `privacy-mode aes256` | `md5`、`sha`、`des56`、`3des` | 满足商密与现代加密基线 |
| `SEC-010` | 时钟同步 | 配置 `ntp-service unicast-server`（推荐主备双 NTP 源 + 认证） | 未配置 NTP | 保证全网日志时间轴对齐 |
| `SEC-011` | 集中日志审计 | 配置 `info-center loghost <IP>` 对接 SIEM/日志审计，留存 ≥ 180 天 | 未配置远程 loghost | 等保 2.0 必查项 |

---

## 3. 二层/三层与割接工程健壮性（Engineering Reliability）

| 规则编号 | 检查维度 | 适用角色 | 风险与核查要点 |
| --- | --- | --- | --- |
| `ENG-001` | `Vlanif` 状态 | 交换机 | O3 配置翻译常将 Cisco `no shutdown` 反向译为 `shutdown`，直接阻断三层网关 |
| `ENG-002` | Access 口默认 VLAN | 交换机 | `port link-type access` 缺失 `port default vlan` 会导致终端落入 VLAN 1 无法通信 |
| `ENG-003` | SSH 管理员权限 | 交换机/CE | eN Master IP DCN 默认 `privilege level 0`（仅参观级），无法进入配置视图 |
| `ENG-004` | OSPF 通告反掩码 | 交换机/路由器 | `network x.x.x.x 0.0.0.0` 在非 Loopback 场景常为 eN Master 占位符未修改 |
| `ENG-005` / `ENG-006` | Trunk 语法 / Eth-Trunk 语法 | 交换机 | VRP 不支持逗号分隔 VLAN，且 `mode lacp-static` 必须配在 `interface Eth-Trunk` 视图 |
| `ENG-007` | DHCP 全局开关 | 交换机/路由器 | 接口存在 `dhcp select relay` 但全局缺 `dhcp enable` 将导致中继静默失效 |
| `ENG-008` | STP BPDU 保护 | 园区交换机 | 接入交换机缺少 `stp bpdu-protection` + `stp edged-port enable` 易被私接小交换机触发根桥震荡 |
| `CUT-001` | eN Master 状态符 | 全部 | 残留 `****`/`@@@@`/`====`/`@@==`/`===>`/`$$INPUT` 一律禁止上线 |

---

## 4. OLT（FTTO / POL）专项安全基线

实测华为 FTTO Planner 导出的默认 OLT 开局脚本存在以下典型放宽项，生产割接前必须加固：
- `OLT-001`：`sysman server source ssh/snmp/web-proxy any-interface` 暴露管理面至所有接口 → 改为仅绑定带外 `meth0` 或专用管理 `vlanif`；
- `OLT-002`：`undo security anti-ipattack` / `undo security anti-icmpattack` → 恢复开启防攻击；
- `OLT-003`：`undo idle-timeout` → 恢复 `idle-timeout 10`；
- `SEC-001`：`sysman service telnet enable` → 验证 SSH 登录后关闭 Telnet。
