# 来源与改动

本仓库的安装前检查器参考 Sentry 官方 `getsentry/skills` 中的 `skill-scanner`，固定于提交 `a582c51ee29d0f35e6ac321340796f77d43da733`。上游仓库采用 Apache License 2.0；许可证原文收录于本包。[固定版本入口](https://github.com/getsentry/skills/blob/a582c51ee29d0f35e6ac321340796f77d43da733/skills/skill-scanner/SKILL.md) · [上游扫描脚本](https://github.com/getsentry/skills/blob/a582c51ee29d0f35e6ac321340796f77d43da733/skills/skill-scanner/scripts/scan_skill.py) · [包内许可证](LICENSE)

Cece Agent Skills 保留了本地审查脚本。脚本中检查零宽字符、文本方向控制符及 Unicode 标签的字符范围来自上游 `check_obfuscation`；必填元数据、名称与目录比对及工具权限检查改编自 `check_frontmatter`。本版也保留了“静态初筛、逐处复核”的流程。

本地实现使用 Python 标准库，限制目录遍历和文件读取量，跳过链接、特殊文件和无法解释的格式。报告提供规则与位置。上游更广的模式库、URL 清单和内容解码等功能没有在本地检查器中逐项移植。需要原版行为时可以选用上方固定版本的完整目录，按其 `SKILL.md` 运行；请记录实际使用的版本和规则范围。
