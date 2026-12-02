# Cece 的 Agent Skills

持续收录可复用工作流的个人技能库，涵盖资料检索与调研、学习笔记、方案访谈与设计、中英文写作、办公文件、无线网络规划、华为数通项目交付与技能维护。每个 Skill 都使用 [Agent Skills](https://agentskills.io/specification) 的 `SKILL.md` 格式，可按需安装到支持 Agent Skills 的客户端。

[安装指南](INSTALL.md) · [技能来源索引](SOURCES.md) · [浏览全部技能文件](skills/)

<a id="选择-skill"></a>

## 按用途查找技能

[资料检索与调研](#资料检索与调研) · [学习与笔记](#学习与笔记) · [方案访谈与设计](#方案访谈与设计) · [写作与沟通](#写作与沟通) · [办公文件](#办公文件) · [华为网络 Stack](#华为网络-stack) · [技能开发与评估](#技能开发与评估) · [安装前安全审查](#安装前安全审查)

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

| 技能 | 功能与适用场景 | 上线使用是否需要华为账号 |
| --- | --- | --- |
| [huawei-network-stack](skills/huawei-network-stack/README.md) | 不确定用哪个技能时，从问题和材料判断路线，必要时补问，并调用或衔接所需技能。 | 调度和离线分析无需账号。在线操作遵循所选技能的权限要求。 |
| [huawei-datacom-advisor](skills/huawei-datacom-advisor/README.md) | 汇总规格、选型、光模块、PoE、兼容性等 14 个官方网页工具，适合查参数和交叉核验。 | 公开查询免登录。受限功能需要相应的华为账号、渠道权限或 O3 工具权限。 |
| [huawei-boq-review](skills/huawei-boq-review/README.md) | 审核售前 BOQ，找出板卡、电源、光模块、许可和冗余疑点，将待证参数交给数通查询。 | 本地审核无需账号。 |
| [huawei-campus-network-planning](skills/huawei-campus-network-planning/README.md) | 用 eN Master 梳理园区需求、选择拓扑、核对网络设计和交付清单。 | 在线规划和导出需要 Uniportal 及对应 O3 工具权限。 |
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

## 华为网络 Stack 的工程生命周期

`huawei-network-stack` 根据现有材料和交付目标选择当前阶段，按需要调用 17 个专家技能。只核对一个参数、审一张配单或分析已有报告时，可从对应阶段直接开始。主会话保留调度和复核，子 Agent 默认沿用主会话模型。[完整路由和案例](skills/huawei-network-stack/README.md)

```mermaid
flowchart LR
    A["售前核参与审单"] -->|已核规格和待确认项| B["方案规划与 LLD"]
    B -->|已确认的设计与设备范围| C["迁移翻译与配置生成"]
    C -->|草稿和安全审计证据| D["割接与升级复核"]
    D -->|前后快照和变更结论| E["验收巡检与日常运维"]
```

设计阶段可以用园区技能和 WLAN Planner 按楼层交换 AP 数量、点位、端口和 PoE。普通 IP DCN 和 CloudFabric 智算设计按拓扑目标分流。准备割接或升级时，带上安全审计结果和变更前证据，证据不足时保留暂停建议，由获授权的工程人员决定实际放行。

- **本地准备。** 预检和配置翻译的本地审查脚本使用 Python 3.8+。支持该选项的 O3 环境预检可加 `--skip-network` 跳过对华为站点的可达性探测。需求问答可另行安装并使用 `grilling`，也可在普通对话里逐项确认。
- **在线工具。** 优先使用支持已登录会话、iframe 和下载的 `ego-browser`。相应指南允许时，可使用有同等能力的 Chromium 客户端或手工操作。使用前核对华为账号是否有对应权限。
- **数据与交付。** 只操作已获授权的设备、项目和文件。账号登录、验证码和平台条款由本人在官方界面处理。提交客户配置、巡检包或图纸前，明确核对项目、文件、服务及处理范围，并按适用约定脱敏。对图纸、配置和报告的工程可用性，由有相应权限和资质的人员复核。华为及其产品名称用于指明适用工具，技能由社区维护。

## 安装与调用

首次引入或更新技能时，先把候选目录放在客户端不会自动加载的位置。需要按检查结果控制安装时，从可信仓库副本运行[安装前审查入口](INSTALL.md#先审查再安装)。正式版安装包见 [GitHub Releases](https://github.com/cecewu3/cece-agent-skills/releases/latest)，PR 对应的 Actions 构建提供单技能产物 `skill-zips` 和华为整组产物 `huawei-stack-plugins`。安装后可直接使用各指南里的案例。[各客户端安装方法](INSTALL.md) · [复制提示词安装](INSTALL.md#复制提示词安装)

只装一个华为数通技能时，可指定它的名称。在已审查的本地副本中，也可以直接复制完整的 `skills/<技能名>/` 文件夹到 `~/.agents/skills/` 或 `~/.claude/skills/`。目录内的 `references/`、`assets/`、`scripts/` 应随技能一起保留。[Skills CLI](https://github.com/vercel-labs/skills)

```sh
npx skills add cecewu3/cece-agent-skills --skill huawei-datacom-advisor
```

需要完整的华为网络 Stack 时，在同一版 Release 的 Assets 里选当前客户端的整组包。解压后有一个 `huawei/` 目录，里面包含调度入口和 17 个专家技能。只接受单技能 ZIP 的网页客户端可逐项导入所需技能。[按客户端安装 Stack](INSTALL.md#huawei-plugins) · [Stack 调用案例](skills/huawei-network-stack/README.md#使用案例)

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
```

单技能包位于 `dist/`。华为整组包位于 `plugin-dist/`，按 [Stack 成员清单](plugins/huawei/stack.json)复用同一份技能内容，再加入客户端文件。将示例版本 `1.0.0` 换为目标版本。两个打包脚本均读取 Git 已跟踪文件在工作副本中的内容，新增技能资源或宿主清单需要先纳入跟踪。要分发可复现版本，请从目标提交的干净工作副本打包或取该提交的 Actions 构建产物。在线 Notion 写入和华为仿真需要在相应客户端及有权限的目标上另行验证。

维护者发布整仓版本时，在要发布的提交推送形如 `v1.0.0` 的新标签。三平台检查通过后，Actions 会把 `skill-zips` 中的单技能 ZIP 和 `huawei-stack-plugins` 中的六个宿主插件、一个 OpenCode 配置包，一并上传至同一 GitHub Release 的 Assets。

仓库存放可复用的说明、模板和合成样本。项目图纸、私人页面、凭据、受限第三方原件和运行产物留在各自的资料目录。

## 维护与贡献

**Cece** 是仓库维护者，确定收录方向和发布安排。[维护者主页](https://github.com/cecewu3)

**OpenAI Codex** 是本仓库的主要 AI 贡献者，参与技能改编、中文使用指南编写、跨平台打包和自动化测试。各技能的原作者、上游版本和许可列在来源索引中。[Codex 主页](https://github.com/codex) · [技能来源索引](SOURCES.md)

七个华为数通技能的原始元数据作者为 **wuchenchen**，由 **Gemini 4 Neon** 整理制作。软件许可适用于作者有权以 MIT 发布的本次新增原创材料。第三方文档、商标和原有技能沿用其各自条款。[本次新增内容的 MIT 许可证](LICENSE) · [技能来源索引](SOURCES.md)
