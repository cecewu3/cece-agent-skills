# pstack 中文使用指南

> **条件放行** · 仅适用于分别核验过的 Cursor 和 Claude Code 整包。监视 PR、安装工具及加载视图模块前需单独确认授权。[复核依据](../upstreams.md#holds)

Lauren Tan（poteto）创作的 [Cursor 官方 pstack 0.15.51](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack)。这里提供 60 个主技能和 3 个 Benny 技能的中文用法，原始指令、代理、工作流和脚本由作者仓库提供。[英文指南](https://github.com/cursor/plugins/blob/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/docs/guide/README.md) · [许可](https://github.com/cursor/plugins/blob/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/LICENSE)

[安装与调用](#安装与调用) · [任务规划](#入口与任务规划) · [学习](#理解代码与学习) · [工程复核](#设计实现与复核) · [验证](#验证与工具) · [写作](#写作与经验沉淀) · [24 条原则](#工程原则) · [Benny](#benny-自动化)

## 从哪里开始

| 想做的事 | 从这里开始 |
| --- | --- |
| 不知道该用什么 | [poteto-help](../pstack/poteto-help.md) 帮你选技能，[poteto-mode](../pstack/poteto-mode.md) 负责执行多步骤任务 |
| 学习陌生项目 | [how](../pstack/how.md) 追踪实现，[why](../pstack/why.md) 查设计依据，[teach](../pstack/teach.md) 把二者讲清楚 |
| 做一次改版 | [architect](../pstack/architect.md) 先画接口，[tdd](../pstack/tdd.md) 验证行为，[blast-radius](../pstack/blast-radius.md) 检查受影响的调用方 |
| 准备客户交付 | [sharpen](../pstack/sharpen.md) 梳理验收条件，[technical-writing](../pstack/technical-writing.md) 组织说明，[unslop](../pstack/unslop.md) 精简文字 |

## 安装与调用

见 [Cursor 和 Claude Code 原版安装](../../INSTALL.md#pstack)。两种客户端使用上游不同目录，保留各自相对路径。原版含安装依赖、监视器、工作区检查和状态图执行工具。先核对脚本和权限，勿把示例请求视为技术隔离措施。

首次试用可在 Cursor 输入以下请求。Claude Code 将首词替换为 `/pstack:poteto-mode`。

```text
/poteto-mode 我在学习这个仓库。只读追踪一个技能如何变成 ZIP，列出源码位置和验证方式，不要写文件或发起外部请求。
```

**使用边界**　直接点名技能即可，不必先写入模型设置。模型、子代理和工具以当前会话的规则及授权为准。遇到缺少的工具时，明确哪些步骤未执行。外部写入、持续运行、安装、删除、付费和读取历史记录都需要对应授权。Bugbot、cursor-team-kit、应用控制器及外部服务不随包提供。

## 技能目录

点击技能名查看用途、调用方法、可复制的例子和预期结果。工程原则可单独点名，也可由总入口按任务选用。

### 入口与任务规划

| 技能 | 用途 |
| --- | --- |
| [poteto-help](../pstack/poteto-help.md) | **选择技能**　按问题推荐具体技能、工作流程或工程原则。 |
| [poteto-mode](../pstack/poteto-mode.md) | **任务调度**　根据工程目标选择工作流程，按步骤调用其他技能并核对成果。 |
| [setup-pstack](../pstack/setup-pstack.md) | **模型与预算设置**　为执行、评审等角色规划模型和推理预算，可保存为后续会话规则。 |
| [sharpen](../pstack/sharpen.md) | **细化任务**　把宽泛的请求改写成更容易检验、范围清楚的任务。 |
| [reframe](../pstack/reframe.md) | **找准专业术语**　把口语描述映射到领域术语，借助相邻领域的概念重新表达问题。 |
| [in-your-own-words](../pstack/in-your-own-words.md) | **复述目标**　在动手前核对双方对问题和交付物的理解。 |
| [figure-it-out](../pstack/figure-it-out.md) | **定制复杂工作流程**　为没有现成流程的大任务设计分阶段、可追踪的执行方案。 |

### 理解代码与学习

| 技能 | 用途 |
| --- | --- |
| [how](../pstack/how.md) | **追踪实现**　沿调用链解释功能怎样运转、数据在哪里变化。 |
| [why](../pstack/why.md) | **追溯设计理由**　从实现、提交历史和已有记录区分设计动机与推测。 |
| [teach](../pstack/teach.md) | **讲透一个实现**　结合 how 与 why，循序解释一段现有工程的运行机制和设计原因。 |
| [bro](../pstack/bro.md) | **通俗翻译**　把上一条技术回复改写成听得懂的日常语言。 |
| [recall](../pstack/recall.md) | **找回工作上下文**　从获准查阅的聊天、分支或项目记录重建最近的工作进展。 |
| [ketchup](../pstack/ketchup.md) | **当前会话进展**　概括上次发言后发生的变化，并把等待决定的问题单列出来。 |
| [ketchup-video](../pstack/ketchup-video.md) | **视频进度简报**　用获准的截图、记录和字幕把会话进展做成短视频。 |

### 设计、实现与复核

| 技能 | 用途 |
| --- | --- |
| [architect](../pstack/architect.md) | **架构草图**　实现前划分模块职责、核心类型和调用接口。 |
| [interrogate](../pstack/interrogate.md) | **交叉评审**　从不同角度质疑设计假设，按证据筛选值得修正的问题。 |
| [arena](../pstack/arena.md) | **比较候选方案**　让不同候选方案解决同一问题，按共同标准选出基础方案。 |
| [swarm](../pstack/swarm.md) | **拆分并行调查**　将可独立验证的子问题分派给不同执行者，由主会话汇总。 |
| [blast-radius](../pstack/blast-radius.md) | **评估变更影响**　从修改点向调用方、持久化数据和外部接口追踪潜在影响。 |
| [benchmark-checklist](../pstack/benchmark-checklist.md) | **性能测量复核**　核实性能数据是否测到了目标操作，检查资源上限、错误率和重复性。 |
| [tdd](../pstack/tdd.md) | **测试驱动开发**　用一个先失败的行为测试约束修复，再做最小实现与重构。 |
| [typescript-best-practices](../pstack/typescript-best-practices.md) | **TypeScript 审查**　按 TypeScript 类型建模、边界解析和代码组织惯例复核实现。 |
| [no-comments](../pstack/no-comments.md) | **审查代码注释**　检查注释是否重复实现或描述了无法验证的约束。 |
| [no-prose](../pstack/no-prose.md) | **精简代理规则**　找出可以交给类型、测试或配置强制执行的重复说明。 |
| [correct](../pstack/correct.md) | **防止重复犯错**　从反复出现的问题选择结构性改进，优先在代码和检查机制中预防。 |

### 验证与工具

| 技能 | 用途 |
| --- | --- |
| [create-verification-skill](../pstack/create-verification-skill.md) | **创建应用验证技能**　把用户操作路径、检查点和证据要求整理为项目专用验证技能。 |
| [maintain-verification-skill](../pstack/maintain-verification-skill.md) | **维护应用验证技能**　用当前实现和实际操作校对已有验证步骤与功能地图。 |
| [create-formal-verification-skill](../pstack/create-formal-verification-skill.md) | **创建形式化验证技能**　为高代价、难穷举的状态或算法提炼不变量，设计专用验证流程。 |
| [maintain-formal-verification-skill](../pstack/maintain-formal-verification-skill.md) | **维护形式化验证技能**　定位代码变动带来的模型、证明或检查脚本偏差。 |
| [statechart](../pstack/statechart.md) | **验证结果可视化**　把 TLA+ 反例轨迹或 Lean 证明依赖整理成 Mermaid 图。 |
| [show-me-your-work](../pstack/show-me-your-work.md) | **记录决策依据**　为长任务留下按时间排序的决定、理由、证据和结果。 |
| [make-bot-ui](../pstack/make-bot-ui.md) | **设计机器人操作页**　设计通过服务端 Webhook 触发机器人的按钮、回执和异常反馈。 |

### 写作与经验沉淀

| 技能 | 用途 |
| --- | --- |
| [technical-writing](../pstack/technical-writing.md) | **技术写作**　按读者目标组织教程、操作指南、参考资料或原理说明。 |
| [unslop](../pstack/unslop.md) | **精简文字**　去除套话、重复结论和夸张修饰，保留原意。 |
| [automate-me](../pstack/automate-me.md) | **提炼个人工作方式**　从重复反馈和已授权的样例提炼个人工作习惯，起草模式技能。 |
| [reflect](../pstack/reflect.md) | **复盘并改进技能**　将当前会话中可复用的纠正意见映射到现有技能。 |

### 工程原则

| 技能 | 用途 |
| --- | --- |
| [principle-attack-the-premise](../pstack/principle-attack-the-premise.md) | **检验共同假设**　多种修法都失败时，先验证它们依赖的同一个前提。 |
| [principle-boundary-discipline](../pstack/principle-boundary-discipline.md) | **明确校验边界**　把不可信输入的解析和错误处理放在系统边界。 |
| [principle-build-the-lever](../pstack/principle-build-the-lever.md) | **先做可复用工具**　把重复修改或验证变成可重复执行的脚本、生成器或检查器。 |
| [principle-encode-lessons-in-structure](../pstack/principle-encode-lessons-in-structure.md) | **把教训固化为约束**　将反复出现的提醒变成可检查的结构或规则。 |
| [principle-exhaust-the-design-space](../pstack/principle-exhaust-the-design-space.md) | **比较设计空间**　用多个小原型探索没有先例的交互或架构选择。 |
| [principle-experience-first](../pstack/principle-experience-first.md) | **从使用体验取舍**　根据用户实际完成任务的难易程度决定功能优先级。 |
| [principle-explain-the-number](../pstack/principle-explain-the-number.md) | **解释指标来源**　追踪指标定义与变化机制，避免把相关性写成因果。 |
| [principle-fix-root-causes](../pstack/principle-fix-root-causes.md) | **定位根因**　从表面故障追溯到第一个不符合预期的环节。 |
| [principle-foundational-thinking](../pstack/principle-foundational-thinking.md) | **先定基础结构**　先确定数据、所有权和并发约束，再设计处理逻辑。 |
| [principle-guard-the-context-window](../pstack/principle-guard-the-context-window.md) | **控制上下文用量**　在大量材料中保留影响决策的证据和可回查位置。 |
| [principle-laziness-protocol](../pstack/principle-laziness-protocol.md) | **缩小改动范围**　识别无必要的抽象、参数透传和重复实现。 |
| [principle-make-operations-idempotent](../pstack/principle-make-operations-idempotent.md) | **让操作可安全重试**　设计在失败重试、重复请求和部分完成后仍能收敛的操作。 |
| [principle-migrate-callers-then-delete-legacy-apis](../pstack/principle-migrate-callers-then-delete-legacy-apis.md) | **迁移旧接口**　先追踪调用方并完成迁移，再判断能否删除旧接口。 |
| [principle-minimize-reader-load](../pstack/principle-minimize-reader-load.md) | **降低阅读成本**　减少读懂一段代码所需的跳转与隐含状态。 |
| [principle-model-the-domain](../pstack/principle-model-the-domain.md) | **领域建模**　把业务规则、合法状态和允许的操作显式建模。 |
| [principle-never-block-on-the-human](../pstack/principle-never-block-on-the-human.md) | **减少无谓确认**　对已授权、低风险且可逆的小事自行判断，保留关键决策点。 |
| [principle-outcome-oriented-execution](../pstack/principle-outcome-oriented-execution.md) | **按最终目标推进**　用最终可用的能力衡量迁移或重写进度。 |
| [principle-prove-it-works](../pstack/principle-prove-it-works.md) | **用真实产物验证**　通过实际交付物和可观察行为核对完成情况。 |
| [principle-redesign-from-first-principles](../pstack/principle-redesign-from-first-principles.md) | **从约束重新设计**　新需求改变核心假设时，从当前目标重新评估已有结构。 |
| [principle-separate-before-serializing-shared-state](../pstack/principle-separate-before-serializing-shared-state.md) | **隔离并发写入**　优先消除共享写入，再保护仍然必须共享的状态。 |
| [principle-sequence-verifiable-units](../pstack/principle-sequence-verifiable-units.md) | **拆成可验证步骤**　把大任务切成每一步都可单独核实的小交付。 |
| [principle-subtract-before-you-add](../pstack/principle-subtract-before-you-add.md) | **先清理再扩展**　识别已失效或重复的逻辑，再确定新增需求的最小实现。 |
| [principle-test-behavior-not-implementation](../pstack/principle-test-behavior-not-implementation.md) | **测试外部行为**　用可观察结果表达预期，让测试能发现真实回归。 |
| [principle-type-system-discipline](../pstack/principle-type-system-discipline.md) | **用类型表达约束**　让类型区分含义不同的值，并排除非法组合。 |

### Benny 自动化

以下 3 项是[独立自动化材料](https://github.com/cursor/plugins/blob/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/automations/benny/README.md)，不在主插件的斜杠菜单中。只读试演可使用脱敏样例。启用前核对目标与权限。

| 技能 | 用途 |
| --- | --- |
| [setup-benny](../pstack/setup-benny.md) | **准备反馈自动化**　规划 Slack、工单系统、目标仓库和测试控制器的接入。 |
| [triage-issue-reports](../pstack/triage-issue-reports.md) | **反馈分类与去重**　从已授权的反馈线程提取证据，判断归属、重复工单与待补信息。 |
| [reproduce-and-fix-issues](../pstack/reproduce-and-fix-issues.md) | **复现反馈并准备修复**　在受控环境复现已分流的问题，核验已有修复并整理前后证据。 |
