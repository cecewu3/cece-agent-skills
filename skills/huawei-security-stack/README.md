# 华为安全 Stack

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

一个入口，八个专家。覆盖安全设备核参、USG VPN 与 NAT／高可用、等保设计、AntiDDoS、内容安全、HiSec 告警和园区准入。部署、配置或证据审查同时涉及数通时，主会话可调用数通 Stack 对应的专家。

## 如何使用

安装后可说「检查当前华为 Stack 的本地环境」。有终端时，在本技能根目录运行 `python3 scripts/check_env.py --inventory --mode detect`，查看两套 Stack 的文件和浏览器命令。首次使用只检查当前任务需要的工具。[按任务预检、缺项处理和缓存](references/preflight.md)

如有缺项，可说「只补齐这次交付所需的环境，先给我看安装计划」。例如 `python3 scripts/setup_env.py --task word --task excel` 会预览文档和台账依赖。确认方案后才能安装，完成后自动复检。[部署选项和替代方式](references/deployment.md)

可以按技能安装，也可下载匹配客户端的整套包。解压单技能 ZIP 时保留目录内全部文件。下列命令会选择同版的安全入口与专家，离线分析需要的 Python 版本见各技能说明。

```sh
npx skills add cecewu3/cece-agent-skills --skill huawei-security-stack huawei-security-advisor huawei-usg-vpn-engineering huawei-usg-nat-routing-ha huawei-mlps-security-architecture huawei-antiddos-deployment huawei-nip-asg-content-security huawei-hisec-threat-ops huawei-nac-zerotrust-security
```

打开新会话，输入「用 `huawei-security-stack` 帮我复核这份材料」。对需要协同的数通任务，另装相应的数通专家或整套数通插件。只装一种 Stack 时，入口会说明可完成的部分和交接需要的输入。 [安装指南](https://github.com/cecewu3/cece-agent-skills/blob/main/INSTALL.md#huawei-security-plugins) · [跨 Stack 交接](references/datacom-handoff.md)

## 使用案例

```text
用 huawei-security-stack 复核一份合成分支 VPN 方案。USG 报文能在入口看到，应用还不通。手里有双端参数表、分支脱敏路由和割接前基线。请找合适的专家并列出尚缺哪些证据。
```

主会话可先让 VPN 专家核对双方参数，再把分支链路及路由问题交给数通的 SD-WAN 或割接比对专家。若缺应用实测或变更后采集，保留待核。数通作为初始入口时，园区方案中涉及访客认证和失败策略的问题可交给安全 Stack 的 NAC 专家。

## 交付给客户

[安全专项模板和示例](references/customer-delivery.md)涵盖建设方案、基线审计及八项安全专家报告。安全入口单独安装时可整理文字稿。需要 Word、PDF 和 Excel 文件时，配套安装同版 huawei-network-stack 入口，读取其文档工具，无需安装全部数通专家。

> 按制造园区建设实施场景，生成 S05 准入方案和 W09 访问矩阵。沿用原需求号，例外审批和现场结果留空。
