# docx

> **暂停安装** · 文档转换可能加载来自临时目录的宏或兼容库，其来源无法由固定包确认。[复核依据](../upstreams.md#holds)

[作者原版 · anthropics/skills](https://github.com/anthropics/skills/tree/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/docx) · [中文安装说明](../../INSTALL.md#upstream)

## 介绍

套用 Word 模板，编辑段落和表格，核对版式。

## 如何使用

在本仓库根目录运行 `python3 -I scripts/prepare_upstream.py docx`，按[安装说明](../../INSTALL.md#upstream)完成复核。

提供模板副本、需修改的位置和版式要求，先核对可用的编辑与渲染工具。

## 使用案例

```text
使用 docx。保持原页眉和编号，在副本中加入施工范围，导出后核对表格是否跨页。
```
