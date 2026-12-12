---
name: huawei-datacom-advisor
description: Query official Huawei datacom ground-truth specs, BOM/optical transceiver compatibility, hardware power/weight, iStack/CSS switch stacking, CloudEngine (CE) interface splitting, AC-AP version mapping, recommended VRP/YunShan versions, PoE & remote-module distance calculations, step-by-step troubleshooting, single-feature CLI micro-scripts, and product icons via Huawei Info-Finder (数小通) and O3 "华为产品工具专区" (14 micro-tools). Trigger for Huawei specs, 光模块选型/BOM, 堆叠连线, CE接口拆分, AC-AP配套, 推荐版本, EOM/EOS, PoE功耗/拉远距离计算, 硬件功耗重量, 快速选型/对比, 命令/告警/日志/MIB/License查询, 故障启示录, 单功能小脚本, or 产品图库/图标, including pre-checks before planning. Do NOT use for full campus/DCN/FTTO/SD-WAN LLD planning, full competitor config translation, or routine/QA inspection (use huawei-*-network-planning, huawei-config-translation, or huawei-network-inspection).
compatibility: Use an ordinary browser or an authorized browser integration for online queries. The optional ego-browser environment check uses Python 3.8+ standard library. Restricted Info-Finder and O3 tools require suitable Huawei account permissions. Optional network preflight sends anonymous HTTPS HEAD to the supported Huawei websites.
metadata:
  author: wuchenchen
  version: "1.0.0"
  platform: huawei-infofinder-and-o3
  tool-count: "14"
license: MIT
---

# Huawei Datacom Official Advisor (华为数通官方参数核查、选型与排障助手)

[中文使用指南](README.md) · [来源与改编说明](UPSTREAM.md)

首次用本地工具或切换环境时，在技能目录运行 `python3 scripts/check_env.py --offline`。纯问答可跳过。没有终端或 Python 时标明未检测，先做人工复核。只有选用 Ego Lite 时才改用 `--skip-network` 检查版本。仅在获准检查华为站点连通性时才省略这两个参数。

缺环境时先选已有工具或离线方式。Python 和 Ego Lite 只从可信来源按用户确认的范围补装，装后用上面的对应参数复检。已装华为 Stack 时可用入口的 `scripts/setup_env.py --mode ego` 核对所选浏览器。

Use this skill as the **authoritative Huawei datacom ground-truth lookup engine** aggregating 14 high-frequency official micro-tools across **Huawei Info-Finder (数小通, `info.support.huawei.com`)** and **O3 Community「华为产品工具专区」**. It serves both standalone single-point engineering queries and pre-check validation for downstream network planning, migration, and inspection skills.

## Trigger & Skill Boundary Matrix

Keep clear handoff boundaries with sibling Huawei skills so each task lands on the right tool:

| User Need | Use This Skill? | Route To |
| --- | --- | --- |
| Single-point spec / BOM / optical module / PoE / stacking / CE port-split / AC-AP / version / command / alarm / MIB / License / Fault Insights / micro-script / product icon lookup | **Yes (`huawei-datacom-advisor`)** | Execute directly below |
| Pre-flight fact & hard-constraint check before designing a campus, DCN, FTTO, or SD-WAN network | **Yes (Pre-Check)** | Run this skill first, then pass Phase 4 handoff summary to the planning skill |
| End-to-end Campus / DCN / FTTO / SD-WAN LLD, Visio `.vsdx`, ZTP, and full-network `.cfg` generation | **No** | `huawei-campus-network-planning` / `huawei-dcn-network-planning` / `huawei-ftto-network-planning` / `huawei-sdwan-network-planning` |
| Full third-party or legacy device config migration & cutover diff audit | **No** | `huawei-config-translation` |
| Routine network health inspection (`.nic` / NetCareCloud) or project delivery QA (`工程质量检查`) | **No** | `huawei-network-inspection` |

## Zero-Hallucination & Compliance Guardrails

1. **Public queries first**. Use the official Info-Finder public entry for a public query. The permissions matrix distinguishes the main tools from separately restricted features. Verify availability against the current page.
2. **User-operated authentication and consent**. At login, MFA, CAPTCHA, legal terms or customer-data declarations, hand the official page to the user. They enter credentials, read terms and decide in the UI. Keep secrets, session cookies, codes and keys out of chat, reports, logs and scripts.
3. **Zero Fabrication Red Line**: Every device model, 8-digit BOM code, optical transceiver spec/distance/wavelength, mixed-stack compatibility rule, CE interface split rule, AC-AP version pair, recommended VRP/YunShan version, EOM/EOS date, and PoE/cable calculation **must come from a live official tool query**. If a tool is permission-locked (`lvl=3/4`) and the user cannot log in, apply the documented fallback where available and mark any unverified fact explicitly as **`[待人工核对]`**.
4. **Scope of a query**. Use the model, version, BOM, alarm ID or other minimum necessary input. Give cloud tools only generic or synthetic parameters. If the task requires sending project-specific data, creating a cloud job or exporting a project result, confirm the authorized files/fields, destination and actions first. Produce configuration snippets for engineer review. Deployment is a separate change. Browser API examples refer to ego-browser when available. With an ordinary browser follow the equivalent UI steps; in chat ask for the official result as a sanitized excerpt and mark its provenance.

---

## Workflow

### Pre-Flight: Local Environment Check

For an ego-browser automation session, the optional checker inspects the local CLI and by default probes Huawei HTTPS endpoints. From this skill directory, local-only checks use:

```bash
python scripts/check_env.py --skip-network
```

Use your installed Python 3.8+ launcher. For manual browser queries follow the tool links directly. Check the live page for service availability and permissions; a reachable HTTPS host does not establish account access.

---

### Phase 0: Lightweight Minimum-Parameter Gate

Single-point lookups should stay fast and low-friction — **do NOT run a heavy 4-round planning interview**.

1. **Extract Known Facts First**: Read only the user-designated files or excerpts. Pull out the model, BOM, software version, port speed, distance or PD wattage needed for the selected tool. Use generic alarm names or codes when querying about a log.
2. **Execute Immediately If Minimum Inputs Are Complete**: If all required fields for the routed tool(s) are already known, jump straight to Phase 1–3.
3. **Ask Only Missing Minimum Inputs (or Batch Scope)**: Only pause when a required parameter is missing or ambiguous (e.g., exact switch sub-model for stacking, PD wattage + cable distance for PoE, or multi-device batch priority). Ask concise numbered questions with concrete `➡️` defaults:
   ```markdown
   ❓ **Q1** - **<缺失必填参数>**: <简明说明与可选项>

   ➡️ <推荐默认值与理由>
   ```

**Minimum Required Inputs by Scenario**:
- **Specs / Hardware Config / Recommended Version / EoX / Gallery**: Exact model or 8-digit BOM (+ software version if checking feature specs).
- **Optical Module Query**: Transceiver model/BOM, OR target switch/board + required speed/distance/fiber type (SMF/MMF).
- **Stack Assistant**: Switch exact model, software version, stack type (`iStack`/`CSS`), cabling preference, and peer model if mixed stacking.
- **CE Interface Split**: CloudEngine exact model (e.g., `CE6865-48S8CQ-EI`) + target high-speed port (`40GE`/`100GE`/`400GE`).
- **AC-AP Mapping**: AC model + AC version + target AP family (or AP model for reverse lookup).
- **PoE Power Calc**: Cable type (`Cat5E`/`Cat6`/`Cat6A`), voltage (`54V`/`48V`), cable length (m), per-PD max wattage (W), PD count (per PD type).
- **Remote Module Distance Calc**: Power tier (`一级供电场景` vs `二级供电场景`) + remote PD actual max load wattage (W — not PSE 30W).
- **Troubleshooting / Micro-Script**: Product model/version + exact alarm/log/symptom or single-feature requirement.

---

### Phase 1: 14-Tool Routing Table

Route the user's request to one or more tools below (full URLs, auth levels, and fallbacks in [references/tool-catalog-and-auth-matrix.md](references/tool-catalog-and-auth-matrix.md)):

#### Group A — Specs, Selection, Hardware & Optical Modules
*(Playbooks: [references/specs-hardware-optics-poe-guide.md](references/specs-hardware-optics-poe-guide.md))*

| # | Official Tool | Primary Entry | Auth | Best For |
| --- | --- | --- | --- | --- |
| 1 | **数据通信产品 Info-Finder** | `.../info-finder/vue/zh/enterprise/index` + 8 sub-tools (`speccenter/query`, `hardwarecenter`, `license-control-items/query`, `commands`, `alarms`, `logs`, `mib`, `eom-eofs-and-eos-date`) | Public (`lvl=1`), except `EoX` (`lvl=3`) | Software/hardware specs, CLI syntax, alarms, logs, MIB OIDs, License BOMs, EOM/EOFS/EOS dates |
| 2 | **数据通信产品快速选型** | `.../info-finder/vue/intelligent-assistance/quick-selector/zh/index` | Login (`lvl=4`) | Filter candidate Huawei models by port/throughput/PoE criteria *(fallback: public `speccenter`)* |
| 3 | **数据通信产品产品比较** | `.../info-finder/vue/tool/zh/enterprise/speccompare` | Login (`lvl=4`) | Side-by-side multi-model/part comparison *(fallback: pull each model in public `speccenter`)* |
| 4 | **数据通信产品硬件配置** | `.../info-finder/vue/tool/zh/enterprise/hardware-configuration-tool` | Public (`lvl=1`) | Chassis/slot diagram, max power (W), heat dissipation (BTU/h), weight (kg) |
| 5 | **光模块查询工具** | `.../info-finder/vue/tool/zh/enterprise/hardwarecenter` *(+ `compatQuery` `lvl=4` / O3 zone)* | Public (`lvl=1`) | Transceiver BOM, wavelength, Tx/Rx power, sensitivity, distance, compatible boards |

#### Group B — Engineering Hard Constraints & Calculators
*(Playbooks: [references/engineering-ops-tools-guide.md](references/engineering-ops-tools-guide.md) & [references/specs-hardware-optics-poe-guide.md](references/specs-hardware-optics-poe-guide.md))*

| # | Official Tool | Primary Entry | Auth | Best For |
| --- | --- | --- | --- | --- |
| 6 | **数据通信产品交换机堆叠助手** | `.../info-finder/vue/tool/zh/enterprise/virtual` | Public (`lvl=1`) | S/eKit/FutureMatrix iStack & CSS mixed-stack rules, cabling, STEP1–4 CLI, PDF export |
| 7 | **数据通信产品接口拆分** | `.../datacommunication_tool/interface_split_tool/cn/index.html` | Public (`lvl=1`) | CloudEngine (CE) split types (`4*25GE` etc.), dynamic-split exceptions, feature mutex, CLI |
| 8 | **数据通信产品AC-AP配套关系查询** | `.../info-finder/tool/zh/enterprise/ac-ap-mapping` | Public (`lvl=1`) | Bidirectional AC↔AP version compatibility matrix (WAC, Leader AP, native AC switch/AR) + Excel export |
| 9 | **数据通信产品推荐版本查询** | `.../info-finder/tool/zh/enterprise/recommeded-product-version` *(sic)* | Login (`lvl=4`) | Official recommended main VRP/YunShan software version & recommended patch (SPH/HP) |
| 10 | **数据通信产品PoE功耗计算** | `.../info-finder/vue/tool/zh/enterprise/PoE` | Public (`lvl=1`) | Exact `802.3at` & `802.3bt` PSE power budget across mixed PD rows, cable AWG & voltage |
| 11 | **远端模块拉远距离计算工具** | `.../network/ptmngsys/Web/poe_length_cal/index.html?recrand=1657250165946&lang=zh` | Public (`lvl=1`) | Tier-1 / Tier-2 hybrid-cable & Cat5E max PoE extension distance (m) for remote modules/APs |

#### Group C — Troubleshooting, Micro-Scripts & Product Graphics
*(Playbooks: [references/engineering-ops-tools-guide.md](references/engineering-ops-tools-guide.md))*

| # | Official Tool | Primary Entry | Auth | Best For |
| --- | --- | --- | --- | --- |
| 12 | **数据通信产品故障启示录** | O3 `华为产品工具专区` → 故障启示录 *(+ public Info-Finder `alarms`/`logs`/`commands`)* | O3 Login *(Info-Finder helpers Public)* | Interactive Step-by-Step troubleshooting trees & diagnostic log collection *(old `/tsrev_*` URLs are 404)* |
| 13 | **脚本制作工具** | O3 `华为产品工具专区` → 脚本制作工具 *(or O3 智能助手 → 配置脚本生成)* | O3 Login | Single-feature CLI snippet generation (always cross-check syntax via public `commands`) |
| 14 | **数据通信产品产品图库** | `.../info-finder/vue/tool/zh/enterprise/product-image-gallery` | Public (`lvl=1`) | Official NE icons, HD PNGs & 3D models *(note: legacy `.vss` Visio stencils are officially sunsetted)* |

---

### Phase 2 & 3: Live Query Execution & Verified Automation Guardrails

Before automating any tool, review [references/browser-automation-pitfalls.md](references/browser-automation-pitfalls.md). Key traps to avoid:

1. **Element Plus Dropdowns (`交换机堆叠助手`, `PoE功率计算`)**: Always locate via `el-form-item` → `el-select__wrapper`, then resolve options strictly inside the `ul` referenced by `[role="combobox"]`'s `aria-controls` ID (never query global `.el-select__popper`, which retains stale closed poppers).
2. **`交换机堆叠助手` Result Extraction**: Results render inside a nested **`iframe`** with `STEP1–4` collapsed by default — snapshot the iframe subtree, click **`全部展开`**, and optionally save the official **PDF `下载`** link.
3. **JSP/jQuery Autocomplete (`AC-AP`, `接口拆分`, `命令/告警/日志/MIB`)**: `fill()` does not trigger suggestions — use **`keyboard.type()`** and click the full breadcrumb candidate (e.g., `无线局域网>AC>AC6000>AC6508` or `CE6800 > CE6865-48S8CQ-EI`). On `AC-AP`, you **must** also tick a `FIT AP款型&版本筛选` group before the matrix appears.
4. **Ant Design Vue (`规格查询`) & `硬件中心`**: On `speccenter/query`, click the `comboboxgrouping` ref (placeholder is a sibling `span`) and click the candidate rendered at the end of `<body>`. On `hardwarecenter`, enter a keyword or select `产品筛选` first (`部件筛选` is `disabled` initially).
5. **Restricted tools**. For selection or comparison, use public specifications when the account lacks access and identify those sources in the result. For a locked recommended release or lifecycle date, mark `[待人工核对]`. When an exact official result is unavailable, list the missing input or evidence and offer the corresponding manual lookup.

---

### Phase 4: Structured Delivery & Upstream Skill Handoff

1. Format findings using [assets/datacom-verification-report-template.md](assets/datacom-verification-report-template.md): include **official source tool & URL**, **query date**, **exact model/BOM/version**, **ground-truth table**, **engineering hard constraints & caveats** (e.g., non-dynamic split port exceptions, mixed-stack exclusions, VSS stencil sunset, 48V DC voltage-drop warning), and explicit **`[待人工核对]`** markers for any unverified/locked items.
2. When invoked as a pre-check for a downstream planning, translation, or inspection task, include Section 4 (**下游交接摘要**) so the next skill can ingest verified BOMs, versions, PoE budgets, and stack/split constraints directly into its Phase 0.
3. Close only the browser tabs opened for this query, unless the user wants to keep a result open. Ask before sharing any customer-specific report outside the approved workspace.

---

## References, Scripts & Assets

- [scripts/check_env.py](scripts/check_env.py) — Zero-dependency Python pre-flight check for Python 3, `ego-browser`, HTTPS reachability to Info-Finder / O3 / Uniportal, and companion Huawei skills.
- [references/tool-catalog-and-auth-matrix.md](references/tool-catalog-and-auth-matrix.md) — Verified 14-tool real URL catalog, `publishLevel` public-vs-login matrix, Info-Finder 8-subtool map, export capabilities, and locked-tool fallback paths.
- [references/specs-hardware-optics-poe-guide.md](references/specs-hardware-optics-poe-guide.md) — Hands-on playbooks for Info-Finder specs/CLI/alarms/logs/MIB/License/EoX, Quick Selector, Product Compare, Hardware Config (power/heat/weight), Optical Transceiver / Hardware Center, PoE Power Calculator, and Remote Module Distance Calculator.
- [references/engineering-ops-tools-guide.md](references/engineering-ops-tools-guide.md) — Hands-on playbooks for Switch Stack Assistant (8-level cascade + iframe + PDF), CE Interface Split, AC-AP Mapping, Recommended Version, Fault Insights, Script Maker, and Product Gallery (VSS sunset notice).
- [references/browser-automation-pitfalls.md](references/browser-automation-pitfalls.md) — 10 empirically verified `ego-browser` DOM/UI traps (including `aria-controls` helper pattern) and WAF/login `handOff()` guardrails.
- [assets/datacom-verification-report-template.md](assets/datacom-verification-report-template.md) — Structured official verification report & downstream planning handoff template.

## 客户文件选用

设备核参交付 A03。注明完整型号、版本、查询日期和原厂章节，采购审单另选 A04。

只做问答时直接回答。需要交付文件时，在已安装的 `huawei-network-stack` 中按 `references/proposal-delivery.md` 选用模板。常用组合为 `--expert huawei-datacom-advisor`，特定阶段用 `--pick` 限定编号。将获准证据和待核项交给主会话统一填写，原厂导出件保留原样。缺少文档组件时给出同字段的文字稿并说明缺口。
