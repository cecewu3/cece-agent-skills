# 性能测量复核 · benchmark-checklist

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/benchmark-checklist/SKILL.md)

## 介绍

核实性能数据是否测到了目标操作，检查资源上限、错误率和重复性。

## 如何使用

提供原始样本、环境、负载和对照组，要求说明结论是否可信。

Cursor 使用 `/benchmark-checklist`，Claude Code 使用 `/pstack:benchmark-checklist`。

## 使用案例

```text
/benchmark-checklist 导出耗时从 8 秒降到 3 秒。检查两次数据量、缓存和失败行数是否一致。
```

**预期结果**　列出不可比因素、缺失指标和复测方法，证据不足时暂缓下结论。
