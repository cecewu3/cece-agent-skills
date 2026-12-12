---
name: huawei-ftto-network-planning
description: Plan Huawei F5G-A all-optical campus (FTTO / POL) networks through a structured 4-round requirements interview (grilling gate) and automate Huawei O3 Community's official cloud tool "FTTO Planner@eN Master" (GT202511100001) to perform CAD/PDF floorplan AI room & point recognition, Wi-Fi optical AP simulation, OLT/splitter/ONU selection, HLD BOM & investment comparison (with SCT quoting), and LLD delivery design (building/VLAN/OLT/Wi-Fi/installation ledger/service design) exporting HLD/LLD Excel reports, CAD floorplans, and OLT opening/service CLI scripts. Use whenever the user asks to plan a Huawei FTTO or POL all-optical campus network (hospital, school, hotel, office, manufacturing), upload CAD/PDF drawings for AI optical point/AP placement, generate FTTO BOM/TCO comparison, build OLT/ONU LLD or CLI scripts, or cross-check PON optical link budgets with Huawei O3 tools.
compatibility: Offline requirements and review need only the bundled Markdown. Online export requires an authorized Huawei Uniportal account with access to this O3 tool and a browser supporting its workbench and downloads. Optional local checks use Python 3.8+. Optional network preflight sends anonymous HTTPS HEAD to the supported Huawei websites.
metadata:
  author: wuchenchen
  version: "1.0.0"
  platform: huawei-o3-community
  tool-id: GT202511100001
license: MIT
---

# Huawei All-Optical Campus (FTTO / POL) Network Planning (`FTTO Planner@eN Master`)

[使用说明](README.md) · [来源与改编说明](UPSTREAM.md)

首次用本地工具或切换环境时，在技能目录运行 `python3 scripts/check_env.py --offline`。纯问答可跳过。没有终端或 Python 时标明未检测，先做人工复核。只有选用 Ego Lite 时才改用 `--skip-network` 检查版本。仅在获准检查华为站点连通性时才省略这两个参数。

缺环境时先选已有工具或离线方式。Python 和 Ego Lite 只从可信来源按用户确认的范围补装，装后用上面的对应参数复检。已装华为 Stack 时可用入口的 `scripts/setup_env.py --mode ego` 核对所选浏览器。

Use this skill to design Huawei **F5G-A FTTO / POL** all-optical campus networks end to end through Huawei O3 Community's official cloud platform **FTTO Planner@eN Master** (`tool-id: GT202511100001`, portal `fttoplanner.partner.huawei.com`), covering both **HLD Planning & Estimation** (CAD/PDF AI recognition, optical AP Wi-Fi simulation, BOM/TCO comparison, SCT quoting) and **LLD Delivery Configuration** (OLT/ONU/VLAN/Wi-Fi/service scripts & LLD Excel report).

## Prerequisites, Tool Limits & Compliance Guardrails

1. **Browser choice**: Use the user-approved browser session for this project. The examples use `ego-browser`; use equivalent human-operated or browser automation steps when that API is unavailable.
2. **Authentication & Human Verification**:
   - Never guess passwords, SMS codes, or bypass CAPTCHA / human verification.
   - Hand control to the user for sign-in, SMS, passwords, CAPTCHA and any required legal or privacy terms. The user completes those steps directly in the official interface and resumes the planning session afterward. Never request secrets in chat.
   - If FTTO Planner is unavailable to this account, direct the user to the support or access-request channel shown on the official O3 tool detail page. The user submits the application.
3. **Customer Data Authorization & Platform Policy**:
   - Use synthetic drawings and project names for demonstrations. Before any cloud import, confirm the destination project, specific drawings or ledger, purpose and customer authorization. Keep local-only work offline.
4. **Hard Official Tool Constraints (Surface Early in Phase 0)**:
   - **Industry lock is permanent**: Once a project is created (`医疗`/`教育`/`酒店`/`制造`/`其它`), its selected industry **cannot be modified**.
   - **CAD drawing checklist**: `.dxf`/`.dwg` files must be **AutoCAD 2007+ (`AC1021` or newer)** to avoid garbled Chinese text, have coordinates within **`[-20037508.34, 20037508.34]`**, contain **one building per file**, and split composite point blocks / merge Xrefs beforehand (`.pdf` supported in 2026Q1+). Check the file locally in a CAD viewer or use `scripts/check_env.py --offline --check-drawing <path>` before an authorized upload.
   - **PON optical power budget is NOT auto-verified by FTTO Planner**: For high split ratios (`1:32`/`2:32`/`1:64`), long fiber runs (`> 500 m`), or `Type B` (`2:N` +0.3–0.5 dB loss) / `Type C` protection, cross-check attenuation via O3 Market **`华为产品工具专区 → PON链路预算器`** (Huawei Optical Info-Finder) ensuring `total loss + 3 dB margin <= optical module budget`.
   - **LLD Installation Ledger (`工装台账`) strict rules**: `OLT名称*` must match `OLT管理` verbatim; `设备名称*` (ONU description) **forbids Chinese characters** (1–128 ASCII chars); `楼栋/楼层/房间` must match `楼栋管理` verbatim so VLANs bind automatically.
   - **Never unlock LLD config after deployment**: Official LLD guide warns that once generated OLT scripts are pushed to live devices, clicking `解锁配置` corrupts future incremental script indices.
5. **Security & Hardening Guardrail (Verified in Live Exports)**:
   - FTTO Planner's default OLT opening script enables **Telnet** (`sysman service telnet enable`), opens SSH/Web-proxy/SNMP on `any-interface`, disables `security anti-ipattack`/`anti-icmpattack`, and sets `undo idle-timeout`. **Always flag these in Phase 4 QA** so engineers harden the script and rotate default passwords before production rollout.
6. **Official Documentation Auto-Lookup (Never Guess Huawei Specs)**:
   - Consult bundled `references/` first (compiled from official HLD/LLD guides, 8 FAQs, 120-model ONU template, and live 2026 walkthrough).
   - For unfamiliar OLT/board/ONU/optical module specs, consult Huawei Optical Info-Finder (`info.support.huawei.com/ta/infofinder/`) or the O3 tool detail page (`id=GT202511100001`: `指导手册` / `工具FAQ` / `相关文档`). Never fabricate model codes or CLI syntax.

---

## End-to-End Workflow

### Optional checks for online work and drawings

For the optional local checker, use Python 3.8+ from this skill directory (the launcher may be `python` or `py` on Windows). `--skip-network` suppresses the HTTP probes. The checker tests the `ego-browser` CLI specifically. Offline interviewing and human-operated browsing do not require this CLI.

```bash
python3 scripts/check_env.py --skip-network
# Optional local check for a user-selected drawing:
python3 scripts/check_env.py --offline --check-drawing "building.dxf"
```

- **Online requirements**: an account with FTTO Planner access and a browser that can reach O3, Uniportal and the FTTO workbench.
- **Optional (`OPT`)**: Optical Info-Finder (`info.support.huawei.com`) reachability for `PON链路预算器`, `grilling` skill, Git + Git LFS, and local Excel/CAD/PDF viewers.

If browser automation is unavailable, continue offline or give the user the corresponding manual workbench steps. Signed-in access to this exact O3 tool is required for online export.

---

### Phase 0: Pre-Flight Requirements Interview Gate (`grilling` Protocol)

**Never start browser automation on an underspecified FTTO request.** Clarify all unresolved decisions using the **dependency-tree frontier interview** protocol (follow `grilling` if installed; otherwise apply these rules directly):

1. **Discover Local Facts First**:
   - Read only the inputs the user identified for this project. Keep client data locally unless the user authorizes sending the specific data or files to this O3 project. Use a manual parameter table when uploads are out of scope.
2. **Interview in 4 Dependency-Tree Frontier Rounds** (structured per [assets/project-intake-template.md](assets/project-intake-template.md)):
   - Ask only the current frontier whose prerequisites are settled. Number each question and attach a recommended default (`➡️`):
     ```markdown
     ❓ **Q1** - **<决策项标题>**: <问题说明与可选项>

     ➡️ <推荐默认值与理由>
     ```
   - **Round 1 — Compliance, Industry & Scope**: Customer data authorization status (`否` demo/desensitized vs `是` authorized), `项目类型` (`商业`/`分销`), **locked industry** (`医疗`: 三级/二级医院; `教育`: 高教/普教/职教; `酒店`: 标准型酒店; `制造`: 高密/低密/JG制造; `其它` 通用办公), project name, Country + `省份 - 地市`, and target workflow (`仅 HLD` / `仅 LLD` / `HLD → LLD 全流程`).
   - **Round 2 — Drawings & HLD Scenario**: With drawings (`.dxf`/`.dwg` AC1021+ or `.pdf` → `网络规划` / `光AP规划` / `信息点规划`; validate CAD 5-point checklist and weak-current room presence) vs Without drawings (`详配概算` / `简配概算` + building count/distance/floor height); confirm `典配模板` (`标准 GPON` / `增强 XGSPON`), `网络防护类型` (`Type B` / `Type C` / `无保护`), and `组网方案` (`融合组网` / `独立组网`).
   - **Round 3 — PON Architecture, Splitting & Optical Budget**: Public-area splitter location (`楼栋`/`楼层`), target split ratio (`1:8`/`1:16`/`1:32`/`2:8`/`2:16`/`2:32`), OLT optical module class (`B+`/`C+`/`N1`/`N2a`/`E1`), max fiber distance & splice/connector counts (flagging `PON链路预算器` cross-check if `>= 1:32` or `> 500 m`), and whether to trigger SCT quoting (`创建报价`).
   - **Round 4 — LLD OLT/ONU/Wi-Fi/VLAN & Deliverables**: OLT model (`EA5800-X2/X7/X15/X17`), control & PON service boards, protection (`Type-B 双归属`/`单归属`/`无保护`), management VLAN/IP/mask/gateway & uplink LAG, business VLAN systems, Wi-Fi templates (`SSID`/`安全模板`/`VAP`/`AP组`, noting non-open auth requires manual AAA/Radius supplement), ONU models & ASCII installation ledger (`工装台账`), plus desired exports & local save path.
3. **Hard Confirmation Gate**:
   - Once the frontier is empty, print a concise **《FTTO Planner 规划参数确认表》** and **wait for explicit user confirmation** before Phase 1.
4. **Fast-Path Escape Hatch**:
   - Skip multi-round grilling **only** if the user explicitly asks for a quick default demo/rehearsal; still state assumed desensitized defaults before running.

---

### Phase 1 & 2: O3 Login, Launch & Project Creation

1. Open `https://cn.o3community.huawei.com/cn/zh/tool/1774636779194290177` (reload once if stuck on `LOADING` > 25s). If not signed in, authenticate via Uniportal (`handOff()` for password/SMS/CAPTCHA).
2. In the tool market iframe (`华为企业服务工具`), search **`FTTO`** → click **`FTTO Planner@eN Master`** (`id=GT202511100001`) to open its detail page → click **`运行`** (launches standalone SPA `https://fttoplanner.partner.huawei.com/AnOpticalPlanPortalWebsite/`).
3. On first visit, hand the official `声明` to the user to review and sign personally. Resume at `我的工作台 → 新建项目` only when a new online project was requested.
4. Enter the confirmed `商业`/`分销` project type, industry, name, country and city. The user verifies the irreversible industry selection and confirms creation in the official UI. Leave `项目组成员` empty unless the user explicitly authorizes project access for the named accounts.

> See [references/browser-automation-pitfalls.md](references/browser-automation-pitfalls.md) for all verified iframe selectors, modal traps, download sequencing, and official FAQs.

---

### Phase 3: Execute Planning in FTTO Planner

Inspect frame elements via `page.snapshot({ scope: "subtree", root: "@<iframeRef>" })`. Full field matrices and verified OLT/board/120-ONU catalogs are in [references/hld-lld-workflow-and-fields.md](references/hld-lld-workflow-and-fields.md).

#### Track A: `HLD规划概算` (`/AnPolPlanWebsite/`)
1. **3-Step Scenario Wizard**: Select `有图纸` (`网络规划` / `光AP规划` / `信息点规划`) or `无图纸` (`详配概算` / `简配概算`) → explicitly click a scenario card before clicking `下一步` → configure `典配模板`, `网络防护类型`, `组网方案` → `进入项目`.
2. **With Drawings (`信息还原 → 规划方案`)**:
   - `图纸导入`: Once the user confirms authorization for each named file and target project, upload one building per `.dxf`/`.dwg`/`.pdf` and use `上传并解析`. Organize the building tree before floor division, verify `比例尺` and run `启动划分`.
   - `数据提取`: Configure point mapping (`自动映射` / `手工映射` / custom info blocks max 10 per selection) + `建筑识别` (`房间` min area, `墙体` layers & obstacle material/thickness, `桥架` layers) → `自动提取` → verify room types and **ensure every floor has at least one `弱电间`**.
   - `规划方案`: Choose `从数据提取同步` or `根据典配配置计算` → `自动规划` → run **无线仿真** (`启动仿真` → `识别共覆盖光AP` → verify `覆盖满足度`) → manually fine-tune points/ONUs/cables and click `保存`.
3. **Without Drawings (`建筑配置`)**: Edit building count, distance to central room (m), floor height (m), and room/point counts (or `启动概算` for `简配概算`), then click `刷新`.
4. **Investment Comparison & Report Export (`投资对比` → `报告导出`)**:
   - Open `参数配置` → verify `FTTO场景` (splitter location `楼栋`/`楼层`, OLT models/boards, slot redundancy, `网络侧设备双归保护`) → `保存并概算` → confirm clear-old-data modal → **wait for the async `投资概算` progress dialog (`1% → 100%`) to complete**.
   - `创建报价` creates an SCT quotation. Ask for explicit authorization covering this project and the data sent to SCT before using it. Otherwise leave absent prices marked pending.
   - Open `报告导出` → toggle desired reports (and `合并原图纸` for CAD overlays) → arm download + click `生成并下载文件` → `saveAs()` in the same script.

#### Track B: `LLD交付配置` (`/AnPolDesignWebsite/`, `POL Designer`)
Switch to top-bar **`LLD交付配置`** and proceed strictly top-to-bottom:
1. **`楼栋管理`**: Click `同步HLD数据` or `批量添加` (`楼栋` → `楼层` → `房间` with room types).
2. **`VLAN规划`**: Maintain `业务系统`, add VLAN IDs, and bind locations (single / batch contiguous `预分配` / batch location).
3. **`OLT管理`**: `添加OLT` → Step 1 pick `EA5800-X17/X15/X7/X2`, exact OLT name, protection (`Type-B 双归属`/`单归属`/`无保护`), **real control board + PON service boards** (never leave all `假面板`) → Step 2 fill `管理VLAN`/IP/mask/gateway, uplink `链路聚合组`, and optional `软AC`/`网管`/`SNMP` → `保存` → click action icon #2 to preview and **`下载脚本`（OLT 开局脚本）**.
4. **`WIFI配置`**: Configure `SSID模板` → `安全模板` → `VAP模板` → `AP组` (when optical APs are used).
5. **`工装台账`**: Click `下载工装台账模板` → fill 15 columns (`OLT名称*` exact match, ASCII `设备名称*`, valid ONU model, SN, `楼栋/楼层/房间`, `网口划分*`) → `导入工装台账` only with authorization for that file and target project.
6. **`业务设计`**: Run `场景模式设计` (recommended) or `模板模式设计` (DBA/Line/Service templates + GEM PORT verification) → `配置生成` to download main & standby OLT service scripts.
7. **`报告管理`**: Click `生成报告` → wait for status `成功` → download `<ProjectName>_LLDReport_<Timestamp>.xlsx`.

---

### Phase 4: Verify Exports, Cross-Check Optical Budget & Deliver QA

Follow [references/post-export-deliverables.md](references/post-export-deliverables.md):
1. Verify downloaded HLD `.zip` (`01_配置清单` 4 sheets + `02_投资对比` 3 sheets + optional CAD/physical table), LLD `.xlsx`, and OLT `.txt` scripts using Python stdlib.
2. When split ratio `>= 1:32`, distance `> 500 m`, or `Type B/C` is used, cross-check link attenuation with O3 **`华为产品工具专区 → PON链路预算器`** (`info.support.huawei.com/ta/infofinder/`) confirming `>= 3 dB` margin.
3. Present the **8-Item Post-Export QA Checklist** — prominently flagging **OLT opening script security hardening** (disable Telnet, restrict `any-interface`, review `anti-ipattack`/`anti-icmpattack`, restore `idle-timeout`, rotate default passwords, enforce SNMPv3 SHA2-256+, supplement non-open Wi-Fi AAA/Radius, verify SCT pricing, and never unlock deployed configs).
4. Save only the requested exports to the user-designated private location. Agree on recipients and redaction before sharing or archiving. Configuration exports are review drafts; deploying them requires a separately authorized change. Close the project tabs at the user’s request.

---

## References, Scripts & Assets

- [scripts/check_env.py](scripts/check_env.py) — Zero-dependency Python pre-flight check (tools, O3/FTTO/Info-Finder HTTPS reachability, and `--check-drawing` CAD AC1021 & coordinate validator).
- [references/hld-lld-workflow-and-fields.md](references/hld-lld-workflow-and-fields.md) — Complete HLD & LLD workflow, 5 HLD scenarios, CAD 5-point checklist, OLT/board/120-ONU catalog, 15-column installation ledger spec, and `PON链路预算器` cooperation rules.
- [references/browser-automation-pitfalls.md](references/browser-automation-pitfalls.md) — Verified `ego-browser` selectors, modal/iframe pitfalls, and all 8 official Huawei FTTO Planner FAQs.
- [references/post-export-deliverables.md](references/post-export-deliverables.md) — Export artifact inventory, Python stdlib validator, 8-item Post-Export QA checklist (with real OLT script hardening findings), and repo archival rules.
- [assets/project-intake-template.md](assets/project-intake-template.md) — Phase 0 structured requirements intake template.

## 客户文件选用

光路设计用 B09，按光路、方向和波长记录损耗与余量。施工后的物理端点另用 W06。

只做问答时直接回答。需要交付文件时，在已安装的 `huawei-network-stack` 中按 `references/proposal-delivery.md` 选用模板。常用组合为 `--expert huawei-ftto-network-planning`，特定阶段用 `--pick` 限定编号。将获准证据和待核项交给主会话统一填写，原厂导出件保留原样。缺少文档组件时给出同字段的文字稿并说明缺口。
