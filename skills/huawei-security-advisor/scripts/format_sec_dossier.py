#!/usr/bin/env python3
"""Format and validate Huawei Security official lookup dossiers.

Ingests JSON or CSV findings collected from isecurity.huawei.com,
info.support.huawei.com (Info-Finder Security), and qiankun-saas.huawei.com
via ego-browser, validates required provenance fields, optionally sanitizes
sensitive IPs and credentials (--sanitize), and generates a customer-ready
Markdown verification report plus downstream Skill handoff JSON/Markdown.

Uses Python standard library only (Python 3.8+).
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import ipaddress
import json
import pathlib
import re
import sys
from typing import Any
from urllib.parse import urlparse

REQUIRED_FIELDS = (
    "source_tool",
    "source_url",
    "query_date",
    "category",
    "subject",
    "verdict_or_value",
)

OFFICIAL_HOSTS = (
    "isecurity.huawei.com",
    "info.support.huawei.com",
    "qiankun-saas.huawei.com",
    "support.huawei.com",
)

ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
IPV4_RE = re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b")
IPV6_RE = re.compile(r"\b(?:[0-9a-fA-F]{1,4}:){2,7}[0-9a-fA-F]{1,4}\b")
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"(?<!\d)(?:\+?86[- ]?)?1[3-9]\d{9}(?!\d)")
SECRET_KV_RE = re.compile(
    r"(?i)(\b(?:password|passwd|pwd|secret|token|api[_-]?key|access[_-]?key|cookie|"
    r"authorization|bearer|pre-shared-key|psk|community|private[_-]?key|session[_-]?id)"
    r"\b\s*(?:[:=]\s*|\s+(?:cipher|simple)\s+))([^\s,;\"']+)"
)
ESN_RE = re.compile(r"(?i)(\b(?:esn|serial(?:[-_ ]?number)?|sn)\b\s*[:=]?\s*)([A-Z0-9]{12,24}\b)")

DOC_NETS = (
    ipaddress.ip_network("192.0.2.0/24"),
    ipaddress.ip_network("198.51.100.0/24"),
    ipaddress.ip_network("203.0.113.0/24"),
)
PRIVATE_NETS = (
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("100.64.0.0/10"),
    ipaddress.ip_network("169.254.0.0/16"),
)

CATEGORY_TO_SKILL = {
    "threat-intel": "huawei-hisec-threat-ops",
    "ips": "huawei-nip-asg-content-security",
    "sa-app": "huawei-nip-asg-content-security",
    "url-category": "huawei-nip-asg-content-security",
    "waf": "huawei-config-security-audit",
    "signature-version": "huawei-device-upgrade",
    "security-warning": "huawei-config-security-audit",
    "product-spec": "huawei-boq-review",
    "hardware-bypass": "huawei-boq-review",
    "hardware-config": "huawei-boq-review",
    "license": "huawei-boq-review",
    "command-alarm-log-mib": "huawei-network-troubleshooting",
    "lifecycle-eox": "huawei-device-upgrade",
    "recommended-version": "huawei-device-upgrade",
    "qiankun": "huawei-network-inspection",
}


class SanitizerStats:
    def __init__(self) -> None:
        self.ips_masked = 0
        self.secrets_redacted = 0
        self.pii_redacted = 0


def mask_ipv4_match(match: re.Match[str], stats: SanitizerStats, keep_public_ioc: bool) -> str:
    raw = match.group(0)
    try:
        ip = ipaddress.ip_address(raw)
    except ValueError:
        return raw
    if any(ip in net for net in DOC_NETS):
        return raw
    is_private = any(ip in net for net in PRIVATE_NETS) or ip.is_loopback
    if is_private:
        octets = raw.split(".")
        stats.ips_masked += 1
        return f"{octets[0]}.{octets[1]}.x.x"
    if keep_public_ioc:
        return raw
    octets = raw.split(".")
    stats.ips_masked += 1
    return f"{octets[0]}.{octets[1]}.x.x"


def sanitize_text(text: str, stats: SanitizerStats, *, keep_public_ioc: bool = False) -> str:
    if not text:
        return text

    def _redact_secret(m: re.Match[str]) -> str:
        stats.secrets_redacted += 1
        return f"{m.group(1)}<REDACTED>"

    def _redact_esn(m: re.Match[str]) -> str:
        stats.secrets_redacted += 1
        return f"{m.group(1)}<REDACTED_SN>"

    def _redact_email(_m: re.Match[str]) -> str:
        stats.pii_redacted += 1
        return "<REDACTED_EMAIL>"

    def _redact_phone(_m: re.Match[str]) -> str:
        stats.pii_redacted += 1
        return "<REDACTED_PHONE>"

    def _redact_ipv6(m: re.Match[str]) -> str:
        raw = m.group(0)
        if raw.lower() in ("::1", "::"):
            return raw
        stats.ips_masked += 1
        head = raw.split(":")[0]
        return f"{head}::<REDACTED_IPV6>"

    out = SECRET_KV_RE.sub(_redact_secret, text)
    out = ESN_RE.sub(_redact_esn, out)
    out = EMAIL_RE.sub(_redact_email, out)
    out = PHONE_RE.sub(_redact_phone, out)
    out = IPV4_RE.sub(lambda m: mask_ipv4_match(m, stats, keep_public_ioc), out)
    out = IPV6_RE.sub(_redact_ipv6, out)
    return out


def md_escape(value: Any) -> str:
    if value is None:
        return "—"
    s = str(value).strip()
    if not s:
        return "—"
    return s.replace("|", "\\|").replace("\r\n", "<br>").replace("\n", "<br>")


def load_input(path: pathlib.Path, fmt: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    detected = fmt
    if detected == "auto":
        suffix = path.suffix.lower()
        if suffix == ".csv":
            detected = "csv"
        elif suffix == ".json":
            detected = "json"
        else:
            raise ValueError(f"Cannot auto-detect format for '{path.name}'; specify --format json|csv.")

    if detected == "json":
        raw = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(raw, list):
            return {}, [dict(item) for item in raw if isinstance(item, dict)]
        if isinstance(raw, dict):
            meta = dict(raw.get("meta") or {})
            findings = raw.get("findings")
            if findings is None and all(k in raw for k in ("source_tool", "subject")):
                findings = [raw]
            if not isinstance(findings, list):
                raise ValueError("JSON dossier must be a list of findings or an object containing a 'findings' list.")
            return meta, [dict(item) for item in findings if isinstance(item, dict)]
        raise ValueError("Unsupported JSON root type; expected object or array.")

    if detected == "csv":
        with path.open("r", encoding="utf-8-sig", newline="") as fh:
            reader = csv.DictReader(fh)
            rows = [{(k or "").strip(): (v or "").strip() for k, v in row.items()} for row in reader]
        return {}, rows

    raise ValueError(f"Unsupported format: {detected}")


def validate_and_normalize(
    meta: dict[str, Any],
    findings: list[dict[str, Any]],
    *,
    sanitize: bool,
    keep_public_iocs: bool,
) -> tuple[dict[str, Any], list[dict[str, Any]], list[str], list[str], SanitizerStats]:
    stats = SanitizerStats()
    default_date = str(meta.get("query_date") or "").strip()
    errors: list[str] = []
    warnings: list[str] = []
    normalized: list[dict[str, Any]] = []

    clean_meta = dict(meta)
    if sanitize:
        for k, v in list(clean_meta.items()):
            if isinstance(v, str):
                clean_meta[k] = sanitize_text(v, stats, keep_public_ioc=False)

    for idx, raw in enumerate(findings, start=1):
        row = dict(raw)
        if not str(row.get("query_date") or "").strip() and default_date:
            row["query_date"] = default_date

        row_errors: list[str] = []
        for field in REQUIRED_FIELDS:
            if not str(row.get(field) or "").strip():
                row_errors.append(f"finding #{idx}: missing required field '{field}'")

        url = str(row.get("source_url") or "").strip()
        if url:
            parsed = urlparse(url)
            host = parsed.hostname or ""
            if parsed.scheme != "https" or not host or parsed.username is not None:
                row_errors.append(f"finding #{idx}: source_url must be an HTTPS URL without credentials")
                row["source_url"] = ""
            elif not any(host == h or host.endswith("." + h) for h in OFFICIAL_HOSTS):
                warnings.append(f"finding #{idx}: non-official source — mark [待人工核对]")
                row["_non_official_host"] = True
                row["source_url"] = ""
            else:
                row["source_url"] = parsed._replace(netloc=host, query="", fragment="").geturl()
                if parsed.query or parsed.fragment:
                    warnings.append(f"finding #{idx}: report excludes the query and fragment; verify the exact source locally")
                    row["_source_needs_local_review"] = True

        qdate = str(row.get("query_date") or "").strip()
        if qdate and not ISO_DATE_RE.fullmatch(qdate):
            row_errors.append(f"finding #{idx}: query_date is not ISO YYYY-MM-DD")

        errors.extend(row_errors)

        auth_status = str(row.get("auth_status") or "public").strip().lower()
        needs_manual = (
            auth_status in ("unverified", "degraded", "locked", "pending")
            or bool(row_errors)
            or bool(row.get("_non_official_host"))
            or bool(row.get("_source_needs_local_review"))
            or "[待人工核对]" in str(row.get("verdict_or_value") or "")
        )

        if sanitize:
            is_ioc_row = str(row.get("category") or "").strip().lower() == "threat-intel"
            for k, v in list(row.items()):
                if k == "source_url" or not isinstance(v, str):
                    continue
                allow_pub_ioc = keep_public_iocs and is_ioc_row and k in ("subject", "verdict_or_value")
                row[k] = sanitize_text(v, stats, keep_public_ioc=allow_pub_ioc)

        verdict = str(row.get("verdict_or_value") or "").strip()
        if needs_manual and "[待人工核对]" not in verdict:
            verdict = f"{verdict} [待人工核对]".strip()
        row["verdict_or_value"] = verdict or "[待人工核对]"
        row["auth_status"] = auth_status
        row["needs_manual_verification"] = needs_manual
        row["provenance_ok"] = not row_errors and not bool(row.get("_non_official_host"))
        normalized.append(row)

    return clean_meta, normalized, errors, warnings, stats


def build_handoff_payload(
    meta: dict[str, Any],
    findings: list[dict[str, Any]],
    errors: list[str],
    warnings: list[str],
    stats: SanitizerStats,
    *,
    sanitized: bool,
) -> dict[str, Any]:
    products: list[str] = []
    boms: list[str] = []
    versions: list[str] = []
    signatures: list[dict[str, str]] = []
    threats: list[dict[str, str]] = []
    pending: list[dict[str, str]] = []
    downstream_skills: list[str] = []

    def add_unique(target: list[str], val: str) -> None:
        v = val.strip()
        if v and v not in target:
            target.append(v)

    for f in findings:
        cat = str(f.get("category") or "").strip().lower()
        subj = str(f.get("subject") or "").strip()
        val = str(f.get("verdict_or_value") or "").strip()

        if f.get("product_family"):
            add_unique(products, str(f["product_family"]))
        if cat in ("product-spec", "hardware-bypass", "hardware-config", "license", "recommended-version", "lifecycle-eox"):
            add_unique(products, subj)
        if f.get("bom"):
            add_unique(boms, str(f["bom"]))
        if f.get("software_version"):
            add_unique(versions, str(f["software_version"]))
        if cat == "recommended-version" and val:
            add_unique(versions, f"{subj}: {val}")
        if cat == "signature-version":
            signatures.append({"signature_type": subj, "version": val, "query_date": str(f.get("query_date") or "")})
        if cat in ("threat-intel", "ips", "waf", "url-category", "sa-app", "security-warning"):
            threats.append(
                {
                    "category": cat,
                    "subject": subj,
                    "verdict_or_value": val,
                    "severity": str(f.get("severity") or ""),
                    "default_action": str(f.get("default_action") or ""),
                    "signature_id": str(f.get("signature_id") or ""),
                    "cve": str(f.get("cve") or ""),
                }
            )
        if f.get("needs_manual_verification"):
            pending.append(
                {
                    "subject": subj or "(unnamed)",
                    "category": cat or "unknown",
                    "source_tool": str(f.get("source_tool") or ""),
                    "source_url": str(f.get("source_url") or ""),
                    "reason": "auth_status/provenance check requires human verification",
                }
            )
        mapped = CATEGORY_TO_SKILL.get(cat)
        if mapped:
            add_unique(downstream_skills, mapped)

    return {
        "schema": "huawei-security-advisor-handoff/v1",
        "generated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "scenario": str(meta.get("scenario") or "Huawei Security Official Verification"),
        "query_date": str(meta.get("query_date") or (findings[0]["query_date"] if findings else dt.date.today().isoformat())),
        "sanitized": sanitized,
        "sanitization_stats": {
            "ips_masked": stats.ips_masked,
            "secrets_redacted": stats.secrets_redacted,
            "pii_redacted": stats.pii_redacted,
        },
        "provenance_summary": {
            "total_findings": len(findings),
            "verified_count": sum(1 for f in findings if not f.get("needs_manual_verification")),
            "pending_manual_count": len(pending),
            "error_count": len(errors),
            "warning_count": len(warnings),
        },
        "recommended_downstream_skills": downstream_skills or ["无需衔接"],
        "verified_products": products,
        "verified_boms": boms,
        "verified_versions": versions,
        "signature_baseline": signatures,
        "threat_and_wiki_verdicts": threats,
        "pending_manual_verification": pending,
        "findings": findings,
    }


def render_handoff_markdown(handoff: dict[str, Any]) -> str:
    products = ", ".join(handoff["verified_products"]) or "无"
    boms = ", ".join(handoff["verified_boms"]) or "无"
    versions = "; ".join(handoff["verified_versions"]) or "[待人工核对]"
    sigs = (
        "; ".join(f"{s['signature_type']}: {s['version']}" for s in handoff["signature_baseline"])
        if handoff["signature_baseline"]
        else "未涉及特征库版本核查"
    )
    skills = " / ".join(handoff["recommended_downstream_skills"])
    pending_count = handoff["provenance_summary"]["pending_manual_count"]

    lines = [
        "## 下游 Skill 交接摘要（Downstream Skill Handoff）",
        "",
        f"- **核查场景**：{handoff['scenario']}（核查日期：{handoff['query_date']}）",
        f"- **已确认安全设备型号 / 产品族**：{products}",
        f"- **已确认单板 / Bypass 卡 / 光模块 / License BOM**：{boms}",
        f"- **已确认软件版本**：{versions}",
        f"- **已确认特征库基线**：{sigs}",
        f"- **脱敏状态**：{'已启用 --sanitize 脱敏' if handoff['sanitized'] else '未脱敏（对外交付前建议 --sanitize）'}",
        f"- **待人工核对条目数**：{pending_count} 条",
        f"- **建议衔接的下游 Skill**：`{skills}`",
    ]
    return "\n".join(lines) + "\n"


def render_report_markdown(
    meta: dict[str, Any],
    findings: list[dict[str, Any]],
    errors: list[str],
    warnings: list[str],
    handoff: dict[str, Any],
) -> str:
    scenario = str(meta.get("scenario") or "华为网络安全官方核查与威胁情报分析")
    query_date = handoff["query_date"]
    auth_modes = sorted({str(f.get("auth_status") or "public") for f in findings})
    auth_summary = ", ".join(auth_modes) if auth_modes else "public"
    sources = sorted({f"{f.get('source_tool', '')} ({f.get('source_url', '')})" for f in findings if f.get("source_tool")})
    source_summary = "; ".join(sources) if sources else "—"
    targets = ", ".join(dict.fromkeys(str(f.get("subject") or "") for f in findings if f.get("subject"))) or "—"

    s_stats = handoff["sanitization_stats"]
    sanitize_label = (
        f"已启用 `--sanitize`（掩码 IP {s_stats['ips_masked']} 处、凭据/SN {s_stats['secrets_redacted']} 处、邮箱/手机号 {s_stats['pii_redacted']} 处）"
        if handoff["sanitized"]
        else "未启用脱敏（如含客户私网 IP 或内部资产信息，交付前请附加 `--sanitize` 重新生成）"
    )

    lines: list[str] = [
        "# 华为网络安全官方核查与威胁情报分析报告",
        "",
        "> **真实性声明**：本报告所列威胁情报定性、特征库版本、IPS/SA/URL/WAF 百科、安全预警及 Info-Finder 安全产品规格/硬件/License/CLI 结论均源自华为官方在线平台实查数据；凡受账号权限限制、来源异常或尚未收录的条目均已自动标注 **`[待人工核对]`**。",
        "",
        "## 1. 核查任务元数据",
        "",
        "| 字段 | 内容 |",
        "| --- | --- |",
        f"| **核查场景 / 任务摘要** | {md_escape(scenario)} |",
        f"| **官方来源平台与 URL** | {md_escape(source_summary)} |",
        f"| **核查日期** | {md_escape(query_date)} |",
        f"| **核查对象** | {md_escape(targets)} |",
        f"| **访问权限状态** | `{md_escape(auth_summary)}` |",
        f"| **脱敏处理状态** | {sanitize_label} |",
        f"| **溯源校验结果** | 总计 {handoff['provenance_summary']['total_findings']} 条；已核实 {handoff['provenance_summary']['verified_count']} 条；待人工核对 {handoff['provenance_summary']['pending_manual_count']} 条；溯源错误 {len(errors)} 项；提醒 {len(warnings)} 项 |",
        "",
        "---",
        "",
        "## 2. 核心核查结论（Official Ground Truth）",
        "",
        "| 类别 | 核查对象 | 官方核查结论 / 原值 | 风险 / 默认动作 / 关键约束 | 来源工具与核查日期 |",
        "| --- | --- | --- | --- | --- |",
    ]

    for f in findings:
        constraint_parts: list[str] = []
        if f.get("severity"):
            constraint_parts.append(f"等级: {f['severity']}")
        if f.get("default_action"):
            constraint_parts.append(f"默认动作: {f['default_action']}")
        if f.get("cve"):
            constraint_parts.append(f"CVE: {f['cve']}")
        if f.get("signature_id"):
            constraint_parts.append(f"签名ID: {f['signature_id']}")
        if f.get("bom"):
            constraint_parts.append(f"BOM: {f['bom']}")
        if f.get("constraints"):
            constraint_parts.append(str(f["constraints"]))
        if f.get("notes"):
            constraint_parts.append(str(f["notes"]))
        constraint_str = "；".join(constraint_parts) if constraint_parts else "—"
        source_cell = f"{f.get('source_tool', '—')} ({f.get('query_date', '—')})"

        lines.append(
            f"| {md_escape(f.get('category'))} | {md_escape(f.get('subject'))} | "
            f"{md_escape(f.get('verdict_or_value'))} | {md_escape(constraint_str)} | {md_escape(source_cell)} |"
        )

    if handoff["signature_baseline"]:
        lines.extend(["", "### 2.1 官方实时特征库版本基线", ""])
        for sig in handoff["signature_baseline"]:
            lines.append(f"- **{sig['signature_type']}**：`{sig['version']}`（核查日期：{sig['query_date']}）")

    lines.extend(["", "---", "", "## 3. 工程注意事项、溯源校验与待人工核对项", ""])
    lines.append("1. **安全性能衰减校验**：防火墙/IPS 选型请以开启 IPS/AV/SSL 解密后的 NGFW/威胁防护实测吞吐为准，勿仅按大包裸吞吐选型。")
    lines.append("2. **默认动作与业务影响**：上线高危 IPS/WAF 阻断签名或严格 URL 分类策略前，建议先灰度观察告警日志，确认无核心业务误拦。")
    lines.append("3. **License 与引擎依赖**：IPS/AV/URL/IP 信誉库升级依赖有效订阅 License 与匹配的软件引擎版本。")

    if errors or warnings:
        lines.append("4. **溯源字段校验告警**：")
        for msg in errors:
            lines.append(f"   - `[PROVENANCE ERROR]` {msg}")
        for msg in warnings:
            lines.append(f"   - `[PROVENANCE WARN]` {msg}")

    pending = handoff["pending_manual_verification"]
    lines.append(f"{'5' if (errors or warnings) else '4'}. **待人工核对项（`[待人工核对]`）**：")
    if pending:
        for p in pending:
            url_part = f" — 复核入口：{p['source_url']}" if p["source_url"] else ""
            lines.append(f"   - **{p['subject']}**（`{p['category']}` / {p['source_tool'] or '未知工具'}）{url_part}")
    else:
        lines.append("   - 无（全部条目均已通过官方免登/登录核查与溯源字段校验）。")

    lines.extend(["", "---", "", render_handoff_markdown(handoff).rstrip()])
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate, sanitize, and format Huawei Security official lookup dossiers into Markdown & handoff artifacts."
    )
    parser.add_argument("-i", "--input", required=True, help="Input JSON or CSV file containing collected findings.")
    parser.add_argument("--format", choices=("auto", "json", "csv"), default="auto", help="Input format (default: auto).")
    parser.add_argument("-o", "--out-md", help="Output path for customer-ready Markdown verification report (default: stdout).")
    parser.add_argument("--out-handoff-json", help="Optional output path for structured downstream handoff JSON.")
    parser.add_argument("--out-handoff-md", help="Optional output path for concise downstream handoff Markdown.")
    parser.add_argument(
        "--sanitize",
        action="store_true",
        help="Compatibility option. Output redaction is enabled by default.",
    )
    parser.add_argument(
        "--keep-public-iocs",
        action="store_true",
        help="Keep public external IOC IPv4 addresses unmasked inside threat-intel findings.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit non-zero if any finding is missing required provenance fields or has invalid URL/date.",
    )
    args = parser.parse_args(argv)

    in_path = pathlib.Path(args.input).expanduser().resolve()
    if not in_path.is_file():
        print(f"ERROR: Input file not found: {in_path}", file=sys.stderr)
        return 2

    try:
        meta, raw_findings = load_input(in_path, args.format)
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: Failed to load input '{in_path}': {exc}", file=sys.stderr)
        return 2

    clean_meta, findings, errors, warnings, stats = validate_and_normalize(
        meta,
        raw_findings,
        sanitize=True,
        keep_public_iocs=args.keep_public_iocs,
    )
    handoff = build_handoff_payload(clean_meta, findings, errors, warnings, stats, sanitized=True)
    report_md = render_report_markdown(clean_meta, findings, errors, warnings, handoff)

    if args.out_md:
        out_md = pathlib.Path(args.out_md).expanduser().resolve()
        out_md.parent.mkdir(parents=True, exist_ok=True)
        with out_md.open("x", encoding="utf-8") as report_file:
            report_file.write(report_md)
        print(f"[OK] Wrote Markdown report: {out_md}", file=sys.stderr)
    else:
        sys.stdout.write(report_md)

    if args.out_handoff_json:
        out_json = pathlib.Path(args.out_handoff_json).expanduser().resolve()
        out_json.parent.mkdir(parents=True, exist_ok=True)
        with out_json.open("x", encoding="utf-8") as report_file:
            report_file.write(json.dumps(handoff, ensure_ascii=False, indent=2) + "\n")
        print(f"[OK] Wrote handoff JSON: {out_json}", file=sys.stderr)

    if args.out_handoff_md:
        out_hmd = pathlib.Path(args.out_handoff_md).expanduser().resolve()
        out_hmd.parent.mkdir(parents=True, exist_ok=True)
        with out_hmd.open("x", encoding="utf-8") as report_file:
            report_file.write(render_handoff_markdown(handoff))
        print(f"[OK] Wrote handoff Markdown: {out_hmd}", file=sys.stderr)

    if args.strict and errors:
        print(f"[FAIL] Strict provenance validation failed with {len(errors)} error(s):", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        exit_code = main()
    except FileExistsError:
        print("The requested output already exists. Choose a new file.", file=sys.stderr)
        exit_code = 1
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        print(f"Unable to process local input or output ({type(exc).__name__}). Check the input format and paths.", file=sys.stderr)
        exit_code = 1
    raise SystemExit(exit_code)
