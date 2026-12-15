# 复述目标 · in-your-own-words

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/in-your-own-words/SKILL.md)

## 介绍

在动手前核对双方对问题和交付物的理解。

## 如何使用

提供需求原文，让它只复述目标、限制和待确认的歧义。

Cursor 使用 `/in-your-own-words`，Claude Code 使用 `/pstack:in-your-own-words`。

## 使用案例

```text
/in-your-own-words 客户说访客能上网但不能访问办公资源。按你的理解复述目标，不做配置。
```

**预期结果**　说明允许和禁止的访问、待确认的例外与验收边界。
