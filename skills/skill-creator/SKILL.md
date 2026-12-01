---
name: skill-creator
description: "把重复工作整理成可复用的 Agent Skill，编写或修订 SKILL.md，检查触发描述，设计任务用例并比较新旧版本的交付效果。Use to author, revise, test or benchmark an Agent Skill, including its activation description and real task outputs."
license: Apache-2.0
---

# 创建和改进 Agent Skills

改编自 Anthropic 的 `anthropics/skills`。[使用指南与案例](README.md) · [来源与改编说明](UPSTREAM.md)

先确定用户要交付的是新技能、已有技能的修订、触发描述，还是一次评测。复用本次对话中的实际输入、操作、纠正和输出要求。已有技能先读入口及相关资源，保留用户仍在使用的名称、参数和交付格式。

## 编写一个能独立使用的技能

1. **找一项实际工作。** 选一个用户会说的请求，写明输入、需要返回的东西，以及接收人怎样判断工作做对了。例如，现场人员交来几条记录，希望得到一张可交接的表。
2. **写入口。** 在 `<skill-name>/SKILL.md` 的 YAML 头部填写与目录一致的小写短横线名称和一段描述。描述说明做什么、什么请求适用；用一个相近的例子想清适用边界。正文用用户的工作语言写出可操作步骤和完成条件。
3. **让工作流能搬走。** 把模板、示例和较长资料放在技能自己的目录中，用相对链接引用。说明哪些能力是必要的，哪些只是便利条件。例如，能写文件时交付文件，只有对话时可交付可复制的内容。外部账户、绝对路径、工具名称和过往客户数据按本次环境确定。
4. **给一个前后对应的例子。** 展示从实际输入到预期输出的关键取舍。可参考[现场交接表示例](assets/handover-table.example.md)，按任务替换字段、缺项和验收方式。脚本适合解决反复出现且结果可检查的工作。

没有文件系统时，给出文件名、完整入口正文和必要资源的内容。能编辑项目时，在本次授权的目录完成修改，把试跑记录放在单独工作区。

## 先试任务，再判断改动

- **验证触发。** 给目标客户端看名称、描述和真实请求，记录是否实际选择了技能。覆盖应该触发的任务和用词相似但不该触发的任务。手动指定技能只验证执行路径。没有客户端时，可由同事做描述的纸面评审，记录为人工判断。
- **验证交付。** 从 2～3 个任务开始。新建技能和不使用技能的做法对照，修订技能和改动前的版本对照。双方收到相同的输入、权限和验收条件。检查最终交付物，对每项结果记下证据。参照[离线对照与评分](references/evaluate.md)和[合成用例](assets/evals.example.json)。
- **按失败原因修改。** 漏触发或误触发优先改描述。输入被正确识别但实际交付缺项时，改正文、示例或相关工具。用原用例检查回归，再用一道尚未参与修改的新题复测。
- **交付。** 给出可独立安装的技能目录或用户要求的格式，附一次实际任务的输入、输出与核查结果。只有草案或模拟对照时说明验证范围。没有子 Agent 或评测服务也可使用新对话或人工评审完成。

已有 Python 3.8+ 与 PyYAML 时，可从本技能目录运行 `python scripts/quick_validate.py "目标技能目录"` 检查基础元数据。在 Windows 可改用 `py -3`，macOS/Linux 可改用 `python3`。缺少解释器或库时，直接检查目录名、YAML 头部、描述及资源链接即可。[可选校验脚本](scripts/quick_validate.py)

In an English-language workflow, capture one real task, write the entry and its completion criteria, and compare the saved result against a baseline. Use an independent reviewer or a fresh session when available.
