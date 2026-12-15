# 比较候选方案 · arena

[返回中文目录](../../README.md) · [技能指令](SKILL.md) · [来源与改编说明](../../UPSTREAM.md) · [上游原文](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/arena/SKILL.md)

## 介绍

让不同候选方案解决同一问题，按共同标准选出基础方案。

## 如何使用

提供一致的输入、评判标准与候选数量，约定能否并行及是否允许改文件。

Cursor 使用 `/arena`，Claude Code 使用 `/pstack:arena`。

## 使用案例

```text
/arena 比较两种大表去重思路，统一按内存、顺序和可维护性打分，只交付设计。
```

**预期结果**　列出各方案优缺点、推荐方案和可借鉴部分，实测与估计分开。
