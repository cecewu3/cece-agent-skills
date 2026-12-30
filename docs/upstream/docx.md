# docx

> **仅限隔离运行** · 保留原版，阻止直接安装。[复核依据](../upstreams.md#holds)

[作者原版 · anthropics/skills](https://github.com/anthropics/skills/tree/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/docx) · [环境、限制和输入格式](../../INSTALL.md#isolated)

## 介绍

Word 文档结构校验、导出 PDF 和接受修订。每次通过独立的 LibreOffice 环境处理文档副本。

## 如何使用

在可信仓库根目录执行。需本机 Docker 的 Linux 容器、Git、Python 和 Cisco CLI。目标文件必须尚不存在。

```sh
python3 -I scripts/run_isolated.py docx validate proposal.docx report.txt
python3 -I scripts/run_isolated.py docx pdf proposal.docx preview.pdf
python3 -I scripts/run_isolated.py docx accept-changes draft.docx accepted.docx
```

## 使用案例

```text
请通过仓库隔离入口校验 proposal.docx，通过后生成 preview.pdf。保留原文和修订，不要在宿主机执行原版脚本。
```
