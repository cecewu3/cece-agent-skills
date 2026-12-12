---
name: huawei-cutover-and-diff
description: Generate standardized Huawei network cutover implementation plans (MOP, blast-radius check, staged execution, stop-loss criteria, rollback playbook) and execute deterministic Pre/Post live-state log diff verification (display interface brief, ip routing-table, ospf/bgp peer, eth-trunk, vrrp, hrp, m-lag, stp, arp, mac-address) to produce an advisory GO/HOLD/ROLLBACK review report. Trigger whenever the user asks to write a Huawei network cutover plan or rollback SOP, compare pre-cutover vs post-cutover Huawei VRP/YunShan display logs, verify business recovery after switch/router/firewall migration, or run an automated cutover diff check. Do NOT use for translating third-party configs (use huawei-config-translation) or cloud NetCareCloud inspections (use huawei-network-inspection).
compatibility: Requires Python 3.8+ (standard library only; completely offline). Optionally composes with huawei-config-security-audit, huawei-config-translation, huawei-netops-collector, and grilling skills.
metadata:
  author: wuchenchen
  version: "1.0.0"
  platform: huawei-vrp-yunshan-cutover
license: MIT
---

# Huawei Network Cutover Planning & Pre/Post State Diff (华为网络割接方案与现网前后状态比对)

[中文使用指南](README.md) · [来源与改编说明](UPSTREAM.md)

首次用本地工具或切换环境时，在技能目录运行 `python3 scripts/check_env.py`。纯问答可跳过。没有终端或 Python 时标明未检测，先做人工复核。

缺环境时先找已有解释器。获准后从可信来源补齐 Python，缺随包文件则复核同版技能后补装。完成后重跑本项检查。需要文档依赖时可从已装的华为 Stack 入口用 `scripts/setup_env.py` 预览。

**Local advisory workflow.** Use only specifically authorized, sanitized local copies. When a CLI is unavailable, compare pasted sanitized excerpts using the same rules; record that the comparison was manual. Produce a draft or recommendation. Authorized change personnel own production approval, deployment, restarts, rollback and scheduling. Do not connect to devices, start remote collection, run device commands, or request secrets in chat.


Use this skill to bridge the highest-risk gap in Huawei network delivery: moving safely from reviewed configurations to live production cutover via **Mode A (Cutover & Rollback MOP Generation)** and **Mode B (Deterministic Pre/Post Live-State Diff Verification)**.

## Dual-Mode Routing & Sibling Boundaries

| Mode / Need | Use This Skill? | Route / Action |
| --- | --- | --- |
| Write a Huawei cutover plan (MOP), staged execution steps, pre-collection list, stop-loss & rollback triggers | **Yes — Mode A** | Phase 0 → Phase 1A (`assets/cutover-plan-template.md`) |
| Compare Pre-cutover vs Post-cutover Huawei `display` logs and decide `PASS / WARN / ROLLBACK_RECOMMENDED` | **Yes — Mode B** | Phase 0 → Phase 1B (`scripts/diff_cutover.py`) |
| Audit `.cfg` security baseline & cutover blockers *before* the window | **Upstream Gate** | Run `huawei-config-security-audit --profile pre-cutover` first |
| Collect read-only Pre/Post `display` logs across devices safely on macOS/Linux | **Companion** | Use `huawei-netops-collector --profile cutover` |
| Full O3 NetCareCloud health inspection or project handover QA after cutover | **Downstream** | Use `huawei-network-inspection` |

## Safety & Cutover Redlines

1. **Pre-Cutover Gate Mandatory**: Never finalize a cutover plan without confirming (a) target `.cfg` has passed syntax & security audit (zero `****`/`$$INPUT` markers, no accidental `Vlanif shutdown`), (b) full rollback configs/cabling diagrams exist, and (c) Pre-cutover baseline captures are archived locally before touching live devices.
2. **Explicit Stop-Loss & Rollback Window**: Every cutover MOP must define a hard **point-of-no-return / rollback trigger time** (typically reserving at least 30% of the maintenance window for clean rollback) and concrete P0 rollback triggers (e.g., core uplink down, OSPF/BGP peer stuck non-Full/Established, HRP/M-LAG split-brain, or unrecovered >10% ARP/MAC loss).
3. **Never Fabricate Live Data**: Base all Pre/Post verdicts strictly on parsed capture files. Explicitly distinguish **planned topology changes** (e.g., intentional interface remapping or newly retired routes) from **unplanned regressions** during Phase 2 review.
4. **Sanitization Hygiene**: Use only sanitized copies in a controlled local directory. Treat generated reports as sensitive and obtain authorization before sharing; placeholders suffice for device identity.

---

## End-to-End Workflow

### Pre-Flight: Local Environment Check (Run First)

```bash
python3 scripts/check_env.py
# When Pre/Post captures already exist:
python3 scripts/check_env.py --pre /abs/path/pre/ --post /abs/path/post/
```

Confirm all **`REQ`** items (`Python >= 3.8`, `scripts/diff_cutover.py`, and paths if supplied) report `PASS`.

---

### Phase 0: Requirements & Mode Selection Gate (`grilling` Protocol)

Inspect the specific local files identified by the user for this task.
- **Fast-Path**: If the user already gives `--pre` and `--post` capture files asking for a diff report, jump directly to **Mode B (`scripts/diff_cutover.py`)**.
- Otherwise ask only the unresolved frontier questions (numbered, with `➡️` defaults):
  1. **Cutover Mode**: Mode A (MOP & rollback plan), Mode B (Pre/Post log diff), or Both (➡️ Both for active cutover projects).
  2. **Scope & Topology**: Device roles/models, HA mechanism (`M-LAG` / `CSS` / `iStack` / `VRRP` / `USG HRP` / standalone), replacement vs migration vs expansion.
  3. **Maintenance Window & Blast Radius**: Window start/end, max tolerable interruption, affected business VLANs/services, rollback deadline, on-site vs remote console/OOB access.
  4. **Planned Delta Exemptions** *(Mode B)*: Any intentionally changed interfaces, next-hops, or retired peers so they are not falsely flagged as regressions.

---

### Phase 1A (Mode A): Build Cutover Implementation & Rollback Plan

Consult [references/cutover-sop-and-rollback.md](references/cutover-sop-and-rollback.md) and draft the customer-ready plan using [assets/cutover-plan-template.md](assets/cutover-plan-template.md):

1. **T-7d to T-1d Preparation**: Config audit (`huawei-config-security-audit`), hardware/optics burn-in, cable labeling, backup of current device configs & software packages, and pre-cutover baseline collection commands.
2. **T-0 Staged Execution**: Order steps to minimize blast radius (standby node first in M-LAG/HRP/VRRP pairs → verify dual-homing/sync → active node; preserve OOB management throughout).
3. **Verification & Stop-Loss Matrix**: Embed exact Huawei `display` verification commands (`display interface brief`, `display ip routing-table`, `display ospf peer brief`, `display bgp peer`, `display eth-trunk`, `display vrrp brief`, `display hrp state`, `display m-lag`, `display stp brief`, `display arp`, `display mac-address`) and clear Go/Rollback thresholds.
4. **Step-by-Step Rollback Playbook**: Exact reverse cabling / config restore steps with estimated rollback duration.

---

### Phase 1B (Mode B): Deterministic Pre/Post Live-State Diff (`scripts/diff_cutover.py`)

Run the bundled zero-dependency Python diff engine on a pair of files or two capture directories. Use reviewed [capture manifests](references/capture-manifests.md) to match stable device IDs across phases. Each manifest identifies the change, capture time and SHA-256 of the local file.

```bash
python3 scripts/diff_cutover.py \
  --pre /abs/path/pre_capture/ \
  --post /abs/path/post_capture/ \
  --pre-manifest pre_manifest.csv --post-manifest post_manifest.csv \
  --arp-drop-pct 10 \
  --mac-drop-pct 10 \
  -o /abs/path/cutover_diff_report.md
```

Use `--json` for structured output and a new output filename. Use repeatable `--require-command` for the expected commands on every device. Old captures without paired manifests are preliminary and stay on hold. Verify known identity conflicts before comparing results. Exit codes `0`, `1`, `2`, and `3` represent a scoped PASS, I/O or input error, WARN or argument error, and a P0 found using paired evidence. The authorized change owner reviews the plan and business acceptance before making the production decision.

What `diff_cutover.py` deterministically detects:
- **P0 (`ROLLBACK_RECOMMENDED`)**: Active physical/logical interfaces transitioning `UP -> DOWN`; lost OSPF `Full` or BGP `Established` neighbors; Eth-Trunk down or member port drop; HRP/M-LAG/VRRP abnormal HA state loss; critical route loss; ARP or MAC table sharp drop exceeding threshold (`>10%` default).
- **P1 (`WARN`)**: Next-hop changes on surviving routes, STP port role/state regression (`FORWARDING -> DISCARDING`), moderate BGP received-prefix drops, or missing Pre/Post command sections.
- **INFO**: Newly UP interfaces, newly learned routes/peers, minor ARP/MAC growth.

---

### Phase 2: Contextual Engineering Review & Go/Rollback Decision

Consult [references/diff-rules-and-thresholds.md](references/diff-rules-and-thresholds.md):
1. Reconcile every P0/P1 diff against the **Planned Delta Exemptions** (e.g., if `GE0/0/1` was intentionally migrated to `10GE1/0/1`, annotate as `Planned Migration` rather than `Unplanned Regression`).
2. Verify remaining unplanned regressions with targeted follow-up checks (e.g., `display interface <intf>` optical power/CRC, `display ospf error`, `display hrp state verbose`).
3. Present the advisory recommendation for authorized human sign-off using [assets/cutover-diff-summary-template.md](assets/cutover-diff-summary-template.md). Retain the associated business requirement IDs, acceptance targets, observed results and evidence. If a critical business check is pending, record it for review along with any device checks that passed. Propose T+1d health inspection via **`huawei-network-inspection`**.

---

## References, Scripts & Assets

- [scripts/check_env.py](scripts/check_env.py) — Zero-dependency Python pre-flight & Pre/Post capture path checker.
- [scripts/diff_cutover.py](scripts/diff_cutover.py) — Zero-dependency Huawei Pre/Post `display` log diff engine supporting single files or matched directories.
- [references/cutover-sop-and-rollback.md](references/cutover-sop-and-rollback.md) — End-to-end Huawei cutover SOP (T-7d → T-0 → T+1d), pre-collection command pack, and rollback triggers.
- [references/diff-rules-and-thresholds.md](references/diff-rules-and-thresholds.md) — Per-protocol diff thresholds & Campus/DCN M-LAG/USG HRP/WAN interpretation rules.
- [assets/cutover-plan-template.md](assets/cutover-plan-template.md) — Customer-ready《华为网络割接实施方案与应急回退预案》template.
- [assets/cutover-diff-summary-template.md](assets/cutover-diff-summary-template.md) — 《割接前后现网状态比对与放行结论报告》template.

## 客户文件选用

割接前计划用 B04 和 W05，割接后比对用 B06。关联变更号、窗口与同一对象的前后证据，放行由授权人员确认。

只做问答时直接回答。需要交付文件时，在已安装的 `huawei-network-stack` 中按 `references/proposal-delivery.md` 选用模板。常用组合为 `--expert huawei-cutover-and-diff`，特定阶段用 `--pick` 限定编号。将获准证据和待核项交给主会话统一填写，原厂导出件保留原样。缺少文档组件时给出同字段的文字稿并说明缺口。
