# 反馈分类与去重 · triage-issue-reports

[中文目录](../upstream/pstack.md) · [官方技能指令](https://github.com/cursor/plugins/blob/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/automations/benny/skills/triage-issue-reports/SKILL.md) · [安装和审查](../../INSTALL.md#pstack)

## 介绍

从已授权的反馈线程提取证据，判断归属、重复工单与待补信息。

## 如何使用

提供脱敏样例和路由规则，试演时禁止回复线程或创建工单。

Benny 的自动化材料不注册为普通斜杠命令。先阅读[配置说明](https://github.com/cursor/plugins/blob/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/automations/benny/README.md)，再用本地材料做离线试演。

## 使用案例

```text
只读参考 plugins/pstack/automations/benny/skills/triage-issue-reports/SKILL.md。对这两条导出失败反馈做离线分流，列出是否重复和还需什么证据。
```

**预期结果**　输出逐条判定、归属依据、工单候选和回复草稿。
