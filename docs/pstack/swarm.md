# 拆分并行调查 · swarm

[中文目录](../upstream/pstack.md) · [官方技能指令](https://github.com/cursor/plugins/blob/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/swarm/SKILL.md) · [安装和审查](../../INSTALL.md#pstack)

## 介绍

将可独立验证的子问题分派给不同执行者，由主会话汇总。

## 如何使用

说明范围、分工、共享文件限制及预算。无法并行时按同一清单串行核对。

Cursor 使用 `/swarm`，Claude Code 使用 `/pstack:swarm`。

## 使用案例

```text
/swarm 分别检查导入、汇总和导出模块的单位处理，只读分析，合成一张差异表。
```

**预期结果**　按模块给出证据、冲突和缺口，明确哪些部分尚未检查。
