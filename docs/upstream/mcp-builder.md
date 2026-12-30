# mcp-builder

[作者原版 · anthropics/skills](https://github.com/anthropics/skills/tree/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/mcp-builder) · [中文安装说明](../../INSTALL.md#upstream)

## 介绍

把 API 或本地数据封装成 MCP 工具，验证客户端调用。

## 如何使用

在本仓库根目录运行 `python3 -I scripts/prepare_upstream.py mcp-builder`，按[安装说明](../../INSTALL.md#upstream)完成复核。

说明平台、接口、身份验证方式和读写边界。独立核对 SDK、权限与所需运行时。

## 使用案例

```text
使用 mcp-builder。为一份模拟设备清单设计只读查询工具，给出输入校验和无结果时的测试。
```
