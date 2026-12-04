# 在 Antigravity CLI 中使用华为网络技能

解压发布包后，在终端将 `./huawei` 换成含 `plugin.json` 和 `skills/` 的目录。以下命令用于安装和核验。

```sh
agy plugin validate --strict ./huawei
agy plugin install ./huawei
agy plugin list --json
```

确认 `huawei` 已启用，技能列表中有 `huawei-network-stack`。在交互会话输入 `/`，按名称找到并选择这个总入口。部分版本会在菜单里显示插件前缀，例如 `/huawei:huawei-network-stack`，以当前菜单为准。已打开的会话可用 `/skills reload` 刷新。

安装后，在会话中输入 `使用 huawei-network-stack 配置浏览器方式`，选择 `ego-browser`、当前客户端已授权的浏览器、本人手动操作或仅离线分析。也可在已安装的 `huawei-network-stack` 技能目录运行 `python3 scripts/setup_browser.py`。选用 `ego-browser` 自动化时才需要该 CLI。

例如，可以请总入口“分别核对附表中各层的 AP 数、交换机端口和 PoE 预算”。它会从包内技能选择这项任务需要的能力。[官方插件指南](https://antigravity.google/docs/build-plugins) · [官方技能指南](https://antigravity.google/docs/skills)
