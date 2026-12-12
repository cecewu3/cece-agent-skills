---
name: huawei-dcn-network-planning
description: Plan Huawei enterprise Data Center Networks (DCN) through a structured dependency-tree requirements interview (grilling gate) and generate detailed LLD packages (bilingual 21-sheet Excel LLD .zip, Word LLD .docx, Visio .vsdx topology, and VRP CLI .cfg scripts) via Huawei O3 Community's official "IP DCN规划设计@eN Master" (GT2021113004) web tool. Use whenever the user asks to plan or design a Huawei traditional/partitioned Data Center Network (DCN), configure CloudEngine (CE) switches with two-tier M-LAG or Spine-Leaf L3 routing, plan side-hung USG firewall HRP/VRRP or out-of-band (OOB) management & server cabling, or export Huawei DCN LLD/topology/config packages via O3 Community / eN Master.
compatibility: Offline requirements and review need only the bundled Markdown. Online export requires an authorized Huawei Uniportal account with access to this O3 tool and a browser supporting its workbench and downloads. Optional local checks use Python 3.8+. Optional network preflight sends anonymous HTTPS HEAD to the supported Huawei websites.
metadata:
  author: wuchenchen
  version: "1.0.0"
  platform: huawei-o3-community
  tool-id: GT2021113004
license: MIT
---

# Huawei IP DCN Network Planning & LLD Generation (O3 社区 · IP DCN规划设计@eN Master)

[使用说明](README.md) · [来源与改编说明](UPSTREAM.md)

首次用本地工具或切换环境时，在技能目录运行 `python3 scripts/check_env.py --offline`。纯问答可跳过。没有终端或 Python 时标明未检测，先做人工复核。只有选用 Ego Lite 时才改用 `--skip-network` 检查版本。仅在获准检查华为站点连通性时才省略这两个参数。

缺环境时先选已有工具或离线方式。Python 和 Ego Lite 只从可信来源按用户确认的范围补装，装后用上面的对应参数复检。已装华为 Stack 时可用入口的 `scripts/setup_env.py --mode ego` 核对所选浏览器。

Use this skill to plan a Huawei traditional/partitioned Data Center Network (**IP DCN**) and export an official **LLD** delivery package (**bilingual ZH/EN Excel LLD `.zip`**, **Word LLD `.docx`**, **Visio `.vsdx` topology**, and **VRP `.cfg` configuration scripts**) through Huawei O3 Community's cloud tool **IP DCN规划设计@eN Master** (`GT2021113004`, workbench `/ipdcn/ipdcnweb/`).

## Prerequisites, Tool Limits & Compliance Guardrails

1. **Browser Choice & Session Hygiene**:
   - Use the user-approved browser session for this project. The examples use `ego-browser`; use equivalent human-operated or browser automation steps when that API is unavailable.
   - Always enter the workbench via the O3 detail page (`id=GT2021113004` → `运行`) rather than jumping straight to `stm-cn` URLs, which trigger SSO redirects if cookies are cold.
2. **Authentication & Human Handoff**:
   - Never guess passwords, SMS codes, or bypass CAPTCHA / human verification.
   - Hand control to the user for sign-in, SMS, passwords, CAPTCHA and any required legal or privacy terms. The user completes those steps directly in the official interface and resumes the planning session afterward. Never request secrets in chat.
3. **Compliance & Project Creation**:
   - Only synthetic or genuinely anonymized inputs qualify for `是否涉及客户网络数据: 否`. Real customer data requires authorization covering the target platform, project and specific data/files, plus `是`. Without it, continue locally with synthetic inputs.
4. **Known Official Tool Boundaries (Surface Early in Phase 0)**:
   - **Traditional/Partitioned IP DCN scope**: Covers two-tier M-LAG VLAN (`二层组网`) and L3 pure routing (`二层/三层组网` with `两级M-LAG` or `Spine-Leaf三层互联`), NOT SDN/VxLAN iMaster NCE-Fabric overlays.
   - **Uniform multi-zone constraint**: When `区域数量 > 1`, every zone shares the exact same scenario, architecture, and gateway placement.
   - **Firewall constraint**: Side-hung active/standby firewall (`旁挂汇聚设备(共享物理链路)`) is **only** available under `二层组网 + 两级M-LAG VLAN方案 + 网关位置=汇聚设备`. External-gateway and L3 pure-routing modes force `防火墙连接方式 = 无` (single FW, IPS/AntiDDoS, or DMZ/perimeter firewalls must be supplemented manually post-export).
   - **Out-of-band management is fixed**: `管理网络` is always `带外管理`; OOB switch names, interface prefixes, and port ranges (separate for network devices vs server BMCs) must be configured in Stage 2.6.
   - **Port-speed & chassis subcard hard limits**: Native port speeds in `设备接口统计` (`GE` / `10GE` / `100GE`) must match both ends of every link (e.g., if `Aggr` connects to a 10GE-only USG firewall, `Aggr` must have native 10GE ports or appropriate chassis subcards in `1.3 详细物料清单`; CE 100GE→4×25GE / 40GE→4×10GE port splitting must be verified in physical cabling & post-export `.cfg`).
   - **Sequential navigation only**: Advance strictly via `下一步` / `完成` — never skip stages via the left sidebar, or rack layouts, cabling tables, and IP allocations will render blank.
   - **No "Submit" action**: Official FAQ #3 confirms the tool does not have a workflow submit button; deliverable handoff is strictly via export in Stage 4.
5. **Password & Crypto Hygiene**:
   - Exported LLD and .cfg files can contain plaintext passwords. Restrict access and have the credential owner replace defaults before deployment.
   - In `3.7 对接参数设计`, always choose **SNMPv3 `SHA2-256` or `SHA2-512`** (never `MD5` or `SHA`).
   - Review `3.6 登录认证设计` SSH `本地用户级别` (tool defaults to `0`; CloudEngine VRP typically requires level `3` or `15` for admin access) and `3.5 路由设计` OSPF `使能网段/反掩码` (defaults to `/0.0.0.0` placeholder).
6. **Official Documentation Auto-Lookup (Never Fabricate Huawei Specs)**:
   - When hardware models, subcards, M-LAG constraints, or UI changes arise:
     1. Read bundled `references/` first (based on 2026-05-06 official《IP DCN规划设计用户指南》, 5 official FAQs, and live `ipdcnweb` verification).
     2. Check the live O3 detail page (`id=GT2021113004`) tabs (`指导手册` / `工具FAQ` / `相关文档`《M-LAG最佳实践》/ `案例分享`).
     3. Consult `support.huawei.com` for CE switch / USG firewall hardware specs or VRP8/VRP5 command syntax. If unconfirmed, state the gap explicitly.

---

## End-to-End Workflow

### Optional checks for online work

For the optional local checker, use Python 3.8+ from this skill directory (the launcher may be `python` or `py` on Windows). `--skip-network` suppresses the HTTP probes. The checker tests the `ego-browser` CLI specifically. Offline interviewing and human-operated browsing do not require this CLI.

```bash
python3 scripts/check_env.py --skip-network
```

- **Online requirements**: a browser, HTTPS reachability to O3 and Uniportal, and an account permitted to use `IP DCN规划设计@eN Master`.
- **Optional (`OPT`)**: `grilling` skill (auto-falls back to the 4-round protocol below), Git + Git LFS, and local Office / Visio / draw.io viewers.

If browser automation is unavailable, continue offline or give the user the corresponding manual workbench steps. Signed-in access to this exact O3 tool is required for online export.

---

### Phase 0: Pre-Flight Requirements Interview Gate (`grilling` Protocol)

**Never start browser automation on an underspecified DCN request.** Clarify unresolved choices via the **dependency-tree frontier interview** (compose with `grilling` if installed; otherwise follow these rules):

1. **Discover Local Facts First**:
   - Read only the inputs the user identified for this project. Keep client data locally unless the user authorizes sending the specific data or files to this O3 project. Use a manual parameter table when uploads are out of scope.
2. **Interview in 4 Dependency-Tree Frontier Rounds** (aligned with [assets/project-intake-template.md](assets/project-intake-template.md)):
   - Ask only the current frontier (decisions whose prerequisites are settled). Number every question and provide a recommended default (`➡️`):
     ```markdown
     ❓ **Q1** - **<决策项标题>**: <问题说明与可选项>

     ➡️ <推荐默认值与理由>
     ```
   - **Round 1 — Compliance, Partitioning & Architecture**: `是否涉及客户网络数据` (`否`/`是`), compliant project name (≥6 chars, no `test`/`TEST`/pure digits), `区域数量` and zone names (e.g., 核心/生产/DMZ/测试 — flag uniform-zone constraint), `网络架构` (`二层组网` vs `三层组网`), `方案类型` (`两级M-LAG VLAN方案` vs `三层纯路由方案`), L4 sub-scenario (`两级M-LAG` vs `Spine-Leaf三层互联`), `网关位置` (`汇聚设备`/`外置设备`/`接入设备`), and `防火墙连接方式` (`无` vs `旁挂汇聚设备(共享物理链路)` under L2+Aggr gateway).
   - **Round 2 — Hardware BOQ, CE Port Matching & Servers**: Huawei BOQ Excel path (`导入BOQ`) or manual device models/counts for `PE` / `Aggr` (or Spine) / `Access` (or Leaf) / `FW` / `第三方设备`, modular chassis subcard requirements (`详细物料清单`), CE port-speed matching & breakout assumptions (100GE/40GE/25GE/10GE/GE), HA mode (`M-LAG` / `单机` / `主备模式` HRP; flag if customer wants CSS/iStack instead of M-LAG), and server groups (`服务器管理`: group names, counts, NICs/server, optical/copper interface speed, rack U-height/weight/power).
   - **Round 3 — Engineering, Cabling & OOB Management**: Rack height (`3U–60U`, default `42U`), rack & device naming rules (`起始行/列`, space-free Hostname format), link speeds & link counts per hop (Peer-Link, M-LAG heartbeat/escape, FW heartbeat, PE/Aggr/Access/FW business links), Eth-Trunk ID ranges (defaults: business `1-99`, Peer-Link `0`, heartbeat `100`, escape `20`), and **OOB management switch rules** (switch names, interface type/prefix, start–end port ranges for network devices vs server BMCs).
   - **Round 4 — IP/VLAN, Routing, Security & Export Preferences**: Custom IP/VLAN resource pools vs defaults (`设备互联网段`, `设备管理网段`, `主机地址段`, gateway first vs last usable IP), M-LAG DFS Priority & virtual MAC preferences, firewall VRRP/HRP and static/OSPF/BGP routing parameters, Console/SSH credentials policy, SNMPv3 (`SHA2-256`/`SHA2-512`), desired exports (`Excel LLD .zip`, `Word LLD .docx`, `Visio .vsdx`, `配置脚本 .zip`), encryption mode (`简单模式` vs `加密模式`), and local save path.
3. **Hard Confirmation Gate**:
   - Print a concise **《IP DCN规划设计@eN Master 参数确认表》** and **wait for explicit user confirmation** before launching Phase 1.
4. **Fast-Path Escape Hatch**:
   - Skip the multi-round interview **only** when the user explicitly requests a quick default demo/rehearsal; still state assumed defaults before running.

---

### Phase 1 & 2: O3 Login, Launch & Project Creation

1. Open `https://cn.o3community.huawei.com/cn/zh/o3/detail?activeIndex=undefined&o3src=https%3A//stm-cn.o3community.huawei.com/stmo3/tool/tool-details-extranet-o3-sxz%3Fid%3DGT2021113004` (or navigate from `技术支持 → 工具平台 → 工具市场` and search `IP DCN`). Reload once if stuck on `LOADING` > 20s.
2. If redirected to Uniportal (`uniportal.huawei.com`), call `handOff()` for password/SMS/CAPTCHA.
3. Select the approved site and open `运行`. Hand the official `客户网络数据安全管理规范V1.0` prompt to the user to read and decide.
4. With authorization to create this project, enter the confirmed data category, project name and region. The user reviews and accepts `法律声明` and `客户网络数据安全管理规范` and confirms creation directly in the official UI.
5. **Immediately dismiss the outer floating `用户指南` drawer** (`×` button on `stmo3/tool/top`) so it never covers modal `下一步` / `确定` buttons.

> See [references/browser-automation-pitfalls.md](references/browser-automation-pitfalls.md) for verified selectors, iframe refs, overlay traps, timeout thresholds, and all 5 official FAQs.

---

### Phase 3: Execute 4-Stage Planning in `ipdcnweb`

Always inspect the inner workbench via `page.snapshot({ scope: "subtree", root: "@1" })` and advance strictly via `下一步` / `完成` (complete field & visibility matrix in [references/wizard-steps-and-fields.md](references/wizard-steps-and-fields.md)):

1. **Stage 1 — 方案设计**:
   - `1.1 方案场景`: Set `网络架构`, `方案类型`, L3/L4 sub-scenario, `网关位置`, `防火墙连接方式`, `区域数量` (note `管理网络` is fixed `带外管理`).
   - `1.2 逻辑组网`: Optionally batch-edit `修改区域名称` and `修改设备属性`; verify link topology (`普通业务`, `Peer-Link(M-LAG)`, `心跳线(M-LAG)`, `心跳线(FW)`, `心跳/逃生线`).
   - `1.3 设备管理`:
     - `BOQ管理`: `导入BOQ` or `新增华为设备` / `新增第三方设备` (select radio via exact material code `xpath=(//tr[td[3][normalize-space(.)="<Code>"]])[1]//td[1]`); verify chassis mandatory subcards in `详细物料清单`.
     - `服务器管理`: Skip if no servers; otherwise click `+` to add server groups with matching port speed/media (`10GE 光口`, `25GE 光口`, etc.) and U-height for rack layout.
   - `1.4 设备选型`: **Explicitly check and assign every role (`PE`, `Aggr`, `Access`, `FW`)** — the tool auto-picks the first BOQ model by default and will misassign OOB switches or firewalls if unchecked! Set HA (`M-LAG` / `单机` / `主备模式`) and counts; click `是` on any BOQ quantity warning if intentional.
2. **Stage 2 — 工程设计**:
   - `2.1 命名规则`: Confirm rack naming (`起始行/列`, e.g., `A01`) and device naming chips (`设备编号` mandatory; default `设备角色-设备型号-设备编号` is already space-free).
   - `2.2 机柜布局`: Review 3U–60U `逻辑机柜` / `物理机柜正面` / `物理机柜反面`, weight/power totals, and chassis `查看修改板位`.
   - `2.3 设备命名`: Adjust names/locations inline or via `导出列表` / `导入列表`.
   - `2.4 物理组网/连线`: Verify `连线规则` port speeds, counts, `Eth-Trunk分配规则`, and `设备接口统计` → inspect `物理组网` *(do NOT export final Visio here — lacks IP/Eth-Trunk data)* → inspect `设备连线` (`可靠性连线` + `业务连线`).
   - `2.5 服务器连线` *(when servers exist)*: Confirm `连线规则` and dual-homed `服务器连线` (`ETH0`/`ETH1` across M-LAG Access pair, `负载均衡`).
   - `2.6 管理连线`: Fill `连线规则` for **both** `网络设备的管理交换机` and `服务器BMC的管理交换机` (switch name, interface type, prefix, start/end ports) → verify generated `管理网络连线`.
3. **Stage 3 — 网络规划**:
   - `3.1 IP规划`: Customize `网络资源池` pools/VLANs and `网关位置` (`可用IP首地址`/`末地址`), then **always click `分配详细网段`** before clicking `下一步` (and re-click whenever pools or VLANs change).
   - `3.2 工作组/Loopback设计`: Review M-LAG DFS Group ID, Priority (`150`/`100`), DAD Heartbeat IP, Peer-Link, and Loopback (L3 routing).
   - `3.3 IP/VLAN设计`: Review `VLAN`, `互联IP` (fixed 3 tables + scenario-specific heartbeat/escape VPN, SW-FW, or L3 interconnect tables), and `网关` (M-LAG shared virtual MAC `0000-5e00-01xx`; hidden if external gateway).
   - `3.4 热备冗余设计` *(L2 M-LAG + FW only)*: Verify firewall HRP (`Eth-trunk100`) and VRRP (`VRID`, `active`/`standby`, floating IP).
   - `3.5 路由设计` *(L2 M-LAG + FW or L3 pure routing)*: Add `静态路由` (L2+FW only) and configure `动态路由` (OSPF/BGP via `批量修改参数`; replace `/0.0.0.0` placeholder with real subnets).
   - `3.6 登录认证设计`: Review the Console/SSH/Server authentication policy and least-privilege roles. Have the credential owner enter any required secrets directly in the approved interface.
   - `3.7 对接参数设计`: Select **SNMPv3 `SHA2-256` or `SHA2-512`** for switches (and FW if present); verify Trap Source (`MEth0/0/0`).
4. **Stage 4 — 设计输出**:
   - `4.1 LLD`: Export **Excel LLD** (`IP DCN_<Project>_LLD_<Timestamp>.zip`, bilingual ZH+EN, **use `timeout >= 120_000` ms**), **Word LLD** (`<Project>_IP DCN解决方案_LLD_<Timestamp>.docx`, **use `timeout >= 120_000` ms**), and **Visio `.vsdx`** (`IP DCN_<Project>_TOPO_<Timestamp>.vsdx`, direct download with no encryption modal). Handle `导出文件加密方式` (`简单模式`/`加密模式`) and `saveAs()` in the same script.
   - `4.2 配置脚本`: Inspect or edit `配置模板` if needed, click `导出`, and save the `.zip` package.

---

### Phase 4: Verify Exports & Archive Deliverables

Follow [references/post-export-deliverables.md](references/post-export-deliverables.md):
1. Verify downloaded `.zip` Excel LLD integrity (contains both `_ZH.xlsx` and `_EN.xlsx`, 21+ standard sheets each), Word `.docx` readability, Visio `.vsdx` pages, and `.cfg` script zip contents using Python stdlib.
2. Present the **DCN Post-Export QA Checklist** (M-LAG DAD/escape link & Peer-Link checks, CE port splitting/transceiver matching, SSH privilege level `0` → `3`/`15`, OSPF `/0.0.0.0` placeholder, firewall HRP/security zones, third-party/DMZ manual supplements, and replacement of default credentials before deployment).
3. Save only the requested exports to the user-designated private location. Agree on recipients and redaction before sharing or archiving. Configuration exports are review drafts; deploying them requires a separately authorized change.
4. Close or retain browser tabs cleanly via `await task.finish({ keep: [...] })`.

---

## References, Scripts & Assets

- [scripts/check_env.py](scripts/check_env.py) — Zero-dependency Python pre-flight checker (`ego-browser`, Python 3, O3/Uniportal HTTPS, optional skills, Git LFS, Office/Visio viewers).
- [references/wizard-steps-and-fields.md](references/wizard-steps-and-fields.md) — Scenario L3/L4 dependency matrix, conditional page visibility table, full 4-stage field dictionary, and default IP/Eth-Trunk pools.
- [references/browser-automation-pitfalls.md](references/browser-automation-pitfalls.md) — Live-verified `ego-browser` workarounds (floating `用户指南` overlay, radio span intercept, 1.4 auto-model trap, 120s export timeout) and all 5 official FAQs.
- [references/post-export-deliverables.md](references/post-export-deliverables.md) — Bilingual 21-sheet Excel LLD `.zip`, Word `.docx`, Visio `.vsdx`, and `.cfg` archive inventory, verification scripts, 10-point DCN QA checklist, and repo archival mapping.
- [assets/project-intake-template.md](assets/project-intake-template.md) — Pre-flight DCN intake form for Phase 0 interviews.

## 客户文件选用

传统 IP DCN 复核用 B10，按站点写明流量模型、收敛比和故障域。不要套用园区数量或 Fabric 专属假设。

只做问答时直接回答。需要交付文件时，在已安装的 `huawei-network-stack` 中按 `references/proposal-delivery.md` 选用模板。常用组合为 `--expert huawei-dcn-network-planning`，特定阶段用 `--pick` 限定编号。将获准证据和待核项交给主会话统一填写，原厂导出件保留原样。缺少文档组件时给出同字段的文字稿并说明缺口。
