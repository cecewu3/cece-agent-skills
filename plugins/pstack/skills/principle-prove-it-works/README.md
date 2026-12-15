# 用真实产物验证 · principle-prove-it-works

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/principle-prove-it-works/SKILL.md)

## 介绍

通过实际交付物和可观察行为核对完成情况。

## 如何使用

给出完成标准、产物位置和可运行的检查。

Cursor 使用 `/principle-prove-it-works`，Claude Code 使用 `/pstack:principle-prove-it-works`。

## 使用案例

```text
/principle-prove-it-works 检查合成订单导出的工作簿，读回数量、公式和总价，列出未验证项。
```

**预期结果**　返回实际读取值、预期值和证据位置，缺工具时明确未执行。
