---
name: huawei-lld-to-config
description: Deterministically validate modified Huawei Excel LLD workbooks (.xlsx) or structured CSV tables (Devices, VLANs, Interfaces, Routes) for IP/CIDR/VLAN/port conflicts and batch-generate hardened Huawei VRP5, VRP8, and YunShan (云杉) CLI configuration scripts (.cfg UTF-8 no BOM), ZTP manifests (with SHA256), and printable port-cabling label sheets. Trigger whenever the user asks to generate Huawei switch/router configs in bulk from an Excel LLD or CSV spreadsheet, regenerate .cfg scripts after editing an exported O3 eN Master Excel LLD offline, validate an LLD spreadsheet for IP/VLAN conflicts, or produce ZTP manifests and cable label tables. Do NOT use for initial cloud O3 LLD generation from scratch (use huawei-campus-network-planning / huawei-dcn-network-planning) or third-party vendor translation (use huawei-config-translation).
compatibility: Requires Python 3.8+ (standard library only; parses .xlsx via zipfile + XML without external packages). Composes with huawei-config-security-audit (mandatory pre-deployment gate), huawei-campus-network-planning, huawei-dcn-network-planning, and huawei-cutover-and-diff.
metadata:
  author: wuchenchen
  version: "1.0.0"
  platform: huawei-vrp-yunshan-codegen
license: MIT
---

# Huawei Excel LLD to Batch VRP / YunShan Config & ZTP Generator (华为 LLD 批量配置与开局脚本生成)

[中文使用指南](README.md) · [来源与改编说明](UPSTREAM.md)

首次用本地工具或切换环境时，在技能目录运行 `python3 scripts/check_env.py`。纯问答可跳过。没有终端或 Python 时标明未检测，先做人工复核。

缺环境时先找已有解释器。获准后从可信来源补齐 Python，缺随包文件则复核同版技能后补装。完成后重跑本项检查。需要文档依赖时可从已装的华为 Stack 入口用 `scripts/setup_env.py` 预览。

Use this skill when a customer edits VLANs, IP addresses, interfaces, or routes in an Excel LLD **after** O3 eN Master export (or maintains a custom Excel/CSV LLD) and needs **deterministic, conflict-checked batch `.cfg` scripts, ZTP manifests, and cable-label CSVs** without re-running the cloud wizard.

## Skill Boundaries & Workflow Chain

| Stage | Skill |
| --- | --- |
| Initial O3 cloud planning & LLD Excel export | `huawei-campus-network-planning` / `huawei-dcn-network-planning` |
| **Offline Excel/CSV LLD conflict check → batch `.cfg` + ZTP + cable labels** | **This skill (`huawei-lld-to-config`)** |
| Mandatory pre-deployment security & cutover baseline audit | `huawei-config-security-audit --profile pre-cutover` |
| Cutover MOP & Pre/Post live-state diff verification | `huawei-cutover-and-diff` |

## Offline draft boundary

Read only the authorized sanitized spreadsheet. Generate drafts in a new local directory outside any automatic provisioning path. The manifest and configuration files stay local. Do not connect to equipment, serve files, publish a ZTP package, or activate configurations. Authorized engineers control verification, sign-off, credential handling and any later deployment. With chat-only tools, return a draft mapping and list checks still outstanding.

## Safety & Code-Generation Guardrails

1. **Zero Hardcoded Real Passwords**: `scripts/lld_to_cfg.py` NEVER embeds hardcoded real admin or SNMP passwords; it outputs explicit `<ROTATE_STRONG_PASSWORD>`, `<ROTATE_SNMP_AUTH_KEY>`, and `<ROTATE_SNMP_PRIV_KEY>` placeholders so engineers inject real credentials securely at staging time.
2. **Hardened-by-Default Templates**: Every generated `.cfg` defaults to **SSHv2 only** (`stelnet server enable`, `protocol inbound ssh`, `authentication-mode aaa`, `idle-timeout 10 0`), **SNMPv3 SHA2-256 + AES-256**, `stp bpdu-protection` (campus switches), `dhcp enable` when relay/global DHCP is present, and explicit `undo shutdown` on active `Vlanif` gateways.
3. **Mandatory Conflict Gate Before Rendering**: `lld_to_cfg.py` automatically halts on P0 LLD conflicts (duplicate IP addresses across devices, invalid VLAN IDs outside `1–4094`, space-containing Hostnames, duplicate `(Hostname, Interface)` rows, invalid IPv4/CIDR syntax).
4. **Mandatory Downstream Audit & Lab Pre-Load**: Always run generated `.cfg` files through **`huawei-config-security-audit`** and test on a staging switch or lab/eNSP before production cutover. Mark any platform-specific command differences (`VRP5` vs `VRP8`/`YunShan` `commit`, `undo portswitch`) clearly.

---

## End-to-End Workflow

### Pre-Flight: Local Environment Check (Run First)

```bash
python3 scripts/check_env.py
# If an LLD .xlsx or CSV directory already exists:
python3 scripts/check_env.py --lld /absolute/path/to/lld.xlsx
```

Confirm all **`REQ`** items (`Python >= 3.8`, `scripts/lld_to_cfg.py`) report `PASS`.

---

### Phase 0: Schema Mapping & Hardening Preferences Gate

Inspect the user's `.xlsx` or CSV folder first (Chinese & English sheet/column aliases are documented in [references/lld-schema-and-mapping.md](references/lld-schema-and-mapping.md)). If starting from scratch, emit clean starter CSV templates via:

```bash
python3 scripts/lld_to_cfg.py --init-template /abs/path/lld_templates/
```

Confirm unresolved options concisely with `➡️` defaults:
- **Target OS platform** (`VRP5` ➡️ default for S-series campus vs `VRP8`/`YunShan` for CloudEngine/NetEngine, which adds `commit` reminders and L3 `undo portswitch` handling).
- **Hardening baseline**: SSH-only + SNMPv3 SHA2-256 + `stp bpdu-protection` (➡️ ON by default), NTP & Syslog IPs.
- **Output directory**: Choose a new draft folder outside deployment or automatic ZTP directories.

---

### Phase 1: Validate LLD & Batch-Generate Configs (`scripts/lld_to_cfg.py`)

1. **Dry Validation Only (Optional Gate)**:
   ```bash
   python3 scripts/lld_to_cfg.py /abs/path/to/lld.xlsx --validate-only
   ```
2. **Full Batch Generation**:
   ```bash
   python3 scripts/lld_to_cfg.py /abs/path/to/lld.xlsx \
     --out-dir /abs/path/99_Temp/generated_cfgs/ \
     --ntp-server 192.0.2.100 \
     --syslog-server 192.0.2.101
   ```

Deliverables written to `--out-dir`:
- `<Hostname>.cfg` (one UTF-8 no-BOM Huawei CLI file per device);
- `ztp-manifest.csv` (`Hostname,SN,Role,Model,Platform,MgmtIP,ConfigFile,ConfigSHA256`) for DHCP Option 148 / USB ZTP staging;
- `port-labels.csv` (`LocalDevice,LocalPort,PeerDevice,PeerPort,Mode,VLAN_or_IP`) for physical cable labeling;
- `generation-report.md` summarizing conflicts, auto-normalized trunk VLAN lists, and per-device stats.

For an installation handoff, copy the six `port-labels.csv` columns as planned endpoints. Add the observed local and peer ports, physical link ID, evidence, reviewer and as-built LLD revision when the field team returns its records. Keep the generated labels as the design baseline. [Stack field handoff example](https://github.com/cecewu3/cece-agent-skills/blob/main/skills/huawei-network-stack/references/lifecycle-handoff.md)

---

### Phase 2 & 3: Security Audit Gate & Staging Handoff

1. Run **`huawei-config-security-audit`** on `--out-dir` (`--profile pre-cutover`) to identify detectable issues and verify only expected `<ROTATE_*>` placeholders remain.
2. Review ZTP / staging checklist in [references/ztp-and-staging-guide.md](references/ztp-and-staging-guide.md) (DHCP Option 148, SHA256 check, password injection, and lab pre-load).
3. Hand off to **`huawei-cutover-and-diff`** when preparing the live maintenance window.

---

## References, Scripts & Assets

- [scripts/check_env.py](scripts/check_env.py) — Zero-dependency Python pre-flight & LLD path validator.
- [scripts/lld_to_cfg.py](scripts/lld_to_cfg.py) — Zero-dependency `.xlsx`/CSV LLD conflict validator and batch Huawei VRP5/VRP8/YunShan `.cfg`, `ztp-manifest.csv`, and `port-labels.csv` generator.
- [references/lld-schema-and-mapping.md](references/lld-schema-and-mapping.md) — Excel/CSV sheet schema, Chinese/English column aliases, O3 LLD mapping notes, and VRP5 vs VRP8/YunShan CLI differences.
- [references/ztp-and-staging-guide.md](references/ztp-and-staging-guide.md) — ZTP (DHCP Option 148 / USB) staging workflow, credential rotation, and pre-cutover QA handoff.
- [assets/lld-input-spec-template.md](assets/lld-input-spec-template.md) — Human-readable LLD table format specification & example rows.

## 地址与图纸交接

地址规划工具给出的 `VLANs.csv` 只含网关行。先将核实后的变更合入完整 LLD 副本，保留设备、二层 VLAN 和中继等信息，再用 `python3 scripts/lld_to_cfg.py 副本目录 --validate-only`。同一设备下不同 VLAN 网关网段重叠、常规子网网关占用网络或广播地址时停止。同一输入未区分 VRF，独立路由域分开核查。已有 `port-labels.csv` 可交 `huawei-network-topology` 绘制设计图，无须为画图重新生成配置。

## 客户文件选用

LLD 评审用 B01，连线和竣工回填用 W06。保留原件版次，未经现场确认不填实际端点。

只做问答时直接回答。需要交付文件时，在已安装的 `huawei-network-stack` 中按 `references/proposal-delivery.md` 选用模板。常用组合为 `--expert huawei-lld-to-config`，特定阶段用 `--pick` 限定编号。将获准证据和待核项交给主会话统一填写，原厂导出件保留原样。缺少文档组件时给出同字段的文字稿并说明缺口。
