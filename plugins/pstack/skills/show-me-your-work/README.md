# 记录决策依据 · show-me-your-work

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/show-me-your-work/SKILL.md)

## 介绍

为长任务留下按时间排序的决定、理由、证据和结果。

## 如何使用

指定记录范围与获准的本地日志位置。只想预览时要求在对话中生成表格。

Cursor 使用 `/show-me-your-work`，Claude Code 使用 `/pstack:show-me-your-work`。

## 使用案例

```text
/show-me-your-work 把今天的地址规划讨论整理为 TSV 草稿。给每个网段取舍附依据，不写磁盘。
```

**预期结果**　交付时间、阶段、决定、理由、证据与结果六列，敏感值已去除。
