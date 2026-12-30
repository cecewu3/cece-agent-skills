# 当前会话进展 · ketchup

[中文目录](../upstream/pstack.md) · [官方技能指令](https://github.com/cursor/plugins/blob/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/ketchup/SKILL.md) · [安装和审查](../../INSTALL.md#pstack)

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
