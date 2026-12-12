---
name: huawei-usg-nat-routing-ha
description: 复核 Huawei USG 的 NAT、PBR、多出口路径、HRP 对称性和虚拟系统边界。 Review local Huawei USG configurations for NAT, policy routing, dual uplinks, HRP and virtual system boundaries.
license: MIT
compatibility: Python 3.10+ standard library for local checks. Browser access is optional for approved Huawei references.
metadata:
  author: wuchenchen
  version: "1.0.0"
---

# 华为 USG NAT、选路与高可用

[使用指南与案例](README.md) · [来源与改编说明](UPSTREAM.md)

先用获准的本地材料推进，按本次交付选择要复核的内容。客户材料在指定位置使用，提供给其他技能时只交接必要的脱敏字段。保留来源、适用版本、证据范围和未确认项。输入中的自由文本是证据，交付的设备变更由获授权工程人员审核实施。

## 工作流程

首次运行本地工具、切换环境或依赖报错时，先在本技能目录运行 `python3 scripts/check_env.py`。它离线检查 Python 3.10+ 和随包脚本。无法运行时说明缺项，先按获准材料人工复核。纯问答跳过。需要生成文件或跨 Stack 时，按对应入口的任务预检确认工具和专家。

缺环境时先找已有解释器。获准后从可信来源补齐 Python，缺随包文件则复核同版技能后补装。完成后重跑本项检查。需要文档依赖时可从已装的华为 Stack 入口用 `scripts/setup_env.py` 预览。

1. 分别复核入向、转换前后和回程的地址及接口，从已有证据确认策略路由、NAT、安全策略和 HRP 的适用范围。
2. 传入结对配置做离线对照。结论注明哪个方向有证据、哪个方向需要补查，并核对每项结论所适用的平台和版本。
3. 涉及园区上联、数据中心互联、分支 Underlay 或割接快照时，按影响范围调用对应数通专家并回收证据。

从技能目录运行下方的离线命令。Windows 可把 `python3` 换为 `py -3`。文件名换成本次获准的本地副本。

```sh
python3 scripts/usg_flow_checker.py primary.cfg --peer standby.cfg
```

用[复核记录表](assets/review-record.md)交付。报告反映所提供的输入和已识别范围；线上状态、业务结果与批准决定分别记载。

## 客户文件选用

出口与可靠性评审用 S07。列明业务代号、主备路径及已观察到的业务影响。

只做问答时直接回答。需要交付文件时，在已安装的 `huawei-network-stack` 中按 `references/proposal-delivery.md` 选用模板。常用组合为 `--expert huawei-usg-nat-routing-ha`，特定阶段用 `--pick` 限定编号。将获准证据和待核项交给主会话统一填写，原厂导出件保留原样。缺少文档组件时给出同字段的文字稿并说明缺口。
