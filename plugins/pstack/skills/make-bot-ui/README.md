# 设计机器人操作页 · make-bot-ui

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/make-bot-ui/SKILL.md)

## 介绍

设计通过服务端 Webhook 触发机器人的按钮、回执和异常反馈。

## 如何使用

说明动作、访问人群和认证边界，先做本机模拟。连接真实服务或开放网络需要单独授权。

Cursor 使用 `/make-bot-ui`，Claude Code 使用 `/pstack:make-bot-ui`。

## 使用案例

```text
/make-bot-ui 设计一页日报生成按钮，只用模拟回执，说明重复点击和超时怎么展示。
```

**预期结果**　给出界面状态、服务端请求字段和错误处理，浏览器无密钥，未发真实请求。
