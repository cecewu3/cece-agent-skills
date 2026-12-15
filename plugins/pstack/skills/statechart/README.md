# 验证结果可视化 · statechart

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/statechart/SKILL.md)

## 介绍

把 TLA+ 反例轨迹或 Lean 证明依赖整理成 Mermaid 图。

## 如何使用

提供已脱敏的工具输出和要检查的性质。此版本使用已有报告或经授权的本地工具。

Cursor 使用 `/statechart`，Claude Code 使用 `/pstack:statechart`。

## 使用案例

```text
/statechart 根据附上的 TLC 反例画出订单从待付到重复扣款的路径，标出首次违反不变量的步骤。
```

**预期结果**　返回图源码、转移依据与模型局限，未实际运行的检查不会标成通过。
