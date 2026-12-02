# 华为「企业网络配置翻译@eN Master」厂商支持矩阵、源配置采集规范与并发规格

> 数据来源：2025-12-09 官方《企业网络配置翻译用户指南》+《用户指南-企业网络配置翻译工具特性支持情况表（友商搬迁）》+ `GT2021113007` 实测在线路径库（250 条在线路径、17 个源厂商）。

---

## 1. 在线支持的 17 个源厂商总览

在线路径选择器（`源设备类型`）共提供 **250 条**可选源路径，涵盖以下 **17 个厂商**（较历史静态表格新增 `QiAnXin`、`Aruba` 及华为自研跨平台迁移 `Huawei`）：

| 类别 | 支持厂商（在线下拉框精确名称） |
| --- | --- |
| **海外主流网络与安全厂商** | `Cisco`、`Juniper`、`Fortinet`、`CheckPoint`、`PaloAlto`、`Sonicwall`、`Aruba` |
| **国产网络与安全厂商** | `H3C`、`RuiJie`（锐捷）、`ZTE`（中兴）、`Hillstone`（山石网科）、`DPtech`（迪普）、`TOPSEC`（天融信）、`Venustech`（启明星辰）、`SANGFOR`（深信服）、`QiAnXin`（奇安信） |
| **华为跨平台/跨版本迁移** | `Huawei`（如旧款 VRP 迁移至新 VRP 或 YunShan 云杉平台） |

---

## 2. 官方核心翻译路径矩阵（友商搬迁 64 条标准路径）

### 2.1 防火墙迁移路径（→ 华为 USG & EUDEMON）

| 源品牌 | 源系列 / 款型 | 源软件平台 | 源软件版本 | 目标系列 | 目标平台与版本 |
| --- | --- | --- | --- | --- | --- |
| **Cisco** | ASA / FP 系列 / FWSM 板卡 | ASA / FWSM | 4.\* / 7.\* / 8.\* / 9.\* | USG & EUDEMON | VRP `V600R007` / 云杉 `V600R022` |
| **Juniper** | NetScreen / SSG / ISG | ScreenOS (NS) | 6.\* | USG & EUDEMON | VRP `V600R007` / 云杉 `V600R022` |
| **Juniper** | SRX 系列 | JunOS | 15.\* / 18.\* | USG & EUDEMON | VRP `V600R007` / 云杉 `V600R022` |
| **H3C** | F10X0 / F50X0 / M9000 | Comware | V5 / V7 | USG & EUDEMON | VRP `V600R007` / 云杉 `V600R022` |
| **Hillstone** | SG-6000 系列 | StoneOS | 5.\* | USG & EUDEMON | VRP `V600R007` / 云杉 `V600R022` |
| **CheckPoint** | Quantum 系列 | Gaia | R77.30 | USG & EUDEMON | VRP `V600R007` / 云杉 `V600R022` |
| **Fortinet** | FortiGate 系列 | FortiOS | 5.\* / 6.\* | USG & EUDEMON | VRP `V600R007` / 云杉 `V600R022` |
| **DPtech** | FW1000 / DPX8000 (FW1000-BLADE) | ConPlatOS | 4.1 / S111 | USG & EUDEMON | VRP `V600R007` / 云杉 `V600R022` |
| **TOPSEC** | NGFW 系列 | NGTOS | V3 | USG & EUDEMON | VRP `V600R007` / 云杉 `V600R022` |
| **Venustech** | USG 系列 | VSOS | V2.6 | USG & EUDEMON | VRP `V600R007` / 云杉 `V600R022` |
| **PaloAlto** | PA 系列 | PAN-OS | 8.\* / 9.\* / 10.\* | USG & EUDEMON | VRP `V600R007` / 云杉 `V600R022` |
| **SANGFOR** | AF 系列 | AF | 8.0.48 | USG & EUDEMON | VRP `V600R007` / 云杉 `V600R022` |
| **Sonicwall** | NS 系列 | SonicOS | 6.5.4.10 | USG & EUDEMON | VRP `V600R007` / 云杉 `V600R022` |

### 2.2 路由器迁移路径（→ 华为 AR / NE 系列）

| 源品牌 | 源系列 / 款型 | 源软件平台 | 源软件版本 | 目标系列 | 目标平台与版本 |
| --- | --- | --- | --- | --- | --- |
| **Cisco** | Catalyst / ASR1000 / ISR / IR | IOS / IOS-XE | 12.\* / 15.\* | AR / NE | AR: VRP `V300R022` / 云杉 `V600R022`; NE: VRP `V800R022` |
| **Cisco** | ASR9000 / CSR | IOS-XR | 4.\* / 5.\* / 6.\* | NE | VRP `V800R022` |
| **Juniper** | MX / T 系列 | JunOS | 15.3 / 16.1 | AR / NE | AR: VRP `V300R022` / 云杉 `V600R022`; NE: VRP `V800R023` |
| **H3C** | SR / MSR 系列 | Comware | V7 | AR / NE | AR: VRP `V300R022` / 云杉 `V600R022`; NE: VRP `V800R022` |
| **RuiJie** | N8000 & RSP & RSR | RGOS | 12.6 | AR / NE | AR: VRP `V300R022` / 云杉 `V600R022`; NE: VRP `V800R022` |
| **ZTE** | ZXR10 系列 | ZXR10 | V2.00.20 | AR / NE | AR: VRP `V300R023` / 云杉 `V600R023`; NE: VRP `V800R023` |

### 2.3 交换机迁移路径（→ 华为 S 园区交换机 / CE 数据中心交换机）

| 源品牌 | 源系列 / 款型 | 源软件平台 | 源软件版本 | 目标系列 | 目标平台与版本 |
| --- | --- | --- | --- | --- | --- |
| **Cisco** | Catalyst (`WS`) | IOS / IOS-XE | 12.\* / 15.\*（在线选 `WS / IOS / 12.2`） | S / CE | S: VRP `V200` / 云杉 `V600`; CE: VRP `V200` / 云杉 `V300` |
| **Cisco** | Nexus | NX-OS | 6.\* / 7.\*（在线选 `Nexus / NX-OS / 6.2`） | CE | VRP `V200` / 云杉 `V300` |
| **Cisco** | WAC（无线控制器） | IOS | 17.1\*（在线已支持） | 华为 AC/随板 AC | 按在线目标路径选型 |
| **H3C** | S 系列 | Comware | V7 | S / CE | S: VRP `V200` / 云杉 `V600`; CE: VRP `V200` / 云杉 `V300` |
| **RuiJie** | N18000 / S 系列 | RGOS | 12.6 | S / CE | S: VRP `V200` / 云杉 `V600`; CE: VRP `V200` / 云杉 `V300` |
| **ZTE** | ZXR10 系列 | ZXR10 | — | S / CE | S: VRP `V200R023` / 云杉 `V600R023`; CE: VRP `V200R023` / 云杉 `V300R023` |

---

## 3. 官方特性覆盖边界（Phase 0 提前预警人工补齐项）

> 官方《配置翻译结果说明》明确指出：由于友商与华为在 **VPN、QoS、可靠性（HRP/VRRP/堆叠）、虚拟系统（vsys）** 等特性上实现机制差异较大，下表未覆盖项必须在 Phase 4 重点人工补齐。

### 3.1 防火墙特性盲区速查
- **全部支持较好**：IP 路由、地址集、服务集、安全策略、NAT。
- **高频缺失（务必人工复核补齐）**：
  - **VPN（IPsec/SSL）**：Cisco ASA、Juniper SRX、Hillstone、Fortinet、TOPSEC、Venustech、SANGFOR、Sonicwall **均不支持自动翻译**；仅 H3C、Juniper NS、DPtech、CheckPoint、PaloAlto 部分支持。
  - **可靠性（主备/HRP/HA）**：仅 H3C 支持，**其余 13 款防火墙均不支持自动翻译**，需按华为 USG HRP 最佳实践手工重写。
  - **虚拟系统（vsys）**：仅 Juniper NS、Fortinet、PaloAlto 支持；其余需手工规划。
  - **PBR（策略路由）**：Cisco ASA、Juniper SRX/NS、Venustech、SANGFOR、CheckPoint 不支持。
  - **SANGFOR（深信服 AF）**：基础配置、接口与安全区域、时间集均不支持自动翻译，需重点人工补全。

### 3.2 路由器特性盲区速查
- **不支持自动翻译的普遍特性**：`ACL6`、`RIP`、`GRE`、拥塞避免、流量监管和整形、生成树；Juniper MX 对 QoS/AAA/NQA/NAT 均不支持；H3C 路由器对 VRRP/Eth-Trunk/ACL 不支持。

### 3.3 交换机特性盲区速查
- **普遍需人工补齐的特性**：`VBST`（部分路径仅做基础映射）、`GRE`、`IPv6 L3VPN`、优先级映射、流量监管与整形、接口限速、拥塞避免/管理、安全加固（DHCP Snooping / DAI / IPSG / 802.1X / 端口安全）。
- **分厂商关键缺口**：
  - **Cisco Catalyst (IOS)**：不自动翻译 `BGP`、`IS-IS`、`路由策略`、`VRRP`、`MQC`、`ACL6`、`NQA`。
  - **H3C S 系列 (CMW)**：不自动翻译 `Eth-Trunk`、`VLAN`（部分视图）、`BFD`、`VRRP`、`IPv6`。
  - **锐捷 S 系列 (RGOS)**：不自动翻译 `LLDP`、`SNMP`、`Eth-Trunk`、`BFD`、`VRRP`、`MQC`、`信息管理`。
  - **中兴 ZXR10**：不自动翻译 `NTP`、`STP`、`OSPF`、`BGP`、`IS-IS`、`BFD`、`VRRP`、`AAA`。

---

## 4. 源配置文件格式与分厂商采集硬性规范（来自在线《源文件说明》）

### 4.1 通用规范
1. **后缀限制**：仅支持 `.text`、`.txt`、`.cfg`、`.conf`、`.xml`、`.zip`。
   - 常规文本设备：`.txt` / `.conf` / `.cfg`；
   - **PaloAlto (PA) 防火墙**：必须为 **`.xml`** 后缀；
   - **CheckPoint (CP) 与深信服 (SANGFOR) 防火墙**：必须将单网元多文件打包为 **`.zip`** 后缀。
2. **文件上限**：单文件 **≤ 50 MB**、**≤ 80 万行**。
3. **编码与字符净化**：
   - 必须为 **UTF-8**（官方 FAQ 也兼容 GBK，但在线《源文件说明》明确要求 **UTF-8**，统一转 UTF-8 最稳妥）；
   - **严禁包含分页符**（如 `~~~more~~~`、`---- More ----`）、Debug 日志、或 `<html>`/`</html>` 等特殊标签（会直接导致上传失败！）；
   - 采集命令前务必关闭分屏（如 Cisco `terminal length 0`、H3C/Huawei `screen-length 0 temporary`、Juniper `| no-more`）；
   - 保持完整视图缩进层次，并尽量同步采集 `Version` 版本信息。

### 4.2 分品牌特殊采集与路径选择规则
1. **Juniper**：
   - 路由器/交换机：`show configuration | display inheritance | no-more`
   - SRX 防火墙（set 格式）：`show configuration | display set | no-more` → 选 **`SRX`** 路径；
   - SRX 防火墙（层级括号格式）：`show configuration | no-more` → 选 **`SRX_Group`** 路径。
2. **Fortinet（飞塔防火墙）**：
   - 优先使用**网页导出**（避免中文信息缺失和大量默认配置）或 CLI `show` 简要格式；
   - 目的 NAT 默认选 **`FortiGate(Nat Server)`** 路径（译为华为 `nat server`）；若客户要求译为目的 NAT 策略，则选 **`FortiGate(Nat Policy)`**。
3. **CheckPoint（CP 防火墙 `.zip` 结构）**：
   - `.zip` 内可包含：`.txt`（接口、路由、SNMP/NTP 等基础配置）+ `.c`（地址集/组、服务集/组；**注意：以 `_5_0.C` 结尾的文件不支持！**）+ 最多 3 个 `.csv`（安全策略、可选 app 策略、可选 NAT 策略）。
   - **安全策略 `.csv` 表头必须严格为**：
     `No.,Type,Hits,Name,Source,Destination,VPN,Services & Applications,Action,Track,Install On`
   - **NAT `.csv` 表头必须严格为**：
     `No.,Type,Name,Original Source,Original Destination,Original Services,Translated Source,Translated Destination,Translated Services,Install On,Comments`
   - **`.zip` 内必须包含 `.txt` 文件**以提取网元名；若缺失，可手工构造以下内容保存为 `.txt` 一并打包：
     ```text
     FW-XXX> show configuration
     #
     # Configuration of FW-XXX
     # Language version: 13.1v1
     ```

---

## 5. 翻译引擎并发规格与防火墙「业务映射配置」

### 5.1 四类底层翻译引擎并发上限（决定 Phase 0 批次拆分）

| 底层引擎规格 | 部署局点 | 导出业务映射并发数 | 翻译任务并发数 | 备注 |
| --- | --- | --- | --- | --- |
| **IPMaster 2.0** | 东莞 | 15 | **9** | 新一代数通交换/路由引擎，含专家经验表与 `Compare-*.xlsm` |
| **IPMaster 1.0 (GNEEC)** | 东莞 / 德国 | 20 | **10** | 支持 `$$INPUT` 与业务映射（常见于防火墙/经典路径） |
| **UMC 1.0** | 东莞 / 德国 | 9 | **9** | 经典对比编辑器，含 5 类状态说明符 |
| **云杉翻译 (UMC 2.0 / YS)** | 东莞 / 德国 | 10 | **10** | 目标平台为云杉（YunShan）系列 |

> 超过并发上限的任务会自动进入 `排队中`，待前序任务 `翻译成功` 后自动执行。实测单文件冷启动翻译耗时约 **3–5 分钟**，批量并发提交（每批 ≤ 9–10 台）可大幅压缩总耗时。

### 5.2 防火墙「业务映射配置」模板列定义（可选但强烈推荐）
在任务列表点击 `业务映射配置 → 请选择` → `导出`，模板 Excel 包含 6 列：
- **A 列**：设备名称
- **B 列**：源接口名称
- **C 列**：原区域名称
- **D 列**：原区域优先级
- **E 列**：映射后区域名称（留空则保持原名；**合并多个安全域时，须将 E 列改为相同名称，且 F 列优先级也必须完全一致，否则导入报错**）
- **F 列**：映射后区域优先级（不改则沿用工具自动生成的默认优先级）
