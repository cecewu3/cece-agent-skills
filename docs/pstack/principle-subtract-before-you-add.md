# 先清理再扩展 · principle-subtract-before-you-add

[中文目录](../upstream/pstack.md) · [官方技能指令](https://github.com/cursor/plugins/blob/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/principle-subtract-before-you-add/SKILL.md) · [安装和审查](../../INSTALL.md#pstack)

## 介绍

识别已失效或重复的逻辑，再确定新增需求的最小实现。

## 如何使用

提供旧路径、新需求和兼容范围，要求先列删减候选。

Cursor 使用 `/principle-subtract-before-you-add`，Claude Code 使用 `/pstack:principle-subtract-before-you-add`。

## 使用案例

```text
/principle-subtract-before-you-add 要增加第三个导出格式，先检查前两种格式的重复校验，暂不删文件。
```

**预期结果**　得到可合并的检查、保留条件和新增逻辑所在位置。
