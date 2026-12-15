# 定制复杂工作流程 · figure-it-out

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/figure-it-out/SKILL.md)

## 介绍

为没有现成流程的大任务设计分阶段、可追踪的执行方案。

## 如何使用

给出起点、终点、可中断条件和验收材料，指定本轮只做规划或执行哪一步。

Cursor 使用 `/figure-it-out`，Claude Code 使用 `/pstack:figure-it-out`。

## 使用案例

```text
/figure-it-out 要逐步把 12 个分支的设备台账迁入统一系统。先做计划，不能改源数据。
```

**预期结果**　列出试点、字段映射、分批核对、失败回退和每阶段的验收证据。
