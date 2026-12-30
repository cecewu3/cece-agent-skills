# 定位根因 · principle-fix-root-causes

[中文目录](../upstream/pstack.md) · [官方技能指令](https://github.com/cursor/plugins/blob/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/principle-fix-root-causes/SKILL.md) · [安装和审查](../../INSTALL.md#pstack)

## 介绍

从表面故障追溯到第一个不符合预期的环节。

## 如何使用

提供现象、复现条件和关键证据。

Cursor 使用 `/principle-fix-root-causes`，Claude Code 使用 `/pstack:principle-fix-root-causes`。

## 使用案例

```text
/principle-fix-root-causes 报表总价少了一行，从导出文件往前追溯到第一次丢数据的位置。
```

**预期结果**　给出证据链、根因候选和防止再次发生的验证点。
