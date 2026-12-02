# 导出交付物结构、质检清单与仓库归档规范

## 1. 工具标准导出物一览

### 1.1 Excel LLD（`Campus_<Project>_LLD_<Timestamp>.xlsx`）
实测标准导出包含 **24 个工作表**（含嵌入图与完整台账）：
1. `封面`
2. `目录`
3. `1.1 概述`
4. `1.2 项目基本信息`
5. `1.3 设备基本信息`
6. `1.4 设备命名`
7. `1.5 机柜板位图`
8. `1.6 设备板位图`
9. `2.1 物理组网图`
10. `2.2 逻辑组网图`
11. `2.3 物理连线表`
12. `3.1 IP&VLAN设计`
13. `3.2 堆叠设计`
14. `3.3 设备互联设计`
15. `3.4 DHCP设计`
16. `3.5 路由设计`
17. `3.6 设备安全`
18. `3.7 热备`
19. `3.8 WLAN参数设计`
20. `3.9 有线业务设计`
21. `3.10 认证模板`
22. `3.11 业务随行`
23. `3.12 安全性设计`
24. `3.13 SNMP参数设计`

可用 Python 标准库快速校验工作表完整性（无需安装第三方包）：
```bash
python3 -c "
import zipfile, xml.etree.ElementTree as ET, sys
with zipfile.ZipFile(sys.argv[1]) as z:
    wb = ET.fromstring(z.read('xl/workbook.xml'))
    ns = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    print([e.attrib['name'] for e in wb.findall('.//s:sheet', ns)])
" /path/to/LLD.xlsx
```

### 1.2 Word LLD、Visio 拓扑与扩展交付物
- **Word LLD**：与 Excel LLD 内容对应的文档版交付稿（便于客户审阅盖章）。
- **Visio 拓扑**（`Campus_<Project>_TOPO_<Timestamp>.vsdx`）：可直接用 Visio / Draw.io 编辑的源文件（在 Stage 5 导出时包含「区分流量类型」「区分带宽」两张物理组网图 + 交换机信息汇总表）。
- **ZTP 文件（Excel）**（仅 VxLAN / 云管理模式）：在 `10.2 ZTP` 页面导出，用于设备零配置开局。
- **NCE-Campus / CampusInsight 部署文件及一键式部署文件**（仅配套网管/分析器时）：在 `10.1 LLD` 页面解锁导出。
- **流量模型图（PPT）**（仅 VxLAN 模式）：在 `5.3.2 流量模型` 页面导出。

### 1.3 配置脚本压缩包（`CampusConfig_<Project>_<Timestamp>.zip`）

导出包内含两类供工程师评审的配置草稿。实际设备变更须另走已授权的实施流程。

- `支持复制粘贴（带确认Y）/`：包含交互确认的文本版本。
- `支持导入设备（不带确认Y）/`：供设备导入流程评审的文件版本。
- 文件按单机（如 `Core_zone-Core Switch-S6730-01.cfg`）及堆叠组（如 `Core_zone-iStack-Core Switch-S6730-01.cfg`）分别生成。

---

## 2. 导出后人工复核清单（Post-Export QA）

工具明确提示：**“本输出件需根据实际情况修改后，才可作为最终交付件。”** 每次导出后务必核对以下 7 项：

1. **设备名称规范性**：检查 `1.4 设备命名` 与 `.cfg` 中 `sysname` 是否含空格，正式上线前统一替换为无空格命名（如 `<Customer>-<Site>-<Role>-<Index>`）。
2. **端口与光模块匹配**：核对 `2.3 物理连线表` 中的 10GE/100GE/GE 接口编号与现场实际板卡、单多模光模块及跳线一致。
3. **出口与路由补全**：确认 `3.3 出口IP`（ISP 地址/网关/DNS）与 `3.5 路由设计`（静态默认路由、OSPF Area/Router-ID/反掩码）无留空项。
4. **防火墙安全策略与放行**：检查 `3.12 安全性设计` 中 `local`/`trust`/`untrust`/`dmz` 域接口绑定及管理流量放行，防止上线后远程管理失联。
5. **默认/规划密码与加密算法整改**：导出件含默认密码、规划密码与缺省密码，部署前替换为客户合规强密码并在部署后立即修改缺省凭据；核查 SNMPv3（`snmp-agent usm-user authentication-mode`）确保使用 **SHA2-256 及以上算法**（避免 MD5/SHA）。
6. **单机 FW/AC、IPS 及第三方设备补充**：若现网为单台防火墙/单台独立 AC、或存在 IPS/AntiDDoS 或思科/华三/深信服等三方设备，需手工裁剪主备配置并补充对应互联与策略。
7. **软件版本核对**：核对 `1.3 设备基本信息` 中的推荐版本与现场实际 VRP 版本（注意 V200 与 V600/V800 命令差异，如是否需要 `commit`）。

---

## 3. 与工程项目仓库（如 `project-template`）对接规则

下表是获授权在工程仓库内归档时的目录示例。一般交付可直接使用用户指定的受限位置。

| 导出文件 | 演示/草稿暂存 | 正式工作目录 | 正式交付归档 (`90_Delivery/<YYYYMMDD>_v1.0/`) |
| --- | --- | --- | --- |
| Excel LLD (`.xlsx`) | `99_Temp/` | `30_Docs/Registers/` | `<Customer>_REG_Campus-LLD_v1.0_<YYYYMMDD>.xlsx` |
| Word LLD (`.docx`) | `99_Temp/` | `30_Docs/Plans/` | `<Customer>_DOC_Campus-LLD_v1.0_<YYYYMMDD>.docx` |
| Visio 拓扑 (`.vsdx`) | `99_Temp/` | `20_Topology/Source/` | `<Customer>_TOPO_Campus-Network_v1.0_<YYYYMMDD>.vsdx` |
| 设备配置 (`.cfg`) | `99_Temp/` | `10_Config/New/<Hostname>_new_v1.0.cfg` | 对外交付前人工脱敏或使用项目已审核的脱敏工具复核 |

- 二进制文件的版本管理采用目标工程已有约定，包括适用时的 Git LFS。
- 若用户要求归档，请核对目标仓库的访问范围、脱敏要求与本地校验流程。
