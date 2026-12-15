# 审查代码注释 · no-comments

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/no-comments/SKILL.md)

## 介绍

检查注释是否重复实现或描述了无法验证的约束。

## 如何使用

提供文件或差异，先看建议再决定是否改写。缺少专用审查代理时说明限制。

Cursor 使用 `/no-comments`，Claude Code 使用 `/pstack:no-comments`。

## 使用案例

```text
/no-comments 找出这个计费模块里的过时注释，保留解释税率来源的部分。先不改代码。
```

**预期结果**　按位置列出保留、改写和删除理由，指出可用测试表达的约束。
