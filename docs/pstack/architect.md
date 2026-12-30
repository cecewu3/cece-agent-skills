# 架构草图 · architect

[中文目录](../upstream/pstack.md) · [官方技能指令](https://github.com/cursor/plugins/blob/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/architect/SKILL.md) · [安装和审查](../../INSTALL.md#pstack)

## 介绍

实现前划分模块职责、核心类型和调用接口。

## 如何使用

给出已有目录、数据样例和兼容要求，请先交付接口草图。

Cursor 使用 `/architect`，Claude Code 使用 `/pstack:architect`。

## 使用案例

```text
/architect 为设备清单增加 CSV 和 Excel 两种输入，先画出解析、校验和汇总的模块边界。
```

**预期结果**　产出模块图、核心类型、函数签名和异常处理边界。
