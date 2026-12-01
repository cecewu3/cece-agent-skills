# 来源与许可

本包收录歸藏（GitHub 用户 `op7418`）维护的中文版 Humanizer-zh，固定于提交 `f4518a8eab97b8bfebc66a89d34320a89bef6930`，提交日期为 2026-09-23。中文原作采用 MIT 许可，版权声明为 `Copyright (c) 2026 歸藏`。[中文上游固定版本](https://github.com/op7418/Humanizer-zh/tree/f4518a8eab97b8bfebc66a89d34320a89bef6930) · [中文版许可全文](LICENSE)

中文版参考 Siqi Chen（`blader`）的英文 Humanizer v3.0.0，固定于提交 `9862685f575c65a8247f90369951df1b3416e3d6`。英文原作采用 MIT 许可，版权声明为 `Copyright (c) 2025 Siqi Chen`。中文上游同时致谢 Humanizer-zh 的 PR 39 和 PR 34、Hardik Pandya 的 stop-slop，以及 Wikipedia 的写作观察。[英文上游固定版本](https://github.com/blader/humanizer/tree/9862685f575c65a8247f90369951df1b3416e3d6) · [英文原作许可全文](LICENSE.blader) · [中文上游的来源说明](https://github.com/op7418/Humanizer-zh/blob/f4518a8eab97b8bfebc66a89d34320a89bef6930/README.md)

## 本仓库的调整

- 入口用自然语言描述适用的中文编辑任务。移除 `Read`、`Write`、`Edit`、`AskUserQuestion` 等客户端专有工具声明，按用户指定的文件、范围及当前环境的读写能力交付。
- 保留编辑优先级、作者声音、语义与文件结构核对、完整改写示例。31 个检查点连同每项的改写前后示例、应保留的边界放在[中文编辑检查点](references/patterns.md)，可按需查阅。
- 分发内容为编辑指南、示例、来源说明和两个版权许可文件。执行中文润色只需用户提供的文本及当前 Agent 的文本编辑能力。
- 本仓库附有可选的中文显示名称和调用示例，支持该格式的客户端可在技能列表中展示它们。
