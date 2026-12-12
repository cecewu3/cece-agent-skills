# huawei-sdwan-network-planning

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

基于 [Agent Skills 规范](https://agentskills.io/specification) 编写的**华为企业 SD-WAN 网络规划与 LLD 自动生成 Skill**，对接华为 O3 社区官方云化工具 **SD-WAN规划设计@eN Master**（`GT2021121404`），支持通过前置依赖树访谈收集需求，并在云端工作台走通多中心站点、多分支 Hub-Spoke 组网全流程，自动导出**中英文双语 28 表 Excel LLD 压缩包（`.zip`）**以及**中文 Word 版《SD-WAN控制器操作指导书》（`.docx`）**。

本地需求访谈、参数确认表和已有 LLD 的复核可在对话或有权限的本地工具中完成。需要官方导出时才进入 O3。

---

### 目录结构

```text
huawei-sdwan-network-planning/
├── SKILL.md                                  # Agent 技能主规范（YAML frontmatter + 端到端流程与红线）
├── README.md                                 # 人类阅读版安装与使用说明
├── scripts/
│   └── check_env.py                          # 零依赖 Python 本地环境预检脚本
├── references/
│   ├── wizard-steps-and-fields.md            # 4 阶段 8 页面实测字段字典、默认值、约束规则与官方文档索引
│   ├── browser-automation-pitfalls.md        # O3 社区 / sdwanwebsite 实测自动化避坑手册 + 官方 FAQ
│   └── post-export-deliverables.md           # Excel LLD(.zip) / Word 操作指导书结构、校验脚本、8 项终审清单与归档规范
└── assets/
    └── project-intake-template.md            # 前置需求采集表
```

---

## 如何使用

首次用本地工具或切换环境时，在技能目录运行 `python3 scripts/check_env.py --offline`。纯问答可跳过。没有终端或 Python 时标明未检测，先做人工复核。只有选用 Ego Lite 时才改用 `--skip-network` 检查版本。仅在获准检查华为站点连通性时才省略这两个参数。

### 安装与部署

#### 1. 解压安装
先在技能发现目录之外审查候选包，并按所在仓库或客户端的受控安装流程安装同一份已审内容。以下为原版展示的手工目录布局，安装目标由用户指定，目录名保持 `huawei-sdwan-network-planning`。

```bash
unzip -l huawei-sdwan-network-planning.zip
```

安装完成后，如果已授权配置支持软链接的客户端，可按本机布局选用下列原版映射示例。Windows 和托管客户端也可使用其官方的技能导入入口。

```bash
ln -s ~/.agents/skills/huawei-sdwan-network-planning ~/.claude/skills/huawei-sdwan-network-planning
ln -s ~/.agents/skills/huawei-sdwan-network-planning ~/.codex/skills/huawei-sdwan-network-planning
```

#### 2. 本地环境准备与检测

仅在需要时从已安装的可信技能目录做本地检查，下面的参数跳过网络探测；其他任务仍可按当前能力继续。

```bash
python3 scripts/check_env.py --skip-network
```

| 类别 | 组件 | 说明 |
| --- | --- | --- |
| **在线可选客户端** | `ego-browser` (Ego Lite) 或现有浏览器 | 已授权会话可用于多层 iframe、弹窗和下载。也可由使用者在官方界面完成。 |
| **可选** | Python 3 (≥ 3.8) | 预检及本地 Office 包校验脚本使用标准库，也可以用已安装的 Office 阅读器人工核对。 |
| **在线需要** | HTTPS 网络连通 | 使用项目获准地区的华为 O3 和 Uniportal 官方服务。 |
| **在线需要** | 华为 O3 账号权限 | 需要运行官方向导时，由有效 Uniportal 账号访问获准的 SD-WAN规划设计@eN Master。 |
| **可选** | `grilling` Skill | 前置依赖树访谈增强（未安装时自动回退使用 `SKILL.md` 内置 4 轮访谈规则） |
| **可选** | Office 软件 | Excel / Word / WPS / LibreOffice，用于复核与补全 `3.1–3.4` 策略表及控制器指导书 |
| **按需** | Git + Git LFS | 仅用于经授权的受控仓库和可归档的脱敏副本。 |

---

### 整体工作流

1. **按任务准备环境**：离线工作可直接读用户指定的资料，线上工作先确认工具、账号权限、获准地区与可操作的浏览器。
2. **前置需求访谈门禁（`grilling` 协议）**：
   - 先从用户为本项目明确提供的需求文档、站点台账、BOQ 或地址规划表提取已知信息；
   - 按 4 轮依赖树问清合规属性与拓扑规模（HUB/RR/Spoke 数量与示范站策略）、WAN 链路与 CPE 选型/双机冗余、ZTP/Underlay/Overlay 业务与选路安全策略、NCE-Campus 控制器参数及导出偏好（每题附 `➡️` 推荐默认值）；
   - 输出《SD-WAN@eN Master 规划参数确认表》，核对待办；合成演示可明确列出假设。真实数据处理、在线建项或更新、官方导出均须在获准范围内。
3. **O3 社区登录与建项**：由有权账号使用与项目地区相符的 SD-WAN规划设计@eN Master。遇登录、短信、人机校验和法律/数据条款，由本人在官方界面处理。用户确认后，按实际数据类型和真实项目所在地填写。若缺少权限，交付已完成的本地表单和待操作的页面。
4. **4 阶段 8 页面全流程规划**：
   - **Stage 1 方案设计**：`方案场景`（版本/HUB部署/RR/分支规模/NCE-Campus/WAN全局路由域、传输网络、NTP与公共地址池）→ `站点管理`（AR 型号/主控板/单双网关切换/设备命名）；
   - **Stage 2 网络规划**：`ZTP开局配置`（站点模板/Inter-CPE VLAN/ZTP链路参数）→ `Underlay配置`（WAN 静态路由 & OSPF/BGP 动态路由）→ `Overlay配置`（VN/WAN业务互通/LAN-WAN互联与VRRP/LAN路由）；
   - **Stage 3 NCE-Campus 规划**：`NCE服务器连线`（NIC/Bond/对端交换机）→ `IP地址设计`（Bond0/Bond1 平面 IP、客户资源批量改段与 NAT 映射）；
   - **Stage 4 设计输出**：导出获准的双语 Excel LLD 与中文 Word 控制器操作指导书。客户或敏感产物保留加密，由本人在官方页面输入导出口令。
5. **导出校验与归档**：核对双语工作簿及 Word 指导书，输出 8 项交付前终审清单。受限原件保存到指定私有位置；工程仓库归档或对外发送需在对应授权范围内。

---

### 关键注意事项

- **示范站设计思路**：工具支持 `1–8` 个 HUB、`1–8` 个 RR 及 `1–10` 个分支站点；当现网分支数 `> 10` 时，按官方 FAQ 思路规划代表性「示范站」，其余分支直接复用模板配置。
- **Inter-CPE 互联 VLAN 须提前留足**：`VLAN ID 数量 = 站点可加入的部门(VN)数量 + 1（公网 VPN）`，站点在 NCE-Campus 激活后不可修改。
- **导出件范围与后补项**：工具导出 **Excel LLD（`.zip`，含中英文各 28 表）** 与 **Word《SD-WAN控制器操作指导书》（仅中文环境支持）**，不单独导出 Visio `.vsdx` 或 `.cfg` 脚本；Excel 中的 `3.1 流量策略设计`、`3.2 安全策略设计`、`3.3 应用管理` 为后补模板，`3.4 CLI命令行管理` 含示例行（示例站点 A/B），交付前须人工清理替换。
- **安全与密码整改**：Internet 路由域建议保持 IPSec 加密 `ON`；导出件包含默认/规划密码，部署完成后须立即修改为客户合规强密码。

## 使用案例

```text
用 huawei-sdwan-network-planning 为一个合成项目起草离线 SD-WAN 规划确认表。有 2 个中心和 12 个分支；分支分为单网关门店和双网关物流中心。请列出如何选择示范站、还缺哪些 WAN 和控制器参数、正式导出时该如何核验。只在对话中给结果。
```

预期能看到两类示范站的选取依据、仍需确认的数量和链路，以及导出前后的核对项。此例只需本地草案，交付的是参数表和待办清单。
