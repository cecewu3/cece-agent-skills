# MCP Builder 来源

本目录收录 Anthropic 在 `anthropics/skills` 提交 `e4bb5d960d87126ff3b3a8af1a104b7db67560ba` 发布的 `mcp-builder`。入口、参考文档、评估脚本、示例和 Apache 2.0 许可证均保留上游原文。[固定版本源码](https://github.com/anthropics/skills/tree/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/mcp-builder) · [许可证](LICENSE.txt)

手动运行评估脚本时，它会将评估问题、MCP 工具描述和工具返回的数据发送给 Anthropic API，并可调用服务暴露的全部工具。请用仅开放只读工具的测试服务和可发送给该 API 的样本数据，通过 `--model` 指定账户可用的模型。[评估脚本](scripts/evaluation.py) · [使用说明](reference/evaluation.md)
