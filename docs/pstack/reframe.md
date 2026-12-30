# 找准专业术语 · reframe

[中文目录](../upstream/pstack.md) · [官方技能指令](https://github.com/cursor/plugins/blob/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/reframe/SKILL.md) · [安装和审查](../../INSTALL.md#pstack)

## 介绍

把口语描述映射到领域术语，借助相邻领域的概念重新表达问题。

## 如何使用

写出直观现象、已有做法和读者背景，请它解释术语与原话的对应关系。

Cursor 使用 `/reframe`，Claude Code 使用 `/pstack:reframe`。

## 使用案例

```text
/reframe 请求超时后再点一次，有时出现两张订单。帮我用工程术语描述这个问题并给检索词。
```

**预期结果**　区分请求重试、幂等和去重，给出可用于调研的中英文词及改写稿。
