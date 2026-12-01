# Check Skills 来源与实现说明

本仓库为安装前审查场景独立编写了 `check-skills-zh`。中文流程、书摘案例和交付说明是本地内容。名称中的 `-zh` 便于区分本地中文实现和 OpenAI 原版。已启用官方插件的用户可显式点名 `codex-security:check-skills`。

**官方相关项目。** OpenAI 在 `openai/plugins` 中发布了 `check-skills` 检查器。本次核对使用固定提交 `981b02c0c44058b595f3b4180002c3ae3c806d40`。官方插件清单写明作者为 OpenAI，`license` 为 `Proprietary`，`skills` 指向 `./skills/`。该提交的 `skills/check-skills/` 目录没有另附允许再分发的许可证。MCP 组件中的第三方许可属于相应组件。这里提供官方链接供用户对照，未复制或翻译官方技能正文、配置或附件。[官方技能固定版本](https://github.com/openai/plugins/blob/981b02c0c44058b595f3b4180002c3ae3c806d40/plugins/codex-security/skills/check-skills/SKILL.md) · [官方插件清单](https://github.com/openai/plugins/blob/981b02c0c44058b595f3b4180002c3ae3c806d40/plugins/codex-security/.codex-plugin/plugin.json)

**使用边界。** 本地报告使用四个简短的安装结论，便于与其他审查结果对读；应按实际执行者写明检查来源。当前包只含文档，预览、校验指纹和最终复制安装均由调用方使用其已有工具完成。
