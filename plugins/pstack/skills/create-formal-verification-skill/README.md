# 创建形式化验证技能 · create-formal-verification-skill

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/create-formal-verification-skill/SKILL.md)

## 介绍

为高代价、难穷举的状态或算法提炼不变量，设计专用验证流程。

## 如何使用

指定核心逻辑、绝不能发生的结果、工具与建模边界，先审阅模型。

Cursor 使用 `/create-formal-verification-skill`，Claude Code 使用 `/pstack:create-formal-verification-skill`。

## 使用案例

```text
/create-formal-verification-skill 给库存预留流程设计形式化验证草案，重点检查重试和撤销后不能出现负库存。
```

**预期结果**　列出状态、动作、不变量、模型与代码的对应关系及运行条件。
