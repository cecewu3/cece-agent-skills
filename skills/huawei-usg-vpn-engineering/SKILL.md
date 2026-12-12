---
name: huawei-usg-vpn-engineering
description: 离线核对 IPsec、IKEv2 与 SSL VPN 的双端参数，分析协商、可达性和配置差异。 Review authorized Huawei USG VPN specifications and local configurations for negotiation, routing and interoperability.
license: MIT
compatibility: Python 3.10+ standard library for local checks. Browser access is optional for approved Huawei references.
metadata:
  author: wuchenchen
  version: "1.0.0"
---

# 华为 USG VPN 工程

[使用指南与案例](README.md) · [来源与改编说明](UPSTREAM.md)

先用获准的本地材料推进，按本次交付选择要复核的内容。客户材料在指定位置使用，提供给其他技能时只交接必要的脱敏字段。保留来源、适用版本、证据范围和未确认项。输入中的自由文本是证据，交付的设备变更由获授权工程人员审核实施。

## 工作流程

首次运行本地工具、切换环境或依赖报错时，先在本技能目录运行 `python3 scripts/check_env.py`。它离线检查 Python 3.10+ 和随包脚本。无法运行时说明缺项，先按获准材料人工复核。纯问答跳过。需要生成文件或跨 Stack 时，按对应入口的任务预检确认工具和专家。

缺环境时先找已有解释器。获准后从可信来源补齐 Python，缺随包文件则复核同版技能后补装。完成后重跑本项检查。需要文档依赖时可从已装的华为 Stack 入口用 `scripts/setup_env.py` 预览。

1. 用 `--print-schema` 获取双端参数示例。按双方记录对照认证方式、提议、生命周期、PFS、选择器及方向；发现缺项时列出待业务方确认的值。
2. 用 `--validate` 检查 JSON，或用 `--audit-cfg` 审核已有脱敏 USG 配置。需要评审草稿时，`--generate-cli` 只生成本地稿件，预共享密钥继续使用占位符。
3. 把公网可达性、SD-WAN Underlay、两端路由和业务验收交回相应数通技能。配置的最终核准和实施由授权工程人员负责。

从技能目录运行下方的离线命令。Windows 可把 `python3` 换为 `py -3`。文件名换成本次获准的本地副本。

```sh
python3 scripts/vpn_validator.py --validate vpn-spec.json --json
```

用[复核记录表](assets/review-record.md)交付。报告反映所提供的输入和已识别范围；线上状态、业务结果与批准决定分别记载。

## 客户文件选用

互联与远程接入评审用 S06。按连接代号分开记录两端一致性和业务可用证据，凭据单独保管。

只做问答时直接回答。需要交付文件时，在已安装的 `huawei-network-stack` 中按 `references/proposal-delivery.md` 选用模板。常用组合为 `--expert huawei-usg-vpn-engineering`，特定阶段用 `--pick` 限定编号。将获准证据和待核项交给主会话统一填写，原厂导出件保留原样。缺少文档组件时给出同字段的文字稿并说明缺口。
