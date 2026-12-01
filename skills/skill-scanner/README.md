# 技能安装前安全审查

## 介绍

`skill-scanner` 帮你在安装前读懂一个候选技能会做什么。它能提示过宽的权限、自动安装步骤、可能出现凭据的位置，以及需要解释的脚本行为。它只看本地文件，使用 Python 3.9 或以上版本的标准库，无需 API 密钥和额外服务。

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 如何使用

把待审版本单独放在临时目录中，保留原始文件结构。使用已核实来源的审查器扫描这个目录；Windows 可用 `py -3 -I`，macOS 或 Linux 可用 `python3 -I`。请将示例的两个路径替换为本机实际位置。

```sh
python3 -I "/trusted/skill-scanner/scripts/scan_skill.py" "/review/course-helper"
```

本地脚本会输出规则、文件位置和覆盖情况。每条发现的 `remediation` 字段给出中文处理建议。退出码 `1` 时需检查发现或缺口；`2` 时先核对目录和入口。报告含文件名，向其他服务提交前应核对可共享范围。只有聊天窗口时，也可贴出一段去除敏感值的指令，请 Agent 手动审阅该片段。

本包复用了 Sentry 的隐藏字符检查，改编了入口元数据和权限检查，并加入读取限额、跳过外部链接及报告脱敏。需要 Sentry 的完整规则和 URL 分析时，也可以取得其固定版本，进入可信检出中的 `skills/skill-scanner`，用 `uv run scripts/scan_skill.py "/review/course-helper"` 检查候选目录。原版依赖 PyYAML，报告可能带出候选内容片段。[Sentry 原版使用指南](https://github.com/getsentry/skills/blob/a582c51ee29d0f35e6ac321340796f77d43da733/skills/skill-scanner/SKILL.md)

## 使用案例

```text
用 skill-scanner 做安装前审查。候选叫 course-helper，宣称把讲义目录整理成 Markdown。下面是它附带的 package.json 片段：
{"scripts":{"postinstall":"node prepare-index.js"}}
我只有这段材料。请说明安装时会发生什么、还要找作者要哪个文件，以及建议如何继续复核。在对话中给结论。
```

预期回答会指出安装钩子可能启动 `prepare-index.js`，建议取得并静态审阅该脚本和它引用的本地文件；其具体读写范围仍待确认。本例只能说明片段里有自动动作。
