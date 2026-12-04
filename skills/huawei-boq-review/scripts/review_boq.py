#!/usr/bin/env python3
"""Zero-dependency Huawei BOQ (.xlsx / .csv) parser, structural completeness
auditor, and huawei-datacom-advisor Info-Finder verification queue generator.

Uses Python standard library only (zipfile + xml.etree.ElementTree + csv).
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import pathlib
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from typing import Any

NS = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
BOM_CODE_RE = re.compile(r"^[0-9A-Za-z]{8}(?:-\d{3})?$")
MAX_FILE_BYTES = 32 * 1024 * 1024
MAX_XML_BYTES = 8 * 1024 * 1024
MAX_CELLS = 500_000
NO_POE_RE = re.compile(r"\b(?:non|no|without)[\s-]*poe|不支持\s*poe|[无非]\s*poe", re.IGNORECASE)

COLUMN_ALIASES: dict[str, tuple[str, ...]] = {
    "bom": ("bom", "bom code", "material code", "part number", "编码", "物料编码", "部件编码", "型号编码"),
    "model": ("model", "product model", "item", "name", "型号", "产品型号", "设备型号", "规格型号", "物料名称"),
    "desc": ("description", "spec", "specification", "描述", "规格描述", "配置描述", "详细描述", "物料描述"),
    "qty": ("qty", "quantity", "count", "num", "order qty", "total quantity", "数量", "总数", "总数量", "配置数量", "订购数量"),
    "unit": ("unit", "单位"),
    "site": ("site", "site name", "site id", "站点", "站点名称", "站点编号"),
}

MODULAR_CHASSIS_RE = re.compile(
    r"\b(S12700|S127\d+|S77\d+|CE168\d+|CE128\d+|CE88\d+|AR6300|NE40E|NE8000|EA5800-X\d+|USG67\d+|USG120\d+|Eudemon)\b|机框|框式|chassis",
    re.IGNORECASE,
)


@dataclass
class BoqRow:
    row_num: int
    sheet: str
    bom: str
    model: str
    desc: str
    qty_raw: str
    qty: float | None
    site: str
    category: str


@dataclass
class AuditFinding:
    severity: str  # P0, P1, P2, P3
    dimension: str
    title: str
    evidence: str
    recommendation: str


def col_ref_to_idx(cell_ref: str) -> int:
    match = re.fullmatch(r"([A-Z]{1,3})[1-9][0-9]{0,6}", cell_ref)
    if not match:
        raise ValueError("Invalid XLSX cell reference")
    letters = match.group(1)
    idx = 0
    for ch in letters:
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    if idx > 16384:
        raise ValueError("Column outside Excel limits")
    return idx - 1


def read_xlsx_sheets(path: pathlib.Path, target_sheet: str | None) -> dict[str, list[tuple[int, list[str]]]]:
    sheets = {}
    remaining_xml_bytes = MAX_FILE_BYTES
    remaining_cells = MAX_CELLS
    with zipfile.ZipFile(path) as zf:
        names = set(zf.namelist())
        if len(zf.filelist) > 4096 or len(names) != len(zf.filelist):
            raise ValueError("Too many ZIP members or duplicate names")

        def read_xml(name: str) -> ET.Element:
            nonlocal remaining_xml_bytes
            size = zf.getinfo(name).file_size
            if size > min(MAX_XML_BYTES, remaining_xml_bytes):
                raise ValueError("Workbook exceeds XML read budget")
            remaining_xml_bytes -= size
            data = zf.read(name)
            if b"<!DOCTYPE" in data.replace(b"\x00", b"").upper():
                raise ValueError("Workbook contains an unsupported XML doctype")
            return ET.fromstring(data)

        wb = read_xml("xl/workbook.xml")
        rels = read_xml("xl/_rels/workbook.xml.rels")
        rmap = {r.attrib["Id"]: r.attrib["Target"] for r in rels}
        sst: list[str] = []
        if "xl/sharedStrings.xml" in names:
            sst = [
                "".join(t.text or "" for t in si.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t"))
                for si in read_xml("xl/sharedStrings.xml").findall("s:si", NS)
            ]

        for sh in wb.findall(".//s:sheet", NS):
            name = sh.attrib.get("name", "Sheet1")
            if target_sheet and name.lower() != target_sheet.lower():
                continue
            rid = sh.attrib["{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"]
            tpath = rmap[rid].lstrip("/")
            if not tpath.startswith("xl/"):
                tpath = "xl/" + tpath
            if tpath not in names:
                continue
            sxml = read_xml(tpath)
            rows_out = []
            for fallback_number, row in enumerate(sxml.iterfind(".//s:row", NS), 1):
                cells: dict[int, str] = {}
                max_col = -1
                for c in row.findall("s:c", NS):
                    ref = c.get("r")
                    cidx = col_ref_to_idx(ref) if ref else max_col + 1
                    max_col = max(max_col, cidx)
                    t = c.attrib.get("t")
                    v = c.find("s:v", NS)
                    if v is not None:
                        val = sst[int(v.text)] if t == "s" and v.text is not None else (v.text or "")
                    else:
                        is_el = c.find("s:is", NS)
                        val = (
                            "".join(
                                x.text or ""
                                for x in is_el.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")
                            )
                            if is_el is not None
                            else ""
                        )
                    cells[cidx] = val.strip()
                if max_col >= 0:
                    remaining_cells -= max_col + 1
                    if remaining_cells < 0:
                        raise ValueError("Workbook exceeds the 500,000-cell review limit")
                    rows_out.append((int(row.get("r", fallback_number)), [cells.get(i, "") for i in range(max_col + 1)]))
            sheets[name] = rows_out
    return sheets


def read_csv_file(path: pathlib.Path) -> dict[str, list[tuple[int, list[str]]]]:
    rows = []
    cells = 0
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        for number, row in enumerate(csv.reader(f), 1):
            cells += max(1, len(row))
            if cells > MAX_CELLS:
                raise ValueError("CSV exceeds the 500,000-cell review limit")
            rows.append((number, [c.strip() for c in row]))
    return {path.stem: rows}


def detect_header_and_map(rows: list[tuple[int, list[str]]]) -> tuple[int, dict[str, int]] | None:
    for idx, (_, row) in enumerate(rows[:25]):
        mapping: dict[str, int] = {}
        for cidx, cell in enumerate(row):
            low = re.sub(r"\s*[（(][^()（）]*[)）]\s*$", "", cell).strip().lower()
            if not low:
                continue
            for field, aliases in COLUMN_ALIASES.items():
                if field in mapping:
                    continue
                if low in aliases:
                    mapping[field] = cidx
        if "qty" in mapping and ("model" in mapping or "bom" in mapping or "desc" in mapping):
            return idx, mapping
    return None


def classify_item(bom: str, model: str, desc: str) -> str:
    text = f"{bom} {model} {desc}"
    low = text.lower()
    if any(k in low for k in ("license", "rtu", "授权", "许可", "特征库", "url过滤", "威胁防护", "ap管理", "订阅", "lic-")) or re.search(r"\b(?:ips|av)\b", low):
        return "License/Subscription"
    if any(k in low for k in ("维保", "服务", "care", "warranty", "hi-care", "co-care", "安装督导")):
        return "Maintenance/Service"
    if any(k in low for k in ("sfp", "qsfp", "osfp", "光模块", "transceiver", "dac", "aoc", "高速线缆", "尾纤", "跳纤", "optical cable")):
        return "Optics/Cable"
    if any(k in low for k in ("电源", "power", "pac-", "pdc-", "w0psa", "w2psa", "psu")):
        return "Power Module"
    if any(k in low for k in ("风扇", "fan", "fanbox")):
        return "Fan Tray"
    if any(k in low for k in ("主控", "mpu", "sru", "scu", "mpla", "mplb", "主控板")):
        return "MPU/Control Board"
    if any(k in low for k in ("交换网板", "sfu", "fabric module")):
        return "SFU/Fabric Board"
    if any(k in low for k in ("业务板", "接口板", "lpu", "pon板", "gphf", "xgph", "flhf", "子卡", "板卡")):
        return "LPU/Service Board"
    if any(k in low for k in ("分光器", "splitter", "1:8", "1:16", "1:32", "2:16", "2:32")):
        return "Optical Splitter"
    if re.search(r"\b(airengine|ap\d{3,4}|r25\d|r45\d|optixstar\s*[epw])", low) or "无线ap" in low or "光ap" in low:
        return "WLAN AP / Optical AP"
    if re.search(r"\b(ac6\d+|ac65\d+|ac68\d+|acu2)", low) or "无线控制器" in low:
        return "WLAN AC"
    if re.search(r"\b(usg\d+|hisec)", low) or "防火墙" in low:
        return "Firewall (USG)"
    if re.search(r"\b(ea5800|ma5800)", low) or "olt" in low:
        return "OLT Chassis"
    if re.search(r"\b(optixstar|onu|ont|p6\d{2}|p8\d{2})", low):
        return "ONU/ONT"
    if re.search(r"\b(nce-|imaster|campusinsight)", low) or "控制器" in low:
        return "Controller (NCE)"
    if MODULAR_CHASSIS_RE.search(text):
        return "Modular Chassis"
    if re.search(r"\b(ar\d{3,4}|netengine)", low) or "路由器" in low:
        return "Router"
    if re.search(r"\b(s57\d+|s67\d+|s38\d+|ce68\d+|ce58\d+|ce88\d+|ce98\d+)", low) or "交换机" in low:
        return "Fixed Switch"
    return "Other/Accessory"


def parse_qty(raw: str) -> float | None:
    cleaned = raw.replace(",", "").strip()
    if not cleaned:
        return None
    try:
        value = float(cleaned)
        # Larger integers cannot be represented exactly by a binary64 number.
        return value if math.isfinite(value) and abs(value) <= 2**53 - 1 else None
    except ValueError:
        return None


def ap_supply_findings(ap_rows: list[BoqRow], switch_rows: list[BoqRow], olt_rows: list[BoqRow]) -> list[AuditFinding]:
    poe_rows = []
    for row in switch_rows:
        label = f"{row.model} {row.desc}"
        if "poe" in label.lower() and not NO_POE_RE.search(label):
            poe_rows.append(row)
    olt_sites = {r.site for r in olt_rows if r.qty is not None and r.qty > 0 and r.qty.is_integer()}
    if not (any(r.site for r in ap_rows) or any(r.site for r in poe_rows) or any(olt_sites)):
        if poe_rows or olt_sites:
            return []
        return [AuditFinding(
            severity="P1",
            dimension="PoE Power",
            title="WLAN APs present without detected PoE switches",
            evidence="No site column values or potential PoE switch/OLT lines identified in scope",
            recommendation="Confirm PoE switches or external injectors and check per-port and total power separately.",
        )]

    poe_sites = {r.site for r in poe_rows if r.qty is not None and r.qty > 0 and r.qty.is_integer()}
    ap_counts: Counter[str] = Counter()
    for row in ap_rows:
        if row.qty is not None and row.qty > 0 and row.qty.is_integer():
            ap_counts[row.site] += int(row.qty)
    findings = []
    for site, count in sorted(ap_counts.items()):
        if site and site in poe_sites:
            continue
        if not site:
            detail = "AP site is unspecified"
        elif site in olt_sites:
            detail = "OLT line found; confirm which APs are optical and how they are powered"
        else:
            detail = "no potential PoE switch or OLT line identified at this site"
        findings.append(AuditFinding(
            severity="P1",
            dimension="PoE Power",
            title="Verify AP power path at this site",
            evidence=f"Site={site or '(unassigned)'}, AP qty={count}: {detail}",
            recommendation="Match APs to their local switch, injector or optical power design. Check per-port and total power with the actual model.",
        ))
    return findings


def compare_ap_design(path: pathlib.Path, rows: list[BoqRow]) -> dict[str, Any]:
    if path.stat().st_size > MAX_FILE_BYTES:
        raise ValueError("AP handoff report exceeds the 32 MiB review limit")
    payload = json.loads(path.read_text(encoding="utf-8-sig"))
    if (not isinstance(payload, dict) or type(payload.get("schema_version")) is not int
            or payload["schema_version"] != 1 or payload.get("status") not in ("READY", "PENDING", "INSUFFICIENT")
            or not isinstance(payload.get("boq_design_counts"), list)
            or not isinstance(payload.get("boq_counts_complete"), bool)):
        raise ValueError("Expected a version 1 WLAN AP handoff report with usable design counts")

    boq_counts: Counter[tuple[str, str]] = Counter()
    unscoped_models = set()
    unknown_model_sites = set()
    incomplete = set()
    for row in rows:
        if row.category != "WLAN AP / Optical AP":
            continue
        if not row.model:
            unknown_model_sites.add(row.site)
            continue
        model = row.model.casefold()
        key = (row.site, model)
        if not row.site:
            unscoped_models.add(model)
        elif row.qty is None or row.qty <= 0 or not row.qty.is_integer():
            incomplete.add(key)
        else:
            boq_counts[key] += int(row.qty)

    comparisons = []
    seen = set()
    for entry in payload["boq_design_counts"]:
        if not isinstance(entry, dict):
            raise ValueError("Invalid AP design count entry")
        site, model, count = entry.get("site"), entry.get("model"), entry.get("design_count")
        if (not isinstance(site, str) or not site.strip() or not isinstance(model, str) or not model.strip()
                or type(count) is not int or count <= 0):
            raise ValueError("AP design counts require a site, model, and positive integer count")
        key = (site.strip(), model.strip().casefold())
        if key in seen:
            raise ValueError("Duplicate site/model in AP design counts")
        seen.add(key)
        quantity = None
        if (key not in boq_counts or key in incomplete or key[1] in unscoped_models
                or key[0] in unknown_model_sites or "" in unknown_model_sites):
            status = "PENDING"
        else:
            quantity = boq_counts[key]
            if not payload["boq_counts_complete"]:
                status = "PENDING"
            else:
                status = "MATCH" if quantity == count else "DIFFERENCE"
        comparisons.append({"site": key[0], "model": model.strip(), "design_count": count,
                            "boq_quantity": quantity, "status": status})
    return {"source_status": payload["status"], "source_counts_complete": payload["boq_counts_complete"],
            "comparisons": comparisons}


def audit_boq(rows: list[BoqRow], scenario: str) -> dict[str, Any]:
    findings: list[AuditFinding] = []
    cat_qty: dict[str, int] = defaultdict(int)
    cat_items: dict[str, list[BoqRow]] = defaultdict(list)
    bom_counter: Counter[str] = Counter()

    for r in rows:
        cat_items[r.category].append(r)
        if r.qty is not None and r.qty > 0 and r.qty.is_integer():
            cat_qty[r.category] += int(r.qty)
        if r.bom:
            bom_counter[r.bom] += 1

        # Data hygiene checks
        if r.qty is None or r.qty <= 0 or not float(r.qty).is_integer():
            findings.append(
                AuditFinding(
                    severity="P1",
                    dimension="Data Hygiene",
                    title="Invalid, zero, negative, or non-integer quantity",
                    evidence=f"{r.sheet} R{r.row_num}: {r.model or r.bom} qty='{r.qty_raw}'",
                    recommendation="Correct quantity to a positive integer before quoting or O3 BOQ import.",
                )
            )
        if not r.bom:
            findings.append(
                AuditFinding(
                    severity="P2",
                    dimension="Data Hygiene",
                    title="Missing Huawei 8-digit BOM / material code",
                    evidence=f"{r.sheet} R{r.row_num}: model='{r.model}'",
                    recommendation="Supplement exact 8-digit Huawei BOM code (verify via Info-Finder / SCT) so eN Master BOQ import matches accurately.",
                )
            )
        elif not BOM_CODE_RE.match(r.bom):
            findings.append(
                AuditFinding(
                    severity="P3",
                    dimension="Data Hygiene",
                    title="Non-standard BOM code format (expected 8-char Huawei BOM)",
                    evidence=f"{r.sheet} R{r.row_num}: bom='{r.bom}' ({r.model})",
                    recommendation="Confirm whether third-party/custom item or verify standard 8-digit Huawei BOM in SCT.",
                )
            )

    for bom, cnt in bom_counter.items():
        if cnt > 1:
            findings.append(
                AuditFinding(
                    severity="P3",
                    dimension="Data Hygiene",
                    title="Duplicate BOM code appears across multiple rows",
                    evidence=f"BOM '{bom}' appears {cnt} times",
                    recommendation="Confirm whether split intentionally by site/building or consolidate duplicate lines.",
                )
            )

    # 1. Modular Chassis completeness
    chassis_qty = cat_qty["Modular Chassis"] + cat_qty["OLT Chassis"]
    if chassis_qty > 0:
        if cat_qty["MPU/Control Board"] < chassis_qty:
            findings.append(
                AuditFinding(
                    severity="P0",
                    dimension="Chassis Completeness",
                    title="Modular chassis/OLT missing Main Control Board (MPU/SRU)",
                    evidence=f"Chassis/OLT qty={int(chassis_qty)}, MPU qty={int(cat_qty['MPU/Control Board'])}",
                    recommendation="Verify whether MPU is bundled in the chassis BOM; otherwise add >= 2 MPUs per chassis for HA.",
                )
            )
        elif cat_qty["MPU/Control Board"] < chassis_qty * 2:
            findings.append(
                AuditFinding(
                    severity="P1",
                    dimension="Chassis Redundancy",
                    title="Modular chassis/OLT lacks dual-MPU (1+1) redundancy",
                    evidence=f"Chassis/OLT qty={int(chassis_qty)}, MPU qty={int(cat_qty['MPU/Control Board'])}",
                    recommendation="Add redundant standby MPU per modular chassis (especially for core switches and OLTs).",
                )
            )
        if cat_qty["Power Module"] < chassis_qty * 2:
            findings.append(
                AuditFinding(
                    severity="P1",
                    dimension="Power Redundancy",
                    title="Modular chassis/OLT power modules fewer than 2 per chassis",
                    evidence=f"Chassis/OLT qty={int(chassis_qty)}, Power Module qty={int(cat_qty['Power Module'])}",
                    recommendation="Verify bundled PSU count via Info-Finder Hardware Configuration Tool; ensure N+1 or 1+1 power redundancy.",
                )
            )
        if cat_qty["Fan Tray"] == 0:
            findings.append(
                AuditFinding(
                    severity="P2",
                    dimension="Chassis Completeness",
                    title="No explicit Fan Tray line found for modular chassis",
                    evidence=f"Chassis/OLT qty={int(chassis_qty)}, Fan Tray qty=0",
                    recommendation="Confirm in Info-Finder / SCT whether fan trays are pre-installed in the chassis assembly BOM.",
                )
            )
        if cat_qty["LPU/Service Board"] == 0:
            findings.append(
                AuditFinding(
                    severity="P0",
                    dimension="Chassis Completeness",
                    title="Modular chassis/OLT has zero LPU / PON service boards",
                    evidence=f"Chassis/OLT qty={int(chassis_qty)}, LPU/Service Board qty=0",
                    recommendation="Add required line cards / PON service boards; missing subcards break eN Master rack layout & cabling.",
                )
            )

    # 2. Optics speed breakdown & parity
    optics_speeds: Counter[str] = Counter()
    for r in cat_items["Optics/Cable"]:
        txt = f"{r.model} {r.desc}".upper()
        speed = "OTHER"
        for sp in ("400G", "200G", "100G", "40G", "25G", "10G", "GE", "1000M"):
            if sp in txt:
                speed = sp
                break
        if r.qty is not None and r.qty > 0 and r.qty.is_integer():
            optics_speeds[speed] += int(r.qty)
            if "sfp" in txt.lower() or "qsfp" in txt.lower() or "光模块" in txt:
                if int(r.qty) % 2 != 0:
                    findings.append(
                        AuditFinding(
                            severity="P2",
                            dimension="Optics Pairing",
                            title="Odd quantity of optical transceivers (check peer-end matching)",
                            evidence=f"{r.sheet} R{r.row_num}: {r.model or r.bom} qty={int(r.qty)}",
                            recommendation="Verify whether the peer device already has a transceiver or if a single BiDi/spare module is intended.",
                        )
                    )

    # 3. WLAN AP / AC / License & PoE check
    ap_qty = cat_qty["WLAN AP / Optical AP"]
    if ap_qty > 0:
        has_ap_lic = any(
            any(k in f"{r.model} {r.desc}".lower() for k in ("ap", "wlan", "无线", "nce"))
            for r in cat_items["License/Subscription"]
        )
        if not has_ap_lic:
            findings.append(
                AuditFinding(
                    severity="P0",
                    dimension="License Completeness",
                    title="WLAN APs present without explicit AP management License",
                    evidence=f"AP qty={int(ap_qty)}, matching AP License lines=0",
                    recommendation="Verify AC/NCE built-in AP capacity or add Huawei AP Resource RTU Licenses (check via Info-Finder License Query).",
                )
            )
        findings.extend(ap_supply_findings(cat_items["WLAN AP / Optical AP"], cat_items["Fixed Switch"],
                                           cat_items["OLT Chassis"]))

    # 4. USG Firewall HA & security subscriptions
    fw_qty = cat_qty["Firewall (USG)"]
    if fw_qty > 0:
        if fw_qty == 1:
            findings.append(
                AuditFinding(
                    severity="P1",
                    dimension="HA Redundancy",
                    title="Single USG Firewall configured (single point of failure; eN Master campus/DCN lacks single-FW mode)",
                    evidence=f"Firewall qty=1 ({cat_items['Firewall (USG)'][0].model})",
                    recommendation="Confirm if single-node perimeter is intentional; for HA add a second identical USG unit + HRP heartbeat optics.",
                )
            )
        has_fw_sub = any(
            any(k in f"{r.model} {r.desc}".lower() for k in ("ips", "av", "url", "特征", "威胁", "病毒", "入侵", "usg", "sec"))
            for r in cat_items["License/Subscription"]
        )
        if not has_fw_sub:
            findings.append(
                AuditFinding(
                    severity="P1",
                    dimension="License Completeness",
                    title="USG Firewall present without IPS/AV/URL threat signature subscription",
                    evidence=f"Firewall qty={int(fw_qty)}, matching security subscription lines=0",
                    recommendation="Confirm whether customer requires IPS/AV/URL/Sandbox signature updates (1Y/3Y/5Y) in SCT.",
                )
            )

    # 5. FTTO / OLT completeness
    if cat_qty["OLT Chassis"] > 0:
        if cat_qty["Optical Splitter"] == 0:
            findings.append(
                AuditFinding(
                    severity="P1",
                    dimension="FTTO Completeness",
                    title="OLT present without Optical Splitter lines in BOQ",
                    evidence=f"OLT qty={int(cat_qty['OLT Chassis'])}, Optical Splitter qty=0",
                    recommendation="Confirm whether splitters are sourced separately or missing from the FTTO BOQ.",
                )
            )
        if cat_qty["ONU/ONT"] == 0 and cat_qty["WLAN AP / Optical AP"] == 0:
            findings.append(
                AuditFinding(
                    severity="P1",
                    dimension="FTTO Completeness",
                    title="OLT present without ONU/ONT or Optical AP terminals",
                    evidence=f"OLT qty={int(cat_qty['OLT Chassis'])}, ONU/Optical AP qty=0",
                    recommendation="Confirm terminal ONU/Optical AP BOMs and PON optical link budget.",
                )
            )

    # 6. Build verification queue for huawei-datacom-advisor
    hardware_models = sorted(
        {
            r.model or r.bom
            for r in rows
            if r.category in ("Modular Chassis", "OLT Chassis", "Fixed Switch", "Router", "Firewall (USG)", "WLAN AC", "WLAN AP / Optical AP")
            and (r.model or r.bom)
        }
    )
    optical_boms = sorted({f"{r.bom} ({r.model})" if r.bom and r.model else (r.bom or r.model) for r in cat_items["Optics/Cable"] if r.bom or r.model})

    sev_rank = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
    findings.sort(key=lambda f: (sev_rank.get(f.severity, 9), f.dimension, f.title))
    counts = {s: sum(1 for f in findings if f.severity == s) for s in ("P0", "P1", "P2", "P3")}
    verdict = "BLOCKED" if counts["P0"] > 0 else ("NEEDS_SUPPLEMENT" if counts["P1"] > 0 else "READY_FOR_INFOFINDER_CHECK")

    return {
        "scenario": scenario,
        "verdict": verdict,
        "total_rows": len(rows),
        "counts": counts,
        "category_summary": {k: int(v) for k, v in sorted(cat_qty.items()) if v > 0},
        "optics_speeds": dict(optics_speeds),
        "findings": [asdict(f) for f in findings],
        "advisor_verification_queue": {
            "hardware_power_heat_eox_models": hardware_models,
            "optical_transceiver_compat_items": optical_boms,
            "check_poe_calculator": ap_qty > 0,
            "check_ac_ap_mapping": ap_qty > 0 and cat_qty["WLAN AC"] > 0,
        },
    }


def markdown_value(value: str) -> str:
    # Keep customer-provided text inside one code span, including backticks.
    text = " ".join(value.splitlines()).replace("|", "\\|")
    fence = "`" * (max((len(m) for m in re.findall(r"`+", text)), default=0) + 1)
    return f"{fence} {text} {fence}"


def render_markdown(res: dict[str, Any], source_name: str) -> str:
    c = res["counts"]
    out = [
        "# 华为网络 BOQ 配单结构化自动审计报告",
        "",
        f"- **输入配单**：{markdown_value(source_name)} | **有效物料行数**：`{res['total_rows']}` | **初审结论**：**{res['verdict']}**",
        f"- **风险汇总**：🔴 P0 `{c['P0']}` | 🟠 P1 `{c['P1']}` | 🟡 P2 `{c['P2']}` | 🔵 P3 `{c['P3']}`",
        "",
        "## 1. 物料分类数量统计",
        "| 物料分类 | 汇总数量 |",
        "| --- | --- |",
    ]
    for cat, qty in res["category_summary"].items():
        out.append(f"| {cat} | {qty} |")
    if res["optics_speeds"]:
        out.append("")
        out.append("- **光模块/线缆速率分布**：" + ", ".join(f"`{k}`×{v}" for k, v in sorted(res["optics_speeds"].items())))
    out.append("")

    out.append("## 2. 结构完整性与合规发现")
    if not res["findings"]:
        out.append("- 未检出结构性漏配或数据格式异常。\n")
    else:
        out.append("| 级别 | 维度 | 问题 | 证据 | 核查与补配建议 |")
        out.append("| --- | --- | --- | --- | --- |")
        for f in res["findings"]:
            ev = markdown_value(f["evidence"])
            rec = f["recommendation"].replace("|", "\\|")
            out.append(f"| **{f['severity']}** | {f['dimension']} | {f['title']} | {ev} | {rec} |")
        out.append("")

    q = res["advisor_verification_queue"]
    out.append("## 3. `huawei-datacom-advisor` 官方真值核验队列（Phase 2 必查）")
    out.append("- **硬件功耗/重量/散热 & EOM/EOS 待查型号**：" + (", ".join(map(markdown_value, q["hardware_power_heat_eox_models"])) or "无"))
    out.append("- **光模块兼容与传输距离待查项**：" + (", ".join(map(markdown_value, q["optical_transceiver_compat_items"])) or "无"))
    out.append(f"- **PoE 功率预算实查**：`{'需要' if q['check_poe_calculator'] else '不涉及'}` | **AC-AP 配套版本核查**：`{'需要' if q['check_ac_ap_mapping'] else '不涉及'}`")
    out.append("")
    if "ap_design_comparison" in res:
        comparison = res["ap_design_comparison"]
        out.extend(["## 4. WLAN 设计数量对照", "", f"- **交接表状态** `{comparison['source_status']}`",
                    "- 数量差异需结合利旧、备件及采购范围复核。"])
        if not comparison["source_counts_complete"]:
            out.append("- AP 设计数量仍有待补项。")
        out.append("")
        if not comparison["comparisons"]:
            out.append("没有可按站点和型号核对的 AP 设计数量。")
        else:
            out.extend(["| 站点 | 型号 | 设计数量 | BOQ 数量 | 对照结果 |", "| --- | --- | ---: | ---: | --- |"])
            for item in comparison["comparisons"]:
                site, model = map(markdown_value, (item["site"], item["model"]))
                quantity = item["boq_quantity"] if item["boq_quantity"] is not None else "待核对"
                out.append(f"| {site} | {model} | {item['design_count']} | {quantity} | `{item['status']}` |")
        out.append("")
    return "\n".join(out)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="Parse and audit Huawei BOQ (.xlsx/.csv) for completeness, redundancy, optics, and license gaps."
    )
    parser.add_argument("path", help="Path to Huawei BOQ .xlsx or .csv file.")
    parser.add_argument("--sheet", help="Optional Excel worksheet name to inspect (default: all matching sheets).")
    parser.add_argument("--scenario", default="auto", help="Scenario hint (auto|campus|dcn|ftto|sdwan|security).")
    parser.add_argument("--ap-handoff", type=pathlib.Path, help="Optional JSON report from WLAN ap_handoff.py for site/model count comparison.")
    parser.add_argument("--json", action="store_true", help="Output JSON instead of Markdown.")
    parser.add_argument("-o", "--output", help="Optional output file path.")
    args = parser.parse_args(argv[1:])

    src = pathlib.Path(args.path).expanduser().resolve()
    if not src.is_file():
        print(f"[ERROR] File not found: {src}", file=sys.stderr)
        return 1

    try:
        if src.suffix.lower() not in {".xlsx", ".csv"} or src.stat().st_size > MAX_FILE_BYTES:
            raise ValueError("Expected a .xlsx or UTF-8 .csv of up to 32 MiB")
        sheets = read_xlsx_sheets(src, args.sheet) if src.suffix.lower() == ".xlsx" else read_csv_file(src)
    except Exception as exc:  # noqa: BLE001
        print(f"[ERROR] Failed to read BOQ file: {exc}", file=sys.stderr)
        return 1

    boq_rows: list[BoqRow] = []
    for sh_name, raw_rows in sheets.items():
        detected = detect_header_and_map(raw_rows)
        if not detected:
            continue
        hdr_idx, cmap = detected
        for offset, row in raw_rows[hdr_idx + 1 :]:
            def get_col(k: str) -> str:
                i = cmap.get(k)
                return row[i].strip() if i is not None and i < len(row) else ""

            bom = get_col("bom")
            model = get_col("model")
            desc = get_col("desc")
            qty_raw = get_col("qty")
            site = get_col("site")
            if not any((bom, model, desc)):
                continue
            low_summary = f"{bom} {model} {desc}".lower()
            if any(w in low_summary for w in ("total", "合计", "小计", "总计")) and not bom:
                continue
            cat = classify_item(bom, model, desc)
            boq_rows.append(BoqRow(offset, sh_name, bom, model, desc, qty_raw, parse_qty(qty_raw), site, cat))

    if not boq_rows:
        print("[ERROR] No recognizable BOQ table (with Qty + Model/BOM/Description columns) found.", file=sys.stderr)
        return 1

    res = audit_boq(boq_rows, args.scenario)
    if args.ap_handoff:
        try:
            res["ap_design_comparison"] = compare_ap_design(args.ap_handoff.expanduser(), boq_rows)
        except (OSError, ValueError) as exc:
            print(f"[ERROR] Failed to read AP handoff report: {exc}", file=sys.stderr)
            return 1
    rendered = json.dumps(res, ensure_ascii=False, indent=2) if args.json else render_markdown(res, src.name)

    if args.output:
        out_path = pathlib.Path(args.output).expanduser()
        try:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            with out_path.open("x", encoding="utf-8") as output:
                output.write(rendered)
        except OSError as exc:
            print(f"[ERROR] Cannot create new output: {exc}", file=sys.stderr)
            return 1
        print(f"Wrote BOQ audit report to {out_path}", file=sys.stderr)
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main(sys.argv))
