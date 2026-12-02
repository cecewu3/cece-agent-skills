#!/usr/bin/env python3
"""Read a tenant-scoped NCE-Campus inventory, preview a request, or summarize local JSON."""
from __future__ import annotations

import argparse
import csv
import getpass
import http.client
import io
import ipaddress
import json
import os
import re
import ssl
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlencode

TOKEN_PATH = "/controller/v2/tokens"
PATHS = {"sites": "/controller/campus/v3/sites", "devices": "/controller/campus/v3/devices"}
COLUMNS = {"sites": ("id", "name", "type"), "devices": ("name", "deviceModel", "status", "version", "siteName")}
MAX_BYTES = 16 * 1024 * 1024


def host_name(value):
    """Accept one plain host/IP, never URL components or host lists."""
    try:
        return str(ipaddress.ip_address(value))
    except ValueError:
        if len(value) <= 253 and all(re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", part)
                                     for part in value.split(".")):
            return value
        raise ValueError("Expected an approved controller hostname or literal IP.") from None


def read_json(stream):
    raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Input exceeds 16 MiB; request a smaller export or page.")
    return json.loads(raw)


def request_json(host, port, context, timeout, path, *, body=None, token=None):
    """Connect directly with verified TLS. Never follow a Location header."""
    allowed_read = path.partition("?")[0] in PATHS.values() and re.fullmatch(
        r"pageIndex=\d{1,2}&pageSize=\d{1,3}", path.partition("?")[2])
    if body is None:
        if not allowed_read or not token:
            raise ValueError("Only inventory reads are supported.")
    elif path != TOKEN_PATH or token is not None or set(body) != {"userName", "password"}:
        raise ValueError("Only the dedicated authentication call can carry a body.")
    headers = {"Accept": "application/json", "Content-Type": "application/json"}
    if token is not None:
        headers["X-ACCESS-TOKEN"] = token
    connection = http.client.HTTPSConnection(host, port, context=context, timeout=timeout)
    try:
        connection.request("GET" if body is None else "POST", path,
                           body=json.dumps(body).encode() if body is not None else None, headers=headers)
        response = connection.getresponse()
        if not 200 <= response.status < 300:
            raise ValueError(f"Controller returned HTTP {response.status}; check access and endpoint.")
        obj = read_json(response)
        if not isinstance(obj, dict) or str(obj.get("errcode", "0")) != "0":
            raise ValueError("Controller rejected request or returned an unexpected response.")
        return obj
    finally:
        connection.close()


def safe_value(value, limit=160):
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        raise ValueError("Unexpected nested value in inventory field.")
    return "".join(c for c in str(value) if c.isprintable())[:limit]


def selected(records, kind):
    if not isinstance(records, list) or not all(isinstance(r, dict) for r in records):
        raise ValueError("Expected an inventory array of objects.")
    if records and not all(any(k in r for k in COLUMNS[kind]) for r in records):
        raise ValueError("Records do not match the selected inventory kind.")
    return [{k: safe_value(r.get(k)) for k in COLUMNS[kind]} for r in records]


def live_records(args, kind):
    if not 1 <= args.port <= 65535 or not 1 <= args.timeout <= 120:
        raise ValueError("Invalid port or timeout.")
    context = ssl.create_default_context(cafile=args.ca_bundle)
    user, password = os.environ.get("NCE_USERNAME"), os.environ.get("NCE_PASSWORD")
    if sys.stdin.isatty():
        user = user or input("Read-only NCE account: ").strip()
        password = password or getpass.getpass("NCE password: ")
    if not user or not password:
        raise ValueError("A tenant-scoped read-only account is required.")
    access = (args.host, args.port, context, args.timeout)
    auth = request_json(*access, TOKEN_PATH, body={"userName": user, "password": password})
    token = auth.get("data", {}).get("token_id") if isinstance(auth.get("data"), dict) else None
    if not isinstance(token, str) or not token or not token.isascii() or not token.isprintable() or any(ch.isspace() for ch in token):
        raise ValueError("Controller did not return a usable token.")
    rows = []
    page_limit = args.max_pages if args.paginate else 1
    for page in range(page_limit):
        query = urlencode({"pageIndex": page, "pageSize": args.page_size})
        obj = request_json(*access, PATHS[kind] + "?" + query, token=token)
        batch = selected(obj.get("data"), kind)
        rows.extend(batch)
        if len(batch) < args.page_size:
            return rows, False
    return rows, True


def spreadsheet_cell(value):
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value


def md_cell(value):
    import html
    return html.escape(value).replace("|", "&#124;").replace("`", "&#96;").replace("[", "&#91;")


def report(rows, kind, fmt, may_have_more=False):
    cols = COLUMNS[kind]
    if fmt == "json":
        return json.dumps({"kind": kind, "count": len(rows), "may_have_more": may_have_more, "data": rows},
                          ensure_ascii=False, indent=2)
    if fmt == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(cols)
        writer.writerows([spreadsheet_cell(row[k]) for k in cols] for row in rows)
        return output.getvalue()
    lines = [f"# NCE {kind}", "", f"本次读取 {len(rows)} 条。"]
    if may_have_more:
        lines.append("已到本次分页上限，可能还有其他记录。")
    if kind == "devices":
        for field in ("status", "deviceModel", "version"):
            counts = Counter(row[field] or "unknown" for row in rows)
            lines.append(f"- {field} · " + ", ".join(f"{md_cell(k)} ({v})" for k, v in counts.most_common(10)))
    lines.extend(("", "| " + " | ".join(cols) + " |", "| " + " | ".join("---" for _ in cols) + " |"))
    lines.extend("| " + " | ".join(md_cell(row[k]) for k in cols) + " |" for row in rows)
    return "\n".join(lines)


def save(text, path):
    if not path:
        print(text)
        return
    with open(path, "x", encoding="utf-8", newline="", opener=lambda p, flags: os.open(p, flags, 0o600)) as handle:
        handle.write(text)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for cmd in (*PATHS, "summarize-json"):
        p = sub.add_parser(cmd)
        p.add_argument("--format", choices=("markdown", "csv", "json"), default="markdown")
        p.add_argument("-o", "--output", help="New file in an approved directory")
        if cmd == "summarize-json":
            p.add_argument("--input", required=True)
            p.add_argument("--kind", choices=("auto", *PATHS), default="auto")
        else:
            p.add_argument("--host", required=True, type=host_name)
            p.add_argument("--port", type=int, default=18002)
            p.add_argument("--timeout", type=int, default=20)
            p.add_argument("--ca-bundle")
            mode = p.add_mutually_exclusive_group()
            mode.add_argument("--live", action="store_true", help="Use the approved controller and tenant")
            mode.add_argument("--dry-run", action="store_true", help="Print a local preview (default)")
            p.add_argument("--page-size", type=int, default=50)
            p.add_argument("--paginate", action="store_true")
            p.add_argument("--max-pages", type=int, default=20)
    args = parser.parse_args(argv)
    try:
        more = False
        if args.cmd == "summarize-json":
            with Path(args.input).open("rb") as handle:
                obj = read_json(handle)
            if isinstance(obj, dict) and str(obj.get("errcode", "0")) != "0":
                raise ValueError("Input contains a controller error.")
            records = obj.get("data") if isinstance(obj, dict) else obj
            kind = args.kind
            if kind == "auto":
                kind = obj.get("kind") if isinstance(obj, dict) else None
                if kind not in PATHS:
                    if isinstance(records, list) and records and isinstance(records[0], dict):
                        if any(k in records[0] for k in ("deviceModel", "esn", "siteName", "version")):
                            kind = "devices"
                        elif "id" in records[0] and "name" in records[0]:
                            kind = "sites"
                    if kind not in PATHS:
                        raise ValueError("Specify --kind sites or devices for this export.")
            more = isinstance(obj, dict) and obj.get("may_have_more") is True
            rows = selected(records, kind)
        else:
            if not (1 <= args.page_size <= 500 and 1 <= args.max_pages <= 100 and
                    1 <= args.port <= 65535 and 1 <= args.timeout <= 120):
                raise ValueError("Invalid pagination, port or timeout.")
            kind = args.cmd
            if not args.live:
                save(f"Offline preview for {args.host} port {args.port}: authenticate, then GET {PATHS[kind]}",
                     args.output)
                return 0
            rows, more = live_records(args, kind)
        if more and args.format == "csv":
            print("Page limit reached; CSV may cover only part of the inventory.", file=sys.stderr)
        save(report(rows, kind, args.format, more), args.output)
        return 0
    except (OSError, ValueError, TypeError, http.client.HTTPException) as exc:
        print(f"Review failed ({type(exc).__name__}); check inputs, TLS, permissions and controller status.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    if not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
