# Cece 的 Codex Skills

可按需安装的个人技能库。目前收录学习资料整理和无线网络规划两个 Skill。

## 选择 Skill

| Skill | 适合什么时候用 | 主要交付 |
| --- | --- | --- |
| [Study_Notion_Skill](study-notion-skill/SKILL.md) · `$study-notion-skill` | 把网页、课程、书籍或文档整理成可持续学习的笔记，或修订已有学习库 | 逐节整理知识、示例、图表和习题，保留学习记录，并在写入 Notion 后读回核查。 |
| [华为 WLAN Planner](huawei-wlan-planner/SKILL.md) · `$huawei-wlan-planner` | 收到客户 DWG 要先审图，或需要按办公、学校、酒店等场景规划 Wi‑Fi | 提取墙线和尺寸，生成截图确认单与 CAD 底图，按期别和频段布放 AP、查看热力图和仿真点、核对导出报告。 |

## 一行安装

适用于 macOS 和 Linux 的 Bash 或 Zsh。需要 Python 3、带内置 `skill-installer` 的 Codex，以及已登录且能读取此私有仓库的 `gh`。下面两条命令分别固定到已审阅的版本。

**学习笔记 · [当前修订](https://github.com/cecewu3/skills/tree/a1e2fe9b2eea014612a3d6d2c12093363dcbb85d/study-notion-skill)**

```sh
GITHUB_TOKEN="$(gh auth token --hostname github.com)" python3 "${CODEX_HOME:-$HOME/.codex}/skills/.system/skill-installer/scripts/install-skill-from-github.py" --repo cecewu3/skills --ref a1e2fe9b2eea014612a3d6d2c12093363dcbb85d --path study-notion-skill --method download
```

**无线网规 · [v12](https://github.com/cecewu3/skills/tree/huawei-wlan-planner-v12/huawei-wlan-planner)**

```sh
GITHUB_TOKEN="$(gh auth token --hostname github.com)" python3 "${CODEX_HOME:-$HOME/.codex}/skills/.system/skill-installer/scripts/install-skill-from-github.py" --repo cecewu3/skills --ref huawei-wlan-planner-v12 --path huawei-wlan-planner --method download
```

安装后重新打开 Codex 会话，用 `$技能标识` 调用。同名 Skill 已存在时，安装器会退出并保留本地目录。更新前先对比版本、备份个人修改。也可以把完整的 Skill 目录复制到当前客户端的技能目录。

## 调用示例

**整理学习资料**

```text
使用 $study-notion-skill，把这份课程整理到我指定的 Notion 页面。按章节保留原理、示例、练习和答案，写入后核查。
```

请提供资料来源和目标页面。需要写入时，使用具有权限的 Notion 连接器。[学习笔记模板](study-notion-skill/assets/lesson-note-template.md) · [写入和核验说明](study-notion-skill/references/notion-write-and-verify.md)

**审查客户图纸或做无线规划**

```text
使用 $huawei-wlan-planner，先审这份 DWG，列出已知信息和当前缺项，再整理带截图的客户确认单。
```

只有 DWG 也可以先审图。进入在线布点和仿真时，按当前任务核对工程、楼层和可上传的底图。[资料盘点](huawei-wlan-planner/references/intake.md) · [本地工具检测](huawei-wlan-planner/references/local-tools.md) · [场景化网规参考](huawei-wlan-planner/references/scenario-guides.md)

## 仓库维护

每个 Skill 在仓库根目录保留独立的 `SKILL.md`。按需添加 `references/`、`scripts/`、`assets/` 和 `agents/`。新增或更新时，审阅脚本、依赖和权限，验证入口与相对链接，再同步首页索引及安装版本。详细步骤和适用限制放在对应的 Skill 目录。

仓库存放可复用的说明、模板和合成样本。项目图纸、私人页面、凭据、受限第三方原件和运行产物留在各自的资料目录。

由 [Cece](https://github.com/cecewu3) 维护，[OpenAI Codex](https://github.com/codex) 协助整理、编写和验证。
