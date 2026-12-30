# 降低阅读成本 · principle-minimize-reader-load

[中文目录](../upstream/pstack.md) · [官方技能指令](https://github.com/cursor/plugins/blob/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/principle-minimize-reader-load/SKILL.md) · [安装和审查](../../INSTALL.md#pstack)

## 介绍

减少读懂一段代码所需的跳转与隐含状态。

## 如何使用

指出读者要回答的问题和当前阅读路径。

Cursor 使用 `/principle-minimize-reader-load`，Claude Code 使用 `/pstack:principle-minimize-reader-load`。

## 使用案例

```text
/principle-minimize-reader-load 从计算入口追到最终单价用了五次跳转，找出可以合并的中间层。
```

**预期结果**　标注多余跳转、必须保留的职责和简化后的路径。
