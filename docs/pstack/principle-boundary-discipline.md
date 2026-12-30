# 明确校验边界 · principle-boundary-discipline

[中文目录](../upstream/pstack.md) · [官方技能指令](https://github.com/cursor/plugins/blob/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/principle-boundary-discipline/SKILL.md) · [安装和审查](../../INSTALL.md#pstack)

## 介绍

把不可信输入的解析和错误处理放在系统边界。

## 如何使用

提供入口、调用链和内部数据约束。

Cursor 使用 `/principle-boundary-discipline`，Claude Code 使用 `/pstack:principle-boundary-discipline`。

## 使用案例

```text
/principle-boundary-discipline 分析 CSV 导入的三层空值判断，哪些应放到解析入口，哪些仍要保留？
```

**预期结果**　列出外部输入检查、内部保证与可移除的重复判断。
