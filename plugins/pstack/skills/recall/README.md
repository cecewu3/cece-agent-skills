# 找回工作上下文 · recall

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/recall/SKILL.md)

## 介绍

从获准查阅的聊天、分支或项目记录重建最近的工作进展。

## 如何使用

指定项目、时间窗和允许读取的来源。缺少历史访问能力时直接提供摘录。

Cursor 使用 `/recall`，Claude Code 使用 `/pstack:recall`。

## 使用案例

```text
/recall 只用我贴的两段会议记录，恢复上周 WLAN 调研的决定、分歧和下一步。
```

**预期结果**　按主题列出已定事项、未解决项和各自证据，不扩展到其他会话。
