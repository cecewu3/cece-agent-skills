---
name: huawei-boq-review
description: 按站点、料号和审批证据做现网利旧评估和采购差额核算。Audit Huawei Datacom, Campus, DCN, FTTO, SD-WAN, and Security BOQ spreadsheets (.xlsx/.csv exported from UniSTAR SCT or channel quoting sheets) for structural completeness, modular chassis mandatory subcards/power/fans, optical transceiver pairing, AP/AC/NCE/USG License omissions, HA redundancy, and BOM hygiene, then build a structured verification queue for live Huawei Info-Finder ground-truth checks (power/weight/heat, optics compatibility, PoE budget, EOM/EOS) via huawei-datacom-advisor. Trigger whenever the user asks to review a Huawei BOQ or BOM list, check SCT configuration completeness, find missing boards/power/fans/optics/licenses in a Huawei quotation, or pre-validate a BOQ before importing it into O3 eN Master planning tools. Do NOT use for full LLD generation (use huawei-*-network-planning) or single-model standalone lookups without a BOQ (use huawei-datacom-advisor).
compatibility: Requires Python 3.8+ (standard library only for offline .xlsx/.csv structural auditing). Composes with huawei-datacom-advisor (for live Info-Finder hardware/optics/License/PoE/EoX ground-truth checks) and downstream huawei-*-network-planning skills.
metadata:
  author: wuchenchen
  version: "1.0.0"
  platform: huawei-boq-and-infofinder
license: MIT
---

# Huawei Network BOQ Completeness & Compliance Review (华为网络配单 BOQ 合规与完整性审查)

[使用说明](README.md) · [来源与改编说明](UPSTREAM.md)

首次用本地工具或切换环境时，在技能目录运行 `python3 scripts/check_env.py`。纯问答可跳过。没有终端或 Python 时标明未检测，先做人工复核。

缺环境时先找已有解释器。获准后从可信来源补齐 Python，缺随包文件则复核同版技能后补装。完成后重跑本项检查。需要文档依赖时可从已装的华为 Stack 入口用 `scripts/setup_env.py` 预览。

Use this skill to catch costly pre-sales and pre-delivery BOQ mistakes **before procurement or O3 eN Master import** by combining a zero-dependency local `.xlsx`/`.csv` structural auditor (`scripts/review_boq.py`) with live official ground-truth verification through **`huawei-datacom-advisor`**.

## Skill Boundaries & Workflow Chain

| Stage | Skill | Role |
| --- | --- | --- |
| **1. BOQ Structural Audit** | **This skill (`huawei-boq-review`)** | Parse `.xlsx`/`.csv`, classify hardware/optics/licenses/services, flag structural gaps, build live verification queue |
| **2. Ground-Truth Lookup** | `huawei-datacom-advisor` | Verify real power/weight/BTU, optical module compatibility, License items, PoE budgets, stack rules, and EOM/EOS dates |
| **3. Network Planning** | `huawei-campus-network-planning` / `huawei-dcn-network-planning` / `huawei-ftto-network-planning` / `huawei-sdwan-network-planning` | Deliver the verified item list for the requested planning workflow. Import only a compatible template into a specifically approved online project. |

## Zero-Hallucination & Compliance Guardrails

1. **Never Fabricate Specs, BOM Codes, Prices, or EoX Dates**: Local structural checks only verify counts, pairing, and component presence inside the user's BOQ. Every hardware power/heat value, board slot limit, optical transceiver compatibility, required License BOM, and EOM/EOS date **must** be verified live via `huawei-datacom-advisor` (Info-Finder) or marked explicitly as **`[待人工核对]`**.
2. **Confidentiality**: Customer BOQs often contain commercial pricing, discounts, or customer names. Work only with the input and sheets approved for local review. Keep pricing, discounts, customer and site identifiers out of external queries and summaries. Send only specifically approved public model/BOM identifiers to the chosen lookup service. Do not upload, quote, purchase, publish, commit or import automatically.
3. **Explain Missing vs Bundled Items**: Some fixed switches/firewalls bundle built-in fans or single power supplies, and some AP/switch bundles include base RTUs. Always distinguish **confirmed omissions** from **bundle-dependent items requiring SCT/Info-Finder confirmation**.

---

## End-to-End Workflow

### Pre-Flight: Local Tools

```bash
python3 scripts/check_env.py
# If BOQ file is already provided:
python3 scripts/check_env.py --boq "example-boq.xlsx"
```

When using the Python helper, confirm all **`REQ`** items (`Python >= 3.8`, `scripts/review_boq.py`, and `--boq` readability if given) report `PASS`.

---

### Phase 0: Lightweight BOQ Context Intake

Inspect the BOQ file first (`scripts/review_boq.py` auto-detects sheets and columns). Only ask concise numbered questions with `➡️` defaults if critical design context is missing (see [assets/boq-intake-template.md](assets/boq-intake-template.md)):

- **Target scenario**: Campus / IP DCN / CloudFabric DCN / FTTO / SD-WAN / Perimeter Security (➡️ infer from models in BOQ and confirm).
- **Redundancy expectation**: Dual-MPU & Dual-Power for core/chassis, active/standby dual FW, iStack/CSS/M-LAG pairs (➡️ dual redundancy for core/aggregation/perimeter).
- **Live Info-Finder check depth**: Offline structural review only, or full structural review + live `huawei-datacom-advisor` verification for power/heat/optics/EoX (➡️ use the local review unless online verification is requested).

---

### Phase 1: Deterministic Local BOQ Structural Audit (`scripts/review_boq.py`)

Run the zero-dependency Python parser on `.xlsx` (stdlib `zipfile` + XML) or `.csv`:

```bash
python3 scripts/review_boq.py "example-boq.xlsx" \
  --scenario auto \
  -o "boq_structural_audit.md"
```

*(Pass `--json` for structured output or `--sheet "<SheetName>"` to target a specific Excel tab.)*

What `review_boq.py` deterministically audits:
1. **Modular Chassis Completeness**: Detects modular frames (`S12700`/`S7700`/`CE12800`/`CE16800`/`AR6300`/`EA5800` or `机框`/`Chassis`) and checks for MPU main control boards, dual-MPU redundancy, power modules (`>= 2 * chassis`), fan trays, and LPU/PON service boards.
2. **Optics & Cabling Balance**: Summarizes transceiver speeds (`GE`/`10GE`/`25GE`/`40GE`/`100GE`/`400GE`), flags odd optical transceiver counts (missing peer-end modules), and flags fiber/DAC/AOC pairing verification.
3. **License & Subscription Gaps**: Flags WLAN APs present without AC or AP management Licenses; flags USG Firewalls present without threat/IPS/AV/URL signature subscriptions; use the manual checklist to review controller entitlement quantities and any included capacity.
4. **FTTO / POL Completeness** *(when OLT/ONU detected)*: Flags OLT without PON boards, splitters, or ONUs.
5. **HA & Data Hygiene**: Flags a single recognized firewall; manually review core redundancy, zero/negative quantities, duplicate BOM rows, and malformed/missing 8-digit Huawei BOM codes.
6. **Auto-Generated `huawei-datacom-advisor` Queue**: Extracts deduplicated models, optical BOMs, and PoE/AC-AP check targets ready for Phase 2.

When the BOQ has an explicit `Site` or `站点` column, check AP supply evidence by site. A PoE line is a structural clue. Confirm the assigned switch, available ports, per-port limit and total wattage from the WLAN/park design and official specifications. If a `huawei-wlan-planner` AP handoff JSON is available, pass `--ap-handoff` to compare its design counts with BOQ quantities by site and model. Keep reused devices, order quantities and spares explicit when explaining differences. Unscoped quote rows or partial design counts stay pending.

---

### Phase 2: Ground-Truth Verification via `huawei-datacom-advisor`

Follow [references/advisor-handoff-workflow.md](references/advisor-handoff-workflow.md) and [references/boq-audit-checklist.md](references/boq-audit-checklist.md) to resolve every item in the verification queue:
1. **Hardware Config (`hardware-configuration-tool`)**: Confirm chassis slot count, max power (W), heat dissipation (BTU/h), weight (kg), and whether power/fans are bundled or separate.
2. **Optical Compatibility (`hardwarecenter` / `compatQuery`)**: Verify every optical BOM against the target switch/board port speed, wavelength, distance, and SMF/MMF fiber type.
3. **PoE & AC-AP (`PoE` / `ac-ap-mapping`)**: Verify PoE switch total budget against AP/camera PD count + cable distance, and verify AC↔AP version compatibility.
4. **License & EoX (`license-control-items/query` / `eom-eofs-and-eos-date`)**: Verify mandatory RTU/feature licenses and flag any model approaching EOM/EOS (marking `[待人工核对]` if `lvl=3/4` login is unavailable).

---

### Phase 3: Structured Delivery & Planning Handoff

Deliver the final review using [assets/boq-review-report-template.md](assets/boq-review-report-template.md), including:
- Executive verdict (`READY_FOR_INFOFINDER_CHECK / NEEDS_SUPPLEMENT / BLOCKED` from local checks; procurement acceptance requires human verification),
- Categorized BOM summary table,
- Prioritized P0/P1/P2/P3 omissions & risk findings,
- Verified power/heat/rack/PoE & EoX table (with `[待人工核对]` markers where unverified),
- Clean **Downstream Planning Handoff Summary** for `huawei-campus-network-planning` / `huawei-dcn-network-planning` / `huawei-ftto-network-planning` / `huawei-sdwan-network-planning`.

---

## References, Scripts & Assets

- [scripts/check_env.py](scripts/check_env.py) — Zero-dependency Python pre-flight & BOQ file readability checker.
- [scripts/review_boq.py](scripts/review_boq.py) — Zero-dependency `.xlsx`/`.csv` Huawei BOQ parser, 8-dimension structural auditor, and `huawei-datacom-advisor` verification queue builder.
- [references/boq-audit-checklist.md](references/boq-audit-checklist.md) — 8-dimension Huawei SCT BOQ completeness & risk audit rubric.
- [references/advisor-handoff-workflow.md](references/advisor-handoff-workflow.md) — Mapping BOQ verification queues to `huawei-datacom-advisor` Info-Finder micro-tools.
- [assets/boq-intake-template.md](assets/boq-intake-template.md) — Phase 0 lightweight BOQ review intake template.
- [assets/boq-review-report-template.md](assets/boq-review-report-template.md) — Structured《华为网络 BOQ 配单完整性与风险审核报告》template.

## 现网改造与利旧

用已获准的资产表、巡检结论、生命周期和兼容性证据按设备代号复核。按[利旧核算示例](README.md#利旧核算)运行 `scripts/reuse.py`。不得把在线、在库或型号相仿视为获准利旧。逐项区分确认可用、替换、待核与不在需求范围，按站点和 SKU 核算缺口，保留未抵扣原因。将依据和数量交 A04、W04。价格和估算仅保存在获准的内部或商务材料，自行核对税率与币种。

## 客户文件选用

审单报告用 A04，物料差量用 W04。按料号和供货单位记录已列、利旧和备件，商务报价另行授权。

只做问答时直接回答。需要交付文件时，在已安装的 `huawei-network-stack` 中按 `references/proposal-delivery.md` 选用模板。常用组合为 `--expert huawei-boq-review`，特定阶段用 `--pick` 限定编号。将获准证据和待核项交给主会话统一填写，原厂导出件保留原样。缺少文档组件时给出同字段的文字稿并说明缺口。
