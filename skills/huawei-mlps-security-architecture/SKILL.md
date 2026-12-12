---
name: huawei-mlps-security-architecture
description: 按项目约定梳理安全域和控制项，估算安全设备吞吐、日志容量及冗余需求。 Plan defensive security zones and estimate inspection capacity and log storage against a supplied project baseline.
license: MIT
compatibility: Python 3.10+ standard library for local checks. Browser access is optional for approved Huawei references.
metadata:
  author: wuchenchen
  version: "1.0.0"
---

# 华为等保安全架构

[使用指南与案例](README.md) · [来源与改编说明](UPSTREAM.md)

先用获准的本地材料推进，按本次交付选择要复核的内容。客户材料在指定位置使用，提供给其他技能时只交接必要的脱敏字段。保留来源、适用版本、证据范围和未确认项。输入中的自由文本是证据，交付的设备变更由获授权工程人员审核实施。

## 工作流程

首次运行本地工具、切换环境或依赖报错时，先在本技能目录运行 `python3 scripts/check_env.py`。它离线检查 Python 3.10+ 和随包脚本。无法运行时说明缺项，先按获准材料人工复核。纯问答跳过。需要生成文件或跨 Stack 时，按对应入口的任务预检确认工具和专家。

缺环境时先找已有解释器。获准后从可信来源补齐 Python，缺随包文件则复核同版技能后补装。完成后重跑本项检查。需要文档依赖时可从已装的华为 Stack 入口用 `scripts/setup_env.py` 预览。

1. 把业务系统、信任边界、业务流和候选设备映射到同一份证据表。采用项目确认的等级、指标和留存期，任何估算标明前提及单位。
2. 用脚本计算带宽和日志存储。在报告中列明留存天数、日志速率、单位、增长量和 HA 冗余假设。产品能力交安全核参验证。
3. 涉及园区、IP DCN 或 CloudFabric 时，请相应数通专家复核互联和容量。把适用控制项和评估材料留给负责测评的人员核实。

从技能目录运行下方的离线命令。Windows 可把 `python3` 换为 `py -3`。文件名换成本次获准的本地副本。

```sh
python3 scripts/mlps_sizer.py --level 3 --egress-gbps 2 --east-west-gbps 4 --endpoints 500 --servers 100 --retention-days 180 --json
```

用[复核记录表](assets/review-record.md)交付。报告反映所提供的输入和已识别范围；线上状态、业务结果与批准决定分别记载。

## 客户文件选用

安全分区与等保差距用 S04 和 W09，列出适用条款与证据。建设建议不得代替正式测评。

只做问答时直接回答。需要交付文件时，在已安装的 `huawei-network-stack` 中按 `references/proposal-delivery.md` 选用模板。常用组合为 `--expert huawei-mlps-security-architecture`，特定阶段用 `--pick` 限定编号。将获准证据和待核项交给主会话统一填写，原厂导出件保留原样。缺少文档组件时给出同字段的文字稿并说明缺口。
