# Cece 的 Agent Skills

持续收录可复用工作流的个人技能库，涵盖资料检索与调研、学习笔记、方案访谈与设计、中英文写作、办公文件、无线网络规划、华为数通与安全项目交付及技能维护。每个 Skill 都使用 [Agent Skills](https://agentskills.io/specification) 的 `SKILL.md` 格式，可按需安装到支持 Agent Skills 的客户端。

[单技能安装](#单独安装技能) · [数通 Stack 安装](#整套安装华为网络-stack) · [安全 Stack 安装](#整套安装华为安全-stack) · [安装指南](INSTALL.md) · [华为 Stack 关系图](#huawei-stack-flow) · [技能来源](SOURCES.md) · [浏览全部技能文件](skills/)

<a id="选择-skill"></a>

## 按用途查找技能

[资料检索与调研](#资料检索与调研) · [学习与笔记](#学习与笔记) · [方案访谈与设计](#方案访谈与设计) · [写作与沟通](#写作与沟通) · [办公文件](#办公文件) · [华为网络 Stack](#华为网络-stack) · [华为安全 Stack](#华为安全-stack) · [技能开发与评估](#技能开发与评估) · [安装前安全审查](#安装前安全审查)

点技能名可查看中文介绍、使用方法和可复制的案例。每份指南都链接到 Agent 使用的 `SKILL.md` 和该技能的来源说明。

### 资料检索与调研

| 技能 | 什么时候用，能得到什么 |
| --- | --- |
| [tavily-search](skills/tavily-search/README.md) | 查一个事实、概念或教程。通过关键词和来源筛选找到候选，再打开原文核对日期、适用条件和出处。 |
| [tavily-research](skills/tavily-research/README.md) | 系统学习或比较多种观点。拆分问题、补查证据薄弱处，整理成有引文的报告，注明分歧和待确认项。 |

### 学习与笔记

| 技能 | 什么时候用，能得到什么 |
| --- | --- |
| [study-notion-skill](skills/study-notion-skill/README.md) | 把指定网页、课程、书籍或文档整理成可编辑的学习笔记，保留示例、练习和个人学习记录。支持 Markdown 草稿及写入 Notion 后回读。 |
| [academy-guide](skills/academy-guide/README.md) | 为想学 Claude 功能、开发工具或开展团队培训的人查找匹配的官方课程、教程或 Academy 入口。 |
| [teach](skills/teach/README.md) | 用多次短课学一个主题。先定目标，检查可信资料，再用练习和回忆题检验理解，并记录进度供下次继续。 |

### 方案访谈与设计

| 技能 | 什么时候用，能得到什么 |
| --- | --- |
| [grill-me](skills/grill-me/README.md) | 有想法或草案，需要在动手前确认目标、约束和取舍。按决定的先后关系分轮追问，给出建议并保留待确认项。 |
| [to-questionnaire](skills/to-questionnaire/README.md) | 方案缺少只有客户或同事能提供的信息。按收件人、决策和重要程度整理出可分享的 Markdown 问卷。 |
| [brainstorming](skills/brainstorming/README.md) | 要比较几种可行做法并形成设计说明。先看现有材料，再确认范围、方案取舍和验收条件。 |
| [grill-with-docs](skills/grill-with-docs/README.md) | 已有项目仓库，需要统一术语或给长期取舍留依据。对照项目资料访谈，并按授权更新术语表或架构决策记录。 |
| [arch-diagram](skills/arch-diagram/README.md) | 从资料梳理组件、阶段及流向，生成可编辑的架构图或流程图。适合解释仓库架构、排查交接缺口，以及做方案汇报。 |

### 写作与沟通

| 技能 | 什么时候用，能得到什么 |
| --- | --- |
| [doc-coauthoring](skills/doc-coauthoring/README.md) | 与作者一起起草决策说明、提案或学习讲义，通过读者反馈找出还缺的证据。 |
| [internal-comms](skills/internal-comms/README.md) | 把工作记录变成周报、管理层简报或组内 FAQ，分清进展、障碍和待确认项。 |
| [humanizer-zh](skills/humanizer-zh/README.md) | 润色已有的中文周报、客户说明或学习笔记，保留事实、引文和结论的确定程度。 |
| [humanizer](skills/humanizer/README.md) | 编辑已有英文邮件、方案或技术说明，保留作者语气、术语和数据。 |
| [ux-writing](skills/ux-writing/README.md) | 发布前检查界面文案、报错、命令行帮助和 README。对照实际行为核对承诺，让读者知道发生了什么、接下来能做什么。 |

### 办公文件

| 技能 | 什么时候用，能得到什么 |
| --- | --- |
| [docx](skills/docx/README.md) | 用 Word 模板生成正式方案，或修改指定段落、表格并核对版式。 |
| [xlsx](skills/xlsx/README.md) | 从清单或 CSV 整理 Excel 预算、编写公式、做汇总，再核对关键数值。 |
| [pptx](skills/pptx/README.md) | 按客户模板制作或更新 PowerPoint 汇报，核对版式和演讲者备注。 |
| [pdf](skills/pdf/README.md) | 提取规格表、处理扫描讲义、拆分附件或填写表单，保留来源页码并另存副本。 |

<a id="网络规划"></a>
<a id="华为数通工作流"></a>

### 华为网络 Stack

[单独安装技能](#单独安装技能) · [数通 Stack 关系图](#数通工程流程) · [安装数通整套插件](#整套安装华为网络-stack) · [双向调用](#数通与安全如何相互调用)

| 技能 | 功能与适用场景 | 上线使用是否需要华为账号 |
| --- | --- | --- |
| [huawei-network-stack](skills/huawei-network-stack/README.md) | 不确定用哪个技能时，从问题和材料判断路线，必要时补问，并调用或衔接所需技能。 | 调度和离线分析无需账号。在线操作遵循所选技能的权限要求。 |
| [huawei-datacom-advisor](skills/huawei-datacom-advisor/README.md) | 汇总规格、选型、光模块、PoE、兼容性等 14 个官方网页工具，适合查参数和交叉核验。 | 公开查询免登录。受限功能需要相应的华为账号、渠道权限或 O3 工具权限。 |
| [huawei-boq-review](skills/huawei-boq-review/README.md) | 审核售前 BOQ，找出板卡、电源、光模块、许可和冗余疑点，将待证参数交给数通查询。 | 本地审核无需账号。 |
| [huawei-campus-network-planning](skills/huawei-campus-network-planning/README.md) | 离线比较小型及多楼宇架构、核算容量和故障影响，也可用 eN Master 生成官方 LLD。 | 在线规划和导出需要 Uniportal 及对应 O3 工具权限。 |
| [huawei-ip-planning](skills/huawei-ip-planning/README.md) | 从地址池划分 VLAN 子网，保留既有与预留网段，输出 DHCP 候选范围、IPv6 /64 和 LLD 对照行。 | 离线运行，可选 Excel。 |
| [huawei-network-topology](skills/huawei-network-topology/README.md) | 由设计端口或已复核的竣工记录生成可编辑 draw.io 图、SVG 和链路索引。 | 离线运行，无需 O3。 |
| [huawei-wlan-planner](skills/huawei-wlan-planner/README.md) | 审阅 DWG、整理底图和截图确认单，按场景、期别和频段规划 AP，核对仿真和报告。 | 本地审图无需账号。在线规划、仿真和导出需要对应 Planner 权限。 |
| [huawei-dcn-network-planning](skills/huawei-dcn-network-planning/README.md) | 用 eN Master 规划 IP DCN，核对拓扑、连线和交付文档。 | 在线规划和导出需要 Uniportal 及对应 O3 工具权限。 |
| [huawei-cloudfabric-dcn-planning](skills/huawei-cloudfabric-dcn-planning/README.md) | 为 EVPN-VXLAN、NCE-Fabric 或 RoCEv2 场景规划容量、地址、ASN、VNI 和链路约束。 | 离线规划无需账号。 |
| [huawei-ftto-network-planning](skills/huawei-ftto-network-planning/README.md) | 用 FTTO Planner 做全光园区 HLD、LLD 设计，核对图纸与设备清单。 | 在线规划需要 Uniportal 及 FTTO Planner 权限。 |
| [huawei-sdwan-network-planning](skills/huawei-sdwan-network-planning/README.md) | 用 eN Master 规划 SD-WAN 站点、链路和业务网络，复核导出材料。 | 在线规划和导出需要 Uniportal 及对应 O3 工具权限。 |
| [huawei-config-translation](skills/huawei-config-translation/README.md) | 用 eN Master 做企业网络配置转换，对比差异与风险，生成割接前复核清单。 | 线上翻译需要对应 O3 工具权限。用 Python 审查已有脱敏导出文件可离线完成。 |
| [huawei-lld-to-config](skills/huawei-lld-to-config/README.md) | 校验项目修改后的 LLD 表，生成待审配置草稿和适用的 ZTP、跳线资料。 | 本地转换无需账号。 |
| [huawei-config-security-audit](skills/huawei-config-security-audit/README.md) | 对现有或候选配置做离线防御性基线审计，交付风险、证据行和加固建议。 | 离线审计无需账号。 |
| [huawei-cutover-and-diff](skills/huawei-cutover-and-diff/README.md) | 编写割接和回退预案，对比变更前后证据，给出放行、暂停或回退建议。 | 离线对比无需账号。 |
| [huawei-device-upgrade](skills/huawei-device-upgrade/README.md) | 核对版本路径、Flash、启动配置和高可用状态，整理升级就绪情况和回退计划。 | 离线核对无需账号。 |
| [huawei-netops-collector](skills/huawei-netops-collector/README.md) | 整理并脱敏已有采集结果。需要采集时，限已授权的明确设备和只读命令。 | 离线打包无需账号。在线采集需要对应设备的授权。 |
| [huawei-network-inspection](skills/huawei-network-inspection/README.md) | 按企业网络巡检、工程质量检查两种模式处理材料，归纳结果和整改项。 | 在线提交与生成报告需要对应 O3 工具权限。已有材料的本地预检和审阅可离线完成。 |
| [huawei-network-troubleshooting](skills/huawei-network-troubleshooting/README.md) | 对导出的诊断、日志或告警聚合事件，找出证据位置和故障假设。 | 本地日志分析无需账号。 |
| [huawei-nce-api-ops](skills/huawei-nce-api-ops/README.md) | 复核已有 NCE 导出或在明确授权的控制器上通过只读接口查询，整理报表。 | 离线报表无需账号。在线查询需要目标控制器的授权。 |

### 华为安全 Stack

[单独安装技能](#单独安装技能) · [安全 Stack 关系图](#huawei-security-stack-flow) · [安装安全整套插件](#整套安装华为安全-stack) · [双向调用](#数通与安全如何相互调用)

| 技能 | 功能与适用场景 |
| --- | --- |
| [huawei-security-stack](skills/huawei-security-stack/README.md) | 按交付物选择安全专家并衔接华为数通流程。 |
| [huawei-security-advisor](skills/huawei-security-advisor/README.md) | 核对安全产品规格、公告、许可和生命周期依据。 |
| [huawei-usg-vpn-engineering](skills/huawei-usg-vpn-engineering/README.md) | 审查 USG IPsec／IKEv2／SSL VPN 双端参数和脱敏配置。 |
| [huawei-usg-nat-routing-ha](skills/huawei-usg-nat-routing-ha/README.md) | 核对 USG NAT、多出口、PBR、HRP 与回程一致性。 |
| [huawei-mlps-security-architecture](skills/huawei-mlps-security-architecture/README.md) | 规划安全域、估算安全吞吐和日志留存容量。 |
| [huawei-antiddos-deployment](skills/huawei-antiddos-deployment/README.md) | 核对防护容量、清洗引流与回注、恢复证据。 |
| [huawei-nip-asg-content-security](skills/huawei-nip-asg-content-security/README.md) | 审查 IPS、应用管控和 TLS 检查范围与误报。 |
| [huawei-hisec-threat-ops](skills/huawei-hisec-threat-ops/README.md) | 归并现有安全告警和日志，整理需人工核验的处置线索。 |
| [huawei-nac-zerotrust-security](skills/huawei-nac-zerotrust-security/README.md) | 复核 802.1X、MAB、Portal、RADIUS 和园区准入。 |

### 技能开发与评估

| 技能 | 什么时候用，能得到什么 |
| --- | --- |
| [skill-creator](skills/skill-creator/README.md) | 编写或改进 Agent Skill，用触发样例和相同任务比较基线与改版的交付效果。 |
| [mcp-builder](skills/mcp-builder/README.md) | 将 API 或本地数据设计成 MCP 工具，用样本核对输入输出，并通过客户端实际调用 Python 或 TypeScript 服务。 |

### 安装前安全审查

| 技能 | 什么时候用，能得到什么 |
| --- | --- |
| [skill-scanner](skills/skill-scanner/README.md) | 新增或更新技能时，先对候选文件做本地静态检查，取得可定位的风险线索和中文修复建议。方法来源为 Sentry。 |
| [check-skills-zh](skills/check-skills-zh/README.md) | 结合技能用途和实际权限复核线索，区分误报、越权和未检查部分。可独立使用，也可选用 OpenAI 官方审查技能。 |
| [cisco-skill-scanner](skills/cisco-skill-scanner/README.md) | 用 Cisco CLI 检查固定版本的技能，对高危发现和扫描失败阻断后续步骤。适合本地安装和 CI。 |

<a id="huawei-stack-flow"></a>
<a id="华为网络-stack-的工程生命周期"></a>

## 华为数通与安全 Stack 的工程生命周期

两套 Stack 可独立安装。按本次要交付的成果选一个入口，说明需求并提供已有材料。入口会按需调用已安装的专家，可从任一阶段开始。

| 要解决的问题 | 从哪里开始 | 查看关系图 |
| --- | --- | --- |
| 审配单、做网络规划、迁移配置、复核割接或验收 | [`huawei-network-stack`](skills/huawei-network-stack/README.md) | [数通 · 专家分工](#数通工程流程) |
| 核对安全产品、规划安全域、评审准入和边界防护、分析告警 | [`huawei-security-stack`](skills/huawei-security-stack/README.md) | [安全 · 8 个专家](#huawei-security-stack-flow) |

**客户交付模板**　按[使用场景](skills/huawei-network-stack/references/proposal-delivery.md)从 [42 份文档与 12 本台账](skills/huawei-network-stack/references/proposal-catalog.md)中选用，华为官方 LLD 保留原件。安全 Stack 可单独整理文字稿。离线生成 Word、Excel 或 PDF 时，需安装同版本的数通入口并[配置生成环境](skills/huawei-network-stack/references/proposal-delivery.md#本地制作)，无需装齐数通专家。

### 数通与安全如何相互调用

主会话只把跨领域的子问题交给对方。职责明确时，直接调用对方已安装的专家。需要判断分工时，只请对方入口分派一次。同一问题沿用原需求编号，结果回到主会话汇总，避免两个入口反复转派。

[![数通入口将 WLAN 访客权限交给安全准入专家，安全入口将 VPN 路径问题交给数通 SD-WAN 专家。两条路线均由主会话汇总结果](docs/images/huawei-stack-handoff.png)](docs/images/huawei-stack-handoff.png)

- **[数通 → 安全](skills/huawei-network-stack/references/security-handoff.md)**　园区规划中的访客接入由 [`huawei-nac-zerotrust-security`](skills/huawei-nac-zerotrust-security/README.md) 复核，主会话把准入建议写回园区方案。
- **[安全 → 数通](skills/huawei-security-stack/references/datacom-handoff.md)**　分支 VPN 评审中的路径问题由 [`huawei-sdwan-network-planning`](skills/huawei-sdwan-network-planning/README.md) 复核，主会话把回程证据和待验证项写入评审报告。

缺少对应专家时，先完成可核实的部分，说明还需要哪些技能和资料。证据不足时保留暂停建议，由获授权的工程人员决定实际放行。客户端支持时，主会话可以把独立任务交给子 Agent，默认沿用主会话模型，由主会话核对交付。

### 数通工程流程

例如，园区和 WLAN 专家先核对各楼层的 AP 数量、交换机端口和 PoE 预算，再由配置专家根据已确认的 LLD 生成配置草稿，审计通过后交给割接专家复核。只查参数或审核配单时，直接走售前路线即可。

[![华为网络 Stack 按任务调度 19 个专家技能，覆盖售前、规划、配置、变更和运维](docs/images/huawei-stack-flow.png)](docs/images/huawei-stack-flow.png)

<a id="huawei-security-stack-flow"></a>

### 安全工程流程

例如，园区要做访客准入评审时，准入专家可根据终端类别、认证范围和访问要求整理 **S05 身份准入与访问授权方案**，并用 **W09 安全域与权限复核表** 记录谁能访问哪些资源、哪些例外还待审批。

[![华为安全 Stack 按任务调度 8 个专家，覆盖选型与规划、准入与互联、出口与防护、策略与运营，对应 S03 至 S10 专项文档](docs/images/huawei-security-stack-flow.png)](docs/images/huawei-security-stack-flow.png)

除图中的 S03 至 S10 外，**S01 网络安全建设方案书** 由安全入口汇总，**S02 配置安全基线审计报告** 由数通侧的[配置安全审计专家](skills/huawei-config-security-audit/README.md)负责。[安全专项模板与案例](skills/huawei-security-stack/references/customer-delivery.md)

<details>
<summary>编辑和重建三张关系图</summary>

编辑[双向调用图稿](docs/images/huawei-stack-handoff.spec.json)、[数通图稿](docs/images/huawei-stack-flow.spec.json)或[安全图稿](docs/images/huawei-security-stack-flow.spec.json)，按 [arch-diagram 使用说明](skills/arch-diagram/README.md)准备环境。在仓库根目录运行以下命令，核对新图后再替换对应的 PNG。

```sh
python3 skills/arch-diagram/scripts/render.py docs/images/huawei-stack-handoff.spec.json handoff-new.png --scale 2
python3 skills/arch-diagram/scripts/render.py docs/images/huawei-stack-flow.spec.json network-new.png --scale 2
python3 skills/arch-diagram/scripts/render.py docs/images/huawei-security-stack-flow.spec.json security-new.png --scale 2
```

</details>

### 使用前准备

- **本地准备。** 预检和配置翻译的本地审查脚本使用 Python 3.8+。支持该选项的 O3 环境预检可加 `--skip-network` 跳过对华为站点的可达性探测。需求问答可另行安装并使用 `grilling`，也可在普通对话里逐项确认。
- **在线工具。** 优先使用支持已登录会话、iframe 和下载的 `ego-browser`。相应指南允许时，可使用有同等能力的 Chromium 客户端或手工操作。使用前核对华为账号是否有对应权限。
- **数据与交付。** 只操作已获授权的设备、项目和文件。账号登录、验证码和平台条款由本人在官方界面处理。提交客户配置、巡检包或图纸前，明确核对项目、文件、服务及处理范围，并按适用约定脱敏。对图纸、配置和报告的工程可用性，由有相应权限和资质的人员复核。华为及其产品名称用于指明适用工具，技能由社区维护。

## 安装与调用

首次引入或更新技能时，先在客户端不会自动加载的位置审查候选包。已发版的 ZIP 从对应 Release 的 **Assets** 下载。要用 `main` 上的最新技能，可以用下方命令安装，或从对应提交的成功构建获取 `skill-zips`（单技能）和 `huawei-stack-plugins`（两套插件）。下载 Actions 产物后，先解开外层 ZIP，再选择对应技能或客户端的 ZIP。[GitHub Releases](https://github.com/cecewu3/cece-agent-skills/releases) · [主分支构建](https://github.com/cecewu3/cece-agent-skills/actions/workflows/check-skills.yml?query=branch%3Amain) · [安装前审查](INSTALL.md#先审查再安装)

**华为环境预检**　安装新版数通或安全 Stack 后可说「检查当前华为 Stack 的本地环境」。也可在对应入口目录运行 `python3 scripts/check_env.py --inventory --mode detect`。首次调用时按所选任务检查，离线工作无需 Ego Lite。[安装提示与命令](INSTALL.md#华为环境预检) · [按任务检查与修复](skills/huawei-network-stack/references/preflight.md)

**园区离线设计**　小型办公室先核对端口、PoE 和单点风险。多楼宇项目再核对共享上联、单设备故障及共用管道。可[查看样例和计算口径](skills/huawei-campus-network-planning/references/offline-design.md)，或[单独安装 IP 规划与拓扑绘制](INSTALL.md#单独安装园区离线工具)。验收用例保留待测状态。

**缺少依赖时**　可说「只补齐这次方案和台账所需的环境，先列出安装项」。两个入口都可运行 `python3 scripts/setup_env.py --task word --task excel` 预览。用户确认后按计划部署并复检，也可以沿用现有工具或跳过。[部署范围和操作步骤](skills/huawei-network-stack/references/deployment.md)

### 单独安装技能

先安装 Node.js（含 npm 和 `npx`）。在目标项目目录打开终端，挑一条命令执行，按提示选择客户端。`--skill` 后可换成[分类表](#按用途查找技能)中的技能名。要安装已经审查的本地副本，将命令里的 `cecewu3/cece-agent-skills` 换成该副本的本地路径。

```sh
npx skills add cecewu3/cece-agent-skills --skill huawei-datacom-advisor
npx skills add cecewu3/cece-agent-skills --skill huawei-usg-vpn-engineering
npx skills add cecewu3/cece-agent-skills --skill arch-diagram
```

没有命令行时，可在客户端技能管理页上传同名 ZIP。也可解压后复制**整个技能目录**，例如从源码复制 `skills/arch-diagram/` 到 Codex 项目的 `.agents/skills/`，得到 `.agents/skills/arch-diagram/SKILL.md`。Claude Code 项目使用 `.claude/skills/`。安装后新建会话，输入「使用 `arch-diagram` 根据这份材料画流程图」。[下载源码 ZIP](https://github.com/cecewu3/cece-agent-skills/archive/refs/heads/main.zip) · [ZIP 导入](INSTALL.md#网页客户端和无需命令行的安装) · [各客户端的技能目录](INSTALL.md#手动安装)

### 整套安装华为网络 Stack

从提供整套包的 Release 中选一个匹配客户端的 ZIP。试用版也可以从 Actions 的 `huawei-stack-plugins` 产物中获取，或按下方维护说明本地构建。文件名以 `huawei-network-stack-` 开头，后缀见表。解压后，在含 `huawei/` 的上一级目录执行安装命令。[本地构建](#仓库维护) · [各客户端完整步骤](INSTALL.md#huawei-plugins)

| 客户端 | ZIP 文件后缀 | 安装方式 | 安装后调用 |
| --- | --- | --- | --- |
| Claude Code | `claude-plugin.zip` | 先运行 `claude plugin marketplace add ./huawei`，再运行 `claude plugin install huawei@cece-huawei` | `/huawei:skills <任务>` |
| Codex | `codex-plugin.zip` | 先运行 `codex plugin marketplace add ./huawei`，再运行 `codex plugin add huawei@cece-huawei-local` | 打开 `/skills`，选择 `huawei-network-stack` |
| Cursor | `cursor-plugin.zip` | 把 `huawei/` 复制到 `~/.cursor/plugins/local/`，然后重新加载窗口 | 从 `/` 菜单找华为入口 |
| Gemini CLI | `gemini-plugin.zip` | `gemini extensions install ./huawei` | `/huawei:skills <任务>` |
| Antigravity CLI | `antigravity-plugin.zip` | `agy plugin install ./huawei` | 从 `/` 菜单选择 `huawei-network-stack` |
| Pi | `pi-plugin.zip` | `pi install ./huawei` | `/skill:huawei-network-stack <任务>` |
| OpenCode | `opencode-bundle.zip` | 在工作项目中运行 `OPENCODE_CONFIG_DIR="/path/to/huawei" opencode`，换成实际解压路径 | `/huawei <任务>` |

在 Windows PowerShell 中，从工作项目运行以下命令启动 OpenCode。

```powershell
$env:OPENCODE_CONFIG_DIR = "C:\path\to\huawei"
opencode
```

也可用 Skills CLI 一次装齐入口和 19 个专家。

```sh
npx skills add cecewu3/cece-agent-skills --skill huawei-network-stack huawei-datacom-advisor huawei-boq-review huawei-campus-network-planning huawei-ip-planning huawei-network-topology huawei-wlan-planner huawei-dcn-network-planning huawei-cloudfabric-dcn-planning huawei-ftto-network-planning huawei-sdwan-network-planning huawei-config-translation huawei-lld-to-config huawei-config-security-audit huawei-cutover-and-diff huawei-device-upgrade huawei-netops-collector huawei-network-inspection huawei-network-troubleshooting huawei-nce-api-ops
```

只导入 `huawei-network-stack.zip` 会装入调度入口。安装完成后，在新会话中输入「使用 `huawei-network-stack` 配置浏览器方式」，选择 `ego-browser`、客户端浏览器、人工操作或离线。Claude Code 和 Gemini CLI 可输入 `/huawei:skills` 查看能力概览。[浏览器配置](INSTALL.md#选择浏览器方式) · [数通调用案例](skills/huawei-network-stack/README.md#使用案例)

### 整套安装华为安全 Stack

用 Skills CLI 安装入口和 8 个专家。

```sh
npx skills add cecewu3/cece-agent-skills --skill huawei-security-stack huawei-security-advisor huawei-usg-vpn-engineering huawei-usg-nat-routing-ha huawei-mlps-security-architecture huawei-antiddos-deployment huawei-nip-asg-content-security huawei-hisec-threat-ops huawei-nac-zerotrust-security
```

用整套插件时，从对应 Release 或[主分支的成功构建](https://github.com/cecewu3/cece-agent-skills/actions/workflows/check-skills.yml?query=branch%3Amain)下载 `huawei-security-stack-<客户端>-plugin.zip`。OpenCode 对应 `huawei-security-stack-opencode-bundle.zip`。解压后，从包含 `huawei-security/` 的上一级目录操作。[安全插件完整步骤](INSTALL.md#huawei-security-plugins)

| 客户端 | 安装或加载 | 安装后调用 |
| --- | --- | --- |
| Claude Code | 依次执行 `claude plugin marketplace add ./huawei-security` 和 `claude plugin install huawei-security@cece-huawei-security` | `/huawei-security:skills <任务>` |
| Codex | 依次执行 `codex plugin marketplace add ./huawei-security` 和 `codex plugin add huawei-security@cece-huawei-security-local` | 从技能列表选择 `huawei-security-stack` |
| Cursor | 将 `huawei-security/` 复制到 `~/.cursor/plugins/local/`，重载客户端 | `/huawei-security <任务>` |
| Gemini CLI | `gemini extensions install ./huawei-security` | `/huawei-security:skills <任务>` |
| Antigravity CLI | `agy plugin install ./huawei-security` | 从技能列表选择 `huawei-security-stack` |
| Pi | `pi install ./huawei-security` | `/skill:huawei-security-stack <任务>` |
| OpenCode | `OPENCODE_CONFIG_DIR="/path/to/huawei-security" opencode`，替换成实际解压路径 | `/huawei-security <任务>` |

只导入 `huawei-security-stack.zip` 会装入调度入口。需要数通和安全双向调用时，在同一客户端安装两套，或补装任务需要的对方专家。安全技能可先离线使用，在线核参时再选择获准的浏览器。[双向调用案例](skills/huawei-security-stack/README.md#使用案例)

## 调用示例

- **找资料并学懂一个主题。** 用 `tavily-search` 找到原始论文或官方教程。要综合多份研究时，用 `tavily-research` 整理证据和分歧。确定要读哪篇后，把原文交给 `study-notion-skill`，生成带例题或自测题的学习笔记。
- **连续几周学习一项技能。** 用 `teach` 定下可检验的学习目标。以官方文档或教材为依据，每节练一个小目标，下次从学习记录里找出仍需复习的内容。
- **准备客户方案。** 先用 `grill-me` 确认目标和验收口径，再用 `to-questionnaire` 请客户补齐未知条件。有几个可行做法时用 `brainstorming` 比较成本、风险和范围，最后用 `doc-coauthoring` 把已确认的决定写进方案。
- **把项目记录交付给客户。** 用 `pdf` 从设备规格书提取带页码的参数，用 `xlsx` 汇总数量和预算，再把已核对的数字交给 `docx` 写进方案，或交给 `pptx` 做成汇报。
- **整理有线无线一体的改造需求。** 用 `huawei-network-stack` 读楼层与业务需求，判断是否需要园区和 WLAN 两项，再把各层 AP 的数量和供电需求带回设备清单。
- **把设备清单接入 Agent。** 用 `mcp-builder` 设计按资产编号查询 AP 安装位置的只读工具，再对照样例检查找到记录、查无记录和编号填错三种结果。[合成清单与验收用例](skills/mcp-builder/examples/ap-inventory.json)

## 仓库维护

**修改已有技能**时，从上方分类表打开使用指南，再点「技能指令」编辑同目录的 `SKILL.md`。功能变化时，同步核对指南里的调用方法和预期结果。详细资料一般在同目录的 `references/`，示例和模板在 `examples/` 或 `assets/`，执行工具在 `scripts/`。更新改编自上游的技能时，一并核对包内来源说明和许可证。

**新增技能或调整分类**时，在 `skills/<技能名>/` 内编写 `SKILL.md` 和面向使用者的 `README.md`。指南按「介绍」「如何使用」「使用案例」三节组织，给出一条可复制的请求和可核对的预期结果。在最符合主要用途的分类表中添加一行，第一列以技能目录名链接其 `README.md`。调整分类时移动表格行即可。

**记录来源**时，在技能目录内填写 `UPSTREAM.md`，从 `SKILL.md` 链接到它，并在[来源索引](SOURCES.md)登记。改编外部技能时写明作者或项目、实际采用的固定版本、许可及本地改动，随包保留适用的许可和署名文件。仅参考公开方法时说明参考范围。本仓库起步的技能可链接首次收录提交。更新上游版本时同步更新来源记录。测试会核对分类、来源索引与安装包内的来源入口。

在 Git 工作副本根目录运行以下命令。仓库测试使用 Python 3.9+ 和 PyYAML。三平台 CI 使用 Python 3.12，完整样本所需的 Office、PDF 和 CAD 依赖列在[检查工作流](.github/workflows/check-skills.yml)的安装步骤中。单独打包只需 Git 和 Python 3.7+ 的标准库。macOS/Linux 可用 `python3`，Windows 可用 `py -3`。

可先用随华为数通技能提供的 `python3 scripts/validate_skill.py` 检查入口结构和入口内的相对链接。给脚本传入若干技能目录时，仅检查指定技能。

CI 在运行仓库测试之前，先用固定版本的 Cisco CLI 逐个检查技能目录。出现高危或严重发现、扫描器出错或报告不完整时，后续测试、打包和发布任务都会停止。安装方还需对照自己的权限和数据范围进行语义复核。[本地受控安装](INSTALL.md#先审查再安装)

```sh
python -m unittest discover -s tests -v
python scripts/package_skills.py --output-dir dist
python scripts/package_huawei_stack.py --output-dir plugin-dist --version 1.0.0
python scripts/package_huawei_stack.py --stack security --output-dir plugin-dist --version 1.0.0
```

单技能包位于 `dist/`。华为整组包位于 `plugin-dist/`，按[数通成员清单](plugins/huawei/stack.json)和[安全成员清单](plugins/huawei-security/stack.json)复用独立技能内容，再加入客户端文件。将示例版本 `1.0.0` 换为目标版本。两个打包脚本均读取 Git 已跟踪文件在工作副本中的内容，新增技能资源或宿主清单需要先纳入跟踪。要分发可复现版本，请从目标提交的干净工作副本打包或取该提交的 Actions 构建产物。在线 Notion 写入和华为仿真需要在相应客户端及有权限的目标上另行验证。

维护者发布整仓版本时，在要发布的提交推送形如 `v1.0.0` 的新标签。三平台检查通过后，Actions 会把 `skill-zips` 中的单技能 ZIP 和 `huawei-stack-plugins` 中两套 Stack 的各客户端包，一并上传至同一 GitHub Release 的 Assets。

仓库存放可复用的说明、模板和合成样本。项目图纸、私人页面、凭据、受限第三方原件和运行产物留在各自的资料目录。

## 维护与贡献

**Cece** 是仓库维护者，确定收录方向和发布安排。[维护者主页](https://github.com/cecewu3)

**OpenAI Codex** 是本仓库的主要 AI 贡献者，参与技能改编、中文使用指南编写、跨平台打包和自动化测试。各技能的原作者、上游版本和许可列在来源索引中。[Codex 主页](https://github.com/codex) · [技能来源索引](SOURCES.md)

七个华为数通技能的原始元数据作者为 **wuchenchen**，由 **Gemini 4 Neon** 整理制作。软件许可适用于作者有权以 MIT 发布的本次新增原创材料。第三方文档、商标和原有技能沿用其各自条款。[本次新增内容的 MIT 许可证](LICENSE) · [技能来源索引](SOURCES.md)
