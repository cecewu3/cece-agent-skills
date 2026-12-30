# 领域建模 · principle-model-the-domain

[中文目录](../upstream/pstack.md) · [官方技能指令](https://github.com/cursor/plugins/blob/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/principle-model-the-domain/SKILL.md) · [安装和审查](../../INSTALL.md#pstack)

## 介绍

把业务规则、合法状态和允许的操作显式建模。

## 如何使用

描述业务事件、角色、例外和禁止组合。

Cursor 使用 `/principle-model-the-domain`，Claude Code 使用 `/pstack:principle-model-the-domain`。

## 使用案例

```text
/principle-model-the-domain 把设备的在库、预留、安装、退回状态整理成一个领域模型。
```

**预期结果**　列出实体、状态转换、触发条件和应拒绝的操作。
