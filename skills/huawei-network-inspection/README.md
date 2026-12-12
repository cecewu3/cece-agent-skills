# huawei-network-inspection

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

基于 [Agent Skills 规范](https://agentskills.io/specification) 编写的**华为企业网络巡检与工程质量检查双模式 Skill**，统一对接华为 O3 社区两大官方云化工具：

- **模式 A — 日常/维保网络巡检**：对接 **企业网络巡检**（`GT2021113008` / NetCareCloud 智能维护中心），覆盖数通、光传送、PTN、接入、存储、计算、智能协作 8 大产品线，输出**网络巡检报告（Word/Excel）**、**设备资产评估报告（含维保/EOS）**与**网元风险清单**。
- **模式 B — 项目验收工程质检**：对接 **工程质量检查@eN Master**（`GT202312050001` 及 AskO3 质检助手），覆盖交付验收期**软件质检**（`eDesk Pro` `.nic`）与**硬件质检**（机柜机架/挂墙/室内 AP/室外 AP 四场景拍照与 A/B/C 级检查项），支持输出软/硬件质检报告及回传 **EIDSP**。

全流程串联 **本地环境与采集包预检 → Phase 0 需求/合规访谈门禁 → Phase 1 本地采集 SOP → Phase 2–3 `ego-browser` 云端执行与导出 → Phase 4 AI 报告深度解读**，最终交付客户可读版**《网络巡检 / 工程质检整改摘要》**。

已有报告可直接在本地解读。指定允许读取的工作簿、章节或脱敏摘录，以及交付对象即可，无需 O3 账号。本地采集预检与云端上传可以分别进行。

---

### 目录结构

```text
huawei-network-inspection/
├── SKILL.md                                        # Agent 技能主规范（YAML frontmatter + 双模式路由与端到端流程）
├── README.md                                       # 人类阅读版安装与使用说明
├── scripts/
│   └── check_env.py                                # 零依赖 Python 预检脚本（环境 + 本地 .nic/.zip 采集包完整性预检）
├── references/
│   ├── collection-sop-and-formats.md               # Phase 1 采集工具适配矩阵、eDesk Pro/ON Toolkit/离线 CLI SOP 与脱敏规范
│   ├── o3-workflows-and-pitfalls.md                # 模式 A / 模式 B 实测操作流、ego-browser 避坑表与全部官方 FAQ 排障速查
│   └── report-analysis-and-deliverables.md         # Phase 4 报告本地解析、AI 四维解读口径、EOS/补丁边界与归档规范
└── assets/
    ├── inspection-intake-template.md               # Phase 0 前置需求与合规采集表
    ├── remediation-summary-template.md             # Phase 4 客户可读版《网络巡检 / 工程质检整改摘要》模板
    └── remediation-ledger.csv                      # 巡检和排障共用的复验记录表头
```

---

## 如何使用

首次用本地工具或切换环境时，在技能目录运行 `python3 scripts/check_env.py --offline`。纯问答可跳过。没有终端或 Python 时标明未检测，先做人工复核。只有选用 Ego Lite 时才改用 `--skip-network` 检查版本。仅在获准检查华为站点连通性时才省略这两个参数。

告诉 Agent 要解读已有报告、准备采集包，还是进行获准的 O3 巡检或交付验收。核对现有授权，缺失的必要信息再问。使用与客户项目相符的地区、站点和账号；缺少在线能力时给出本地已完成的检查和下一步人工操作。

### 安装与部署

#### 1. 解压安装
审核通过且选择安装时，将技能复制到客户端认可的技能目录，保持文件夹名 `huawei-network-inspection` 与 `SKILL.md` 一致。下列为支持 `~/.agents/skills/` 及 `unzip` 的系统示例，其他系统可在文件管理器中完成同一操作：

```bash
unzip huawei-network-inspection.zip -d ~/.agents/skills/
```

如 Claude Code / Codex 等客户端配置了独立目录，且用户选择共享同一份已审文件，在支持软链接的系统上可按实际目录操作：

```bash
ln -s ~/.agents/skills/huawei-network-inspection ~/.claude/skills/huawei-network-inspection
ln -s ~/.agents/skills/huawei-network-inspection ~/.codex/skills/huawei-network-inspection
```

#### 2. 本地环境与采集包预检

只解读已有报告时可跳至 Phase 4。可审阅随包的 Python 标准库预检工具及其帮助。以下示例使用前述安装位置，执行时换为实际解释器和技能路径：

```bash
python3 ~/.agents/skills/huawei-network-inspection/scripts/check_env.py --help
```

离线验包只需 Python 3.8 或更高版本。以下命令只读指定文件，无需浏览器、账号或网络。

```bash
python3 ~/.agents/skills/huawei-network-inspection/scripts/check_env.py --skip-network --package "/path/to/approved-capture.nic"
```

- `.nic` 会核对 `resultList.csv` 的设备状态。数通离线 `.zip` 会检查文件数量（1 至 500 个），嵌套目录会给出提醒，采集文本的内容需另行复核。其他产品的专用 ZIP（如 SmartKit）请按对应采集工具的规范复核。单独的 `.prj`、`.txt`、`.log` 和 `.gz` 只检查扩展名和大小。
- 末行 `LOCAL PACKAGE PASS` 表示本次文件检查通过，`WARN` 表示有待复核项（例如部分设备未采集成功），二者退出码均为 0。`FAIL` 的退出码为 1。验包结果不涉及云端解析、登录或项目权限。
- 已获准检查云端自动化环境时，无参数运行会探测本机 CLI 和三个官方 HTTPS 端点。单独加 `--package 文件` 会同时检查该文件和云端环境。单独加 `--skip-network` 会跳过 HTTPS，继续检查本机工具。
- 环境结果中，`PASS` 可表示 CLI 版本命令运行成功，`DETECTED` 表示找到可选组件，`REACHABLE` 表示端点有响应（可能为 HTTP 403）。`UNTESTED` 的会话与项目权限须由操作人员在授权浏览器中核实。

| 类别 | 组件 | 说明 |
| --- | --- | --- |
| **可选** | `ego-browser` (Ego Lite) | 已安装时可处理 iframe、原生 FileChooser 与下载；具备相应权限的普通浏览器或其他客户端也可手工完成。 |
| **使用脚本时** | Python 3 (≥ 3.8) | 标准库预检或解析。无脚本环境可手工打开文件并核对。 |
| **仅云端** | HTTPS 网络连通 | 使用项目地区获准的官方服务，例如 `cn.o3community.huawei.com`、`uniportal.huawei.com` 与 `netcare.huawei.com`。 |
| **仅云端** | 华为 O3 账号权限 | 有效 Uniportal 会话，具备 `企业网络巡检`（`GT2021113008`）及/或 `工程质量检查@eN Master`（`GT202312050001`）使用权限。 |
| **涉及客户数据** | 客户授权 | 内网 eRight 或适用的客户书面授权，覆盖设备、材料、允许的站点、目的系统、用途和接收人。 |
| **可选** | `grilling` Skill | 前置依赖树访谈增强（未安装时自动回退使用 `SKILL.md` 内置 4 轮访谈规则） |
| **可选** | Office / Git LFS | Excel、Word 或 WPS 可本地审阅；仅在项目已授权该仓库、收件人与传送方式时才使用 Git LFS。 |

---

### 整体工作流

1. **Pre-Flight 环境与包预检**：可手工核对或用 `scripts/check_env.py --skip-network --package` 检查空 `.nic` 包与多层嵌套离线 `.zip`；云端网络就绪情况只在需要时核对。
2. **Phase 0 前置访谈门禁（`grilling` 协议）**：
   - 仅读取指定的设备台账、采集包或已导出报告。若仅需解读已有报告，直接进入 Phase 4。
   - 按 4 轮依赖树明确作业模式（模式 A / 模式 B / 双模式）、授权合规、设备范围与采集状态、模板与归档偏好；
   - 输出《巡检/质检作业参数确认表》，**用户明确确认后才操作浏览器或上传数据**。
3. **Phase 1 本地采集 SOP**：依据产品线匹配 `eDesk Pro` / `ON Toolkit` / `uFAD` / `SmartKit` 或离线完整命令抓取规范，核查 `resultList.csv` 及脱敏要求。
4. **Phase 2–3 `ego-browser` 云端执行与导出**：
   - 登录、短信二次验证、人机校验及隐私或法律声明，由账号持有人在官方界面本人完成；可使用客户端的 `handOff()` 或手工交接。
   - 按项目、站点和数据传送授权处理建项、上传、分析、结果确认及报告下载。普通指引浮层、原生 FileChooser 和临时下载的处理见随包的工作台指南。
5. **Phase 4 AI 报告深度解读**：本地解析导出的 Excel/Word 官方报告，按高/中/低风险与硬件 A/B/C 级聚合归因，结合《设备资产评估报告》输出 EOS/维保/补丁建议与客户可读版《网络巡检 / 工程质检整改摘要》。

---

### 关键注意事项

- **模式 A 外网伙伴留存期限**：原作观察到 `netcare.huawei.com/inspectorwebPartner/` 提示相关文件和报告保留三天。以账号所在站点当前提示为准，在授权位置保存指定报告并核对完整性。
- **格式硬边界**：模式 A 严禁 `.prj` 与 `.nic` 混合上传，离线 `.zip` 严禁嵌套子文件夹且采集命令不可缩写；模式 B 软件质检**仅支持 `eDesk Pro` `.nic` 包**（不支持 IP Toolkit / uFAD）。
- **维保鉴权提示**：若账号启用维保鉴权，过保网元结果不会体现在云端巡检报告中，AI 摘要将自动提示需线下核查的过保网元。
- **数据安全与防入库**：原始 `.nic` / `.prj` 采集包与未脱敏客户配置严禁提交至 Git 仓库；客户版摘要中不保留任何明文口令、团体字或私钥。

### 现网利旧和容量验收

改造时按站点、稳定设备代号、型号、板卡、版本、维保期、问题编号和证据日期整理获准的现网快照。先交数通核参确认兼容性，由负责人决定利旧、替换或待核，再交 `huawei-boq-review` 按 SKU 计算差额。仅凭在线状态不能抵扣采购数量。

验收时把园区容量工具的候选用例与 W01 按需求逐条映射。分别核对端口及供电、忙时吞吐、冗余恢复目标、持续时间和现场证据。按 C02 记录目标、实测与判定，缺证据保留 `PENDING`。禁止用理论容量代替现场测试，未获专项授权不执行断链或切换。

## 使用案例

```text
用 huawei-network-inspection 在本地解读以下脱敏摘录，给维保会写摘要。资产表第 2 行列设备 A、第 3 行列设备 B；巡检表第 6 行记录 A 的一侧电源告警，第 7 行记录 B 因维保鉴权未纳入本次分析。请区分已发现的问题和覆盖缺口，分别给出复核方法，只在此回复。
```

可核对的结果为两条。A 的电源告警需现场核实当前状态和冗余；B 的健康状况待核，需补查维保或安排获准的现场检查。每个结论应能对应原表行号。
