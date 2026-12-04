#!/usr/bin/env python3
"""Render fixed read-only checks, collect approved SSH health data, or package reviewed text."""
from __future__ import annotations

import argparse
import csv
from datetime import datetime
import getpass
import hashlib
import io
import ipaddress
import os
import re
import sys
import zipfile
from pathlib import Path

MAX_FILE = 2 * 1024 * 1024
MAX_BATCH = 64 * 1024 * 1024
BASE = ("display version", "display device")
PROFILES = {
    "inspection": ("display health", "display cpu-usage", "display memory-usage", "display interface brief"),
    "cutover": ("display interface brief", "display eth-trunk", "display stp brief"),
    "upgrade": ("display patch-information", "display switchover state"),
    "troubleshooting": ("display health", "display cpu-usage", "display memory-usage", "display interface brief"),
    "backup": ("display health", "display interface brief"),
}
ROLES = {
    "switch": ("display stack",), "router": ("display interface brief",),
    "firewall": ("display hrp state",), "ac": ("display radio all",), "olt": ("display board 0",),
}
ALLOWED = frozenset(BASE).union(*PROFILES.values(), *ROLES.values())
SECRET = re.compile(r"(?i)(?:pass(?:word|phrase|wd)|secret|credential|community|(?:private|public|shared|pre-shared)[-_ ]?key|"
                    r"\b(?:key|token|authorization|bearer|cookie|cipher|psk|oauth|apikey|api[-_ ]key|"
                    r"snmp-agent|local-user|authentication[-_ ]mode|privacy[-_ ]mode)\b|密码|口令|密钥|令牌|团体字|"
                    r"[a-z][a-z0-9+.-]*://[^/\s]+@|\b(?:AKIA[A-Z0-9]{16}|gh[pousr]_[A-Za-z0-9]+)\b)")
CONTROL = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\r\n]*(?:\x07|\x1b\\)")
INVENTORY_FIELDS = {"hostname", "ip", "port", "role", "profile", "site"}
CAPTURE_FIELDS = ("device_id", "change_id", "phase", "captured_at")
STABLE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
CAPTURE_TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
                          r"(?:\.[0-9]+)?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])")


class CaptureIndexError(ValueError):
    """An index diagnostic that can be shown without disclosing source names or values."""


def commands(role, profile):
    return list(dict.fromkeys((*BASE, *PROFILES[profile], *ROLES[role])))


def clean_and_sanitize(text):
    lines = []
    removed = 0
    in_key = False
    for raw in CONTROL.sub("", text).splitlines():
        stripped = "".join(c for c in raw if c.isprintable() or c == "\t")
        if "-----BEGIN " in stripped:
            in_key = True
        if in_key:
            removed += 1
            if "-----END " in stripped:
                in_key = False
            continue
        if SECRET.search(stripped):
            removed += 1
            continue
        line = re.sub(r"-{3,4}\s*More\s*-{3,4}", "", stripped, flags=re.I).rstrip()
        if line:
            lines.append(line)
    return "\n".join(lines) + ("\n" if lines else ""), removed


def new_file(path, mode="wb", **kwargs):
    return open(path, mode.replace("w", "x"), opener=lambda p, f: os.open(p, f, 0o600), **kwargs)


def read_text(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular input file.")
    with path.open("rb") as stream:
        raw = stream.read(MAX_FILE + 1)
    if len(raw) > MAX_FILE or b"\0" in raw:
        raise ValueError("Input exceeds 2 MiB or is not plain text.")
    return raw.decode("utf-8-sig")


def render(args):
    text = "\n".join(commands(args.role, args.profile)) + "\n"
    if args.output:
        with new_file(args.output, "w", encoding="utf-8") as file:
            file.write(text)
    else:
        print(text, end="")
    return 0


def validate(args):
    bad = []
    for num, line in enumerate(read_text(Path(args.commands)).splitlines(), 1):
        cmd = line.strip().lower()
        if cmd and not cmd.startswith("#") and cmd not in ALLOWED:
            bad.append(num)
    if bad:
        print("Unsupported commands on line(s): " + ", ".join(map(str, bad)), file=sys.stderr)
        return 1
    return 0


def load_capture_index(path, inputs):
    if path.suffix.lower() != ".csv":
        raise CaptureIndexError("Use a reviewed .csv index.")
    expected = {p.name for p in inputs}
    rows = {}
    devices = set()
    batch = None
    try:
        reader = csv.DictReader(io.StringIO(read_text(path), newline=""), strict=True)
        header = reader.fieldnames or []
        required = ("file", *CAPTURE_FIELDS)
        if len(header) != len(required) or set(header) != set(required):
            raise CaptureIndexError("Expected columns: " + ",".join(required))
        for row in reader:
            line = reader.line_num
            if None in row or None in row.values():
                raise CaptureIndexError(f"Row {line}: expected five values.")
            name = row["file"]
            if name not in expected or name in rows:
                raise CaptureIndexError(f"Row {line}: file must match one staged name exactly, once.")
            device, change, phase, timestamp = (row[key] for key in CAPTURE_FIELDS)
            if not STABLE_ID.fullmatch(device) or not STABLE_ID.fullmatch(change):
                raise CaptureIndexError(f"Row {line}: invalid device_id or change_id.")
            if device in devices:
                raise CaptureIndexError(f"Row {line}: repeated device_id in this phase.")
            if phase not in ("pre", "post") or (batch is not None and batch != (change, phase)):
                raise CaptureIndexError(f"Row {line}: use a single change_id and a single pre or post phase.")
            if not CAPTURE_TIME.fullmatch(timestamp):
                raise CaptureIndexError(f"Row {line}: captured_at requires an ISO date, time and timezone.")
            try:
                datetime.fromisoformat(timestamp[:19])
            except ValueError:
                raise CaptureIndexError(f"Row {line}: invalid capture date or time.") from None
            batch = (change, phase)
            devices.add(device)
            rows[name] = (device, change, phase, timestamp)
    except CaptureIndexError:
        raise
    except (OSError, ValueError, csv.Error):
        raise CaptureIndexError("Use a readable, regular UTF-8 CSV file of at most 2 MiB.") from None
    if len(rows) != len(expected):
        raise CaptureIndexError("Supply exactly one row for each staged file.")
    return rows


def pack(args):
    source, target = Path(args.input_dir), Path(args.output)
    if source.is_symlink() or not source.is_dir():
        raise ValueError("Expected a reviewed staging directory.")
    inputs = sorted(p for p in source.iterdir() if not p.name.startswith(".") and p.suffix.lower() in (".txt", ".log"))
    if not inputs or len(inputs) > 5000 or target.suffix.lower() != ".zip":
        raise ValueError("Expected 1–5000 reviewed .txt/.log files and a new .zip output.")
    index = load_capture_index(Path(args.capture_index), inputs) if args.capture_index is not None else None
    parts = (len(inputs) + 499) // 500
    archives = [target if parts == 1 else target.with_name(f"{target.stem}_part{n+1}.zip") for n in range(parts)]
    manifest_path = target.with_name(target.stem + "_manifest.csv")
    created = []
    manifest = []
    total = 0
    try:
        for idx, archive in enumerate(archives):
            with new_file(archive) as stream:
                created.append(archive)
                with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as z:
                    for j, inp in enumerate(inputs[idx * 500:(idx + 1) * 500], idx * 500 + 1):
                        text = read_text(inp)
                        total += len(text.encode())
                        if total > MAX_BATCH:
                            raise ValueError("Batch exceeds 64 MiB; partition the approved staging set.")
                        cleaned, count = clean_and_sanitize(text)
                        if not cleaned.strip():
                            raise ValueError("Input has no usable text after redaction.")
                        name = f"capture-{j:04d}.txt"
                        data = cleaned.encode()
                        z.writestr(name, data)
                        entry = (idx + 1, name, len(data), count, hashlib.sha256(data).hexdigest())
                        manifest.append(entry if index is None else entry + index[inp.name])
        with new_file(manifest_path, "w", newline="", encoding="utf-8") as stream:
            created.append(manifest_path)
            writer = csv.writer(stream)
            fields = ("part", "file", "clean_bytes", "redacted_lines", "sha256")
            writer.writerow(fields if index is None else fields + CAPTURE_FIELDS)
            writer.writerows(manifest)
    except BaseException:
        for path in reversed(created):
            path.unlink()
        raise
    print(f"Created {len(archives)} archive(s) for {len(manifest)} staged file(s) and one local manifest.")
    return 0


def inventory(args):
    targets = []
    seen = set()
    data = csv.DictReader(io.StringIO(read_text(Path(args.inventory))))
    fields = data.fieldnames or []
    if "ip" not in fields or len(fields) != len(set(fields)) or set(fields) - INVENTORY_FIELDS:
        raise ValueError("Inventory has unsupported or duplicate columns.")
    for row in data:
        if None in row:
            raise ValueError("Unexpected extra inventory value.")
        ip = str(ipaddress.ip_address((row["ip"] or "").strip()))
        port = int((row.get("port") or "22").strip())
        role = (row.get("role") or "switch").strip().lower()
        profile = (row.get("profile") or args.profile).strip().lower()
        if not 1 <= port <= 65535 or role not in ROLES or profile not in PROFILES or (ip, port) in seen:
            raise ValueError("Inventory contains an unsupported or duplicate target.")
        targets.append((ip, port, role, profile))
        seen.add((ip, port))
    if not targets or len(targets) > 128:
        raise ValueError("Supply 1–128 individually approved endpoints.")
    return targets


def collect(args):
    targets = inventory(args)
    if not 1 <= args.timeout <= 120:
        raise ValueError("Timeout must be 1–120 seconds.")
    known_hosts = Path(args.known_hosts)
    if known_hosts.is_symlink() or not known_hosts.is_file():
        raise ValueError("A trusted administrator-provisioned SSH known-hosts file is required.")
    if not args.live:
        print(f"Preview: {len(targets)} inventory target(s); no connection or credential access.")
        return 0
    from netmiko import ConnectHandler
    user, password = os.environ.get("HUAWEI_NETOPS_USER"), os.environ.get("HUAWEI_NETOPS_PASS")
    if sys.stdin.isatty():
        user = user or input("Read-only SSH account: ").strip()
        password = password or getpass.getpass("SSH password: ")
    if not user or not password:
        raise ValueError("Use an authorized read-only account.")
    out = Path(args.out_dir)
    out.mkdir(mode=0o700, exist_ok=False)
    for n, (ip, port, role, profile) in enumerate(targets, 1):
        try:
            with ConnectHandler(device_type="huawei", host=ip, port=port, username=user, password=password,
                                ssh_strict=True, system_host_keys=False, alt_host_keys=True,
                                alt_key_file=str(known_hosts), use_keys=False, allow_agent=False,
                                conn_timeout=args.timeout, auth_timeout=args.timeout, banner_timeout=args.timeout) as conn:
                chunks = []
                for cmd in commands(role, profile):
                    response = conn.send_command(cmd, read_timeout=args.timeout)
                    if len(response) > MAX_FILE:
                        raise ValueError("Oversized command response.")
                    cleaned, _ = clean_and_sanitize(response)
                    chunks.append(f"<device-{n:04d}>{cmd}\n{cleaned}")
                with new_file(out / f"device-{n:04d}.txt", "w", encoding="utf-8") as stream:
                    stream.write("\n".join(chunks))
        except Exception:
            print(f"Device {n}: collection failed; previous captures are partial. Verify scope, host key and access.", file=sys.stderr)
            return 1
    print(f"Collected {len(targets)} authorized device capture(s).")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render-commands")
    r.add_argument("--role", choices=ROLES, default="switch")
    r.add_argument("--profile", choices=PROFILES, default="inspection")
    r.add_argument("-o", "--output")
    v = sub.add_parser("validate-commands")
    v.add_argument("--commands", required=True)
    z = sub.add_parser("pack-o3")
    z.add_argument("--input-dir", required=True)
    z.add_argument("--output", required=True)
    z.add_argument("--capture-index", help="Reviewed local CSV mapping each capture to a device, change, phase and timestamp")
    z.add_argument("--sanitize", action="store_true", help="Compatibility flag; redaction always applies")
    c = sub.add_parser("collect")
    c.add_argument("--inventory", required=True)
    c.add_argument("--known-hosts", required=True)
    c.add_argument("--out-dir", required=True, help="New directory beneath an approved parent")
    c.add_argument("--profile", choices=PROFILES, default="inspection")
    c.add_argument("--timeout", type=int, default=30)
    c.add_argument("--live", action="store_true", help="Collect only from every individually authorized CSV endpoint")
    c.add_argument("--sanitize", action="store_true", help="Compatibility flag; redaction always applies")
    args = p.parse_args(argv)
    try:
        return {"render-commands": render, "validate-commands": validate, "pack-o3": pack, "collect": collect}[args.cmd](args)
    except CaptureIndexError as exc:
        print(f"Capture index: {exc}", file=sys.stderr)
        return 1
    except (OSError, ValueError, csv.Error, ImportError) as exc:
        print(f"Operation failed ({type(exc).__name__}). Check trusted inputs, available dependencies and fresh output paths.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
