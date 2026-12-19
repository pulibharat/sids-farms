"""Native PDF text/table extraction (pdfplumber) with automatic OCR fallback for scans."""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any, Dict, List

import pdfplumber
import pypdfium2 as pdfium

from src.ocr_extract import ocr_pil_image, parse_kv_pairs_from_lines

logger = logging.getLogger(__name__)

SKIP_HEADERS = {
    "parameter",
    "test name",
    "test",
    "field",
    "result",
    "value",
    "unit",
    "units",
    "limit",
    "specification",
    "spec",
    "status",
    "notes",
    "item",
}


def _extract_kv_from_tables(page, page_no: int) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    try:
        tables = page.extract_tables() or []
    except Exception:
        tables = []

    for t_idx, table in enumerate(tables, start=1):
        if not table:
            continue
        for r_idx, row in enumerate(table, start=1):
            if not row:
                continue
            cleaned = [str(c).strip().replace("\n", " ") if c is not None else "" for c in row]
            non_empty = [c for c in cleaned if c]
            if len(non_empty) < 2:
                continue
            label = cleaned[0].rstrip(":")
            if not label or label.lower() in SKIP_HEADERS:
                continue
            val = cleaned[1]
            if not val or val.lower() in SKIP_HEADERS:
                continue
            unit = cleaned[2] if len(cleaned) >= 3 and len(cleaned[2]) <= 15 else ""
            # Handle 4-col header-like rows where column 3 is unit and column 4 is spec
            if unit.lower() in ("unit", "units", "limit", "specification", "spec"):
                unit = ""
            # Handle side-by-side 4-col metadata tables: Key | Val | Key2 | Val2
            if len(cleaned) == 4 and (":" in cleaned[0] or cleaned[0].lower() in ("batch id", "supplier id", "product", "date", "test date", "supplier", "facility")):
                items.append(
                    {
                        "label": label,
                        "raw_value": val,
                        "raw_unit": "",
                        "confidence": 0.98,
                        "source_location": f"page {page_no} / table {t_idx} / row {r_idx}",
                    }
                )
                label2 = cleaned[2].rstrip(":")
                val2 = cleaned[3]
                if label2 and val2 and label2.lower() not in SKIP_HEADERS:
                    items.append(
                        {
                            "label": label2,
                            "raw_value": val2,
                            "raw_unit": "",
                            "confidence": 0.98,
                            "source_location": f"page {page_no} / table {t_idx} / row {r_idx} (col 3-4)",
                        }
                    )
                continue

            items.append(
                {
                    "label": label,
                    "raw_value": val,
                    "raw_unit": unit,
                    "confidence": 0.98,
                    "source_location": f"page {page_no} / table {t_idx} / row {r_idx}",
                }
            )
    return items


def _extract_kv_from_text(text: str, page_no: int) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    for l_idx, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        # Handle key: val pairs (including multiple separated by |)
        segments = [seg.strip() for seg in line.split("|")] if "|" in line else [line]
        for seg in segments:
            m = re.match(r"^([A-Za-z][A-Za-z0-9 /\-%().]{1,42}?)\s*:\s*(.+)$", seg)
            if not m:
                continue
            label = m.group(1).strip()
            val = m.group(2).strip()
            if label.lower() in SKIP_HEADERS or not val:
                continue
            unit = ""
            um = re.match(r"^([-+]?\d[\d,]*(?:\.\d+)?)\s*(%|%LA|CFU/mL|C|°C|pH|hours|hrs|hr)\b", val, re.I)
            if um:
                unit = um.group(2)
            items.append(
                {
                    "label": label,
                    "raw_value": val,
                    "raw_unit": unit,
                    "confidence": 0.96,
                    "source_location": f"page {page_no} / line {l_idx}",
                }
            )
    return items


def render_pdf_page_image(file_path: Path, page_no: int = 1, scale: float = 2.0):
    """Render a 1-indexed PDF page to a PIL Image for OCR or UI evidence preview."""
    doc = pdfium.PdfDocument(str(file_path))
    idx = max(0, min(len(doc) - 1, page_no - 1))
    page = doc[idx]
    bitmap = page.render(scale=scale)
    img = bitmap.to_pil()
    doc.close()
    return img


def extract_pdf_file(file_path: Path, min_native_chars: int = 60) -> Dict[str, Any]:
    """Extract PDF text, tables, and structured items; fall back to OCR per page if scanned."""
    all_text: List[str] = []
    all_items: List[Dict[str, Any]] = []
    confs: List[float] = []
    native_pages = 0
    ocr_pages = 0
    notes: List[str] = []

    try:
        pdf = pdfplumber.open(str(file_path))
    except Exception as exc:
        return {
            "page_count": 0,
            "sheet_names": [],
            "full_text": "",
            "raw_items": [],
            "method": "pdf_failed",
            "avg_confidence": 0.0,
            "status": "unparsed",
            "notes": f"Corrupt or unreadable PDF: {exc}",
        }

    with pdf:
        page_count = len(pdf.pages)
        if page_count == 0:
            return {
                "page_count": 0,
                "sheet_names": [],
                "full_text": "",
                "raw_items": [],
                "method": "pdf_empty",
                "avg_confidence": 0.0,
                "status": "unparsed",
                "notes": "PDF contains 0 pages.",
            }

        for p_idx, page in enumerate(pdf.pages, start=1):
            text = (page.extract_text() or "").strip()
            if len(text) >= min_native_chars:
                native_pages += 1
                all_text.append(f"--- Page {p_idx} (Native PDF) ---\n{text}")
                tbl_items = _extract_kv_from_tables(page, p_idx)
                txt_items = _extract_kv_from_text(text, p_idx)
                # Keep table items + any text items whose label wasn't already extracted by table
                seen_labels = {it["label"].lower() for it in tbl_items}
                combined = list(tbl_items) + [it for it in txt_items if it["label"].lower() not in seen_labels]
                all_items.extend(combined)
                confs.extend([it["confidence"] for it in combined] if combined else [0.95])
            else:
                # Scanned / image-only page -> render and OCR
                ocr_pages += 1
                try:
                    img = render_pdf_page_image(file_path, page_no=p_idx, scale=2.2)
                    ocr_res = ocr_pil_image(img, page_no=p_idx)
                    if ocr_res["full_text"].strip():
                        all_text.append(f"--- Page {p_idx} (OCR) ---\n{ocr_res['full_text']}")
                        ocr_items = parse_kv_pairs_from_lines(ocr_res["lines"])
                        all_items.extend(ocr_items)
                        confs.append(ocr_res["avg_confidence"])
                        notes.append(f"Page {p_idx} extracted via OCR ({ocr_res['method']}, avg conf {ocr_res['avg_confidence']:.2f})")
                    else:
                        notes.append(f"Page {p_idx} yielded no readable text after OCR.")
                except Exception as exc:
                    notes.append(f"Page {p_idx} OCR failed: {exc}")

    if native_pages and ocr_pages:
        method = "hybrid_pdf"
    elif ocr_pages:
        method = "ocr_pdf"
    else:
        method = "native_pdf"

    full_text = "\n\n".join(all_text).strip()
    avg_conf = round(sum(confs) / len(confs), 3) if confs else 0.0

    if not full_text:
        return {
            "page_count": page_count,
            "sheet_names": [],
            "full_text": "",
            "raw_items": [],
            "method": method,
            "avg_confidence": 0.0,
            "status": "unparsed",
            "notes": "; ".join(notes) or "No readable text found in PDF.",
        }

    return {
        "page_count": page_count,
        "sheet_names": [],
        "full_text": full_text,
        "raw_items": all_items,
        "method": method,
        "avg_confidence": avg_conf,
        "status": "ok",
        "notes": "; ".join(notes) if notes else f"Native extraction ({page_count} page(s), {len(all_items)} items)",
    }

