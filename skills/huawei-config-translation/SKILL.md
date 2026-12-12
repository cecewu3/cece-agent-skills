---
name: huawei-config-translation
description: Translate third-party network device configurations (Cisco, Juniper, H3C, Ruijie, ZTE, Fortinet, PaloAlto, CheckPoint, Hillstone, Sangfor, DPtech, TOPSEC, Venustech, Sonicwall, QiAnXin, Aruba) or legacy Huawei configs into Huawei VRP/YunShan CLI via Huawei O3 Community's official "企业网络配置翻译@eN Master" (GT2021113007) cloud tool, followed by automated post-export auditing and AI-assisted gap completion. Use whenever the user asks to migrate or translate competitor switch/router/firewall configs to Huawei, run O3 eN Master config translation, audit untranslated commands (****/@@@@/====/@@==/===>/$$INPUT or Compare XLSM), or prepare cutover-ready Huawei VRP/YunShan scripts from legacy configs. Do NOT use for greenfield campus LLD planning from scratch (use huawei-campus-network-planning instead).
compatibility: Local export review uses Python 3.8+ standard library. Online translation needs a browser, HTTPS and a Huawei Uniportal/O3 account with eN Master access. An authorized user can operate the official UI manually. Optional network preflight sends anonymous HTTPS HEAD to the supported Huawei websites.
metadata:
  author: wuchenchen
  version: "1.0.0"
  platform: huawei-o3-community
  tool-id: GT2021113007
license: MIT
---

# Huawei Enterprise Network Config Translation (O3 社区 · 企业网络配置翻译@eN Master)

[中文使用指南](README.md) · [来源与改编说明](UPSTREAM.md)

首次用本地工具或切换环境时，在技能目录运行 `python3 scripts/check_env.py --offline`。纯问答可跳过。没有终端或 Python 时标明未检测，先做人工复核。只有选用 Ego Lite 时才改用 `--skip-network` 检查版本。仅在获准检查华为站点连通性时才省略这两个参数。

缺环境时先选已有工具或离线方式。Python 和 Ego Lite 只从可信来源按用户确认的范围补装，装后用上面的对应参数复检。已装华为 Stack 时可用入口的 `scripts/setup_env.py --mode ego` 核对所选浏览器。

Use this skill to migrate legacy/third-party switch, router, and firewall configurations into cutover-ready Huawei **VRP / YunShan (云杉)** CLI scripts by combining Huawei O3 Community's cloud tool **企业网络配置翻译@eN Master** (`GT2021113007`) with a rigorous **Phase 4 AI post-processing, VRP syntax repair, and untranslated-command completion loop**.

## Prerequisites, Compliance & Tool Guardrails

1. **Choose a workflow**. An existing sanitized export can go straight to Phase 4 locally. For online translation use the official UI in the user's browser or an authorized browser integration. The browser API examples below illustrate one client. In a chat-only session give the user the equivalent UI steps and continue with a sanitized export.
2. **Authentication & Verification**:
   - The user enters passwords, MFA codes, CAPTCHA answers and export passwords only in the official UI or their local decryption tool. Do not request, read, store or repeat credentials, cookies, private keys or verification codes in chat, logs or scripts.
   - Pause at login, verification, legal terms, consent and data declarations. The user reviews and confirms each of these personally in the official UI. Resume after they indicate completion. If they decline, continue with local review where possible.
3. **Customer Data Security & Pre-Upload Sanitization**:
   - For customer data the authorized user must declare it accurately and provide the platform's required signed authorization through the official process. Removing identifiers alone does not establish permission. The user decides whether the platform's non-customer category applies to a synthetic example.
   - Work from sanitized copies. Remove passwords and their hashes, SNMP communities, PSKs, routing keys, private keys and identifying customer details before sharing. Obtain explicit authorization for the exact files, destination/site, project and operations before creating a project, uploading/importing, starting jobs or exporting customer results. Stop or delete a cloud task only when separately requested for a named target.
4. **Never Deploy Raw Translator Output Directly**:
   - The tool itself displays **`[注意]:配置文件仅供参考,不能直接向设备下发`**.
   - Real-world testing confirms that even with >96% reported translation rates, raw exports routinely contain **P0 cutover blockers** (e.g., `Vlanif` `no shutdown` inverted to `shutdown`, dropped `port default vlan`, comma-separated Trunk VLAN lists invalid on VRP, `eth-trunk 1 mode active` on member ports, dropped `Vlanif` ACLs, invalid Cisco `password 5` hashes, and `clock timezone ... add add`). Always complete Phase 4 before handing over a cutover script.
5. **Known Official Coverage Limits (Surface Early in Phase 0)**:
   - Single file limit: **≤ 50 MB**, **≤ 800,000 lines**, UTF-8 (or GBK), extensions `.text/.txt/.cfg/.conf/.xml/.zip`, no paging artifacts (`---More---`/`~~~more~~~`) or `<html>` tags.
   - Engine concurrency caps: **9** concurrent tasks for IPMaster 2.0 / UMC 1.0; **10** for GNEEC / YunShan (UMC 2.0). Single-file cold start takes ~3–5 minutes; batch devices efficiently.
   - Feature gaps (full matrix in [references/vendor-support-matrix.md](references/vendor-support-matrix.md)): Firewall **HA/HRP** (only H3C supported) and **VPN** (most vendors unsupported), Switch **BGP/VRRP/QoS/802.1X/security hardening**, and Router **ACL6/GRE/QoS** require Phase 4 manual/AI completion.
6. **Official Documentation Verification (Never Fabricate VRP Syntax)**:
   - When repairing syntax or manually translating yellow/cyan/marker lines, verify exact Huawei VRP (`V200`/`V300`/`V600`/`V800`) or YunShan (`V300`/`V600`) syntax against official Huawei Support (`support.huawei.com`) or O3 product docs.
   - If a vendor-specific policy or hardware parameter cannot be confirmed from official docs or source files, mark it explicitly as **`[待人工确认]`** rather than guessing.

---

## End-to-End Workflow

### Pre-flight for online browser automation

If using the bundled automation-specific environment checker, run it from the skill directory in a trusted environment. It calls local tools and probes the Huawei sites by default. Use the following command for only the local checks:

```bash
python scripts/check_env.py --skip-network
```

Use the locally installed Python 3.8+ launcher. Manual browser use and offline review do not require this check.

For the online workflow confirm the official site and the intended tool are available to the authorized account. A successful HTTPS check does not verify those account permissions.

---

### Phase 0: Requirements Interview, Sanitization & Batching Gate (`grilling` Protocol)

**Do not upload configs or launch O3 automation on an underspecified request.** Follow the dependency-tree frontier interview protocol (use the `grilling` skill if installed; otherwise follow these 4 rounds using [assets/translation-intake-template.md](assets/translation-intake-template.md)):

1. **Discover Local Facts First**:
   - Inspect only the user-designated, sanitized input files and mapping sheets. Identify source vendor, file format, encoding, line counts and missing fields. If a secret is discovered report its location and request a cleaned copy without displaying the value.
2. **Interview Only Unresolved Frontier Decisions** (number every question and attach a `➡️` recommended default):
   - **Round 1 — Project setup**: Confirm the intended O3 site, project, customer-data classification and authorized scope. Have the user complete platform declarations and any required documentation personally. Obtain the project name (≥6 characters, neither a string containing `test`/`TEST` nor all digits).
   - **Round 2 — Source & Target Platform Matrix**: Source vendor (17 live vendors), device type (`Switch`/`Router`/`Firewall`), source series/OS/version (verify special collection formats: Juniper `display set` → `SRX` vs hierarchy → `SRX_Group`; Fortinet `Nat Server` vs `Nat Policy`; CheckPoint `.zip` with mandatory `.txt` + `.c` + `.csv` and no `_5_0.C`; PaloAlto `.xml`), target Huawei model, target OS platform (`VRP` vs `YunShan 云杉`) & version, and physical port-mapping table (for replacing `$$INPUT`).
   - **Round 3 — Sanitization, Batching & Firewall Zone Mapping**: Confirm pre-upload secret scrubbing (masking passwords, SNMP communities, PSKs, private keys) and encoding cleanup (UTF-8, strip `---More---`/`<html>`); split multi-device fleets into batches aligned with concurrency limits (≤9–10 tasks/batch); for firewalls, confirm whether to export & edit the 6-column `业务映射配置` Excel (zone rename/merge with matching priorities).
   - **Round 4 — Export & review**: Confirm the user's choice of export protection, authorized local destination and desired hardening checks (for example SNMPv3 and SSH-only VTY). If decryption is needed, the user handles it locally and provides only a sanitized working copy.
3. **Hard Confirmation Gate**:
   - Print a concise **《eN Master 配置翻译参数与脱敏确认表》** and **wait for explicit user confirmation** before Phase 1. When using the intake template, record only whether the authorized user has completed the official process. Keep proof documents, work-order IDs, credentials and archive passwords out of chat. Treat example sites and regions as choices for the user.
   - If the user has provided the required facts, skip the repeated interview. A demo or complete input does not itself authorize cloud operations. Use the named project, site, files and operations covered by the confirmation.

---

### Phase 1 & 2: O3 Login, Tool Launch & Project Creation

1. Open `https://cn.o3community.huawei.com/cn/zh/tool/1774636779194290177` (reload once if stuck on `LOADING` > 25s). If redirected to Uniportal login or 2FA, call `await task.handOff()`.
2. Search `配置翻译` in the tool market iframe (`@8`) and open **`企业网络配置翻译@eN Master`** (`id=GT2021113007`) — or navigate directly to the detail URL.
3. Select the authorized site. When the service asks for agreement to its customer-data terms, hand the official page to the user for reading, acceptance and confirmation.
4. Complete **`新建项目`** modal:
   - The user personally selects the correct customer-data classification and supplies any required eRight authorization in the official portal.
   - Fill compliant `项目名称` (≥6 chars, no `test`/`TEST`/pure digits) and press `Tab`.
   - Use the country or region and processing site authorized for this project.
   - Ask the user to read and confirm both `《法律声明》` and `《客户网络数据安全管理规范》` in the official UI, including preselected boxes.
   - The user submits the form. After handoff, identify the new workbench tab and translation iframe using the current page contents.
5. **Immediate Workbench Pitfall Fix**: On `p3`, **immediately close the bottom-left floating `用户指南` overlay (`×`)** in the outer document — otherwise it physically covers the `保存并选择目标设备` button inside the iframe!

> See [references/browser-automation-pitfalls.md](references/browser-automation-pitfalls.md) for verified selectors, iframe refs, and all 10 observed UI traps.

---

### Phase 3: Task Creation, Execution, Comparison & Export

Always observe inside iframe `@1` using `page.snapshot({ scope: "subtree", root: "@1" })`:

1. **Create Task(s)**:
   - Click `创建任务` → fill `任务名称`.
   - Verify the selected file, destination and permitted operation against the confirmation before opening the file chooser. Upload only the named sanitized copy.
   - When the upload warning appears, pause for the user to verify the file and confirm the sensitive-data notice in the official UI.
   - Click `源设备类型` (`请点击此处进行选择`), filter by `设备厂商` and `设备类型` using **`loc=role:option[name="..."]`** (avoid `text="Switch"` which collides with table cells), click `查询`, select the matching source row radio, and click `保存并选择目标设备`.
   - In `目标设备类型`, select the matching Huawei `VRP` or `YunShan` row and click `确认`.
   - Click `创建任务` → **handle the second `dialog "提示"`** (`接口和安全区域数据需要手工替换`) by clicking `确定` → returns to the task list (task name auto-suffixed with `_001`).
   - *(Multi-device batching)*: Repeat creation or use `批量设置` for shared source/target paths.
2. **Optional Firewall `业务映射配置`**:
   - For firewalls requiring interface/security-zone remapping, click `请选择` in the `业务映射配置` column → `导出` template Excel → update Columns E/F (merged zones must share identical name AND priority) → `导入` → `确定`.
3. **Run Translation & Poll**:
   - Select only the task IDs authorized for this run, check the selected rows, then start translation. A request to translate does not include stopping or deleting existing jobs.
   - Poll task status every 5–10s for up to **5–8 minutes** (single small file cold-start takes ~4 min) until status reaches `翻译成功` (`100%`).
4. **Inspect Comparison & Export Result Package**:
   - Click the **Compare (`查看`)** icon (`(//tr[contains(.,"<TaskID>")]//td[2]//img)[1]`) to record official translation statistics (`成功翻译`, `翻译百分比`, `可忽略命令行`, `华为暂不支持/原始配置私有特性`, `不识别命令行`, `需确认翻译结果`).
   - Open the export dialog for the authorized results. Let the user choose the protection mode and enter any password privately in the official UI. Capture the requested download after confirmation and save in a new file in the authorized local directory.
   - Finish browser automation cleanly with `await task.finish({ keep: [] })` (or keep `p3` if the user wants to inspect online).

---

### Phase 4: AI Post-Processing, Gap Completion & Cutover Review (Core Value-Add)

Follow [references/post-translation-review-guide.md](references/post-translation-review-guide.md) step by step:

1. **Run the local audit on sanitized copies**. Use a known-size export received through the approved project, or select individual files. For directory input, check that it contains only intended files and no symbolic links. The report can reproduce source/target lines, cell contents and paths. Use a new output filename, keep the report local and share a redacted summary by default. An exit code of 0 records report generation only. Verify expected files, workbooks/sheets, parser warnings and findings before assessing readiness.
   ```bash
   python3 scripts/audit_translation.py "/abs/path/Translation Result-<Timestamp>.zip"
   ```
   This unpacks and scans both `Target-*.txt`/`.cfg` and `Compare-*_compareResult.xlsm` (inline strings + RGB cell fills + `备注` + `专家经验`), outputting every:
   - Status marker & placeholder (`****`, `@@@@`, `====`, `@@==`, `===>`, `$$INPUT`);
   - Highlighted diff row (Yellow unrecognized, Cyan private/unsupported, Orange confirm, Purple high-privilege, plus white-background `需人工判断` rows);
   - Empirically verified VRP syntax/cutover/security defect (`clock timezone ... add add`, comma-separated `port trunk allow-pass vlan`, member-port `eth-trunk N mode active`, inverted `Vlanif shutdown`, dropped `port default vlan`, missing `dhcp enable`, invalid Cisco `password 5` hash, plaintext SNMPv2c, missing `stelnet server enable`).
2. **Resolve Untranslated Lines & Defects with Official Docs**:
   - For every flagged line, cross-check the source config context and official Huawei VRP/YunShan documentation to write the exact Huawei replacement (e.g., convert `Vlanif` inbound ACLs to MQC `traffic-policy`, restore `port default vlan`, replace `$$INPUT` with confirmed physical ports, fix LACP/Trunk/timezone syntax, add `stp bpdu-protection` / `dns resolve` / `snmp-agent sys-info location`).
   - Verify cross-vendor protocol semantics across all **7 engineering domains**: physical interface & LACP, L2 VLAN/STP interoperability, L3 routing & AD-vs-Preference (Cisco static AD=1 vs Huawei preference=60), ACL/Security Policy/NAT/Zone logic, HA/VRRP/HRP parity, password/crypto hygiene (SNMPv3 SHA2-256, SSH-only VTY, mandatory password rotation), and zero remaining status markers.
   - Mark any unconfirmed hardware-specific or business-policy decision explicitly as **`[待人工确认]`**.
3. **Deliver Cutover-Ready Package**:
   - Produce:
     1. **Reviewed Huawei CLI draft**: `Target-<Hostname>-reviewed.cfg` (UTF-8 no BOM). Record unresolved mappings or decisions separately. The engineer verifies the draft in a lab or simulator. Production deployment is a separate change.
     2. **《割接配置翻译差异与人工补全清单》** following [assets/cutover-diff-report-template.md](assets/cutover-diff-report-template.md);
     3. Leave authorized source artifacts intact in the approved local location. Any sharing or remote archiving of exports or reports requires explicit authorization.

---

## References, Scripts & Assets

- [scripts/check_env.py](scripts/check_env.py) — Zero-dependency Python pre-flight check for `ego-browser`, Python 3, O3/STM/Uniportal HTTPS reachability, optional skills, Git LFS, and local Excel/Diff tools.
- [scripts/audit_translation.py](scripts/audit_translation.py) — Zero-dependency Python post-export auditor for `Translation Result-*.zip`, `Compare-*_compareResult.xlsm`, and `Target-*.txt/.cfg`.
- [references/vendor-support-matrix.md](references/vendor-support-matrix.md) — Verified 17-vendor catalog, 64 core migration paths, FW/Router/Switch feature coverage gaps, vendor-specific source file collection rules, engine concurrency caps, and firewall zone mapping template spec.
- [references/browser-automation-pitfalls.md](references/browser-automation-pitfalls.md) — Real-world verified O3/`GT2021113007` iframe refs, 10 UI modal/overlay traps, action icon order, and official FAQs.
- [references/post-translation-review-guide.md](references/post-translation-review-guide.md) — Phase 4 AI post-processing playbook: 6 status markers, 6 XLSM colors, 10 empirically observed translator defects & VRP fixes, and 7-domain cutover review checklist.
- [assets/translation-intake-template.md](assets/translation-intake-template.md) — Phase 0 requirements, sanitization & batching intake checklist.
- [assets/cutover-diff-report-template.md](assets/cutover-diff-report-template.md) — Deliverable template for《割接配置翻译差异与人工补全清单》.

## 客户文件选用

迁移差异用 B03，记录映射、缺项及业务验证条件。只引用脱敏定位，配置原文留在受控渠道。

只做问答时直接回答。需要交付文件时，在已安装的 `huawei-network-stack` 中按 `references/proposal-delivery.md` 选用模板。常用组合为 `--expert huawei-config-translation`，特定阶段用 `--pick` 限定编号。将获准证据和待核项交给主会话统一填写，原厂导出件保留原样。缺少文档组件时给出同字段的文字稿并说明缺口。
