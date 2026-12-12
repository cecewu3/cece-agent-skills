# 华为数据中心网络规划

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

把传统或分区数据中心的服务器数量、机柜、链路和管理网要求整理成低层设计（LLD）。华为 O3 的「IP DCN规划设计@eN Master」支持 M-LAG 二层或 Spine-Leaf 三层设计，可按项目导出中英 Excel、Word、Visio 拓扑和 VRP 配置草稿。

### 包内文件

```
huawei-dcn-network-planning/
├── README.md
├── SKILL.md
├── UPSTREAM.md
├── LICENSE
├── assets/project-intake-template.md
├── scripts/check_env.py
└── references/
    ├── wizard-steps-and-fields.md
    ├── browser-automation-pitfalls.md
    └── post-export-deliverables.md
```

## 如何使用

首次用本地工具或切换环境时，在技能目录运行 `python3 scripts/check_env.py --offline`。纯问答可跳过。没有终端或 Python 时标明未检测，先做人工复核。只有选用 Ego Lite 时才改用 `--skip-network` 检查版本。仅在获准检查华为站点连通性时才省略这两个参数。

### 安装与环境预检

保留整个技能目录及其相对路径，按客户端文档将其放入该客户端支持的技能目录。只做人工或对话式评审时，直接打开技能指令与需求表即可。

| 用途 | 运行条件 |
| --- | --- |
| 离线方案与参数复核 | 用户指定的资料、内置四轮访谈和字段表。可选用已有的 `grilling` 辅助访谈。 |
| 在线工作台 | 可访问 O3 和 Uniportal 的浏览器，以及已开通「IP DCN规划设计@eN Master」（`GT2021113004`）的 Uniportal 账号。 |
| 自动化与本地校验 | 上游浏览器示例采用 `ego-browser`，可由人工或具备等价 iframe、下载能力的浏览器完成在线步骤。预检脚本及本地结构校验示例需要 Python 3.8+ 标准库。 |
| 导出件评审与归档 | Excel / WPS / LibreOffice 和 Visio、亿图或 draw.io。仅在目标工程使用时需要 Git LFS。 |

如需运行预检，在技能目录下执行（Windows 可将 `python3` 换为 `py`）。

```bash
python3 scripts/check_env.py --skip-network
```

去掉 `--skip-network` 才会测试华为站点 HTTPS 连通性。脚本把找不到 `ego-browser` 报为失败，这项只影响相应自动化路径；访问权限需由本人在官方工作台确认。

### 开始规划

1. 点名 `huawei-dcn-network-planning`，说明网关位置、设备角色、端口速率、服务器双归属与带外管理要求。没有 O3 账号也可使用[需求表](assets/project-intake-template.md)完成访谈和离线复核。
2. 如需正式导出，由已开通本工具的用户使用浏览器进入 O3，在官方界面自行完成登录、短信、人机验证与声明。确认可写入的具体项目和上传范围后，使用 BOQ 导入或手工录入。工具要求以导出方式取得交付件。
3. 对照[导出核对表](references/post-export-deliverables.md)核验服务器到交换机的连线、光模块、Peer-Link 和带外网络。配置包可能含明文口令，保存到用户指定的受限位置，交接前先审核。

### 规划流程

四轮访谈覆盖区域与网关架构、服务器和网络设备 BOQ、机柜及带外连线、IP/VLAN/路由与交付偏好。将假设列入《DCN 规划参数确认表》，核对后按以下顺序规划。

1. **方案设计**。确认逻辑组网、BOQ 与服务器组，逐一核对 PE、Aggr、Access、FW 的实际型号与角色，避免沿用工具自动选择的首个型号。
2. **工程设计**。确定命名规则、3U–60U 机柜布局、设备命名与物理连线；按双归要求检查服务器业务网口，单独列出网络设备与服务器 BMC 的带外端口。
3. **网络规划**。设置资源池后使用 `分配详细网段`；依次复核工作组、Loopback、Peer-Link、IP/VLAN、HRP/VRRP、静态或动态路由、管理角色和 SNMPv3 策略。认证信息由凭据持有人在批准的系统处理。
4. **设计输出**。按需导出双语 Excel LLD 压缩包（上游模板中英文各 21 表）、Word、Visio 和配置包。校对端口拆分、光模块、逃生链路、路由占位值、SSH 权限和默认口令。

### 交付与常见问题

- 多区域工程共用分层架构和网关位置；旁挂主备防火墙要求二层组网、两级 M-LAG VLAN、网关位于汇聚层。
- 旧版 FAQ 与后续界面对 Word 导出支持的描述有差异，以当前项目实际按钮为准。上游记录 Excel/Word 生成约需 45–65 秒，自动化可给下载预留至少 120 秒。左下角用户指南遮住操作按钮时，可先收起抽屉。
- 在地址池更改后重新分配明细网段，核查 OSPF 反掩码和 SSH 最小权限。各场景触发条件见[四阶段字段与依赖](references/wizard-steps-and-fields.md)。

常见弹窗、下载与工作台故障见[浏览器排障与 FAQ](references/browser-automation-pitfalls.md)。

## 使用案例

```text
使用 huawei-dcn-network-planning 离线整理一份数据中心设计输入表。
合成资料：两个服务器机柜，共 8 台服务器。每台有 2 个 25GE 业务口，分别接入两台组成 M-LAG 的交换机，另有 1 个 BMC 口用于带外管理。交换机型号和光模块尚未确定。
输出按功能分组的端口需求、链路表和待确认清单。核对两台接入交换机各需 8 个服务器业务端口、带外共需 8 个端口，并将交换机间链路另列。
```
