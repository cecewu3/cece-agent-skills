---
name: huawei-network-inspection
description: Execute dual-mode Huawei enterprise network health inspections and project acceptance quality checks via Huawei O3 Community cloud tools — Mode A "企业网络巡检" (GT2021113008 / NetCareCloud) for routine/maintenance inspection, asset & EOS evaluation, and risk lists, and Mode B "工程质量检查@eN Master" (GT202312050001) for project delivery hardware/software QA and EIDSP submission — plus local eDesk Pro/ON Toolkit collection SOP, pre-upload package validation, and AI deep report interpretation into customer-readable remediation summaries. Trigger whenever the user mentions Huawei network inspection, 企业网络巡检, 工程质量检查, eN Master 质检, eDesk Pro .nic 采集分析, NetCareCloud 巡检, 现网健康巡检, 交付验收软硬件质检, 设备资产/EOS 评估, or wants to interpret exported Huawei inspection/QA reports into a customer remediation plan.
compatibility: Local report review requires only access to the supplied files or excerpts. Optional Python 3 package preflight. An authorized cloud job requires the project’s Huawei Uniportal / O3 account, applicable tool permission and HTTPS access to its official service region. An approved browser or manual operator can use the UI. ego-browser and grilling integrations are optional. Optional network preflight sends anonymous HTTPS HEAD to the supported Huawei websites.
metadata:
  author: wuchenchen
  version: "1.0.0"
  platform: huawei-o3-community
  tool-id-inspection: GT2021113008
  tool-id-qa: GT202312050001
license: MIT
---

# Huawei Network Inspection & Engineering Quality Check (O3 社区双模式 · 企业网络巡检 / 工程质量检查@eN Master)

[使用指南与案例](README.md) · [来源与改编说明](UPSTREAM.md)

首次用本地工具或切换环境时，在技能目录运行 `python3 scripts/check_env.py --offline`。纯问答可跳过。没有终端或 Python 时标明未检测，先做人工复核。只有选用 Ego Lite 时才改用 `--skip-network` 检查版本。仅在获准检查华为站点连通性时才省略这两个参数。

缺环境时先选已有工具或离线方式。Python 和 Ego Lite 只从可信来源按用户确认的范围补装，装后用上面的对应参数复检。已装华为 Stack 时可用入口的 `scripts/setup_env.py --mode ego` 核对所选浏览器。

Use this skill to run end-to-end Huawei enterprise network **routine/maintenance health inspections** or **project acceptance engineering quality checks**, from local data collection and package validation through O3 cloud execution and AI-powered customer remediation reporting.

已有报告直接进入 Phase 4，仅作本地核对；准备采集包可直接进入 Phase 1。云端部分按模式 A（日常/维保）或 B（工程验收）执行，缺少在线权限时照常交付本地发现和具体交接步骤。

---

## Dual-Mode Routing (Choose Track in Phase 0)

| Dimension | Mode A: 日常/维保网络巡检 | Mode B: 项目验收工程质检 |
| --- | --- | --- |
| **O3 Cloud Tool** | **企业网络巡检** (`GT2021113008` → NetCareCloud) | **工程质量检查@eN Master** (`GT202312050001` + AskO3 质检助手) |
| **Best For** | Routine O&M health checks, quarterly/annual maintenance, pre-cutover baselines, EOS/asset audits | Project handover/acceptance QA, software compliance checks, on-site hardware installation QA, EIDSP submission |
| **Supported Scope** | 8 product lines (`数据通信`, `传送波分`, `传送MSTP`, `PTN`, `接入`, `存储`, `计算`, `智能协作`) | Enterprise datacom devices (software QA) + 4 hardware site scenes (`机柜机架`/`挂墙`/`室内AP`/`室外AP`) |
| **Collection Input** | `eDesk Pro` (`.nic`), legacy `eDesk` (`.prj`), offline CLI (`.txt`/`.log`/flat `.zip`), `ON Toolkit`, `uFAD`, `SmartKit` | **Software QA: `eDesk Pro` `.nic` ONLY** (no IP Toolkit / uFAD); **Hardware QA**: site photos (≤20 per category) + checklist |
| **Cloud Outputs** | 网络巡检报告 (Word + Excel)、设备资产评估报告 (含维保/EOS)、网元风险清单 (Excel) | 硬件质检报告、软件质检报告（支持「提交」至 EIDSP） |

*(Users needing both handover acceptance and full asset/EOS risk analysis may run Mode B and Mode A sequentially using the same authorized customer project.)*

---

## Compliance, Tool Limits & Safety Guardrails

1. **Browser & session hygiene**: Use an approved current session or a human operator in the official browser. If `ego-browser` is available, its optional dedicated `taskSpace` and `task.finish({ keep: [] })` can close the task’s own tabs. Other clients use their supported equivalents.
2. **Human hand-off for auth, MFA and declarations**: The account holder personally completes login, SMS verification, CAPTCHA, privacy/legal terms and authorization declarations in the official Huawei UI. Hand off there when necessary. Credentials stay in that interface.
3. **Customer Data Authorization (Zero Tolerance)**:
   - Before collecting live data or transferring any customer files, including redacted derivatives, verify authorization for the devices, purpose, selected files, destination project/site and recipients. The intranet route may require `eRight` with operation type "客户网络数据"; partners use the applicable customer authorization letter. Sharing, EIDSP submission and production changes each require their own scope.
   - **Mode A partner retention**: Upstream observed a three-day retention notice for uploaded files, results and reports on `netcare.huawei.com/inspectorwebPartner/`. Verify the actual notice for this site, record expiry, and export only the authorized deliverables to the approved destination.
   - **Mode B Demo/Rehearsal Option**: For non-customer demos, select `是否涉及客户网络数据: 否` (project name ≥ 6 chars, no `test`/`TEST`/pure digits) or use AskO3's `体验项目` template.
4. **Hard Tool Constraints (Verify Before Upload)**:
   - **No `.prj` + `.nic` mixing** in Mode A; **no IP Toolkit/uFAD** in Mode B software QA (`eDesk Pro` `.nic` only).
   - **≤ 5000 NEs per analysis batch**; split large networks into batches.
   - **Offline `.zip` must be flat** (top-level `.txt`/`.log` files only, ≤ 500 files, no nested folders, no abbreviated CLI commands).
   - **Report name limit (Mode A)**: ≤ 20 chars; disallow `’%|/\$<>()+:?*"&`.
5. **No Fabricated Specs / EOS Dates**: Base all risk ratings, EOS/EOM dates, and patch recommendations strictly on exported reports or verified Huawei official docs (`support.huawei.com`, `securitybulletin.huawei.com`, or live O3 `指导手册`/`工具FAQ`). Explicitly flag unverified items as requiring Huawei support confirmation.

---

## End-to-End Workflow

### Pre-Flight: Local Environment & Package Check (When Needed)

For local report interpretation, go straight to Phase 4. For a specified collection package, use a local archive viewer or the optional standard-library checker from this skill directory. Confirm the options in the bundled version before using it:

```bash
python3 scripts/check_env.py --help
python3 scripts/check_env.py --skip-network --package "/path/to/approved-capture.nic"
```

- **Offline file review** uses Python 3.8+ and the two flags together. It reads only the selected package and does not probe tools or websites. The checker reads the `.nic` collection index. For a datacom offline ZIP it checks the file count (1–500) and warns on nested paths. Review capture contents separately. For a product-specific ZIP such as SmartKit, use its collector guidance. For standalone `.prj`, `.txt`, `.log`, and `.gz` files the script checks extension and size only. Report `LOCAL PACKAGE PASS` or any `WARN` findings (both exit 0). A `FAIL` exits 1. Cloud parsing is untested.
- **O3 CLI preflight** is for an authorized cloud workflow. With no arguments the checker probes the local CLI and three official HTTPS endpoints. Using `--package FILE` alone adds file checks to that workflow. Using `--skip-network` alone still checks local tools. A successful CLI version command is `PASS`; finding an optional skill or viewer is `DETECTED`. An endpoint marked `REACHABLE` may have returned HTTP 403. Require an operator to verify the `UNTESTED` O3 session and project permissions in the approved browser before cloud work. Manual browser operation remains possible when the CLI is absent.

---

### Phase 0: Pre-Flight Requirements Interview Gate (`grilling` Protocol)

**Never start browser automation or upload customer packages on an underspecified request.** Follow the `grilling` skill if installed, or run this 4-round dependency-tree frontier interview using [assets/inspection-intake-template.md](assets/inspection-intake-template.md):

1. **Use the supplied evidence first**: Read only the inventories, capture packages (`.nic`/`.zip`/`.txt`), authorization records or reports the user designated. If they only want interpretation of existing exports, jump to **Phase 4**.
2. **Ask Only the Current Frontier** (number each question and attach a concrete `➡️` recommended default):
   - **Round 1 — Mode & Goal**: Confirm **Mode A (日常/维保网络巡检)** vs **Mode B (项目验收工程质检)** vs **Both**, business context (routine O&M / pre-cutover / project acceptance), and expected deliverables (raw cloud reports + AI customer remediation summary).
   - **Round 2 — Compliance & Authorization**: Real customer data (`是`/`否` — Mode A is always `是`), authorization type (`eRight` customer/RFC vs partner signed authorization + 3-day retention awareness), compliant project name, CDH standard customer name, product category, and Mode A auto-inspection toggle (`否` recommended for manual device filtering & review).
   - **Round 3 — Scope & Local Data Readiness**: Target devices/NE count (≤ 5000/batch), whether local collection files already exist (provide absolute path) or Phase 1 collection SOP is needed; for Mode B, confirm `软件质检` / `硬件质检` / both, hardware scenes (`机柜机架`/`挂墙`/`室内AP`/`室外AP`) and site photos (≤ 20/type), plus workbench vs AskO3 preference.
   - **Round 4 — Templates, Export & Archive**: Inspection/QA template choice, EOS/maintenance focus, report naming (Mode A ≤ 20 chars), local save path, and whether to generate the customer-readable《巡检/质检整改摘要》.
3. **Confirm the job scope**: Summarize the **《巡检/质检作业参数确认表》** for a cloud job. Proceed only within the confirmed project, region, tools, files, intended recipients and actions. For missing access, deliver the local work and the exact next screen or step for the project owner.

---

### Phase 1: Local Collection SOP & Pre-Upload Validation

If the user has not yet collected device data (or wants to verify existing files), guide them through [references/collection-sop-and-formats.md](references/collection-sop-and-formats.md):

1. **Select the Right Collector**:
   - **Mode A Datacom**: `eDesk Pro` (`网络巡检` template → `.nic`), or offline full-command CLI output (`.txt`/`.log`/flat `.zip`, **no abbreviated commands**). Optical/Transmission/Security: `ON Toolkit` / `uFAD-T` / `NCE`; Storage/Compute: `SmartKit`; Collaboration: `IdeaKit`/`IdeaManager`.
   - **Mode B Software QA**: **`eDesk Pro` (`工程质量检查 / 业务质检` template → `.nic`) exclusively**.
   - **Mode B Hardware QA**: Prepare site photos (`正面`/`背面`/`其他`, ≤ 20 each) covering selected scenes.
2. **Pre-validate locally**: Check `.nic` `resultList.csv` for `status=SUCCESS` and compare counts. Inspect offline `.zip` for flat top-level files (≤ 500). Use the local preflight above or do these checks manually without unpacking the original.
3. **Sanitization & Disk Check**: Confirm customer authorization is in place, remove unrelated PII from offline `.txt` logs, verify local system disk has ample free space (prevents 90% upload stall / download errors), and keep raw capture packages out of Git.

---

### Phase 2 & 3: O3 Cloud Upload, Execution & Report Export (Approved Browser or Manual UI)

Follow [references/o3-workflows-and-pitfalls.md](references/o3-workflows-and-pitfalls.md) for exact selectors, iframe handling, modal workarounds, and FAQ troubleshooting:

#### Track A: Mode A — 企业网络巡检 (`GT2021113008` / NetCareCloud)
1. Open O3 Tool Market → **`企业网络巡检`** (`id=GT2021113008`) → select the site approved for this project → click **`运行`**. Partner accounts may open `netcare.huawei.com/inspectorwebPartner/`. The account holder reviews any first-load privacy statement in the official UI.
2. Select the authorized existing project, or use **`新增项目`** if creation is authorized. Verify the unique project name, CDH customer name, product (8 options), creator, auto-inspection (`否`/`是`), and `eRight` authorization or partner notice. The account holder handles declarations and checks the displayed retention period.
3. **数据上传**: Choose `上传数据` (`.nic`/`.prj`) or `上传离线巡检数据` (`.txt`/`.log`/flat `.zip`) for the approved files. Hand any secondary authorization/disclaimer to the account holder. Wait for upload and parsing to reach 100% (large packages may pause at 90%); continue with `下一步`.
4. **巡检分析 → 结果确认 → 风险处理**: Filter target NEs, select scenario template (e.g., default / 园区有线无线一体化 / 数据中心 SDN), click `开始分析`, review items (remark ≤ 255 chars); authorized project staff confirm status and log actual risk feedback → `下一步`.
5. **巡检闭环 & 下载**: Enter valid report name (≤ 20 chars, no special chars), select Word/Excel & custom options → `生成报告` → `查看报告` → account holder handles any secondary declaration → download the approved **网络巡检报告 (Word + Excel)**, **设备资产评估报告**, and **网元风险清单** to the authorized directory (a supported automation client may use `download.saveAs` during its session). Note any maintenance-auth warnings for out-of-warranty NEs.

#### Track B: Mode B — 工程质量检查@eN Master (`GT202312050001`)
1. Open O3 Tool Market → **`工程质量检查@eN Master`** (`id=GT202312050001`) → select the customer-approved site → **`运行`**. The account holder personally reviews **`客户网络数据安全管理规范V1.0`** in the official UI.
2. When authorized to create a project, complete **`新建项目`** (`是否涉及客户网络数据`, project code/customer if `是`, project name ≥ 6 chars, actual `国家/地区`). The account holder completes `《法律声明》` and `《客户网络数据安全管理规范》`. Continue in the `inspectorwebsite` workbench.
3. **Dismiss Initial Dual Overlays**: Close both the center **`操作指引`** modal and bottom-left **`用户指南`** drawer before clicking controls.
4. **Execute QA Modules**:
   - **软件质检**: `质检数据管理` → arm `page.waitForFileChooser()` BEFORE clicking `上传数据` to upload `.nic` → `质检配置` (pick NEs & QA template) → `查看质检过程` → `查看质检结果` (confirm items) → `生成报告`.
   - **硬件质检**: Close initial `请至少选择一个场景` alert → tick scene checkboxes by snapshot `@ref` (`机柜机架`/`挂墙`/`室内AP`/`室外AP`) → upload front/back/other photos (≤ 20 each) & mark pass/fail + notes → `生成报告`.
   - **质检报告管理**: Download hardware/software QA reports (`saveAs()` in same script); optionally submit software QA report to **EIDSP** only with explicit authorization for the destination system, project, report version and submission.
   - *(Quick Software QA Alternative)*: O3 **`智能助手` (AskO3)** → `园区交付助手 → 工程质检 → 软件质检` (supports `.nic` upload or `体验项目` template).

---

### Phase 4: AI Deep Report Interpretation & Customer Remediation Summary

Follow [references/report-analysis-and-deliverables.md](references/report-analysis-and-deliverables.md) and output using [assets/remediation-summary-template.md](assets/remediation-summary-template.md):

1. **Parse Exported Reports Locally**: Read `.xlsx` (`网元风险清单` / `设备资产评估报告` / `软件质检报告`) and `.docx` (`网络巡检报告` / `硬件质检报告`) using Python (`openpyxl` or built-in `zipfile` + `xml.etree.ElementTree` commands).
2. **Aggregate & Grade Risks**: Deduplicate repeated findings across devices by root cause into **🔴 High (0–7 days / Hardware A-level)**, **🟠 Medium (30 days / Hardware B-level)**, and **🟡 Low (Quarterly / Hardware C-level)**. Explicitly call out any out-of-warranty NEs excluded by maintenance authentication.
3. **EOS, Maintenance & Patch Analysis**: Summarize out-of-warranty / EOM / EOS hardware from《设备资产评估报告》, flag version fragmentation and security baseline gaps (Telnet, SNMPv1/v2c, weak SNMPv3 auth → recommend SSHv2 + SNMPv3 SHA2-256+), and mark any unconfirmed EOS dates or target patch numbers for Huawei official verification.
4. **Deliver & archive**: Present the sanitized **《网络巡检 / 工程质检整改摘要》** with a three-stage remediation roadmap. Keep raw captures out of Git. Save exports only to the approved destination. Confirm recipient and transfer scope before any distribution; report recommendations without applying production changes. Close the dedicated task space using the client’s normal workflow.

### 整改项交接与复验

需跟踪整改时，复用项目已有问题编号，在整改摘要对应项旁标注该编号。用[整改复验台账](assets/remediation-ledger.csv)记下站点和设备代号、获准引用的原报告及行号、变更编号及实施状态、负责人和到期日。与负责人约定复验对象、时间窗和通过条件，待补字段填“待确认”。巡检与排障沿用项目里同一份台账，每轮复验按同一编号追加一行，保留历次结果。

合成例：项目 `DEMO-TEACH` 的巡检报告第 6 行记录 `SW-2` 电源 B 异常，登记为 `ISS-001`。即使变更 `CHG-002` 已实施，若复检报告没有该设备，则结果填“证据不足”、问题状态填“待复验”，下一步补查双路供电读数。负责人核实约定条件后可关闭；日后复发按原编号重开，另附复发证据及接手人。

---

## References, Scripts & Assets

- [scripts/check_env.py](scripts/check_env.py) — Zero-dependency pre-flight check for `ego-browser`, Python 3, O3/Uniportal/NetCareCloud HTTPS reachability, and `--package` local `.nic`/`.zip` validator.
- [references/collection-sop-and-formats.md](references/collection-sop-and-formats.md) — Product-to-collector matrix, `eDesk Pro` / `ON Toolkit` / offline CLI SOP, file size/format caps, `.nic` `resultList.csv` check, and customer data sanitization rules.
- [references/o3-workflows-and-pitfalls.md](references/o3-workflows-and-pitfalls.md) — Verified Mode A (`GT2021113008`) & Mode B (`GT202312050001` + AskO3) step-by-step UI flows, `ego-browser` pitfalls, and full official FAQ troubleshooting table.
- [references/report-analysis-and-deliverables.md](references/report-analysis-and-deliverables.md) — Local `.xlsx`/`.docx` parsing snippets, 4-dimension AI report interpretation rubric, EOS/patch guardrails, and archival rules.
- [assets/inspection-intake-template.md](assets/inspection-intake-template.md) — Phase 0 dual-mode pre-flight intake checklist.
- [assets/remediation-summary-template.md](assets/remediation-summary-template.md) — Customer-readable《网络巡检 / 工程质检整改摘要》output template.

## 改造与验收交接

改造时按站点、稳定设备代号、型号、板卡、版本、维保期、问题编号和证据日期整理获准的现网快照。先交数通核参确认兼容性，由负责人决定利旧、替换或待核，再交 `huawei-boq-review` 按 SKU 计算差额。仅凭在线状态不能抵扣采购数量。

验收时把园区容量工具的候选用例与 W01 按需求逐条映射。分别核对端口及供电、忙时吞吐、冗余恢复目标、持续时间和现场证据。按 C02 记录目标、实测与判定，缺证据保留 `PENDING`。禁止用理论容量代替现场测试，未获专项授权不执行断链或切换。

## 客户文件选用

巡检摘要用 D01，工程质检用 D02，整改复验用 D03 和 W07。保留官方报告、问题编号及未覆盖项。

只做问答时直接回答。需要交付文件时，在已安装的 `huawei-network-stack` 中按 `references/proposal-delivery.md` 选用模板。常用组合为 `--expert huawei-network-inspection`，特定阶段用 `--pick` 限定编号。将获准证据和待核项交给主会话统一填写，原厂导出件保留原样。缺少文档组件时给出同字段的文字稿并说明缺口。
