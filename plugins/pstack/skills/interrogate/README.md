# 交叉评审 · interrogate

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/interrogate/SKILL.md)

## 介绍

从不同角度质疑设计假设，按证据筛选值得修正的问题。

## 如何使用

指定评审对象、不可变条件和可用资源。多人或多模型评审需符合客户端授权。

Cursor 使用 `/interrogate`，Claude Code 使用 `/pstack:interrogate`。

## 使用案例

```text
/interrogate 只读评审这份导入方案，分别检查空值、重复行与旧版本兼容性。
```

**预期结果**　列出有证据的问题、反例和验证办法，标明实际采用的评审方式。
