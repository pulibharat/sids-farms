"""Tests for batch/supplier matching, conflict detection, and unlinked review routing."""

from src.matching import link_documents_to_batches_and_suppliers
from src.models import DocumentRecord, DocumentType, ExtractedRecord, ExtractionStatus


def _make_doc(doc_id: str, filename: str, doc_type: DocumentType = DocumentType.LAB_REPORT) -> DocumentRecord:
    return DocumentRecord(
        document_id=doc_id,
        document_type=doc_type,
        original_filename=filename,
        stored_path=filename,
        file_hash="a" * 64,
        extraction_status=ExtractionStatus.PROCESSED,
    )


def _rec(doc_id: str, param: str, val: str) -> ExtractedRecord:
    return ExtractedRecord(
        record_id=f"{doc_id}-{param}",
        document_id=doc_id,
        field_name=param,
        parameter=param,
        raw_value=val,
        normalized_value=val,
        source_location="page 1",
    )


def test_explicit_match_links_batch_and_supplier():
    d1 = _make_doc("D1", "lab.pdf")
    recs = {"D1": [_rec("D1", "batch_id", "bg 2026 099"), _rec("D1", "supplier_id", "SUP-A")]}
    sups, batches, issues = link_documents_to_batches_and_suppliers([d1], recs)
    assert d1.batch_id == "BG-2026-099"
    assert d1.supplier_id == "SUP-A"
    assert len(batches) == 1 and batches[0].supplier_id == "SUP-A"
    assert len(sups) == 1
    assert issues == []


def test_conflicting_suppliers_emit_conflict_issue():
    d1 = _make_doc("D1", "lab.pdf", DocumentType.LAB_REPORT)
    d2 = _make_doc("D2", "col.xlsx", DocumentType.COLLECTION_READING)
    recs = {
        "D1": [_rec("D1", "batch_id", "BG-2026-050"), _rec("D1", "supplier_id", "SUP-C")],
        "D2": [_rec("D2", "batch_id", "BG-2026-050"), _rec("D2", "supplier_id", "SUP-A")],
    }
    _, _, issues = link_documents_to_batches_and_suppliers([d1, d2], recs)
    assert any(i["type"] == "linkage_conflict" and i["batch_id"] == "BG-2026-050" for i in issues)


def test_filename_only_hint_is_not_silently_linked():
    d1 = _make_doc("D1", "BG-2026-077_mystery.pdf")
    recs = {"D1": []}
    _, batches, issues = link_documents_to_batches_and_suppliers([d1], recs)
    assert d1.batch_id is None
    assert batches == []
    assert any(i["type"] == "unlinked" for i in issues)

