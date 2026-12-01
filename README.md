# Cece 的 Agent Skills

持续收录可复用工作流的个人技能库，涵盖资料检索与调研、学习笔记、中英文写作、办公文件、无线网络规划与技能维护。每个 Skill 都使用 [Agent Skills](https://agentskills.io/specification) 的 `SKILL.md` 格式，可按需安装到支持 Agent Skills 的客户端。

<a id="选择-skill"></a>

## 按用途查找技能

[资料检索与调研](#资料检索与调研) · [学习与笔记](#学习与笔记) · [写作与沟通](#写作与沟通) · [办公文件](#办公文件) · [网络规划](#网络规划) · [技能开发与评估](#技能开发与评估)

点击技能名可直接阅读或修改它的 `SKILL.md`。同名文件夹包含该技能的参考资料、示例或工具；安装和打包时使用整个文件夹。

### 资料检索与调研

| 技能 | 什么时候用，能得到什么 |
| --- | --- |
| [tavily-search](tavily-search/SKILL.md) | 查一个事实、概念或教程。通过关键词和来源筛选找到候选，再打开原文核对日期、适用条件和出处。 |
| [tavily-research](tavily-research/SKILL.md) | 系统学习或比较多种观点。拆分问题、补查证据薄弱处，整理成有引文的报告，注明分歧和待确认项。 |

### 学习与笔记

| 技能 | 什么时候用，能得到什么 |
| --- | --- |
| [study-notion-skill](study-notion-skill/SKILL.md) | 把指定网页、课程、书籍或文档整理成可编辑的学习笔记，保留示例、练习和个人学习记录。支持 Markdown 草稿及写入 Notion 后回读。 |
| [academy-guide](academy-guide/SKILL.md) | 为想学 Claude 功能、开发工具或开展团队培训的人查找匹配的官方课程、教程或 Academy 入口。 |

### 写作与沟通

| 技能 | 什么时候用，能得到什么 |
| --- | --- |
| [doc-coauthoring](doc-coauthoring/SKILL.md) | 与作者一起起草决策说明、提案或学习讲义，通过读者反馈找出还缺的证据。 |
| [internal-comms](internal-comms/SKILL.md) | 把工作记录变成周报、管理层简报或组内 FAQ，分清进展、障碍和待确认项。 |
| [humanizer-zh](humanizer-zh/SKILL.md) | 润色已有的中文周报、客户说明或学习笔记，保留事实、引文和结论的确定程度。[中文上游](https://github.com/op7418/Humanizer-zh) |
| [humanizer](humanizer/SKILL.md) | 编辑已有英文邮件、方案或技术说明，保留作者语气、术语和数据。[英文上游](https://github.com/blader/humanizer) |

### 办公文件

| 技能 | 什么时候用，能得到什么 |
| --- | --- |
| [docx](docx/SKILL.md) | 用 Word 模板生成正式方案，或修改指定段落、表格并核对版式。 |
| [xlsx](xlsx/SKILL.md) | 从清单或 CSV 整理 Excel 预算、编写公式、做汇总，再核对关键数值。 |
| [pptx](pptx/SKILL.md) | 按客户模板制作或更新 PowerPoint 汇报，核对版式和演讲者备注。 |
| [pdf](pdf/SKILL.md) | 提取规格表、处理扫描讲义、拆分附件或填写表单，保留来源页码并另存副本。 |

### 网络规划

| 技能 | 什么时候用，能得到什么 |
| --- | --- |
| [huawei-wlan-planner](huawei-wlan-planner/SKILL.md) | 审阅客户 DWG，整理截图确认单与 CAD 底图，按场景、期别和频段规划 AP，核对热力图、仿真点和导出报告。 |

### 技能开发与评估

| 技能 | 什么时候用，能得到什么 |
| --- | --- |
| [skill-creator](skill-creator/SKILL.md) | 编写或改进 Agent Skill，用触发样例和相同任务比较基线与改版的交付效果。 |
| [mcp-builder](mcp-builder/SKILL.md) | 将 API 或本地数据设计成 MCP 工具。业务同事可用合成样本核对输入输出，开发者可用 Python 或 TypeScript 实现服务，在客户端验证实际调用。 |

## 安装与调用

分类表链接到你正在查看的版本。默认安装使用 GitHub 默认分支，试用尚未合并的改动时使用相应分支的构建产物或本地工作副本。复现旧任务可以使用[学习笔记历史提交](https://github.com/cecewu3/cece-agent-skills/tree/a1e2fe9b2eea014612a3d6d2c12093363dcbb85d/study-notion-skill)或[华为 WLAN 网规 v12](https://github.com/cecewu3/cece-agent-skills/tree/huawei-wlan-planner-v12/huawei-wlan-planner)。单个技能的入口、脚本、模板和参考资料应来自同一份源码。

### 网页客户端和无需命令行的安装

1. **下载一个技能包。** 打开[最新正式版](https://github.com/cecewu3/cece-agent-skills/releases/latest)，在 **Assets** 中下载与分类表里技能同名的 ZIP，例如 `tavily-search.zip`，即可单独导入。试用尚未发布的 PR 时，在对应提交的 GitHub Actions 成功运行中下载 `skill-zips`，先解开外层 ZIP，再选择所需的技能包。
2. **也可以自己压缩。** 解压[默认分支源码 ZIP](https://github.com/cecewu3/cece-agent-skills/archive/refs/heads/main.zip)，或打开已有本地副本。选中需要的**单个技能文件夹**，使用系统文件管理器的“压缩为 ZIP”。打开包检查，第一层应为技能名文件夹，下一层能看到 `SKILL.md` 和随附资源。
3. **导入并验证。** 例如在 Claude 网页版打开 **Customize → Skills**，上传选好的单技能 ZIP 并启用。开启新对话，明确点名该技能并尝试下文的调用示例。其他支持 ZIP 导入的客户端按其技能管理页的提示操作。[Claude 技能包说明](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills)

客户端只能聊天、没有技能安装入口时，可以将选定的 `SKILL.md` 和本次步骤链接的参考文件作为对话附件，再提供任务输入。也可以由人阅读相同步骤，手动核对或导入结果。这种方式在当前对话生效，后续对话需要重新提供材料。

### 复制提示词安装

将下面整段复制到你正在使用的 Agent 对话中。默认把仓库提供的全部 Skill 安装到当前项目。没有项目时，安装到客户端的个人技能目录。可以在末尾限定范围，例如 `只安装 study-notion-skill` 或 `只安装“资料检索与调研”分类`。

```text
请从 https://github.com/cecewu3/cece-agent-skills 为我当前使用的 Agent 安装 Skill。

若我给了本地仓库、分支或 PR，使用指定副本或提交；否则读取仓库默认分支，并记录本次读取的提交。在「按用途查找技能」中查到技能名后，使用仓库顶层的同名文件夹，同一次安装使用同一份源码。默认安装全部 Skill。如果我指定了名称或分类，只安装所选技能。仅在我明确要求复现历史版本时使用旧提交或标签。

识别当前客户端，按它支持的方式安装完整的 Skill 目录。默认安装到当前项目。没有当前项目时，使用该客户端的个人技能目录。已有同名 Skill 时，保留现有版本并告诉我。

请直接完成安装，用客户端的技能列表确认识别状态，并告诉我安装位置。客户端没有技能列表时，请核对已安装的目录和 SKILL.md 并说明核对结果。如果客户端需要我手动导入或授权，请告诉我具体需要做哪一步。
```

### 手动安装

解压源码或单技能 ZIP，把所需 Skill 的**整个目录**复制到客户端的技能目录。以 Codex 项目为例，最终应看到 `.agents/skills/study-notion-skill/SKILL.md`。下表的 `~/` 表示当前用户主目录，Windows 文件资源管理器可在地址栏输入 `%USERPROFILE%` 打开该目录。

| 客户端 | 个人技能目录 | 项目或工作区技能目录 |
| --- | --- | --- |
| [Codex](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills) | `~/.agents/skills/` | `.agents/skills/` |
| [Claude Code](https://code.claude.com/docs/en/skills#skill-locations) | `~/.claude/skills/` | `.claude/skills/` |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `~/.gemini/skills/` | `.gemini/skills/` |
| [VS Code（GitHub Copilot）](https://code.visualstudio.com/docs/agents/reference/agent-skills-reference#_skill-locations) | `~/.copilot/skills/` | `.github/skills/` |
| [Grok Build 桌面端（原 Cursor）](https://docs.grok.com/build/agents-window/skills) | `~/.cursor/skills/` | `.cursor/skills/` |
| [Grok Build TUI](https://docs.grok.com/build/agents-window/skills#where-each-surface-looks-for-skills) | `~/.grok/skills/` | `.grok/skills/` |
| [OpenCode](https://opencode.ai/docs/skills/) | `~/.config/opencode/skills/` | `.opencode/skills/` |
| [OpenClaw](https://docs.openclaw.ai/tools/skills) | `~/.openclaw/skills/`（默认配置） | `<workspace>/skills/` |
| [Pi](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/skills.md#add-it-to-pi) | `~/.agents/skills/` | `.agents/skills/` |

Codex、Gemini CLI、OpenCode 和 Pi 都可以从 `~/.agents/skills/` 读取同一份技能目录。其他客户端可查阅 [Agent Skills 客户端目录](https://agentskills.io/clients)及其安装文档。

安装后可以在对话里直接说「使用 study-notion-skill」或「使用 huawei-wlan-planner」。也可以使用客户端提供的命令，例如 Codex 的 `$study-notion-skill` 和 Claude Code 的 `/study-notion-skill`。

| 当前条件 | 可以完成的工作 | 完成后如何核实 |
| --- | --- | --- |
| 有一份待润色的中文或英文草稿 | 将原文贴到对话中，按正文语言调用对应的 Humanizer | 对照原稿检查数字、引文和限定条件，按需采用修改 |
| 有待讨论的方案和读者问题 | 用 doc-coauthoring 在对话或 Markdown 里起草、请读者试读 | 让读者指出要做的决定、依据和下一步，记录仍答不出的问题 |
| Agent 或本机软件能编辑 Office 文件 | 用 xlsx、pptx、docx 生成文件或修改副本；仅能聊天时可先取得公式、逐页提纲或正文 | 重新打开输出，核对公式结果、演示备注或 Word 段落。排版检查需打开文件查看或渲染页面 |
| 有可读学习材料 | 生成 Markdown 学习笔记，自行导入或交给拥有 Notion 权限的同事 | 对照来源核对章节、示例及习题，注明草稿状态 |
| 客户端能读写指定 Notion 页面 | 写入笔记并保留原有学习记录 | 重新读取保存后的页面，核对正文和个人记录 |
| 能查看图纸或已有图片 | 由本机 CAD 工具、桌面查看器或人工识图，整理带位置的客户问题 | 对照原图检查楼层、尺寸和截图位置，记录无法辨认的部分 |
| 有可操作的浏览器及获授权的华为工程 | 保存点位、运行仿真，或由有权限的工程师按步骤操作 | 重新打开目标工程，核对点位、热力图和导出结果 |

### 使用 GitHub CLI 安装

在目标 Git 项目内运行下面的示例，将 `../cece-agent-skills` 换成本地仓库目录。要安装其他技能，将 `tavily-search` 换成分类表里的技能名即可。需要支持 `gh skill install --from-local` 的 GitHub CLI。[GitHub CLI 安装手册](https://cli.github.com/manual/gh_skill_install)

```sh
gh skill install "../cece-agent-skills" tavily-search --from-local --agent codex --scope project
```

**复现历史版本**时才使用下列两条固定版本命令。如果 `gh` 提示需要登录，先运行 `gh auth login`。

**Notion 学习笔记**

```sh
gh skill install cecewu3/cece-agent-skills study-notion-skill/SKILL.md --agent codex --scope project --pin a1e2fe9b2eea014612a3d6d2c12093363dcbb85d
```

**华为 WLAN 网规**

```sh
gh skill install cecewu3/cece-agent-skills huawei-wlan-planner/SKILL.md --agent codex --scope project --pin huawei-wlan-planner-v12
```

使用其他客户端时，将命令的 `--agent` 换成对应值，例如 `claude-code`、`gemini-cli`、`github-copilot`、`opencode` 或 `pi`。运行 `gh skill install --help` 可查看当前版本支持的客户端。要安装到个人目录，将 `--scope project` 改为 `--scope user`。安装后按客户端提示刷新技能列表或重新打开会话。

## 调用示例

**找一份原文，或调研一个主题**

- 「用 tavily-search 找到康奈尔大学学习策略中心关于主动回忆的原文。给出页面标题、链接，以及一条能在原文定位的练习建议。」
- 「用 tavily-research 比较手写和打字记笔记对学习效果的影响。分别看当堂理解和延迟回忆，核对原研究与后续研究，交代适用人群、分歧和缺少的证据。」

使用官方 Tavily CLI（`tvly`）时，`search`、`extract` 可在免登录限额内运行；调研技能可组合这两项完成多轮检索。直接调用托管的 `tvly research`、`map` 或 `crawl` 需要认证。安装技能包后，运行环境还需具备可用的检索工具与网络连接。[Tavily 官方使用说明](https://github.com/tavily-ai/skills#installation)

**从 WLAN 方案到客户交付**

- 资料：「用 pdf 从设备规格书提取每个 AP 型号的最大功耗和供电标准，保留单位和原始页码，便于核对 PoE 预算。」
- 预算：「用 xlsx 按楼层汇总 AP 数量和单价，保留输入列和预算公式。用一个已知小计复核总价。」
- 方案：「用 doc-coauthoring 写一份给客户经理的 WLAN 方案。分清仿真结果和现场待测项，让首次读到方案的人指出还需要确认的决定。」
- 正式文件：「用 docx 把定稿填入客户 Word 模板副本，保留页眉页脚，核对预算表和标题层级。」
- 汇报：「用 pptx 把已确认的预算和覆盖图放进客户演示模板。把待验证项写进演讲者备注，检查每页的图例和文字有没有被裁掉。」
- 周报：「用 internal-comms 把本周勘测记录整理成发给项目组的草稿。把已经完成的楼层、下周安排和等客户确认的问题分开写。」

学习时也可以先用 doc-coauthoring 把课堂笔记整理成同学能读懂的讲义，再用 pptx 做一场十分钟的分享。每个技能均可单独使用。

**润色已有草稿**

- 中文客户说明：「用 humanizer-zh 润色这段 WLAN 验收说明，给客户项目经理看。保留 5 GHz、−65 dBm 和『仅为仿真结果，待现场验证』。」
- 英文技术邮件：「Use humanizer to edit the following email for our deployment team. Keep the AP model, measurements, and quoted customer comments exactly as written.」

**整理学习资料**

```text
使用 study-notion-skill，根据这份课程为初学者写第一节的 Markdown 草稿，保留原理、示例和练习，在对话里给我看。
```

草稿只需提供可读材料。需要发布时，可说「把这节笔记写入我指定的 Notion 页面，保留已有学习记录，写后读回核对」，并提供目标页。当前客户端缺少写权限时，可以先取走草稿，页面状态记为待写入。[学习笔记模板](study-notion-skill/assets/lesson-note-template.md) · [写入和核验说明](study-notion-skill/references/notion-write-and-verify.md)

**学习 Claude，或改进自己的技能**

- 「用 academy-guide 帮我找一份官方入门材料。我想在 Claude 里把同一个项目的文档放在一起，供后续对话参考。」能查到有效官方目录时按学习目标选具体条目，否则使用对应的 Academy 入口。
- 「用 skill-creator 评估我的周报技能。给两个 Agent 同一份勘测记录，各自对比启用技能与未启用时的结果。核查有没有把待确认项写成事实，并附原文证据。」

**把设备清单做成 MCP 工具**

「用 mcp-builder 设计一个按资产编号查询 AP 安装位置的工具。先用包里的合成清单给我看查到、查无记录和编号填错时分别会得到什么。如果能启动本地服务，再通过 MCP 客户端实际调用，把结果填在预期旁边。」[合成清单与验收用例](mcp-builder/examples/ap-inventory.json)

**审查客户图纸或做无线规划**

```text
使用 huawei-wlan-planner 先审这份 DWG，列出已知信息和当前缺项，再整理带截图的客户确认单。
```

只有 DWG 也可以先审图。进入在线布点和仿真时，按当前任务核对工程、楼层和可上传的底图。[资料盘点](huawei-wlan-planner/references/intake.md) · [本地工具检测](huawei-wlan-planner/references/local-tools.md) · [场景化网规参考](huawei-wlan-planner/references/scenario-guides.md)

## 仓库维护

**修改已有技能**时，从上方分类表打开 `SKILL.md`，修改触发描述或工作步骤。详细资料一般在同目录的 `references/`，示例和模板在 `examples/` 或 `assets/`，执行工具在 `scripts/`。更新改编自上游的技能时，一并核对包内来源说明和许可证。

**新增技能或调整分类**时，在仓库顶层使用 `<skill-name>/SKILL.md` 作为入口，在最符合主要用途的分类表中添加一行。第一列以技能目录名为链接文字，指向该目录的 `SKILL.md`。变更分类只需移动对应表格行；新增分类时同步更新页首导航。测试会核对索引与实际入口，检查漏项、重复和错链。

在 Git 工作副本根目录运行以下命令。仓库测试使用 Python 3.9+ 和 PyYAML。三平台 CI 使用 Python 3.12，完整样本所需的 Office、PDF 和 CAD 依赖列在[检查工作流](.github/workflows/check-skills.yml)的安装步骤中。单独打包只需 Git 和 Python 3.7+ 的标准库。macOS/Linux 可用 `python3`，Windows 可用 `py -3`。

```sh
python -m unittest discover -s tests -v
python scripts/package_skills.py --output-dir dist
```

打包脚本以 Git 跟踪的文件名单为准，读取工作副本中的当前内容，在 `dist/` 生成每个技能独立的 ZIP。新增资源需先纳入 Git 跟踪。要分发可复现版本，请从目标提交的干净工作副本打包或取该提交的 Actions 构建产物。在线 Notion 写入和华为仿真需要在相应客户端及有权限的目标上另行验证。

维护者发布整仓版本时，在要发布的提交推送形如 `v1.0.0` 的新标签。三平台检查通过后，Actions 会把同次构建的单技能 ZIP 上传到对应的 GitHub Release。

仓库存放可复用的说明、模板和合成样本。项目图纸、私人页面、凭据、受限第三方原件和运行产物留在各自的资料目录。

由 [Cece](https://github.com/cecewu3) 维护，[OpenAI Codex](https://github.com/codex) 协助整理、编写和验证。
