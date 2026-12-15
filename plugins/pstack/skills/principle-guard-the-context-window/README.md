# 控制上下文用量 · principle-guard-the-context-window

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/principle-guard-the-context-window/SKILL.md)

## 介绍

在大量材料中保留影响决策的证据和可回查位置。

## 如何使用

说明问题、证据范围和摘要预算，限定可读取的日志。

Cursor 使用 `/principle-guard-the-context-window`，Claude Code 使用 `/pstack:principle-guard-the-context-window`。

## 使用案例

```text
/principle-guard-the-context-window 把这份长日志缩成五条关键事件，保留原始行号和仍缺的证据。
```

**预期结果**　生成短摘要与可回查指针，不重复整份日志。
