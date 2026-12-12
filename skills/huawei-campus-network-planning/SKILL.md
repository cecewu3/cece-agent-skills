---
name: huawei-campus-network-planning
description: 比较小型与多楼宇园区架构，离线核算接入、PoE、冗余故障影响并生成验收草案。Plan Huawei enterprise campus networks through a structured dependency-tree requirements interview (grilling gate) and then generate detailed LLD packages (24-sheet Excel LLD, Word LLD, Visio .vsdx topology, ZTP Excel, NCE-Campus deployment files, and VRP CLI .cfg scripts) via Huawei O3 Community's official "园区网规划设计@eN Master" web tool. Use when the user asks to plan a Huawei campus network, create or export a Huawei LLD, generate Huawei campus topology or switch/firewall configs using Huawei's official online tool, or run the O3 Community / eN Master workflow.
compatibility: Offline requirements and review need only the bundled Markdown. Online export requires an authorized Huawei Uniportal account with access to this O3 tool and a browser supporting its workbench and downloads. Optional local checks use Python 3.8+. Optional network preflight sends anonymous HTTPS HEAD to the supported Huawei websites.
metadata:
  author: wuchenchen
  version: "1.3.1"
  platform: huawei-o3-community
  tool-id: GT2021113011
license: MIT
---

# Huawei Network Planning & LLD Generation (O3 社区 · 园区网规划设计@eN Master)

[使用说明](README.md) · [来源与改编说明](UPSTREAM.md)

首次用本地工具或切换环境时，在技能目录运行 `python3 scripts/check_env.py --offline`。纯问答可跳过。没有终端或 Python 时标明未检测，先做人工复核。只有选用 Ego Lite 时才改用 `--skip-network` 检查版本。仅在获准检查华为站点连通性时才省略这两个参数。

缺环境时先选已有工具或离线方式。Python 和 Ego Lite 只从可信来源按用户确认的范围补装，装后用上面的对应参数复检。已装华为 Stack 时可用入口的 `scripts/setup_env.py --mode ego` 核对所选浏览器。

Use this skill to plan a Huawei enterprise campus network and export an official, detailed **LLD** package (**Excel LLD / Word LLD / Visio `.vsdx` / ZTP Excel / NCE-Campus & CampusInsight deployment files / VRP `.cfg` scripts**) through Huawei O3 Community's cloud tool **园区网规划设计@eN Master** (`GT2021113011`).

## 园区选型与离线评审

先按[离线设计、容量与故障复核](references/offline-design.md)区分单栋与多楼宇、新建与改造，核对预算、停机目标、上联条件和扩容。仅需离线选型、核算或验收用例时不进入在线向导。用 `python3 scripts/campus_capacity.py 项目副本.json --out 新目录` 对照各方案的端口、PoE、光模块、正常及故障时的上联容量。向用户报告限制与不满足项，保留 W01 待测用例。涉及网段和图纸时按需调用 `huawei-ip-planning` 和 `huawei-network-topology`。原厂导出仍按以下流程。

## Prerequisites, Tool Limits & Compliance Guardrails

1. **Browser choice**: Use the user-approved browser session for this project. The examples use `ego-browser`; use equivalent human-operated or browser automation steps when that API is unavailable.
2. **Authentication & Verification**:
   - Never guess passwords, SMS codes, or bypass CAPTCHA / human verification.
   - Hand control to the user for sign-in, SMS, passwords, CAPTCHA and any required legal or privacy terms. The user completes those steps directly in the official interface and resumes the planning session afterward. Never request secrets in chat.
3. **Always Create a Self-Built Project for LLD Export**:
   - Official FAQ #1: **`体验` (Experience) projects have LLD export disabled** and auto-delete after 30 days. Always use **`运行 → 新建项目`** whenever LLD export is needed.
   - Only synthetic or genuinely anonymized inputs qualify for `是否涉及客户网络数据: 否`. Real customer data requires authorization covering the target platform, project and specific data/files, plus `是`. Without it, continue locally with synthetic inputs.
4. **Known Official Tool Constraints (Surface Early in Phase 0)**:
   - **No single-node FW / standalone AC**: Tool only supports `无 FW` or active/standby dual FW (FAQ #10). If the customer uses a single firewall or single AC, plan with `无 FW` or dual FW and adjust manually post-export.
   - **Security appliances**: Only USG firewalls are bundled; IPS / AntiDDoS / ASG must be supplemented manually after export (FAQ #7).
   - **Chassis board hard limit**: Modular switch subcard counts in `1.2 设备管理 → 详细物料清单` are hard constraints — missing or insufficient boards break rack layout and cabling (FAQ #5, #8).
   - **iStack member caps**: Traditional network supports `2–9` members; VxLAN supports `2–4` members (mixed models within the same series supported).
   - **PoE check for APs**: Ensure access switches support PoE when planning wireless APs, or document external PoE power (FAQ #4).
   - **Sequential navigation only**: Never jump across stages via the left sidebar; always advance step by step with `下一步`/`完成` and resolve prompts, or rack layout and cabling may render empty (FAQ #8, #9).
5. **Password & Crypto Hygiene**:
   - Keep exported LLDs and .cfg files private. Have the credential owner enter any secrets directly in the approved system and replace defaults before deployment.
   - For SNMPv3 (`snmp-agent usm-user authentication-mode`), prefer **SHA2-256 or stronger** (avoid MD5/SHA).
6. **Official Documentation Auto-Lookup (Never Guess Huawei Specs)**:
   - Whenever a task needs industry best practices, unfamiliar hardware/subcard/PoE/VRP specs, or encounters a new eN Master UI change/error, proactively consult official docs in order:
     1. Read bundled `references/` first (official 2026-05-06 guide rules, 10 FAQs, and 16 Industry Delivery Guidebook EDOC links).
     2. Look up Huawei Support (`support.huawei.com` / matching EDOC link in [references/wizard-steps-and-fields.md](references/wizard-steps-and-fields.md)) via web search or logged-in `ego-browser` for model/board/VRP details.
     3. Check the live O3 tool detail page (`id=GT2021113011`) tabs (`指导手册` / `工具FAQ` / `相关文档` / `案例分享`) when the tool UI has updated or throws an unfamiliar error.
     4. Never fabricate Huawei model codes, material codes, board compatibility, or VRP syntax; if official docs cannot confirm, state the gap explicitly to the user.

---

## End-to-End Workflow

### Optional checks for online work

For the optional local checker, use Python 3.8+ from this skill directory (the launcher may be `python` or `py` on Windows). `--skip-network` suppresses the HTTP probes. The checker tests the `ego-browser` CLI specifically. Offline interviewing and human-operated browsing do not require this CLI.

```bash
python3 scripts/check_env.py --skip-network
```

Online mode uses the following resources.


- **Online workbench**:
  1. A browser with access to the official workbench, its iframes and downloads.
  2. **Python 3 (`>= 3.8`)** — runs this check script and verifies exported `.xlsx` (24 sheets) & `.zip` packages using stdlib only.
  3. **HTTPS connectivity** to `cn.o3community.huawei.com` and `uniportal.huawei.com`.
  4. **Huawei Uniportal / O3 account** with permission to run `园区网规划设计@eN Master` (`GT2021113011`).
- **Optional (Recommended)**:
  - `grilling` skill (auto-falls back to the embedded 4-round interview below if absent).
  - **Excel / WPS / LibreOffice** and **Visio / draw.io** for local review/editing of exported LLD & `.vsdx`.
  - **Git + Git LFS** when archiving binary outputs into a structured repository such as `project-template`.

If browser automation is unavailable, continue offline or give the user the corresponding manual workbench steps. Signed-in access to this exact O3 tool is required for online export.

---

### Phase 0: Pre-Flight Requirements Interview Gate (`grilling` Protocol)

**Never start browser automation on an underspecified request.** Before launching `ego-browser`, clarify unresolved decisions using the **dependency-tree frontier interview** protocol (follow the `grilling` skill if available; otherwise apply these rules directly):

1. **Discover Local Facts First**:
   - Read only the inputs the user identified for this project. Keep client data locally unless the user authorizes sending the specific data or files to this O3 project. Use a manual parameter table when uploads are out of scope.
2. **Interview in 4 Dependency-Tree Frontier Rounds** (using [assets/project-intake-template.md](assets/project-intake-template.md)):
   - Ask **only the current frontier** (decisions whose prerequisites are settled). Number every question and provide a concrete recommended default (`➡️`):
     ```markdown
     ❓ **Q1** - **<决策项标题>**: <问题说明与可选项>

     ➡️ <推荐默认值与理由>
     ```
   - **Round 1 — Compliance & Mode**: `是否涉及客户网络数据` (`否`/`是`), compliant project name (≥6 chars, **no `test`/`TEST`/pure digits**), entry mode (`向导式全流程设计` for full LLD vs `AI交互式快捷设计` for 4 preset SMB/Campus/Finance/Hospital quick designs), horizontal (`传统`/`VxLAN`/`云管理`) vs industry (4 industries, 16 presets); if VxLAN/云管理, ask `解决方案版本` (`V100R022C00`–`V100R025C00`).
   - **Round 2 — Topology & Platform** *(horizontal mode)*: L2/L3 architecture, PEN (`IP`/`PEN`/`IP+PEN`), Firewall attachment (`无`/`直连核心`/`旁挂共享`/`旁挂独立`; flag single-FW/IPS limits), Border Router, BRAS, WAC (`无`/`随板AC`/`独立AC`, ACU2 → `独立AC`), Gateway placement, Aggregation node count (stack = 1 node, excluding server agg), industrial switch ring requirement (ERPS/1588v2/TSN); if VxLAN/云管理, ask `NCE-Campus` (1–4 planes, 1/3/4 nodes), independent `DHCP`, and `CampusInsight` (1–2 planes, 1/3 nodes).
   - **Round 3 — Devices, HA & Naming**: BOQ Excel path (`导入BOQ`) or manual device models/counts (including chassis subcards & PoE check for APs), HA mode (`iStack`/`CSS`/HRP/single), and space-free Hostname naming rule (editable via `设备命名 → 重新生成名称` or Excel import).
   - **Round 4 — Network/Service Parameters & Exports**: Custom IP/VLAN pools vs defaults (for VxLAN, also collect Overlay business VN names/subnets), WAN ISP IP/mask/gateway/DNS, static/OSPF routing, DHCP/NAT/802.1X/security zones, required outputs (`Excel LLD` / `Word LLD` / `Visio .vsdx` / `ZTP Excel` / `NCE deployment files` / `.cfg` scripts + hardening toggles), encryption (`简单模式` vs `加密模式`), and local save path.
3. **Hard Confirmation Gate**:
   - Once the frontier is empty, print a concise **《eN Master 规划参数确认表》** and **wait for explicit user confirmation** before starting Phase 1.
4. **Fast-Path Escape Hatch**:
   - Skip the multi-round interview **only** when the user explicitly requests a quick default demo/rehearsal; still state assumed defaults before running.

---

### Phase 1 & 2: O3 Login, Launch & Project Creation

1. Open `https://cn.o3community.huawei.com/` (reload once if stuck on `LOADING` > 25s).
2. If not logged in, sign in via Uniportal (`uniportal.huawei.com`); `handOff()` for password/SMS/CAPTCHA.
3. Navigate: **`技术支持 → 工具平台`** → **`园区网规划设计@eN Master`** (`id=GT2021113011`).
4. Select the user-approved site and click `运行`. If `客户网络数据安全管理规范V1.0` appears, hand control to the user to read and decide in the official UI.
5. For a new project explicitly requested by the user, enter the confirmed data category, project name (≥6 characters; avoid `test`, `TEST` and pure digits) and region. The user reviews and accepts the `法律声明` and `客户网络数据安全管理规范` and confirms creation in the official UI.

> See [references/browser-automation-pitfalls.md](references/browser-automation-pitfalls.md) for iframe navigation, table selectors and the ten upstream FAQs.

---

### Phase 3: Execute Planning in `campusweb`

Choose the confirmed track (full field and visibility matrix in [references/wizard-steps-and-fields.md](references/wizard-steps-and-fields.md)):

#### Track A: `AI交互式快捷设计` (4 Preset Scenarios)
1. Pick one of the 4 cards (`中小企业办公` / `普教校园` / `金融网点` / `高品质中小医院`).
2. Select the approved topology from the three recommendations. Use natural-language prompts, `+ 快捷交互` templates or `撤销`. Drop a BOQ into the chat input only if uploading that named file to this project was authorized.
3. Note the official boundary: **only `逻辑组网` and `物理组网` support AI chat edits**; **`设备选型`, `IP地址规划`, and `扩展参数` (SSH/BootRom passwords) require manual edits** in the left split-screen panels.
4. Click left-bottom **`导出`**, check hardening toggles (`STP`, `端口隔离`, `广播抑制`, `防攻击`, `DHCP snooping`), pick `简单模式` / `加密模式`, click `导出`, then download Excel LLD / Word LLD / config scripts.

#### Track B: `向导式全流程设计` (Full 5–6 Stage LLD Pipeline)
Always advance sequentially with `下一步` / `完成`:
1. **方案设计**: `方案场景` → `设备管理` (`导入BOQ` or `新增华为设备`, verify chassis `详细物料清单` subcards) → `逻辑组网` → *(VxLAN only: `流量模型`, exportable as PPT)* → `设备选型` (`iStack`/`CSS`/HRP/counts; confirm BOQ count warning if needed).
2. **工程设计**: `机柜/板位布局` (3U–60U; avoid >100 racks) → `设备命名` (normalize to space-free Hostname via `重新生成名称` or Excel `导出/导入列表`) → `物理组网` *(do NOT export final Visio here — lacks Eth-Trunk/IP labels)* → `设备连线` (general or fine-grained cabling rules) → *(if NCE/CampusInsight: `NCE服务连线`)* → *(if APs exist: `无线AP连线`)*.
3. **网络规划**:
   - `IP地址资源规划`: Dismiss or fill initial `添加IP地址` popup; for VxLAN define `Overlay业务` (VN names/VLANs/subnets) here; **always click `生成IP设备详细信息`** (and re-click whenever any VLAN is later modified!).
   - `堆叠设计` → `互联IP/VLAN设计` (`Eth-Trunk/VLAN` click `生成Eth-Trunk` [+ ERPS/1588v2/TSN for industrial switches]; `互联IP` click `生成IP地址`; `出口IP`) → `热备冗余设计` → `路由设计` (`静态路由` + `动态路由` for non-VxLAN) → *(Traditional only: `设备安全`)* → `对接参数设计` (prefer SNMPv3 SHA2-256+) → *(if AC+AP exist: `WLAN参数设计`)*.
4. **NCE-Campus 规划** *(VxLAN / 云管理 / Industry with NCE or CampusInsight enabled)*: `IP地址设计` → `安装参数设计` → `CampusInsight`.
5. **业务规划**:
   - Traditional: `DHCP设计` → *(side-hung FW only: `NAT设计`)* → `有线业务认证` → `业务随行` → *(AC+AP: `认证模板`)* → `业务安全`.
   - VxLAN / 云管理: `站点配置` → *(AC+AP: `认证模板`)* → *(VxLAN only: `Fabric网络资源` → `VN设计`)* → `业务安全`.
6. **设计输出**:
   - `LLD`: Export **Excel LLD**, **Word LLD**, **Visio `.vsdx`** *(best place to export Visio with full Eth-Trunk/VLANIF/IP labels)*, plus **NCE-Campus / CampusInsight deployment files** if enabled. Handle `导出文件加密方式` modal (`简单模式` / `加密模式`) and `saveAs()` in the same browser script.
   - *(VxLAN / 云管理 only)* `ZTP`: Export **ZTP Excel**.
   - `配置脚本`: Toggle hardening features (`STP`, `端口隔离`, `广播抑制`, `防攻击`, `DHCP snooping`), customize templates if needed, and export `CampusConfig_<Project>_<Timestamp>.zip`.

---

### Phase 4: Verify Exports & Archive Deliverables

Follow [references/post-export-deliverables.md](references/post-export-deliverables.md):
1. Verify downloaded `.xlsx` sheet integrity (24 standard sheets) and inspect `.zip` (`支持复制粘贴（带确认Y）/` and `支持导入设备（不带确认Y）/`).
2. Present the **Post-Export QA Checklist** (space-free `sysname`, single-FW/IPS manual supplements if applicable, WAN/route completeness, SNMPv3 SHA2-256, and replacement of default credentials before deployment).
3. Save only the requested exports to the user-designated private location. Agree on recipients and redaction before sharing or archiving. Configuration exports are review drafts; deploying them requires a separately authorized change.
4. Close or keep browser tabs cleanly via `task.finish({ keep: [...] })`.

When WLAN placement is part of the project, review the `huawei-wlan-planner` AP handoff for the same design phase. Update the planning inventory and uplink/VLAN design from each physical AP and its switch assignment. Compare required PoE ports and switch-side reservations with the available budget by switch. Verify the per-port PoE standard and limits for the actual equipment, and keep estimates or missing assignments pending. Access-point model and counts can feed the BOQ count comparison. AP radio settings and purchase/spare quantities have their own source fields.

For installation or service acceptance, carry the customer’s requirement ID and agreed test target into the appropriate HLD or LLD section. Retain the approved connection table, record observed changes in the as-built LLD, and mark each business test pending until its evidence is available. The Stack includes two fillable tables. [Requirements, installation and acceptance example](https://github.com/cecewu3/cece-agent-skills/blob/main/skills/huawei-network-stack/references/lifecycle-handoff.md)

---

## References, Scripts & Assets

- [scripts/check_env.py](scripts/check_env.py) — Zero-dependency Python pre-flight check for `ego-browser`, Python 3, O3/Uniportal HTTPS reachability, optional skills, Git LFS, and local Office/Visio viewers.
- [references/wizard-steps-and-fields.md](references/wizard-steps-and-fields.md) — Mode visibility matrix, AI mode & full wizard field dictionary, industrial/VxLAN/NCE specifics, and 16 official Industry Delivery Guidebook EDOC links.
- [references/browser-automation-pitfalls.md](references/browser-automation-pitfalls.md) — Verified `ego-browser` workarounds plus all 10 official Huawei eN Master FAQs.
- [references/post-export-deliverables.md](references/post-export-deliverables.md) — Export artifact inventory (24-sheet LLD, Visio, ZTP, NCE files, `.cfg` zip), QA checklist, and repo integration rules.
- [assets/project-intake-template.md](assets/project-intake-template.md) — Pre-flight intake checklist for Phase 0 interviews.

## 客户文件选用

园区总体方案用 A05，勘察和接入余量用 W02。仅双核心、每台接入两条光上联的园区可用 A05 的自动核算，取数需附项目副本。

只做问答时直接回答。需要交付文件时，在已安装的 `huawei-network-stack` 中按 `references/proposal-delivery.md` 选用模板。常用组合为 `--expert huawei-campus-network-planning`，特定阶段用 `--pick` 限定编号。将获准证据和待核项交给主会话统一填写，原厂导出件保留原样。缺少文档组件时给出同字段的文字稿并说明缺口。
