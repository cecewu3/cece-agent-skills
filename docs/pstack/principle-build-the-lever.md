# 先做可复用工具 · principle-build-the-lever

[中文目录](../upstream/pstack.md) · [官方技能指令](https://github.com/cursor/plugins/blob/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/principle-build-the-lever/SKILL.md) · [安装和审查](../../INSTALL.md#pstack)

## 介绍

把重复修改或验证变成可重复执行的脚本、生成器或检查器。

## 如何使用

提供代表样本、预期差异与禁止修改的位置。

Cursor 使用 `/principle-build-the-lever`，Claude Code 使用 `/pstack:principle-build-the-lever`。

## 使用案例

```text
/principle-build-the-lever 要核对 30 份端口清单中的重复编号，先设计只读检查器和两个测试样本。
```

**预期结果**　给出工具输入输出、错误定位和复用方法。
