# 华为网络工程技能 · Claude Code

这个插件把华为网络工程总入口和 17 个专项技能装在一起。可以从设备清单、设计要求或割接前后的快照开始，插件会按任务选择技能。

## 安装与使用

解压后，找到含有 `.claude-plugin/`、`commands/` 和 `skills/` 的目录。将下面的示例路径换成该目录的实际路径，在终端执行：

```sh
claude plugin marketplace add "/path/to/huawei"
claude plugin install huawei@cece-huawei
```

请保留解压目录，Claude Code 将其记录为本地插件来源。在会话中输入 `/reload-plugins`，或新开会话。用 `/huawei:skills` 浏览能力，也可以直接交给它一个任务：

```text
/huawei:skills 请对比这份割接前、割接后的快照，列出变化和仍需核验的项目。
```

To try the plugin for one session, run `claude --plugin-dir "/path/to/huawei"` with the path to the extracted directory. Open the menu with `/huawei:skills`, or add your network task after the command. The router uses your request and the materials you provide to select a specialist.

各技能的来源和许可请查看其目录内的 `UPSTREAM.md` 及随附的许可文件。
