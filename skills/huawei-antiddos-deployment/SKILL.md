---
name: huawei-antiddos-deployment
description: 离线复核防护拓扑、清洗容量、引流与回注、路由传播范围和回退证据。 Review Huawei AntiDDoS deployment designs and existing evidence for traffic diversion, reinjection, capacity and failback.
license: MIT
compatibility: Python 3.10+ standard library for local checks. Browser access is optional for approved Huawei references.
metadata:
  author: wuchenchen
  version: "1.0.0"
---

# 华为 AntiDDoS 防护方案

[使用指南与案例](README.md) · [来源与改编说明](UPSTREAM.md)

先用获准的本地材料推进，按本次交付选择要复核的内容。客户材料在指定位置使用，提供给其他技能时只交接必要的脱敏字段。保留来源、适用版本、证据范围和未确认项。输入中的自由文本是证据，交付的设备变更由获授权工程人员审核实施。

## 工作流程

首次运行本地工具、切换环境或依赖报错时，先在本技能目录运行 `python3 scripts/check_env.py`。它离线检查 Python 3.10+ 和随包脚本。无法运行时说明缺项，先按获准材料人工复核。纯问答跳过。需要生成文件或跨 Stack 时，按对应入口的任务预检确认工具和专家。

缺环境时先找已有解释器。获准后从可信来源补齐 Python，缺随包文件则复核同版技能后补装。完成后重跑本项检查。需要文档依赖时可从已装的华为 Stack 入口用 `scripts/setup_env.py` 预览。

1. 用 `--init-spec antiddos-design.json` 获取示例字段。区分直路和旁路，核对采集点、保护范围、上联容量和不对称路径。
2. 检查引流是否进入预期范围、回注路径是否独立、恢复时是否有残留路由。使用已获准的配置摘录、快照和正常业务观测记录。
3. 按已有告警回顾检测、清洗、恢复时序与误封；做桌面演练和证据核对。容量规格交安全核参，跨设备路由对照交数通。

从技能目录运行下方的离线命令。Windows 可把 `python3` 换为 `py -3`。文件名换成本次获准的本地副本。

```sh
python3 scripts/antiddos_check.py --spec antiddos-design.json --json
```

用[复核记录表](assets/review-record.md)交付。报告反映所提供的输入和已识别范围；线上状态、业务结果与批准决定分别记载。

## 客户文件选用

防护容量评审用 S08。依据合同与历史观测列出服务范围、约束和恢复责任。

只做问答时直接回答。需要交付文件时，在已安装的 `huawei-network-stack` 中按 `references/proposal-delivery.md` 选用模板。常用组合为 `--expert huawei-antiddos-deployment`，特定阶段用 `--pick` 限定编号。将获准证据和待核项交给主会话统一填写，原厂导出件保留原样。缺少文档组件时给出同字段的文字稿并说明缺口。
