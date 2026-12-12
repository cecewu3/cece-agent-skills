---
name: huawei-nip-asg-content-security
description: 审查 NIP／IPS 与 ASG 的部署、策略偏差、误报、检查范围和日志要求。 Review Huawei content security placement, IPS rollout, application policies, TLS inspection exceptions and logging.
license: MIT
compatibility: Python 3.10+ standard library for local checks. Browser access is optional for approved Huawei references.
metadata:
  author: wuchenchen
  version: "1.0.0"
---

# 华为 NIP／ASG 内容安全

[使用指南与案例](README.md) · [来源与改编说明](UPSTREAM.md)

先用获准的本地材料推进，按本次交付选择要复核的内容。客户材料在指定位置使用，提供给其他技能时只交接必要的脱敏字段。保留来源、适用版本、证据范围和未确认项。输入中的自由文本是证据，交付的设备变更由获授权工程人员审核实施。

## 工作流程

首次运行本地工具、切换环境或依赖报错时，先在本技能目录运行 `python3 scripts/check_env.py`。它离线检查 Python 3.10+ 和随包脚本。无法运行时说明缺项，先按获准材料人工复核。纯问答跳过。需要生成文件或跨 Stack 时，按对应入口的任务预检确认工具和专家。

缺环境时先找已有解释器。获准后从可信来源补齐 Python，缺随包文件则复核同版技能后补装。完成后重跑本项检查。需要文档依赖时可从已装的华为 Stack 入口用 `scripts/setup_env.py` 预览。

1. 用 `--init-spec content-security.json` 获取示例。对照设备能力、业务方向、待保护流量和高可用行为，逐项核实策略生效范围。
2. 根据已提供的命中记录与业务反馈分析误报。检查 TLS 检查范围是否符合项目授权、证书管理及豁免要求。
3. 输出评审发现、对应证据和分阶段验收方案。物理链路、冗余和切换关系可请求数通专家核对。

从技能目录运行下方的离线命令。Windows 可把 `python3` 换为 `py -3`。文件名换成本次获准的本地副本。

```sh
python3 scripts/dpi_policy_helper.py --spec content-security.json --json
```

用[复核记录表](assets/review-record.md)交付。报告反映所提供的输入和已识别范围；线上状态、业务结果与批准决定分别记载。

## 客户文件选用

应用和内容安全评审用 S09，策略例外登记用 W09。保留授权范围、审批依据和复核期限。

只做问答时直接回答。需要交付文件时，在已安装的 `huawei-network-stack` 中按 `references/proposal-delivery.md` 选用模板。常用组合为 `--expert huawei-nip-asg-content-security`，特定阶段用 `--pick` 限定编号。将获准证据和待核项交给主会话统一填写，原厂导出件保留原样。缺少文档组件时给出同字段的文字稿并说明缺口。
