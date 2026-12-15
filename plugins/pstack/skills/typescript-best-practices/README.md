# TypeScript 审查 · typescript-best-practices

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/typescript-best-practices/SKILL.md)

## 介绍

按 TypeScript 类型建模、边界解析和代码组织惯例复核实现。

## 如何使用

提供相关类型、函数和编译条件，说明是否只要建议。

Cursor 使用 `/typescript-best-practices`，Claude Code 使用 `/pstack:typescript-best-practices`。

## 使用案例

```text
/typescript-best-practices 审查导入器里的类型断言，展示如何在边界验证未知数据，保留现有返回格式。
```

**预期结果**　指出不安全断言的具体位置，给出替代类型和必要的编译验证。
