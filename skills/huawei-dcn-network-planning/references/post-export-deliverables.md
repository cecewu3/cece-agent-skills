# IP DCN 导出交付物结构、校验脚本、终审清单与归档规范

## 1. 工具标准导出物一览（实测验证）

### 1.1 Excel LLD 双语压缩包（`IP DCN_<Project>_LLD_<Timestamp>.zip`）
> ⚠️ **与园区网工具不同**：IP DCN 的「导出Excel LLD」返回的是一个 **`.zip` 压缩包**，内部同时打包了**中文版（`_ZH.xlsx`）与英文版（`_EN.xlsx`）**两份完整工作簿！

实测「二层 M-LAG + 汇聚网关 + 旁挂防火墙 + 服务器接入 + 带外管理」场景下，每份 `.xlsx` 包含 **21 个标准工作表**（三层纯路由等场景会随条件页签增减 `环回口设计` / `热备冗余设计` 等表）：

| 序号 | 中文表名 (`_ZH.xlsx`) | 英文表名 (`_EN.xlsx`) |
| :---: | --- | --- |
| 1 | `封面` | `Cover` |
| 2 | `目录` | `Contents` |
| 3 | `1.1 概述` | `1.1 Overview` |
| 4 | `1.2 项目基本信息` | `1.2 Project Basic Information` |
| 5 | `1.3 设备基本信息` | `1.3 Basic Equipment Information` |
| 6 | `1.4 设备命名` | `1.4 Equipment Names` |
| 7 | `1.5 机房布局` | `1.5 Cabinet Layout` |
| 8 | `1.6 机柜板位图` | `1.6 Cabinet Board Layout` |
| 9 | `1.7 设备板位图` | `1.7 Equipment Board Layout` |
| 10 | `2.1 物理组网图` | `2.1 Physical Networking Diagram` |
| 11 | `2.2 逻辑拓扑图` | `2.2 Logical Topology` |
| 12 | `2.3 物理连线表` | `2.3 Physical Connection Table` |
| 13 | `2.4 IP&VLAN设计` | `2.4 IP Address & VLAN Planning` |
| 14 | `2.5 管理网络设计` | `2.5 Management Network Design` |
| 15 | `2.6 设备互联设计` | `2.6 Equipment Interconnection` |
| 16 | `2.7 设备可靠性设计` | `2.7 Equipment Reliability` |
| 17 | `2.8 网关设计` | `2.8 Gateway` |
| 18 | `2.9 热备冗余设计` | `2.9 Hot Backup Redundancy` |
| 19 | `2.10 路由设计` | `2.10 Routing Design` |
| 20 | `2.11 登录认证设计` | `2.11 Login Authentication` |
| 21 | `2.12 对接参数设计` | `2.12 Interworking Parameters` |

使用 Python 标准库零依赖一键校验双语 Excel LLD 压缩包完整性：
```bash
python3 -c "
import io, sys, zipfile, xml.etree.ElementTree as ET
with zipfile.ZipFile(sys.argv[1]) as z:
    for name in z.namelist():
        print('ENTRY:', name)
        if name.endswith('.xlsx'):
            with zipfile.ZipFile(io.BytesIO(z.read(name))) as xz:
                wb = ET.fromstring(xz.read('xl/workbook.xml'))
                ns = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
                sheets = [e.attrib['name'] for e in wb.findall('.//s:sheet', ns)]
                print(f'  -> {len(sheets)} sheets:', sheets)
" "/path/to/IP DCN_<Project>_LLD_<Timestamp>.zip"
```

### 1.2 Word LLD（`<Project>_IP DCN解决方案_LLD_<Timestamp>.docx`）
- 面向客户评审与签字归档的 Word 版交付文档（实测约 2 MB+），涵盖 `项目概述`、`设备清单`、`网络整体设计`、`设备槽位设计`、`机柜板位图设计`、`网络资源命名`、`物理连线设计`、`VLAN 设计`、`IP地址设计`、`热备/路由/安全认证设计` 等完整章节。
- ⚠️ 注意检查自动生成目录（TOC）与设备槽位样例章节是否残留模板示例标题（实测 Word 模板 TOC 中偶见默认样例小节，交付前务必在 Word/WPS 中右键「更新域」刷新目录并核对硬件型号章节）。

### 1.3 Visio 物理拓扑（`IP DCN_<Project>_TOPO_<Timestamp>.vsdx`）
- 仅中文版，支持 Visio 2013/2016/2019、VisioView、亿图（EdrawMax）与 draw.io 打开编辑。
- 在 Stage 4.1 导出时包含「区分流量类型」「区分带宽」物理组网图及可靠性连线/业务连线信息汇总表（含本端/对端 IP 与 Eth-Trunk 标签）。

### 1.4 配置脚本包（`.zip`）
- 在 `4.2 配置脚本` 页面按角色配置模板生成，支持导出前在线编辑/保存/重置模板。
- 导出后使用 `unzip -l <config.zip>` 检查每个设备的 `.cfg` 文件是否存在，并核对 CloudEngine（VRP8 需 `commit`）与 USG 防火墙（VRP5 实时生效）命令语法差异。

---

## 2. DCN 导出后 10 项工程复核清单（Post-Export QA）

工具明确声明：**“本输出件需根据实际情况修改后，才可作为最终交付件。涉及第三方设备设计，逃生链路等未规划的场景，请根据实际情况进行修改。输出件内容涉及默认密码、规划密码和缺省密码，请在部署完成后及时修改密码。”**

每次导出后务必逐项核对并向用户汇报以下 10 项：

1. **M-LAG 可靠性与逃生链路复核**：
   - 核对 `2.7 设备可靠性设计` 中 DFS Group ID、主/备优先级（`150`/`100`）、Peer-Link（`Eth-Trunk 0` 至少 2 条链路防单点故障）与 DAD 心跳/逃生链路（是否独立于业务平面或通过带外管理/独立三层逃生 VPN，确保双活脑裂检测可靠）。
2. **CE 交换机端口速率、拆分与光模块匹配**：
   - 核对 `2.3 物理连线表` 中 `100GE` / `40GE` / `25GE` / `10GE` / `GE` 接口编号与现场实际单板、光模块（SR4/LR4/SFP+/DAC/AOC）及跳线类型一致；若现场使用 `port split`（如 100GE 拆 4×25GE 或 40GE 拆 4×10GE），务必在物理连线表与 `.cfg` 中显式补充拆分命令。
3. **SSH 本地用户权限级别修复（实测必检！）**：
   - 工具 `3.6 登录认证设计` 中交换机 SSH `本地用户级别` 默认为 **`0`**（仅参观级，无法执行配置命令！）。部署前务必按客户规范改为 **`3`**（管理级）或 **`15`**（VRP8 最高级）。
4. **OSPF / 路由占位符补全（实测必检！）**：
   - 工具 `3.5 路由设计` 中动态路由 `使能网段/反掩码` 默认为 **`/0.0.0.0`** 占位符，静态路由默认为空表。交付前务必补齐真实宣告网段、Router-ID、默认路由及外联 PE/出口路由策略。
5. **防火墙 HRP、安全域与管理放行**：
   - 核对 `2.9 热备冗余设计` 中 `Eth-Trunk 100` HRP 心跳与子接口 VRRP（`active`/`standby`、浮动 VIP），确认 `trust` / `untrust` / `dmz` / `local` 安全域绑定与管理网段放行策略，防止切流或上线后失联。
6. **带外管理（OOB）与服务器 BMC 核对**：
   - 核对 `2.5 管理网络设计` 中每台交换机 `MEth0/0/0`、防火墙管理口与服务器 BMC 的 IP、掩码、默认路由及 OOB 交换机端口段无重叠冲突。
7. **默认/规划明文密码与加密算法整改**：
   - 替换导出件中所有 Console / SSH / 服务器 / SNMPv3 默认或规划密码为客户合规强密码；核查 SNMPv3（`snmp-agent usm-user authentication-mode`）确保为 **SHA2-256 或 SHA2-512**（禁止 MD5/SHA）。
8. **未覆盖场景手工补齐**：
   - 工具不支持单台防火墙、IPS / AntiDDoS / WAF / 负载均衡（LB）、跨区异构架构（多区不同网关位置）或第三方交换机完整配置——如有此类需求，需在 LLD 与 `.cfg` 中手工补充互联、路由与策略。
9. **Word LLD 模板目录与槽位章节清理**：
   - 打开导出的 `.docx` 刷新目录域，核查 `2.2 设备槽位设计` 是否存在工具默认模板样例小节并与实际选型一致。
10. **软件版本与 VRP8 `commit` 校验**：
    - 核对 `1.3 设备基本信息` 中的推荐版本与现场 CE（VRP8 需两阶段提交 `commit`）及 USG 实际版本，避免版本命令差异导致刷配置报错。

---

## 3. 与工程项目仓库（如 `project-template`）对接规则

下表是获授权在工程仓库内归档时的目录示例。一般交付可直接使用用户指定的受限位置。

| 导出文件 | 演示/草稿暂存 | 正式工作目录 | 正式交付归档 (`90_Delivery/<YYYYMMDD>_v1.0/`) |
| --- | --- | --- | --- |
| Excel LLD (`.zip` 解压出的 `.xlsx`) | `99_Temp/` | `30_Docs/Registers/` | `<Customer>_REG_DCN-LLD_v1.0_<YYYYMMDD>.xlsx` |
| Word LLD (`.docx`) | `99_Temp/` | `30_Docs/Plans/` | `<Customer>_DOC_DCN-LLD_v1.0_<YYYYMMDD>.docx` |
| Visio 拓扑 (`.vsdx`) | `99_Temp/` | `20_Topology/Source/` | `<Customer>_TOPO_DCN-Network_v1.0_<YYYYMMDD>.vsdx` |
| 设备配置 (`.cfg`) | `99_Temp/` | `10_Config/New/<Hostname>_new_v1.0.cfg` | 对外交付前按需脱敏（移除明文密码/SNMP密钥） |

- 用户要求归档时，按目标工程已有的二进制文件版本管理约定处理。
- 严禁将包含真实客户未脱敏密码、SNMP 凭据或未授权客户数据的导出包直接提交至公共或未授权仓库。
