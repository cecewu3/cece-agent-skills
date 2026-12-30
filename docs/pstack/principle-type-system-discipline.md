# 用类型表达约束 · principle-type-system-discipline

[中文目录](../upstream/pstack.md) · [官方技能指令](https://github.com/cursor/plugins/blob/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/principle-type-system-discipline/SKILL.md) · [安装和审查](../../INSTALL.md#pstack)

## 介绍

让类型区分含义不同的值，并排除非法组合。

## 如何使用

提供类型定义、误用样例和运行时输入来源。

Cursor 使用 `/principle-type-system-discipline`，Claude Code 使用 `/pstack:principle-type-system-discipline`。

## 使用案例

```text
/principle-type-system-discipline 设备 ID 和端口 ID 都是字符串，怎样在 TypeScript 中防止传反？
```

**预期结果**　展示区分两类标识的类型、边界解析及误用示例。
