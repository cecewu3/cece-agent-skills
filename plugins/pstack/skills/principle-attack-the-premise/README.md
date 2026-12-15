# 检验共同假设 · principle-attack-the-premise

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/principle-attack-the-premise/SKILL.md)

## 介绍

多种修法都失败时，先验证它们依赖的同一个前提。

## 如何使用

列出已试方案、共同失败现象和判断依据。

Cursor 使用 `/principle-attack-the-premise`，Claude Code 使用 `/pstack:principle-attack-the-premise`。

## 使用案例

```text
/principle-attack-the-premise 两次加大超时仍丢记录。找出共同假设，用最小实验区分超时和分页遗漏。
```

**预期结果**　指出能推翻假设的观察结果和不同结果对应的下一步。
