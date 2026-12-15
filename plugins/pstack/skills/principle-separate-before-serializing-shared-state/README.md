# 隔离并发写入 · principle-separate-before-serializing-shared-state

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/principle-separate-before-serializing-shared-state/SKILL.md)

## 介绍

优先消除共享写入，再保护仍然必须共享的状态。

## 如何使用

列出并发执行者、共享资源和冲突时序。

Cursor 使用 `/principle-separate-before-serializing-shared-state`，Claude Code 使用 `/pstack:principle-separate-before-serializing-shared-state`。

## 使用案例

```text
/principle-separate-before-serializing-shared-state 两个报表任务都会覆盖同一临时文件，设计独立目录和最终合并规则。
```

**预期结果**　明确每个任务的写入范围、剩余共享点与并发验证方法。
