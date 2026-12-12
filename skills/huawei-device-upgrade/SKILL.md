---
name: huawei-device-upgrade
description: Evaluate Huawei VRP5, VRP8, YunShan (云杉), USG Firewall, AC+FIT AP, and OLT software & patch upgrade readiness, verify target/jump version paths via huawei-datacom-advisor and official Release Notes, deterministically check Flash free space, startup consistency, hardware health, and HA sync states from pre-upgrade display logs, and generate tailored HA rolling/ISSU upgrade SOPs and rollback playbooks (Standalone, Dual-MPU ISSU, iStack, CSS, M-LAG, USG HRP, AC+AP). Trigger whenever the user asks to upgrade Huawei switch/router/firewall/AC/AP/OLT software or patches, check Flash space or upgrade readiness, plan an ISSU or M-LAG/iStack/CSS/HRP rolling upgrade, or write a Huawei upgrade & rollback MOP. Do NOT use for competitor config translation (use huawei-config-translation) or routine cloud inspections (use huawei-network-inspection).
compatibility: Requires Python 3.8+ (standard library only for local pre-upgrade readiness checks). Composes with huawei-datacom-advisor (for official recommended versions & AC-AP version mapping), huawei-cutover-and-diff (for post-upgrade Pre/Post state diff), and huawei-netops-collector.
metadata:
  author: wuchenchen
  version: "1.0.0"
  platform: huawei-vrp-yunshan-upgrade
license: MIT
---

# Huawei Network Device Software & Patch Upgrade Advisor (华为设备版本升级评估与平滑升级 SOP)

[中文使用指南](README.md) · [来源与改编说明](UPSTREAM.md)

首次用本地工具或切换环境时，在技能目录运行 `python3 scripts/check_env.py`。纯问答可跳过。没有终端或 Python 时标明未检测，先做人工复核。

缺环境时先找已有解释器。获准后从可信来源补齐 Python，缺随包文件则复核同版技能后补装。完成后重跑本项检查。需要文档依赖时可从已装的华为 Stack 入口用 `scripts/setup_env.py` 预览。

Use this skill to plan and validate **zero-surprise Huawei VRP5 / VRP8 / YunShan / USG / AC-AP / OLT software and patch upgrades**, combining deterministic local pre-upgrade readiness auditing (`scripts/check_upgrade_readiness.py`) with official version-path verification and topology-specific HA rolling/ISSU upgrade & rollback playbooks.

## Skill Boundaries & Handoff Matrix

| Stage / Need | Route To |
| --- | --- |
| Pre-upgrade readiness inspection (Flash space, startup/saved-config sync, slot health, HA state), HA rolling/ISSU upgrade SOP & rollback plan | **This skill (`huawei-device-upgrade`)** |
| Checking official recommended VRP/YunShan versions, SPH/HP patches, and AC↔AP version compatibility | `huawei-datacom-advisor` (`recommeded-product-version`, `ac-ap-mapping`) |
| Collecting pre/post upgrade read-only `display` logs safely across devices | `huawei-netops-collector --profile upgrade` |
| Comparing Pre-upgrade vs Post-upgrade live routing/interface/ARP/MAC states | `huawei-cutover-and-diff` |

## Scope of the assessment

Use sanitized local captures and official documentation supplied by the user or obtained through authorized access. The deliverables are an advisory report and a change-plan draft. Only authorized staff can approve or perform uploads, startup changes, switchover, reboots or rollback through their change process. Missing topology, actual image size, or required observations produce HOLD. HA, stack and multi-slot coverage requires independent member-by-member verification. GO is limited to parsed offline checks.

## Zero-Hallucination & Safety Guardrails

1. **NEVER Fabricate Versions, Patch IDs, or Intermediate Jump Paths**: Every target version, SPH/HP patch, BootROM/CPLD dependency, and cross-version transition (e.g., VRP5→VRP8 or multi-hop major release jumps) **must** be verified via **`huawei-datacom-advisor`** + official **`support.huawei.com` Release Notes & Upgrade Guide**. If unverified (e.g., locked `lvl=4` account), mark explicitly as **`[待人工核对]`**.
2. **Flash Space & Saved-Config Hard Gate**: Never proceed with file upload or `startup system-software` if Flash free space on *any* MPU/member slot is `< 1.2x` target `.cc` image size, or if `saved-configuration` is unsaved/mismatched with `next-startup saved-configuration`.
3. **HA Sync Gate**: Never initiate ISSU, iStack/CSS, M-LAG, or HRP rolling upgrade while a member/slot is Fault/Unregistered or HA sync is split/degraded — resolve hardware/HA faults first.
4. **Always Verify Digital Signatures & Preserve Rollback Image**: Always verify `.cc`/`.pat` SHA256/digital signature after upload and keep the original running `.cc` file intact in Flash until post-upgrade stabilization completes.

---

## End-to-End Workflow

### Pre-Flight: Local Environment Check (Run First)

```bash
python3 scripts/check_env.py
# If pre-upgrade captures already exist:
python3 scripts/check_env.py --capture /absolute/path/to/pre_upgrade_logs/
```

Confirm all **`REQ`** items (`Python >= 3.8`, `scripts/check_upgrade_readiness.py`) report `PASS`.

---

### Phase 0: Upgrade Requirements Interview Gate (`grilling` Protocol)

Review only the device inventories and sanitized pre-upgrade logs the user provides. Ask only unresolved frontier questions (numbered, with `➡️` defaults; see [assets/upgrade-intake-template.md](assets/upgrade-intake-template.md)):

1. **Target Fleet & Roles**: Exact hardware models, current VRP/YunShan versions & patches, target version/patch (or whether to check official recommended version via `huawei-datacom-advisor`).
2. **HA Topology Mode**: `Standalone` / `Modular Dual-MPU ISSU` / `iStack` / `CSS` / `M-LAG Dual-Homing` / `USG HRP Active/Standby` / `AC + FIT AP` / `OLT`.
3. **Target Image Specs & Window**: Target `.cc`/`.pat` file size (MB) for Flash checks, maintenance window duration, max tolerable interruption, and on-site Console/OOB readiness.
4. **Pre-Upgrade Capture Availability**: Local path to captured `display version` / `display startup` / `dir` / `display device` / HA logs (or instruct collection via `huawei-netops-collector --profile upgrade`).

---

### Phase 1: Official Version-Path Verification & Deterministic Readiness Audit

1. **Verify Target & Jump Path** (see [references/version-path-and-verification.md](references/version-path-and-verification.md)):
   - Invoke `huawei-datacom-advisor` (`recommeded-product-version`; plus `ac-ap-mapping` whenever wireless AC/APs are upgraded) and check official Release Notes on `support.huawei.com` for:
     - Direct upgrade vs mandatory intermediate transition release;
     - BootROM / CPLD / License / Feature-package compatibility;
     - ISSU compatibility matrix (not every minor-to-major jump supports hitless ISSU!).
2. **Run Deterministic Pre-Upgrade Readiness Check (`scripts/check_upgrade_readiness.py`)**:
   ```bash
   python3 scripts/check_upgrade_readiness.py /abs/path/to/pre_upgrade_logs/ \
     --image-size-mb 260 \
     -o /abs/path/to/upgrade_readiness_report.md
   ```
   Pass `--json` for structured output. Specify `--topology standalone` only for a confirmed single device; HA and unknown topology require manual review. Exit 3 signals HOLD or NO-GO. Use a new filename for each output.
   Deterministically checks:
   - Recognized running version and `display startup` current vs next-startup software & saved-configuration alignment;
   - Patch inventory, target path and signatures must be independently checked against the official documentation.
   - Flash free space on every detected slot/MPU against `1.2x` `--image-size-mb` (P0 BLOCKER if insufficient);
   - Hardware health (`display device`) for Fault / Offline / Unregistered boards, fans, or PSUs (P0 BLOCKER);
   - HA sync state (`display stack` / `display css status` / `display m-lag` / `display hrp state` / `display switchover state`) (P0 BLOCKER if degraded).

---

### Phase 2: Generate Topology-Specific Upgrade & Rollback MOP

Select the matching playbook from [references/ha-upgrade-playbooks.md](references/ha-upgrade-playbooks.md) and compile the customer-ready MOP using [assets/upgrade-plan-template.md](assets/upgrade-plan-template.md):

- **Pre-Upgrade Freeze**: `save`, off-box backup of `.cfg`/`.vrpcfg`/License/current `.cc`, and Pre-upgrade baseline capture (`huawei-netops-collector --profile cutover`).
- **Ordered HA Execution**:
  - **M-LAG**: Upgrade & reboot Standby/Node-B first → verify Peer-Link, DFS Group & dual-active Eth-Trunks → upgrade Node-A;
  - **USG HRP**: Upgrade Standby FW first → verify config/session sync → manual switchover (`hrp switch standby`) → verify traffic → upgrade original Active FW;
  - **Dual-MPU ISSU**: `startup issu check system-software <file.cc>` → staged standby load & switchover → verify → finalize (or rollback before commit);
  - **iStack / CSS**: Sync `.cc` to all member slots → verify `display startup` across all slots → ISSU/rolling or coordinated reboot;
  - **AC + FIT AP**: Verify `ac-ap-mapping` first → pre-load AP firmware (`ap-update mode` / `ap-update load`) → upgrade AC (standby then active) → staged AP group reboot.
- **Explicit Rollback Path**: Exact `startup system-software <old.cc>` + `startup saved-configuration <backup.cfg>` + reboot sequence with rollback deadline.

---

### Phase 3: Post-Upgrade Diff & Closure Handoff

1. Once the change owner supplies pre/post captures, use `huawei-cutover-and-diff` with both reviewed capture manifests. Carry the same change ID and stable device IDs across phases, and list the observed interfaces, routes, peers and counts. Keep comparisons with missing identity, time or coverage evidence pending.
2. Compare supplied version, patch, startup, hardware and license evidence with the target. The change owner decides whether to accept the result and save the configuration.
3. Include a next-day health review in the draft handoff for the authorized owner to schedule.

---

## References, Scripts & Assets

- [scripts/check_env.py](scripts/check_env.py) — Zero-dependency Python pre-flight & capture path validator.
- [scripts/check_upgrade_readiness.py](scripts/check_upgrade_readiness.py) — Zero-dependency pre-upgrade readiness auditor (Flash free space vs target image, startup/config consistency, hardware health, HA sync).
- [references/ha-upgrade-playbooks.md](references/ha-upgrade-playbooks.md) — Verified step-by-step upgrade & rollback playbooks for Standalone, Dual-MPU ISSU, iStack, CSS, M-LAG, USG HRP, and AC+FIT AP.
- [references/version-path-and-verification.md](references/version-path-and-verification.md) — Official version-path, transition jump, patch, BootROM/CPLD, and signature verification checklist.
- [assets/upgrade-intake-template.md](assets/upgrade-intake-template.md) — Phase 0 structured upgrade intake checklist.
- [assets/upgrade-plan-template.md](assets/upgrade-plan-template.md) — Customer-ready《华为网络设备版本升级实施方案与回退预案》template.

## 客户文件选用

升级计划用 B05，窗口核算用 W05。列出版本路径、备份核验与回退决策点，附原厂依据。

只做问答时直接回答。需要交付文件时，在已安装的 `huawei-network-stack` 中按 `references/proposal-delivery.md` 选用模板。常用组合为 `--expert huawei-device-upgrade`，特定阶段用 `--pick` 限定编号。将获准证据和待核项交给主会话统一填写，原厂导出件保留原样。缺少文档组件时给出同字段的文字稿并说明缺口。
