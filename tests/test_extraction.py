"""Tests for PDF, OCR/scanned, Excel (with cell refs), and corrupt file extraction."""

from pathlib import Path

from src.config_loader import load_config
from src.generate_synthetic import FILES_DIR, generate_synthetic_dataset
from src.ingestion import ingest_single_file
from src.models import DocumentType, ExtractionStatus


def setup_module():
    generate_synthetic_dataset(force=False)


def test_native_pdf_extraction_preserves_location():
    cfg = load_config()
    doc, recs = ingest_single_file(FILES_DIR / "BG-2026-001_lab_report.pdf", "TEST-AUD", cfg)
    assert doc.document_type == DocumentType.LAB_REPORT
    assert doc.extraction_status == ExtractionStatus.PROCESSED
    assert doc.file_hash and len(doc.file_hash) == 64
    fat_recs = [r for r in recs if r.parameter == "fat_pct"]
    assert fat_recs and fat_recs[0].numeric_value == 3.9
    assert "page 1" in fat_recs[0].source_location


def test_excel_extraction_preserves_sheet_and_cell_ref():
    cfg = load_config()
    doc, recs = ingest_single_file(FILES_DIR / "BG-2026-003_cold_storage_log.xlsx", "TEST-AUD", cfg)
    assert doc.document_type == DocumentType.COLD_STORAGE_LOG
    assert "ColdLog" in doc.sheet_names
    temps = [r for r in recs if r.parameter == "storage_temp_c"]
    assert any(r.numeric_value == 8.6 and r.source_location.startswith("ColdLog!") for r in temps)
    cov = [r for r in recs if r.parameter == "log_coverage_hours"]
    assert cov and cov[0].numeric_value == 6.0


def test_scanned_image_ocr_extraction():
    cfg = load_config()
    doc, recs = ingest_single_file(FILES_DIR / "BG-2026-002_lab_report_scan.png", "TEST-AUD", cfg)
    assert doc.document_type == DocumentType.LAB_REPORT
    assert doc.extraction_status in (ExtractionStatus.PROCESSED, ExtractionStatus.PARTIALLY_PROCESSED)
    assert len(recs) >= 4
    assert any("OCR" in r.source_location for r in recs)


def test_scanned_pdf_triggers_ocr():
    cfg = load_config()
    doc, recs = ingest_single_file(FILES_DIR / "BG-2026-006_lab_report_scanned.pdf", "TEST-AUD", cfg)
    assert doc.extraction_method == "ocr_pdf"
    assert doc.document_type == DocumentType.LAB_REPORT
    assert any(r.parameter == "ph" for r in recs)


def test_corrupt_pdf_is_flagged_unparsed_not_dropped():
    cfg = load_config()
    doc, recs = ingest_single_file(FILES_DIR / "corrupt_attachment.pdf", "TEST-AUD", cfg)
    assert doc.extraction_status == ExtractionStatus.UNPARSED
    assert recs == []
    assert doc.file_hash and len(doc.file_hash) == 64

