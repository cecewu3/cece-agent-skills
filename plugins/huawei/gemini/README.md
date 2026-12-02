# 在 Gemini CLI 中使用华为网络技能

解压发布包后，在终端将 `./huawei` 换成含 `gemini-extension.json` 和 `skills/` 的目录。以下命令用于安装和核验。

```sh
gemini extensions install ./huawei
gemini extensions list
gemini skills list
```

首次安装时，Gemini CLI 可能会要求确认是否信任该目录。确认扩展 `huawei` 已启用后，在 Gemini 交互会话输入 `/huawei:skills` 可查看简要用法，也可直接带上任务，例如 `/huawei:skills 帮我核对这份园区项目的 AP 端口和供电预算`。该命令把文字交给 `huawei-network-stack` 总入口。[官方扩展指南](https://github.com/google-gemini/gemini-cli/blob/v0.72.0/docs/extensions/reference.md) · [自定义命令](https://github.com/google-gemini/gemini-cli/blob/v0.72.0/docs/cli/custom-commands.md)
