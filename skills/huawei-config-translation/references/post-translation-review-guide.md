# Phase 4：AI 后处理差异审查、未译命令补齐与割接终审规范

> 官方界面明确警告：**`[注意]:配置文件仅供参考,不能直接向设备下发`**。本规范定义了导出 `Translation Result-<Timestamp>.zip` 后的完整 AI 增值闭环：自动化初审 → 逐项未译/告警补齐 → 7 大工程维度审查 → 产出《割接配置翻译差异与人工补全清单》与可直接上机验证的 `.cfg` 草案。

运行自动初审时选择已脱敏的本地工作副本。报告可能保留源命令、译文、表格原文和路径，向项目外分享前另作脱敏摘要。退出码 0 表示报告已生成，仍需逐个核对输入文件、工作表、解析提示和命中项。加密文件由用户在本地解密，查看工作簿时保持宏关闭。

---

## 1. 导出压缩包结构解析（实测 IPMaster 2.0 产物）

一次标准下载产出 `Translation Result-<Timestamp>.zip`，每个设备子目录包含：

| 文件 | 作用 | AI 后处理用途 |
| --- | --- | --- |
| `Target-<Hostname>.txt`（或 `.cfg`） | 工具生成的华为目标配置（顶部带 `####Readme####` 声明及分模块段落头） | 扫描状态说明符、占位符与 VRP 语法/安全/割接缺陷，并作为最终修正底稿 |
| `Compare-<Hostname>_<ID>_compareResult.xlsm` | 含 `使用说明` 与 `转换结果` 两张表；5 列依次为 `原始配置 \| 结果配置 \| 备注 \| 参数提取专家经验 \| 配置生成专家经验`，带 RGB 背景色标 | **最核心的差异数据源**：`audit_translation.py` 直接解析其 RGB 颜色、跨行映射备注与官方专家经验，零遗漏定位每一条未译或需人工判断的命令 |
| `DataTable-<Hostname>_DD_DATA.xlsx` | 结构化中间数据表（`Devices`/`ACL`/`VLAN`/`Interface-Phy`/`Interface-Sub`/`Static Route`/`OSPF Device`/`AAA`/`All-Interface` 等） | 用于快速交叉核对全量接口、VLAN、静态路由、OSPF 网段与 ACL 数量是否与源配置一致 |
| `readme.txt` *(仅防火墙翻译常见)* | 防火墙翻译专项说明与注意事项 | 必读，核对安全域、NAT 转换模式与默认策略差异 |

---

## 2. 官方状态说明符与 XLSM 色标词典（必须 100% 清零）

### 2.1 目标 `.txt/.cfg` 中的 6 类内联标记（UMC / IPMaster 2.0 / GNEEC）

| 标记 | 官方含义 | AI 处理动作 |
| --- | --- | --- |
| `****` | 需要手工干预转换，或模板变量为空值（如 `****{内容}****`） | 回溯源配置，查华为官方 VRP/云杉文档补齐正确命令，删除 `****` |
| `@@@@` | 目标版本不支持此命令行（可丢弃/需替代） | 判断该特性是否影响业务；若为关键业务，设计华为等效替代方案，否则删除该行并记入清单 |
| `====` | 工具暂未支持转换 | 查官方 VRP/云杉命令手册手工翻译并标注验证状态 |
| `@@==` | 待确认此命令行 | 核对参数语义（如路由优先级、ACL 方向、NAT 模式），确认后去掉 `@@==` |
| `===>` | 此命令行在文件中存在冲突 | 排查重复/互斥视图配置（如重复 `dhcp select relay`、冲突策略），保留正确项并删除冲突行 |
| `$$INPUT` | 参数/物理端口占位符（如 `interface GigabitEthernet1/0/1$$INPUT`） | 依据目标华为设备实际槽位/端口号映射表替换为真实接口名（如 `GigabitEthernet0/0/1`），删除 `$$INPUT` |

### 2.2 `Compare-*_compareResult.xlsm` 6 色图例

| Excel 背景色 | 典型 RGB | 官方分类 | AI 处理动作 |
| --- | --- | --- | --- |
| **黄色** | `#FFFF00` | 不识别命令行 | **必查必补**：逐行对照源配置与华为官方文档手工补齐（如 `ip name-server` → `dns resolve` + `dns server`；`snmp-server location` → `snmp-agent sys-info location`） |
| **蓝/青色** | `#00FFFF` | 华为暂不支持 / 原始配置私有特性 | 判断业务必要性：如 `spanning-tree bpduguard enable` 虽标思科私有，但华为有等效 `stp bpdu-protection` 必须补齐；纯私有协议（如 VTP/CDP）确认用 LLDP 替代并记入差异表 |
| **橘色** | `#FFA500` / `#FFC000` | 需确认翻译命令行 | 核对语法与业务语义后再放行 |
| **紫色** | `#800080` | 高级特性命令行（需高权限） | 标记 `[需高权限/人工重写]`，由 AI 按官方手册补充或提示人工介入 |
| **白色 + 备注/专家经验** | 无填充 | **隐蔽高危区！** | 实测发现诸如 `switchport access vlan 10`、`ip access-group ... in`、`no shutdown` 在 XLSM 中是**白底**，但备注写了「需人工判断」或实际被错误翻转！`audit_translation.py` 会自动提取这类行，绝不能只看彩色行 |
| **灰色** | `#C0C0C0` | 可忽略命令行（注释/默认项） | 快速抽检确认无误伤（例如 `enable secret` 会被标灰，须确认已规划华为 `super password` 或 AAA level-15） |

---

## 3. 实测高频翻译缺陷清单（已验证真实案例，必查！）

在真实 Cisco Catalyst IOS → Huawei S-Series VRP V200 演练中，官方工具虽报告 **96.51% 翻译率**，却一次性暴露了以下 **10 类足以导致割接失败或安全裸奔的真实缺陷**，Phase 4 必须逐项核查：

| 级别 | 实测缺陷现象 | 典型错误输出 | 正确华为 VRP 修正 |
| --- | --- | --- | --- |
| **P0** | **`Vlanif` 被错误注入 `shutdown`！** | 源 `no shutdown` → 译成 `interface Vlanif10` 下 `shutdown` | 逐一核对所有三层接口/Vlanif 管理状态，在线业务网关改为 `undo shutdown` |
| **P0** | **Access 口丢失 `port default vlan`** | 源 `switchport access vlan 10` → 译后仅剩 `port link-type access` | 逐一补回 `port default vlan <vlan-id>` |
| **P0** | **Trunk VLAN 列表带逗号导致语法报错** | `port trunk allow-pass vlan 10,20,30,99` | VRP S 系列使用**空格**分隔（连续区间用 `to`）：`port trunk allow-pass vlan 10 20 30 99` |
| **P0** | **Eth-Trunk LACP 语法错配到成员口** | 成员口下生成 `eth-trunk 1 mode active` | VRP 在 `interface Eth-Trunk1` 下配 `mode lacp-static`（或 `mode lacp`），成员口仅配 `eth-trunk 1` |
| **P0** | **VLANIF 入向 ACL 被直接丢弃（安全策略裸奔）** | 源 `ip access-group GUEST_IN in` → 译后为空（专家经验提示 Vlanif 不支持 `traffic-filter`） | 在华为 S 系列上使用 **MQC 流策略**（`traffic classifier` + `traffic behavior` + `traffic policy`）并在对应 `vlan <id>` 或 `interface Vlanif<id>` 下应用 `traffic-policy <name> inbound` |
| **P0** | **Cisco 密文哈希直接拷入 VRP `local-user`** | `local-user admin password 5 $1$Demo$... privilege level 15` | VRP 不支持 Cisco type-5 哈希！须改为 `local-user admin password irreversible-cipher <强密码>` + `local-user admin privilege level 15` + `local-user admin service-type ssh terminal` |
| **P0** | **`clock timezone` 关键字重复语法错误** | `clock timezone CST add add 08:00:00` | 修正为 `clock timezone CST add 08:00:00` |
| **P0** | **DHCP 中继缺失全局 `dhcp enable`** | `Vlanif10` 配了 `dhcp select relay`（还重复两行），但全局无 `dhcp enable` | 全局补充 `dhcp enable`，并删除接口下重复的 `dhcp select relay` |
| **P1** | **BPDU Guard / DNS / SNMP Location 漏译** | `spanning-tree bpduguard enable`、`ip name-server`、`snmp-server location` 被跳过 | 补齐 `stp bpdu-protection`、`dns resolve` + `dns server <ip>`、`snmp-agent sys-info location <loc>` |
| **P1** | **多注入 `ntp-service refclock-master` & SSH 登录链路不全** | 纯 NTP 客户端多出主时钟命令；VTY 缺 `authentication-mode aaa` 与全局 `stelnet server enable` | 删除多余 `ntp-service refclock-master`；补齐 `stelnet server enable`、`rsa local-key-pair`、`ssh user <name> authentication-type password`、`ssh user <name> service-type stelnet` 与 VTY `authentication-mode aaa` |

---

## 4. 跨厂商协议与割接行为差异核对（7 大维度）

除语法正确外，AI 还必须从**网络协议行为等价性**出发检查以下差异：

1. **物理接口与板卡映射**：确认目标华为设备槽位/端口编号（如 `0/0/x` vs `1/0/x`、`GE` vs `10GE`/`XGE`），彻底清除 `$$INPUT` 并输出《源-目标端口映射表》。
2. **二层与生成树互通**：
   - Cisco `rapid-pvst` 译为华为 `stp mode vbst`；若割接期间需与保留的友商交换机混联，核对 `vbst` vs `mstp` 互通性、根桥优先级步长（4096 倍数）及链路开销标准（`stp pathcost-standard dot1t`）。
   - 检查 Trunk Native VLAN（`port trunk pvid vlan <id>`）与 `undo port trunk allow-pass vlan 1` 安全规范。
3. **三层路由与管理距离（AD vs Preference）**：
   - **经典割接坑**：Cisco 静态路由默认 AD = `1`、OSPF = `110`、eBGP = `20`、iBGP = `200`；华为静态路由默认 Preference = `60`、OSPF 内部 = `10` / 外部 = `150`、eBGP/iBGP = `255`！若存在浮动静态路由或多协议重分发，必须显式校验 `preference` 值。
   - 检查广播型出接口静态路由是否明确指定下一跳 IP（华为不建议仅配出接口）。
   - 检查 OSPF `silent-interface`、`reference-bandwidth`、区域认证及 Router-ID 一致性。
4. **ACL、安全策略与 NAT（尤其防火墙）**：
   - 确认 Cisco/H3C 扩展 ACL 隐式 `deny any` 与华为 VRP `traffic-filter`/`traffic-policy` 默认动作差异（华为默认放行未命中流量，ACL 末尾规则语义需仔细核对）。
   - 防火墙核对安全区域（`trust`/`untrust`/`dmz`/自定义域）优先级唯一性、区域间默认包过滤、源 NAT（`nat-policy`）与目的 NAT（`nat server` vs `nat-policy`）顺序以及 ALG/会话老化时间。
5. **可靠性与双机热备**：
   - VRRP 抢占延时（`preempt-mode timer delay`）、上行接口追踪（`track interface`）及 BFD 联动；防火墙主备 HRP 心跳口、VGMP 组与状态同步配置须手工补齐。
6. **密码、加密算法与管理面安全加固**：
   - 记录需轮换或现场设置的凭据，并在配置草案中保留占位符。授权管理员在割接时通过自己的凭据管理流程设置真实值。
   - SNMP 优先升级至 **SNMPv3（`authentication-mode sha2-256`、`privacy-mode aes256`）**，禁止明文 SNMPv1/v2c 及 MD5/SHA1/DES/3DES；
   - VTY 强制 `protocol inbound ssh` + `acl` 限制网管源 IP，禁用 Telnet。
7. **官方文档核验与诚实标注**：
   - 补齐任何不确定的 VRP V200/V300/V600/V800 或云杉（YunShan V300/V600）命令时，**必须检索华为官方产品文档（`support.huawei.com` / O3 产品文档）确认精确语法**；
   - 无法通过官方文档 100% 证实的命令或客户现网特有参数，**严禁猜测编造**，必须在修正稿与差异清单中显式标注 **`[待人工确认]`**，并建议在华为 **eNSP / 实验室测试设备**上做预加载验证后再正式割接。
