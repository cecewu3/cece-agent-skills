---
name: huawei-security-stack
description: 华为企业网络安全调度入口。按交付物选择 USG VPN、NAT／路由／HA、等保、AntiDDoS、NIP／ASG、HiSec 运营、园区准入或官方核参，必要时衔接数通 Stack。Route defensive Huawei security design and evidence-review tasks to the right installed expert skills.
license: MIT
---

# 华为安全 Stack

[使用指南与案例](README.md) · [来源与改编说明](UPSTREAM.md)

从用户给的目标和证据判断交付物。先用已有材料完成可做的部分，明确影响本轮判断时再补问。主会话负责总结果、授权范围及交接。已指定专家时，按用户要求直接选择。

## 按任务做本地预检

纯问答和手工阅稿可直接开始。安装后用户要求检查、首次运行本地工具、更换执行环境或依赖报错时，从当前入口目录按[本地预检指南](references/preflight.md)运行 `python3 scripts/check_env.py`，Windows 可用 `py -3`。只检查本次选用的能力，云端结果只代表当前云端。无终端或 Python 时标注未检测，给出人工核对方法，继续可独立完成的部分。

- 调用专家前加 `--expert 技能名`，跨 Stack 同样适用。核对客户端实际加载的版本，再按专家指引做专项检查。文件存在不能证明技能已注册。缺少专家时列出所需技能或资料，避免重复转派。
- 只在需要浏览器时选择方式。未指定时一次询问使用 Ego Lite、客户端浏览器、人工操作或离线。可用 `--mode detect` 查找命令，选择 Ego Lite 后才用 `--mode ego` 验证运行状态。在线会话和授权另行核实。
- 输出客户文件前按需加 `--task excel`、`--task word` 或 `--task pdf`。报告本次已验证、待核和修复建议。失败仅影响对应步骤，缺少生成环境时先整理文字稿。上传材料需另行授权。

**预检未通过时**，先核对已有工具和替代路径。按[按需部署](references/deployment.md)让用户选择只补本次、整套本地工具、自选、复用已有工具或跳过。在本入口用 `python3 scripts/setup_env.py` 加本次任务参数预览，需系统软件时另加 `--system`。主会话汇总来源、安装位置、联网与权限影响，明确获准后才可带 `--apply` 和本次计划摘要执行。用返回的解释器复检并运行专家专项检查。缺少 Python、Ego Lite 或技能时走指南中的可信来源和审查流程。

## 按任务选择专家

| 任务 | 专家 |
| --- | --- |
| 安全产品型号、吞吐、配件、许可、公告或版本出处 | `huawei-security-advisor` |
| IPsec／IKEv2／SSL VPN 双端参数、协商和接入故障 | `huawei-usg-vpn-engineering` |
| USG NAT、Server-Map、PBR、多出口、HRP 或 vsys | `huawei-usg-nat-routing-ha` |
| 等保适用基线、安全域、检查容量和日志留存 | `huawei-mlps-security-architecture` |
| 防护容量、清洗引流与回注、现有告警和恢复证据 | `huawei-antiddos-deployment` |
| NIP／IPS、ASG、应用策略、TLS 检查和误报 | `huawei-nip-asg-content-security` |
| HiSec、NDR、FireHunter 或乾坤现有告警和导出件 | `huawei-hisec-threat-ops` |
| 802.1X、MAB、Portal、RADIUS、业务随行或零信任准入 | `huawei-nac-zerotrust-security` |

在整套插件内优先调用本包专家；有命名空间时使用客户端实际注册名。客户端只支持文件读取时，打开已安装专家的 `SKILL.md`，按包内指引处理。报告如实写明实际加载和执行的内容。缺专家时说明能继续的工作和待补的能力。

## 与数通 Stack 交接

涉及 VLAN、无线、园区接入、上联、路由、分支、采购或割接时，按[跨 Stack 交接](references/datacom-handoff.md)选 `huawei-network-stack` 中对应的专家。已有明确专家时直接选。只有还要由对方判断数通路线时，才调用对方总入口一次。

同一子问题交接后由专家把证据和待核项回给主会话。保留原需求／问题编号和本次已走过的路线，对同一子问题避免两个入口互相转派。执行前核对所选技能是否实际可用。只有独立子任务确实适合并行、且客户端及用户约定允许时，才由主会话派发；保持主会话的模型与授权范围。

## 客户文档

需要客户方案或报告时，按[安全文档目录](references/customer-delivery.md)选用专项模板。单独安装时可沿用本地复核记录形成文字稿。若已安装数通入口，可复用其中的文档工具并选择安全范围，不重复派发同一问题。按已批准的对象、材料和分发范围记录依据及剩余风险，技术资料默认无价。

按交付目标选文档，普通问答直接回答。主会话将各专家获准使用的结构化结果按同一项目编号和版本汇总，按数通入口的 `references/proposal-delivery.md` 用 `--records` 生成评审稿，核对需求编号、数量、点位和证据，分开交付资料、源文件与内部记录。缺资料保留待核状态，严禁代签或自动放行。

## 执行边界

优先使用获准的本地材料和离线校验。需要华为官方核参时，先确认用户选定的浏览器、目标和授权；登录、验证码和条款由账号本人在官方界面处理。防护验收使用已获准的历史记录、现有快照和正常业务观测数据。输出设计草稿、证据、风险和待核项，实际配置、引流、封禁、隔离和其他生产变更由授权人员决定及实施。
