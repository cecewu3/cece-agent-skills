# Skills

我的个人 AI Skills 仓库，用于统一存放、维护和复用不同场景下的技能。

学习整理只是其中一类。后续开发、研究、文档处理、工具协作和自动化等技能，也放在这个仓库中。每个 Skill 独立维护，按需安装和调用。

## 技能索引

| Skill | 调用标识 | 入口 | 用途 |
| --- | --- | --- | --- |
| Study_Notion_Skill | `$study-notion-skill` | [查看说明](study-notion-skill/SKILL.md) | 审阅学习资料，改写为详细 Notion 笔记，保留学习内容并核查写入结果 |
| 华为 WLAN Planner | `$huawei-wlan-planner` | [查看说明](huawei-wlan-planner/SKILL.md) | 审查 CAD、按场景规划无线覆盖、在 Planner 布点并核验仿真 |

新增 Skill 时同步更新本表。具体功能、依赖、权限和使用限制，以对应目录中的 `SKILL.md` 为准。

## 目录结构

每个 Skill 直接放在仓库根目录下，目录名使用小写字母、数字和连字符。界面显示名称可以保留更易辨认的写法。

```text
skills/
├── README.md
├── study-notion-skill/
│   ├── SKILL.md
│   ├── agents/
│   │   └── openai.yaml
│   ├── references/
│   └── assets/
└── huawei-wlan-planner/
    ├── SKILL.md
    ├── agents/
    ├── assets/
    ├── references/
    └── scripts/
```

后续技能与 `study-notion-skill/` 并列。每个目录必须有 `SKILL.md`；其他文件按实际需要添加，不建立没有用途的空目录。

| 文件或目录 | 作用 |
| --- | --- |
| `SKILL.md` | 技能标识、适用场景、执行流程与边界 |
| `agents/` | 客户端显示信息和调用配置，可选 |
| `references/` | 按需读取的补充资料，可选 |
| `scripts/` | 有明确用途且经过检查的执行脚本，可选 |
| `assets/` | 模板、示例和输出所需素材，可选 |

## 安装与使用

### 一行安装 WLAN Planner Skill

在 macOS 或 Linux 的终端运行以下命令。需要 Python 3、Codex 内置的 `skill-installer`，以及能够读取本私有仓库的 GitHub CLI 登录。命令引用 v12 的版本标签，安装器检测到已有同名目录时会提示先处理现有版本。

```sh
GITHUB_TOKEN="$(gh auth token --hostname github.com)" python3 "${CODEX_HOME:-$HOME/.codex}/skills/.system/skill-installer/scripts/install-skill-from-github.py" --repo cecewu3/skills --ref huawei-wlan-planner-v12 --path huawei-wlan-planner --method download
```

安装后重新打开 Codex，使用 `$huawei-wlan-planner`。进行在线网规前，根据当前任务检查本地工具和资料。[本地工具检测](huawei-wlan-planner/references/local-tools.md) · [资料盘点](huawei-wlan-planner/references/intake.md)

### 手动安装和更新

1. 在索引中选择需要的 Skill，先阅读其说明及相关脚本、依赖和权限要求。
2. 将该 Skill 的整个目录放入当前客户端支持的技能目录，不必一次安装整个仓库。
3. 已有同名技能时先比较版本并备份个人修改，再更新；不要直接覆盖。
4. 重新打开会话，并以客户端实际加载清单为准确认是否可用。

Codex 的常用技能目录为 `~/.codex/skills/`。例如，`study-notion-skill` 安装后应位于：

```text
~/.codex/skills/study-notion-skill/SKILL.md
```

通过 `$技能标识` 显式调用，例如：

```text
请使用 $study-notion-skill，把这个课程整理到我指定的Notion页面。
全部改写成详细笔记，保留学习细节、示例、原图、表格和习题答案，写入后检查并修复问题。
```

其他客户端的安装路径和调用方式按其自身规则处理，不假设配置可以直接通用。

## 新增与更新 Skill

1. **提炼可复用流程**：明确解决什么问题、何时使用，不把某一次任务的账号、路径或数据写死。
2. **建立独立目录**：在 `SKILL.md` 中写清技能名称、描述、必要步骤和操作边界；较长的条件性说明放入参考文件。
3. **检查完整内容**：审阅说明、脚本、依赖、外部访问和写入范围。引入第三方技能时保留来源与许可信息，安装前完成审查。
4. **做适当验证**：检查格式、相对链接、模板和脚本；复杂流程使用有代表性的场景验证。区分离线仿真、实际服务操作和未验证部分。
5. **同步索引与提交**：更新上方技能表，说明本次改动和验证结果，再提交到仓库。更新已有技能时保留无关内容和用户定制。

根 README 负责导航和通用约定。某个 Skill 的详细教程、运行条件和验证说明，放在它自己的目录中，避免随着技能增加把首页堆成使用手册。

## 数据与操作边界

仓库保存技能说明、必要脚本、可复用模板和维护文档。示例使用虚构或脱敏数据，不提交：

- 密码、Token、私钥、认证文件或会话数据。
- 私人页面内容、未脱敏截图、真实业务数据和个人学习记录。
- 未获授权分发的课程正文、书籍、图片及其他第三方材料。
- 每次任务的缓存、临时文件、构建产物和运行日志。

技能提供工作方法，不授予额外权限。连接外部服务、写入数据、公开发布或执行其他有影响的操作，仍按当前任务的实际授权进行；不在技能中嵌入个人凭据。

格式检查或离线测试通过，不等于所有环境都已验证。实际使用时仍需核对当前工具能力、依赖版本和执行结果。
