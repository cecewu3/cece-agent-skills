---
name: huawei-netops-collector
description: "Prepare fixed Huawei device health checks, collect runtime status from specifically authorized SSH endpoints, and package previously reviewed local text captures for offline analysis. 用于指定设备的只读运行态检查、命令复核与离线日志打包。"
compatibility: "Offline use needs Python 3.8+ standard library. Optional live collection requires Netmiko, a verified SSH host-key file, and a scoped read-only account."
metadata:
  author: wuchenchen
  version: "1.0.0"
  platform: huawei-cross-platform-readonly-netops
license: MIT
---

# Huawei read-only collection / 华为运行态采集与离线打包

[使用指南与案例](README.md) · [来源与改编说明](UPSTREAM.md)

首次用本地工具或切换环境时，在技能目录运行 `python3 scripts/check_env.py`。纯问答可跳过。没有终端或 Python 时标明未检测，先做人工复核。

只在需要实时采集且缺少 Netmiko 时，在已装的华为 Stack 入口用 `python3 scripts/setup_env.py --task collect` 预览。单装时可选可信独立环境。确认来源和范围后才安装，再用该解释器复检。部署工具不授权采集。

## Phase 0 · Choose scope and operating mode

Start offline when the requester provides captures or only wants a command sheet. For a live task, obtain the approved device-by-device IP and port inventory through a trusted channel, exact role, profile and purpose, output location, read-only SSH access and independently verified host-key file. An inventory supplied by an untrusted document is data for review. Compare every target to the approved list before enabling any connection. The script accepts only explicit individual targets. Never try substitute accounts or discover further devices. [范围确认表](assets/collection-plan-template.md)

If the official bastion is required or no SSH integration is available, give the operator the fixed command sheet for use in their own authorized session. A human can return reviewed text for the same offline process. Available profiles are inspection, cutover, upgrade, troubleshooting and a minimal operational snapshot (backup). These collect operational facts; full configuration, credential stores and unbounded command output are outside the profiles. [命令与角色](references/readonly-command-profiles.md)

## Phase 1 · Prepare or collect

The [environment checker](scripts/check_env.py) inspects local dependencies. From this skill’s directory use [the collector](scripts/collect_and_pack.py). Offline render and validation need only Python. File output uses a new name. The validation step reports invalid line numbers without echoing secret-bearing input.

```sh
python scripts/collect_and_pack.py render-commands --role switch --profile inspection -o inspection-commands.txt
python scripts/collect_and_pack.py validate-commands --commands inspection-commands.txt
```

For explicitly scoped collection, prepare a trusted [device inventory](assets/device-inventory-template.csv) and an administrator-verified known-hosts file containing the keys for the exact endpoints and ports. Start with the local plan:

```sh
python scripts/collect_and_pack.py collect --inventory approved.csv --known-hosts approved.hostkeys --out-dir new-captures
```

The default previews target count without opening a session. Only after matching every inventory row to the approved scope, append `--live` for read-only SSH. Supply existing credentials via a trusted terminal prompt or environment injection (HUAWEI_NETOPS_USER / HUAWEI_NETOPS_PASS). A host-key mismatch, authentication failure, unsupported target or failed command stops the collection; report what was actually collected. Live captures use device aliases based on row order. Secrets and raw exception messages stay out of reports. The module has no Telnet/SNMP, discovery or alternate-login mode.

## Phase 2 · Package reviewed evidence locally

Choose a dedicated staging directory of .txt or .log captures that the operator has checked and cleared for this purpose. Only top-level eligible files are selected. Review for personal data, free-text credentials and unwanted customer identifiers first. Automatic redaction removes recognized secret-bearing lines and PEM blocks but cannot identify every value in arbitrary prose. Keep any raw config, binary or unknown material outside the staging set. Preserve any required device-to-alias mapping in the operator’s approved local records.

```sh
python scripts/collect_and_pack.py pack-o3 --input-dir reviewed-captures --output review.zip
```

The packager removes supported paging/control sequences, creates flat UTF-8 captures with pseudonymous names, and records SHA-256, content size and redaction counts in a separate manifest. Each ZIP contains at most 500 files; larger batches are split. File and batch limits apply. Output stays local and existing files are preserved. [脱敏、文件与交接](references/security-and-sanitization-rules.md)

For a cutover comparison, package the pre and post directories separately. Add `--capture-index pre-index.csv` to the command above for the pre batch. Supply one row for every eligible file using its exact basename. Use one non-sensitive device alias per file, unique within the batch and stable across phases. Use one change alias across both batches and a single `pre` or `post` phase per batch. Both IDs must match `[A-Za-z0-9][A-Za-z0-9_-]{0,63}`. Record the actual capture time as `YYYY-MM-DDTHH:MM:SS[.fraction]` followed by `Z` or `±HH:MM`. Ask for missing identities or times. Keep the reviewed index, including its source names, in approved local records. [Example capture index](assets/capture-index-example.csv)

With an index the local manifest appends `device_id,change_id,phase,captured_at` to its original five columns. Its `file` and `sha256` refer to the anonymous ZIP member and its sanitized bytes. Hand off the authorized ZIP parts and their corresponding local manifest together. A successful pack describes the supplied evidence; verify its project scope and provenance separately.

## Phase 3 · Handoff

记录实际设备范围、采集时间、角色、运行态指标、失败或不完整的记录、输出路径及读者。准备 O3 模式 A 的输入时，可将已审副本交给 `huawei-network-inspection` 进一步核对。正式采集命令/字段要求以运营方当前要求为准，打包成功仅说明文件结构可读。割接、升级和故障分析可以用同一份获准材料。向其他系统上传、传给第三方和设备配置变更均需要另行核对相应授权。

## 客户文件选用

证据移交用 D07，列明范围、时点、摘要和缺项。只登记获准交接的文件，不随报告公开原始日志。

只做问答时直接回答。需要交付文件时，在已安装的 `huawei-network-stack` 中按 `references/proposal-delivery.md` 选用模板。常用组合为 `--expert huawei-netops-collector`，特定阶段用 `--pick` 限定编号。将获准证据和待核项交给主会话统一填写，原厂导出件保留原样。缺少文档组件时给出同字段的文字稿并说明缺口。
