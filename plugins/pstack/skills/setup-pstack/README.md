# 模型与预算设置 · setup-pstack

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/setup-pstack/SKILL.md)

## 介绍

为执行、评审等角色规划模型和推理预算，可保存为后续会话规则。

## 如何使用

给出客户端、可用模型和预算。先看预览，确认作用范围后再决定是否写入。

Cursor 使用 `/setup-pstack`，Claude Code 使用 `/pstack:setup-pstack`。

## 使用案例

```text
/setup-pstack 只预览主会话模型继承方案，标出哪些角色需要特殊能力，不要写全局配置。
```

**预期结果**　列出角色与可用模型的对应关系、预算和拟写路径。预览时不改文件。
