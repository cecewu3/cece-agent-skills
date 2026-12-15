# 创建应用验证技能 · create-verification-skill

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/create-verification-skill/SKILL.md)

## 介绍

把用户操作路径、检查点和证据要求整理为项目专用验证技能。

## 如何使用

指定应用、测试环境和最重要的用户路径，确认操作权限后再生成项目文件。

Cursor 使用 `/create-verification-skill`，Claude Code 使用 `/pstack:create-verification-skill`。

## 使用案例

```text
/create-verification-skill 为资产系统设计一个验证技能草案，覆盖登录测试账号、导入、导出和复核，不写入项目。
```

**预期结果**　列出功能地图、操作步骤、检查证据和无法自动验证的环节。
