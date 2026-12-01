---
name: tavily-research
description: "用 Tavily 调查需要多份来源才能回答的问题，比较方案、核对相互矛盾的说法，整理可追溯到原文的研究报告。Use for in-depth, multi-source research across topics, evidence-backed comparisons and cited reports. A single fact lookup usually needs only search."
license: MIT
---

# 用 Tavily 做多来源研究

改编自 Tavily 官方的 `tavily-research`，采用 MIT 许可。[使用指南与案例](README.md) · [来源与改编说明](UPSTREAM.md)

先确定读者最后需要作出什么判断，再圈定地区、时间、对象和比较口径。只在歧义会改变答案时补问。用户已经给过资料或前次报告时，先找出仍需核实或更新的结论。

## 取得来源

- **当前客户端有 Tavily 搜索或提取工具**时，按客户端显示的参数使用，工具名称有时带前缀。先用 Search 找来源，再用 Extract 读取准备引用的网页。
- **有终端和已安装的 Tavily CLI** 时，`tvly search` 和 `tvly extract` 可在服务的免密限额内使用。两者足以完成下面的研究流程，单独安装本技能也可使用。[独立检索命令和取证步骤](references/researcher.md)
- **托管 Research API 或 `tvly research`** 是另一种需要认证的服务。用户指定使用这项服务且已有访问权限时，可提交研究问题，取得完成的报告后仍要核对关键引用。
- **当前只有其他网页检索工具**时，可用已有工具按相同子题检索、打开原文，并注明实际使用的渠道。用户明确指定 Tavily 时，说明哪个步骤受阻。完全离线时，用用户提供的资料或已读原文整理证据，标明待联网核查的问题。

## 拆题、调查、交付

1. **按判断所需的信息拆题。** 例如比较采购方案，可分别查技术约束、总成本和实施条件。研究公共政策，则可分为适用对象、生效日期和例外。给每个子题写一句能核查的问句，沿用同一地区、日期和术语。
2. **查原文，也找反证。** 先搜最有条件回答该子题的机构、论文、官方文件、数据集或当事方。对将影响结论的说法，再换关键词查修订、例外、负面结果及其适用条件。记录来源是否独立、具体支持哪一句话、还有什么没有证据。[取证记录方式](references/researcher.md)
3. **选择适合当前 Agent 的做法。** 单人逐题查证，在对话或本次授权的工作目录记笔记。多人或多 Agent 可把不同子题分开，给每位相同的范围、截至日期和交付字段。汇总时核对重复来源，对关键分歧查原文。实际查到什么就交回什么，缺项直接注明。
4. **写出能复核的答案。** 先回答用户的问题，在数字、日期、引语和有争议的判断旁标明能直接支持它的来源。标明事实、推算和仍未查明的部分。默认在对话中交付，用户要文件时保存到约定位置。没有文件能力时交付可直接复制的 Markdown。[成文与验收示例](references/report-writer.md)

**English workflow.** Define the decision, scope and date. Search each subquestion, retrieve the original pages, and look for evidence against your leading explanation. Tie each material claim to a specific page. State which differences can be reconciled and which remain unresolved. Deliver the answer in the reader’s requested language.
