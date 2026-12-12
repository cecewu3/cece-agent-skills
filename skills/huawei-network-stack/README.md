# 华为网络 Stack

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

`huawei-network-stack` 是 19 个华为企业网专家技能的统一入口，覆盖从售前、规划、配置到变更、验收与运维。直接描述问题或附上已获准使用的资料即可。它会选中当前阶段能用的技能，在交付目标会影响路线时集中补问一到三个问题。同一项目可以从现有材料所在的阶段开始。[Stack 关系图](https://github.com/cecewu3/cece-agent-skills#huawei-stack-flow)

## 如何使用

安装后可说「检查当前华为 Stack 的本地环境」。有终端时，在本技能根目录运行 `python3 scripts/check_env.py --inventory --mode detect`，查看两套 Stack 的文件和浏览器命令。首次使用只检查当前任务需要的工具。[按任务预检、缺项处理和缓存](references/preflight.md)

如有缺项，可说「只补齐这次交付所需的环境，先给我看安装计划」。例如 `python3 scripts/setup_env.py --task word --task excel` 会预览文档和台账依赖。确认方案后才能安装，完成后自动复检。[部署选项和替代方式](references/deployment.md)

每项能力保留各自的用法、脚本和指南。范围不清或跨阶段时可点名总入口，已知技能时也可以直接调用。

| 工程阶段 | 对应工作方式 |
| --- | --- |
| 售前核参与配单审核 | 一款型号查 `huawei-datacom-advisor`。有 BOQ 时先用 `huawei-boq-review` 找疑点，再核实具体料号、容量和兼容条件。 |
| 方案规划与 LLD | 园区用 `huawei-campus-network-planning`，无线用 `huawei-wlan-planner`。传统 IP DCN 用 `huawei-dcn-network-planning`，EVPN-VXLAN、CloudFabric 或 RoCEv2 用 `huawei-cloudfabric-dcn-planning`。全光与分支场景分别用 `huawei-ftto-network-planning`、`huawei-sdwan-network-planning`。 |
| 地址规划与图纸 | 用 `huawei-ip-planning` 规划地址和 VLAN，接入 LLD 校验。由 `huawei-network-topology` 将端口清单或 W06 竣工记录画成 draw.io 和 SVG。 |
| 迁移翻译与配置生成 | 旧配置走 `huawei-config-translation`，改过的 LLD 表走 `huawei-lld-to-config`。拟上线前将配置草稿和设备版本交给安全审计。 |
| 安全审计、割接与升级 | `huawei-config-security-audit` 复核候选配置。版本升级由 `huawei-device-upgrade` 核对就绪条件。变更前后证据交给 `huawei-cutover-and-diff`，输出供工程人员决定的放行、暂停或回退建议。 |
| 验收巡检与运维 | 获准补采或脱敏归档用 `huawei-netops-collector`。验收或维保材料交 `huawei-network-inspection`，故障日志交 `huawei-network-troubleshooting`，NCE 导出或授权只读查询交 `huawei-nce-api-ops`。 |

**整组安装。** 从所选 Release 的 Assets 下载标有当前客户端名称的华为网络 Stack 包，解压后按客户端的方式加载 `huawei/`。每个包都带同一版调度入口和 19 个专家技能。试用 PR 时，从相应 Actions 运行下载 `huawei-stack-plugins`，解开外层压缩包，再取其中一个客户端包。具体步骤见[仓库安装指南](https://github.com/cecewu3/cece-agent-skills/blob/main/INSTALL.md#huawei-plugins)。

**按技能安装。** 也可以从已审查的版本或本地副本按名称安装。下面的命令一次选择全部 20 项；只需其中几项时保留对应名称。[Skills CLI 文档](https://github.com/vercel-labs/skills)

```sh
npx skills add cecewu3/cece-agent-skills --skill huawei-network-stack huawei-datacom-advisor huawei-boq-review huawei-campus-network-planning huawei-ip-planning huawei-network-topology huawei-wlan-planner huawei-dcn-network-planning huawei-cloudfabric-dcn-planning huawei-ftto-network-planning huawei-sdwan-network-planning huawei-config-translation huawei-lld-to-config huawei-config-security-audit huawei-cutover-and-diff huawei-device-upgrade huawei-netops-collector huawei-network-inspection huawei-network-troubleshooting huawei-nce-api-ops
```

在尚未发布的本地预览中，将命令中的仓库地址换成已审查的本地仓库路径。网页端若只接受单技能 ZIP，逐个导入所选技能的同名 ZIP。`huawei-network-stack.zip` 只包含调度入口。手动安装时复制完整的技能目录。支持 Agent Skills 加载的客户端可直接说「用 `huawei-network-stack` 帮我看看这份需求」。

WLAN Planner 保留了原包里的合成 DWG 和 XLS 自检样本。受控安装的文本扫描会将它们列为覆盖缺口并暂停该包。已安装且审查过的 WLAN Planner 可以继续参与 Stack 的调度。

### 选择浏览器方式

安装完成后，在对话中输入「使用 `huawei-network-stack` 配置浏览器方式」，或在已审查的 Stack 技能目录运行 `python3 scripts/setup_browser.py`。Windows 可用 `py -3 scripts/setup_browser.py`。可选 `ego-browser`、客户端获准的浏览器、人工操作或仅离线。插件、`npx` 和网页导入由客户端完成，安装后运行这一步即可；也可以在首次在线任务时选择。 [浏览器设置与平台说明](references/browser-setup.md)

### 子 Agent 怎么分工和选模型

直接描述问题并提供材料即可。主会话会判断哪些步骤值得并行，必要时派给子 Agent，并负责核对结果。默认优先沿用主会话的模型。客户端无法派发时，主会话继续处理能力范围内的步骤，并说明缺口。

只有明确发现当前模型不适合某个子任务时，才考虑给那一步换模型。例如，当前模型只能读文字，而无线审核必须看热力图中的标注。需要你选择替代模型、确认费用或授权新的数据范围时，主会话才会询问。缺少图纸或账号权限时，会指出需要补的资料或权限。

### 和华为安全 Stack 协作

例如园区访客 Wi‑Fi 的 AP、供电和 VLAN 由数通专家核查，认证策略和认证失败行为交给 `huawei-nac-zerotrust-security`。装有两套 Stack 时，可直接调用对方专家；只装了数通侧时，也能先交付现有材料支持的部分。[安全专项交接](references/security-handoff.md)

## 使用案例

**小型办公室。** 有 28 个有线点位、5 台 AP、3 路监控，预留 20% 端口。先让园区专家比较单核心和冗余架构，再按实际需求选择地址规划或拓扑绘制。

**多楼栋改造。** 请用 `huawei-network-stack` 对照现网资产和图纸，核对楼间上联、单核心故障和两条链路同管道的影响。列出可利旧、待核与新增数量，生成待实测的验收用例。

```text
用 huawei-network-stack 帮我评估这栋教学楼的网络。两层，每层预计 3 台 AP，每台按交换机侧预留 20 W。每层有一台交换机，可分给 AP 的 PoE 预算为 80 W。本次只做离线草案，没有楼层尺寸、墙体资料或仿真数据。请判断要走哪些技能，并列出布点和供电的下一步。
```

这个问题已经足够选园区与 WLAN 两项。供电预算和无线资料盘点可分别处理，派给子 Agent 时默认沿用主会话模型。每层应先预留 3 个 PoE 口和 60 W，预算还剩 20 W。全楼暂计 6 个口和 120 W。无线部分列出影响布点的缺项，覆盖和容量结论等有图纸、测量或仿真数据后再核实。AP 型号、数量或位置变化时，更新园区接入和设备清单。

仓库中有配套的合成 AP 和预算表。命令从仓库根目录执行。输出可交给园区核对交换机容量，也可用 BOQ 审查脚本的 `--ap-handoff` 对照站点和型号数量。 [AP 明细与字段说明](https://github.com/cecewu3/cece-agent-skills/blob/main/skills/huawei-wlan-planner/references/ap-handoff.md)

```bash
python3 skills/huawei-wlan-planner/scripts/ap_handoff.py skills/huawei-wlan-planner/assets/ap-handoff-example.csv --budgets skills/huawei-wlan-planner/assets/poe-budget-example.csv
```

同一个教学楼还可以用来演练施工和验收交接。二楼有一台 AP 改接同一台交换机的另一端口，按实际端口回填竣工 LLD，重新核对接入和 PoE。关键教学业务的实测缺项保留待验。巡检后则用相同的项目和设备代号记录整改与复验。[工程交接与验收样例](references/lifecycle-handoff.md) · [整改复验示例](assets/remediation-example.csv)

```text
用 huawei-network-stack 看一下这份园区改造资料。当前还没决定要做规划、翻译配置还是巡检，请先看我给的目录清单和摘录。能判断的先做，只有会改变路线的地方再问我。
```

合理的结果是先说已有材料能支持哪一项工作。如果材料里同时有旧配置和巡检报告，但看不出最终要交付什么，入口应补问是要迁移前的差异清单，还是巡检整改报告。已经明确只需查一款设备参数时，可以直接调用数通查询。

```text
用 huawei-network-stack 检查这份修改过的园区 LLD，准备两台设备的配置草稿和割接核对表。本次只做离线复核。已有变更前快照，尚未收齐变更后的业务验证。
```

入口应先校验 LLD，再将草稿交给配置安全审计，并从变更前证据整理割接检查表。有前后快照时，交换机即使在两批文件里的编号不同，也应按采集清单中的同一设备代号配对。报告要指出尚缺快照、清单或业务验证的范围，保留暂停建议，直到项目工程人员核对证据并决定是否放行。

## 客户交付模板

[选择场景及本地制作](references/proposal-delivery.md) · [全部模板与使用案例](references/proposal-catalog.md)

包含 42 种 Word 模板、12 本工作簿和 5 份空白 CSV 的本地生成工具。为减小安装体积，按需生成 DOCX、DOTX 和 PDF。可用 `--expert` 选择 27 个专家的常用组合。非匿名场景下使用 `--records` 读取专家记录，自动填写报告和台账。A05 通过 `--project` 单独核算。安装脚本不会自动运行生成器。Word 使用原生表格，拓扑源图可用 draw.io 编辑。行业可选教育、医疗、制造、酒店、办公园区和通用。

> 用 huawei-network-stack 做一份办公园区割接与验收资料包，按 B04、B06、C02、W05 取模板，保留业务验收证据栏。已有官方 LLD 另交。
