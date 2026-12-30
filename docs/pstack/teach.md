# 讲透一个实现 · teach

[中文目录](../upstream/pstack.md) · [官方技能指令](https://github.com/cursor/plugins/blob/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/teach/SKILL.md) · [安装和审查](../../INSTALL.md#pstack)

## 介绍

结合 how 与 why，循序解释一段现有工程的运行机制和设计原因。

## 如何使用

明确要理解的模块、知识起点和准备做的改动。与 Matt Pocock 的独立 teach 分开使用。

Cursor 使用 `/teach`，Claude Code 使用 `/pstack:teach`。

## 使用案例

```text
/teach 我会用 Excel 但刚接触 Python。用一条设备记录讲解这段汇总代码和设计取舍。
```

**预期结果**　跟踪一条输入到输出的变化，用通俗解释串联实现和理由。
