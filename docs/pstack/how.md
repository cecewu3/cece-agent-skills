# 追踪实现 · how

[中文目录](../upstream/pstack.md) · [官方技能指令](https://github.com/cursor/plugins/blob/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/how/SKILL.md) · [安装和审查](../../INSTALL.md#pstack)

## 介绍

沿调用链解释功能怎样运转、数据在哪里变化。

## 如何使用

给出入口、代码范围和关心的结果，要求引用文件与函数。

Cursor 使用 `/how`，Claude Code 使用 `/pstack:how`。

## 使用案例

```text
/how 从导入 CSV 到生成 Excel，追踪数量和单价在哪里转成数字。
```

**预期结果**　给出带位置的处理链路、关键转换和未验证的环节。
