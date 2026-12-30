# 缩小改动范围 · principle-laziness-protocol

[中文目录](../upstream/pstack.md) · [官方技能指令](https://github.com/cursor/plugins/blob/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/principle-laziness-protocol/SKILL.md) · [安装和审查](../../INSTALL.md#pstack)

## 介绍

识别无必要的抽象、参数透传和重复实现。

## 如何使用

提供当前差异与必须维持的行为。

Cursor 使用 `/principle-laziness-protocol`，Claude Code 使用 `/pstack:principle-laziness-protocol`。

## 使用案例

```text
/principle-laziness-protocol 只为新增一个导出列就改了八个文件，帮我找出可省略的改动。
```

**预期结果**　列出必要改动、可删除部分和行为不变的检查。
