# skill-creator

> **暂停安装** · 当前固定版本触发高危规则，已阻断。以下仅介绍原版用法。[检查结果与范围](../upstreams.md#holds)

[作者原版 · anthropics/skills](https://github.com/anthropics/skills/tree/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/skill-creator) · [中文安装说明](../../INSTALL.md#upstream)

## 介绍

编写或改进技能，用相同任务对比改版前后的效果。

## 如何使用

在本仓库根目录运行 `python3 -I scripts/prepare_upstream.py skill-creator`，按[安装说明](../../INSTALL.md#upstream)完成复核。

提供一个典型需求、应触发和不应触发的例子。确认评估脚本、模型调用及费用后再运行。

## 使用案例

```text
使用 skill-creator。为设备清单复核设计技能，先列出三个正例和两个反例。
```
