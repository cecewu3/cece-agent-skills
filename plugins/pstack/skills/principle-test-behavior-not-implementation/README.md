# 测试外部行为 · principle-test-behavior-not-implementation

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/principle-test-behavior-not-implementation/SKILL.md)

## 介绍

用可观察结果表达预期，让测试能发现真实回归。

## 如何使用

贴出旧测试、用户行为和担心的故障。

Cursor 使用 `/principle-test-behavior-not-implementation`，Claude Code 使用 `/pstack:principle-test-behavior-not-implementation`。

## 使用案例

```text
/principle-test-behavior-not-implementation 把检查内部函数调用次数的用例改成验证导出顺序和重复项的用例。
```

**预期结果**　给出行为断言、边界数据和能让测试失败的反例。
