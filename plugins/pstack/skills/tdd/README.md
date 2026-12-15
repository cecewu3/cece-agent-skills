# 测试驱动开发 · tdd

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/tdd/SKILL.md)

## 介绍

用一个先失败的行为测试约束修复，再做最小实现与重构。

## 如何使用

说明预期行为、复现输入与允许修改的范围，要求保留前后测试结果。

Cursor 使用 `/tdd`，Claude Code 使用 `/pstack:tdd`。

## 使用案例

```text
/tdd 空清单导出应该保留表头。先在测试分支补回归用例，再修复导出逻辑。
```

**预期结果**　展示可复现的失败、最小改动及通过结果，未运行时给出原因。
