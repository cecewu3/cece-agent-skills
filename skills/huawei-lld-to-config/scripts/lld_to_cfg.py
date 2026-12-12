#!/usr/bin/env python3
"""Zero-dependency Huawei LLD (.xlsx or CSV directory) validator and batch
VRP5 / VRP8 / YunShan CLI config, ZTP manifest, and cable-label generator.

Uses Python standard library only (zipfile + xml.etree.ElementTree + csv + ipaddress).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import ipaddress
import pathlib
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict
from typing import Any

NS = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
RESERVED_NAMES = {"con", "aux", "prn", "nul"} | {f"{prefix}{n}" for prefix in ("com", "lpt") for n in range(1, 10)}
HOSTNAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9\-_]{0,62}$")

SHEET_ALIASES: dict[str, tuple[str, ...]] = {
    "devices": ("devices", "device", "设备清单", "设备信息", "设备命名"),
    "vlans": ("vlans", "vlan", "vlan规划", "业务vlan"),
    "interfaces": ("interfaces", "interface", "ports", "接口规划", "端口规划", "设备连线"),
    "routes": ("routes", "route", "路由规划", "静态路由"),
}

COL_NORMALIZE: dict[str, str] = {
    "hostname": "hostname",
    "设备名称": "hostname",
    "设备名": "hostname",
    "sysname": "hostname",
    "role": "role",
    "角色": "role",
    "设备角色": "role",
    "model": "model",
    "型号": "model",
    "设备型号": "model",
    "platform": "platform",
    "平台": "platform",
    "os": "platform",
    "mgmtvlan": "mgmtvlan",
    "管理vlan": "mgmtvlan",
    "mgmtip": "mgmtip",
    "管理ip": "mgmtip",
    "mgmtmask": "mgmtmask",
    "管理掩码": "mgmtmask",
    "mgmtgateway": "mgmtgateway",
    "管理网关": "mgmtgateway",
    "sn": "sn",
    "序列号": "sn",
    "site": "site",
    "站点": "site",
    "vlanid": "vlanid",
    "vlan": "vlanid",
    "name": "name",
    "名称": "name",
    "gatewayip": "gatewayip",
    "网关ip": "gatewayip",
    "mask": "mask",
    "掩码": "mask",
    "description": "description",
    "描述": "description",
    "dhcpmode": "dhcpmode",
    "dhcp模式": "dhcpmode",
    "dhcprelayserver": "dhcprelayserver",
    "dhcp中继": "dhcprelayserver",
    "interface": "interface",
    "接口": "interface",
    "端口": "interface",
    "mode": "mode",
    "模式": "mode",
    "接口模式": "mode",
    "ip": "ip",
    "ip地址": "ip",
    "ethtrunkid": "ethtrunkid",
    "eth-trunk": "ethtrunkid",
    "聚合组": "ethtrunkid",
    "peerdevice": "peerdevice",
    "对端设备": "peerdevice",
    "peerinterface": "peerinterface",
    "对端接口": "peerinterface",
    "adminstate": "adminstate",
    "状态": "adminstate",
    "destination": "destination",
    "目的网段": "destination",
    "nexthop": "nexthop",
    "下一跳": "nexthop",
    "preference": "preference",
    "优先级": "preference",
}


def col_ref_to_idx(ref: str) -> int:
    match = re.fullmatch(r"([A-Z]{1,3})[1-9][0-9]{0,6}", ref)
    if not match:
        raise ValueError("Invalid worksheet cell address")
    letters = match.group(1)
    idx = 0
    for ch in letters:
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    if idx > 16384:
        raise ValueError("Column exceeds XLSX sheet dimensions")
    return idx - 1


def read_xlsx(path: pathlib.Path) -> dict[str, list[dict[str, str]]]:
    raw_sheets: dict[str, list[list[str]]] = {}
    with zipfile.ZipFile(path) as zf:
        parts = zf.infolist()
        if len(parts) > 10000 or sum(p.file_size for p in parts) > 64 * 1024 * 1024:
            raise ValueError("Workbook exceeds the supported 64 MiB expanded size or part count")
        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rmap = {r.attrib["Id"]: r.attrib["Target"] for r in rels}
        sst: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            sst = [
                "".join(t.text or "" for t in si.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t"))
                for si in ET.fromstring(zf.read("xl/sharedStrings.xml")).findall("s:si", NS)
            ]
        for sh in wb.findall(".//s:sheet", NS):
            sname = sh.attrib.get("name", "")
            rid = sh.attrib["{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"]
            tpath = rmap[rid].lstrip("/")
            if not tpath.startswith("xl/"):
                tpath = "xl/" + tpath
            if tpath not in zf.namelist():
                continue
            if not any(alias == sname.strip().lower() or alias in sname.strip().lower()
                       for aliases in SHEET_ALIASES.values() for alias in aliases):
                continue
            sxml = ET.fromstring(zf.read(tpath))
            rows_out: list[list[str]] = []
            for row in sxml.findall(".//s:row", NS):
                cells: dict[int, str] = {}
                max_c = -1
                for c in row.findall("s:c", NS):
                    ci = col_ref_to_idx(c.attrib.get("r", "A1"))
                    if ci >= 256:
                        raise ValueError("LLD worksheets support up to 256 columns; export only the planned tables")
                    max_c = max(max_c, ci)
                    if c.find("s:f", NS) is not None:
                        raise ValueError("LLD contains formula cells; supply a reviewed values-only copy")
                    t = c.attrib.get("t")
                    v = c.find("s:v", NS)
                    if v is not None:
                        val = sst[int(v.text)] if t == "s" and v.text is not None else (v.text or "")
                    else:
                        is_el = c.find("s:is", NS)
                        val = (
                            "".join(x.text or "" for x in is_el.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t"))
                            if is_el is not None
                            else ""
                        )
                    cells[ci] = val.strip()
                if max_c >= 0:
                    rows_out.append([cells.get(i, "") for i in range(max_c + 1)])
            raw_sheets[sname] = rows_out
    return map_sheets(raw_sheets)


def read_csv_dir(folder: pathlib.Path) -> dict[str, list[dict[str, str]]]:
    raw_sheets: dict[str, list[list[str]]] = {}
    if not folder.is_dir():
        raise ValueError("Expected a local .xlsx or a CSV directory")
    for p in sorted(folder.iterdir()):
        if p.suffix.lower() != ".csv":
            continue
        if p.is_symlink() or not p.is_file():
            raise ValueError("Expected ordinary CSV files in the selected folder")
        with p.open("r", encoding="utf-8-sig", newline="") as f:
            raw_sheets[p.stem] = [[c.strip() for c in row] for row in csv.reader(f)]
    return map_sheets(raw_sheets)


def map_sheets(raw_sheets: dict[str, list[list[str]]]) -> dict[str, list[dict[str, str]]]:
    tables: dict[str, list[dict[str, str]]] = {"devices": [], "vlans": [], "interfaces": [], "routes": []}
    for name, rows in raw_sheets.items():
        low = name.strip().lower()
        canonical = None
        for key, aliases in SHEET_ALIASES.items():
            if any(low == a or a in low for a in aliases):
                canonical = key
                break
        if not canonical or len(rows) < 2:
            continue
        headers = [COL_NORMALIZE.get(h.strip().lower().replace(" ", ""), h.strip().lower()) for h in rows[0]]
        named_headers = [h for h in headers if h]
        if len(set(named_headers)) != len(named_headers):
            raise ValueError(f"Ambiguous duplicate columns in sheet {canonical}")
        for r in rows[1:]:
            if any(r[len(headers):]):
                raise ValueError(f"More values than column headers in sheet {canonical}")
            if not any(cell.strip() for cell in r):
                continue
            item = {headers[i]: (r[i].strip() if i < len(r) else "") for i in range(len(headers)) if headers[i]}
            tables[canonical].append(item)
    return tables


def normalize_mask(mask: str) -> str:
    m = mask.strip().lstrip("/")
    if not m:
        raise ValueError("Missing mask")
    if m.isdigit():
        return str(ipaddress.IPv4Network(f"0.0.0.0/{int(m)}").netmask)
    canonical = str(ipaddress.IPv4Network(f"0.0.0.0/{m}").netmask)
    if canonical != m:
        raise ValueError("Invalid dotted subnet mask")
    return canonical


def normalize_trunk_vlans(raw: str) -> tuple[str, bool]:
    """Convert comma-separated VLANs to VRP space-separated syntax; return (normalized, had_commas)."""
    had_commas = "," in raw
    parts = [p.strip() for p in re.split(r"[,\s]+", raw.strip()) if p.strip()]
    out: list[str] = []
    for p in parts:
        if "-" in p:
            a, b = p.split("-", 1)
            out.append(f"{a.strip()} to {b.strip()}")
        else:
            out.append(p)
    return " ".join(out), had_commas


def validate_lld(tables: dict[str, list[dict[str, str]]]) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    if not tables["devices"]:
        errors.append("Devices sheet is missing or empty.")
        return errors, warnings

    for table, rows in tables.items():
        for idx, row in enumerate(rows, 2):
            for field, value in row.items():
                if (value and not value.isprintable()) or value.startswith(("=", "@", "+", "-")):
                    errors.append(f"{table} R{idx} {field}: expected single-line plain text")
    if errors:
        return errors, warnings

    seen_hosts: set[str] = set()
    host_keys: set[str] = set()
    serials: set[str] = set()
    seen_ips: dict[str, str] = {}

    def check_ip(ip_s: str, mask_s: str, ctx: str, allow_shared: bool = False) -> None:
        if not ip_s:
            if mask_s:
                errors.append(f"Missing IP address at {ctx}")
            return
        if not mask_s:
            errors.append(f"Missing subnet mask at {ctx}")
        try:
            ip_obj = ipaddress.IPv4Address(ip_s)
        except ValueError:
            errors.append(f"Invalid IPv4 address '{ip_s}' at {ctx}")
            return
        if mask_s:
            try:
                normalize_mask(mask_s)
            except ValueError:
                errors.append(f"Invalid subnet mask '{mask_s}' at {ctx}")
        key = str(ip_obj)
        if not allow_shared and key in seen_ips:
            errors.append(f"Duplicate IPv4 address {key} at {ctx} (already assigned at {seen_ips[key]})")
        else:
            seen_ips[key] = ctx

    for idx, d in enumerate(tables["devices"], start=2):
        h = d.get("hostname", "")
        if not h or not HOSTNAME_RE.fullmatch(h):
            errors.append(f"Devices R{idx}: invalid Hostname '{h}' (must be space-free ASCII [A-Za-z0-9-_]).")
        elif h.casefold() in RESERVED_NAMES:
            errors.append(f"Devices R{idx}: reserved filename")
        elif h.casefold() in host_keys:
            errors.append(f"Devices R{idx}: duplicate Hostname '{h}'.")
        seen_hosts.add(h)
        host_keys.add(h.casefold())
        if d.get("platform", "").upper() not in ("", "VRP5", "VRP8", "YUNSHAN"):
            errors.append(f"Devices R{idx}: unsupported platform")
        if bool(d.get("mgmtip")) != bool(d.get("mgmtvlan")):
            errors.append(f"Devices R{idx}: management VLAN, address and mask must be specified together")

        serial = d.get("sn", "").casefold()
        if serial and serial in serials:
            errors.append(f"Devices R{idx}: duplicate SN would map more than one draft to the same device")
        serials.add(serial)
        mv = d.get("mgmtvlan", "")
        if mv:
            if not re.fullmatch(r"[0-9]{1,4}", mv) or not (1 <= int(mv) <= 4094):
                errors.append(f"Devices R{idx} ({h}): invalid MgmtVLAN '{mv}' (must be 1..4094).")
        check_ip(d.get("mgmtip", ""), d.get("mgmtmask", ""), f"Devices R{idx} ({h}) MgmtIP")
        if d.get("mgmtgateway"):
            try:
                ipaddress.IPv4Address(d["mgmtgateway"])
            except ValueError:
                errors.append(f"Devices R{idx} ({h}): invalid MgmtGateway '{d['mgmtgateway']}'.")

    seen_vlans: set[tuple[str, str]] = set()
    gateway_subnets = defaultdict(list)
    for idx, v in enumerate(tables["vlans"], start=2):
        h = v.get("hostname", "*")
        if h != "*" and h not in seen_hosts:
            errors.append(f"VLANs R{idx}: Hostname '{h}' not found in Devices sheet.")
        vid = v.get("vlanid", "")
        if not re.fullmatch(r"[0-9]{1,4}", vid) or not (1 <= int(vid) <= 4094):
            errors.append(f"VLANs R{idx} ({h}): invalid VlanID '{vid}'.")
        for host in (seen_hosts if h == "*" else (h,)):
            if (host, vid.lstrip("0")) in seen_vlans:
                errors.append(f"VLANs R{idx}: duplicate VLAN definition for {host}")
            seen_vlans.add((host, vid.lstrip("0")))
        if h == "*" and v.get("gatewayip") and len(seen_hosts) > 1:
            errors.append(f"VLANs R{idx}: shared wildcard would duplicate a gateway IP across devices")
        if v.get("dhcpmode", "").lower() not in ("", "none", "relay", "global"):
            errors.append(f"VLANs R{idx}: unsupported DHCP mode")
        if v.get("dhcpmode", "").lower() == "relay":
            try:
                servers = re.split(r"[,\s;]+", v.get("dhcprelayserver", "").strip())
                for server in servers:
                    ipaddress.IPv4Address(server)
            except ValueError:
                errors.append(f"VLANs R{idx}: invalid or missing relay server")
        check_ip(v.get("gatewayip", ""), v.get("mask", ""), f"VLANs R{idx} ({h}) Vlanif{vid}")
        if v.get("gatewayip") and v.get("mask"):
            try:
                addr = ipaddress.IPv4Interface(f"{v['gatewayip']}/{normalize_mask(v['mask'])}")
            except ValueError:
                continue  # check_ip already reported invalid addresses or masks.
            net = addr.network
            if net.prefixlen <= 30 and addr.ip in (net.network_address, net.broadcast_address):
                errors.append(f"VLANs R{idx}: network or broadcast address cannot be a gateway")
            for host in (seen_hosts if h == "*" else (h,)):
                for other, line in gateway_subnets[host]:
                    if net.overlaps(other):
                        errors.append(f"VLANs R{idx} and R{line}: overlapping gateway subnets on {host}")
                gateway_subnets[host].append((net, idx))

    seen_ports: set[tuple[str, str]] = set()
    trunk_settings: dict[tuple[str, str], tuple[str, str]] = {}
    for idx, itf in enumerate(tables["interfaces"], start=2):
        h = itf.get("hostname", "")
        p = itf.get("interface", "")
        if h not in seen_hosts:
            errors.append(f"Interfaces R{idx}: Hostname '{h}' not found in Devices sheet.")
        if not p:
            errors.append(f"Interfaces R{idx} ({h}): missing Interface name.")
            continue
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9-]*[0-9]+(?:/[0-9]+)*(?:\.[0-9]+)?", p):
            errors.append(f"Interfaces R{idx}: invalid interface identifier")
        if (h, p.lower()) in seen_ports:
            errors.append(f"Interfaces R{idx}: duplicate interface definition ({h}, {p}).")
        seen_ports.add((h, p.lower()))
        mode = itf.get("mode", "").lower()
        if mode not in {"access", "trunk", "routed"} or itf.get("adminstate", "").lower() not in {"", "up", "down"}:
            errors.append(f"Interfaces R{idx}: invalid Mode or AdminState")
        tid = itf.get("ethtrunkid", "")
        if tid and not re.fullmatch(r"[0-9]{1,4}", tid):
            errors.append(f"Interfaces R{idx}: invalid EthTrunkID")
        vlan = itf.get("vlanid", "")
        if tid:
            if mode == "routed":
                errors.append(f"Interfaces R{idx}: routed aggregate needs a separately reviewed Layer 3 plan")
            key = (h, tid)
            settings = (mode, normalize_trunk_vlans(vlan)[0])
            if trunk_settings.setdefault(key, settings) != settings:
                errors.append(f"Interfaces R{idx}: conflicting member VLANs/modes on the same aggregate")
        if mode == "access" and not (re.fullmatch(r"[0-9]{1,4}", vlan) and 1 <= int(vlan) <= 4094):
            errors.append(f"Interfaces R{idx}: access VLAN must be 1..4094")
        if mode == "trunk" and vlan:
            parts = re.split(r"[,\s]+", re.sub(r"\s+to\s+", "-", vlan, flags=re.IGNORECASE))
            for part in parts:
                m = re.fullmatch(r"([0-9]{1,4})(?:-([0-9]{1,4}))?", part)
                if not m or not 1 <= int(m[1]) <= int(m[2] or m[1]) <= 4094:
                    errors.append(f"Interfaces R{idx}: invalid trunk VLAN list")
                    break
        if mode == "trunk" and "," in itf.get("vlanid", ""):
            warnings.append(f"Interfaces R{idx} ({h} {p}): comma-separated trunk VLANs will be auto-normalized to VRP space syntax.")
        if mode == "routed":
            if not itf.get("ip"):
                errors.append(f"Interfaces R{idx}: missing routed interface address")
            check_ip(itf.get("ip", ""), itf.get("mask", ""), f"Interfaces R{idx} ({h} {p})")

    for idx, rt in enumerate(tables["routes"], start=2):
        h = rt.get("hostname", "")
        if h not in seen_hosts:
            errors.append(f"Routes R{idx}: Hostname '{h}' not found in Devices sheet.")
        preference = rt.get("preference", "")
        if preference and not (re.fullmatch(r"[0-9]{1,3}", preference) and 1 <= int(preference) <= 255):
            errors.append(f"Routes R{idx}: invalid preference")
        try:
            ipaddress.IPv4Address(rt.get("destination", ""))
            normalize_mask(rt.get("mask", ""))
            ipaddress.IPv4Address(rt.get("nexthop", ""))
        except ValueError:
            errors.append(f"Routes R{idx} ({h}): invalid Destination/Mask/NextHop ({rt.get('destination')}/{rt.get('mask')} -> {rt.get('nexthop')}).")

    return errors, warnings


def render_device_cfg(
    dev: dict[str, str],
    vlans: list[dict[str, str]],
    interfaces: list[dict[str, str]],
    routes: list[dict[str, str]],
    ntp_server: str,
    syslog_server: str,
) -> str:
    h = dev["hostname"]
    role = (dev.get("role") or "switch").lower()
    platform = (dev.get("platform") or "VRP5").upper()
    is_vrp8 = platform in ("VRP8", "YUNSHAN")

    lines = [
        f"# Generated by huawei-lld-to-config | Device: {h} | Model: {dev.get('model') or 'TBD'} | Platform: {platform}",
        "# SECURITY NOTICE: Replace all <ROTATE_*> placeholders before deployment and audit via huawei-config-security-audit.",
        "# OFFLINE DRAFT — engineer review and separate change approval required.",
        "system-view",
        f"sysname {h}",
        "clock timezone BJ add 08:00:00",
        "#",
    ]

    # Collect all VLANs for vlan batch
    vlan_ids: set[int] = set()
    if dev.get("mgmtvlan", "").isdigit():
        vlan_ids.add(int(dev["mgmtvlan"]))
    for v in vlans:
        if v.get("vlanid", "").isdigit():
            vlan_ids.add(int(v["vlanid"]))

    if vlan_ids:
        sorted_v = " ".join(str(x) for x in sorted(vlan_ids))
        lines.append(f"vlan batch {sorted_v}")
        for v in vlans:
            if v.get("vlanid", "").isdigit() and v.get("name"):
                lines.append(f"vlan {v['vlanid']}")
                lines.append(f" description {v['name']}")
                lines.append("quit")
        lines.append("#")

    # Hardening & global services
    if role == "switch":
        lines.append("stp mode rstp")
        lines.append("stp bpdu-protection")
    needs_dhcp = any(v.get("dhcpmode", "").lower() in ("relay", "global") for v in vlans)
    if needs_dhcp:
        lines.append("dhcp enable")
    lines.extend(
        [
            "stelnet server enable",
            "ssh server compatible-ssh1x disable",
            "aaa",
            f" local-user admin password irreversible-cipher <ROTATE_STRONG_PASSWORD>",
            f" local-user admin privilege level {'15' if is_vrp8 else '3'}",
            " local-user admin service-type ssh terminal",
            "quit",
            "ssh user admin",
            "ssh user admin authentication-type password",
            "ssh user admin service-type stelnet",
            "#",
            "snmp-agent sys-info version v3",
            "snmp-agent group v3 NMS_V3_GRP privacy",
            "snmp-agent usm-user v3 NMS_V3_USER group NMS_V3_GRP",
            "snmp-agent usm-user v3 NMS_V3_USER authentication-mode sha2-256 cipher <ROTATE_SNMP_AUTH_KEY>",
            "snmp-agent usm-user v3 NMS_V3_USER privacy-mode aes256 cipher <ROTATE_SNMP_PRIV_KEY>",
            f"ntp-service unicast-server {ntp_server}",
            "info-center enable",
            f"info-center loghost {syslog_server}",
            "#",
        ]
    )

    # Management Vlanif
    if dev.get("mgmtvlan") and dev.get("mgmtip") and dev.get("mgmtmask"):
        mmask = normalize_mask(dev["mgmtmask"])
        lines.extend(
            [
                f"interface Vlanif{dev['mgmtvlan']}",
                " description Management-SVI",
                f" ip address {dev['mgmtip']} {mmask}",
                " undo shutdown",
                "quit",
                "#",
            ]
        )

    # Business Vlanifs
    for v in vlans:
        if not (v.get("vlanid") and v.get("gatewayip") and v.get("mask")):
            continue
        if v["vlanid"] == dev.get("mgmtvlan"):
            continue
        vmask = normalize_mask(v["mask"])
        lines.append(f"interface Vlanif{v['vlanid']}")
        if v.get("description") or v.get("name"):
            lines.append(f" description {v.get('description') or v.get('name')}")
        lines.append(f" ip address {v['gatewayip']} {vmask}")
        dmode = v.get("dhcpmode", "").lower()
        if dmode == "relay" and v.get("dhcprelayserver"):
            lines.append(" dhcp select relay")
            for srv in re.split(r"[,\s;]+", v["dhcprelayserver"].strip()):
                if srv:
                    lines.append(f" dhcp relay server-ip {srv}")
        elif dmode == "global":
            lines.append(" dhcp select global")
        lines.append(" undo shutdown")
        lines.append("quit")
        lines.append("#")

    # Eth-Trunk aggregation definitions inferred from interfaces
    trunks: dict[str, dict[str, Any]] = {}
    for itf in interfaces:
        tid = itf.get("ethtrunkid", "").strip()
        if tid:
            trunks.setdefault(tid, {"mode": itf.get("mode", "trunk").lower(), "vlan": itf.get("vlanid", ""), "peer": itf.get("peerdevice", "")})
    for tid, tmeta in sorted(trunks.items(), key=lambda x: int(x[0]) if x[0].isdigit() else 999):
        lines.append(f"interface Eth-Trunk{tid}")
        if tmeta["peer"]:
            lines.append(f" description To-{tmeta['peer']}")
        lines.append(" mode lacp-static")
        if tmeta["mode"] == "access" and tmeta["vlan"]:
            lines.append(" port link-type access")
            lines.append(f" port default vlan {tmeta['vlan']}")
        elif tmeta["mode"] == "trunk" and tmeta["vlan"]:
            norm_v, _ = normalize_trunk_vlans(tmeta["vlan"])
            lines.append(" port link-type trunk")
            lines.append(f" port trunk allow-pass vlan {norm_v}")
        lines.append(" undo shutdown")
        lines.append("quit")
        lines.append("#")

    # Physical interfaces
    for itf in interfaces:
        pname = itf["interface"]
        mode = itf.get("mode", "").lower()
        tid = itf.get("ethtrunkid", "").strip()
        lines.append(f"interface {pname}")
        desc = itf.get("description") or (f"To-{itf['peerdevice']}-{itf.get('peerinterface', '')}".rstrip("-") if itf.get("peerdevice") else "")
        if desc:
            lines.append(f" description {desc}")
        if tid:
            lines.append(f" eth-trunk {tid}")
        elif mode == "access":
            lines.append(" port link-type access")
            if itf.get("vlanid"):
                lines.append(f" port default vlan {itf['vlanid']}")
            lines.append(" stp edged-port enable")
        elif mode == "trunk":
            lines.append(" port link-type trunk")
            if itf.get("vlanid"):
                norm_v, _ = normalize_trunk_vlans(itf["vlanid"])
                lines.append(f" port trunk allow-pass vlan {norm_v}")
        elif mode == "routed":
            lines.append(" undo portswitch")
            if itf.get("ip") and itf.get("mask"):
                lines.append(f" ip address {itf['ip']} {normalize_mask(itf['mask'])}")
        if itf.get("adminstate", "up").lower() == "down":
            lines.append(" shutdown")
        else:
            lines.append(" undo shutdown")
        lines.append("quit")
        lines.append("#")

    # Static routes (+ default mgmt route if mgmtgateway given and no 0.0.0.0 route)
    has_default_rt = any(r.get("destination") == "0.0.0.0" for r in routes)
    if dev.get("mgmtgateway") and not has_default_rt:
        lines.append(f"ip route-static 0.0.0.0 0.0.0.0 {dev['mgmtgateway']} description Management-Default-Route")
    for rt in routes:
        rmask = normalize_mask(rt["mask"])
        pref = f" preference {rt['preference']}" if rt.get("preference") else ""
        rdesc = f" description {rt['description']}" if rt.get("description") else ""
        lines.append(f"ip route-static {rt['destination']} {rmask} {rt['nexthop']}{pref}{rdesc}")
    lines.append("#")

    # VTY Hardening
    lines.extend(
        [
            "user-interface vty 0 4",
            " authentication-mode aaa",
            " protocol inbound ssh",
            " idle-timeout 10 0",
            " # acl 2000 inbound   # [待人工核对] Bind NMS/bastion management ACL",
            "quit",
            "#",
        ]
    )
    if is_vrp8:
        lines.append("# commit  (authorized operator only after verification)")
    lines.extend(["return", "# save", ""])
    return "\n".join(lines)


def init_templates(out_dir: pathlib.Path) -> None:
    out_dir.mkdir(mode=0o700, parents=True, exist_ok=False)
    (out_dir / "Devices.csv").write_text(
        "Hostname,Role,Model,Platform,MgmtVLAN,MgmtIP,MgmtMask,MgmtGateway,SN,Site\n"
        "SW-Core-01,switch,S6730-H48X6C,VRP5,99,192.0.2.1,24,192.0.2.254,DEMO-SN-01,HQ\n"
        "SW-Acc-01,switch,S5735-L48P4X-A1,VRP5,99,192.0.2.11,24,192.0.2.254,DEMO-SN-02,HQ\n",
        encoding="utf-8",
    )
    (out_dir / "VLANs.csv").write_text(
        "Hostname,VlanID,Name,GatewayIP,Mask,Description,DHCPMode,DHCPRelayServer\n"
        "SW-Core-01,10,Office_Users,198.51.100.1,24,Office-Gateway,relay,192.0.2.50\n"
        "SW-Core-01,20,Wireless_AP,203.0.113.1,24,AP-Mgmt-Gateway,relay,192.0.2.50\n"
        "SW-Acc-01,10,Office_Users,,,Office-L2,,\n"
        "SW-Acc-01,20,Wireless_AP,,,AP-L2,,\n",
        encoding="utf-8",
    )
    (out_dir / "Interfaces.csv").write_text(
        "Hostname,Interface,Description,Mode,VlanID,IP,Mask,EthTrunkID,PeerDevice,PeerInterface,AdminState\n"
        "SW-Core-01,XGigabitEthernet0/0/1,Uplink-To-Acc01,trunk,10 20 99,,,1,SW-Acc-01,XGigabitEthernet0/0/1,up\n"
        "SW-Acc-01,XGigabitEthernet0/0/1,Uplink-To-Core01,trunk,10 20 99,,,1,SW-Core-01,XGigabitEthernet0/0/1,up\n"
        "SW-Acc-01,GigabitEthernet0/0/1,PC-Access,access,10,,,,,,up\n",
        encoding="utf-8",
    )
    (out_dir / "Routes.csv").write_text(
        "Hostname,Destination,Mask,NextHop,Preference,Description\n"
        "SW-Core-01,0.0.0.0,0,192.0.2.254,60,Default-To-Firewall\n",
        encoding="utf-8",
    )


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="Validate Huawei Excel/CSV LLD and batch-generate hardened VRP5/VRP8/YunShan .cfg, ZTP manifest & cable labels."
    )
    parser.add_argument("path", nargs="?", help="Path to LLD .xlsx workbook or directory of .csv files.")
    parser.add_argument("--init-template", help="Create sample Devices/VLANs/Interfaces/Routes CSVs in target dir and exit.")
    parser.add_argument("--validate-only", action="store_true", help="Validate LLD for IP/VLAN/port conflicts without generating files.")
    parser.add_argument("--out-dir", default="./generated_cfgs", help="Output directory for .cfg, ztp-manifest.csv, port-labels.csv.")
    parser.add_argument("--ntp-server", default="<NTP_SERVER_IP>", help="NTP server IP placeholder or value.")
    parser.add_argument("--syslog-server", default="<SYSLOG_SERVER_IP>", help="Syslog server IP placeholder or value.")
    args = parser.parse_args(argv[1:])

    for value, default in ((args.ntp_server, "<NTP_SERVER_IP>"), (args.syslog_server, "<SYSLOG_SERVER_IP>")):
        if value != default:
            try:
                ipaddress.IPv4Address(value)
            except ValueError:
                parser.error("NTP/syslog target must be a single IPv4 address")
    if args.init_template:
        tdir = pathlib.Path(args.init_template).expanduser().absolute()
        try:
            init_templates(tdir)
        except OSError as exc:
            parser.error(f"Could not create templates in a new directory: {exc}")
        print(f"Initialized starter LLD CSV templates in {tdir}")
        return 0

    if not args.path:
        parser.error("Provide an LLD .xlsx file or CSV directory, or use --init-template <dir>.")

    src = pathlib.Path(args.path).expanduser()
    if src.is_symlink():
        parser.error("Expected an ordinary local input")
    src = src.resolve()
    try:
        tables = read_xlsx(src) if src.is_file() and src.suffix.lower() == ".xlsx" else read_csv_dir(src)
    except Exception as exc:  # noqa: BLE001
        print(f"[ERROR] Failed to read LLD input: {exc}", file=sys.stderr)
        return 1

    errors, warnings = validate_lld(tables)
    for w in warnings:
        print(f"[WARN] {w}", file=sys.stderr)
    if errors:
        for e in errors:
            print(f"[FAIL] {e}", file=sys.stderr)
        print(f"\nRESULT: VALIDATION FAILED ({len(errors)} error(s), {len(warnings)} warning(s))", file=sys.stderr)
        return 1

    if args.validate_only:
        print(f"RESULT: VALIDATION PASSED ({len(tables['devices'])} devices, 0 errors, {len(warnings)} warning(s))")
        return 0

    out_dir = pathlib.Path(args.out_dir).expanduser().absolute()
    try:
        out_dir.mkdir(mode=0o700, parents=True, exist_ok=False)
    except OSError as exc:
        parser.error(f"Could not create a new output directory: {exc}")

    vlans_by_host: dict[str, list[dict[str, str]]] = defaultdict(list)
    for v in tables["vlans"]:
        h = v.get("hostname", "*")
        if h == "*":
            for d in tables["devices"]:
                vlans_by_host[d["hostname"]].append(v)
        else:
            vlans_by_host[h].append(v)

    intfs_by_host: dict[str, list[dict[str, str]]] = defaultdict(list)
    for itf in tables["interfaces"]:
        intfs_by_host[itf.get("hostname", "")].append(itf)

    routes_by_host: dict[str, list[dict[str, str]]] = defaultdict(list)
    for rt in tables["routes"]:
        routes_by_host[rt.get("hostname", "")].append(rt)

    ztp_rows: list[dict[str, str]] = []
    label_rows: list[dict[str, str]] = []

    for d in tables["devices"]:
        h = d["hostname"]
        cfg_text = render_device_cfg(d, vlans_by_host[h], intfs_by_host[h], routes_by_host[h], args.ntp_server, args.syslog_server)
        cfg_path = out_dir / f"{h}.cfg"
        data = cfg_text.encode("utf-8")
        cfg_path.write_bytes(data)
        ztp_rows.append(
            {
                "Hostname": h,
                "SN": d.get("sn", ""),
                "Role": d.get("role", "switch"),
                "Model": d.get("model", ""),
                "Platform": d.get("platform", "VRP5"),
                "MgmtIP": d.get("mgmtip", ""),
                "ConfigFile": cfg_path.name,
                "ConfigSHA256": hashlib.sha256(data).hexdigest(),
            }
        )
        for itf in intfs_by_host[h]:
            label_rows.append(
                {
                    "LocalDevice": h,
                    "LocalPort": itf.get("interface", ""),
                    "PeerDevice": itf.get("peerdevice", ""),
                    "PeerPort": itf.get("peerinterface", ""),
                    "Mode": itf.get("mode", ""),
                    "VLAN_or_IP": itf.get("ip") or itf.get("vlanid", ""),
                }
            )

    with (out_dir / "ztp-manifest.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["Hostname", "SN", "Role", "Model", "Platform", "MgmtIP", "ConfigFile", "ConfigSHA256"])
        w.writeheader()
        w.writerows(ztp_rows)

    with (out_dir / "port-labels.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["LocalDevice", "LocalPort", "PeerDevice", "PeerPort", "Mode", "VLAN_or_IP"])
        w.writeheader()
        w.writerows(label_rows)

    rep_lines = [
        "# Huawei LLD 批量配置生成报告",
        "",
        f"- **输入源**：`{src.name}` | **生成设备数**：`{len(ztp_rows)}` | **警告数**：`{len(warnings)}`",
        "",
        "## 生成清单",
        "| 设备名 | 型号 | 平台 | 管理 IP | 配置文件 | SHA256 (前12位) |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for z in ztp_rows:
        rep_lines.append(
            f"| `{z['Hostname']}` | `{z['Model']}` | `{z['Platform']}` | `{z['MgmtIP']}` | `{z['ConfigFile']}` | `{z['ConfigSHA256'][:12]}` |"
        )
    if warnings:
        rep_lines.extend(["", "## 自动规范化与警告"] + [f"- {w}" for w in warnings])
    rep_lines.extend(
        [
            "",
            "## 强制下一步",
            "1. 替换配置中的所有 `<ROTATE_*>` 占位符为正式强口令与密钥；",
            "2. 由工程师复核配置草案、平台语法及访问控制；可结合本地配置审查工具。",
            "3. 在实验室/备机预加载验证后再投入 ZTP 或现网割接。",
        ]
    )
    (out_dir / "generation-report.md").write_text("\n".join(rep_lines) + "\n", encoding="utf-8")

    print(f"Generated {len(ztp_rows)} .cfg file(s), ztp-manifest.csv, port-labels.csv, and generation-report.md in {out_dir}")
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if not stream.isatty() and hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    raise SystemExit(main(sys.argv))
