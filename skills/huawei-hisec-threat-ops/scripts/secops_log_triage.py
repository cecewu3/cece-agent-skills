#!/usr/bin/env python3
"""Summarize existing Huawei security logs and list candidates for human review."""

from __future__ import annotations

import argparse
import collections
import csv
import datetime
import gzip
import io
import ipaddress
import json
import pathlib
import re
import sys
from typing import Any, Dict, Iterable, Iterator, List, Optional, Set, Tuple

# ---------------------------------------------------------------------------
# Field normalization aliases (English + Chinese Huawei exports)
# ---------------------------------------------------------------------------
FIELD_ALIASES: Dict[str, Tuple[str, ...]] = {
    "timestamp": (
        "timestamp", "time", "datetime", "date", "event_time", "occur_time",
        "log_time", "receivedtime", "时间", "发生时间", "日志时间", "产生时间",
    ),
    "src_ip": (
        "src_ip", "srcip", "source_ip", "sourceip", "source ip", "src",
        "attacker_ip", "attacker", "sip", "client_ip",
        "源ip", "源地址", "源ip地址", "攻击源ip", "攻击源", "发起ip",
    ),
    "dst_ip": (
        "dst_ip", "dstip", "dest_ip", "destination_ip", "destinationip",
        "destination ip", "dst", "victim_ip", "target_ip", "dip", "server_ip",
        "目的ip", "目的地址", "目的ip地址", "受害ip", "目标ip", "被攻击ip",
    ),
    "src_port": ("src_port", "srcport", "source_port", "source port", "sport", "源端口"),
    "dst_port": ("dst_port", "dstport", "dest_port", "destination_port", "destination port", "dport", "目的端口"),
    "protocol": ("protocol", "proto", "协议", "传输协议"),
    "severity": (
        "severity", "level", "threat_level", "risk_level", "priority", "sev",
        "严重级别", "威胁级别", "危险级别", "告警级别", "风险等级", "级别",
    ),
    "sig_id": (
        "sig_id", "sigid", "signature_id", "signatureid", "signature id",
        "rule_id", "ruleid", "vuln_id", "event_id", "attack_id",
        "签名id", "规则id", "特征id", "漏洞id", "事件id",
    ),
    "attack_type": (
        "attack_type", "attack_name", "attackname", "threat_name", "threatname",
        "signature_name", "signature", "event_name", "event_type", "threat_type",
        "virus_name", "malware_name", "alert_name", "category", "msg",
        "攻击名称", "威胁名称", "事件名称", "签名名称", "攻击类型", "威胁类型", "病毒名称", "告警名称",
    ),
    "action": (
        "action", "dispose_action", "result", "operation", "verdict",
        "动作", "处置动作", "执行动作", "拦截动作", "处理结果", "检测结果",
    ),
    "direction": ("direction", "flow_direction", "dir", "方向", "流量方向", "攻击方向"),
    "src_zone": ("src_zone", "srczone", "source_zone", "source zone", "源安全区域", "源区域"),
    "dst_zone": ("dst_zone", "dstzone", "dest_zone", "destination_zone", "destination zone", "目的安全区域", "目的区域"),
    "domain": (
        "domain", "host", "hostname", "dns_query", "url", "uri", "c2_domain",
        "域名", "恶意域名", "访问域名", "请求url", "url地址",
    ),
    "sha256": ("sha256", "file_sha256", "sha-256", "文件sha256"),
    "md5": ("md5", "file_md5", "file_hash", "hash", "文件md5", "文件哈希", "样本哈希"),
    "file_name": ("file_name", "filename", "sample_name", "attachment", "文件名", "样本名称", "附件名"),
    "device": ("device", "device_name", "dev_name", "sysname", "sensor", "log_source", "设备名称", "上报设备", "设备"),
}

SEVERITY_RANK = {"Critical": 4, "High": 3, "Medium": 2, "Low": 1, "Info": 0}

SCANNER_KEYWORDS = (
    "scan", "sweep", "probe", "recon", "crawler", "spider", "ping",
    "portscan", "port-scan", "port_scan", "nmap", "masscan", "zgrab",
    "扫描", "探测", "爬虫", "端口扫描", "地址扫描",
)

HIGH_CONF_OUTBOUND_KEYWORDS = (
    "c2", "c&c", "cnc", "command and control", "botnet", "trojan", "ransom",
    "ransomware", "apt", "cobalt", "beacon", "backdoor", "malware", "sandbox",
    "firehunter", "miner", "mining", "cryptominer", "exfil", "dns tunnel",
    "webshell", "shellcode", "exploit", "rce", "木马", "僵尸", "勒索", "外联",
    "沙箱", "远控", "挖矿", "后门", "恶意软件", "漏洞利用", "命令控制",
)

LATERAL_KEYWORDS = (
    "smb", "eternalblue", "ms17-010", "psexec", "wmi", "rdp", "kerberos",
    "pass-the-hash", "lateral", "brute", "ssh brute", "横向", "爆破", "内网穿透",
)

BLOCKED_ACTIONS = (
    "block", "deny", "drop", "reset", "discard", "blacklist", "quarantine",
    "intercept", "prevent", "阻断", "拦截", "丢弃", "封堵", "黑名单", "隔离",
)

UNBLOCKED_ACTIONS = (
    "permit", "allow", "alert", "detect", "monitor", "log", "pass", "warn",
    "允许", "放行", "告警", "检测", "监控", "记录", "通过",
)

# Regex patterns for syslog / unstructured extraction
IPV4_RE = re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b")
SHA256_RE = re.compile(r"\b[a-fA-F0-9]{64}\b")
MD5_RE = re.compile(r"\b[a-fA-F0-9]{32}\b")
KV_RE = re.compile(
    r'([A-Za-z0-9_.\-\u4e00-\u9fff]+)\s*[:=]\s*("(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'|[^,;\s\)]+)'
)
DOMAIN_RE = re.compile(
    r"\b(?:[a-zA-Z0-9](?:[a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.)+(?:[a-zA-Z]{2,24})\b"
)
URL_HOST_RE = re.compile(r"https?://([^/:\s]+)", re.IGNORECASE)
SYSLOG_TS_RE = re.compile(
    r"^([A-Z][a-z]{2}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2}|\d{4}[-/]\d{2}[-/]\d{2}[T\s]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)"
)
HUAWEI_MNEMONIC_RE = re.compile(r"%%(?:\d+)?([A-Z0-9_-]+)/(\d)/([A-Z0-9_-]+)")
SIG_ID_RE = re.compile(r"(?:Sig(?:nature)?ID|RuleID|SignID|AttackID|EventID|签名ID|规则ID)\s*[:=#]?\s*([A-Za-z0-9_.-]+)", re.IGNORECASE)

COMMON_TLDS = {
    "com", "net", "org", "cn", "io", "co", "gov", "edu", "mil", "int",
    "info", "biz", "xyz", "top", "site", "online", "club", "vip", "cc",
    "tv", "me", "us", "uk", "de", "jp", "kr", "ru", "fr", "nl", "au",
    "ca", "in", "sg", "hk", "tw", "eu", "ch", "se", "no", "br", "pl",
    "it", "es", "tr", "ir", "kp", "su", "pw", "tk", "ml", "ga", "cf",
    "gq", "cloud", "app", "dev", "ai", "pro", "tech", "store", "shop",
    "work", "link", "live", "icu", "buzz", "click", "fun", "host",
    "example", "test",
}


# ---------------------------------------------------------------------------
# IP classification & deterministic sanitizer
# ---------------------------------------------------------------------------
def parse_ip(raw: str) -> Optional[ipaddress.IPv4Address]:
    if not raw:
        return None
    s = raw.strip().strip("\"'[]")
    if "/" in s:
        s = s.split("/", 1)[0]
    if ":" in s and s.count(":") == 1:
        s = s.split(":", 1)[0]
    try:
        ip = ipaddress.ip_address(s)
        if isinstance(ip, ipaddress.IPv4Address):
            return ip
    except ValueError:
        return None
    return None


RFC1918_AND_CGNAT_NETS = (
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("100.64.0.0/10"),
)

SPECIAL_NON_ROUTABLE_NETS = (
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("224.0.0.0/4"),
    ipaddress.ip_network("240.0.0.0/4"),
)


def classify_ip(ip_str: str) -> str:
    """Deterministically classify IPv4 into private (RFC1918/CGNAT), special, or public.

    Uses explicit CIDR checks rather than ip.is_private so behavior is identical
    across Python 3.8–3.13+ (including RFC 5737 doc/test external IPs).
    """
    ip = parse_ip(ip_str)
    if ip is None:
        return "invalid"
    if any(ip in net for net in SPECIAL_NON_ROUTABLE_NETS):
        return "special"
    if any(ip in net for net in RFC1918_AND_CGNAT_NETS):
        return "private"
    return "public"


class Sanitizer:
    """Consistently masks private/internal IPv4 addresses when --sanitize is enabled."""

    def __init__(self, enabled: bool) -> None:
        self.enabled = enabled
        self._map: Dict[str, str] = {}
        self._counter = 0

    def mask_ip(self, ip_str: str) -> str:
        if not self.enabled or not ip_str:
            return ip_str
        kind = classify_ip(ip_str)
        if kind != "private":
            return ip_str
        if ip_str not in self._map:
            self._counter += 1
            octets = ip_str.split(".")
            prefix = f"{octets[0]}.x.x.{octets[3]}" if len(octets) == 4 else "x.x.x.x"
            self._map[ip_str] = f"INT-{self._counter:03d}({prefix})"
        return self._map[ip_str]

    def mask_text(self, text: str) -> str:
        if not self.enabled or not text:
            return text
        return IPV4_RE.sub(lambda m: self.mask_ip(m.group(0)), text)

    def mapping_table(self) -> List[Tuple[str, str]]:
        return list(self._map.items())


# ---------------------------------------------------------------------------
# Normalization helpers
# ---------------------------------------------------------------------------
def normalize_severity(raw: Any, mnemonic_sev: Optional[str] = None) -> str:
    s = str(raw or "").strip().lower()
    if any(k in s for k in ("critical", "crit", "emerg", "alert", "严重", "紧急", "致命")):
        return "Critical"
    if any(k in s for k in ("high", "error", "err", "高", "高危")):
        return "High"
    if any(k in s for k in ("medium", "med", "mid", "warn", "warning", "中", "中危")):
        return "Medium"
    if any(k in s for k in ("low", "notice", "低", "低危")):
        return "Low"
    if any(k in s for k in ("info", "informational", "debug", "提示", "信息")):
        return "Info"
    # Numeric mapping (Huawei syslog 0-7 or HiSec 1-5)
    if s.isdigit():
        n = int(s)
        if n in (0, 1):
            return "Critical"
        if n in (2, 3):
            return "High"
        if n == 4:
            return "Medium"
        if n == 5:
            return "Low"
        return "Info"
    if mnemonic_sev and mnemonic_sev.isdigit():
        n = int(mnemonic_sev)
        if n <= 1:
            return "Critical"
        if n <= 3:
            return "High"
        if n == 4:
            return "Medium"
        if n == 5:
            return "Low"
        return "Info"
    return "Medium"


def normalize_action(raw: Any) -> Tuple[str, str]:
    """Return (display_action, state) where state in {'blocked', 'unblocked', 'unknown'}."""
    s = str(raw or "").strip()
    sl = s.lower()
    if not sl:
        return "unknown", "unknown"
    if any(k in sl for k in BLOCKED_ACTIONS):
        return s, "blocked"
    if any(k in sl for k in UNBLOCKED_ACTIONS):
        return s, "unblocked"
    return s, "unknown"


IGNORED_DOMAIN_SUFFIXES = (
    ".local", ".lan", ".internal", ".corp", ".home", ".arpa", ".localhost",
    ".exe", ".dll", ".zip", ".rar", ".pdf", ".doc", ".docx", ".xls", ".xlsx",
    ".txt", ".log", ".csv", ".json", ".py", ".sh", ".bat", ".ps1", ".elf",
    ".apk", ".jar", ".gz", ".tar", ".7z", ".cfg", ".xml", ".html", ".php", ".jsp",
)


def extract_domain(raw: str, require_known_tld: bool = False) -> str:
    if not raw:
        return ""
    s = raw.strip().strip("\"'")
    m = URL_HOST_RE.search(s)
    cand = m.group(1) if m else s
    cand = cand.split("/", 1)[0].split(":", 1)[0].lower().strip(".")
    if not cand or parse_ip(cand) is not None:
        return ""
    if not DOMAIN_RE.fullmatch(cand):
        return ""
    if any(cand.endswith(suf) for suf in IGNORED_DOMAIN_SUFFIXES):
        return ""
    if require_known_tld:
        tld = cand.rsplit(".", 1)[-1]
        if tld not in COMMON_TLDS:
            return ""
    return cand


def build_alias_lookup() -> Dict[str, str]:
    lookup: Dict[str, str] = {}
    for canonical, aliases in FIELD_ALIASES.items():
        for a in aliases:
            lookup[a.lower().strip()] = canonical
    return lookup


ALIAS_LOOKUP = build_alias_lookup()


def map_record(raw_dict: Dict[str, Any], source_file: str) -> Optional[Dict[str, Any]]:
    rec: Dict[str, Any] = {
        "timestamp": "",
        "src_ip": "",
        "dst_ip": "",
        "src_port": "",
        "dst_port": "",
        "protocol": "",
        "severity": "",
        "sig_id": "",
        "attack_type": "",
        "action": "",
        "action_state": "unknown",
        "direction": "",
        "src_zone": "",
        "dst_zone": "",
        "domain": "",
        "sha256": "",
        "md5": "",
        "file_name": "",
        "device": "",
        "source_file": source_file,
        "raw_blob": "",
    }
    blob_parts: List[str] = []
    for k, v in raw_dict.items():
        if v is None:
            continue
        val = str(v).strip()
        if not val or val in ("-", "N/A", "null", "None"):
            continue
        blob_parts.append(f"{k}={val}")
        canon = ALIAS_LOOKUP.get(str(k).strip().lower())
        if canon and not rec[canon]:
            rec[canon] = val
        elif canon == "md5":
            # Disambiguate generic file_hash column by length
            if SHA256_RE.fullmatch(val) and not rec["sha256"]:
                rec["sha256"] = val.lower()
            elif MD5_RE.fullmatch(val) and not rec["md5"]:
                rec["md5"] = val.lower()

    # Check if md5 field actually contains a SHA256
    if rec["md5"] and SHA256_RE.fullmatch(rec["md5"]):
        if not rec["sha256"]:
            rec["sha256"] = rec["md5"].lower()
        rec["md5"] = ""

    raw_blob = " ".join(blob_parts)
    rec["raw_blob"] = raw_blob

    # Normalize IPs
    s_ip = parse_ip(rec["src_ip"])
    d_ip = parse_ip(rec["dst_ip"])
    rec["src_ip"] = str(s_ip) if s_ip else ""
    rec["dst_ip"] = str(d_ip) if d_ip else ""

    # Fallback hash/domain extraction from entire record blob
    if not rec["sha256"]:
        m = SHA256_RE.search(raw_blob)
        if m:
            rec["sha256"] = m.group(0).lower()
    if not rec["md5"]:
        # Avoid matching prefix/suffix of a sha256
        scrubbed = SHA256_RE.sub("", raw_blob)
        m = MD5_RE.search(scrubbed)
        if m:
            rec["md5"] = m.group(0).lower()
    if rec["domain"]:
        rec["domain"] = extract_domain(rec["domain"])
    else:
        url_m = URL_HOST_RE.search(raw_blob)
        if url_m:
            rec["domain"] = extract_domain(url_m.group(0))

    rec["severity"] = normalize_severity(rec["severity"])
    act_disp, act_state = normalize_action(rec["action"])
    rec["action"] = act_disp
    rec["action_state"] = act_state

    if not any((rec["src_ip"], rec["dst_ip"], rec["sha256"], rec["md5"], rec["domain"], rec["attack_type"], rec["sig_id"])):
        return None
    return rec


def parse_syslog_line(line: str, source_file: str) -> Optional[Dict[str, Any]]:
    text = line.strip()
    if not text or text.startswith("#"):
        return None

    kv_data: Dict[str, Any] = {}
    ts_m = SYSLOG_TS_RE.search(text)
    if ts_m:
        kv_data["timestamp"] = ts_m.group(1)

    mnem_sev: Optional[str] = None
    mnem_m = HUAWEI_MNEMONIC_RE.search(text)
    if mnem_m:
        mod, sev, mnem = mnem_m.groups()
        mnem_sev = sev
        kv_data.setdefault("attack_type", f"{mod}/{mnem}")

    for k, v in KV_RE.findall(text):
        v_clean = v.strip().strip("\"'")
        canon = ALIAS_LOOKUP.get(k.strip().lower())
        if canon:
            if canon == "attack_type" and kv_data.get("attack_type", "").count("/") == 1:
                # Prefer explicit AttackName / ThreatName over generic mnemonic
                kv_data[canon] = v_clean
            elif canon not in kv_data:
                kv_data[canon] = v_clean
        else:
            # Keep exact hash/domain keys even if non-standard
            kl = k.lower()
            if "sha256" in kl and "sha256" not in kv_data:
                kv_data["sha256"] = v_clean
            elif "md5" in kl and "md5" not in kv_data:
                kv_data["md5"] = v_clean
            elif ("domain" in kl or "url" in kl or "host" in kl) and "domain" not in kv_data:
                kv_data["domain"] = v_clean

    # Signature ID regex fallback
    if "sig_id" not in kv_data:
        sm = SIG_ID_RE.search(text)
        if sm:
            kv_data["sig_id"] = sm.group(1)

    # Positional IP fallback if KV didn't catch src/dst
    ips = IPV4_RE.findall(text)
    if "src_ip" not in kv_data and len(ips) >= 1:
        kv_data["src_ip"] = ips[0]
    if "dst_ip" not in kv_data and len(ips) >= 2:
        kv_data["dst_ip"] = ips[1]

    # Hash fallback
    if "sha256" not in kv_data:
        hm = SHA256_RE.search(text)
        if hm:
            kv_data["sha256"] = hm.group(0).lower()
    if "md5" not in kv_data:
        hm = MD5_RE.search(SHA256_RE.sub("", text))
        if hm:
            kv_data["md5"] = hm.group(0).lower()

    # Domain fallback (look for explicit URL or known-TLD domain outside malware/file names)
    if "domain" not in kv_data:
        um = URL_HOST_RE.search(text)
        if um:
            kv_data["domain"] = extract_domain(um.group(0))
        else:
            scrubbed_dom = text
            for skip_key in ("attack_type", "file_name", "device"):
                if kv_data.get(skip_key):
                    scrubbed_dom = scrubbed_dom.replace(str(kv_data[skip_key]), "")
            for dm in DOMAIN_RE.findall(scrubbed_dom):
                d = extract_domain(dm, require_known_tld=True)
                if d and not d.endswith("huawei.local"):
                    kv_data["domain"] = d
                    break

    # Action fallback from text tokens
    if "action" not in kv_data:
        tl = text.lower()
        for kw in ("blacklist", "quarantine", "block", "drop", "deny", "reset", "阻断", "拦截", "封堵"):
            if re.search(rf"\b{re.escape(kw)}\b", tl) or kw in text:
                kv_data["action"] = kw
                break
        else:
            for kw in ("alert", "permit", "allow", "detect", "告警", "放行", "允许"):
                if re.search(rf"\b{re.escape(kw)}\b", tl) or kw in text:
                    kv_data["action"] = kw
                    break

    if "severity" not in kv_data:
        tl = text.lower()
        for kw in ("critical", "high", "medium", "low", "严重", "高危", "中危", "低危"):
            if kw in tl or kw in text:
                kv_data["severity"] = kw
                break
        if "severity" not in kv_data and mnem_sev is not None:
            kv_data["severity"] = normalize_severity("", mnemonic_sev=mnem_sev)

    rec = map_record(kv_data, source_file)
    if rec is not None:
        rec["raw_blob"] = text[:400]
    return rec


# ---------------------------------------------------------------------------
# File readers
# ---------------------------------------------------------------------------
def open_text_stream(path: pathlib.Path) -> io.TextIOBase:
    limit = 2 * 1024 * 1024
    stream = gzip.open(path, "rb") if path.suffix.lower() == ".gz" else path.open("rb")
    with stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("A log exceeds the 2 MiB decoded input limit.")
    for enc in ("utf-8-sig", "utf-8", "gb18030", "latin-1"):
        try:
            return io.StringIO(raw.decode(enc))
        except UnicodeDecodeError:
            continue
    return io.StringIO(raw.decode("utf-8", errors="replace"))


def iter_input_files(paths: List[str]) -> List[pathlib.Path]:
    if len(paths) > 32:
        raise ValueError("Select at most 32 reviewed log files.")
    supported = {".csv", ".json", ".jsonl", ".ndjson", ".log", ".txt", ".gz"}
    found: List[pathlib.Path] = []
    for name in paths:
        path = pathlib.Path(name).expanduser()
        if path.is_symlink() or not path.is_file() or path.suffix.lower() not in supported:
            raise ValueError("Provide explicitly selected regular log files.")
        resolved = path.resolve()
        if resolved in found:
            raise ValueError("Duplicate log file.")
        found.append(resolved)
    return found


def parse_file(path: pathlib.Path) -> Tuple[str, List[Dict[str, Any]]]:
    stream = open_text_stream(path)
    content = stream.read()
    if not content.strip():
        return "empty", []

    name_lower = path.name.lower()
    effective_name = name_lower[:-3] if name_lower.endswith(".gz") else name_lower
    records: List[Dict[str, Any]] = []

    # 1. JSON / JSONL
    stripped = content.lstrip()
    if effective_name.endswith((".json", ".jsonl", ".ndjson")) or stripped.startswith(("{", "[")):
        try:
            parsed = json.loads(content)
            items: List[Any] = []
            if isinstance(parsed, list):
                items = parsed
            elif isinstance(parsed, dict):
                for key in ("data", "records", "events", "alerts", "logs", "items", "list"):
                    if isinstance(parsed.get(key), list):
                        items = parsed[key]
                        break
                if not items:
                    items = [parsed]
            for obj in items:
                if isinstance(obj, dict):
                    rec = map_record(obj, path.name)
                    if rec:
                        records.append(rec)
            return "json", records
        except json.JSONDecodeError:
            # Try JSONL line by line
            jsonl_ok = False
            for line in content.splitlines():
                ls = line.strip()
                if not ls:
                    continue
                if ls.startswith("{"):
                    try:
                        obj = json.loads(ls)
                        if isinstance(obj, dict):
                            jsonl_ok = True
                            rec = map_record(obj, path.name)
                            if rec:
                                records.append(rec)
                            continue
                    except json.JSONDecodeError:
                        pass
                rec = parse_syslog_line(line, path.name)
                if rec:
                    records.append(rec)
            return ("jsonl" if jsonl_ok else "syslog"), records

    # 2. CSV
    first_line = content.splitlines()[0] if content.splitlines() else ""
    looks_csv = effective_name.endswith(".csv") or (
        first_line.count(",") >= 3
        and not first_line.startswith(("<", "%%"))
        and any(tok.strip().strip("\"'").lower() in ALIAS_LOOKUP for tok in first_line.split(","))
    )
    if looks_csv:
        reader = csv.DictReader(io.StringIO(content))
        for row in reader:
            if not row:
                continue
            rec = map_record(row, path.name)
            if rec:
                records.append(rec)
        return "csv", records

    # 3. Plain Syslog / Huawei text
    for line in content.splitlines():
        rec = parse_syslog_line(line, path.name)
        if rec:
            records.append(rec)
    return "syslog", records


# ---------------------------------------------------------------------------
# Core triage & heuristics engine
# ---------------------------------------------------------------------------
def analyze_events(
    events: List[Dict[str, Any]],
    allowlist_ips: Set[str],
    top_n: int,
) -> Dict[str, Any]:
    sev_counts: collections.Counter[str] = collections.Counter()
    action_counts: collections.Counter[str] = collections.Counter()
    sig_stats: Dict[str, Dict[str, Any]] = {}
    attack_counts: collections.Counter[str] = collections.Counter()

    ext_profiles: Dict[str, Dict[str, Any]] = {}
    int_profiles: Dict[str, Dict[str, Any]] = {}
    domain_profiles: Dict[str, Dict[str, Any]] = {}
    hash_profiles: Dict[str, Dict[str, Any]] = {}

    timestamps: List[str] = []

    def ensure_ext(ip: str) -> Dict[str, Any]:
        if ip not in ext_profiles:
            ext_profiles[ip] = {
                "ip": ip,
                "total_events": 0,
                "inbound_events": 0,
                "outbound_contact_events": 0,
                "unblocked_events": 0,
                "blocked_events": 0,
                "max_severity": "Info",
                "severities": collections.Counter(),
                "attack_types": collections.Counter(),
                "sig_ids": set(),
                "dst_ports": set(),
                "internal_peers": set(),
                "hashes": set(),
                "domains": set(),
                "has_c2_or_malware_signal": False,
                "has_only_scanner_signals": True,
                "allowlisted": ip in allowlist_ips,
            }
        return ext_profiles[ip]

    def ensure_int(ip: str) -> Dict[str, Any]:
        if ip not in int_profiles:
            int_profiles[ip] = {
                "ip": ip,
                "total_events": 0,
                "outbound_to_public": 0,
                "lateral_events": 0,
                "inbound_victim_events": 0,
                "unblocked_events": 0,
                "max_severity": "Info",
                "severities": collections.Counter(),
                "attack_types": collections.Counter(),
                "external_peers": set(),
                "internal_targets": set(),
                "domains": set(),
                "hashes": set(),
                "reasons": set(),
                "allowlisted": ip in allowlist_ips,
            }
        return int_profiles[ip]

    for ev in events:
        sev = ev["severity"]
        sev_counts[sev] += 1
        action_counts[ev["action_state"]] += 1
        if ev["timestamp"]:
            timestamps.append(ev["timestamp"])

        atk = ev["attack_type"] or "Unknown Threat"
        sig_id = ev["sig_id"] or "-"
        attack_counts[atk] += 1

        sig_key = f"{sig_id}::{atk}"
        if sig_key not in sig_stats:
            sig_stats[sig_key] = {
                "sig_id": sig_id,
                "attack_type": atk,
                "count": 0,
                "max_severity": sev,
                "unblocked": 0,
                "blocked": 0,
            }
        st = sig_stats[sig_key]
        st["count"] += 1
        if SEVERITY_RANK[sev] > SEVERITY_RANK[st["max_severity"]]:
            st["max_severity"] = sev
        if ev["action_state"] == "blocked":
            st["blocked"] += 1
        elif ev["action_state"] == "unblocked":
            st["unblocked"] += 1

        text_sig = f"{atk} {ev['raw_blob']}".lower()
        is_scanner = any(k in text_sig for k in SCANNER_KEYWORDS)
        is_c2_malware = any(k in text_sig for k in HIGH_CONF_OUTBOUND_KEYWORDS) or bool(ev["sha256"] or ev["md5"])
        is_lateral = any(k in text_sig for k in LATERAL_KEYWORDS)

        src_ip, dst_ip = ev["src_ip"], ev["dst_ip"]
        src_kind = classify_ip(src_ip)
        dst_kind = classify_ip(dst_ip)
        unblocked = ev["action_state"] == "unblocked"
        blocked = ev["action_state"] == "blocked"

        # Case 1: External -> Internal (Inbound attack / scan)
        if src_kind == "public":
            ep = ensure_ext(src_ip)
            ep["total_events"] += 1
            ep["inbound_events"] += 1
            ep["severities"][sev] += 1
            ep["attack_types"][atk] += 1
            if sig_id != "-":
                ep["sig_ids"].add(sig_id)
            if ev["dst_port"]:
                ep["dst_ports"].add(ev["dst_port"])
            if dst_kind == "private":
                ep["internal_peers"].add(dst_ip)
            if ev["sha256"]:
                ep["hashes"].add(ev["sha256"])
            if ev["md5"]:
                ep["hashes"].add(ev["md5"])
            if ev["domain"]:
                ep["domains"].add(ev["domain"])
            if unblocked:
                ep["unblocked_events"] += 1
            if blocked:
                ep["blocked_events"] += 1
            if SEVERITY_RANK[sev] > SEVERITY_RANK[ep["max_severity"]]:
                ep["max_severity"] = sev
            if is_c2_malware:
                ep["has_c2_or_malware_signal"] = True
            if not is_scanner:
                ep["has_only_scanner_signals"] = False

            if dst_kind == "private":
                ipf = ensure_int(dst_ip)
                ipf["total_events"] += 1
                ipf["inbound_victim_events"] += 1
                ipf["severities"][sev] += 1
                ipf["attack_types"][atk] += 1
                ipf["external_peers"].add(src_ip)
                if unblocked:
                    ipf["unblocked_events"] += 1
                if SEVERITY_RANK[sev] > SEVERITY_RANK[ipf["max_severity"]]:
                    ipf["max_severity"] = sev
                if ev["sha256"]:
                    ipf["hashes"].add(ev["sha256"])
                    ipf["reasons"].add("malware_file_delivery")
                if ev["md5"]:
                    ipf["hashes"].add(ev["md5"])
                    ipf["reasons"].add("malware_file_delivery")
                if unblocked and SEVERITY_RANK[sev] >= SEVERITY_RANK["High"]:
                    ipf["reasons"].add("unblocked_high_inbound_exploit")

        # Case 2: Internal -> External (Outbound C2 / malware download / beaconing)
        if src_kind == "private" and dst_kind == "public":
            ipf = ensure_int(src_ip)
            ipf["total_events"] += 1
            ipf["outbound_to_public"] += 1
            ipf["severities"][sev] += 1
            ipf["attack_types"][atk] += 1
            ipf["external_peers"].add(dst_ip)
            if ev["domain"]:
                ipf["domains"].add(ev["domain"])
            if ev["sha256"]:
                ipf["hashes"].add(ev["sha256"])
            if ev["md5"]:
                ipf["hashes"].add(ev["md5"])
            if unblocked:
                ipf["unblocked_events"] += 1
            if SEVERITY_RANK[sev] > SEVERITY_RANK[ipf["max_severity"]]:
                ipf["max_severity"] = sev
            if is_c2_malware or SEVERITY_RANK[sev] >= SEVERITY_RANK["High"]:
                ipf["reasons"].add("outbound_c2_or_malware")

            ep = ensure_ext(dst_ip)
            ep["total_events"] += 1
            ep["outbound_contact_events"] += 1
            ep["severities"][sev] += 1
            ep["attack_types"][atk] += 1
            if sig_id != "-":
                ep["sig_ids"].add(sig_id)
            if ev["dst_port"]:
                ep["dst_ports"].add(ev["dst_port"])
            ep["internal_peers"].add(src_ip)
            if ev["sha256"]:
                ep["hashes"].add(ev["sha256"])
            if ev["md5"]:
                ep["hashes"].add(ev["md5"])
            if ev["domain"]:
                ep["domains"].add(ev["domain"])
            if unblocked:
                ep["unblocked_events"] += 1
            if blocked:
                ep["blocked_events"] += 1
            if SEVERITY_RANK[sev] > SEVERITY_RANK[ep["max_severity"]]:
                ep["max_severity"] = sev
            ep["has_c2_or_malware_signal"] = True
            ep["has_only_scanner_signals"] = False

        # Case 3: Internal -> Internal (Lateral movement / internal scan)
        if src_kind == "private" and dst_kind == "private" and src_ip != dst_ip:
            ipf = ensure_int(src_ip)
            ipf["total_events"] += 1
            ipf["lateral_events"] += 1
            ipf["severities"][sev] += 1
            ipf["attack_types"][atk] += 1
            ipf["internal_targets"].add(dst_ip)
            if ev["sha256"]:
                ipf["hashes"].add(ev["sha256"])
            if ev["md5"]:
                ipf["hashes"].add(ev["md5"])
            if unblocked:
                ipf["unblocked_events"] += 1
            if SEVERITY_RANK[sev] > SEVERITY_RANK[ipf["max_severity"]]:
                ipf["max_severity"] = sev
            if is_lateral or is_c2_malware or SEVERITY_RANK[sev] >= SEVERITY_RANK["High"]:
                ipf["reasons"].add("internal_lateral_movement")

        # Case 4: Single private host (e.g., FireHunter / Sandbox / EDR host alert without dst_ip)
        if src_kind == "private" and dst_kind not in ("public", "private"):
            ipf = ensure_int(src_ip)
            ipf["total_events"] += 1
            ipf["severities"][sev] += 1
            ipf["attack_types"][atk] += 1
            if ev["domain"]:
                ipf["domains"].add(ev["domain"])
            if ev["sha256"]:
                ipf["hashes"].add(ev["sha256"])
            if ev["md5"]:
                ipf["hashes"].add(ev["md5"])
            if SEVERITY_RANK[sev] > SEVERITY_RANK[ipf["max_severity"]]:
                ipf["max_severity"] = sev
            if is_c2_malware or SEVERITY_RANK[sev] >= SEVERITY_RANK["High"]:
                ipf["reasons"].add("host_malware_or_c2_alert")

        # Domains IOC tracking
        if ev["domain"]:
            d = ev["domain"]
            if d not in domain_profiles:
                domain_profiles[d] = {
                    "domain": d,
                    "count": 0,
                    "max_severity": sev,
                    "internal_hosts": set(),
                    "external_ips": set(),
                    "attack_types": collections.Counter(),
                }
            dp = domain_profiles[d]
            dp["count"] += 1
            if SEVERITY_RANK[sev] > SEVERITY_RANK[dp["max_severity"]]:
                dp["max_severity"] = sev
            if src_kind == "private":
                dp["internal_hosts"].add(src_ip)
            if dst_kind == "private":
                dp["internal_hosts"].add(dst_ip)
            if src_kind == "public":
                dp["external_ips"].add(src_ip)
            if dst_kind == "public":
                dp["external_ips"].add(dst_ip)
            dp["attack_types"][atk] += 1

        # Hash IOC tracking
        for h_type, h_val in (("SHA256", ev["sha256"]), ("MD5", ev["md5"])):
            if not h_val:
                continue
            if h_val not in hash_profiles:
                hash_profiles[h_val] = {
                    "hash": h_val,
                    "type": h_type,
                    "count": 0,
                    "max_severity": sev,
                    "file_names": set(),
                    "hosts": set(),
                    "attack_types": collections.Counter(),
                }
            hp = hash_profiles[h_val]
            hp["count"] += 1
            if SEVERITY_RANK[sev] > SEVERITY_RANK[hp["max_severity"]]:
                hp["max_severity"] = sev
            if ev["file_name"]:
                hp["file_names"].add(ev["file_name"])
            if src_kind == "private":
                hp["hosts"].add(src_ip)
            if dst_kind == "private":
                hp["hosts"].add(dst_ip)
            hp["attack_types"][atk] += 1

    # Classify external IPs: High-Confidence Containment vs Review vs Scanner Noise
    high_conf_external: List[Dict[str, Any]] = []
    scanner_noise_external: List[Dict[str, Any]] = []
    review_external: List[Dict[str, Any]] = []

    for ip, ep in ext_profiles.items():
        sev_r = SEVERITY_RANK[ep["max_severity"]]
        is_noise = (
            ep["outbound_contact_events"] == 0
            and not ep["has_c2_or_malware_signal"]
            and (
                ep["has_only_scanner_signals"]
                or (len(ep["dst_ports"]) >= 4 and sev_r <= SEVERITY_RANK["Medium"] and ep["unblocked_events"] == 0)
                or (sev_r <= SEVERITY_RANK["Low"] and ep["unblocked_events"] == 0)
            )
        )
        is_high_conf = (
            not ep["allowlisted"]
            and (
                ep["outbound_contact_events"] > 0
                or (ep["has_c2_or_malware_signal"] and sev_r >= SEVERITY_RANK["High"])
                or (sev_r >= SEVERITY_RANK["Critical"] and ep["unblocked_events"] > 0)
                or (sev_r >= SEVERITY_RANK["High"] and ep["unblocked_events"] > 0 and not ep["has_only_scanner_signals"])
            )
        )
        if is_high_conf:
            reasons: List[str] = []
            if ep["outbound_contact_events"] > 0:
                reasons.append(f"Outbound C2/contact from {len(ep['internal_peers'])} internal host(s)")
            if ep["hashes"]:
                reasons.append(f"Associated with {len(ep['hashes'])} malware hash(es)")
            if ep["unblocked_events"] > 0:
                reasons.append(f"{ep['unblocked_events']} unblocked {ep['max_severity']} event(s)")
            if not reasons:
                reasons.append(f"{ep['max_severity']} C2/malware threat signal")
            ep["classification"] = "HIGH_CONFIDENCE_CONTAINMENT"
            ep["rationale"] = "; ".join(reasons)
            high_conf_external.append(ep)
        elif is_noise:
            ep["classification"] = "LIKELY_SCANNER_NOISE"
            ep["rationale"] = (
                f"Inbound-only scan/recon ({len(ep['dst_ports'])} dst port(s), "
                f"{ep['blocked_events']} blocked / {ep['unblocked_events']} unblocked, no outbound callback)"
            )
            scanner_noise_external.append(ep)
        else:
            ep["classification"] = "MANUAL_REVIEW"
            ep["rationale"] = (
                "Allowlisted IP — do not auto-block"
                if ep["allowlisted"]
                else f"{ep['max_severity']} inbound activity ({ep['total_events']} events); verify IOC on iSecurity before blocking"
            )
            review_external.append(ep)

    def ext_sort_key(item: Dict[str, Any]) -> Tuple[int, int, int, int]:
        return (
            1 if item["outbound_contact_events"] > 0 else 0,
            SEVERITY_RANK[item["max_severity"]],
            item["unblocked_events"],
            item["total_events"],
        )

    high_conf_external.sort(key=ext_sort_key, reverse=True)
    review_external.sort(key=ext_sort_key, reverse=True)
    scanner_noise_external.sort(key=lambda x: x["total_events"], reverse=True)

    # Identify potentially compromised internal hosts
    compromised_internal: List[Dict[str, Any]] = []
    for ip, ipf in int_profiles.items():
        if (
            ipf["outbound_to_public"] > 0
            or ipf["lateral_events"] > 0
            or bool(ipf["reasons"])
            or len(ipf["internal_targets"]) >= 3
        ):
            score = (
                ipf["outbound_to_public"] * 10
                + ipf["lateral_events"] * 8
                + len(ipf["hashes"]) * 12
                + SEVERITY_RANK[ipf["max_severity"]] * 5
                + ipf["unblocked_events"] * 2
            )
            ipf["risk_score"] = score
            compromised_internal.append(ipf)

    compromised_internal.sort(key=lambda x: (x["risk_score"], x["total_events"]), reverse=True)

    # Sort Top Signatures
    top_sigs = sorted(
        sig_stats.values(),
        key=lambda x: (SEVERITY_RANK[x["max_severity"]], x["unblocked"], x["count"]),
        reverse=True,
    )

    # Sort Domains & Hashes
    top_domains = sorted(
        domain_profiles.values(),
        key=lambda x: (SEVERITY_RANK[x["max_severity"]], len(x["internal_hosts"]), x["count"]),
        reverse=True,
    )
    top_hashes = sorted(
        hash_profiles.values(),
        key=lambda x: (SEVERITY_RANK[x["max_severity"]], x["count"]),
        reverse=True,
    )

    all_external_sorted = sorted(ext_profiles.values(), key=ext_sort_key, reverse=True)

    return {
        "total_events": len(events),
        "time_range": (min(timestamps), max(timestamps)) if timestamps else ("N/A", "N/A"),
        "severity_counts": dict(sev_counts),
        "action_counts": dict(action_counts),
        "top_external_attackers": all_external_sorted[:top_n],
        "high_conf_external": high_conf_external,
        "review_external": review_external[:top_n],
        "scanner_noise_external": scanner_noise_external[:top_n],
        "compromised_internal": compromised_internal[:top_n],
        "top_signatures": top_sigs[:top_n],
        "top_attacks": attack_counts.most_common(top_n),
        "ioc_domains": top_domains[:top_n],
        "ioc_hashes": top_hashes[:top_n],
    }


# ---------------------------------------------------------------------------
# Markdown & JSON rendering
# ---------------------------------------------------------------------------
def render_markdown(
    analysis: Dict[str, Any],
    file_summary: List[Tuple[str, str, int]],
    sanitizer: Sanitizer,
) -> str:
    now_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    t_start, t_end = analysis["time_range"]
    sev = analysis["severity_counts"]
    act = analysis["action_counts"]

    out: List[str] = [
        "# Huawei SecOps Offline Threat Log Triage Report",
        "",
        f"- **Generated**: {now_utc}",
        f"- **Sanitization Mode**: {'ENABLED (internal private IPs masked)' if sanitizer.enabled else 'DISABLED (raw internal IPs shown — keep in 99_Temp/)'}",
        f"- **Total Parsed Events**: {analysis['total_events']}",
        f"- **Observed Time Window**: `{t_start}` → `{t_end}`",
        f"- **Severity Breakdown**: Critical={sev.get('Critical', 0)} | High={sev.get('High', 0)} | Medium={sev.get('Medium', 0)} | Low={sev.get('Low', 0)} | Info={sev.get('Info', 0)}",
        f"- **Action Breakdown**: Blocked={act.get('blocked', 0)} | Unblocked/Alert-Only={act.get('unblocked', 0)} | Unknown={act.get('unknown', 0)}",
        "",
        "## 1. Ingested Sources",
        "",
        "| File | Detected Format | Parsed Events |",
        "| --- | --- | ---: |",
    ]
    for fname, fmt, cnt in file_summary:
        out.append(f"| `{fname}` | `{fmt}` | {cnt} |")

    # Section 2: High-Confidence Containment vs Scanner Noise
    out.extend([
        "",
        "## 2. External Threat Actors: High-Confidence Containment vs Scanner Noise",
        "",
        "### 2.1 High-Confidence Containment Candidates (Public IPs Only)",
        "",
    ])
    if analysis["high_conf_external"]:
        out.extend([
            "| External IP | Max Severity | Events (In / Out-Contact) | Unblocked | Internal Peers | Top Threat | Rationale |",
            "| --- | --- | --- | ---: | ---: | --- | --- |",
        ])
        for ep in analysis["high_conf_external"]:
            top_atk = ep["attack_types"].most_common(1)[0][0] if ep["attack_types"] else "-"
            out.append(
                f"| `{ep['ip']}` | **{ep['max_severity']}** | {ep['inbound_events']} / {ep['outbound_contact_events']} "
                f"| {ep['unblocked_events']} | {len(ep['internal_peers'])} | {top_atk} | {ep['rationale']} |"
            )
    else:
        out.append("_No external public IPs met high-confidence automatic containment criteria._")

    out.extend([
        "",
        "### 2.2 Likely False-Positive / Internet Scanner Noise (Suppress or Monitor)",
        "",
    ])
    if analysis["scanner_noise_external"]:
        out.extend([
            "| External IP | Max Severity | Events | Dst Ports | Top Threat | Noise Pattern |",
            "| --- | --- | ---: | ---: | --- | --- |",
        ])
        for ep in analysis["scanner_noise_external"]:
            top_atk = ep["attack_types"].most_common(1)[0][0] if ep["attack_types"] else "-"
            out.append(
                f"| `{ep['ip']}` | {ep['max_severity']} | {ep['total_events']} | {len(ep['dst_ports'])} "
                f"| {top_atk} | {ep['rationale']} |"
            )
    else:
        out.append("_No obvious background scanner noise isolated._")

    if analysis["review_external"]:
        out.extend([
            "",
            "### 2.3 External IPs Requiring Manual iSecurity Verification",
            "",
            "| External IP | Max Severity | Events | Unblocked | Notes |",
            "| --- | --- | ---: | ---: | --- |",
        ])
        for ep in analysis["review_external"]:
            out.append(
                f"| `{ep['ip']}` | {ep['max_severity']} | {ep['total_events']} | {ep['unblocked_events']} | {ep['rationale']} |"
            )

    # Section 3: Potentially Compromised Internal Hosts
    out.extend([
        "",
        "## 3. Potentially Compromised Internal Hosts (Quarantine Review — Never Auto-Blacklist on Untrust)",
        "",
    ])
    if analysis["compromised_internal"]:
        out.extend([
            "| Internal Host | Risk Score | Max Severity | Outbound→Public | Lateral Events | Associated External IPs / Domains / Hashes | Indicators |",
            "| --- | ---: | --- | ---: | ---: | --- | --- |",
        ])
        for h in analysis["compromised_internal"]:
            disp_ip = sanitizer.mask_ip(h["ip"])
            peers = ", ".join(sorted(h["external_peers"])[:3])
            doms = ", ".join(sorted(h["domains"])[:2])
            hsh = ", ".join(x[:12] + "…" for x in sorted(h["hashes"])[:2])
            iocs = " / ".join(x for x in (peers, doms, hsh) if x) or "-"
            reasons = ", ".join(sorted(h["reasons"])) or "suspicious_internal_activity"
            out.append(
                f"| `{disp_ip}` | {h['risk_score']} | **{h['max_severity']}** | {h['outbound_to_public']} "
                f"| {h['lateral_events']} | `{iocs}` | {reasons} |"
            )
    else:
        out.append("_No internal hosts triggered outbound C2, malware hash, or lateral movement heuristics._")

    # Section 4: Top Signatures & Attack Types
    out.extend([
        "",
        "## 4. Top Signatures & Attack Types (Verify via `isecurity.huawei.com/security/wiki/ips`)",
        "",
    ])
    if analysis["top_signatures"]:
        out.extend([
            "| Signature ID | Threat / Attack Name | Max Severity | Total | Blocked | Unblocked |",
            "| --- | --- | --- | ---: | ---: | ---: |",
        ])
        for s in analysis["top_signatures"]:
            out.append(
                f"| `{s['sig_id']}` | {s['attack_type']} | {s['max_severity']} | {s['count']} | {s['blocked']} | {s['unblocked']} |"
            )
    else:
        out.append("_No signatures parsed._")

    # Section 5: IOC Queue for Live iSecurity Verification
    out.extend([
        "",
        "## 5. Extracted IOC Queue for Live Verification (`ego-browser` → `isecurity.huawei.com/security/service/intelligence`)",
        "",
        "### 5.1 Priority External Public IPs",
        "",
    ])
    priority_ips = [ep["ip"] for ep in analysis["high_conf_external"]] + [
        ep["ip"] for ep in analysis["review_external"]
    ]
    if priority_ips:
        for ip in dict.fromkeys(priority_ips[:20]):
            out.append(f"- `{ip}`")
    else:
        out.append("- _None_")

    out.extend(["", "### 5.2 Suspicious Domains", ""])
    if analysis["ioc_domains"]:
        out.extend([
            "| Domain | Max Severity | Events | Internal Hosts Contacted |",
            "| --- | --- | ---: | --- |",
        ])
        for dp in analysis["ioc_domains"]:
            hosts = ", ".join(sanitizer.mask_ip(x) for x in sorted(dp["internal_hosts"])[:4]) or "-"
            out.append(f"| `{dp['domain']}` | {dp['max_severity']} | {dp['count']} | `{hosts}` |")
    else:
        out.append("- _No external domains extracted._")

    out.extend(["", "### 5.3 File Hashes (SHA256 / MD5 — APT Sandbox / AV)", ""])
    if analysis["ioc_hashes"]:
        out.extend([
            "| Type | Hash | Max Severity | Count | Sample File(s) | Affected Host(s) |",
            "| --- | --- | --- | ---: | --- | --- |",
        ])
        for hp in analysis["ioc_hashes"]:
            fnames = ", ".join(sorted(hp["file_names"])[:2]) or "-"
            hosts = ", ".join(sanitizer.mask_ip(x) for x in sorted(hp["hosts"])[:3]) or "-"
            out.append(
                f"| `{hp['type']}` | `{hp['hash']}` | {hp['max_severity']} | {hp['count']} | `{fnames}` | `{hosts}` |"
            )
    else:
        out.append("- _No SHA256/MD5 hashes extracted._")

    return "\n".join(out) + "\n"


def to_json_safe(obj: Any, sanitizer: Sanitizer) -> Any:
    if isinstance(obj, dict):
        return {str(k): to_json_safe(v, sanitizer) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [to_json_safe(v, sanitizer) for v in obj]
    if isinstance(obj, set):
        return sorted(to_json_safe(v, sanitizer) for v in obj)
    if isinstance(obj, collections.Counter):
        return dict(obj)
    if isinstance(obj, str):
        return sanitizer.mask_text(obj) if sanitizer.enabled else obj
    return obj


# ---------------------------------------------------------------------------
# Main CLI
# ---------------------------------------------------------------------------
def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic offline Huawei SecOps threat-log aggregator & IOC triage engine."
    )
    parser.add_argument(
        "inputs",
        nargs="+",
        help="One or more threat log files (.csv/.json/.jsonl/.log/.txt/.gz) from the approved local files.",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=15,
        help="Maximum items per Top-N table (default: 15).",
    )
    parser.add_argument(
        "--allowlist-ip",
        action="append",
        default=[],
        help="Comma-separated or repeatable IPs to exclude from containment (e.g., DNS, Gateway, SIEM).",
    )
    parser.add_argument(
        "--sanitize",
        action="store_true",
        help="Deterministically mask RFC1918/private internal IPs for safe external sharing.",
    )
    parser.add_argument(
        "-o", "--output",
        type=str,
        default="",
        help="Write Markdown triage report to this path (prints to stdout if omitted).",
    )
    parser.add_argument(
        "--json",
        nargs="?",
        const="-",
        default="",
        help="Emit machine-readable JSON triage summary (optional file path; '-' prints to stdout).",
    )
    args = parser.parse_args(argv)

    allowlist: Set[str] = set()
    for item in args.allowlist_ip:
        for tok in item.split(","):
            ip = parse_ip(tok)
            if ip:
                allowlist.add(str(ip))

    files = iter_input_files(args.inputs)
    if not files:
        print("[ERROR] No readable input files found.", file=sys.stderr)
        return 1

    all_events: List[Dict[str, Any]] = []
    file_summary: List[Tuple[str, str, int]] = []
    for fpath in files:
        fmt, recs = parse_file(fpath)
        file_summary.append((fpath.name, fmt, len(recs)))
        all_events.extend(recs)

    if not all_events:
        print("[ERROR] Zero threat events could be parsed from the supplied inputs.", file=sys.stderr)
        return 1

    sanitizer = Sanitizer(enabled=True)
    analysis = analyze_events(all_events, allowlist_ips=allowlist, top_n=max(1, args.top))
    md_report = render_markdown(
        analysis,
        file_summary=file_summary,
        sanitizer=sanitizer,
    )

    if args.output:
        out_path = pathlib.Path(args.output).expanduser()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("x", encoding="utf-8") as report_file:
            report_file.write(md_report)
        print(f"[OK] Markdown triage report written to: {out_path}", file=sys.stderr)
    elif args.json != "-":
        print(md_report)

    if args.json:
        payload = {
            "sanitized": sanitizer.enabled,
            "files": [{"file": f, "format": fmt, "events": cnt} for f, fmt, cnt in file_summary],
            "summary": to_json_safe(analysis, sanitizer),
        }
        json_text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
        if args.json == "-":
            print(json_text)
        else:
            jp = pathlib.Path(args.json).expanduser()
            jp.parent.mkdir(parents=True, exist_ok=True)
            with jp.open("x", encoding="utf-8") as report_file:
                report_file.write(json_text)
            print(f"[OK] JSON triage summary written to: {jp}", file=sys.stderr)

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
