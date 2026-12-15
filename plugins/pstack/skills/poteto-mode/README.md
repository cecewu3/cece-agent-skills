# 任务调度 · poteto-mode

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/poteto-mode/SKILL.md)

## 介绍

根据工程目标选择工作流程，按步骤调用其他技能并核对成果。

## 如何使用

提供任务、验收条件和授权边界。只想了解方案时可要求仅列计划。

Cursor 使用 `/poteto-mode`，Claude Code 使用 `/pstack:poteto-mode`。

## 使用案例

```text
/poteto-mode 导出报表有时丢掉最后一行。选择工作流程，先拟复现与验证方案，只在当前对话输出。
```

**预期结果**　选中 Bug fix，列出复现输入、定位路径、通过条件与仍缺的样本。
