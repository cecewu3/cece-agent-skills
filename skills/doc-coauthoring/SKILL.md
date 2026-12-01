---
name: doc-coauthoring
description: "与用户合写供他人使用的方案、学习指南和交接文档，梳理来源、起草正文并检查读者能否据此行动。Co-write a proposal, study guide, or handover for a specific audience. Use for new drafts and substantive revisions."
---

# 协作文档 / Collaborative writing

由 Cece Agent Skills 独立编写，协作方法参考 Anthropic 的 `anthropics/skills`。[使用指南与案例](README.md) · [来源与改编说明](UPSTREAM.md)

## 中文

当用户要把资料变成一份别人能用的文档时，按下面三步协作。沿用用户指定的语言、模板和详略。只提问会改变正文或决策的缺项；信息充足时直接给草稿。

1. **确定读者要做的事。** 从已有材料提取读者、用途和可核实的事实。例如，网规评审要让项目经理判断能否批准勘测；学习指南要让新手独立完成一道题。记录文档靠什么支撑，例如带日期的测量表、图纸版本、教材章节。来源相互冲突时注明分歧。缺失的数值、日期和决定保留为待确认项。
2. **交付可以修改的正文。** 先写影响读者行动的部分。方案可先给待决事项、证据与下一步，学习指南可先给目标、一个演算示例和一道自测题。仅在相关处区分观测、推断和假设。修订现有草稿时沿用作者的术语，保留用户改动和已经达成的决定。在对话中可直接给 Markdown；用户指定可编辑文件时读其最新版本并修改约定部分。
3. **用读者的问题验收。** 挑一到三个具体问题，例如“哪一项今天能批准？”或“读者能否用另一组数字做出同一道题？”。有合适的独立读者且材料可以向其提供时，只给草稿和问题，核对回答能否指向正文中的证据。独自或离线工作时，在当前对话中逐题从草稿找依据，把结果标记为作者自查。改掉会影响理解的歧义，再交付正文，简述待确认项和实际完成的复核。

## English

Match the user's language, preferred format, and intended reader. For a short document, run these steps in one response.

1. **Define the reader's task.** Identify the decision or exercise the document should support. Tie factual claims to the supplied source, such as a dated survey, a drawing revision, or a lesson section. Keep disputed or missing facts visible. Ask for a missing detail when it would change the advice.
2. **Write the usable draft.** Lead a project proposal with the decision it needs, the evidence available, and the next action. For a study guide, give a worked example and a problem the learner can try. Label assumptions where they affect the result. On revision, preserve the author's terminology, decisions, and edits. Markdown in chat is sufficient. For an authorized file edit, read the current file and revise the requested sections.
3. **Check whether the reader can act.** Choose one to three questions that the draft ought to answer. An independent reader can use the draft alone if sharing falls within the user's scope. When working solo or offline, locate the answer in the text yourself and label the result as an author self-check. Correct any ambiguity that changes what the reader would do. Deliver the text with outstanding questions and the type of review actually performed.

[离线演练 / Offline reader check](references/reader-check.md)
