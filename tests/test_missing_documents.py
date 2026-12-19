"""Tests verifying missing required documents produce MISSING and INCOMPLETE, never PASS."""

from src.config_loader import load_config
from src.models import (
    Batch,
    BatchStatus,
    DocumentRecord,
    DocumentType,
    ExtractionStatus,
    FindingStatus,
)
from src.rules_engine import compute_batch_status_and_score, evaluate_batch


def test_missing_required_documents_produce_missing_status():
    cfg = load_config()
    batch = Batch(batch_id="BG-MISS", batch_no="BG-MISS", supplier_id="SUP-C", product="Full Cream Milk", received_at="2026-11-20")
    lab_doc = DocumentRecord(
        document_id="D-LAB",
        batch_id="BG-MISS",
        supplier_id="SUP-C",
        document_type=DocumentType.LAB_REPORT,
        original_filename="lab.pdf",
        stored_path="lab.pdf",
        file_hash="c" * 64,
        extraction_status=ExtractionStatus.PROCESSED,
        avg_confidence=0.98,
    )
    findings = evaluate_batch(batch, [lab_doc], {"D-LAB": []}, "AUD-MISS", cfg)
    missing_rules = {f.rule_id for f in findings if f.status == FindingStatus.MISSING}
    assert "DOC-002" in missing_rules
    assert "DOC-003" in missing_rules
    assert "DOC-004" in missing_rules
    assert "DOC-005" in missing_rules

    status, score = compute_batch_status_and_score(findings, cfg)
    assert status == BatchStatus.INCOMPLETE
    assert score < 100.0

