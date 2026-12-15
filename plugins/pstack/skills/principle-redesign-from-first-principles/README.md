# 从约束重新设计 · principle-redesign-from-first-principles

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/principle-redesign-from-first-principles/SKILL.md)

## 介绍

新需求改变核心假设时，从当前目标重新评估已有结构。

## 如何使用

明确新约束、可替换部分与必须兼容的行为。

Cursor 使用 `/principle-redesign-from-first-principles`，Claude Code 使用 `/pstack:principle-redesign-from-first-principles`。

## 使用案例

```text
/principle-redesign-from-first-principles 原系统只有一个仓库，现在支持多仓调拨。比较在原表加列和重新建模。
```

**预期结果**　给出关键约束、候选结构、迁移风险和保留旧设计的理由。
