"""File ingestion, hashing, preservation, document classification, and record extraction."""

from __future__ import annotations

import hashlib
import shutil
import uuid
import zipfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from src.config_loader import BatchGuardConfig, PROCESSED_DIR
from src.excel_extract import extract_excel_file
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
    normalize_supplier_id,
    normalize_value,
)
from src.ocr_extract import extract_image_file
from src.pdf_extract import extract_pdf_file

PDF_EXTS = {".pdf"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}
EXCEL_EXTS = {".xlsx", ".xlsm", ".xls", ".csv"}
TEXT_EXTS = {".txt", ".md", ".log", ".json"}
SUPPORTED_EXTS = PDF_EXTS | IMAGE_EXTS | EXCEL_EXTS | TEXT_EXTS

# Keyword signatures for deterministic document type detection
DOC_TYPE_KEYWORDS: Dict[DocumentType, List[str]] = {
    DocumentType.LAB_REPORT: [
        "laboratory",
        "lab report",
        "test report",
        "certificate of analysis",
        "antibiotic",
        "adulteration",
        "coliform",
        "total bacterial count",
        "bacterial count",
        "titratable acidity",
        "snf",
        "analyst",
        "cfu/ml",
    ],
    DocumentType.COLLECTION_READING: [
        "collection centre",
        "collection center",
        "collection reading",
        "milk collection",
        "reception temp",
        "reception temperature",
        "reception status",
        "acceptance status",
        "acceptance indicator",
        "clr",
        "mbrt",
    ],
    DocumentType.CLEANING_LOG: [
        "cleaning",
        "sanitation",
        "cip",
        "hygiene",
        "sanitizer",
        "operator sign",
        "wash cycle",
        "disinfection",
        "checklist",
    ],
    DocumentType.COLD_STORAGE_LOG: [
        "cold storage",
        "cold-storage",
        "cold room",
        "chiller",
        "storage unit",
        "storage temp",
        "alarm status",
        "temperature log",
        "log coverage",
    ],
    DocumentType.SUPPLIER_DOC: [
        "supplier certificate",
        "source document",
        "supplier declaration",
        "valid until",
        "expiry date",
        "license no",
        "fssai",
        "dispatch note",
        "certificate status",
        "approval status",
    ],
}

FILENAME_HINTS: Dict[DocumentType, List[str]] = {
    DocumentType.LAB_REPORT: ["lab", "coa", "micro", "test_report"],
    DocumentType.COLLECTION_READING: ["collection", "reception", "cc_"],
    DocumentType.CLEANING_LOG: ["clean", "cip", "sanit", "hygiene"],
    DocumentType.COLD_STORAGE_LOG: ["cold", "storage", "chiller", "temp_log"],
    DocumentType.SUPPLIER_DOC: ["supplier", "cert", "source", "license", "dispatch"],
}


def compute_sha256(file_path: Path) -> str:
    h = hashlib.sha256()
    with file_path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def classify_document_type(text: str, filename: str) -> Tuple[DocumentType, float]:
    """Score document text and filename against deterministic type signatures."""
    low_text = (text or "").lower()
    low_name = (filename or "").lower()
    scores: Dict[DocumentType, float] = {dt: 0.0 for dt in DOC_TYPE_KEYWORDS}

    for dt, kws in DOC_TYPE_KEYWORDS.items():
        for kw in kws:
            if kw in low_text:
                # Header/title matches carry slightly stronger weight
                scores[dt] += 2.0 if kw in low_text[:300] else 1.0
    for dt, hints in FILENAME_HINTS.items():
        for hint in hints:
            if hint in low_name:
                scores[dt] += 1.5

    best_dt = max(scores, key=lambda k: scores[k])
    best_score = scores[best_dt]
    if best_score < 1.5:
        return DocumentType.UNKNOWN, 0.25
    total = sum(scores.values()) or 1.0
    conf = min(0.99, round(best_score / max(total * 0.65, best_score), 3))
    return best_dt, conf


def preserve_original_file(src_path: Path, audit_id: str, original_name: Optional[str] = None) -> Path:
    """Copy original file unchanged into immutable processed/originals archive."""
    dest_dir = PROCESSED_DIR / audit_id / "originals"
    dest_dir.mkdir(parents=True, exist_ok=True)
    name = original_name or src_path.name
    dest = dest_dir / name
    if dest.exists():
        # Never overwrite an existing original file
        stem, suf = Path(name).stem, Path(name).suffix
        dest = dest_dir / f"{stem}_{uuid.uuid4().hex[:6]}{suf}"
    shutil.copy2(src_path, dest)
    return dest


def expand_input_files(paths: List[Path], extract_dir: Path) -> List[Path]:
    """Expand any zip archives into individual file paths while ignoring hidden system files."""
    collected: List[Path] = []
    for p in paths:
        if not p.exists():
            continue
        if p.is_dir():
            for child in sorted(p.rglob("*")):
                if child.is_file() and not child.name.startswith(".") and "__MACOSX" not in child.parts:
                    collected.append(child)
        elif p.suffix.lower() == ".zip":
            z_dir = extract_dir / p.stem
            z_dir.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(p, "r") as zf:
                zf.extractall(z_dir)
            for child in sorted(z_dir.rglob("*")):
                if child.is_file() and not child.name.startswith(".") and "__MACOSX" not in child.parts:
                    collected.append(child)
        else:
            collected.append(p)
    return collected


def ingest_single_file(
    file_path: Path,
    audit_id: str,
    config: BatchGuardConfig,
    original_filename: Optional[str] = None,
) -> Tuple[DocumentRecord, List[ExtractedRecord]]:
    """Hash, archive, extract, classify, and normalize one input file."""
    orig_name = original_filename or file_path.name
    ext = file_path.suffix.lower()
    file_hash = compute_sha256(file_path)
    doc_id = f"DOC-{file_hash[:10].upper()}-{uuid.uuid4().hex[:4].upper()}"
    stored_path = preserve_original_file(file_path, audit_id=audit_id, original_name=orig_name)

    # Dispatch extraction by extension
    if ext in PDF_EXTS:
        raw_res = extract_pdf_file(
            stored_path, min_native_chars=config.min_text_chars_for_native_pdf
        )
    elif ext in IMAGE_EXTS:
        raw_res = extract_image_file(stored_path)
    elif ext in EXCEL_EXTS:
        raw_res = extract_excel_file(stored_path)
    elif ext in TEXT_EXTS:
        text_body = stored_path.read_text(encoding="utf-8", errors="replace").strip()
        raw_res = {
            "page_count": 1,
            "sheet_names": [],
            "full_text": text_body,
            "raw_items": [],
            "method": "plain_text",
            "avg_confidence": 0.90 if text_body else 0.0,
            "status": "ok" if text_body else "unparsed",
            "notes": f"Plain unstructured text file ({len(text_body.splitlines())} line(s))." if text_body else "Empty text file.",
        }
    else:
        raw_res = {
            "page_count": 0,
            "sheet_names": [],
            "full_text": "",
            "raw_items": [],
            "method": "unsupported",
            "avg_confidence": 0.0,
            "status": "unparsed",
            "notes": f"Unsupported file extension '{ext}'. File preserved and queued for review.",
        }

    full_text = raw_res.get("full_text", "")
    doc_type, cls_conf = classify_document_type(full_text, orig_name)
    raw_items = raw_res.get("raw_items", [])
    avg_conf = float(raw_res.get("avg_confidence", 0.0))

    # Build normalized ExtractedRecords (keep raw_value alongside normalized_value)
    records: List[ExtractedRecord] = []
    for idx, item in enumerate(raw_items, start=1):
        label = str(item.get("label", "")).strip()
        raw_val = str(item.get("raw_value", "")).strip()
        raw_unit = str(item.get("raw_unit", "")).strip()
        loc = str(item.get("source_location", "")).strip()
        conf = float(item.get("confidence", avg_conf))
        param = normalize_parameter(label, doc_type=doc_type.value)
        norm_val, num_val, canon_unit = normalize_value(raw_val, parameter=param, raw_unit=raw_unit)

        parse_status = "parsed"
        if not norm_val:
            parse_status = "empty"
        elif param in (
            "fat_pct",
            "snf_pct",
            "ph",
            "acidity_pct",
            "total_bacterial_count",
            "coliform_count",
            "storage_temp_c",
            "collection_temp_c",
        ) and num_val is None:
            parse_status = "unparseable_numeric"
            conf = min(conf, 0.45)
        elif conf < config.min_ocr_confidence:
            parse_status = "low_confidence"

        event_dt = normalize_date(item.get("event_datetime")) if item.get("event_datetime") else None
        if not event_dt and param in ("record_date", "valid_until", "timestamp"):
            event_dt = normalize_date(raw_val)

        records.append(
            ExtractedRecord(
                record_id=f"{doc_id}-R{idx:04d}",
                document_id=doc_id,
                field_name=label,
                parameter=param,
                raw_value=raw_val,
                normalized_value=norm_val,
                numeric_value=num_val,
                unit=canon_unit,
                event_datetime=event_dt,
                confidence=round(conf, 3),
                parse_status=parse_status,
                source_location=loc,
            )
        )

    # Smart panel roll-up for real CoAs (e.g. Sid's Farm Certificate of Analysis)
    # Synthesizes antibiotic_residue & adulteration_test ONLY if not already present explicitly.
    ANTIBIOTIC_PANEL = {"beta_lactams", "lactams", "tetracyclines", "streptomycin", "chloramphenicol", "sulphonamides"}
    ADULTERANT_PANEL = {
        "neutralizers", "urea", "salt", "sugar", "starch", "pond_water", "glucose",
        "hydrogen_peroxide", "formalin", "salicylic_acid", "chlorine", "boric_acid", "maltodextrin",
    }

    def _rollup_panel(panel_params: set, target_param: str, display_label: str) -> None:
        if any(r.parameter == target_param for r in records):
            return
        # Only count rows with an actual qualitative result word (ignore picture/legend captions!)
        result_words = ("negative", "positive", "absent", "not detected", "detected", "present", "compliant", "non-compliant", "nil", "nd")
        hits = [
            r for r in records
            if r.parameter in panel_params
            and any(t in (r.raw_value or "").lower() for t in result_words)
        ]
        if not hits:
            return
        any_pos = any(
            any(t in (r.raw_value or "").lower() for t in ("positive", "detected", "present", "non-compliant"))
            for r in hits
        )
        val = "Positive" if any_pos else "Negative"
        avg_c = sum(r.confidence for r in hits) / len(hits)
        summary_raw = f"{val} ({len(hits)} panel items: {', '.join(h.field_name for h in hits[:4])}{'...' if len(hits) > 4 else ''})"
        records.append(
            ExtractedRecord(
                record_id=f"{doc_id}-R{len(records) + 1:04d}",
                document_id=doc_id,
                field_name=display_label,
                parameter=target_param,
                raw_value=summary_raw,
                normalized_value=val,
                numeric_value=None,
                unit="qualitative",
                confidence=round(avg_c, 3),
                parse_status="parsed",
                source_location=hits[0].source_location,
            )
        )

    _rollup_panel(ANTIBIOTIC_PANEL, "antibiotic_residue", "Antibiotic Panel (rolled up)")
    _rollup_panel(ADULTERANT_PANEL, "adulteration_test", "Adulteration Panel (rolled up)")

    # Determine extraction status honestly (never silently ignore issues)
    if raw_res.get("status") == "unparsed" or not full_text:
        ext_status = ExtractionStatus.UNPARSED
    elif (
        doc_type == DocumentType.UNKNOWN
        or not records
        or avg_conf < config.min_ocr_confidence
        or any(r.parse_status in ("unparseable_numeric", "low_confidence") for r in records)
    ):
        ext_status = ExtractionStatus.PARTIALLY_PROCESSED
    else:
        ext_status = ExtractionStatus.PROCESSED

    notes = raw_res.get("notes", "")
    if doc_type == DocumentType.UNKNOWN:
        notes = f"{notes} | Document type uncertain (conf {cls_conf:.2f}).".strip(" |")

    doc_rec = DocumentRecord(
        document_id=doc_id,
        document_type=doc_type,
        original_filename=orig_name,
        stored_path=str(stored_path),
        file_hash=file_hash,
        file_ext=ext,
        page_count=int(raw_res.get("page_count", 1)),
        sheet_names=list(raw_res.get("sheet_names", [])),
        extraction_status=ext_status,
        linkage_status="pending",
        extraction_method=str(raw_res.get("method", "none")),
        avg_confidence=round(avg_conf, 3),
        raw_text_preview=full_text[:4000],
        notes=notes,
    )
    return doc_rec, records


def ingest_file_multi(
    file_path: Path,
    audit_id: str,
    config: BatchGuardConfig,
    original_filename: Optional[str] = None,
) -> Tuple[List[DocumentRecord], Dict[str, List[ExtractedRecord]], Optional[Dict]]:
    """
    Smart ingestion that automatically detects JOINT / MULTI-BATCH files
    (combined Excel/CSV master logs, multi-batch PDFs, OCR scans, or unstructured .txt notes)
    and splits them into INDIVIDUAL batch-linked DocumentRecords & ExtractedRecords.

    Always preserves the original file unchanged with SHA-256 hash.
    Returns (documents_list, records_by_doc, split_info_or_None).
    """
    from src.splitter import split_combined_spreadsheet, split_unstructured_document

    orig_name = original_filename or file_path.name
    ext = file_path.suffix.lower()

    # 1) Try row-wise multi-batch spreadsheet splitting FIRST (preserves exact Sheet!Cell refs!)
    if ext in (".xlsx", ".xlsm", ".csv"):
        file_hash = compute_sha256(file_path)
        stored_path = preserve_original_file(file_path, audit_id=audit_id, original_name=orig_name)
        split_xl = split_combined_spreadsheet(stored_path, orig_name, file_hash, config)
        if split_xl:
            v_docs, v_recs = split_xl
            split_bids = sorted({d.batch_id for d in v_docs if d.batch_id})
            return v_docs, v_recs, {
                "source_file": orig_name,
                "mode": "spreadsheet_rows",
                "batches_created": split_bids,
                "records_created": len(v_docs),
            }
        # Not multi-batch: run standard single-file extractor using the already preserved copy
        doc_rec, recs = ingest_single_file(stored_path, audit_id=audit_id, config=config, original_filename=orig_name)
        return [doc_rec], {doc_rec.document_id: recs}, None

    # 2) Extract file normally (and capture full text for multi-batch PDF / OCR / .txt splitting)
    doc_rec, recs = ingest_single_file(file_path, audit_id=audit_id, config=config, original_filename=orig_name)

    # Re-read full text for long PDFs / text files if preview might be truncated
    full_doc_for_split = doc_rec
    if ext in TEXT_EXTS:
        full_txt = Path(doc_rec.stored_path).read_text(encoding="utf-8", errors="replace")
        full_doc_for_split = doc_rec.model_copy(update={"raw_text_preview": full_txt})
    elif ext in PDF_EXTS and len(doc_rec.raw_text_preview) >= 3900:
        full_pdf = extract_pdf_file(Path(doc_rec.stored_path), min_native_chars=config.min_text_chars_for_native_pdf)
        full_doc_for_split = doc_rec.model_copy(update={"raw_text_preview": full_pdf.get("full_text", doc_rec.raw_text_preview)})

    split_txt = split_unstructured_document(full_doc_for_split, recs, config)
    if split_txt:
        v_docs, v_recs = split_txt
        split_bids = sorted({d.batch_id for d in v_docs if d.batch_id})
        return v_docs, v_recs, {
            "source_file": orig_name,
            "mode": "unstructured_text_sections",
            "batches_created": split_bids,
            "records_created": len(v_docs),
        }

    return [doc_rec], {doc_rec.document_id: recs}, None

