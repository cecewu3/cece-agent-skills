---
name: teach
description: "围绕一个实际目标做跨会话、分阶段的教学。根据目标访谈和可信资料设计短课，安排回忆与迁移练习，并根据学习证据续课。Use when a learner wants an ongoing course with grounded lessons, retrieval practice and a resumable learning record."
license: MIT
---

# 分阶段学习一个主题（Teach）

改编自 Matt Pocock 的 `teach`。[使用指南与案例](README.md) · [来源与改编说明](UPSTREAM.md)

当用户明确想分几次学会一项技能或概念时使用。若只问一个知识点，直接回答。按学习者的语言、已有积累和时间安排授课。

## 开课与续课

1. **确认学习目标。** 从已给信息开始，只问会影响课程的问题。例如「你下次在哪个工作场景需要用它？」「怎样判断你能独立完成？」「会什么、每次能投入多久？」把答案整理为一个可观察的目标和成功标准。目标变化时，先与学习者确认，再调整后续课程。
2. **一个主题一个学习目录。** 使用用户指定或本次任务已获准写入的位置，按需建立目标 `MISSION.md`、来源 `RESOURCES.md`、短课 `lessons/` 和证据 `learning-records/`。在已有目录里先读目标、最近的记录及用户修改。沿用原有编号，新课和记录使用下一个可用编号，保留已有笔记。技能包目录仅存说明和模板。没有可写目录或只要预览时，用对话交付同样内容。可直接套用[学习工作区模板](templates/learning-workspace.md)。
3. **据真实依据定起点。** 区分「用户说自己会」「做题时有提示」「已独立完成」。已有记录可用时从上次未解的问题续接。没有记录时，用一个贴近目标的小任务了解基础。选择略高于当前水平、一次可以练完的下一步。

## 教一节可以验证的短课

- **为关键解释找依据。** 优先用户提供的原始讲义、标准原文、原始数据或可核实的一手资料。记下作者或机构、章节或页码、版本及它支持的说法。引用外部资料时使用当前获准的读取渠道。只有摘录就注明摘录范围。来源冲突或材料不足时标出待确认部分，用能核实的内容继续授课。实践者意见可以作经验参考，并说明适用情境。
- **每课解决一个动作。** 先给任务，再用必需的概念和一个例子示范。默认在聊天或 `lessons/0001-主题.md` 中提供 Markdown。用户需要打印或浏览器阅读时，可交付内含版式的单文件 HTML，无需脚本或外部资源。保留对应来源位置，避免把整套资料一次性堆给学习者。
- **让学习者先尝试。** 设置一道合上材料就能作答的回忆题，再给一道条件变化的迁移题。互动中先收答案或操作结果，再指出哪一步有依据、哪里出错，并给一个可重试的提示。若用户索要完整讲义，参考答案可放在独立的答案区。之后的短课择机回问先前内容，检查隔一段时间后能否再次提取。
- **只记录有依据的进展。** 写下学习者的原回答、作品或简短观察，以及它如何影响下一课。课件已发出、题目尚未回答时，写「待作答」。用户能解释术语后可把定义加入 `GLOSSARY.md`。发现旧理解需要修订时，保留其依据并指向新的记录。

结束时给出这节课的练习、所用来源、已经观察到的学习证据，以及下一次从哪里接着练。只有聊天时，附一段可粘贴的续课摘要。需要跨会话时由学习者保存或带回。课程制作、续课和文本练习可完全离线进行。只进行已授权的文件操作，不自动执行练习中的命令、联系第三方、发布学习记录或创建提醒。

## English quick start

Agree on one concrete learning goal. Use the learner's materials or a verified primary source, teach a short lesson, and let the learner retrieve and apply it before giving feedback. Save evidence and the next exercise in the authorized topic folder, or provide a handoff block in chat. Start the next session from that evidence.
