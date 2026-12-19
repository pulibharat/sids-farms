"""Smart splitter for combined / unstructured multi-batch data.

Splits joint Excel/CSV tables, multi-batch PDFs, OCR scans, and free-form pasted text
into individual batch-linked DocumentRecords & ExtractedRecords while ALWAYS preserving
the original combined file and exact source locations (page / line / cell reference).
"""

from __future__ import annotations

import csv
import re
import uuid
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import openpyxl
from openpyxl.utils import get_column_letter

from src.config_loader import BatchGuardConfig
from src.models import (
    DocumentRecord,
    DocumentType,
    ExtractedRecord,
    ExtractionStatus,
)
from src.normalize import (
    normalize_batch_id,
    normalize_date,
    normalize_parameter,
    normalize_product,
    normalize_supplier_id,
    normalize_value,
    parse_datetime_obj,
)

# Regex patterns for extracting structured values out of completely unstructured prose
PROSE_PATTERNS: List[Tuple[str, str, str]] = [
    # (parameter, regex with capture group 1 = raw value, default_unit)
    ("antibiotic_residue", r"antibiotics?(?:\s+residue|\s+test|\s+screen)?\s*(?:is|was|came back|result|[:=\-])?\s*(negative|positive|not\s+detected|detected|absent|present|neg|pos|nd)\b", "qualitative"),
    ("adulteration_test", r"adulteration(?:\s+test|\s+screen|\s+panel)?\s*(?:is|was|came back|result|[:=\-])?\s*(negative|positive|not\s+detected|detected|absent|present|neg|pos|nd)\b", "qualitative"),
    ("fat_pct", r"\b(?:milk\s+)?fat(?:\s+content|\s+level|\s*%)?\s*(?:is|was|at|of|[:=\-])?\s*([0-9]+(?:\.[0-9]+)?)\s*%?", "%"),
    ("snf_pct", r"\b(?:snf|solids[\-\s]*not[\-\s]*fat)(?:\s*%)?\s*(?:is|was|at|of|[:=\-])?\s*([0-9]+(?:\.[0-9]+)?)\s*%?", "%"),
    ("ph", r"\bph(?:\s+value|\s+level)?\s*(?:is|was|at|of|[:=\-])?\s*([0-9]+(?:\.[0-9]+)?)\b", "pH"),
    ("acidity_pct", r"(?:titratable\s+)?acidity\s*(?:is|was|at|[:=\-])?\s*(0?\.[0-9]+)\s*(?:%\s*la|%)?", "%LA"),
    ("total_bacterial_count", r"(?:total\s+bacterial\s+count|bacterial\s+count|spc|tbc|tpc)\s*(?:is|was|at|of|[:=\-])?\s*([0-9][0-9,]*(?:\.[0-9]+)?)", "CFU/mL"),
    ("coliform_count", r"coliforms?(?:\s+count)?\s*(?:is|was|at|of|[:=\-])?\s*([0-9][0-9,]*)", "CFU/mL"),
    ("mbrt_hours", r"\bmbrt\s*(?:is|was|[:=\-])?\s*([0-9]+(?:\.[0-9]+)?)\s*(?:hrs?|hours?|h)?", "hours"),
    ("storage_temp_c", r"(?:cold[\-\s]*storage|cold[\-\s]*room|storage|chiller)(?:\s+temp(?:erature)?)?\s*(?:is|was|at|hit|spiked\s+to|reached|logged|[:=\-])?\s*([-+]?[0-9]+(?:\.[0-9]+)?)\s*(?:°\s*[cf]|deg\s*[cf]|[cf]\b)?", "C"),
    ("collection_temp_c", r"(?:reception|collection|arrival|milk)\s+temp(?:erature)?\s*(?:is|was|at|[:=\-])?\s*([-+]?[0-9]+(?:\.[0-9]+)?)\s*(?:°\s*[cf]|deg\s*[cf]|[cf]\b)?", "C"),
    ("log_coverage_hours", r"(?:log\s+)?(?:coverage(?:\s+hours)?|logged\s+for|span)\s*(?:is|was|of|[:=\-])?\s*([0-9]+(?:\.[0-9]+)?)\s*(?:hrs?|hours?)", "hours"),
    ("alarm_status", r"\balarm(?:\s+status)?\s*(?:is|was|[:=\-])?\s*(no\s+alarm|normal|clear|none|ok|active|triggered|breach|high)\b", "status"),
    ("cleaning_status", r"(?:cleaning|sanitation|cip)(?:\s+log|\s+status)?\s*(?:is|was|marked|[:=\-])?\s*(not\s+completed|not\s+done|incomplete|pending|overdue|missed|completed|complete|verified|done|compliant|pass)\b", "status"),
    ("acceptance_status", r"(?:acceptance|reception)(?:\s+status|\s+indicator)?\s*(?:is|was|[:=\-])?\s*(accepted|rejected|hold|compliant|pass|ok)\b", "status"),
    ("certificate_status", r"(?:certificate|cert|license|supplier\s+doc)(?:\s+status)?\s*(?:is|was|[:=\-])?\s*(valid|active|expired|invalid|revoked|approved|compliant)\b", "status"),
    ("valid_until", r"(?:valid\s+(?:until|upto|till)|expir(?:y|es|ed)(?:\s+date|\s+on)?)\s*[:=\-]?\s*(\d{4}-\d{2}-\d{2}|\d{2}[/\-]\d{2}[/\-]\d{4})", "date"),
    ("operator_signoff", r"(?:operator\s+sign[\-\s]*off\s*(?:[:=\-]\s*)?|(?:operator|signed\s+by|sign[\-\s]*off|verified\s+by)\s*[:=\-]\s*)([A-Z]\.\s*[A-Za-z]+|[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)", "text"),
    ("supplier_id", r"\b(SUP[\s\-_]?[A-Z0-9]{1,4})\b", ""),
    ("product", r"\b(fresh\s+whole\s+milk|double\s+toned\s+milk|skimmed\s+milk|skim\s+milk|whole\s+milk|toned\s+milk|full\s+cream\s+milk|buffalo\s+milk|cow\s+milk|flavoured\s+milk|flavored\s+milk|curd\s*/?\s*set\s+dahi|set\s+dahi|curd|dahi|desi\s+ghee|cow\s+ghee|buffalo\s+ghee|ghee|white\s+butter|butter|paneer|buttermilk|chaas|lassi)\b", ""),
    ("record_date", r"(?:date|received|tested|collected|on)\s*[:=\-]?\s*(\d{4}-\d{2}-\d{2}|\d{2}[/\-]\d{2}[/\-]\d{4})", "date"),
    # Extended CoA sub-panel tests (antibiotics, hormones, adulterants, physico-chemical)
    ("beta_lactams", r"\bbeta[\-\s]*lactams?(?:\s+antibiotic)?\s*(?:is|was|result|[:=\-])?\s*(negative|positive|not\s+detected|detected|absent|present|nil|nd)\b", "qualitative"),
    ("tetracyclines", r"\btetracyclines?\s*(?:is|was|result|[:=\-])?\s*(negative|positive|not\s+detected|detected|absent|present|nil|nd)\b", "qualitative"),
    ("streptomycin", r"\bstreptomycin\s*(?:is|was|result|[:=\-])?\s*(negative|positive|not\s+detected|detected|absent|present|nil|nd)\b", "qualitative"),
    ("chloramphenicol", r"\bchloramphenicol\s*(?:is|was|result|[:=\-])?\s*(negative|positive|not\s+detected|detected|absent|present|nil|nd)\b", "qualitative"),
    ("sulphonamides", r"\bsulph?onamides?\s*(?:is|was|result|[:=\-])?\s*(negative|positive|not\s+detected|detected|absent|present|nil|nd)\b", "qualitative"),
    ("estriol", r"\bestriol(?:\s+hormone)?\s*(?:is|was|result|[:=\-])?\s*(negative|positive|not\s+detected|detected|absent|present|nil|nd)\b", "qualitative"),
    ("estradiol", r"\bestradiol(?:\s+hormone)?\s*(?:is|was|result|[:=\-])?\s*(negative|positive|not\s+detected|detected|absent|present|nil|nd)\b", "qualitative"),
    ("neutralizers", r"\bneutralizers?(?:\s*\(soda\))?\s*(?:is|was|result|[:=\-])?\s*(negative|positive|not\s+detected|detected|absent|present|nil|nd)\b", "qualitative"),
    ("urea", r"\burea\s*(?:is|was|result|[:=\-])?\s*(negative|positive|not\s+detected|detected|absent|present|nil|nd)\b", "qualitative"),
    ("salt", r"\b(?:common\s+)?salt(?:\s*\(nacl\))?\s*(?:is|was|result|[:=\-])?\s*(negative|positive|not\s+detected|detected|absent|present|nil|nd)\b", "qualitative"),
    ("sugar", r"\bsugar(?:\s*\(sucrose\))?\s*(?:is|was|result|[:=\-])?\s*(negative|positive|not\s+detected|detected|absent|present|nil|nd)\b", "qualitative"),
    ("starch", r"\bstarch\s*(?:is|was|result|[:=\-])?\s*(negative|positive|not\s+detected|detected|absent|present|nil|nd)\b", "qualitative"),
    ("pond_water", r"\bpond\s+water\s*(?:is|was|result|[:=\-])?\s*(negative|positive|not\s+detected|detected|absent|present|nil|nd)\b", "qualitative"),
    ("glucose", r"\bglucose\s*(?:is|was|result|[:=\-])?\s*(negative|positive|not\s+detected|detected|absent|present|nil|nd)\b", "qualitative"),
    ("hydrogen_peroxide", r"\bhydrogen\s+peroxide\s*(?:is|was|result|[:=\-])?\s*(negative|positive|not\s+detected|detected|absent|present|nil|nd)\b", "qualitative"),
    ("formalin", r"\bformalin\s*(?:is|was|result|[:=\-])?\s*(negative|positive|not\s+detected|detected|absent|present|nil|nd)\b", "qualitative"),
    ("salicylic_acid", r"\bsalicylic\s+acid\s*(?:is|was|result|[:=\-])?\s*(negative|positive|not\s+detected|detected|absent|present|nil|nd)\b", "qualitative"),
    ("chlorine", r"\bchlorine\s*(?:is|was|result|[:=\-])?\s*(negative|positive|not\s+detected|detected|absent|present|nil|nd)\b", "qualitative"),
    ("boric_acid", r"\bboric\s+acid\s*(?:is|was|result|[:=\-])?\s*(negative|positive|not\s+detected|detected|absent|present|nil|nd)\b", "qualitative"),
    ("maltodextrin", r"\bmaltodextrin\s*(?:is|was|result|[:=\-])?\s*(negative|positive|not\s+detected|detected|absent|present|nil|nd)\b", "qualitative"),
    ("detergent", r"\bdetergents?\s*(?:is|was|result|[:=\-])?\s*(negative|positive|not\s+detected|detected|absent|present|nil|nd)\b", "qualitative"),
    ("melamine", r"\bmelamine\s*(?:is|was|result|[:=\-])?\s*(negative|positive|not\s+detected|detected|absent|present|nil|nd)\b", "qualitative"),
    ("ammonium_sulphate", r"\bammonium\s+sulph?ate\s*(?:is|was|result|[:=\-])?\s*(negative|positive|not\s+detected|detected|absent|present|nil|nd)\b", "qualitative"),
    ("br_reading", r"\bbr\s+reading(?:\s*\(40c\))?\s*(?:is|was|at|[:=\-])?\s*([0-9]+(?:\.[0-9]+)?)\b", "deg"),
    ("clr", r"\bclr(?:\s+reading)?\s*(?:is|was|at|[:=\-])?\s*([0-9]+(?:\.[0-9]+)?)\b", "CLR"),
    ("organoleptic_test", r"\borganoleptic(?:\s+test)?\s*(?:is|was|result|[:=\-])?\s*(normal|satisfactory|pass|acceptable|good|sour|abnormal|fail|off[\-\s]*odou?r)\b", "qualitative"),
    ("moisture_pct", r"\bmoisture(?:\s*%)?\s*(?:is|was|at|[:=\-])?\s*([0-9]+(?:\.[0-9]+)?)\s*%?", "%"),
    ("rm_value", r"\brm\s+value\s*(?:is|was|at|[:=\-])?\s*([0-9]+(?:\.[0-9]+)?)\b", "RM"),
    ("ffa_pct", r"\bffa(?:\s*\(oleic\))?\s*(?:is|was|at|[:=\-])?\s*([0-9]+(?:\.[0-9]+)?)\s*%?", "%"),
    ("peroxide_value", r"\bperoxide\s+value\s*(?:is|was|at|[:=\-])?\s*([0-9]+(?:\.[0-9]+)?)\b", "meq/kg"),
    ("yeast_mold_count", r"\byeast\s*(?:&|and|/)\s*mould?s?(?:\s+count)?\s*(?:is|was|at|[:=\-])?\s*([0-9][0-9,]*)", "CFU/mL"),
]

ANTIBIOTIC_PANEL_PARAMS = {"beta_lactams", "tetracyclines", "streptomycin", "chloramphenicol", "sulphonamides"}
ADULTERANT_PANEL_PARAMS = {
    "neutralizers", "urea", "salt", "sugar", "starch", "pond_water", "glucose",
    "hydrogen_peroxide", "formalin", "salicylic_acid", "chlorine", "boric_acid",
    "maltodextrin", "detergent", "melamine", "ammonium_sulphate",
}

# Maps canonical parameter -> primary document type (for virtual doc-type splitting)
PARAM_TO_DOC_TYPE: Dict[str, DocumentType] = {
    "antibiotic_residue": DocumentType.LAB_REPORT,
    "adulteration_test": DocumentType.LAB_REPORT,
    "fat_pct": DocumentType.LAB_REPORT,
    "snf_pct": DocumentType.LAB_REPORT,
    "ph": DocumentType.LAB_REPORT,
    "acidity_pct": DocumentType.LAB_REPORT,
    "total_bacterial_count": DocumentType.LAB_REPORT,
    "coliform_count": DocumentType.LAB_REPORT,
    "beta_lactams": DocumentType.LAB_REPORT,
    "tetracyclines": DocumentType.LAB_REPORT,
    "streptomycin": DocumentType.LAB_REPORT,
    "chloramphenicol": DocumentType.LAB_REPORT,
    "sulphonamides": DocumentType.LAB_REPORT,
    "estriol": DocumentType.LAB_REPORT,
    "estradiol": DocumentType.LAB_REPORT,
    "neutralizers": DocumentType.LAB_REPORT,
    "urea": DocumentType.LAB_REPORT,
    "salt": DocumentType.LAB_REPORT,
    "sugar": DocumentType.LAB_REPORT,
    "starch": DocumentType.LAB_REPORT,
    "pond_water": DocumentType.LAB_REPORT,
    "glucose": DocumentType.LAB_REPORT,
    "hydrogen_peroxide": DocumentType.LAB_REPORT,
    "formalin": DocumentType.LAB_REPORT,
    "salicylic_acid": DocumentType.LAB_REPORT,
    "chlorine": DocumentType.LAB_REPORT,
    "boric_acid": DocumentType.LAB_REPORT,
    "maltodextrin": DocumentType.LAB_REPORT,
    "detergent": DocumentType.LAB_REPORT,
    "melamine": DocumentType.LAB_REPORT,
    "ammonium_sulphate": DocumentType.LAB_REPORT,
    "br_reading": DocumentType.LAB_REPORT,
    "organoleptic_test": DocumentType.LAB_REPORT,
    "moisture_pct": DocumentType.LAB_REPORT,
    "rm_value": DocumentType.LAB_REPORT,
    "ffa_pct": DocumentType.LAB_REPORT,
    "peroxide_value": DocumentType.LAB_REPORT,
    "yeast_mold_count": DocumentType.LAB_REPORT,
    "collection_temp_c": DocumentType.COLLECTION_READING,
    "acceptance_status": DocumentType.COLLECTION_READING,
    "clr": DocumentType.COLLECTION_READING,
    "mbrt_hours": DocumentType.COLLECTION_READING,
    "cleaning_status": DocumentType.CLEANING_LOG,
    "operator_signoff": DocumentType.CLEANING_LOG,
    "facility": DocumentType.CLEANING_LOG,
    "storage_temp_c": DocumentType.COLD_STORAGE_LOG,
    "alarm_status": DocumentType.COLD_STORAGE_LOG,
    "log_coverage_hours": DocumentType.COLD_STORAGE_LOG,
    "storage_unit": DocumentType.COLD_STORAGE_LOG,
    "certificate_status": DocumentType.SUPPLIER_DOC,
    "valid_until": DocumentType.SUPPLIER_DOC,
    "certificate_no": DocumentType.SUPPLIER_DOC,
}

# Batch ID line anchor regex for segmenting unstructured multi-batch text
BATCH_ANCHOR_RE = re.compile(
    r"(?:^|[\s|,;])"
    r"((?:BATCH|LOT|MILK\s+COLLECTION)(?:\s*(?:ID|NO|CODE|#))?[\s:#=\-_]+[A-Z0-9\-_/]{2,18}"
    r"|\bBG[\s\-_/]?\d{4}[\s\-_/]?\d{2,4}\b"
    r"|\b(?:MC|MK|B)-\d{2,5}(?:-\d{1,4})?\b)",
    re.IGNORECASE,
)


def _cell_str(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, datetime):
        return v.strftime("%Y-%m-%d %H:%M")
    if isinstance(v, date):
        return v.strftime("%Y-%m-%d")
    return str(v).strip()


def find_all_batch_ids(text: str) -> List[str]:
    """Return ordered unique normalized batch IDs detected anywhere in text."""
    found: List[str] = []
    seen = set()
    for m in BATCH_ANCHOR_RE.finditer(text or ""):
        bid = normalize_batch_id(m.group(1))
        if bid and bid not in seen:
            seen.add(bid)
            found.append(bid)
    return found


def extract_prose_records(
    text: str,
    doc_id: str,
    batch_id: Optional[str],
    source_prefix: str = "text",
    base_conf: float = 0.88,
    start_idx: int = 1,
) -> List[ExtractedRecord]:
    """Extract structured ExtractedRecords from completely unstructured prose/notes."""
    records: List[ExtractedRecord] = []
    seen_param_val = set()
    idx = start_idx

    # Process line-by-line so exact line numbers are kept for traceability
    for line_offset, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        loc = f"{source_prefix} line {line_offset}"

        # 1) Generic supplier name match ("Green Valley", "Deccan Chilling", "Sahyadri")
        sid_hit, sname_hit = normalize_supplier_id(line)
        if sid_hit and ("supplier_id", sid_hit) not in seen_param_val:
            seen_param_val.add(("supplier_id", sid_hit))
            records.append(
                ExtractedRecord(
                    record_id=f"{doc_id}-P{idx:04d}",
                    document_id=doc_id,
                    batch_id=batch_id,
                    supplier_id=sid_hit,
                    field_name="supplier_id (detected)",
                    parameter="supplier_id",
                    raw_value=sname_hit or sid_hit,
                    normalized_value=sid_hit,
                    unit="",
                    confidence=round(base_conf, 3),
                    parse_status="parsed",
                    source_location=loc,
                )
            )
            idx += 1

        # 2) Run free-form regex extractors for every quality parameter
        for param, pattern, default_unit in PROSE_PATTERNS:
            if param == "supplier_id":
                continue
            for m in re.finditer(pattern, line, re.IGNORECASE):
                raw_val = m.group(1).strip()
                # Preserve temperature unit symbol if right next to number
                full_span = m.group(0)
                raw_unit = default_unit
                if param in ("storage_temp_c", "collection_temp_c") and re.search(r"°\s*f|\bf\b", full_span, re.I):
                    raw_unit = "F"
                # Handle "not completed" -> Incomplete cleanly
                if param == "cleaning_status" and "not" in raw_val.lower():
                    raw_val = "Incomplete"
                norm_val, num_val, canon_unit = normalize_value(raw_val, parameter=param, raw_unit=raw_unit)
                if not norm_val:
                    continue
                # Avoid duplicate exact matches on same line
                key = (param, norm_val, line_offset)
                if key in seen_param_val:
                    continue
                seen_param_val.add(key)

                # If cleaning_status or alarm_status matches multiple times, keep all so FAIL is never hidden
                if param in ("storage_temp_c", "collection_temp_c"):
                    # Keep every temperature reading in multi-reading notes!
                    pass
                elif param == "operator_signoff":
                    norm_val = norm_val.rstrip(".,;:")

                records.append(
                    ExtractedRecord(
                        record_id=f"{doc_id}-P{idx:04d}",
                        document_id=doc_id,
                        batch_id=batch_id,
                        field_name=f"{param} (prose)",
                        parameter=param,
                        raw_value=full_span.strip(),
                        normalized_value=norm_val,
                        numeric_value=num_val,
                        unit=canon_unit,
                        event_datetime=normalize_date(norm_val) if param in ("record_date", "valid_until") else None,
                        confidence=round(base_conf, 3),
                        parse_status="parsed",
                        source_location=loc,
                    )
                )
                idx += 1

    # Also detect generic "temp X C" fallback ONLY if neither storage_temp_c nor collection_temp_c was found
    has_temp = any(r.parameter in ("storage_temp_c", "collection_temp_c") for r in records)
    if not has_temp:
        for line_offset, raw_line in enumerate(text.splitlines(), start=1):
            for m in re.finditer(r"\btemp(?:erature)?\s*(?:is|was|at|hit|[:=\-])?\s*([-+]?[0-9]+(?:\.[0-9]+)?)\s*(?:°\s*[cf]|c\b|f\b)", raw_line, re.I):
                raw_unit = "F" if "f" in m.group(0).lower() else "C"
                norm_val, num_val, canon_unit = normalize_value(m.group(1), parameter="storage_temp_c", raw_unit=raw_unit)
                records.append(
                    ExtractedRecord(
                        record_id=f"{doc_id}-P{idx:04d}",
                        document_id=doc_id,
                        batch_id=batch_id,
                        field_name="temp (prose)",
                        parameter="storage_temp_c",
                        raw_value=m.group(0).strip(),
                        normalized_value=norm_val,
                        numeric_value=num_val,
                        unit=canon_unit,
                        confidence=round(base_conf * 0.92, 3),
                        parse_status="parsed",
                        source_location=f"{source_prefix} line {line_offset}",
                    )
                )
                idx += 1

    # Roll up individual antibiotic/adulterant sub-panel rows if summary param isn't explicit
    for panel_params, target_param, display_label in (
        (ANTIBIOTIC_PANEL_PARAMS, "antibiotic_residue", "Antibiotic Panel (rolled up)"),
        (ADULTERANT_PANEL_PARAMS, "adulteration_test", "Adulteration Panel (rolled up)"),
    ):
        if any(r.parameter == target_param for r in records):
            continue
        hits = [r for r in records if r.parameter in panel_params]
        if not hits:
            continue
        any_pos = any(
            (r.normalized_value or "").lower() in ("positive", "detected", "present", "non-compliant")
            for r in hits
        )
        val = "Positive" if any_pos else "Negative"
        avg_c = sum(r.confidence for r in hits) / len(hits)
        pos_names = [r.parameter for r in hits if (r.normalized_value or "").lower() in ("positive", "detected", "present", "non-compliant")]
        detail = f"flagged: {', '.join(pos_names)}" if pos_names else f"{len(hits)} items negative"
        records.append(
            ExtractedRecord(
                record_id=f"{doc_id}-P{idx:04d}",
                document_id=doc_id,
                batch_id=batch_id,
                field_name=display_label,
                parameter=target_param,
                raw_value=f"{val} ({detail})",
                normalized_value=val,
                numeric_value=None,
                unit="qualitative",
                confidence=round(avg_c, 3),
                parse_status="parsed",
                source_location=hits[0].source_location,
            )
        )
        idx += 1

    # Ensure explicit batch_id record exists for downstream matcher
    if batch_id and not any(r.parameter == "batch_id" for r in records):
        records.insert(
            0,
            ExtractedRecord(
                record_id=f"{doc_id}-P0000",
                document_id=doc_id,
                batch_id=batch_id,
                field_name="batch_id (split)",
                parameter="batch_id",
                raw_value=batch_id,
                normalized_value=batch_id,
                unit="",
                confidence=0.95,
                parse_status="parsed",
                source_location=f"{source_prefix} header",
            ),
        )
    return records


def _split_text_into_batch_segments(full_text: str) -> List[Tuple[Optional[str], str, int, int]]:
    """
    Break unstructured text / PDF lines into (batch_id, segment_text, start_line, end_line).
    Handles:
      - Blank-line separated paragraphs with Batch IDs
      - Header-anchored sections ("Batch: BG-2026-101 ... \n Batch: BG-2026-102 ...")
      - Multi-line CSV/log lines where each line carries its own Batch ID
    """
    lines = full_text.splitlines()
    segments: List[Tuple[Optional[str], List[str], int, int]] = []
    cur_bid: Optional[str] = None
    cur_lines: List[str] = []
    cur_start = 1

    for idx, line in enumerate(lines, start=1):
        # Detect batch ID on this line
        m = BATCH_ANCHOR_RE.search(line)
        line_bid = normalize_batch_id(m.group(1)) if m else None
        if line_bid:
            if cur_bid is None and not cur_lines:
                cur_bid = line_bid
                cur_start = idx
                cur_lines.append(line)
            elif line_bid == cur_bid:
                cur_lines.append(line)
            else:
                if cur_lines:
                    segments.append((cur_bid, cur_lines, cur_start, idx - 1))
                cur_bid = line_bid
                cur_start = idx
                cur_lines = [line]
        else:
            cur_lines.append(line)

    if cur_lines:
        segments.append((cur_bid, cur_lines, cur_start, len(lines)))

    # Merge tiny header-only orphan segment (cur_bid is None) only if it has no parameters
    merged: List[Tuple[Optional[str], str, int, int]] = []
    for bid, slines, s, e in segments:
        txt = "\n".join(slines).strip()
        if not txt:
            continue
        merged.append((bid, txt, s, e))
    return merged


def _fan_out_records_by_doc_type(
    parent_doc: DocumentRecord,
    batch_id: Optional[str],
    records: List[ExtractedRecord],
    segment_text: str,
    segment_label: str,
    config: BatchGuardConfig,
) -> Tuple[List[DocumentRecord], Dict[str, List[ExtractedRecord]]]:
    """
    Given all extracted records for ONE batch segment from a combined file,
    split them cleanly into per-document-type virtual DocumentRecords
    (lab_report, collection_reading, cleaning_log, cold_storage_log, supplier_doc)
    so completeness checks & rule evaluation run individually for every batch!
    """
    # Separate metadata vs typed domain records
    meta_recs = [r for r in records if r.parameter in ("batch_id", "supplier_id", "supplier_name", "product", "record_date")]
    grouped: Dict[DocumentType, List[ExtractedRecord]] = defaultdict(list)

    for r in records:
        if r.parameter in ("batch_id", "supplier_id", "supplier_name", "product", "record_date"):
            continue
        dt = PARAM_TO_DOC_TYPE.get(r.parameter)
        if dt:
            grouped[dt].append(r)

    # If segment has NO typed domain records at all, keep as single document
    if not grouped:
        v_id = f"DOC-SPL-{uuid.uuid4().hex[:8].upper()}"
        v_doc = DocumentRecord(
            document_id=v_id,
            batch_id=batch_id,
            document_type=parent_doc.document_type,
            original_filename=parent_doc.original_filename,
            stored_path=parent_doc.stored_path,
            file_hash=parent_doc.file_hash,
            file_ext=parent_doc.file_ext,
            page_count=parent_doc.page_count,
            sheet_names=parent_doc.sheet_names,
            extraction_status=ExtractionStatus.PARTIALLY_PROCESSED if batch_id else ExtractionStatus.UNLINKED,
            linkage_status="pending",
            extraction_method=f"{parent_doc.extraction_method}+split",
            avg_confidence=parent_doc.avg_confidence,
            raw_text_preview=segment_text[:3000],
            notes=f"Split from '{parent_doc.original_filename}' ({segment_label})",
        )
        relinked = []
        for i, r in enumerate(records, start=1):
            relinked.append(r.model_copy(update={"record_id": f"{v_id}-R{i:04d}", "document_id": v_id, "batch_id": batch_id}))
        return [v_doc], {v_id: relinked}

    out_docs: List[DocumentRecord] = []
    out_recs: Dict[str, List[ExtractedRecord]] = {}
    for dt, dt_recs in grouped.items():
        v_id = f"DOC-SPL-{uuid.uuid4().hex[:8].upper()}"
        combined_recs: List[ExtractedRecord] = []
        for i, r in enumerate(meta_recs + dt_recs, start=1):
            combined_recs.append(
                r.model_copy(
                    update={
                        "record_id": f"{v_id}-R{i:04d}",
                        "document_id": v_id,
                        "batch_id": batch_id,
                    }
                )
            )
        avg_c = round(sum(x.confidence for x in combined_recs) / len(combined_recs), 3) if combined_recs else parent_doc.avg_confidence
        v_doc = DocumentRecord(
            document_id=v_id,
            batch_id=batch_id,
            document_type=dt,
            original_filename=parent_doc.original_filename,
            stored_path=parent_doc.stored_path,
            file_hash=parent_doc.file_hash,
            file_ext=parent_doc.file_ext,
            page_count=parent_doc.page_count,
            sheet_names=parent_doc.sheet_names,
            extraction_status=(
                ExtractionStatus.PROCESSED
                if avg_c >= config.min_ocr_confidence
                else ExtractionStatus.PARTIALLY_PROCESSED
            ),
            linkage_status="pending",
            extraction_method=f"{parent_doc.extraction_method}+split",
            avg_confidence=avg_c,
            raw_text_preview=segment_text[:3000],
            notes=f"Auto-split from '{parent_doc.original_filename}' ({segment_label} → {dt.value})",
        )
        out_docs.append(v_doc)
        out_recs[v_id] = combined_recs

    return out_docs, out_recs


def split_combined_spreadsheet(
    stored_path: Path,
    orig_name: str,
    file_hash: str,
    config: BatchGuardConfig,
) -> Optional[Tuple[List[DocumentRecord], Dict[str, List[ExtractedRecord]]]]:
    """
    Detect if an Excel/CSV workbook holds MULTIPLE batches in rows (master log).
    If >= 2 distinct Batch IDs exist in a Batch column, split cleanly per batch
    while preserving exact Excel worksheet & cell references (e.g. Sheet1!D14)!
    """
    ext = stored_path.suffix.lower()
    sheets: List[Tuple[str, List[List[Any]]]] = []

    try:
        if ext in (".xlsx", ".xlsm"):
            wb = openpyxl.load_workbook(str(stored_path), data_only=True, read_only=True)
            for sname in wb.sheetnames:
                ws = wb[sname]
                sheets.append((sname, [list(r) for r in ws.iter_rows(values_only=True)]))
            wb.close()
        elif ext == ".csv":
            with stored_path.open("r", encoding="utf-8-sig", errors="replace") as fh:
                sheets.append((stored_path.stem, list(csv.reader(fh))))
        else:
            return None
    except Exception:
        return None

    batch_rows_map: Dict[Optional[str], List[Tuple[str, int, List[str], List[Any]]]] = defaultdict(list)
    distinct_batches = set()

    for sname, rows in sheets:
        # Locate header row containing a batch ID column
        hdr_idx = None
        batch_col = None
        for idx, row in enumerate(rows[:15]):
            strs = [_cell_str(c).lower() for c in row]
            for c_idx, h in enumerate(strs):
                if h and any(k in h for k in ("batch", "lot id", "lot no", "collection id")):
                    if len([x for x in strs if x]) >= 3:
                        hdr_idx = idx
                        batch_col = c_idx
                        break
            if hdr_idx is not None:
                break
        if hdr_idx is None or batch_col is None:
            continue

        headers = [_cell_str(c) for c in rows[hdr_idx]]
        for r_idx in range(hdr_idx + 1, len(rows)):
            row = rows[r_idx]
            if not any(_cell_str(c) for c in row):
                continue
            raw_bid = _cell_str(row[batch_col]) if batch_col < len(row) else ""
            bid = normalize_batch_id(raw_bid)
            if bid:
                distinct_batches.add(bid)
            batch_rows_map[bid].append((sname, r_idx + 1, headers, row))

    if len(distinct_batches) < 2:
        return None  # Single-batch file — use standard extractor!

    all_docs: List[DocumentRecord] = []
    all_recs: Dict[str, List[ExtractedRecord]] = {}

    for bid, row_entries in batch_rows_map.items():
        # Convert all cells in this batch's rows into ExtractedRecords keeping exact Sheet!ColRow refs!
        tmp_records: List[ExtractedRecord] = []
        timestamps: Dict[str, List[datetime]] = defaultdict(list)
        preview_lines = []
        r_seq = 1
        for sname, excel_row, headers, row in row_entries:
            preview_lines.append(f"{sname} row {excel_row}: " + " | ".join(_cell_str(c) for c in row if _cell_str(c)))
            row_dt: Optional[str] = None
            for c_idx, hdr in enumerate(headers):
                if not hdr or c_idx >= len(row):
                    continue
                raw_val = _cell_str(row[c_idx])
                if not raw_val:
                    continue
                col_letter = get_column_letter(c_idx + 1)
                loc = f"{sname}!{col_letter}{excel_row}"
                param = normalize_parameter(hdr)
                norm_val, num_val, canon_unit = normalize_value(raw_val, parameter=param)
                if param in ("timestamp", "record_date"):
                    dt_obj = parse_datetime_obj(raw_val)
                    if dt_obj:
                        timestamps[sname].append(dt_obj)
                        row_dt = raw_val
                tmp_records.append(
                    ExtractedRecord(
                        record_id=f"TMP-{r_seq:04d}",
                        document_id="TMP",
                        batch_id=bid,
                        field_name=hdr,
                        parameter=param,
                        raw_value=raw_val,
                        normalized_value=norm_val,
                        numeric_value=num_val,
                        unit=canon_unit,
                        event_datetime=row_dt,
                        confidence=1.0,
                        parse_status="parsed",
                        source_location=loc,
                    )
                )
                r_seq += 1

        # Compute cold-storage coverage window if multiple timestamps exist for this batch
        for sname, tlist in timestamps.items():
            if len(tlist) >= 2:
                span_h = round((max(tlist) - min(tlist)).total_seconds() / 3600.0, 2)
                tmp_records.append(
                    ExtractedRecord(
                        record_id=f"TMP-{r_seq:04d}",
                        document_id="TMP",
                        batch_id=bid,
                        field_name="log_coverage_hours",
                        parameter="log_coverage_hours",
                        raw_value=str(span_h),
                        normalized_value=str(span_h),
                        numeric_value=span_h,
                        unit="hours",
                        confidence=0.99,
                        parse_status="parsed",
                        source_location=f"{sname}!timestamps({len(tlist)} rows)",
                    )
                )
                r_seq += 1

        parent_stub = DocumentRecord(
            document_id=f"DOC-{file_hash[:8].upper()}",
            batch_id=bid,
            document_type=DocumentType.UNKNOWN,
            original_filename=orig_name,
            stored_path=str(stored_path),
            file_hash=file_hash,
            file_ext=ext,
            page_count=len(sheets),
            sheet_names=[s[0] for s in sheets],
            extraction_status=ExtractionStatus.PROCESSED,
            linkage_status="pending",
            extraction_method="openpyxl" if ext != ".csv" else "csv",
            avg_confidence=1.0,
        )
        v_docs, v_recs = _fan_out_records_by_doc_type(
            parent_stub,
            batch_id=bid,
            records=tmp_records,
            segment_text="\n".join(preview_lines[:30]),
            segment_label=f"Batch {bid or 'UNLINKED'} ({len(row_entries)} row(s))",
            config=config,
        )
        all_docs.extend(v_docs)
        all_recs.update(v_recs)

    return all_docs, all_recs


def split_unstructured_document(
    base_doc: DocumentRecord,
    base_records: List[ExtractedRecord],
    config: BatchGuardConfig,
) -> Optional[Tuple[List[DocumentRecord], Dict[str, List[ExtractedRecord]]]]:
    """
    Detect if a text PDF, OCR image, .txt log, or pasted text holds MULTIPLE batches
    or unstructured free-form prose, and split into individual batch records cleanly!
    """
    text = base_doc.raw_text_preview or ""
    if not text.strip():
        return None

    segments = _split_text_into_batch_segments(text)
    distinct_bids = sorted({bid for bid, _, _, _ in segments if bid})

    # Trigger split if 2+ distinct batches found OR if it's a pure unstructured text file (.txt/.md/.log)
    is_plain_text = base_doc.file_ext in (".txt", ".md", ".log", ".json")
    if len(distinct_bids) < 2 and not is_plain_text:
        return None

    all_docs: List[DocumentRecord] = []
    all_recs: Dict[str, List[ExtractedRecord]] = {}

    for seg_idx, (bid, seg_text, s_line, e_line) in enumerate(segments, start=1):
        # Skip tiny preamble lines that carry no batch ID and no recognizable data
        if bid is None:
            probe = extract_prose_records(seg_text, "TMP", None, f"lines {s_line}-{e_line}", base_doc.avg_confidence or 0.85)
            domain_hits = [r for r in probe if r.parameter in PARAM_TO_DOC_TYPE]
            if not domain_hits:
                continue

        seg_recs = extract_prose_records(
            seg_text,
            doc_id=f"SEG{seg_idx}",
            batch_id=bid,
            source_prefix=f"segment {seg_idx} /",
            base_conf=max(0.76, base_doc.avg_confidence or 0.86),
        )
        v_docs, v_recs = _fan_out_records_by_doc_type(
            base_doc,
            batch_id=bid,
            records=seg_recs,
            segment_text=seg_text,
            segment_label=f"Batch {bid or 'UNLINKED'}, lines {s_line}–{e_line}",
            config=config,
        )
        all_docs.extend(v_docs)
        all_recs.update(v_recs)

    if not all_docs:
        return None
    return all_docs, all_recs

