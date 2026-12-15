# 缩小改动范围 · principle-laziness-protocol

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/principle-laziness-protocol/SKILL.md)

## 介绍

识别无必要的抽象、参数透传和重复实现。

## 如何使用

提供当前差异与必须维持的行为。

Cursor 使用 `/principle-laziness-protocol`，Claude Code 使用 `/pstack:principle-laziness-protocol`。

## 使用案例

```text
/principle-laziness-protocol 只为新增一个导出列就改了八个文件，帮我找出可省略的改动。
```

**预期结果**　列出必要改动、可删除部分和行为不变的检查。
