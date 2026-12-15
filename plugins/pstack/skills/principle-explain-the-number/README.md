# 解释指标来源 · principle-explain-the-number

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/principle-explain-the-number/SKILL.md)

## 介绍

追踪指标定义与变化机制，避免把相关性写成因果。

## 如何使用

提供指标口径、对照样本与已知变动。

Cursor 使用 `/principle-explain-the-number`，Claude Code 使用 `/pstack:principle-explain-the-number`。

## 使用案例

```text
/principle-explain-the-number 首页文字量降低 89%，请核对统计口径并说明折叠内容对结果的影响。
```

**预期结果**　列明分子、分母、计算过程、影响因素及不能推断的结论。
