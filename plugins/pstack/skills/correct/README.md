# 防止重复犯错 · correct

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/correct/SKILL.md)

## 介绍

从反复出现的问题选择结构性改进，优先在代码和检查机制中预防。

## 如何使用

提供代表性的失败记录和修改范围，要求证明新约束能拦下旧错误。

Cursor 使用 `/correct`，Claude Code 使用 `/pstack:correct`。

## 使用案例

```text
/correct 三次提交都忘了给导出字段补映射。分析共因并建议一项能自动发现遗漏的检查。
```

**预期结果**　指出共同原因、约束位置及能让遗漏立即暴露的测试。
