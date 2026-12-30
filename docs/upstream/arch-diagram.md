# arch-diagram

> **条件放行** · 核实 Chrome 和 ffmpeg，使用可信 HTML。录制时需独占本机调试环境。[复核依据](../upstreams.md#holds)

[作者原版 · bassnova42/arch-diagram-skill](https://github.com/bassnova42/arch-diagram-skill/tree/0fccfd4e4cf20a91a3041b53a8e5fd3a93d0bc0d/skills/arch-diagram) · [中文安装说明](../../INSTALL.md#upstream)

## 介绍

从组件、阶段和数据流生成可编辑的架构图或流程图。

## 如何使用

在本仓库根目录运行 `python3 -I scripts/prepare_upstream.py arch-diagram`，按[安装说明](../../INSTALL.md#upstream)完成复核。

提供脱敏拓扑与层级。原版通过 Node.js 构建并导出图稿，执行前审查浏览器和依赖安装步骤。

## 使用案例

```text
使用 arch-diagram。先为双核心园区网设计一份图稿结构，标出冗余链路，暂不调用渲染器。
```
