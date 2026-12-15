# 维护应用验证技能 · maintain-verification-skill

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/maintain-verification-skill/SKILL.md)

## 介绍

用当前实现和实际操作校对已有验证步骤与功能地图。

## 如何使用

提供旧验证指南、变更范围和可用测试环境。无法运行的路径保留待测。

Cursor 使用 `/maintain-verification-skill`，Claude Code 使用 `/pstack:maintain-verification-skill`。

## 使用案例

```text
/maintain-verification-skill 导出按钮移到了更多菜单。核对现有验证指南，列出要改的步骤和复测点。
```

**预期结果**　按功能列出旧步骤、当前路径、复测证据和未覆盖项。
