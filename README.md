# Cece 的 Agent Skills

持续收录可复用工作流的个人技能库，涵盖中英文写作、Office 和 PDF 文档、学习资料、无线网络规划与技能维护。每个 Skill 都使用 [Agent Skills](https://agentskills.io/specification) 的 `SKILL.md` 格式，可按需安装到支持 Agent Skills 的客户端。

## 选择 Skill

| Skill | 适合什么时候用 | 主要交付 | 历史固定版本 |
| --- | --- | --- | --- |
| [Humanizer](humanizer/SKILL.md) · `humanizer` | 编辑已有的英文邮件、方案或技术说明 | 精简空话，保留原作者的语气、术语和数据。改编自 [blader/humanizer](https://github.com/blader/humanizer)。 | — |
| [Humanizer-zh](humanizer-zh/SKILL.md) · `humanizer-zh` | 编辑已有的中文周报、客户说明或学习笔记 | 理顺句子，保留事实、引文和结论的确定程度。改编自 [op7418/Humanizer-zh](https://github.com/op7418/Humanizer-zh)。 | — |
| [Excel 工作簿](xlsx/SKILL.md) · `xlsx` | 从清单或 CSV 整理预算，或修改已有工作簿 | 可编辑的工作表、公式和汇总，附关键数值的核算结果。 | — |
| [PowerPoint 演示文稿](pptx/SKILL.md) · `pptx` | 按客户模板制作汇报，或更新已有幻灯片 | 演示文件、演讲者备注和逐页核对方法。 | — |
| [Word 文档](docx/SKILL.md) · `docx` | 新建正式方案，或修改合同、报告和模板副本 | 有标题层级和表格的 Word 成稿，可核对修改范围与版式。 | — |
| [文档共创](doc-coauthoring/SKILL.md) · `doc-coauthoring` | 需要和作者一起写清提案、决策说明或学习讲义 | 供讨论的草稿、读者反馈，以及仍需补充的证据。 | — |
| [PDF 处理](pdf/SKILL.md) · `pdf` | 提取规格书里的参数表，处理扫描讲义、拆分附件或填写表单 | 带来源页码的摘录、表格或另存的 PDF 副本。 | — |
| [技能创建与评估](skill-creator/SKILL.md) · `skill-creator` | 编写新技能，或判断改版是否让不同 Agent 更容易完成任务 | 可试用的技能、触发样例、基线与改版的对照记录。 | — |
| [团队沟通](internal-comms/SKILL.md) · `internal-comms` | 把勘测记录整理成项目周报，给负责人写进展更新，或回答组内常见问题 | 按受众组织的沟通草稿，标明进展、障碍和待确认项。 | — |
| [Claude 学习资源](academy-guide/SKILL.md) · `academy-guide` | 查找 Claude 功能、开发工具或团队上手培训资料 | 与问题匹配的官方课程或教程，或对应的 Academy 入口。 | — |
| [Notion 学习笔记](study-notion-skill/SKILL.md) · `study-notion-skill` | 把网页、课程、书籍或文档整理成可持续学习的笔记，或修订已有学习库 | 逐节整理知识、示例、图表和习题，保留学习记录，并在写入 Notion 后读回核查。 | [`a1e2fe9`](https://github.com/cecewu3/cece-agent-skills/tree/a1e2fe9b2eea014612a3d6d2c12093363dcbb85d/study-notion-skill) |
| [华为 WLAN 网规](huawei-wlan-planner/SKILL.md) · `huawei-wlan-planner` | 收到客户 DWG 要先审图，或需要按办公、学校、酒店等场景规划 Wi‑Fi | 提取墙线和尺寸，生成截图确认单与 CAD 底图，按期别和频段布放 AP、查看热力图和仿真点、核对导出报告。 | [`huawei-wlan-planner-v12`](https://github.com/cecewu3/cece-agent-skills/tree/huawei-wlan-planner-v12/huawei-wlan-planner) |

## 安装与调用

上表第一列打开你正在查看的版本。默认安装使用 GitHub 默认分支，试用尚未合并的改动时使用相应分支的构建产物或本地工作副本。最后一列保留旧版本，供复现以前的任务。单个技能的入口、脚本、模板和参考资料应来自同一份源码。

### 网页客户端和无需命令行的安装

1. **下载一个技能包。** 发布版 v1.0.0 提供 [Notion 学习笔记](https://github.com/cecewu3/cece-agent-skills/releases/download/v1.0.0/study-notion-skill.zip) 和 [华为 WLAN 网规](https://github.com/cecewu3/cece-agent-skills/releases/download/v1.0.0/huawei-wlan-planner.zip)。试用 PR 中的技能时，打开对应提交的 GitHub Actions 成功运行，下载 `skill-zips` 并解开外层 ZIP。选择与技能同名的安装包导入，例如 `xlsx.zip`。
2. **也可以自己压缩。** 解压[默认分支源码 ZIP](https://github.com/cecewu3/cece-agent-skills/archive/refs/heads/main.zip)，或打开已有本地副本。选中需要的**单个技能文件夹**，使用系统文件管理器的“压缩为 ZIP”。打开包检查，第一层应为技能名文件夹，下一层能看到 `SKILL.md` 和随附资源。
3. **导入并验证。** 例如在 Claude 网页版打开 **Customize → Skills**，上传选好的单技能 ZIP 并启用。开启新对话，明确点名该技能并尝试下文的调用示例。其他支持 ZIP 导入的客户端按其技能管理页的提示操作。[Claude 技能包说明](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills)

客户端只能聊天、没有技能安装入口时，可以将选定的 `SKILL.md` 和本次步骤链接的参考文件作为对话附件，再提供任务输入。也可以由人阅读相同步骤，手动核对或导入结果。这种方式在当前对话生效，后续对话需要重新提供材料。

### 复制提示词安装

将下面整段复制到你正在使用的 Agent 对话中。默认把仓库提供的全部 Skill 安装到当前项目。没有项目时，安装到客户端的个人技能目录。只想装一个时，可以在末尾加上 `只安装 study-notion-skill`。

```text
请从 https://github.com/cecewu3/cece-agent-skills 为我当前使用的 Agent 安装 Skill。

若我给了本地仓库、分支或 PR，使用指定副本或提交；否则读取仓库默认分支，并记录本次读取的提交。按「选择 Skill」索引及仓库顶层的独立 SKILL.md 目录去重，同一次安装使用同一份源码。默认安装全部 Skill。如果我在这段提示词后指定了名称，只安装指定的 Skill。仅在我明确要求复现历史版本时使用表中旧提交或标签。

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

从本地安装当前版本时，在目标 Git 项目内执行下面的命令，将 `../cece-agent-skills` 换为本地仓库目录。需要支持 `gh skill install --from-local` 的 GitHub CLI。[GitHub CLI 安装手册](https://cli.github.com/manual/gh_skill_install)

```sh
gh skill install "../cece-agent-skills" humanizer --from-local --agent codex --scope project
gh skill install "../cece-agent-skills" humanizer-zh --from-local --agent codex --scope project
gh skill install "../cece-agent-skills" doc-coauthoring --from-local --agent codex --scope project
gh skill install "../cece-agent-skills" docx --from-local --agent codex --scope project
gh skill install "../cece-agent-skills" xlsx --from-local --agent codex --scope project
gh skill install "../cece-agent-skills" pptx --from-local --agent codex --scope project
gh skill install "../cece-agent-skills" pdf --from-local --agent codex --scope project
gh skill install "../cece-agent-skills" skill-creator --from-local --agent codex --scope project
gh skill install "../cece-agent-skills" internal-comms --from-local --agent codex --scope project
gh skill install "../cece-agent-skills" academy-guide --from-local --agent codex --scope project
gh skill install "../cece-agent-skills" study-notion-skill --from-local --agent codex --scope project
gh skill install "../cece-agent-skills" huawei-wlan-planner --from-local --agent codex --scope project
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

**审查客户图纸或做无线规划**

```text
使用 huawei-wlan-planner 先审这份 DWG，列出已知信息和当前缺项，再整理带截图的客户确认单。
```

只有 DWG 也可以先审图。进入在线布点和仿真时，按当前任务核对工程、楼层和可上传的底图。[资料盘点](huawei-wlan-planner/references/intake.md) · [本地工具检测](huawei-wlan-planner/references/local-tools.md) · [场景化网规参考](huawei-wlan-planner/references/scenario-guides.md)

## 仓库维护

在仓库顶层为每个 Skill 建独立目录，入口为 `<skill-name>/SKILL.md`。新增或更新时，同步维护索引、审阅脚本所需权限、验证入口与相对链接。详细步骤和适用限制放在对应的 Skill 目录。

在 Git 工作副本根目录运行以下命令。仓库测试使用 Python 3.9+ 和 PyYAML。三平台 CI 使用 Python 3.12，完整样本所需的 Office、PDF 和 CAD 依赖列在[检查工作流](.github/workflows/check-skills.yml)的安装步骤中。单独打包只需 Git 和 Python 3.7+ 的标准库。macOS/Linux 可用 `python3`，Windows 可用 `py -3`。

```sh
python -m unittest discover -s tests -v
python scripts/package_skills.py --output-dir dist
```

打包脚本以 Git 跟踪的文件名单为准，读取工作副本中的当前内容，在 `dist/` 生成每个技能独立的 ZIP。新增资源需先纳入 Git 跟踪。要分发可复现版本，请从目标提交的干净工作副本打包或取该提交的 Actions 构建产物。在线 Notion 写入和华为仿真需要在相应客户端及有权限的目标上另行验证。

维护者发布整仓版本时，在要发布的提交推送形如 `v1.0.0` 的新标签。三平台检查通过后，Actions 会把同次构建的单技能 ZIP 上传到对应的 GitHub Release。

仓库存放可复用的说明、模板和合成样本。项目图纸、私人页面、凭据、受限第三方原件和运行产物留在各自的资料目录。

由 [Cece](https://github.com/cecewu3) 维护，[OpenAI Codex](https://github.com/codex) 协助整理、编写和验证。
