# 拆成可验证步骤 · principle-sequence-verifiable-units

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/principle-sequence-verifiable-units/SKILL.md)

## 介绍

把大任务切成每一步都可单独核实的小交付。

## 如何使用

说明最终验收条件、依赖关系和中断风险。

Cursor 使用 `/principle-sequence-verifiable-units`，Claude Code 使用 `/pstack:principle-sequence-verifiable-units`。

## 使用案例

```text
/principle-sequence-verifiable-units 把新增客户模板、填充脚本和导出测试拆成可分别验收的提交。
```

**预期结果**　给出有序步骤、每步验收命令及失败时的恢复位置。
