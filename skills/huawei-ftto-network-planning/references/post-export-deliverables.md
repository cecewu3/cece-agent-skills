# FTTO Planner 导出交付物清单、工程终审（QA）与归档规范

## 1. 标准导出物结构一览（基于实测下载包校验）

### 1.1 HLD 规划概算导出包（`<ProjectName> <YYYY-MM-DD>.zip`）

解压后按方案目录（如 `默认方案/`）组织：

1. **所有 HLD 场景必出**：
   - `01_FTTO全光组网配置清单_<组网>_<方案>.xlsx` — 实测包含 **4 个工作表**：
     - `园区`（全园区汇总点位、OLT/单板/分光器/ODF/DDF/ONU/光模块总量）
     - `楼栋`（按楼栋拆分的点位与设备清单）
     - `楼层`（按楼层拆分的点位与设备清单）
     - `房间`（按房间明细拆分的点位与 ONU 清单）
   - `02_FTTO全光组网与交换机组网投资对比_<组网>_<方案>.xlsx` — 实测包含 **3 个工作表**：
     - `投资概算对比`（FTTO 全光 vs 全光交换机/传统交换机/彩光交换机总投资）
     - `投资概算分层对比`（中心机房/楼栋/楼层/房间分层成本明细）
     - `绿色节能对比`（功耗与能耗对比）
2. **有图纸场景（`网络规划` / `信息点规划`）增配导出**：
   - `FTTO全光组网物理连接关系表`（Excel）
   - `FTTO概算配置平面图` / `FTTO网络规划结果`（CAD 图纸；勾选 `合并原图纸` 则叠加在客户原始 CAD 底图上，否则仅保留建筑墙体门窗与规划图层）

可用 Python 标准库一键校验 HLD ZIP 与工作表完整性（零第三方依赖）：
```bash
python3 -c "
import io, sys, zipfile, xml.etree.ElementTree as ET
with zipfile.ZipFile(sys.argv[1]) as z:
    for info in z.infolist():
        print(f'{info.filename} ({info.file_size:,} B)')
        if info.filename.endswith('.xlsx'):
            with zipfile.ZipFile(io.BytesIO(z.read(info.filename))) as xz:
                wb = ET.fromstring(xz.read('xl/workbook.xml'))
                ns = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
                print('  Sheets:', [e.attrib['name'] for e in wb.findall('.//s:sheet', ns)])
" /path/to/FTTO_HLD_Export.zip
```

### 1.2 LLD 交付配置导出件

1. **LLD 规划设计报告**（`<ProjectName>_LLDReport_<Timestamp>.xlsx`）：
   - 官方包含页签：`设备及板卡布局`、`设备清单`、`网络TOPO`、`机架及机箱设备布局`、`VLAN及IP规划`、`OLT上行口连接关系`、`OLT PON侧连接关系`、`业务规划`、`设备命名`、`账号名密码` 等。
2. **OLT 开局脚本**（`<OLTName>_<Timestamp>.txt`）：
   - 在 `OLT管理` 操作列点击第 2 个图标下载（主 OLT 与保护 OLT 分别下载）。
   - 实测包含：`sysname`、`board confirm 0`、全局协议透传（`eapol`/`mstp`）、`ring check`、`gpon ont home-gateway config-method omci`、管理 VLAN 与 `vlanif` IP、默认静态路由、管理服务开关等。
3. **OLT 业务配置脚本**（在 `业务设计 → 配置生成` 下载主/保护 OLT 脚本）：
   - 包含 DBA 模板、线路模板（T-CONT/GEM PORT/VLAN 映射）、业务模板（ETH 口/Wi-Fi 透传与环网检查）、ONT 批量注册（按 SN/ASCII 描述）及业务流（`service-port`）下发命令。

---

## 2. 导出后工程终审清单（Post-Export QA — 8 项必查）

工具导出件属于自动化基准配置，**上线交付前必须逐项复核以下 8 项**（其中第 1 项为实测高危安全发现）：

1. **🔴 OLT 开局脚本安全加固整改（高危必改 — 实测发现）**：
   - 实测生成的 OLT 开局脚本默认包含以下不安全或宽松配置，**严禁原样直接投入生产网**：
     - `sysman service telnet enable` 及 `sysman server source telnet any-interface` → **生产环境务必改为禁用 Telnet（`undo sysman service telnet enable`），仅保留 SSHv2**；
     - `sysman server source ssh/web-proxy/snmp any-interface` → **收口至带内管理口/指定管理网段 ACL**；
     - `security anti-ipattack disable` 与 `security anti-icmpattack disable` → **按客户安全基线重新评估开启防攻击策略**；
     - `undo idle-timeout` → **上线前改为合规超时（如 `idle-timeout 10` 分钟）**，防止终端挂起会话泄漏。
2. **🔑 默认密码与 SNMP 加密算法整改**：
   - 由获授权的凭据管理人员在受限位置审查 `账号名密码` 页签和配置脚本，部署前替换默认凭据。
   - 若启用了 SNMP，确保使用 **SNMPv3 + SHA2-256 及以上认证算法与 AES 加密**（避免 SNMPv1/v2c 明文团体字与 MD5/SHA1）。
3. **🔦 PON 光功率预算交叉复核（联动「PON链路预算器」）**：
   - 核对 `FTTO全光组网配置清单` / `OLT PON侧连接关系` 中的分光比（`1:8`/`1:16`/`1:32`/`2:32`）、级联分光级数、楼栋到机房距离与光模块等级（B+/C+/N1/N2a/E1）；
   - 确保 `总链路衰减 + 3 dB 余量 ≤ 光模块最小光功率预算`；Type-B `2:N` 分光器额外计入 0.3–0.5 dB 插损。
4. **🛡️ 保护倒换与上联冗余校验**：
   - 核对 OLT 主从机框槽位号、`Type-B 双归属` 保护组端口映射或 `Type-C` 双 PON 口配置、上行 LAG 成员口速率与对端核心交换机 Eth-Trunk LACP 模式一致。
5. **🏷️ ONU 命名与工装台账一致性校验**：
   - 确认所有 ONU 描述均为纯 ASCII（无中文乱码、≤ 128 字符），SN/MAC 与现场贴签一致，ETH 端口业务划分与 `VLAN规划` 逐端口对齐。
6. **📶 非开放 Wi-Fi 认证与无线覆盖补全**：
   - 官方说明：**安全模板选非开放认证（密码/802.1X）时，脚本仅含安全模板段，Radius/AAA 服务器、Portal 及逃生策略须手工补齐**；
   - 有图纸场景核查无线仿真 `覆盖满足度` 与共覆盖光 AP 裁剪结果，确保无盲区及同频干扰。
7. **💰 HLD 单价与 SCT 报价校验**：
   - 配置清单或投资对比显示单价 `0` 时，标为待确认。可用用户提供的批准价补齐并注明来源；只有用户明确授权该项目和转交数据后，才在 SCT 创建报价。
8. **🔒 配置锁定红线（切勿误解锁）**：
   - 若 `业务设计` 生成的脚本已下发至现网 OLT，**严禁在平台点击 `解锁配置`**，否则再次生成增量脚本会导致索引冲突。

---

## 3. 与工程项目仓库（如 `project-template`）对接规则

下表是获授权在工程仓库内归档时的目录示例。一般交付可直接使用用户指定的受限位置。

| 导出文件 | 演示/演练暂存 | 正式工作目录 | 正式交付归档 (`90_Delivery/<YYYYMMDD>_v1.0/`) |
| --- | --- | --- | --- |
| HLD 配置清单 & 投资对比 (`.xlsx`/`.zip`) | `99_Temp/` | `30_Docs/Registers/` | `<Customer>_REG_FTTO-HLD-BOM_v1.0_<YYYYMMDD>.xlsx` |
| HLD 平面图 / 规划结果 CAD (`.dwg`/`.dxf`) | `99_Temp/` | `20_Topology/Source/` | `<Customer>_CAD_FTTO-FloorPlan_v1.0_<YYYYMMDD>.dwg` |
| LLD 规划设计报告 (`.xlsx`) | `99_Temp/` | `30_Docs/Plans/` | `<Customer>_REG_FTTO-LLD-Report_v1.0_<YYYYMMDD>.xlsx` |
| OLT 开局 & 业务配置脚本 (`.txt`) | `99_Temp/` | `10_Config/New/<OLTName>_new_v1.0.txt` | 完成安全加固与密码脱敏后再归档交付 |

- 用户要求归档时，按目标工程已有的二进制文件版本管理约定处理。
- **严禁将含真实客户图纸、ONU SN/MAC 台账或未脱敏 IP/密码的导出物提交到公共仓库**。
