---
name: huawei-sdwan-network-planning
description: Plan Huawei enterprise SD-WAN for multiple hubs and branches, including CPE selection, underlay and overlay VPNs, and zero-touch provisioning. Use for offline requirements and topology review or authorized Huawei O3 planning and export of Excel LLD and Word controller guidance (GT2021121404).
compatibility: Offline planning works in chat or by hand. Official exports require a valid Huawei Uniportal / O3 Community account entitled to SD-WAN规划设计@eN Master (GT2021121404) and a browser supporting nested iframes and downloads. Use ego-browser, Chromium automation or the official UI. Python 3.8+ supports optional local checks; the grilling skill is optional. Optional network preflight sends anonymous HTTPS HEAD to the supported Huawei websites.
metadata:
  author: wuchenchen
  version: "1.0.0"
  platform: huawei-o3-community
  tool-id: GT2021121404
license: MIT
---

# Huawei SD-WAN Network Planning & LLD Generation (O3 社区 · SD-WAN规划设计@eN Master)

Use this skill to plan Huawei enterprise SD-WAN networks. Work offline in chat or on designated local files for requirements and design review. An authorized Huawei O3 session can additionally produce the official bilingual Excel LLD and the Chinese Word controller guide. [使用指南](README.md) · [来源与改编说明](UPSTREAM.md)

首次用本地工具或切换环境时，在技能目录运行 `python3 scripts/check_env.py --offline`。纯问答可跳过。没有终端或 Python 时标明未检测，先做人工复核。只有选用 Ego Lite 时才改用 `--skip-network` 检查版本。仅在获准检查华为站点连通性时才省略这两个参数。

缺环境时先选已有工具或离线方式。Python 和 Ego Lite 只从可信来源按用户确认的范围补装，装后用上面的对应参数复检。已装华为 Stack 时可用入口的 `scripts/setup_env.py --mode ego` 核对所选浏览器。

## Prerequisites, Tool Boundaries & Compliance Guardrails

1. **Browser Choice & Session Isolation**:
   - Use an authorized browser session or give the operator the steps for their browser. A dedicated tab is enough. With ego-browser, an optional taskSpace can keep this run separate.
2. **Authentication & Verification**:
   - The account holder completes passwords, SMS codes, CAPTCHA and identity checks directly in the official Huawei interface. Keep verification and export secrets out of chat, recordings, screenshots and reports.
   - Pause automation during sign-in. Use the client’s handoff feature if available, or name the official page and wait for the operator to regain the authenticated session.
3. **Project Data Compliance**:
   - Use only synthetic inputs for a demo without customer authorization. For real data, confirm the authorized inputs, O3 project, processing site and purpose before transmitting anything. The responsible user selects the truthful customer-data declaration and personally reviews and accepts applicable legal terms in the official UI.
   - `项目名称` must be `>= 6` characters and must **not** contain `test`, `TEST`, or be pure digits.
4. **Verified Tool Scope & Limits (Surface Early in Phase 0)**:
   - **Reference-Site ("示范站") Cap**: The wizard supports **`1–8` HUB sites**, **`1–8` RR sites**, and **`1–10` Branch (Spoke) sites** (legacy FAQ mentions 4 branches; live `V100R025C00` supports up to 10). When a customer has `> 10` branches, plan representative **示范站 (template sites)** in the tool and reuse their templates across remaining branches (Official FAQ #1).
   - **Topology Model**: The online wizard models **Hub-Spoke** (with optional `分支互通HUB` and `HUB间互通` toggles per VN). If the customer requires Full-Mesh or Regional Hub-Spoke, document the delta in Post-Export QA and adjust the Overlay topology / NCE-Campus policy manually.
   - **HUB HA Lock**: HUB sites default to locked **`双网关`**; Spoke sites support switching between **`单网关`** and **`双网关`**.
   - **Inter-CPE VLAN Rule**: `CPE互联链路 VLAN ID 数量 = 站点可加入的部门(VN)数量 + 1（公网VPN）` — cannot be modified after site activation on NCE-Campus, so size it up front.
   - **Export Scope**: This tool exports **`Excel LLD` (`.zip` with ZH & EN 28-sheet workbooks)** and **`Word LLD` (Chinese `SD-WAN控制器操作指导书.docx` only; English UI does not export Word)**. Unlike Campus eN Master, it has **no** separate Visio `.vsdx` or VRP `.cfg` export tab; sheets `3.1 流量策略设计` (QoS/ACL/Traffic Steering), `3.2 安全策略设计` (URL/FW/IPS), `3.3 应用管理`, and `3.4 CLI命令行管理` are post-export supplement templates.
   - **Sequential Navigation Only**: Always advance step by step using `下一步` / `完成`; never jump across stages via the left sidebar.
5. **Security & Crypto Hygiene**:
   - Keep **IPSec encryption `ON`** for all `Internet` routing domains; only consider `OFF` on trusted private `MPLS` links when explicitly justified by business/security policy.
   - Exported LLDs can contain default or planned credentials. Retain encrypted export for customer or sensitive material. The operator enters the export password privately. Keep unredacted files in the authorized local location and plan rotation with the deployment owner.
6. **Official Documentation Auto-Lookup (Never Fabricate Specs)**:
   - Never invent Huawei AR / NetEngine CPE models, SRU main control boards, port layouts, or NCE-Campus ports.
   - Check bundled `references/` first, then official Huawei Support SD-WAN product docs (`https://support.huawei.com/enterprise/zh/enterprise-network-solution/sd-wan-pid-22584369?category=product-documentation-sets`), or the live O3 detail page (`id=GT2021121404`) tabs (`指导手册` / `工具FAQ` / `相关文档`). State any unverified gap explicitly.

---

## End-to-End Workflow

### Pre-Flight: Local Environment Check by Task

Offline intake and review need only the material the user designates. Return the parameter sheet, supporting evidence and open items in chat. A checklist can be completed by hand. For a trusted installed copy, an optional preflight from its directory skips outbound network probes:

```bash
python3 scripts/check_env.py --skip-network
```

Run only the checks required for the selected task. If probes are enabled they can contact the official Huawei O3 and Uniportal services. Check the project’s actual processing region.

- **Official generation**:
  1. Use an existing authorized browser or the operator’s official UI for nested iframes and downloads. Ego Lite / ego-browser is one automation option.
  2. The account holder needs HTTPS access to the official service for the permitted processing site.
  3. Verify that account has access to “SD-WAN规划设计@eN Master” (`GT2021121404`).
- **Optional local tools**:
  - Python 3.8+ runs the preflight and can check readable ZIP/Office files with the standard library.
  - The `grilling` skill is optional; the four interview rounds below can also run directly.
  - Excel, Word, WPS or LibreOffice can review the exported policy sheets and controller guide.
  - Git and Git LFS apply only to separately authorized archival of an approved copy.

When a dependency for the online stage is unavailable, deliver completed local work and identify the next official step for the operator.

---

### Phase 0: Pre-Flight Requirements Interview Gate (`grilling` Protocol)

**Never start browser automation on an underspecified request.** Clarify unresolved decisions using the **dependency-tree frontier interview** protocol (follow the `grilling` skill if installed; otherwise apply these rules directly):

1. **Discover Local Facts First**:
   - Use the requirement notes, inventory, BOQ, or IP plan supplied for this project. Extract known site counts, WAN circuits, CPE models, subnets and naming rules within that scope.
2. **Interview in 4 Dependency-Tree Frontier Rounds** (aligned with [assets/project-intake-template.md](assets/project-intake-template.md)):
   - Ask **only the current frontier** (decisions whose prerequisites are settled). Number questions and suggest a technical default only when supported by the project. Record unknown factual inputs as pending:
     ```markdown
     ❓ **Q1** - **<决策项标题>**: <问题说明与可选项>

     ➡️ <推荐默认值与理由>
     ```
   - **Round 1 — Compliance, Version & Topology Scale**:
     - Record the customer-data classification, project name (≥6 characters, no “test” or all-numeric names in the observed tool), and the project’s actual country/region. Ask for a missing region only when the selected workflow requires it.
     - `解决方案版本` (`V100R025C00` / `V100R024C00` / `V100R023C00`), `HUB部署方式` (`HUB直连运营商` / `HUB旁挂出口(WAN/LAN口接不同设备)` / `HUB旁挂出口(WAN/LAN口接相同设备)`).
     - `HUB站点数量` (`1–8`), `RR部署方式` (`共部署` / `独立部署`) & `RR站点数量` (`1–8`; when co-deployed, HUB count includes RR count), `分支站点数量` (`1–10`示范站; if customer has >10 branches, confirm which representative branch profiles to model).
     - Overlay topology model (`Hub-Spoke`, `分支互通HUB`, `HUB间互通`; flag if Full-Mesh is requested since manual post-export adjustment is required).
   - **Round 2 — WAN Global Config, CPE Models & HA**:
     - Routing domains (`MPLS` / `Internet`, IPSec encryption `ON`/`OFF`), transport networks (`Telecom_Wired`, `Mobile_Wired`, `Mobile_5G`/LTE, `Unicom_Wired`), `NTP认证服务器` IP & timezone.
     - BGP AS number and community pool, inter-gateway protocol (OSPF, or IBGP for larger service counts), address pool mode and the approved CIDR. Use 192.0.2.0/24 only as a documentation example; check capacity before selecting the production pool.
     - HUB & Spoke CPE models (e.g., `AR6300` + `SRU-100H`, `AR651C`, `AR22xx`, `AR3670`), Spoke HA (`单网关` vs `双网关`), and space-free site/device naming convention.
   - **Round 3 — ZTP, Underlay, Overlay & Post-Export Policies**:
     - WAN site templates (`Dual_gateways_mixed_links` / `Single_gateway_mixed_links`), Inter-CPE VLAN range (`VN数 + 1`, default `1-301`), per-link access mode (`静态` / DHCP / PPPoE), IPv4/mask, gateway, uplink/downlink bandwidth (Mbps), NAT traversal.
     - Underlay WAN static routes (`0.0.0.0/0` next hops) and optional WAN dynamic routes (`OSPF` / `BGP`, common when HUB is side-hung).
     - Overlay VNs (default `VPN1`), LAN-WAN interface types (HUB: `三层主接口`/`三层子接口`; Spoke: `三层主接口`/`VLANIF`), LAN IPv4/DHCP/VRRP, and LAN routing (`OSPF` / `BGP` / static).
     - Traffic Steering (选路策略), QoS/ACL, and Security policies (URL filtering / FW / IPS) to record for post-export sheets `3.1–3.3`.
   - **Round 4 — NCE-Campus Parameters & Exports**:
     - `NCE-Campus规划`: `原厂服务器` (`是`/`否`), `NCE灾备` (`是`/`否`), `安装方式` (`物理机安装`), `集群规模` (`1台`/`3台`), `组网方式` (`单/两/三/四平面组网`), custom NCE subnets (`客户资源`), and optional NAT public northbound/southbound IPs & domains.
     - Requested exports, sensitivity, encryption and permitted local destination. Report credentials as required fields only.
3. **Hard Confirmation Gate**:
   - Return a concise 《SD-WAN@eN Master 规划参数确认表》. Confirm the intended account/project, data, site, creation or update, and export scope before starting the authorized online steps.
4. **Fast-Path Escape Hatch**:
   - An explicitly requested synthetic demo can use stated assumptions. A rehearsal in chat can finish offline. Any requested cloud action still uses the approved project and region.

---

### Phase 1 & 2: O3 Login, Tool Launch & Project Creation

1. Open the official O3 tool marketplace for the project’s approved service region and find the SD-WAN tool by name or tool ID. The reference links describe the Chinese portal.
2. Reuse the account holder’s authorized Uniportal session. Return control for any new identity or verification step.
3. Select the processing site approved for this project. After verifying tool entitlement, open “运行”.
4. Pause at the customer network data agreement. The account holder reviews and acts on the terms directly in the official UI.
5. In **`新建项目`** modal:
   - Record the correct customer-data classification for the authorized inputs.
   - Fill valid `项目名称` (≥6 chars, no `test`/`TEST`/pure digits) and press `Tab`.
   - Use the actual project country or region. Stop if the required processing location is unavailable and give the operator the unresolved selection.
   - The responsible user reviews the legal declarations and confirms project creation in the official UI.
   - Resume on the workbench tab after confirmation and locate its sdwanwebsite frame.

> See [references/browser-automation-pitfalls.md](references/browser-automation-pitfalls.md) for workbench navigation, download handling and the official FAQ.

---

### Phase 3: Execute 4-Stage Planning in `sdwanwebsite`

Always target the inner `sdwanwebsite` iframe (`page.snapshot({ scope: "subtree", root: "@1" })`), close the auto-opened floating **`用户指南`** drawer on entry, and advance sequentially with `下一步` / `完成` (full field dictionary in [references/wizard-steps-and-fields.md](references/wizard-steps-and-fields.md)):

1. **Stage 1 — 方案设计**:
   - **`1.1 方案场景`**: Set `解决方案版本`, `HUB部署方式`, `HUB站点数量`, `RR部署方式`/`RR站点数量`, `分支站点数量`; configure `NCE-Campus规划` (`原厂服务器`/`NCE灾备`/`安装方式`/`集群规模`/`组网方式`); scroll down to `WAN全局配置` (`路由域` + IPSec, `传输网络`, `NTP认证服务器` IP, `公共地址资源池` AS号/团体属性池/IPv4双网关互联协议/地址池模式与网段). Note: changing scenario params triggers `场景变更，请点击刷新` on the topology preview. Click **`下一步`**.
   - **`1.2 站点管理`**: Edit `站点名称`, switch Spoke `技术选型` (`单网关`/`双网关`), select `设备型号` (fuzzy-searchable) and `主控板` (for modular HUB routers like `AR6300` + `SRU-100H`), and set clean space-free `设备名称`. Click **`完成`**.
2. **Stage 2 — 网络规划**:
   - **`2.1 ZTP开局配置`**: Review/edit `站点模板` (WAN links & `Inter-CPE互联链路` VLAN ID range) and `ZTP参数配置` (site template binding, WAN interfaces, `VN实例`, `链路接口方式`, `IPv4地址/掩码*`, `网关*`, NAT traversal, `控制器南向接入服务`, `上行/下行容量(Mbps)*`). Leaving required fields empty prompts `必填参数未填写完整，确认是否离开？` — fill all for production, or click `是` only for staged demo/review. Click **`下一步`**.
   - **`2.2 Underlay配置`**: Complete `WAN静态路由` next-hop IPs (`双网关站点需为两台CPE分别配置`) and optionally add `WAN动态路由` (`OSPF` or `BGP`, especially for side-hung HUBs). Click **`下一步`**.
   - **`2.3 Overlay配置`**: Define `虚拟网络（VN）` and site membership, configure `WAN业务` (`分支互通HUB`, `HUB间互通`), complete `LAN-WAN互联` (HUB supports `三层主接口`/`三层子接口`; Spoke supports `三层主接口`/`VLANIF`; optional `DHCP` and dual-gateway `VRRP`; add rows to bind multiple VLANs/VPNs), and add `LAN路由` (`OSPF`/`BGP` dynamic or static). Click **`完成`**.
3. **Stage 3 — NCE-Campus 规划**:
   - **`3.1 NCE服务器连线`**: Verify/adjust auto-generated server NIC-to-switch cabling (`接口编号`, `Bond ID`, `对端交换机名称`, `交换机接口`, paginated 10 rows/page). Click **`下一步`**.
   - **`3.2 IP地址设计`**: Review plane-by-plane IPs (e.g. `内部通信 Bond0`, `业务通信/南北向 Bond1` including iBMC, node IPs, North/South/Mgmt floating IPs, EasySuite PC), use **`客户资源`** button to batch-update CIDR pools, and fill `NAT场景` public North/South IPs & optional domains if behind NAT. Click **`完成`**.
4. **Stage 4 — 设计输出 (`4.1 LLD`)**:
   - Click **`导出Excel LLD`** and/or **`导出Word LLD`** (Chinese UI only).
   - Retain encrypted mode for sensitive or customer outputs. At the export dialog, the operator enters the password in the official UI and authorizes the download. Capture the completed file at the approved destination. Only an explicitly requested, entirely synthetic demo may use simple export.

---

### Phase 4: Verify Exports & Archive Deliverables

Follow [references/post-export-deliverables.md](references/post-export-deliverables.md):
1. Verify downloaded `SD-WAN_<Project>_LLD_<Timestamp>.zip` contains both `_ZH.xlsx` and `_EN.xlsx` (28 sheets each: 21 visible + 7 hidden) and confirm `<Project>_SD-WAN控制器操作指导书_<Timestamp>.docx` is non-empty and readable.
2. Present the Post-Export QA Checklist: confirm deferred NTP and WAN data; complete the policy sheets; review and remove template examples in a working copy; check communication matrix ports, representative-site mappings, and planned credential rotation.
3. Write only to the authorized destination. Repository archival, client delivery and sharing each require the matching authorization; keep sensitive source files out of shared history.
4. Close only disposable tabs created for the task, leaving the user’s original session and any requested handoff intact.

---

## References, Scripts & Assets

- [scripts/check_env.py](scripts/check_env.py) — Zero-dependency Python 3 pre-flight check for `ego-browser`, Python, Huawei O3/Uniportal HTTPS reachability, optional skills, Git LFS, and local Office viewers.
- [references/wizard-steps-and-fields.md](references/wizard-steps-and-fields.md) — Exact 4-stage (8-page) field dictionary, dropdown options, defaults, validation constraints, and official Huawei SD-WAN Support documentation links.
- [references/browser-automation-pitfalls.md](references/browser-automation-pitfalls.md) — Tested `ego-browser` selectors, iframe/checkbox/radio/encryption-modal workarounds, and official FAQ.
- [references/post-export-deliverables.md](references/post-export-deliverables.md) — Export `.zip` (28-sheet ZH/EN Excel LLD) and Word `SD-WAN控制器操作指导书` breakdown, Python stdlib verification snippet, 8-item QA checklist, and repo archival mapping.
- [assets/project-intake-template.md](assets/project-intake-template.md) — Structured SD-WAN requirements intake checklist for Phase 0 interviews.

## 客户文件选用

分支设计用 B11，以站点和应用为单位列明线路服务、故障路径与验收依据。

只做问答时直接回答。需要交付文件时，在已安装的 `huawei-network-stack` 中按 `references/proposal-delivery.md` 选用模板。常用组合为 `--expert huawei-sdwan-network-planning`，特定阶段用 `--pick` 限定编号。将获准证据和待核项交给主会话统一填写，原厂导出件保留原样。缺少文档组件时给出同字段的文字稿并说明缺口。
