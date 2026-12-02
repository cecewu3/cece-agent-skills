---
name: to-questionnaire
description: "When asked to prepare questions for one client, colleague, or domain expert, turn the decisions that depend on their knowledge into a fillable Markdown questionnaire for a meeting or an asynchronous reply. 应用户要求，为掌握关键信息的客户、同事或专家起草可填写的需求确认问卷。"
license: MIT
---

# 给第三方的确认问卷 / Third-party questionnaire

改编自 Matt Pocock 的 `to-questionnaire`。成品是交给一位具体收件人填写的 Markdown 问卷，可以异步回复，也可以开会时一起填写。[使用指南与案例](README.md) · [来源与改编说明](UPSTREAM.md)

## 先向发起人确认两件事

先从现有对话、用户指定的资料提取已知信息。按以下顺序补齐缺项，每一步用一次简短交流。如果两项都清楚，直接起草。普通聊天、现场口述或纸笔都能完成这两步。

1. **谁来回答？** 问“这份问卷交给谁？对方负责什么，熟悉哪些事，和你是什么工作关系？”知道岗位和信息来源通常就够了。按对方的工作用语与所知背景选择称呼、措辞和例子。
2. **拿到答复后要做什么决定？** 问“收到答复后，你要据此决定什么？还有哪些事实或选择只有对方能确认？”整理成几项具体决定。把尚缺的业务信息留给收件人回答。如果涉及另一人的独立决定，将它标给正确的岗位，必要时为那个人另拟一份。

## 写成可填写的问卷

使用 [Markdown 问卷模板](assets/questionnaire.md)，按收件人语言写作。先说明用途、发起人、收件人和答复的实际去向，再用一小段已知背景，让没参加前序讨论的人也能作答。

- 将最影响决定的问题放在最前。每题只问一件事，给一个独立答题位。题目较多时按主题分组。只有问题容易被误读时，才补一句它会影响哪项决定。
- 让对方能用自己掌握的事实作答。例如，向活动运营负责人询问“满场活动时，展厅最多有多少人同时在场？”工程师可用这个数字和另行收集的终端、业务资料估算无线容量。
- 填入约定的截止时间和时区。没有约定就写“回复时间待约”。填写用时可以按题量给出粗估并标为预计。允许只答一部分、写“不清楚”、给出估计范围或指向能确认的人。保留一个“我们还应知道什么？”的收尾题。
- 交付前逐项对照发起人的决定，检查每项都能从一个或多个答案获得依据。确保每道题下面都留有答题位，对方尚未给出的答案保持空白。

## 交付

在聊天中直接给出可复制的完整 Markdown。用户指定输出路径，或已授权某个输出目录时，可写入文件。只给目录可使用 `to-questionnaire-<主题>.md`，向用户返回实际路径。主题名取自当前任务。遇到同名文件时，使用新文件名，除非用户明确要求编辑原件。由用户决定交给收件人的方式与时间，生成问卷无需发送消息、访问通讯录或创建共享文档。

## English quick start

First establish who will answer, their role, and what they know. Then establish which decisions or facts the requester needs back. Use information already provided and ask only for missing context. Draft a questionnaire for one recipient, with the most important questions first, one idea and one answer space per question. Include context, purpose, how answers will be used, reply timing, and a final open question. Give the requester a copy in chat or write to their designated location. Leave the recipient’s answers open. [Fillable structure](assets/questionnaire.md)
