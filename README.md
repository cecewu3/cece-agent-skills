# Cece 的 Agent Skills

面向学习、办公、软件工程和企业网络交付的 [Agent Skills](https://agentskills.io/specification) 合集。维护 30 个本仓库技能（含华为数通、安全两套 Stack），另提供 23 份上游使用说明和[pstack 工程插件](docs/upstream/pstack.md)的中文指南。

[版本下载](https://github.com/cecewu3/cece-agent-skills/releases/latest) · [安装指南](INSTALL.md) · [技能目录](#按用途查找技能) · [华为协作](#huawei-stack-flow) · [来源](SOURCES.md)

## 安装与调用

**第三方原版**　从[分类目录](#按用途查找技能)选择中文指南。准备 Python 3.9+、Git 和 [Cisco CLI](INSTALL.md#先审查再安装)，在可信仓库根目录按固定提交取原版，隔离扫描后[人工复核和安装](INSTALL.md#upstream)。下方命令不会安装或运行上游脚本。

```sh
python3 -I scripts/prepare_upstream.py grill-me
```

**上游安全复核**　pstack 两版、brainstorming、arch-diagram 和 skill-scanner 已有条件放行。docx 和 skill-creator [仅限隔离运行](INSTALL.md#isolated)。[逐项依据和适用条件](docs/upstreams.md#holds)

[上游版本与更新检查](docs/upstreams.md) · [pstack 说明](INSTALL.md#pstack) · [旧改编版 v1.7.0](https://github.com/cecewu3/cece-agent-skills/releases/tag/v1.7.0)

### 单独安装技能

**本仓库技能**　从 [Releases](https://github.com/cecewu3/cece-agent-skills/releases) 选择固定版本，下载 `study-notion-skill.zip` 等本仓库技能包，先[核对摘要并审查](INSTALL.md#先审查再安装)。也可使用以下在线命令，它会重新获取内容，无法保证版本固定或自动触发检查。

```sh
npx skills add cecewu3/cece-agent-skills --skill study-notion-skill
```

<a id="整套安装华为网络-stack"></a><a id="整套安装华为安全-stack"></a>

### 整套安装华为 Stack

| 适用场景 | 调度入口 | 安装方式 |
| --- | --- | --- |
| 配单、规划、割接与验收 | [huawei-network-stack](skills/huawei-network-stack/README.md) | [插件](INSTALL.md#huawei-plugins) · [CLI](skills/huawei-network-stack/README.md#如何使用) |
| 安全域、准入、VPN 与告警 | [huawei-security-stack](skills/huawei-security-stack/README.md) | [插件](INSTALL.md#huawei-security-plugins) · [CLI](skills/huawei-security-stack/README.md#如何使用) |

使用插件时，从 [Assets](https://github.com/cecewu3/cece-agent-skills/releases/latest) 选择带客户端名称的包。`huawei-network-stack.zip` 和 `huawei-security-stack.zip` **只包含调度入口**。

<details>
<summary><strong>Codex 安装示例</strong> · 数通与安全插件</summary>

下载所需的 ZIP，解压后在包含 `huawei/` 或 `huawei-security/` 的目录运行相应命令。

[数通插件](https://github.com/cecewu3/cece-agent-skills/releases/latest/download/huawei-network-stack-codex-plugin.zip)包含 1 个入口和 19 个专家。

```sh
codex plugin marketplace add ./huawei
codex plugin add huawei@cece-huawei-local
```

[安全插件](https://github.com/cecewu3/cece-agent-skills/releases/latest/download/huawei-security-stack-codex-plugin.zip)包含 1 个入口和 8 个专家。

```sh
codex plugin marketplace add ./huawei-security
codex plugin add huawei-security@cece-huawei-security-local
```

新建会话，在 `/skills` 中选择对应入口。若当前版本没有 `codex plugin add`，可用上表的 Skills CLI 命令。

</details>

<details>
<summary><strong>其他客户端</strong> · Claude Code、Cursor、Gemini CLI 等</summary>

Claude Code、Cursor、Gemini CLI、Antigravity CLI、Pi 和 OpenCode 用户可按[数通安装指南](INSTALL.md#huawei-plugins)或[安全安装指南](INSTALL.md#huawei-security-plugins)选包并加载。Claude Code 和 Gemini CLI 可用 `/huawei:skills` 或 `/huawei-security:skills` 查看已安装插件的能力。

</details>

<details>
<summary><strong>首次使用</strong> · 环境预检、依赖安装与浏览器选择</summary>

在新会话里说「检查当前华为 Stack 的本地环境，先列出这次任务缺少的工具」。也可在对应入口的技能目录用 Python 3.8+ 做[本地预检](INSTALL.md#华为环境预检)。

```sh
python3 scripts/check_env.py --inventory --mode detect
```

缺少依赖时，先[预览安装计划](INSTALL.md#环境检查未通过时)，确认后再部署并复检。离线任务无需浏览器。使用华为在线工具前请确认账号权限，按指南选择 [ego-browser、客户端浏览器或人工操作](INSTALL.md#选择浏览器方式)。

</details>

<a id="选择-skill"></a>

## 按用途查找技能

**[pstack 工程插件](docs/upstream/pstack.md)**　[60 个技能与 3 个自动化技能](docs/upstream/pstack.md#技能目录) · [安装与调用](INSTALL.md#pstack) · [选择技能](docs/pstack/poteto-help.md) · [任务调度](docs/pstack/poteto-mode.md)

下方包含 [30 个本仓库技能](skills/)及 [23 份上游指南](docs/upstream/)。展开分类，点击技能名查看中文指南、调用示例和来源。

<details>
<summary><strong>学习与调研</strong> · 查证原文、整理笔记、安排课程</summary>

### 资料检索与调研

| 技能 | 适用场景 |
| --- | --- |
| [tavily-search](docs/upstream/tavily-search.md) | 查证具体问题，核对原文、日期和适用范围。 |
| [tavily-research](docs/upstream/tavily-research.md) | 综合多份材料，写出带引文、分歧和待核项的研究报告。 |

### 学习与笔记

| 技能 | 适用场景 |
| --- | --- |
| [study-notion-skill](skills/study-notion-skill/README.md) | 把网页、书籍或课程整理成 Markdown 笔记，按需写入 Notion。 |
| [academy-guide](docs/upstream/academy-guide.md) | 查找适合个人学习或团队培训的 Claude 官方课程。 |
| [teach](docs/upstream/teach.md) | 把学习目标拆成短课，用练习和复习记录跟踪进度。 |

</details>

<details>
<summary><strong>方案设计</strong> · 澄清需求、比较方案、绘制架构图</summary>

### 方案访谈与设计

| 技能 | 适用场景 |
| --- | --- |
| [grill-me](docs/upstream/grill-me.md) | 分轮追问关键取舍，整理决定和待确认项。 |
| [to-questionnaire](docs/upstream/to-questionnaire.md) | 把缺失的信息整理成可发给客户或同事的问卷。 |
| [brainstorming](docs/upstream/brainstorming.md) | **条件放行** · 比较可行方案，明确范围、成本、风险和验收条件。 |
| [grill-with-docs](docs/upstream/grill-with-docs.md) | 结合项目资料访谈，按授权更新术语表和架构决策记录。 |
| [arch-diagram](docs/upstream/arch-diagram.md) | **条件放行** · 从组件、阶段和数据流生成可编辑的架构图或流程图。 |

</details>

<details>
<summary><strong>写作与办公</strong> · 中英文润色、团队沟通、Office 与 PDF</summary>

### 写作与沟通

| 技能 | 适用场景 |
| --- | --- |
| [doc-coauthoring](docs/upstream/doc-coauthoring.md) | 协作起草提案、决策说明或讲义，检查读者能否理解。 |
| [internal-comms](docs/upstream/internal-comms.md) | 把工作记录整理成周报、管理简报或团队 FAQ。 |
| [humanizer-zh](docs/upstream/humanizer-zh.md) | 润色中文稿，保留事实、引文和结论的确定程度。 |
| [humanizer](docs/upstream/humanizer.md) | 润色英文邮件和技术说明，保留原有语气、术语和数据。 |
| [ux-writing](docs/upstream/ux-writing.md) | 核对界面提示、报错、命令行帮助和 README。 |

### 办公文件

| 技能 | 适用场景 |
| --- | --- |
| [docx](docs/upstream/docx.md) | **隔离运行** · 校验 Word 文档、导出 PDF 或在副本上接受修订。 |
| [xlsx](docs/upstream/xlsx.md) | 把清单或 CSV 整理成 Excel 预算表，检查公式和汇总值。 |
| [pptx](docs/upstream/pptx.md) | 按模板制作 PowerPoint 汇报，核对版式和演讲者备注。 |
| [pdf](docs/upstream/pdf.md) | 提取带页码的资料，处理扫描件、拆分附件或填写表单。 |

</details>

<a id="网络规划"></a><a id="华为数通工作流"></a>

<details>
<summary><strong>华为数通</strong> · 配单、网络设计、配置迁移、变更与运维</summary>

### 华为网络 Stack

网段分配与拓扑绘制可[单独安装](INSTALL.md#单独安装园区离线工具)。[小型和多楼宇园区设计样例](skills/huawei-campus-network-planning/references/offline-design.md)

| 技能 | 适用场景 | 运行条件 |
| --- | --- | --- |
| [huawei-network-stack](skills/huawei-network-stack/README.md) | 按交付目标选择数通专家。 | 调度可离线 |
| [huawei-datacom-advisor](skills/huawei-datacom-advisor/README.md) | 核对规格、光模块、PoE 和兼容性。 | 公开查询免登录，受限工具需授权 |
| [huawei-boq-review](skills/huawei-boq-review/README.md) | 审核 BOQ 的板卡、电源、许可和冗余。 | 离线 |
| [huawei-campus-network-planning](skills/huawei-campus-network-planning/README.md) | 比较小型与多楼宇方案，核算容量和故障影响。 | 可离线，导出官方 LLD 需 O3 |
| [huawei-ip-planning](skills/huawei-ip-planning/README.md) | 从地址池划分子网，生成 DHCP 范围和 LLD 对照表。 | 离线 |
| [huawei-network-topology](skills/huawei-network-topology/README.md) | 按端口和链路记录生成 draw.io 图、SVG 和链路索引。 | 离线 |
| [huawei-wlan-planner](skills/huawei-wlan-planner/README.md) | 审阅底图，规划 AP 点位，核对无线仿真报告。 | 审图可离线，仿真需 Planner 权限 |
| [huawei-dcn-network-planning](skills/huawei-dcn-network-planning/README.md) | 规划 IP DCN，核对拓扑、连线和交付文件。 | 在线需 O3 |
| [huawei-cloudfabric-dcn-planning](skills/huawei-cloudfabric-dcn-planning/README.md) | 规划 EVPN-VXLAN 或 RoCEv2 网络的容量、地址和链路。 | 离线 |
| [huawei-ftto-network-planning](skills/huawei-ftto-network-planning/README.md) | 规划全光园区，核对 HLD、LLD 和设备清单。 | 在线需 FTTO Planner 权限 |
| [huawei-sdwan-network-planning](skills/huawei-sdwan-network-planning/README.md) | 规划分支站点、链路和业务网络。 | 在线需 O3 |
| [huawei-config-translation](skills/huawei-config-translation/README.md) | 转换配置并复核差异和迁移风险。 | 审查可离线，转换需 O3 |
| [huawei-lld-to-config](skills/huawei-lld-to-config/README.md) | 校验 LLD，生成待审配置草稿和跳线资料。 | 离线 |
| [huawei-config-security-audit](skills/huawei-config-security-audit/README.md) | 按安全基线审计配置，标注证据和加固建议。 | 离线 |
| [huawei-cutover-and-diff](skills/huawei-cutover-and-diff/README.md) | 编制割接与回退预案，对比变更前后证据。 | 离线 |
| [huawei-device-upgrade](skills/huawei-device-upgrade/README.md) | 核对升级路径、存储空间、启动配置和回退条件。 | 离线 |
| [huawei-netops-collector](skills/huawei-netops-collector/README.md) | 整理和脱敏采集结果，按授权只读采集。 | 整理可离线，采集需设备授权 |
| [huawei-network-inspection](skills/huawei-network-inspection/README.md) | 审阅企业网巡检和工程质量检查材料，跟踪整改。 | 审阅可离线，在线报告需 O3 |
| [huawei-network-troubleshooting](skills/huawei-network-troubleshooting/README.md) | 从日志、告警和诊断材料还原事件，列出故障假设。 | 离线 |
| [huawei-nce-api-ops](skills/huawei-nce-api-ops/README.md) | 整理 NCE 导出报表，按授权只读查询。 | 报表可离线，查询需控制器授权 |

</details>

<details>
<summary><strong>华为安全</strong> · 安全架构、园区准入、边界防护与告警</summary>

### 华为安全 Stack

| 技能 | 适用场景 |
| --- | --- |
| [huawei-security-stack](skills/huawei-security-stack/README.md) | 按交付目标选择安全专家，按需衔接数通任务。 |
| [huawei-security-advisor](skills/huawei-security-advisor/README.md) | 核对产品规格、公告、许可和生命周期。 |
| [huawei-usg-vpn-engineering](skills/huawei-usg-vpn-engineering/README.md) | 复核 USG IPsec、IKEv2 和 SSL VPN 的双端参数。 |
| [huawei-usg-nat-routing-ha](skills/huawei-usg-nat-routing-ha/README.md) | 核对 NAT、多出口、策略路由、高可用和回程路径。 |
| [huawei-mlps-security-architecture](skills/huawei-mlps-security-architecture/README.md) | 规划安全域，估算安全吞吐和日志留存容量。 |
| [huawei-antiddos-deployment](skills/huawei-antiddos-deployment/README.md) | 核对防护容量、清洗引流、回注和恢复证据。 |
| [huawei-nip-asg-content-security](skills/huawei-nip-asg-content-security/README.md) | 审查 IPS、应用管控和 TLS 检查范围及误报。 |
| [huawei-hisec-threat-ops](skills/huawei-hisec-threat-ops/README.md) | 归并安全告警与日志，整理待人工核验的处置线索。 |
| [huawei-nac-zerotrust-security](skills/huawei-nac-zerotrust-security/README.md) | 复核 802.1X、MAB、Portal、RADIUS 和园区准入。 |

</details>

<details>
<summary><strong>开发与审查</strong> · 创建技能、接入 MCP、检查安装风险</summary>

### 技能开发与评估

| 技能 | 适用场景 |
| --- | --- |
| [skill-creator](docs/upstream/skill-creator.md) | **隔离运行** · 校验技能入口，从评估结果生成离线静态报告。 |
| [mcp-builder](docs/upstream/mcp-builder.md) | 把 API 或本地数据封装成 MCP 工具，验证客户端调用。 |

### 安装前安全审查

| 技能 | 适用场景 |
| --- | --- |
| [skill-scanner](docs/upstream/skill-scanner.md) | **条件放行** · 按 Sentry 原版流程检查技能并复核静态发现。 |
| [check-skills-zh](docs/upstream/check-skills-zh.md) | 结合用途和权限复核风险，区分误报、越权和未检查项。 |
| [cisco-skill-scanner](docs/upstream/cisco-skill-scanner.md) | 用 Cisco CLI 在本地或 CI 阻断高危发现和扫描失败。 |

</details>

<details>
<summary><a id="调用示例"></a><strong>组合使用示例</strong> · 从多份资料到一份交付物</summary>

- **做学习笔记**　用 `tavily-search` 找原文，`tavily-research` 对比不同观点，再用 `study-notion-skill` 整理笔记和自测题。
- **写客户方案**　用 `grill-me` 梳理需求，`to-questionnaire` 整理客户问卷，再用 `doc-coauthoring` 把已确认的决定写进方案。
- **做预算汇报**　用 `pdf` 从规格书提取带页码的参数，`xlsx` 汇总数量与预算，核对后交给 `pptx` 制作演示文稿。
- **接入设备清单**　用 `mcp-builder` 创建只读查询工具，用虚构数据验证找到记录、查无记录和编号错误三种情况。

</details>

<a id="huawei-stack-flow"></a><a id="华为网络-stack-的工程生命周期"></a><a id="华为数通与安全-stack-的工程生命周期"></a><a id="数通与安全如何相互调用"></a>

## 华为数通与安全协作

在同一客户端安装两套 Stack，或按需补装另一套的专家。选择一个入口，说明目标并提供材料。主会话将跨领域问题交给对应专家，再汇总结果。

[![数通把 WLAN 访客准入交给安全专家，安全把 VPN 回程路径交给数通专家，两边都由主会话汇总](docs/images/huawei-stack-handoff.png)](docs/images/huawei-stack-handoff.png)

[数通转安全](skills/huawei-network-stack/references/security-handoff.md) · [安全转数通](skills/huawei-security-stack/references/datacom-handoff.md) · [子 Agent 分工与模型选择](skills/huawei-network-stack/README.md#子-agent-怎么分工和选模型)

<a id="数通工程流程"></a>

<details>
<summary><strong>数通工程流程图</strong> · 19 个专家，覆盖售前、规划、配置、变更和运维</summary>

用 `huawei-network-stack` 核对各层 AP 数量、交换机端口和 PoE 预算，再用已确认的 LLD 生成待审配置草稿。审计通过后再复核割接条件。[数通调用示例](skills/huawei-network-stack/README.md#使用案例)

[![华为网络 Stack 的专家分工与典型交付物](docs/images/huawei-stack-flow.png)](docs/images/huawei-stack-flow.png)

</details>

<a id="huawei-security-stack-flow"></a><a id="安全工程流程"></a>

<details>
<summary><strong>安全工程流程图</strong> · 8 个专家，覆盖选型、准入、互联、防护和运营</summary>

用 `huawei-security-stack` 评审访客准入，生成 S05 身份准入与访问授权方案，并用 W09 记录访问权限和待审批例外。S01 由安全入口汇总，S02 由数通侧的[配置安全审计专家](skills/huawei-config-security-audit/README.md)负责。[安全专项模板与案例](skills/huawei-security-stack/references/customer-delivery.md)

[![华为安全 Stack 的专家分工与 S03 至 S10 专项文档](docs/images/huawei-security-stack-flow.png)](docs/images/huawei-security-stack-flow.png)

</details>

**客户交付**　[按场景选择模板](skills/huawei-network-stack/references/proposal-delivery.md)，可用 [42 份文档和 12 本台账](skills/huawei-network-stack/references/proposal-catalog.md)，保留华为官方 LLD 原件。安全 Stack 可独立起草内容。[生成 Word、Excel 或 PDF](skills/huawei-network-stack/references/proposal-delivery.md#本地制作) 需安装同版本的数通入口。

<a id="使用前准备"></a>

**使用边界**　仅处理已授权的设备和资料。上传前核对目标服务并脱敏，登录与验证码由本人处理。证据不足时列出待核项，由获授权的工程人员复核并决定是否放行。

<a id="仓库维护"></a>

## 维护与贡献

第三方技能只维护[固定来源清单](upstreams.json)及[独立中文指南](docs/upstreams.md)。本仓库的安装包和插件不包含第三方原版。

<details>
<summary><strong>贡献指南</strong> · 新增技能、校验、打包与发布</summary>

1. 在 `skills/<技能名>/` 编写 `SKILL.md`。同目录的 `README.md` 应包含「介绍」「如何使用」「使用案例」，给出可复制的请求和预期结果。
2. 在首页最相关的分类表中登记一次，第一列用技能名链接指南。在 `UPSTREAM.md` 记录作者、版本、许可和改动，从 `SKILL.md` 和[来源索引](SOURCES.md)链接到它。保留上游要求的许可和署名文件。
3. 修改华为整套插件成员时，同步[数通清单](plugins/huawei/stack.json)或[安全清单](plugins/huawei-security/stack.json)。仅提交可公开的说明、模板和合成样本。

**PR 审核**　面向 `main` 的 PR 由 [Actions](.github/workflows/pr-review.yml) 按文件范围生成中文初审评论。[PR 事件工作流](.github/workflows/pr-review-request.yml)只发送信号，主分支按提交编号重新查询待审 PR，不读取候选运行产物。上游机器人草稿在更新检查成功后补查。维护者可在 Actions 中选择 PR review report，使用 `main` 和 PR 编号手动复查。同一基线与候选提交已有机器人报告时跳过。

**Codex 复核**　连接 GitHub 后，在 Codex 的 Code review 设置中为本仓库启用自动审查。需要复核草稿时，可由维护者评论 `@codex review 请按仓库规则用中文审查`。详见[审查约定](AGENTS.md)。规则报告、Codex 意见和 CI 结果分别核对。

**[低风险自动合并](docs/auto-merge.md)**　只处理维护者的小范围文字勘误和可重建的机器人差异清单。须同步主分支、审查无发现且全部适用检查通过。草稿或带标签的 PR 保留人工处理。

在 Git 工作副本根目录运行。测试使用 Python 3.9+，完整依赖见[检查工作流](.github/workflows/check-skills.yml)。Windows 可将 `python3` 换成 `py -3`。

```sh
python3 scripts/validate_skill.py
python3 -m unittest discover -s tests -v
python3 scripts/package_skills.py --output-dir dist
python3 scripts/package_huawei_stack.py --output-dir plugin-dist --version 1.0.0
python3 scripts/package_huawei_stack.py --stack security --output-dir plugin-dist --version 1.0.0
```

**[自动版本发布](docs/releases.md)**　纯文档、测试和仓库流程变更不发版。推送到 `main` 后，新增技能等入口升次版本，修订已有功能升补丁版本，移除入口交由维护者决定。发布前须通过供应链检查、Cisco 扫描、三平台测试和打包校验。打包只读取 Git 跟踪的文件，使用干净的工作副本并将示例版本换成目标版本。

试用 [main 构建](https://github.com/cecewu3/cece-agent-skills/actions/workflows/check-skills.yml?query=branch%3Amain)时，解开 `skill-zips` 或 `huawei-stack-plugins` 外层压缩包，再选择单技能或客户端包。

</details>

<details>
<summary><strong>关系图源文件</strong> · 编辑与重建</summary>

[双向调用](docs/images/huawei-stack-handoff.spec.json) · [数通](docs/images/huawei-stack-flow.spec.json) · [安全](docs/images/huawei-security-stack-flow.spec.json)。旧图由 [v1.7.0 改编工具](https://github.com/cecewu3/cece-agent-skills/tree/v1.7.0/skills/arch-diagram) 生成。使用 [arch-diagram 原版](docs/upstream/arch-diagram.md) 重建时请按原版 Node.js 工具说明核对图稿格式，先预览再替换。

</details>

[Cece](https://github.com/cecewu3) 维护本仓库。[OpenAI Codex](https://github.com/codex) 是主要 AI 贡献者，参与技能改编、中文文档、打包和测试。

华为相关技能由社区维护，产品名称用于说明适用范围。[MIT 许可](LICENSE)仅覆盖许可文件列明的原创材料。其他技能与第三方内容沿用[各自的来源与许可](SOURCES.md)。
