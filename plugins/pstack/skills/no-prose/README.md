# 精简代理规则 · no-prose

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/no-prose/SKILL.md)

## 介绍

找出可以交给类型、测试或配置强制执行的重复说明。

## 如何使用

提供项目规则和已存在的检查机制，要求先比较移除某条规则的后果。

Cursor 使用 `/no-prose`，Claude Code 使用 `/pstack:no-prose`。

## 使用案例

```text
/no-prose 检查贡献指南里反复提醒的格式要求，哪些能用现有 lint 校验？只给方案。
```

**预期结果**　逐条列出替代机制、需要保留的文字和验证方法。
