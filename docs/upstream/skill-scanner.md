# skill-scanner

> **暂停安装** · 当前固定版本触发高危规则，已阻断。以下仅介绍原版用法。[检查结果与范围](../upstreams.md#holds)

[作者原版 · getsentry/skills](https://github.com/getsentry/skills/tree/a582c51ee29d0f35e6ac321340796f77d43da733/skills/skill-scanner) · [中文安装说明](../../INSTALL.md#upstream)

## 介绍

按 Sentry 原版流程进行安装前检查和人工复核。

## 如何使用

在本仓库根目录运行 `python3 -I scripts/prepare_upstream.py skill-scanner`，按[安装说明](../../INSTALL.md#upstream)完成复核。

按 Sentry 原版要求准备运行时。只检查隔离候选，由审查者结合上下文复核静态结果。

## 使用案例

```text
使用 skill-scanner。审查这个候选技能，说明外部数据发送、安装动作及可能的误报。
```
