"""Tests for batch and supplier PDF/CSV report generation."""

from src.config_loader import load_config
from src.report import (
    generate_batch_csv,
    generate_batch_pdf,
    generate_supplier_csv,
    generate_supplier_pdf,
)


def test_batch_pdf_and_csv_generation():
    cfg = load_config()
    batch = {
        "batch_id": "BG-2026-003",
        "product": "Toned Milk",
        "supplier_id": "SUP-B",
        "supplier_name": "Deccan Chilling Unit (SYNTHETIC)",
        "received_at": "2026-11-15",
        "audit_status": "FAIL",
        "score": 45.0,
    }
    findings = [
        {
            "audit_id": "AUD-1",
            "rule_id": "LAB-001",
            "rule_name": "Antibiotic Residue Screen",
            "rule_version": "0.1.0-synthetic",
            "severity": "critical",
            "status": "FAIL",
            "expected": "in {Negative}",
            "found": "Positive",
            "unit": "qualitative",
            "source_filename": "lab.pdf",
            "source_location": "page 1 / table 2 / row 2",
            "confidence": 0.98,
            "review_status": "open",
            "review_notes": "",
            "message": "Antibiotic residue positive.",
        }
    ]
    docs = [
        {
            "original_filename": "lab.pdf",
            "document_type": "lab_report",
            "extraction_status": "processed",
            "extraction_method": "native_pdf",
            "page_count": 1,
            "avg_confidence": 0.98,
            "file_hash": "d" * 64,
        }
    ]
    pdf_bytes = generate_batch_pdf(batch, findings, docs, config=cfg)
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 1000

    csv_bytes = generate_batch_csv(batch, findings, docs)
    csv_text = csv_bytes.decode("utf-8")
    assert "BG-2026-003" in csv_text
    assert "page 1 / table 2 / row 2" in csv_text


def test_supplier_pdf_and_csv_generation():
    cfg = load_config()
    metric = {
        "supplier_id": "SUP-B",
        "supplier_name": "Deccan Chilling Unit (SYNTHETIC)",
        "batches_audited": 2,
        "pass_rate": 0.0,
        "score": 25.0,
        "fail_count": 4,
        "missing_count": 0,
        "review_count": 0,
        "repeat_failure_categories": [
            {
                "category": "Cold Chain - Storage Temp",
                "batch_count": 2,
                "affected_batches": [
                    {"batch_id": "BG-2026-003", "date": "2026-11-15"},
                    {"batch_id": "BG-2026-004", "date": "2026-11-18"},
                ],
            }
        ],
    }
    batches = [{"batch_id": "BG-2026-003", "product": "Toned Milk", "received_at": "2026-11-15", "audit_status": "FAIL", "score": 40.0}]
    findings = [{"batch_id": "BG-2026-003", "rule_id": "CLD-001", "category": "Cold Chain - Storage Temp", "severity": "critical", "status": "FAIL", "expected": "<= 4.0 C", "found": "8.6", "source_filename": "cold.xlsx", "source_location": "ColdLog!B13", "message": "Temp excursion"}]

    pdf_bytes = generate_supplier_pdf(metric, batches, findings, config=cfg)
    assert pdf_bytes.startswith(b"%PDF")
    csv_bytes = generate_supplier_csv(metric, batches, findings)
    assert "ColdLog!B13" in csv_bytes.decode("utf-8")

