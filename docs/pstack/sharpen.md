# 细化任务 · sharpen

[中文目录](../upstream/pstack.md) · [官方技能指令](https://github.com/cursor/plugins/blob/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/sharpen/SKILL.md) · [安装和审查](../../INSTALL.md#pstack)

## 介绍

把宽泛的请求改写成更容易检验、范围清楚的任务。

## 如何使用

贴原始提示词并说明哪些范围不能增加，要求保留原目标。

Cursor 使用 `/sharpen`，Claude Code 使用 `/pstack:sharpen`。

## 使用案例

```text
/sharpen 把“优化下载速度”改写成可验收的任务。限定在现有客户端，保持接口不变。
```

**预期结果**　新提示词明确测量条件、基线、目标和排除项，未知指标保留待定。
