# pstack 中文使用指南

Lauren Tan 的工程工作流插件，基于 [Cursor 官方 pstack 0.15.51](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack)。保留插件名、60 个主技能、22 个工作流程和 2 个代理定义。另收录 3 个 Benny 自动化技能，默认不启用。[来源与改动](UPSTREAM.md) · [MIT](LICENSE) · [英文指南](docs/guide/README.md)

[安装与调用](#安装与调用) · [任务规划](#入口与任务规划) · [学习](#理解代码与学习) · [工程复核](#设计实现与复核) · [验证](#验证与工具) · [写作](#写作与经验沉淀) · [24 条原则](#工程原则) · [Benny](#benny-自动化)

## 从哪里开始

| 想做的事 | 从这里开始 |
| --- | --- |
| 不知道该用什么 | [poteto-help](skills/poteto-help/README.md) 帮你选技能，[poteto-mode](skills/poteto-mode/README.md) 负责执行多步骤任务 |
| 学习陌生项目 | [how](skills/how/README.md) 追踪实现，[why](skills/why/README.md) 查设计依据，[teach](skills/teach/README.md) 把二者讲清楚 |
| 做一次改版 | [architect](skills/architect/README.md) 先画接口，[tdd](skills/tdd/README.md) 验证行为，[blast-radius](skills/blast-radius/README.md) 检查受影响的调用方 |
| 准备客户交付 | [sharpen](skills/sharpen/README.md) 梳理验收条件，[technical-writing](skills/technical-writing/README.md) 组织说明，[unslop](skills/unslop/README.md) 精简文字 |

## 安装与调用

从本仓库选定的分支或版本取完整的 `plugins/pstack/`，保留隐藏目录。在仓库根目录可用下面的命令导出已提交的插件，先审查后加载。

```sh
git archive -o pstack.zip HEAD:plugins pstack
```

- **Cursor**　将解压出的 `pstack/` 放到 `~/.cursor/plugins/local/`，确认 `pstack/.cursor-plugin/plugin.json` 存在。重载窗口后从斜杠菜单选择 `/poteto-help` 或 `/poteto-mode`。
- **Claude Code**　在仓库根目录运行 `claude --plugin-dir ./plugins/pstack`，或将路径改成解压后的插件目录。用 `/pstack:poteto-help` 列出适用技能，`/pstack:poteto-mode` 进入流程。[工具映射](docs/harness/claude-code.md)
- **其他 Agent**　可在已审核的本地副本中，明确要求助手读 `plugins/pstack/skills/技能名/SKILL.md`，按授权执行。斜杠命令取决于客户端。仅支持平铺技能的客户端请避免覆盖已有的 `teach`，保留插件内的相对路径。

首次试用可在 Cursor 输入以下请求。Claude Code 将首词替换为 `/pstack:poteto-mode`。

```text
/poteto-mode 我在学习这个仓库。只读追踪一个技能如何变成 ZIP，列出源码位置和验证方式，不要写文件或发起外部请求。
```

**使用边界**　直接点名技能即可，不必先写入模型设置。模型、子代理和工具以当前会话的规则及授权为准。遇到缺少的工具时，明确哪些步骤未执行。外部写入、持续运行、安装、删除、付费和读取历史记录都需要对应授权。Bugbot、cursor-team-kit、应用控制器及外部服务不随包提供。

**与上游的差异**　这份改编保留原技能名，增加中文说明、显式调用与授权约束。PR 检查改用已授权的代码托管工具，状态图使用已有验证报告或获准的本地工具。上游的自动安装脚本、监视器和状态图执行器未随包分发。英文指南中的上游安装、模型与运行示例仅供参考。

## 技能目录

点击技能名查看用途、调用方法、可复制的例子和预期结果。工程原则可单独点名，也可由总入口按任务选用。

### 入口与任务规划

| 技能 | 用途 |
| --- | --- |
| [poteto-help](skills/poteto-help/README.md) | **选择技能**　按问题推荐具体技能、工作流程或工程原则。 |
| [poteto-mode](skills/poteto-mode/README.md) | **任务调度**　根据工程目标选择工作流程，按步骤调用其他技能并核对成果。 |
| [setup-pstack](skills/setup-pstack/README.md) | **模型与预算设置**　为执行、评审等角色规划模型和推理预算，可保存为后续会话规则。 |
| [sharpen](skills/sharpen/README.md) | **细化任务**　把宽泛的请求改写成更容易检验、范围清楚的任务。 |
| [reframe](skills/reframe/README.md) | **找准专业术语**　把口语描述映射到领域术语，借助相邻领域的概念重新表达问题。 |
| [in-your-own-words](skills/in-your-own-words/README.md) | **复述目标**　在动手前核对双方对问题和交付物的理解。 |
| [figure-it-out](skills/figure-it-out/README.md) | **定制复杂工作流程**　为没有现成流程的大任务设计分阶段、可追踪的执行方案。 |

### 理解代码与学习

| 技能 | 用途 |
| --- | --- |
| [how](skills/how/README.md) | **追踪实现**　沿调用链解释功能怎样运转、数据在哪里变化。 |
| [why](skills/why/README.md) | **追溯设计理由**　从实现、提交历史和已有记录区分设计动机与推测。 |
| [teach](skills/teach/README.md) | **讲透一个实现**　结合 how 与 why，循序解释一段现有工程的运行机制和设计原因。 |
| [bro](skills/bro/README.md) | **通俗翻译**　把上一条技术回复改写成听得懂的日常语言。 |
| [recall](skills/recall/README.md) | **找回工作上下文**　从获准查阅的聊天、分支或项目记录重建最近的工作进展。 |
| [ketchup](skills/ketchup/README.md) | **当前会话进展**　概括上次发言后发生的变化，并把等待决定的问题单列出来。 |
| [ketchup-video](skills/ketchup-video/README.md) | **视频进度简报**　用获准的截图、记录和字幕把会话进展做成短视频。 |

### 设计、实现与复核

| 技能 | 用途 |
| --- | --- |
| [architect](skills/architect/README.md) | **架构草图**　实现前划分模块职责、核心类型和调用接口。 |
| [interrogate](skills/interrogate/README.md) | **交叉评审**　从不同角度质疑设计假设，按证据筛选值得修正的问题。 |
| [arena](skills/arena/README.md) | **比较候选方案**　让不同候选方案解决同一问题，按共同标准选出基础方案。 |
| [swarm](skills/swarm/README.md) | **拆分并行调查**　将可独立验证的子问题分派给不同执行者，由主会话汇总。 |
| [blast-radius](skills/blast-radius/README.md) | **评估变更影响**　从修改点向调用方、持久化数据和外部接口追踪潜在影响。 |
| [benchmark-checklist](skills/benchmark-checklist/README.md) | **性能测量复核**　核实性能数据是否测到了目标操作，检查资源上限、错误率和重复性。 |
| [tdd](skills/tdd/README.md) | **测试驱动开发**　用一个先失败的行为测试约束修复，再做最小实现与重构。 |
| [typescript-best-practices](skills/typescript-best-practices/README.md) | **TypeScript 审查**　按 TypeScript 类型建模、边界解析和代码组织惯例复核实现。 |
| [no-comments](skills/no-comments/README.md) | **审查代码注释**　检查注释是否重复实现或描述了无法验证的约束。 |
| [no-prose](skills/no-prose/README.md) | **精简代理规则**　找出可以交给类型、测试或配置强制执行的重复说明。 |
| [correct](skills/correct/README.md) | **防止重复犯错**　从反复出现的问题选择结构性改进，优先在代码和检查机制中预防。 |

### 验证与工具

| 技能 | 用途 |
| --- | --- |
| [create-verification-skill](skills/create-verification-skill/README.md) | **创建应用验证技能**　把用户操作路径、检查点和证据要求整理为项目专用验证技能。 |
| [maintain-verification-skill](skills/maintain-verification-skill/README.md) | **维护应用验证技能**　用当前实现和实际操作校对已有验证步骤与功能地图。 |
| [create-formal-verification-skill](skills/create-formal-verification-skill/README.md) | **创建形式化验证技能**　为高代价、难穷举的状态或算法提炼不变量，设计专用验证流程。 |
| [maintain-formal-verification-skill](skills/maintain-formal-verification-skill/README.md) | **维护形式化验证技能**　定位代码变动带来的模型、证明或检查脚本偏差。 |
| [statechart](skills/statechart/README.md) | **验证结果可视化**　把 TLA+ 反例轨迹或 Lean 证明依赖整理成 Mermaid 图。 |
| [show-me-your-work](skills/show-me-your-work/README.md) | **记录决策依据**　为长任务留下按时间排序的决定、理由、证据和结果。 |
| [make-bot-ui](skills/make-bot-ui/README.md) | **设计机器人操作页**　设计通过服务端 Webhook 触发机器人的按钮、回执和异常反馈。 |

### 写作与经验沉淀

| 技能 | 用途 |
| --- | --- |
| [technical-writing](skills/technical-writing/README.md) | **技术写作**　按读者目标组织教程、操作指南、参考资料或原理说明。 |
| [unslop](skills/unslop/README.md) | **精简文字**　去除套话、重复结论和夸张修饰，保留原意。 |
| [automate-me](skills/automate-me/README.md) | **提炼个人工作方式**　从重复反馈和已授权的样例提炼个人工作习惯，起草模式技能。 |
| [reflect](skills/reflect/README.md) | **复盘并改进技能**　将当前会话中可复用的纠正意见映射到现有技能。 |

### 工程原则

| 技能 | 用途 |
| --- | --- |
| [principle-attack-the-premise](skills/principle-attack-the-premise/README.md) | **检验共同假设**　多种修法都失败时，先验证它们依赖的同一个前提。 |
| [principle-boundary-discipline](skills/principle-boundary-discipline/README.md) | **明确校验边界**　把不可信输入的解析和错误处理放在系统边界。 |
| [principle-build-the-lever](skills/principle-build-the-lever/README.md) | **先做可复用工具**　把重复修改或验证变成可重复执行的脚本、生成器或检查器。 |
| [principle-encode-lessons-in-structure](skills/principle-encode-lessons-in-structure/README.md) | **把教训固化为约束**　将反复出现的提醒变成可检查的结构或规则。 |
| [principle-exhaust-the-design-space](skills/principle-exhaust-the-design-space/README.md) | **比较设计空间**　用多个小原型探索没有先例的交互或架构选择。 |
| [principle-experience-first](skills/principle-experience-first/README.md) | **从使用体验取舍**　根据用户实际完成任务的难易程度决定功能优先级。 |
| [principle-explain-the-number](skills/principle-explain-the-number/README.md) | **解释指标来源**　追踪指标定义与变化机制，避免把相关性写成因果。 |
| [principle-fix-root-causes](skills/principle-fix-root-causes/README.md) | **定位根因**　从表面故障追溯到第一个不符合预期的环节。 |
| [principle-foundational-thinking](skills/principle-foundational-thinking/README.md) | **先定基础结构**　先确定数据、所有权和并发约束，再设计处理逻辑。 |
| [principle-guard-the-context-window](skills/principle-guard-the-context-window/README.md) | **控制上下文用量**　在大量材料中保留影响决策的证据和可回查位置。 |
| [principle-laziness-protocol](skills/principle-laziness-protocol/README.md) | **缩小改动范围**　识别无必要的抽象、参数透传和重复实现。 |
| [principle-make-operations-idempotent](skills/principle-make-operations-idempotent/README.md) | **让操作可安全重试**　设计在失败重试、重复请求和部分完成后仍能收敛的操作。 |
| [principle-migrate-callers-then-delete-legacy-apis](skills/principle-migrate-callers-then-delete-legacy-apis/README.md) | **迁移旧接口**　先追踪调用方并完成迁移，再判断能否删除旧接口。 |
| [principle-minimize-reader-load](skills/principle-minimize-reader-load/README.md) | **降低阅读成本**　减少读懂一段代码所需的跳转与隐含状态。 |
| [principle-model-the-domain](skills/principle-model-the-domain/README.md) | **领域建模**　把业务规则、合法状态和允许的操作显式建模。 |
| [principle-never-block-on-the-human](skills/principle-never-block-on-the-human/README.md) | **减少无谓确认**　对已授权、低风险且可逆的小事自行判断，保留关键决策点。 |
| [principle-outcome-oriented-execution](skills/principle-outcome-oriented-execution/README.md) | **按最终目标推进**　用最终可用的能力衡量迁移或重写进度。 |
| [principle-prove-it-works](skills/principle-prove-it-works/README.md) | **用真实产物验证**　通过实际交付物和可观察行为核对完成情况。 |
| [principle-redesign-from-first-principles](skills/principle-redesign-from-first-principles/README.md) | **从约束重新设计**　新需求改变核心假设时，从当前目标重新评估已有结构。 |
| [principle-separate-before-serializing-shared-state](skills/principle-separate-before-serializing-shared-state/README.md) | **隔离并发写入**　优先消除共享写入，再保护仍然必须共享的状态。 |
| [principle-sequence-verifiable-units](skills/principle-sequence-verifiable-units/README.md) | **拆成可验证步骤**　把大任务切成每一步都可单独核实的小交付。 |
| [principle-subtract-before-you-add](skills/principle-subtract-before-you-add/README.md) | **先清理再扩展**　识别已失效或重复的逻辑，再确定新增需求的最小实现。 |
| [principle-test-behavior-not-implementation](skills/principle-test-behavior-not-implementation/README.md) | **测试外部行为**　用可观察结果表达预期，让测试能发现真实回归。 |
| [principle-type-system-discipline](skills/principle-type-system-discipline/README.md) | **用类型表达约束**　让类型区分含义不同的值，并排除非法组合。 |

### Benny 自动化

以下 3 项是[独立自动化材料](automations/benny/README.md)，不在主插件的斜杠菜单中。只读试演可使用脱敏样例。启用前核对目标与权限。

| 技能 | 用途 |
| --- | --- |
| [setup-benny](automations/benny/skills/setup-benny/README.md) | **准备反馈自动化**　规划 Slack、工单系统、目标仓库和测试控制器的接入。 |
| [triage-issue-reports](automations/benny/skills/triage-issue-reports/README.md) | **反馈分类与去重**　从已授权的反馈线程提取证据，判断归属、重复工单与待补信息。 |
| [reproduce-and-fix-issues](automations/benny/skills/reproduce-and-fix-issues/README.md) | **复现反馈并准备修复**　在受控环境复现已分流的问题，核验已有修复并整理前后证据。 |
