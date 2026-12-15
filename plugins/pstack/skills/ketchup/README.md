# 当前会话进展 · ketchup

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/ketchup/SKILL.md)

## 介绍

概括上次发言后发生的变化，并把等待决定的问题单列出来。

## 如何使用

在长任务中途使用，指定只关心的交付物或决策。

Cursor 使用 `/ketchup`，Claude Code 使用 `/pstack:ketchup`。

## 使用案例

```text
/ketchup 从我上一条消息开始，总结模板改了什么、哪些检查完成、还有什么等我决定。
```

**预期结果**　给出简短进度和逐项待决清单，没有待决项时明确写出。
