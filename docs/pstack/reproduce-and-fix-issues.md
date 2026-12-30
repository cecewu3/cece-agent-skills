# 复现反馈并准备修复 · reproduce-and-fix-issues

[中文目录](../upstream/pstack.md) · [官方技能指令](https://github.com/cursor/plugins/blob/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/automations/benny/skills/reproduce-and-fix-issues/SKILL.md) · [安装和审查](../../INSTALL.md#pstack)

## 介绍

在受控环境复现已分流的问题，核验已有修复并整理前后证据。

## 如何使用

给出已确认的问题、允许的测试适配器和修改范围。对外提交草稿 PR 需另有授权。

Benny 的自动化材料不注册为普通斜杠命令。先阅读[配置说明](https://github.com/cursor/plugins/blob/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/automations/benny/README.md)，再用本地材料做离线试演。

## 使用案例

```text
只读参考 plugins/pstack/automations/benny/skills/reproduce-and-fix-issues/SKILL.md。根据这条合成反馈拟复现步骤和修复验收清单，暂不操作应用或提交 PR。
```

**预期结果**　交付复现前提、现有修复核对项与预期证据，保留尚未执行的状态。
