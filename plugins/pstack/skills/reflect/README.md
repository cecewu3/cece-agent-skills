# 复盘并改进技能 · reflect

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/reflect/SKILL.md)

## 介绍

将当前会话中可复用的纠正意见映射到现有技能。

## 如何使用

限定本次对话与可修改技能，先看采纳、拒绝与待办项，再决定是否应用。

Cursor 使用 `/reflect`，Claude Code 使用 `/pstack:reflect`。

## 使用案例

```text
/reflect 复盘这次报告返工，把“官方 LLD 保留原件”映射到应修改的技能段落。只预览差异。
```

**预期结果**　给出问题、目标文件和具体修订建议，列出不宜沉淀的临时要求。
