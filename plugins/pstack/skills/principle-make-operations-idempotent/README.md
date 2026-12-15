# 让操作可安全重试 · principle-make-operations-idempotent

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/principle-make-operations-idempotent/SKILL.md)

## 介绍

设计在失败重试、重复请求和部分完成后仍能收敛的操作。

## 如何使用

给出生命周期、可重复输入和失败位置。

Cursor 使用 `/principle-make-operations-idempotent`，Claude Code 使用 `/pstack:principle-make-operations-idempotent`。

## 使用案例

```text
/principle-make-operations-idempotent 导入 500 行后中断，再导入同一文件怎样避免重复入库？
```

**预期结果**　给出唯一标识、重试规则和中断恢复用例。
