# 评估变更影响 · blast-radius

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/blast-radius/SKILL.md)

## 介绍

从修改点向调用方、持久化数据和外部接口追踪潜在影响。

## 如何使用

提供差异和兼容承诺，要求设计或运行最小验证，注明测试环境。

Cursor 使用 `/blast-radius`，Claude Code 使用 `/pstack:blast-radius`。

## 使用案例

```text
/blast-radius 设备编号从整数改成字符串。检查前导零、旧表导入和批量查询会受到什么影响。
```

**预期结果**　给出受影响的调用位置、兼容条件和能推翻安全假设的验证用例。
