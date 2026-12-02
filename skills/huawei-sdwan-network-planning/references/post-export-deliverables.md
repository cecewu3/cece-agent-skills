# 导出交付物结构、完整性校验、终审清单与归档规范

## 1. 工具标准导出物一览（实测验证）

与园区网规划工具不同，**SD-WAN规划设计@eN Master**（`GT2021121404`）在 `4.1 设计输出 —— LLD` 页面导出以下**两类**交付包（无单独 Visio `.vsdx` 或 `.cfg` 导出页签）：

### 1.1 Excel LLD 压缩包（`SD-WAN_<Project>_LLD_<Timestamp>.zip`）
点击 **`导出Excel LLD`** 实际下载一个 `.zip` 压缩包，内含**中英文双语各 1 份 28 表 Excel 工作簿**（每份含 **21 个可见工作表 + 7 个隐藏辅助表**）：
- `SD-WAN_<Project>_LLD_<Timestamp>_ZH.xlsx`
- `SD-WAN_<Project>_LLD_<Timestamp>_EN.xlsx`

中文版（`_ZH.xlsx`）完整工作表清单（实测）：

| 序号 | 状态 | 工作表名称 | 内容与来源说明 |
| :---: | :---: | --- | --- |
| 1 | 可见 | `封面` | 项目封面 |
| 2 | 隐藏 | `1.1 概述` | 隐藏模板页 |
| 3 | 可见 | `目录` | 自动目录与返回链接 |
| 4 | 可见 | `1.1 项目基本信息` | 继承新建项目与方案场景信息 |
| 5 | 可见 | `1.2 设备基本信息` | 各站点 CPE 型号、主控板与数量 |
| 6 | 可见 | `1.3 设备命名` | 站点与设备命名表 |
| 7 | 可见 | `1.4 机柜布局图` | 机柜布局参考图 |
| 8 | 隐藏 | `1.7设备版位图` | 隐藏参考页 |
| 9 | 隐藏 | `2.2 服务器扑图` | 隐藏参考页 |
| 10 | 可见 | `1.5 逻辑拓扑图` | 嵌入逻辑组网拓扑图 |
| 11 | 可见 | `1.6 物理组网图` | 嵌入物理组网图 |
| 12 | 可见 | `1.7 控制器组网规划` | NCE-Campus 服务器连线与平面规划 |
| 13 | 可见 | `1.8 NCE-campus部署规划` | NCE-Campus 集群 IP 与 NAT 地址规划 |
| 14 | 可见 | `2.1 控制器-网络配置` | WAN 全局配置（路由域、传输网络、NTP、BGP/地址池） |
| 15–17 | 隐藏 | `Traffic Policy` / `Application` / `CLI` | 隐藏辅助表 |
| 18 | 可见 | `2.2 控制器-站点管理` | 站点与设备角色/型号台账 |
| 19 | 可见 | `2.3 控制器-网络模板` | 站点 WAN 链路模板与 Inter-CPE VLAN 模板 |
| 20 | 可见 | `2.4 控制器-ZTP开局配置` | ZTP WAN 接口、IP/网关、南向接入与带宽容量 |
| 21 | 可见 | `2.5 控制器-Underlay配置` | WAN 静态路由与 OSPF/BGP 动态路由 |
| 22 | 可见 | `2.6 控制器-Overlay配置` | VN、WAN 业务互通、LAN-WAN 互联（DHCP/VRRP）与 LAN 路由 |
| 23 | 可见 | `3.1 流量策略设计` | **后补模板**：流分类模板、ACL、QoS、Traffic Steering 选路策略 |
| 24 | 可见 | `3.2 安全策略设计` | **后补模板**：URL 过滤、防火墙、IPS |
| 25 | 可见 | `3.3 应用管理` | **后补模板**：自定义应用、应用组（FPI/DPI） |
| 26 | 可见 | `3.4 CLI命令行管理 ` *(尾随空格)* | **含示例脏数据**（示例站点 A / B），仅 GUI 不支持时使用 |
| 27 | 可见 | ` 3.5 通信矩阵` *(前导空格)* | NCE-Campus 北向（80/443/18008/18102/18002）与南向（10020 NETCONF 等）端口矩阵 |
| 28 | 隐藏 | `sheet1` | 隐藏辅助页 |

### 1.2 Word 控制器操作指导书（`<Project>_SD-WAN控制器操作指导书_<Timestamp>.docx`）
点击 **`导出Word LLD`**（仅中文环境支持；英文环境不可导出）下载完整的 **iMaster NCE-Campus SD-WAN 控制器开局与操作指导书**，结构涵盖 4 大章：
1. **隧道模式切换**
2. **开局配置**：WAN 全局配置（物理网络/路由域/传输网络/IPSec/设备激活安全/通断检测/选路策略/NTP、虚拟网络/路由/IP 地址池、采集配置）→ 站点创建（HUB/Spoke）→ 站点模板创建 → 物理接口创建 → 站点接入 WAN 链路配置 → NTP 配置
3. **站点互联配置**：Underlay 网络配置（WAN 接口、Underlay 路由、站点连接 RR）→ Overlay 网络创建（VN、Overlay 拓扑、Overlay LAN 接口、Overlay LAN 侧路由）
4. **开局**：邮件配置开局 / 下载 ZTP 文件开局 → 确认开局 → 确认配置是否成功（控制器下发状态、EVPN 连接、设备路由表）

---

## 2. Python 零依赖完整性校验脚本

以下示例针对已获准、可信且可读取的本地副本。密码由有权限的人员在本机应用中输入。加密件尚未解锁时，报告“已导出，内容待授权核验”；不要为便于脚本读取而改成无密码导出。保留源件和访问限制。

```bash
python3 -c '
import io, sys, zipfile, xml.etree.ElementTree as ET

zip_path, docx_path = sys.argv[1], sys.argv[2]
ns_xl = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
with zipfile.ZipFile(zip_path) as z:
    xlsx_files = [n for n in z.namelist() if n.lower().endswith(".xlsx")]
    print("ZIP entries:", xlsx_files)
    assert len(xlsx_files) >= 2, "Expected ZH and EN xlsx inside LLD zip"
    for name in xlsx_files:
        with zipfile.ZipFile(io.BytesIO(z.read(name))) as xz:
            wb = ET.fromstring(xz.read("xl/workbook.xml"))
            sheets = wb.findall(".//s:sheet", ns_xl)
            vis = sum(1 for s in sheets if s.attrib.get("state", "visible") == "visible")
            print(f"  {name}: {len(sheets)} total sheets ({vis} visible)")

with zipfile.ZipFile(docx_path) as dz:
    doc = ET.fromstring(dz.read("word/document.xml"))
    ns_w = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    paras = [p for p in doc.findall(".//w:p", ns_w)]
    print(f"DOCX OK: {docx_path} ({len(paras)} paragraphs)")
' /path/to/SD-WAN_*_LLD_*.zip /path/to/*_SD-WAN控制器操作指导书_*.docx
```

---

## 3. 导出后人工复核清单（8 项 Post-Export QA）

工具官方明确提示：**“本输出件需根据实际情况修改后，才可作为最终交付件。涉及第三方设备设计，请根据实际情况进行修改。输出件内容涉及默认密码、规划密码和缺省密码，请在部署完成后及时修改密码。”**

每次交付前务必逐项核查：

1. **补齐空缺基础参数**：核查 `2.1 控制器-网络配置`（NTP 服务器 IP）、`2.4 控制器-ZTP开局配置`（WAN IPv4/掩码、网关、上下行带宽 Mbps）、`2.5 Underlay配置`（静态路由下一跳或旁挂 HUB 的 OSPF/BGP 邻居）与 `2.6 Overlay配置`（LAN-WAN IP/VRRP）是否存在留空。
2. **补全流量与安全策略模板（Sheets `3.1`–`3.3`）**：根据 Phase 0 访谈结论，手工补齐 `3.1 流量策略设计`（流分类、ACL、QoS 限速/保障带宽、Traffic Steering 选路策略）、`3.2 安全策略设计`（URL 过滤、防火墙入/出方向策略、IPS 模式）与 `3.3 应用管理`（自定义应用与 FPI/DPI 应用组）。
3. **清理 `3.4 CLI命令行管理` 示例脏数据**：删除默认的 示例站点 A / B 示例 ESN 与命令；如无 GUI 无法覆盖的高级 CLI 需求，请清空示例行并注明“无额外 CLI 补充”。
4. **核对 `3.5 通信矩阵` 防火墙放行端口**：对照现网边界防火墙，确认 NCE-Campus 北向（TCP `80/443/18008` 业务面、`18102` 管理面、`18002` OSS API）与南向（TCP `10020` NETCONF 注册通道等）端口已放通，NAT 场景映射关系一致。
5. **超大规模分支（>10 站点）示范站映射**：若客户真实分支数超过工具 10 站点上限，在交付包中补充一份《分支站点清单与示范站模板映射表》，明确每个实际分支复用哪个示范站模板及差异 IP/VLAN。
6. **多拓扑模式与第三方设备适配**：若现网涉及 Full-Mesh / 区域 Hub-Spoke、第三方出口防火墙/路由器对接，须在 `1.5 逻辑拓扑图`、`2.5/2.6` 路由表与操作指导书中手工标注调整项。
7. **Inter-CPE VLAN 与 IPSec 加密复核**：确认 `2.3 网络模板` 中 Inter-CPE `VLAN ID` 数量满足 `VN数 + 1` 且预留扩容余量；确认所有 `Internet` 路由域 IPSec 加密为 `ON`。
8. **默认/规划密码与安全整改**：提醒客户在 NCE-Campus 安装与 ZTP 开局完成后，立即修改所有默认密码、规划密码、iBMC 密码及设备管理凭据，禁止明文密码长期留存于共享交付文档。

---

## 4. 工程项目仓库归档规范

以下目录结构仅供已获准的项目归档使用。下载、复制到工程仓库、提交版本控制、向客户发送是不同动作。先明确资料分级、目标和权限；默认将受限文件保留在用户指定的私有位置。

| 导出文件 | 演示/演练暂存 | 正式工作目录 | 正式交付归档 (`90_Delivery/<YYYYMMDD>_v1.0/`) |
| --- | --- | --- | --- |
| Excel LLD 压缩包 / `_ZH.xlsx` | `99_Temp/` | `30_Docs/Registers/` | `<Customer>_REG_SDWAN-LLD_v1.0_<YYYYMMDD>.xlsx`（必要时附 `_EN.xlsx`） |
| Word 控制器操作指导书 (`.docx`) | `99_Temp/` | `30_Docs/Plans/` | `<Customer>_DOC_SDWAN-NCE-Guide_v1.0_<YYYYMMDD>.docx` |

- 仅在明确授权的仓库中按其规范归档受控的脱敏副本。客户原始凭据、未脱敏交付件及导出口令不得进入版本历史。
