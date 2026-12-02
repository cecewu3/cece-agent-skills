# 华为分平台防失联安全加固 CLI 参考手册

> **防失联核心铁律（Lockout Prevention）**：远程执行管理面加固时，必须严格遵守 **“先建新通道并另开终端实测登录成功 → 再收紧 ACL / 关闭旧明文协议”** 的顺序；对核心或远程站点设备，建议先设置定时回退保护（如 VRP 定时重启保护并在验证通过后立即取消，或准备带外 Console/iBMC 应急接入）。

---

## 1. VRP5 园区交换机 / 路由器（S5700 / S6700 / S12700 / AR）

```text
system-view
# 1. 生成本地密钥对并启用 SSHv2（部分型号命令为 rsa local-key-pair create）
stelnet server enable
ssh server compatible-ssh1x disable

# 2. 创建强口令 AAA 管理员（替换占位符）
aaa
 local-user <ADMIN_USER> password irreversible-cipher <ROTATE_STRONG_PASSWORD>
 local-user <ADMIN_USER> privilege level <MINIMUM_REQUIRED_LEVEL>
 local-user <ADMIN_USER> service-type ssh terminal
quit

ssh user <ADMIN_USER>
ssh user <ADMIN_USER> authentication-type password
ssh user <ADMIN_USER> service-type stelnet

# 3. 限制管理源 ACL（按实际网管/堡垒机网段修改）
acl number 2000
 rule 5 permit source <BASTION_SUBNET> <WILDCARD>
 rule 100 deny
quit

# 4. 加固 VTY（先另开窗口实测 SSH 登录成功！）
user-interface vty 0 4
 acl 2000 inbound
 authentication-mode aaa
 protocol inbound ssh
 idle-timeout 10 0
quit

# 5. 关闭明文管理协议（确认 SSH 正常后执行）
undo telnet server enable
undo http server enable
undo ftp server enable

# 6. SNMPv3 (SHA2-256 + AES-256) 与日志/时钟
snmp-agent sys-info version v3
snmp-agent group v3 <SNMP_GROUP> privacy
snmp-agent usm-user v3 <SNMP_USER> group <SNMP_GROUP>
snmp-agent usm-user v3 <SNMP_USER> authentication-mode sha2-256 cipher <AUTH_KEY>
snmp-agent usm-user v3 <SNMP_USER> privacy-mode aes256 cipher <PRIV_KEY>
ntp-service unicast-server <NTP_SERVER_IP>
info-center enable
info-center loghost <SYSLOG_SERVER_IP>

# 7. 二层防环与安全（园区接入/汇聚）
stp bpdu-protection
return
save
```

---

## 2. VRP8 / 云杉（CloudEngine CE 交换机 / NetEngine）

与 VRP5 的核心差异（未确认具体版本语法时标注 `[待人工核对]`）：
- 所有配置变更处于候选区，必须执行 **`commit`** 才会生效（强烈建议使用 **`commit trial <seconds>`** 试运行，若 ACL 误配导致失联可自动回退！）；
- SSH 服务端源接口通常需要显式绑定：`ssh server-source -i MEth0/0/0` 或 `ssh server-source all-interface`（生产建议仅绑定管理口，切勿盲目 `all-interface`）；
- 用户管理权限级别应按职责选择所需最小级别（避免 eN Master 默认 `0`）。

---

## 3. USG 防火墙（USG6000E / USG6000F）

- 确认管理口（如 `GigabitEthernet0/0/0`）的 `service-manage` 仅放通所需协议：
  ```text
  interface GigabitEthernet0/0/0
   service-manage ssh permit
   service-manage https permit
   service-manage ping permit
   service-manage telnet deny
   service-manage http deny
  quit
  ```
- 对被审计出的 `action permit` 关键策略补充 `session logging`，并清理经 `display security-policy hit-count` 确认在有效观察周期内持续未使用、且与业务负责人核实可撤销的规则。

---

## 4. OLT（EA5800 系列 · FTTO / POL）

针对 FTTO Planner 导出开局脚本的典型加固命令（部署前须结合目标 OLT 版本复核 `[待人工核对]`）：
```text
config
sysman service ssh enable
# 绑定管理服务仅至带外口或管理 VLANIF，避免 any-interface
sysman server source ssh meth0
idle-timeout 10
security anti-ipattack enable
security anti-icmpattack enable
# 确认 SSH 登录正常后再关闭 Telnet：
sysman service telnet disable
save
```
