# 华为网络 Stack

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

`huawei-network-stack` 是八个华为网络技能的统一入口。你可以直接描述问题或附上已获准使用的资料。能判断时，入口直接选用已安装的技能。问题确实缺少会改变路线的信息时，它会先问最关键的一到三个问题。园区、有线和无线同时涉及的任务可以共用同一份需求，并在各技能之间交接结果。

## 如何使用

整组由入口和下面八项能力组成。每项能力保留自己的用法、脚本和指南。建议用入口处理范围不清或跨阶段的任务，已知是单项任务时也可以直接点名。

| 任务 | 建议的技能 |
| --- | --- |
| 查华为设备、光模块、PoE、版本或兼容性 | `huawei-datacom-advisor` |
| 做园区接入、上联、供电与设备清单 | `huawei-campus-network-planning` |
| 审查楼层图、规划 AP、仿真或核对热力图 | `huawei-wlan-planner` |
| 设计 IP DCN | `huawei-dcn-network-planning` |
| 设计 FTTO 全光园区 | `huawei-ftto-network-planning` |
| 设计总部和分支的 SD-WAN | `huawei-sdwan-network-planning` |
| 转换配置或复核割接差异 | `huawei-config-translation` |
| 准备巡检、工程质检或解读已有报告 | `huawei-network-inspection` |

在审查过对应版本后，可以从完整的本地副本安装，也可以在对应改动进入默认分支后通过仓库地址选择整组技能。命令会让你选择安装位置和客户端。安装完成后检查技能列表，确认出现了下方九个名称。[Skills CLI 文档](https://github.com/vercel-labs/skills)

```sh
npx skills add cecewu3/cece-agent-skills --skill huawei-network-stack huawei-datacom-advisor huawei-campus-network-planning huawei-wlan-planner huawei-dcn-network-planning huawei-ftto-network-planning huawei-sdwan-network-planning huawei-config-translation huawei-network-inspection
```

在尚未发布的本地预览中，将命令中的仓库地址换成已审查的本地仓库路径。用网页客户端时，解开 Stack 外层 ZIP，按客户端的方式逐个导入其中的单技能 ZIP。手动安装时复制完整的技能目录。支持 Agent Skills 加载的客户端可直接说「用 `huawei-network-stack` 帮我看看这份需求」。

WLAN Planner 保留了原包里的合成 DWG 和 XLS 自检样本。受控安装的文本扫描会将它们列为覆盖缺口并暂停该包。已安装且审查过的 WLAN Planner 可以继续参与 Stack 的调度。

在线规划、WLAN 仿真和报告导出使用各技能自己的官方工具及权限。只有入口或只能聊天时，也能得到所选路线、当前能做的检查及还缺的资料。

### 子 Agent 怎么分工和选模型

直接描述问题并提供材料即可。主会话会判断哪些步骤值得并行，必要时派给子 Agent，并负责核对结果。默认优先沿用主会话的模型。客户端无法派发时，主会话继续处理能力范围内的步骤，并说明缺口。

只有明确发现当前模型不适合某个子任务时，才考虑给那一步换模型。例如，当前模型只能读文字，而无线审核必须看热力图中的标注。需要你选择替代模型、确认费用或授权新的数据范围时，主会话才会询问。缺少图纸或账号权限时，会指出需要补的资料或权限。

## 使用案例

```text
用 huawei-network-stack 帮我评估这栋教学楼的网络。两层，每层预计 3 台 AP，每台按交换机侧预留 20 W。每层有一台交换机，可分给 AP 的 PoE 预算为 80 W。本次只做离线草案，没有楼层尺寸、墙体资料或仿真数据。请判断要走哪些技能，并列出布点和供电的下一步。
```

这个问题已经足够选园区与 WLAN 两项。供电预算和无线资料盘点可分别处理，派给子 Agent 时默认沿用主会话模型。每层应先预留 3 个 PoE 口和 60 W，预算还剩 20 W。全楼暂计 6 个口和 120 W。无线部分列出影响布点的缺项，覆盖和容量结论等有图纸、测量或仿真数据后再核实。AP 型号、数量或位置变化时，更新园区接入和设备清单。

```text
用 huawei-network-stack 看一下这份园区改造资料。当前还没决定要做规划、翻译配置还是巡检，请先看我给的目录清单和摘录。能判断的先做，只有会改变路线的地方再问我。
```

合理的结果是先说已有材料能支持哪一项工作。如果材料里同时有旧配置和巡检报告，但看不出最终要交付什么，入口应补问是要迁移前的差异清单，还是巡检整改报告。已经明确只需查一款设备参数时，可以直接调用数通查询。
