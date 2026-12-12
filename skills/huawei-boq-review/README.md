# 华为网络 BOQ 配单审查

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

基于 [Agent Skills 规范](https://agentskills.io/specification) 编写的**华为数通/光网络 BOQ 配单完整性与合规审查 Skill**。通过纯标准库 Python 解析华为 UniSTAR SCT 或渠道报价导出的 `.xlsx` / `.csv` 配单表，自动排查框式板卡/电源/风扇漏配、光模块数量不对称、AP/防火墙 License 遗漏、HA 单点风险与重复物料，并生成供 **`huawei-datacom-advisor`** 进行官方 Info-Finder 实查的核验队列。

---

### 目录结构

```text
huawei-boq-review/
├── SKILL.md                                     # Agent 技能主规范（YAML frontmatter + 4 阶段审查与联动流程）
├── UPSTREAM.md                                  # 来源与改编说明
├── LICENSE                                      # 包内许可
├── README.md                                    # 人类阅读版安装与使用说明
├── scripts/
│   ├── check_env.py                             # 零依赖 Python 本地环境与 BOQ 文件预检脚本
│   └── review_boq.py                            # 零依赖 Python .xlsx/.csv BOQ 解析器、结构化审计引擎与核验队列生成器
├── references/
│   ├── boq-audit-checklist.md                   # 华为 SCT BOQ 8 大维度完整性审核清单
│   └── advisor-handoff-workflow.md              # 联动 huawei-datacom-advisor 进行 Info-Finder 官参实查的接力规范
└── assets/
    ├── boq-intake-template.md                   # Phase 0 轻量配单背景采集表
    └── boq-review-report-template.md            # 交付物模板：《华为网络 BOQ 配单完整性与风险审核报告》
```

---

## 如何使用

首次用本地工具或切换环境时，在技能目录运行 `python3 scripts/check_env.py`。纯问答可跳过。没有终端或 Python 时标明未检测，先做人工复核。

保留完整技能目录。在对话中点名 `huawei-boq-review`，给出获准本地读取的配单、工作表与冗余要求；也可粘贴脱敏物料行，由人工按[八项检查表](references/boq-audit-checklist.md)审阅。客户名称、站点、折扣和价格保留在获准环境。在线核验只使用获准查询的公共型号、编码和版本。

以下命令从技能目录执行，需要 Python 3.8+ 标准库，Windows 可将 `python3` 改为 `py` 或 `python`。

### 本地预检

```bash
python3 scripts/check_env.py --boq "example-boq.xlsx"
```

---

### 独立使用内置 BOQ 审查脚本

文件上限为 32 MiB，读取的单个 XML 上限为 8 MiB，合计最多 32 MiB，展开后最多 50 万个单元格。超限时可从原件另存获准的工作表或列为 UTF-8 CSV。脚本按可识别物料行产生线索；套包、单板配比、服务等级与价格需要独立核实。

支持直接解析 `.xlsx`（纯标准库 `zipfile` + XML，无需安装 `openpyxl`/`pandas`）与 `.csv`：

```bash
# 根据物料表头分类汇总并输出 Markdown 审核报告
python3 scripts/review_boq.py "example-boq.xlsx" -o boq_audit.md

# 指定工作表名称并输出 JSON（便于二次处理）
python3 scripts/review_boq.py "example-boq.xlsx" \
  --sheet "BOQ" --scenario campus --json
```

### 和 WLAN 规划交接

在配单中用 `Site`（或 `站点`）列填与无线设计一致的站点，使用可核对的 AP 型号。脚本按站点提示供电路径缺项，单口标准与整机预算由园区设计和官方规格核实。收到 `huawei-wlan-planner` 的 `ap_handoff.py` 生成的 JSON 时，可按站点和型号对照设计数量。对照结果需要结合利旧、采购和备件范围处理。

```bash
python3 scripts/review_boq.py example-boq.xlsx --scenario campus --ap-handoff ap-handoff.json
```

---

### 8 大审查维度

1. **框式设备硬件完整性**：主控板（MPU）、交换网板（SFU）、业务板/PON 板（LPU）、双电源冗余与风扇框；
2. **光模块与线缆匹配**：各速率（GE/10GE/25GE/40GE/100GE/400GE）汇总、奇数光模块告警、单/多模光纤匹配提醒；
3. **License 与订阅合规**：无线 AP 管理 License、USG 防火墙 IPS/AV/URL 特征库订阅、NCE 控制器纳管授权；
4. **高可用（HA）冗余核查**：核心交换机/出口防火墙单机风险提示；
5. **PoE 与机柜功耗散热核验队列**：自动汇总需在 `huawei-datacom-advisor` 实查的型号与光模块 BOM；
6. **FTTO / 全光专项完整性**：OLT、PON 板、分光器、ONU 配套核查；
7. **生命周期（EOM/EOS）风险预警**：自动生成 EoX 核查清单，严禁编造停产日期；
8. **配单数据质量**：8 位华为 BOM 编码规范、重复行合并提醒、0、负数、非整数等数量异常提示。

指定 `-o` 时请给新的文件名，已有目标文件会受到保护。

### 利旧核算

```sh
python3 scripts/reuse.py assets/reuse-demand.csv assets/reuse-assets.csv --out procurement-review
```

复制[需求表](assets/reuse-demand.csv)和[资产表](assets/reuse-assets.csv)到项目目录。按唯一站点和 SKU 填写需求总量、可选同币种同税制单价，每件资产用唯一代号。只有经授权人员确认兼容、状态、许可、维保和部署位置且 `decision=approved` 并附 `evidence` 的同站同料号设备才能抵扣。需替换用 `replace`，未决用 `pending`，无证据自动归待核。依据编号仍需人工验证。

`purchase.csv` 给出抵扣、富余、采购量和有价格依据的估算，`decisions.csv` 保留资产与范围标记。采购量为需求总量减可抵扣数量，最低为零，替换项不重复加购。两份文件均为内部审核资料。示例办公楼需求 4 台，仅 1 台符合抵扣条件，需采购 3 台。

## 使用案例

```text
使用 huawei-boq-review 离线审核下面的合成 CSV。设备标识为教学示例。
BOM,Model,Description,Qty
DEMO0001,Lab-Switch,PoE 交换机,1
DEMO0002,AP1000,无线AP,6
DEMO0003,Lab-SFP,10G 光模块,3
输出分类件数、待复核项和依据。区分对端或备件、AP 管理许可和 PoE 预算等尚需核实的事项。
```

分别核对 1 台交换机、6 个 AP、3 个光模块。奇数模块数量提示补查对端与备件。许可及可用功率需结合套包和型号确认。
