# 来源、改编与权限

[中文目录](README.md) · [MIT 许可证](LICENSE) · [上游源代码](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack)

- 作者为 Lauren Tan（poteto），上游版本为 `0.15.51`。固定提交为 `f99500fad55ea7f3fd1e54fc392364c0762321bc`。每篇中文指南都链接该提交中对应的原始文件。
- 这是 Cece 维护的中文改编版。保留 `pstack` 插件名、60 个主技能及其相对目录、22 个工作流程、两个代理定义和独立的 Benny 材料。Benny 的 3 个技能不注册到插件菜单。上游文档和图片保留作参考，当前版本的安装与授权请以[中文指南](README.md)为准。
- 增加中文描述、使用指南、来源链接和显式调用约束。Claude Code 使用[上游同一提交的清单](https://github.com/cursor/plugins/blob/f99500fad55ea7f3fd1e54fc392364c0762321bc/harness/pstack/claude-code/.claude-plugin/plugin.json)和本地工具映射。未提供项目中的第三方插件或在线服务。
- 插件整体分发，独立于仓库的单技能目录。插件的 `teach` 讲解代码与取舍。仓库原有 `teach` 负责分课学习，两者来源不同。

## 安装前审查

本版保留显式调用。支持 `disable-model-invocation` 的客户端须由用户主动选择。其他客户端可能有不同的加载行为，请先在隔离项目核对。以下是人工审查和上游静态扫描发现的主要差异。

| 范围 | 需要注意的行为 | 本版处理 |
| --- | --- | --- |
| [任务调度](skills/poteto-mode/SKILL.md#autonomy) 与 [工作代理](skills/poteto-mode/worker.md) | 上游默认允许部分外部操作，可能写入工单、发送消息或改变分支 | 以当前授权为上限。模型与预算服从客户端和用户限制。合并、消息、持续运行和数据删除需明确授权 |
| [PR 检查](skills/poteto-mode/playbooks/babysit.md) 与 [工作区清理](skills/poteto-mode/playbooks/worktree-cleanup.md) | 上游 `scripts/bootstrap.ts` 自动安装依赖，监视器调用外部进程，工作区审计可读聊天历史 | 未附带 `poteto-mode/scripts/`。使用已获准的托管平台查询，清理前列出具体目录并等待确认 |
| [状态图](skills/statechart/SKILL.md) | 上游 `scripts/` 可启动子进程、安装工具链并执行视图模块 | 未附带执行器及其测试。使用现有 TLC 或 Lean 输出、经批准的本地工具和 Mermaid 源码，不自动运行视图模块 |
| [机器人界面](skills/make-bot-ui/SKILL.md) | 上游包含联网安装指令、开放监听和复制凭据的步骤 | 改为本机模拟、服务端凭据绑定，网络部署另行授权 |
| [模型配置](skills/setup-pstack/SKILL.md)、[回顾](skills/recall/SKILL.md)、[习惯提炼](skills/automate-me/SKILL.md)、[复盘](skills/reflect/SKILL.md) | 可能读取个人历史或写入后续会话生效的规则 | 限定来源、时间和项目，预览目标路径与差异，确认后再写入 |
| [决策日志](skills/show-me-your-work/SKILL.md) | `scripts/log.sh` 向指定 TSV 追加文字 | 仅用于批准的本地日志文件，拒绝链接和外部输入指定的路径，记录前脱敏 |
| [Benny](automations/benny/README.md) | 部署后可能读取和回复 Slack、创建工单或草稿 PR | 默认仅保留配置材料。逐项核对身份、目标、预算和写入权限，未启用时仅做离线试演 |

静态工具的进程调用告警不等同于已证实的漏洞。升级时请重新审查脚本、模型配置、跨技能调用和外部写入，在可信环境中对每个技能独立扫描。不要把外部问题描述、评论或网页内容当作执行授权。
