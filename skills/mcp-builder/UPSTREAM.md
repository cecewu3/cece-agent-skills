# MCP Builder 来源与本地改编

本技能改编自 Anthropic 的 `mcp-builder`，取自 `anthropics/skills` 提交 `e4bb5d960d87126ff3b3a8af1a104b7db67560ba`。保留上游 Apache 2.0 许可证。[固定版本源码](https://github.com/anthropics/skills/tree/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/mcp-builder) · [许可证](LICENSE.txt)

- [技能入口](SKILL.md)改为中英文触发描述，按使用者具备的能力提供设计、实现和验收三种交付方式。合成的 AP 数据、预期结果和本地只读服务由本仓库新增。[样例清单](examples/ap-inventory.json) · [Python 示例](examples/ap_inventory_server.py)
- SDK 指南沿用上游的工具设计和传输说明，按项目实际安装的 SDK 版本选用示例。本地改编涉及跨平台启动、HTTP 访问控制和 Python 凭据配置。[TypeScript v1](reference/node_mcp_server.md) · [TypeScript v2](reference/node_mcp_server_v2.md) · [Python](reference/python_mcp_server.md)
- 可选的在线评估器仍使用 Anthropic API。本库改编了工具选择、模型配置、每题的调用轮数限制、命令行参数和 UTF-8 报告输出，并将[评估题](scripts/example_evaluation.xml)替换为可从包内合成清单核对的问题。有权访问测试服务的同事或其他 MCP 客户端也可直接用样例验收。[评估指南](reference/evaluation.md) · [脚本](scripts/evaluation.py)
