"""OCR extraction using RapidOCR (ONNX Runtime) with graceful fallback."""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)

_RAPID_OCR_INSTANCE = None
_RAPID_OCR_FAILED = False


def _get_rapid_ocr():
    """Lazy-load RapidOCR once per process."""
    global _RAPID_OCR_INSTANCE, _RAPID_OCR_FAILED
    if _RAPID_OCR_INSTANCE is not None:
        return _RAPID_OCR_INSTANCE
    if _RAPID_OCR_FAILED:
        return None
    try:
        from rapidocr_onnxruntime import RapidOCR

        _RAPID_OCR_INSTANCE = RapidOCR()
        return _RAPID_OCR_INSTANCE
    except Exception as exc:  # pragma: no cover - runtime environment check
        logger.warning("RapidOCR unavailable: %s", exc)
        _RAPID_OCR_FAILED = True
        return None


def _run_pytesseract_fallback(img: Image.Image) -> Tuple[List[Dict[str, Any]], str]:
    """Optional fallback if Tesseract binary + pytesseract are installed."""
    try:
        import pytesseract

        data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
        lines: Dict[int, List[Tuple[str, float]]] = {}
        for i, txt in enumerate(data.get("text", [])):
            t = (txt or "").strip()
            if not t:
                continue
            conf = float(data["conf"][i]) / 100.0 if str(data["conf"][i]) != "-1" else 0.5
            line_no = int(data["line_num"][i])
            lines.setdefault(line_no, []).append((t, max(0.0, conf)))
        results = []
        for idx, (_, items) in enumerate(sorted(lines.items()), start=1):
            joined = " ".join(w for w, _ in items)
            avg_c = sum(c for _, c in items) / len(items)
            results.append({"line_no": idx, "text": joined, "confidence": round(avg_c, 3)})
        return results, "pytesseract"
    except Exception as exc:
        logger.info("Tesseract fallback unavailable: %s", exc)
        return [], "none"


def ocr_pil_image(img: Image.Image, page_no: int = 1) -> Dict[str, Any]:
    """Run OCR on a PIL image and return line-level text with confidence scores."""
    rgb = img.convert("RGB")
    engine = _get_rapid_ocr()
    lines_out: List[Dict[str, Any]] = []
    method = "rapidocr"

    if engine is not None:
        try:
            arr = np.array(rgb)
            raw_res, _ = engine(arr)
            if raw_res:
                # Group detections roughly by vertical Y center to reconstruct lines
                boxes = []
                for item in raw_res:
                    bbox, text, score = item[0], str(item[1]).strip(), float(item[2])
                    if not text:
                        continue
                    ys = [pt[1] for pt in bbox]
                    xs = [pt[0] for pt in bbox]
                    y_mid = sum(ys) / len(ys)
                    x_min = min(xs)
                    height = max(ys) - min(ys)
                    boxes.append((y_mid, x_min, max(height, 10.0), text, score))

                boxes.sort(key=lambda b: (b[0], b[1]))
                grouped: List[List[Tuple[float, float, float, str, float]]] = []
                for b in boxes:
                    if not grouped:
                        grouped.append([b])
                    else:
                        last_y = sum(x[0] for x in grouped[-1]) / len(grouped[-1])
                        tol = max(12.0, min(b[2], grouped[-1][0][2]) * 0.65)
                        if abs(b[0] - last_y) <= tol:
                            grouped[-1].append(b)
                        else:
                            grouped.append([b])

                for idx, row in enumerate(grouped, start=1):
                    row.sort(key=lambda x: x[1])
                    line_text = " | ".join(x[3] for x in row) if len(row) > 1 else row[0][3]
                    # Also keep space-joined text for regex matching
                    plain_text = " ".join(x[3] for x in row)
                    avg_conf = sum(x[4] for x in row) / len(row)
                    lines_out.append(
                        {
                            "line_no": idx,
                            "text": line_text,
                            "plain_text": plain_text,
                            "cells": [x[3] for x in row],
                            "cell_confs": [round(x[4], 3) for x in row],
                            "confidence": round(avg_conf, 3),
                            "source_location": f"page {page_no} / OCR line {idx}",
                        }
                    )
        except Exception as exc:
            logger.warning("RapidOCR failed on page %s: %s", page_no, exc)
            lines_out, method = [], "none"

    if not lines_out and method == "none":
        fb_lines, fb_method = _run_pytesseract_fallback(rgb)
        for item in fb_lines:
            item["plain_text"] = item["text"]
            item["cells"] = [item["text"]]
            item["cell_confs"] = [item["confidence"]]
            item["source_location"] = f"page {page_no} / OCR line {item['line_no']}"
        lines_out = fb_lines
        method = fb_method

    full_text = "\n".join(l["plain_text"] for l in lines_out)
    avg_conf = (
        round(sum(l["confidence"] for l in lines_out) / len(lines_out), 3)
        if lines_out
        else 0.0
    )
    return {
        "page_no": page_no,
        "method": method,
        "lines": lines_out,
        "full_text": full_text,
        "avg_confidence": avg_conf,
    }


def parse_kv_pairs_from_lines(lines: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Convert OCR/text lines into structured raw key-value candidates with source locations.
    Handles:
      - Standard 2-col KV lines ("Batch No: 1ABT352")
      - Leading S.No column stripping ("10 | Estradiol | Negative | Compliant")
      - Real 3/4-col CoA tables ("Fat% | 3.0% min | 3.60%, Compliant" -> picks Test Result!)
      - Merged plain-text CoA lines ("Fat% 3.0% min 3.60%, Compliant")
    """
    kv_items: List[Dict[str, Any]] = []
    skip_headers = {
        "parameter", "parameters", "test name", "test", "field", "result", "test result",
        "value", "unit", "limit", "specification", "s.no", "sno", "sr.no", "sl.no",
    }

    def _looks_like_spec(txt: str) -> bool:
        low = (txt or "").lower()
        return any(k in low for k in ("min", "max", "spec", "limit")) or bool(re.match(r"^\d+(\.\d+)?\s*[-–]\s*\d+(\.\d+)?$", low.strip()))

    def _looks_like_result_word(txt: str) -> bool:
        low = (txt or "").lower()
        return any(k in low for k in ("negative", "positive", "absent", "detected", "compliant", "non-compliant", "pass", "fail"))

    for line in lines:
        cells = list(line.get("cells") or [])
        cell_confs = list(line.get("cell_confs") or [])
        loc = line.get("source_location", "")
        conf = float(line.get("confidence", 0.5))
        plain = (line.get("plain_text") or line.get("text", "")).strip()

        # Skip page footer / section headers / picture captions
        if not plain or re.match(r"^page\s+\d+\s+of\s+\d+$", plain, re.I):
            continue
        if plain.lower().startswith("pictures of "):
            continue

        # Strip leading S.No integer cell (e.g. "10 | Estradiol | Negative | Compliant")
        if len(cells) >= 3 and re.match(r"^\d{1,2}\.?$", cells[0].strip()):
            cells = cells[1:]
            cell_confs = cell_confs[1:] if len(cell_confs) >= 2 else cell_confs

        # Special regex check for real CoA lines where Fat% / SNF% merged with "3.0% min 3.60%, Compliant"
        m_fat_coa = re.search(r"\bfat\s*%?\s*(?:[0-9.]+\s*%\s*min\s*)?([0-9]+(?:\.[0-9]+)?)\s*%?\s*,?\s*(compliant|non-compliant|pass|fail)?", plain, re.I)
        if m_fat_coa and ("fat" in plain.lower()) and ("min" in plain.lower() or "compliant" in plain.lower()):
            kv_items.append({"label": "Fat %", "raw_value": m_fat_coa.group(1), "raw_unit": "%", "confidence": round(conf, 3), "source_location": loc})
            continue
        m_snf_coa = re.search(r"\b(?:snf|solids[\-\s]*not[\-\s]*fat)[^0-9]*[0-9.]+\s*%\s*min\s*([0-9]+(?:\.[0-9]+)?)\s*%?", plain, re.I)
        if m_snf_coa:
            kv_items.append({"label": "SNF %", "raw_value": m_snf_coa.group(1), "raw_unit": "%", "confidence": round(conf, 3), "source_location": loc})
            continue
        m_br_coa = re.search(r"br\s*reading.*?40\s*[-–]\s*44\s*([0-9]+(?:\.[0-9]+)?)", plain, re.I)
        if m_br_coa:
            kv_items.append({"label": "BR Reading", "raw_value": m_br_coa.group(1), "raw_unit": "", "confidence": round(conf, 3), "source_location": loc})
            continue

        # Case 1: Multi-cell OCR row
        if len(cells) >= 2:
            # Handle colon inside first cell (e.g., "Batch No:1ABT352" or "Product: Toned Milk")
            if ":" in cells[0] and not cells[0].strip().endswith(":"):
                left, right = cells[0].split(":", 1)
                if left.strip() and right.strip() and left.strip().lower() not in skip_headers:
                    kv_items.append(
                        {
                            "label": left.strip(),
                            "raw_value": right.strip(),
                            "raw_unit": "",
                            "confidence": round(float(cell_confs[0] if cell_confs else conf), 3),
                            "source_location": loc,
                        }
                    )
                continue

            key_cand = cells[0].strip().rstrip(":")
            if key_cand.lower() in skip_headers or len(key_cand) < 2:
                continue

            # If 3+ cells and cell[1] is a Specification (e.g. "3.0% min" or "40-44") while cell[2] is the real result -> pick cell[2]!
            val_cand = cells[1].strip()
            unit_cand = ""
            if len(cells) >= 3 and _looks_like_spec(val_cand) and not _looks_like_result_word(val_cand):
                val_cand = cells[2].strip()
                row_conf = min(cell_confs[0], cell_confs[2]) if len(cell_confs) >= 3 else conf
            elif len(cells) >= 3 and _looks_like_result_word(cells[1]) and re.match(r"^[*•\-]$", cells[2].strip()):
                val_cand = cells[1].strip().rstrip(" *•")
                row_conf = min(cell_confs[:2]) if len(cell_confs) >= 2 else conf
            else:
                unit_cand = cells[2].strip() if len(cells) >= 3 and len(cells[2].strip()) <= 12 and not _looks_like_result_word(cells[2]) and cells[2].strip() not in ("*", "•") else ""
                row_conf = min(cell_confs[:2]) if len(cell_confs) >= 2 else conf

            if val_cand and val_cand.lower() not in skip_headers:
                kv_items.append(
                    {
                        "label": key_cand,
                        "raw_value": val_cand.rstrip(" *•,;"),
                        "raw_unit": unit_cand,
                        "confidence": round(float(row_conf), 3),
                        "source_location": loc,
                    }
                )
            continue

        # Case 2: Single line with ':' or '=' delimiter
        m = re.match(r"^\s*([A-Za-z][A-Za-z0-9 /\-%().]{1,42}?)\s*[:=]\s*(.+?)\s*$", plain)
        if m:
            label = m.group(1).strip()
            val = m.group(2).strip()
            if label.lower() in skip_headers or not val:
                continue
            unit_cand = ""
            um = re.match(r"^([-+]?\d[\d,]*(?:\.\d+)?)\s*(%|%LA|CFU/mL|C|°C|pH|hours|hrs|hr)\b", val, re.I)
            if um:
                unit_cand = um.group(2)
            kv_items.append(
                {
                    "label": label,
                    "raw_value": val,
                    "raw_unit": unit_cand,
                    "confidence": round(conf, 3),
                    "source_location": loc,
                }
            )
            continue

        # Case 3: Single-line real CoA item without separator ("12 Urea Negative * Compliant")
        m_list = re.match(
            r"^(?:\d{1,2}\.?\s+)?([A-Za-zβ][A-Za-z0-9 /\-()]{2,32}?)\s+(Negative|Positive|Absent|Not\s+Detected|Detected)(?:\s*\*|\s+Compliant|\s+Non-Compliant)?$",
            plain,
            re.I,
        )
        if m_list:
            kv_items.append(
                {
                    "label": m_list.group(1).strip(),
                    "raw_value": m_list.group(2).strip(),
                    "raw_unit": "qualitative",
                    "confidence": round(conf, 3),
                    "source_location": loc,
                }
            )
    return kv_items


def extract_image_file(file_path: Path) -> Dict[str, Any]:
    """Extract text and structured key-value records from an image file (PNG/JPG/TIFF)."""
    try:
        img = Image.open(file_path)
        img.load()
    except Exception as exc:
        return {
            "page_count": 1,
            "sheet_names": [],
            "full_text": "",
            "raw_items": [],
            "method": "ocr_image",
            "avg_confidence": 0.0,
            "status": "unparsed",
            "notes": f"Could not open image: {exc}",
        }

    ocr_res = ocr_pil_image(img, page_no=1)
    raw_items = parse_kv_pairs_from_lines(ocr_res["lines"])
    full_text = ocr_res["full_text"].strip()
    if not full_text:
        return {
            "page_count": 1,
            "sheet_names": [],
            "full_text": "",
            "raw_items": [],
            "method": ocr_res["method"],
            "avg_confidence": 0.0,
            "status": "unparsed",
            "notes": "No readable text detected by OCR.",
        }
    return {
        "page_count": 1,
        "sheet_names": [],
        "full_text": full_text,
        "raw_items": raw_items,
        "method": ocr_res["method"],
        "avg_confidence": ocr_res["avg_confidence"],
        "status": "ok",
        "notes": f"OCR via {ocr_res['method']} ({len(ocr_res['lines'])} lines, avg conf {ocr_res['avg_confidence']:.2f})",
    }

