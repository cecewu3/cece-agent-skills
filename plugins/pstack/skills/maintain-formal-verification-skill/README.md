# 维护形式化验证技能 · maintain-formal-verification-skill

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/maintain-formal-verification-skill/SKILL.md)

## 介绍

定位代码变动带来的模型、证明或检查脚本偏差。

## 如何使用

给出已有模型、变更提交和上次结果，先判断要补哪些性质。

Cursor 使用 `/maintain-formal-verification-skill`，Claude Code 使用 `/pstack:maintain-formal-verification-skill`。

## 使用案例

```text
/maintain-formal-verification-skill 订单增加部分撤销。对照旧模型列出新状态、受影响的不变量和必须重跑的检查。
```

**预期结果**　形成变更对照表，区分哪些性质仍成立、哪些需要重新证明。
