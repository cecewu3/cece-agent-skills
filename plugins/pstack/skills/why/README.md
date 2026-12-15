# 追溯设计理由 · why

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/why/SKILL.md)

## 介绍

从实现、提交历史和已有记录区分设计动机与推测。

## 如何使用

指定一项决定和可查的证据范围，要求指出反例以及缺失的背景。

Cursor 使用 `/why`，Claude Code 使用 `/pstack:why`。

## 使用案例

```text
/why 只查本仓库，解释为什么报价按行四舍五入。区分业务要求与历史惯例。
```

**预期结果**　给出决定、证据位置、取舍和仍无法确认的原因。
