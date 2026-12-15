# 减少无谓确认 · principle-never-block-on-the-human

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/principle-never-block-on-the-human/SKILL.md)

## 介绍

对已授权、低风险且可逆的小事自行判断，保留关键决策点。

## 如何使用

给出任务授权、禁止项和必须确认的风险。

Cursor 使用 `/principle-never-block-on-the-human`，Claude Code 使用 `/pstack:principle-never-block-on-the-human`。

## 使用案例

```text
/principle-never-block-on-the-human 审阅这份文档整理计划，区分可以直接修的排版和需要我确认的客户承诺。
```

**预期结果**　把步骤分成可执行项和待确认项，说明影响与授权边界。
