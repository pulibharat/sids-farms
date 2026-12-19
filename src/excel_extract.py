"""Excel (.xlsx/.xls) and CSV extraction preserving worksheet names and cell references."""

from __future__ import annotations

import csv
import logging
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import openpyxl
from openpyxl.utils import get_column_letter

from src.normalize import normalize_parameter, parse_datetime_obj

logger = logging.getLogger(__name__)


def _cell_to_str(val: Any) -> str:
    if val is None:
        return ""
    if isinstance(val, datetime):
        return val.strftime("%Y-%m-%d %H:%M")
    if isinstance(val, date):
        return val.strftime("%Y-%m-%d")
    return str(val).strip()


def _detect_table_header_row(rows: List[List[Any]]) -> Optional[int]:
    """Find a row index (0-based) that looks like a structured reading/log header."""
    keywords = {
        "timestamp",
        "date",
        "time",
        "temp",
        "temperature",
        "alarm",
        "status",
        "parameter",
        "test",
        "result",
        "value",
        "fat",
        "snf",
        "batch",
        "unit",
        "acceptance",
        "cleaning",
        "operator",
        "checklist",
    }
    best_idx = None
    best_hits = 0
    for idx, row in enumerate(rows[:15]):
        non_empty = [_cell_to_str(c).lower() for c in row if _cell_to_str(c)]
        if len(non_empty) < 2:
            continue
        hits = sum(1 for cell in non_empty if any(kw in cell for kw in keywords))
        if hits >= 2 and hits > best_hits and len(non_empty) >= 3:
            best_hits = hits
            best_idx = idx
    return best_idx


def _extract_sheet_rows(sheet_name: str, rows: List[List[Any]]) -> Dict[str, Any]:
    items: List[Dict[str, Any]] = []
    text_lines: List[str] = [f"=== Sheet: {sheet_name} ==="]
    timestamps: List[datetime] = []

    for r_idx, row in enumerate(rows, start=1):
        vals = [_cell_to_str(c) for c in row]
        if any(vals):
            text_lines.append(" | ".join(v for v in vals if v))

    header_idx = _detect_table_header_row(rows)

    # First pass: key-value pairs ABOVE the header (or all rows if no multi-col table)
    kv_end = header_idx if header_idx is not None else len(rows)
    for r_idx in range(kv_end):
        row = rows[r_idx]
        if not row:
            continue
        c0 = _cell_to_str(row[0]) if len(row) > 0 else ""
        c1 = _cell_to_str(row[1]) if len(row) > 1 else ""
        c2 = _cell_to_str(row[2]) if len(row) > 2 else ""
        if c0 and c1 and c0.lower() not in ("parameter", "field", "test", "key"):
            cell_ref = f"{sheet_name}!B{r_idx + 1}"
            items.append(
                {
                    "label": c0.rstrip(":"),
                    "raw_value": c1,
                    "raw_unit": c2 if len(c2) <= 15 else "",
                    "confidence": 1.0,
                    "source_location": cell_ref,
                }
            )

    # Second pass: structured table rows starting at header_idx
    if header_idx is not None:
        headers = [_cell_to_str(c) for c in rows[header_idx]]
        # Detect if this is a "Parameter | Result | Unit | Limit" vertical lab table
        low_headers = [h.lower() for h in headers]
        is_kv_table = any(
            k in low_headers[0] for k in ("parameter", "test", "item", "check", "field")
        ) and any("result" in h or "value" in h or "status" in h for h in low_headers[1:])

        for r_idx in range(header_idx + 1, len(rows)):
            row = rows[r_idx]
            if not any(_cell_to_str(c) for c in row):
                continue
            excel_row = r_idx + 1

            if is_kv_table:
                label = _cell_to_str(row[0]) if len(row) > 0 else ""
                val = _cell_to_str(row[1]) if len(row) > 1 else ""
                unit = _cell_to_str(row[2]) if len(row) > 2 else ""
                if label and val:
                    items.append(
                        {
                            "label": label.rstrip(":"),
                            "raw_value": val,
                            "raw_unit": unit if len(unit) <= 15 else "",
                            "confidence": 1.0,
                            "source_location": f"{sheet_name}!B{excel_row}",
                        }
                    )
            else:
                # Wide log/reading table: each column represents a field/parameter!
                row_dt: Optional[str] = None
                for c_idx, hdr in enumerate(headers):
                    if not hdr or c_idx >= len(row):
                        continue
                    cell_val = _cell_to_str(row[c_idx])
                    if not cell_val:
                        continue
                    canon = normalize_parameter(hdr)
                    if canon in ("timestamp", "record_date"):
                        dt_obj = parse_datetime_obj(cell_val)
                        if dt_obj:
                            timestamps.append(dt_obj)
                            row_dt = cell_val
                    col_letter = get_column_letter(c_idx + 1)
                    items.append(
                        {
                            "label": hdr,
                            "raw_value": cell_val,
                            "raw_unit": "",
                            "event_datetime": row_dt,
                            "confidence": 1.0,
                            "source_location": f"{sheet_name}!{col_letter}{excel_row}",
                        }
                    )

    # Compute log coverage window if multiple timestamps exist (e.g., cold storage logs)
    if len(timestamps) >= 2:
        span_hours = round((max(timestamps) - min(timestamps)).total_seconds() / 3600.0, 2)
        if span_hours >= 0:
            items.append(
                {
                    "label": "log_coverage_hours",
                    "raw_value": str(span_hours),
                    "raw_unit": "hours",
                    "confidence": 0.99,
                    "source_location": f"{sheet_name}!timestamps({len(timestamps)} rows)",
                }
            )

    return {"items": items, "text": "\n".join(text_lines)}


def extract_excel_file(file_path: Path) -> Dict[str, Any]:
    """Extract all worksheets from .xlsx/.xlsm/.xls/.csv preserving cell coordinates."""
    ext = file_path.suffix.lower()
    all_items: List[Dict[str, Any]] = []
    all_text: List[str] = []
    sheet_names: List[str] = []

    try:
        if ext in (".xlsx", ".xlsm"):
            wb = openpyxl.load_workbook(str(file_path), data_only=True, read_only=True)
            sheet_names = list(wb.sheetnames)
            for sname in sheet_names:
                ws = wb[sname]
                rows = [list(r) for r in ws.iter_rows(values_only=True)]
                res = _extract_sheet_rows(sname, rows)
                all_items.extend(res["items"])
                all_text.append(res["text"])
            wb.close()
            method = "openpyxl"
        elif ext == ".xls":
            import xlrd

            wb = xlrd.open_workbook(str(file_path))
            sheet_names = wb.sheet_names()
            for sname in sheet_names:
                ws = wb.sheet_by_name(sname)
                rows = [[ws.cell_value(r, c) for c in range(ws.ncols)] for r in range(ws.nrows)]
                res = _extract_sheet_rows(sname, rows)
                all_items.extend(res["items"])
                all_text.append(res["text"])
            method = "xlrd"
        elif ext == ".csv":
            sheet_names = [file_path.stem]
            with file_path.open("r", encoding="utf-8-sig", errors="replace") as fh:
                rows = list(csv.reader(fh))
            res = _extract_sheet_rows(file_path.stem, rows)
            all_items.extend(res["items"])
            all_text.append(res["text"])
            method = "csv"
        else:
            return {
                "page_count": 0,
                "sheet_names": [],
                "full_text": "",
                "raw_items": [],
                "method": "unsupported",
                "avg_confidence": 0.0,
                "status": "unparsed",
                "notes": f"Unsupported spreadsheet format: {ext}",
            }
    except Exception as exc:
        return {
            "page_count": 0,
            "sheet_names": [],
            "full_text": "",
            "raw_items": [],
            "method": "excel_failed",
            "avg_confidence": 0.0,
            "status": "unparsed",
            "notes": f"Failed to read spreadsheet: {exc}",
        }

    full_text = "\n\n".join(all_text).strip()
    if not all_items and not full_text:
        return {
            "page_count": len(sheet_names),
            "sheet_names": sheet_names,
            "full_text": "",
            "raw_items": [],
            "method": method,
            "avg_confidence": 0.0,
            "status": "unparsed",
            "notes": "Workbook appears empty.",
        }

    return {
        "page_count": max(1, len(sheet_names)),
        "sheet_names": sheet_names,
        "full_text": full_text,
        "raw_items": all_items,
        "method": method,
        "avg_confidence": 1.0,
        "status": "ok",
        "notes": f"Extracted via {method} across {len(sheet_names)} sheet(s): {', '.join(sheet_names)}",
    }

