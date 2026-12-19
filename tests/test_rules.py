"""Unit tests for every configurable rule operator in rules_engine.py."""

from src.config_loader import load_config
from src.models import (
    Batch,
    BatchStatus,
    DocumentRecord,
    DocumentType,
    ExtractedRecord,
    ExtractionStatus,
    FindingStatus,
    QualityRule,
    Severity,
)
from src.rules_engine import _eval_record_against_rule, compute_batch_status_and_score, evaluate_batch


def _rec(param: str, raw: str, norm: str, num=None, conf: float = 0.99, unit: str = "") -> ExtractedRecord:
    return ExtractedRecord(
        record_id=f"R-{param}",
        document_id="D1",
        field_name=param,
        parameter=param,
        raw_value=raw,
        normalized_value=norm,
        numeric_value=num,
        unit=unit,
        confidence=conf,
        source_location="Sheet1!B2",
    )


def test_min_max_range_eq_in_operators():
    r_min = QualityRule(rule_id="T1", rule_name="Min Fat", document_type="lab_report", parameter="fat_pct", operator="min", min_value=3.5)
    assert _eval_record_against_rule(r_min, _rec("fat_pct", "3.8", "3.8", 3.8), "2026-11-10")[0] == FindingStatus.PASS
    assert _eval_record_against_rule(r_min, _rec("fat_pct", "3.1", "3.1", 3.1), "2026-11-10")[0] == FindingStatus.FAIL

    r_max = QualityRule(rule_id="T2", rule_name="Max Temp", document_type="cold_storage_log", parameter="storage_temp_c", operator="max", max_value=4.0)
    assert _eval_record_against_rule(r_max, _rec("storage_temp_c", "4.0", "4.0", 4.0), "2026-11-10")[0] == FindingStatus.PASS
    assert _eval_record_against_rule(r_max, _rec("storage_temp_c", "4.5", "4.5", 4.5), "2026-11-10")[0] == FindingStatus.FAIL

    r_range = QualityRule(rule_id="T3", rule_name="pH", document_type="lab_report", parameter="ph", operator="range", min_value=6.5, max_value=6.8)
    assert _eval_record_against_rule(r_range, _rec("ph", "6.5", "6.5", 6.5), "2026-11-10")[0] == FindingStatus.PASS
    assert _eval_record_against_rule(r_range, _rec("ph", "6.9", "6.9", 6.9), "2026-11-10")[0] == FindingStatus.FAIL

    r_in = QualityRule(rule_id="T4", rule_name="Antibiotic", document_type="lab_report", parameter="antibiotic_residue", operator="in", allowed_values=["Negative"])
    assert _eval_record_against_rule(r_in, _rec("antibiotic_residue", "Negative", "Negative"), "2026-11-10")[0] == FindingStatus.PASS
    assert _eval_record_against_rule(r_in, _rec("antibiotic_residue", "Positive", "Positive"), "2026-11-10")[0] == FindingStatus.FAIL

    r_eq = QualityRule(rule_id="T5", rule_name="Eq", document_type="lab_report", parameter="status", operator="eq", limit_value="OK")
    assert _eval_record_against_rule(r_eq, _rec("status", "OK", "OK"), "2026-11-10")[0] == FindingStatus.PASS
    assert _eval_record_against_rule(r_eq, _rec("status", "BAD", "BAD"), "2026-11-10")[0] == FindingStatus.FAIL

    r_dt = QualityRule(rule_id="T6", rule_name="Expiry", document_type="supplier_doc", parameter="valid_until", operator="date_not_before_batch")
    assert _eval_record_against_rule(r_dt, _rec("valid_until", "2027-01-01", "2027-01-01"), "2026-11-10")[0] == FindingStatus.PASS
    assert _eval_record_against_rule(r_dt, _rec("valid_until", "2026-10-01", "2026-10-01"), "2026-11-10")[0] == FindingStatus.FAIL


def test_low_confidence_never_auto_passes():
    cfg = load_config()
    batch = Batch(batch_id="BG-LOW", batch_no="BG-LOW", supplier_id="SUP-A", product="Fresh Whole Milk", received_at="2026-11-10")
    doc = DocumentRecord(
        document_id="D1",
        batch_id="BG-LOW",
        supplier_id="SUP-A",
        document_type=DocumentType.LAB_REPORT,
        original_filename="scan.png",
        stored_path="scan.png",
        file_hash="b" * 64,
        extraction_status=ExtractionStatus.PARTIALLY_PROCESSED,
        avg_confidence=0.50,
    )
    recs = {"D1": [_rec("antibiotic_residue", "Negative", "Negative", conf=0.45)]}
    findings = evaluate_batch(batch, [doc], recs, "AUD-TEST", cfg)
    ab_finding = next(f for f in findings if f.rule_id == "LAB-001")
    assert ab_finding.status == FindingStatus.REVIEW
    status, _ = compute_batch_status_and_score(findings, cfg)
    assert status == BatchStatus.INCOMPLETE

