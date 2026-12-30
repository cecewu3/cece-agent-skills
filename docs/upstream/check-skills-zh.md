# check-skills-zh

[作者原版 · openai/plugins](https://github.com/openai/plugins/tree/981b02c0c44058b595f3b4180002c3ae3c806d40/plugins/codex-security/skills/check-skills) · [中文安装说明](../../INSTALL.md#upstream)

## 介绍

结合用途和权限复核风险，区分误报、越权和未检查项。

## 如何使用

此页沿用旧目录名，官方入口见下文。

原版名称是 check-skills。通过有使用权限的 OpenAI Codex Security 插件调用，先核实版本与来源。候选放在自动发现目录之外。

## 使用案例

```text
使用 check-skills。只读检查候选目录里的安装行为、数据流和权限，列出未能检查的文件。
```
