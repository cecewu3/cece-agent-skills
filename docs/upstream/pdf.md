# pdf

[作者原版 · anthropics/skills](https://github.com/anthropics/skills/tree/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/pdf) · [中文安装说明](../../INSTALL.md#upstream)

## 介绍

提取带页码的资料，处理扫描件、拆分附件或填写表单。

## 如何使用

在本仓库根目录运行 `python3 -I scripts/prepare_upstream.py pdf`，按[安装说明](../../INSTALL.md#upstream)完成复核。

先说明需要读取的页码、扫描件语言及交付格式，再检查 OCR 和 PDF 工具。

## 使用案例

```text
使用 pdf。从第 3 至 6 页提取设备表，给每行保留来源页码，不确定的字段标待核。
```
