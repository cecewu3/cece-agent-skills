# 技能来源索引

## 第三方原版

[原版安装与检查](INSTALL.md#upstream) · [固定版本与更新策略](docs/upstreams.md) · [旧改编版来源](https://github.com/cecewu3/cece-agent-skills/blob/v1.7.0/SOURCES.md)

| 固定来源 | 中文使用说明 |
| --- | --- |
| [cursor/plugins](https://github.com/cursor/plugins/tree/f99500fad55ea7f3fd1e54fc392364c0762321bc) | [pstack](docs/upstream/pstack.md) |
| [anthropics/skills](https://github.com/anthropics/skills/tree/e4bb5d960d87126ff3b3a8af1a104b7db67560ba) | [academy-guide](docs/upstream/academy-guide.md) · [doc-coauthoring](docs/upstream/doc-coauthoring.md) · [docx](docs/upstream/docx.md) · [internal-comms](docs/upstream/internal-comms.md) · [mcp-builder](docs/upstream/mcp-builder.md) · [pdf](docs/upstream/pdf.md) · [pptx](docs/upstream/pptx.md) · [skill-creator](docs/upstream/skill-creator.md) · [xlsx](docs/upstream/xlsx.md) |
| [bassnova42/arch-diagram-skill](https://github.com/bassnova42/arch-diagram-skill/tree/0fccfd4e4cf20a91a3041b53a8e5fd3a93d0bc0d) | [arch-diagram](docs/upstream/arch-diagram.md) |
| [blader/humanizer](https://github.com/blader/humanizer/tree/b48c832f0f809c1b5658edbb838c2521b72f2413) | [humanizer](docs/upstream/humanizer.md) |
| [op7418/Humanizer-zh](https://github.com/op7418/Humanizer-zh/tree/f4518a8eab97b8bfebc66a89d34320a89bef6930) | [humanizer-zh](docs/upstream/humanizer-zh.md) |
| [getsentry/skills](https://github.com/getsentry/skills/tree/a582c51ee29d0f35e6ac321340796f77d43da733) | [skill-scanner](docs/upstream/skill-scanner.md) |
| [mattpocock/skills](https://github.com/mattpocock/skills/tree/fe3b143d813e0d9f0b22531e4e4c5f239745d643) | [grill-me](docs/upstream/grill-me.md) · [grill-with-docs](docs/upstream/grill-with-docs.md) · [teach](docs/upstream/teach.md) · [to-questionnaire](docs/upstream/to-questionnaire.md) |
| [obra/superpowers](https://github.com/obra/superpowers/tree/22f0b463e7a5e579904dd6211a520321035526f7) | [brainstorming](docs/upstream/brainstorming.md) |
| [scarletkc/agents](https://github.com/scarletkc/agents/tree/8e149b335e963954e9c4bafba00eedbd7de060ed) | [ux-writing](docs/upstream/ux-writing.md) |
| [tavily-ai/skills](https://github.com/tavily-ai/skills/tree/ec39437f3b4abe9b3ae52604f2c95cb852927ce6) | [tavily-research](docs/upstream/tavily-research.md) · [tavily-search](docs/upstream/tavily-search.md) |
| [openai/plugins](https://github.com/openai/plugins/tree/981b02c0c44058b595f3b4180002c3ae3c806d40) | [check-skills-zh](docs/upstream/check-skills-zh.md) |
| [cisco-ai-defense/skill-scanner](https://github.com/cisco-ai-defense/skill-scanner/tree/f7824651ffeb9b89f7682ddd97d6fba8fe9c10b1) | [cisco-skill-scanner](docs/upstream/cisco-skill-scanner.md) |

OpenAI 的 check-skills 和 Cisco CLI 使用官方入口。check-skills-zh 及 cisco-skill-scanner 为旧目录名。本仓库的[安装前检查工具](scripts/local_review/UPSTREAM.md)单独维护，不改写原版文件。

## 本仓库技能

| 技能及来源说明 | 作者或项目 | 收录方式 |
| --- | --- | --- |
| [huawei-boq-review](skills/huawei-boq-review/UPSTREAM.md) | wuchenchen | 用户提供的售前配单审核和参数核验工作流。 |
| [huawei-campus-network-planning](skills/huawei-campus-network-planning/UPSTREAM.md) | wuchenchen · Gemini 4 Neon | 用户提供的 eN Master 园区网规划技能。 |
| [huawei-cloudfabric-dcn-planning](skills/huawei-cloudfabric-dcn-planning/UPSTREAM.md) | wuchenchen | 用户提供的 CloudFabric 与智算网络离线规划工具。 |
| [huawei-config-security-audit](skills/huawei-config-security-audit/UPSTREAM.md) | wuchenchen | 用户提供的配置基线离线检查和加固建议。 |
| [huawei-config-translation](skills/huawei-config-translation/UPSTREAM.md) | wuchenchen · Gemini 4 Neon | 用户提供的 eN Master 配置翻译与本地复核技能。 |
| [huawei-cutover-and-diff](skills/huawei-cutover-and-diff/UPSTREAM.md) | wuchenchen | 用户提供的割接预案、回退和前后证据对比。 |
| [huawei-datacom-advisor](skills/huawei-datacom-advisor/UPSTREAM.md) | wuchenchen · Gemini 4 Neon | 用户提供的华为数通网页工具查询汇总技能。 |
| [huawei-dcn-network-planning](skills/huawei-dcn-network-planning/UPSTREAM.md) | wuchenchen · Gemini 4 Neon | 用户提供的 eN Master IP DCN 规划技能。 |
| [huawei-device-upgrade](skills/huawei-device-upgrade/UPSTREAM.md) | wuchenchen | 用户提供的设备版本升级就绪检查和回退规划。 |
| [huawei-ftto-network-planning](skills/huawei-ftto-network-planning/UPSTREAM.md) | wuchenchen · Gemini 4 Neon | 用户提供的 FTTO Planner 全光园区设计技能。 |
| [huawei-ip-planning](skills/huawei-ip-planning/UPSTREAM.md) | Cece Agent Skills · OpenAI Codex | 本仓库编写的地址池、网关及 VLAN 离线规划工具。 |
| [huawei-lld-to-config](skills/huawei-lld-to-config/UPSTREAM.md) | wuchenchen | 用户提供的 LLD 校验与配置草稿生成工具。 |
| [huawei-nce-api-ops](skills/huawei-nce-api-ops/UPSTREAM.md) | wuchenchen | 用户提供的 NCE 只读查询和离线报表流程。 |
| [huawei-netops-collector](skills/huawei-netops-collector/UPSTREAM.md) | wuchenchen | 用户提供的指定设备采集与脱敏归档工具。 |
| [huawei-network-inspection](skills/huawei-network-inspection/UPSTREAM.md) | wuchenchen · Gemini 4 Neon | 用户提供的企业网络巡检和工程质量检查技能。 |
| [huawei-network-stack](skills/huawei-network-stack/UPSTREAM.md) | Cece Agent Skills · OpenAI Codex | 本仓库编写的生命周期入口，负责选择、调用和衔接 19 个专家技能。 |
| [huawei-network-topology](skills/huawei-network-topology/UPSTREAM.md) | Cece Agent Skills · OpenAI Codex | 本仓库编写的物理连线与竣工图生成工具。 |
| [huawei-network-troubleshooting](skills/huawei-network-troubleshooting/UPSTREAM.md) | wuchenchen | 用户提供的诊断和告警日志离线分析工作流。 |
| [huawei-sdwan-network-planning](skills/huawei-sdwan-network-planning/UPSTREAM.md) | wuchenchen · Gemini 4 Neon | 用户提供的 eN Master SD-WAN 规划技能。 |
| [huawei-wlan-planner](skills/huawei-wlan-planner/UPSTREAM.md) | Cece · [首次收录](https://github.com/cecewu3/cece-agent-skills/commit/13bc30369fcd779506523a6337c5b79df93efb1b) | 本仓库维护的网规流程，技术参考包括华为官方规划指南。 |
| [huawei-security-stack](skills/huawei-security-stack/UPSTREAM.md) | Cece Agent Skills · OpenAI Codex | 按交付物选择安全专家并衔接华为数通流程。 |
| [huawei-security-advisor](skills/huawei-security-advisor/UPSTREAM.md) | wuchenchen | 核对安全产品规格、公告、许可和生命周期依据。 |
| [huawei-usg-vpn-engineering](skills/huawei-usg-vpn-engineering/UPSTREAM.md) | wuchenchen | 审查 USG IPsec／IKEv2／SSL VPN 双端参数和脱敏配置。 |
| [huawei-usg-nat-routing-ha](skills/huawei-usg-nat-routing-ha/UPSTREAM.md) | wuchenchen | 核对 USG NAT、多出口、PBR、HRP 与回程一致性。 |
| [huawei-mlps-security-architecture](skills/huawei-mlps-security-architecture/UPSTREAM.md) | wuchenchen | 规划安全域、估算安全吞吐和日志留存容量。 |
| [huawei-antiddos-deployment](skills/huawei-antiddos-deployment/UPSTREAM.md) | wuchenchen | 核对防护容量、清洗引流与回注、恢复证据。 |
| [huawei-nip-asg-content-security](skills/huawei-nip-asg-content-security/UPSTREAM.md) | wuchenchen | 审查 IPS、应用管控和 TLS 检查范围与误报。 |
| [huawei-hisec-threat-ops](skills/huawei-hisec-threat-ops/UPSTREAM.md) | wuchenchen | 归并现有安全告警和日志，整理需人工核验的处置线索。 |
| [huawei-nac-zerotrust-security](skills/huawei-nac-zerotrust-security/UPSTREAM.md) | wuchenchen | 复核 802.1X、MAB、Portal、RADIUS 和园区准入。 |
| [study-notion-skill](skills/study-notion-skill/UPSTREAM.md) | Cece · [首次收录](https://github.com/cecewu3/cece-agent-skills/commit/a1e2fe9b2eea014612a3d6d2c12093363dcbb85d) | 本仓库维护的学习资料审阅与笔记工作流。 |
