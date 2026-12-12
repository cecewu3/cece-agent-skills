# 华为园区网络规划

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

从园区业务、设备与链路需求整理低层设计（LLD）参数。华为 O3 的「园区网规划设计@eN Master」支持传统、VxLAN 和云管理组网，按场景导出 Excel、Word、Visio 拓扑、ZTP 或 VRP 配置草稿。只做需求访谈和方案评审时可离线使用。

### 包内文件

```
huawei-campus-network-planning/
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
| 在线工作台 | 可访问 O3 和 Uniportal 的浏览器，以及已开通「园区网规划设计@eN Master」（`GT2021113011`）的 Uniportal 账号。 |
| 自动化与本地校验 | 上游浏览器示例采用 `ego-browser`，可由人工或具备等价 iframe、下载能力的浏览器完成在线步骤。预检脚本及本地结构校验示例需要 Python 3.8+ 标准库。 |
| 导出件评审与归档 | Excel / WPS / LibreOffice 和 Visio / draw.io。仅在目标工程使用时需要 Git LFS。 |

如需运行预检，在技能目录下执行（Windows 可将 `python3` 换为 `py`）。

```bash
python3 scripts/check_env.py --skip-network
```

去掉 `--skip-network` 才会测试华为站点 HTTPS 连通性。脚本把找不到 `ego-browser` 报为失败，这项只影响相应自动化路径；访问权限需由本人在官方工作台确认。

### 开始规划

1. 点名 `huawei-campus-network-planning`，给出拓扑、设备数量、AP 供电和希望取得的交付物。也可填写[需求表](assets/project-intake-template.md)。
2. 核对参数表后，如要在线导出，由有权限的用户进入 O3 并在 Uniportal 自行完成登录、验证码和平台声明。支持 iframe 与下载的浏览器可按指引操作，也可人工操作。体验项目限制导出 LLD，需要用户授权创建项目。
3. 线上录入前确认项目和可录入的数据或文件。客户资料须有针对该平台的授权。导出件可能含规划口令，按用户指定的受限位置保存；根据[导出核对表](references/post-export-deliverables.md)验证拓扑、链路、地址和配置。

### 规划流程

1. 在四轮访谈中确认数据使用范围与设计模式、拓扑与网管平台、设备和冗余、IP/VLAN/路由及交付物，形成《园区规划参数确认表》。同用户核对未知项与默认假设后再进入工作台。
2. **AI 交互式快捷设计**面向中小办公、普教、金融网点、中小医院四类常用场景。选定推荐拓扑后可在对话中调整方案；选型、IP 地址和扩展参数需在对应面板核对。
3. **向导式全流程设计**适用于传统、VxLAN、非虚拟化云管理和工业环网等方案。依次从方案设计、工程设计进入网络规划；适用时再做 NCE-Campus 规划、业务规划和设计输出。
4. 在设计输出页按项目选择 Excel LLD（上游模板含 24 个表）、Word、Visio、ZTP 或 NCE 部署文件，以及 VRP 配置草稿。核对拓扑上的 Eth-Trunk、VLANIF 与地址，对照设备清单检查型号、框式板卡和每台接入交换机的 PoE 预算。

### 交付与常见问题

- 体验项目限制 LLD 导出。若已获准创建独立项目仍无法导出，先核对账号权限和浏览器下载事件；需要支持时通过官方工具详情页提供脱敏错误信息。
- 规划工具对单机防火墙、单机独立 AC、IPS/AntiDDoS 等有覆盖限制。把无法表达的现网设计列为人工补充项，并核查框式设备的详细物料。
- 交付前复核出口路由、规划口令、SNMPv3 认证算法及第三方设备。行业手册和 16 个官方交付指南条目见[向导字段与工具边界](references/wizard-steps-and-fields.md)。

常见弹窗、下载与工作台故障见[浏览器排障与 FAQ](references/browser-automation-pitfalls.md)。

### 小型及多楼宇离线核算

从本技能目录执行 `python3 scripts/campus_capacity.py assets/small-office.json --out office-review`。多楼栋改用 `assets/multi-building.json` 和不同目录，样例会指出单故障下 300 Mbps 的缺口。见[架构选择、输入、结果和验收](references/offline-design.md)。原厂 LLD 仍通过 O3 导出。

## 使用案例

```text
使用 huawei-campus-network-planning 做一次离线园区方案评审。
合成资料：一栋教学楼，3 层，每层 2 个 AP。已有 2 台核心交换机和每层 1 台接入交换机，接入交换机的 PoE 预算未提供。需要访客网络与教学网络分段。
请给出设备与链路参数表、需要补问的内容、预计可导出的交付物。核对 AP 共 6 个，并列出确认 PoE 预算所缺的数据。
```
