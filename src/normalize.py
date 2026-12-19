"""Normalization utilities for parameters, values, units, dates, IDs, and products."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Dict, Optional, Tuple

# Known canonical parameter aliases (lowercased, punctuation-stripped -> canonical name)
PARAMETER_ALIASES: Dict[str, str] = {
    # Metadata
    "batch id": "batch_id",
    "batch no": "batch_id",
    "batch number": "batch_id",
    "batch code": "batch_id",
    "collection batch": "batch_id",
    "milk collection id": "batch_id",
    "lot id": "batch_id",
    "lot no": "batch_id",
    "supplier id": "supplier_id",
    "vendor id": "supplier_id",
    "supplier code": "supplier_id",
    "centre id": "supplier_id",
    "supplier name": "supplier_name",
    "supplier": "supplier_name",
    "collection centre": "supplier_name",
    "collection center": "supplier_name",
    "source centre": "supplier_name",
    "source center": "supplier_name",
    "source": "supplier_name",
    "product": "product",
    "product name": "product",
    "item": "product",
    "milk type": "product",
    "sample type": "product",
    "test date": "record_date",
    "sample date": "record_date",
    "received date": "record_date",
    "date": "record_date",
    "cleaning date": "record_date",
    "collection date": "record_date",
    "timestamp": "timestamp",
    "date time": "timestamp",
    "log time": "timestamp",
    "lab": "lab_name",
    "lab name": "lab_name",
    "laboratory": "lab_name",
    "analyst": "analyst",
    "facility": "facility",
    "equipment": "facility",
    "tank": "storage_unit",
    "storage unit": "storage_unit",
    "cold room": "storage_unit",
    "chiller unit": "storage_unit",
    "certificate no": "certificate_no",
    "reference no": "certificate_no",
    "license no": "certificate_no",
    "fssai ref": "certificate_no",
    "valid until": "valid_until",
    "valid upto": "valid_until",
    "expiry date": "valid_until",
    "expiry": "valid_until",
    "certificate status": "certificate_status",
    "license status": "certificate_status",
    "supplier status": "certificate_status",
    "approval status": "certificate_status",
    "dispatch status": "certificate_status",
    # Lab tests
    "antibiotic residue": "antibiotic_residue",
    "antibiotic residue screen": "antibiotic_residue",
    "antibiotic": "antibiotic_residue",
    "antibiotics": "antibiotic_residue",
    "beta lactam": "antibiotic_residue",
    "drug residue": "antibiotic_residue",
    "lactams": "beta_lactams",
    "beta lactams": "beta_lactams",
    "tetracyclines": "tetracyclines",
    "streptomycin": "streptomycin",
    "chloramphenicol": "chloramphenicol",
    "sulphonamides": "sulphonamides",
    "sulfonamides": "sulphonamides",
    "estriol": "estriol",
    "estradiol": "estradiol",
    "neutralizers": "neutralizers",
    "urea": "urea",
    "salt": "salt",
    "sugar": "sugar",
    "starch": "starch",
    "pond water": "pond_water",
    "glucose": "glucose",
    "hydrogen peroxide": "hydrogen_peroxide",
    "formalin": "formalin",
    "salicylic acid": "salicylic_acid",
    "chlorine": "chlorine",
    "boric acid": "boric_acid",
    "maltodextrin": "maltodextrin",
    "br reading": "br_reading",
    "organoleptic test": "organoleptic_test",
    "exp": "expiry_date",
    "adulteration": "adulteration_test",
    "adulteration test": "adulteration_test",
    "adulteration screen": "adulteration_test",
    "adulteration panel": "adulteration_test",
    "fat": "fat_pct",
    "fat pct": "fat_pct",
    "fat percentage": "fat_pct",
    "milk fat": "fat_pct",
    "butterfat": "fat_pct",
    "snf": "snf_pct",
    "snf pct": "snf_pct",
    "solids not fat": "snf_pct",
    "solid not fat": "snf_pct",
    "ph": "ph",
    "ph value": "ph",
    "milk ph": "ph",
    "acidity": "acidity_pct",
    "titratable acidity": "acidity_pct",
    "acidity la": "acidity_pct",
    "total bacterial count": "total_bacterial_count",
    "bacterial count": "total_bacterial_count",
    "standard plate count": "total_bacterial_count",
    "spc": "total_bacterial_count",
    "tbc": "total_bacterial_count",
    "tpc": "total_bacterial_count",
    "coliform": "coliform_count",
    "coliform count": "coliform_count",
    "coliforms": "coliform_count",
    "mbrt": "mbrt_hours",
    "mbrt time": "mbrt_hours",
    "clr": "clr",
    # Collection / cold storage
    "temperature": "temperature_c",
    "temp": "temperature_c",
    "temp c": "temperature_c",
    "reception temp": "collection_temp_c",
    "reception temperature": "collection_temp_c",
    "milk temperature": "collection_temp_c",
    "collection temp": "collection_temp_c",
    "collection temperature": "collection_temp_c",
    "storage temp": "storage_temp_c",
    "storage temperature": "storage_temp_c",
    "chiller temp": "storage_temp_c",
    "cold storage temp": "storage_temp_c",
    "room temp": "storage_temp_c",
    "acceptance": "acceptance_status",
    "acceptance status": "acceptance_status",
    "acceptance indicator": "acceptance_status",
    "reception status": "acceptance_status",
    "alarm": "alarm_status",
    "alarm status": "alarm_status",
    "alert": "alarm_status",
    "alert status": "alarm_status",
    "coverage hours": "log_coverage_hours",
    "log coverage": "log_coverage_hours",
    "log coverage hours": "log_coverage_hours",
    # Cleaning
    "cleaning status": "cleaning_status",
    "sanitation status": "cleaning_status",
    "cip status": "cleaning_status",
    "completion status": "cleaning_status",
    "status": "generic_status",
    "operator": "operator_signoff",
    "operator sign off": "operator_signoff",
    "operator signoff": "operator_signoff",
    "sign off": "operator_signoff",
    "signoff": "operator_signoff",
    "signed by": "operator_signoff",
    "verified by": "operator_signoff",
    "checklist": "checklist_status",
    "sanitizer verified": "sanitizer_verified",
}

SUPPLIER_NAME_MAP: Dict[str, Tuple[str, str]] = {
    "green valley": ("SUP-A", "Green Valley Collection Centre (SYNTHETIC)"),
    "sup-a": ("SUP-A", "Green Valley Collection Centre (SYNTHETIC)"),
    "sup a": ("SUP-A", "Green Valley Collection Centre (SYNTHETIC)"),
    "deccan chilling": ("SUP-B", "Deccan Chilling Unit (SYNTHETIC)"),
    "sup-b": ("SUP-B", "Deccan Chilling Unit (SYNTHETIC)"),
    "sup b": ("SUP-B", "Deccan Chilling Unit (SYNTHETIC)"),
    "sahyadri": ("SUP-C", "Sahyadri Cooperative (SYNTHETIC)"),
    "sup-c": ("SUP-C", "Sahyadri Cooperative (SYNTHETIC)"),
    "sup c": ("SUP-C", "Sahyadri Cooperative (SYNTHETIC)"),
}

PRODUCT_ALIASES: Dict[str, str] = {
    "fresh whole milk": "Fresh Whole Milk",
    "whole milk": "Fresh Whole Milk",
    "cow milk": "Fresh Whole Milk",
    "toned milk": "Toned Milk",
    "double toned milk": "Double Toned Milk",
    "skimmed milk": "Skimmed Milk",
    "skim milk": "Skimmed Milk",
    "full cream milk": "Full Cream Milk",
    "full cream": "Full Cream Milk",
    "buffalo milk": "Buffalo Milk",
    "curd": "Curd / Set Dahi",
    "set dahi": "Curd / Set Dahi",
    "curd set dahi": "Curd / Set Dahi",
    "dahi": "Curd / Set Dahi",
    "ghee": "Ghee",
    "cow ghee": "Ghee",
    "buffalo ghee": "Ghee",
    "desi ghee": "Ghee",
    "butter": "Butter",
    "white butter": "Butter",
    "paneer": "Paneer",
    "buttermilk": "Buttermilk",
    "chaas": "Buttermilk",
    "lassi": "Lassi",
    "flavoured milk": "Flavoured Milk",
    "flavored milk": "Flavoured Milk",
}

UNIT_CANONICAL: Dict[str, str] = {
    "%": "%",
    "pct": "%",
    "percent": "%",
    "%la": "%LA",
    "% la": "%LA",
    "c": "C",
    "°c": "C",
    "deg c": "C",
    "degc": "C",
    "celsius": "C",
    "f": "F",
    "°f": "F",
    "cfu/ml": "CFU/mL",
    "cfu/m l": "CFU/mL",
    "cfu": "CFU/mL",
    "ph": "pH",
    "hr": "hours",
    "hrs": "hours",
    "hour": "hours",
    "hours": "hours",
    "h": "hours",
}

NEGATIVE_TERMS = {"neg", "negative", "absent", "not detected", "nd", "none detected", "nil", "pass"}
POSITIVE_TERMS = {"pos", "positive", "detected", "present", "fail", "reactive"}


def _clean_key(raw: str) -> str:
    txt = raw.lower().strip()
    txt = re.sub(r"\([^)]*\)", " ", txt)
    txt = re.sub(r"[^a-z0-9]+", " ", txt)
    return re.sub(r"\s+", " ", txt).strip()


def normalize_parameter(raw_label: str, doc_type: str = "unknown") -> str:
    """Map raw field/test label to canonical parameter name."""
    key = _clean_key(raw_label)
    if key in PARAMETER_ALIASES:
        canonical = PARAMETER_ALIASES[key]
    else:
        canonical = ""
        # Substring fallback for messy OCR / decorated labels
        for alias, target in sorted(PARAMETER_ALIASES.items(), key=lambda x: len(x[0]), reverse=True):
            if alias in key and len(alias) >= 3:
                canonical = target
                break
        if not canonical:
            canonical = key.replace(" ", "_") or "unknown_field"

    if canonical == "temperature_c":
        if doc_type == "collection_reading":
            return "collection_temp_c"
        if doc_type == "cold_storage_log":
            return "storage_temp_c"
    if canonical == "generic_status":
        if doc_type == "cleaning_log":
            return "cleaning_status"
        if doc_type == "collection_reading":
            return "acceptance_status"
        if doc_type == "cold_storage_log":
            return "alarm_status"
        if doc_type == "supplier_doc":
            return "certificate_status"
    return canonical


def normalize_batch_id(raw: Optional[str]) -> Optional[str]:
    """Normalize Batch ID like 'bg 2026 001', 'Batch #B-101', 'LOT 42' -> canonical uppercase ID."""
    if not raw:
        return None
    text = str(raw).strip().upper()
    # Canonical BG-YYYY-NNN format
    m = re.search(r"\b(BG)[\s\-_/]?(\d{4})[\s\-_/]?(\d{2,4})\b", text)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    # Explicit keyword prefix: "Batch ID: B-101", "Batch #2026-05", "Lot 42"
    m_kw = re.search(
        r"\b(?:BATCH|LOT|COLLECTION|SAMPLE)(?:\s*(?:ID|NO|CODE|#))?[\s:#=\-_/]+([A-Z]{0,5}[\-_]?\d{2,4}(?:[\-_]\d{1,4})?)\b",
        text,
    )
    if m_kw:
        tok = re.sub(r"[\s_/]+", "-", m_kw.group(1).strip("-_ "))
        if re.search(r"\d", tok) and len(tok) >= 2:
            if tok.isdigit():
                return f"BATCH-{tok}"
            return tok
    # Standard hyphenated codes: ABC-2026-001, B-101, MC-042, MILK-12
    m2 = re.search(r"\b([A-Z]{1,5}-\d{2,4}(?:-\d{1,5})?)\b", text)
    if m2 and not re.match(r"^(SUP|CERT|REF|TEL|PH|ID|NO)-", m2.group(1)):
        return m2.group(1)
    # Compact alphanumeric codes like B101, MC2026, LOT42, OR digit-leading real CoA codes like 1ABT352!
    m3 = re.search(r"\b([A-Z]{1,4}\d{3,8})\b", text)
    if m3 and not re.match(r"^(ISO|FSSAI|CFU|PH|SNF|CLR|TMP|LAB|DOC|CLD|CLN|COL|SUP|LNK|EXT|RPT)\d*$", m3.group(1)):
        return m3.group(1)
    # Mixed digit+letters+digits codes (e.g. Sid's Farm real Batch No: 1ABT352, 2XY104)
    m4 = re.search(r"\b(\d{1,3}[A-Z]{2,5}\d{2,6})\b", text)
    if m4:
        return m4.group(1)
    return None


def normalize_supplier_id(raw: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
    """Return (supplier_id, supplier_name) if recognizable."""
    if not raw:
        return None, None
    text = str(raw).strip()
    low = text.lower()
    # Explicit SUP-X pattern
    m = re.search(r"\b(SUP)[\s\-_]?([A-Z0-9]{1,4})\b", text.upper())
    if m:
        sid = f"{m.group(1)}-{m.group(2)}"
        known = SUPPLIER_NAME_MAP.get(sid.lower())
        if known:
            return known
        return sid, text
    # Known synthetic supplier names
    for token, (sid, sname) in SUPPLIER_NAME_MAP.items():
        if token in low:
            return sid, sname
    return None, text if len(text) >= 3 else None


def normalize_product(raw: Optional[str]) -> Optional[str]:
    if not raw:
        return None
    key = _clean_key(str(raw))
    if key in PRODUCT_ALIASES:
        return PRODUCT_ALIASES[key]
    for alias, canon in PRODUCT_ALIASES.items():
        if alias in key:
            return canon
    return str(raw).strip()


def normalize_date(raw: Optional[str]) -> Optional[str]:
    if not raw:
        return None
    text = str(raw).strip()
    # Remove trailing time for pure date parsing if needed
    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d",
        "%d/%m/%Y %H:%M:%S",
        "%d/%m/%Y %H:%M",
        "%d/%m/%Y",
        "%d/%m/%y",
        "%d-%m-%Y %H:%M",
        "%d-%m-%Y",
        "%d-%m-%y",
        "%d %b %Y",
        "%d %B %Y",
        "%Y/%m/%d",
    ]
    clean = re.sub(r"\s+", " ", text)
    for fmt in formats:
        try:
            dt = datetime.strptime(clean, fmt)
            return dt.strftime("%Y-%m-%d %H:%M") if "H" in fmt else dt.strftime("%Y-%m-%d")
        except ValueError:
            continue
    # Regex extract ISO-like or DMY date inside longer text
    m = re.search(r"(\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2})?)", clean)
    if m:
        return m.group(1).replace("T", " ")
    m2 = re.search(r"(\d{2}[/\-]\d{2}[/\-]\d{4})", clean)
    if m2:
        token = m2.group(1).replace("-", "/")
        try:
            return datetime.strptime(token, "%d/%m/%Y").strftime("%Y-%m-%d")
        except ValueError:
            pass
    return None


def parse_datetime_obj(raw: Optional[str]) -> Optional[datetime]:
    norm = normalize_date(raw)
    if not norm:
        return None
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(norm, fmt)
        except ValueError:
            continue
    return None


def normalize_unit(raw_unit: Optional[str], parameter: str = "") -> str:
    if raw_unit:
        u = str(raw_unit).strip().lower().replace("℃", "°c")
        if u in UNIT_CANONICAL:
            return UNIT_CANONICAL[u]
        for k, v in UNIT_CANONICAL.items():
            if u == k:
                return v
        return str(raw_unit).strip()
    defaults = {
        "fat_pct": "%",
        "snf_pct": "%",
        "acidity_pct": "%LA",
        "ph": "pH",
        "storage_temp_c": "C",
        "collection_temp_c": "C",
        "total_bacterial_count": "CFU/mL",
        "coliform_count": "CFU/mL",
        "mbrt_hours": "hours",
        "log_coverage_hours": "hours",
        "moisture_pct": "%",
        "ffa_pct": "%",
        "rm_value": "RM",
        "peroxide_value": "meq/kg",
        "br_reading": "deg",
        "yeast_mold_count": "CFU/mL",
    }
    return defaults.get(parameter, "")


def normalize_value(
    raw_value: str, parameter: str = "", raw_unit: str = ""
) -> Tuple[str, Optional[float], str]:
    """Return (normalized_value_str, numeric_value_or_None, canonical_unit)."""
    text = str(raw_value or "").strip()
    low = text.lower()
    unit = normalize_unit(raw_unit, parameter)

    if not text:
        return "", None, unit

    # Handle qualitative food safety tests
    if parameter in ("antibiotic_residue", "adulteration_test"):
        if any(t == low or re.search(rf"\b{re.escape(t)}\b", low) for t in ("negative", "not detected", "absent", "neg", "nil", "nd")):
            return "Negative", None, "qualitative"
        if any(t == low or re.search(rf"\b{re.escape(t)}\b", low) for t in ("positive", "detected", "present", "pos", "reactive")):
            return "Positive", None, "qualitative"
        return text, None, "qualitative"

    # Handle status fields
    if parameter == "cleaning_status":
        if any(w in low for w in ("incomplete", "not done", "pending", "failed", "overdue", "missed")):
            return "Incomplete", None, "status"
        if any(w in low for w in ("completed", "complete", "done", "verified", "compliant", "passed", "pass")):
            return "Completed", None, "status"
        return text, None, "status"

    if parameter == "acceptance_status":
        if any(w in low for w in ("reject", "hold", "fail", "non-compliant")):
            return "Rejected", None, "status"
        if any(w in low for w in ("accept", "compliant", "pass", "ok", "approved")):
            return "Accepted", None, "status"
        return text, None, "status"

    if parameter == "alarm_status":
        if any(w in low for w in ("active", "alarm triggered", "high temp", "excursion", "alert", "breach", "warning")) and "no alarm" not in low:
            return "Alarm", None, "status"
        if any(w in low for w in ("no alarm", "normal", "ok", "none", "clear")):
            return "Normal", None, "status"
        return text, None, "status"

    if parameter == "certificate_status":
        if any(w in low for w in ("expired", "invalid", "revoked", "suspended")):
            return "Expired", None, "status"
        if any(w in low for w in ("valid", "active", "compliant", "approved")):
            return "Valid", None, "status"
        return text, None, "status"

    if parameter in ("record_date", "valid_until", "timestamp"):
        dt = normalize_date(text)
        return (dt if dt else text), None, ("date" if parameter != "timestamp" else "datetime")

    if parameter == "batch_id":
        bid = normalize_batch_id(text)
        return (bid if bid else text), None, ""

    if parameter == "supplier_id":
        sid, _ = normalize_supplier_id(text)
        return (sid if sid else text), None, ""

    if parameter == "product":
        prod = normalize_product(text)
        return (prod if prod else text), None, ""

    # Numeric extraction (handles commas, spaces, units attached like '3.8%', '8.6°C', '1,80,000 CFU/mL')
    if parameter in (
        "fat_pct",
        "snf_pct",
        "ph",
        "acidity_pct",
        "total_bacterial_count",
        "coliform_count",
        "mbrt_hours",
        "storage_temp_c",
        "collection_temp_c",
        "log_coverage_hours",
        "clr",
        "moisture_pct",
        "ffa_pct",
        "rm_value",
        "peroxide_value",
        "br_reading",
        "yeast_mold_count",
    ):
        num_match = re.search(r"[-+]?\d[\d,]*(?:\.\d+)?", text.replace("°", " "))
        if num_match:
            num_str = num_match.group(0).replace(",", "")
            try:
                val = float(num_str)
            except ValueError:
                return text, None, unit
            # Fahrenheit to Celsius conversion if explicitly marked °F / F
            if parameter in ("storage_temp_c", "collection_temp_c") and (
                re.search(r"°\s*f\b|\bf\b|fahrenheit", low) or unit == "F"
            ):
                val = round((val - 32.0) * 5.0 / 9.0, 2)
                unit = "C"
            if parameter in ("storage_temp_c", "collection_temp_c"):
                unit = "C"
            formatted = str(int(val)) if val.is_integer() and parameter in ("total_bacterial_count", "coliform_count") else f"{val:g}"
            return formatted, val, unit
        return text, None, unit

    return text, None, unit

