# Cece 的 Agent Skills

持续收录可复用工作流的个人技能库，涵盖学习资料整理、无线网络规划等场景。每个 Skill 都使用 [Agent Skills](https://agentskills.io/specification) 的 `SKILL.md` 格式，可按需安装到支持 Agent Skills 的客户端。

## 选择 Skill

| Skill | 适合什么时候用 | 主要交付 | 安装版本 |
| --- | --- | --- | --- |
| [Notion 学习笔记](study-notion-skill/SKILL.md) · `study-notion-skill` | 把网页、课程、书籍或文档整理成可持续学习的笔记，或修订已有学习库 | 逐节整理知识、示例、图表和习题，保留学习记录，并在写入 Notion 后读回核查。 | [`a1e2fe9`](https://github.com/cecewu3/cece-agent-skills/tree/a1e2fe9b2eea014612a3d6d2c12093363dcbb85d/study-notion-skill) |
| [华为 WLAN 网规](huawei-wlan-planner/SKILL.md) · `huawei-wlan-planner` | 收到客户 DWG 要先审图，或需要按办公、学校、酒店等场景规划 Wi‑Fi | 提取墙线和尺寸，生成截图确认单与 CAD 底图，按期别和频段布放 AP、查看热力图和仿真点、核对导出报告。 | [`huawei-wlan-planner-v12`](https://github.com/cecewu3/cece-agent-skills/tree/huawei-wlan-planner-v12/huawei-wlan-planner) |

## 安装与调用

### 复制提示词安装

将下面整段复制到你正在使用的 Agent 对话中。默认把仓库提供的全部 Skill 安装到当前项目。没有项目时，安装到客户端的个人技能目录。只想装一个时，可以在末尾加上 `只安装 study-notion-skill`。

```text
请从 https://github.com/cecewu3/cece-agent-skills 为我当前使用的 Agent 安装 Skill。

读取仓库默认分支的 README。以「选择 Skill」索引中的目录和仓库顶层包含 SKILL.md 的独立技能目录为准，按目录去重。默认安装全部 Skill。如果我在这段提示词后指定了名称，只安装指定的 Skill。每项以索引的「安装版本」列为准。有固定版本链接时，使用链接对应的提交或标签。标为 main 或尚未列入索引时，使用本次读取的默认分支版本。

识别当前客户端，按它支持的方式安装完整的 Skill 目录。默认安装到当前项目。没有当前项目时，使用该客户端的个人技能目录。已有同名 Skill 时，保留现有版本并告诉我。

请直接完成安装，用客户端的技能列表确认识别状态，并告诉我安装位置。客户端没有技能列表时，请核对已安装的目录和 SKILL.md 并说明核对结果。如果客户端需要我手动导入或授权，请告诉我具体需要做哪一步。
```

### 手动安装

[下载默认分支 ZIP](https://github.com/cecewu3/cece-agent-skills/archive/refs/heads/main.zip) 或克隆本仓库，把所需 Skill 的**整个目录**复制到客户端的技能目录。需要固定版本时，从索引的「安装版本」列找到对应的提交或标签。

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

实际执行取决于客户端可用的工具和权限。学习资料写入需要有目标页面权限的 Notion 连接器。无线网规的在线步骤需要浏览器和有权限的华为 WLAN Planner 账号，本地审图和导出按步骤使用相应工具。

### 使用 GitHub CLI 安装

需要支持 [`gh skill install`](https://cli.github.com/manual/gh_skill_install) 的 GitHub CLI。如果 `gh` 提示需要登录，先运行 `gh auth login`。请在目标 Git 项目目录下执行。下面两条命令都以 Codex 为例，使用索引中的固定版本。

**Notion 学习笔记**

```sh
gh skill install cecewu3/cece-agent-skills study-notion-skill/SKILL.md --agent codex --scope project --pin a1e2fe9b2eea014612a3d6d2c12093363dcbb85d
```

**华为 WLAN 网规**

```sh
gh skill install cecewu3/cece-agent-skills huawei-wlan-planner/SKILL.md --agent codex --scope project --pin huawei-wlan-planner-v12
```

使用其他客户端时，将两条命令的 `--agent` 一起换成对应值，例如 `claude-code`、`gemini-cli`、`github-copilot`、`opencode` 或 `pi`。运行 `gh skill install --help` 可查看当前版本支持的客户端。要安装到个人目录，将 `--scope project` 改为 `--scope user`。安装后按客户端提示刷新技能列表或重新打开会话。

## 调用示例

**整理学习资料**

```text
使用 study-notion-skill 把这份课程整理到我指定的 Notion 页面。按章节保留原理、示例、练习和答案，写入后核查。
```

请提供资料来源和目标页面。需要写入时，使用具有权限的 Notion 连接器。[学习笔记模板](study-notion-skill/assets/lesson-note-template.md) · [写入和核验说明](study-notion-skill/references/notion-write-and-verify.md)

**审查客户图纸或做无线规划**

```text
使用 huawei-wlan-planner 先审这份 DWG，列出已知信息和当前缺项，再整理带截图的客户确认单。
```

只有 DWG 也可以先审图。进入在线布点和仿真时，按当前任务核对工程、楼层和可上传的底图。[资料盘点](huawei-wlan-planner/references/intake.md) · [本地工具检测](huawei-wlan-planner/references/local-tools.md) · [场景化网规参考](huawei-wlan-planner/references/scenario-guides.md)

## 仓库维护

在仓库顶层为每个 Skill 建独立目录，入口为 `<skill-name>/SKILL.md`。该目录进入默认分支后，即使还未列进索引，也会被通用提示词纳入全量安装。新增或更新时，审阅脚本、依赖和权限，验证入口与相对链接，并同步更新索引的「安装版本」列。没有固定版本时填写 `main`。详细步骤和适用限制放在对应的 Skill 目录。

仓库存放可复用的说明、模板和合成样本。项目图纸、私人页面、凭据、受限第三方原件和运行产物留在各自的资料目录。

由 [Cece](https://github.com/cecewu3) 维护，[OpenAI Codex](https://github.com/codex) 协助整理、编写和验证。
