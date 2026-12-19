"""End-to-end BatchGuard audit orchestrator."""

from __future__ import annotations

import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from src.config_loader import BatchGuardConfig, PROCESSED_DIR, ensure_data_dirs, load_config
from src.db import Database
from src.ingestion import expand_input_files, ingest_file_multi, ingest_single_file
from src.matching import link_documents_to_batches_and_suppliers
from src.models import (
    AuditRun,
    BatchStatus,
    DocumentRecord,
    ExtractedRecord,
    ExtractionStatus,
    Finding,
    FindingStatus,
    ReviewStatus,
    Severity,
)
from src.rules_engine import compute_batch_status_and_score, evaluate_batch
from src.supplier_scorecard import compute_supplier_scorecards


def run_audit_session(
    input_paths: List[Path],
    input_set_label: str = "uploaded_files",
    db: Optional[Database] = None,
    config: Optional[BatchGuardConfig] = None,
    reset_db: bool = False,
    progress_cb: Optional[Callable[[int, int, str], None]] = None,
    original_names: Optional[Dict[str, str]] = None,
) -> Dict:
    """
    Execute a full end-to-end audit session:
      1. Preserve & hash originals
      2. Extract PDFs (native + OCR fallback), images (OCR), and Excel (with cell refs)
      3. Normalize and link documents to batches & suppliers (explicit IDs first)
      4. Flag unlinked, ambiguous, unparsed, and conflicting links (never silent)
      5. Evaluate deterministic configurable rules per batch
      6. Compute batch status/scores & supplier scorecards with repeat failures
      7. Persist complete audit trail to SQLite
    """
    ensure_data_dirs()
    t0 = time.perf_counter()
    started_at = datetime.utcnow().isoformat()
    audit_id = f"AUD-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:4].upper()}"

    cfg = config or load_config()
    database = db or Database()
    if reset_db:
        database.clear_all_data()
    database.upsert_rules(cfg.quality_rules)

    # Expand folders & zip archives
    expand_dir = PROCESSED_DIR / audit_id / "extracted_zips"
    files = expand_input_files(input_paths, extract_dir=expand_dir)
    total_files = len(files)

    documents: List[DocumentRecord] = []
    records_by_doc: Dict[str, List[ExtractedRecord]] = {}
    split_events: List[Dict] = []

    for idx, fpath in enumerate(files, start=1):
        orig_name = (original_names or {}).get(str(fpath), fpath.name)
        if progress_cb:
            progress_cb(idx, total_files, f"Extracting & checking {orig_name} ({idx}/{total_files})...")
        doc_list, doc_recs_map, split_info = ingest_file_multi(
            fpath, audit_id=audit_id, config=cfg, original_filename=orig_name
        )
        documents.extend(doc_list)
        records_by_doc.update(doc_recs_map)
        if split_info:
            split_events.append(split_info)

    if progress_cb:
        progress_cb(total_files, total_files, "Linking documents to batches & suppliers...")

    suppliers, batches, linkage_issues = link_documents_to_batches_and_suppliers(
        documents, records_by_doc, source_folder=input_set_label
    )

    all_findings: List[Finding] = []
    integrity = cfg.integrity_rules
    now_iso = datetime.utcnow().isoformat()

    # Convert linkage issues into explicit findings
    for iss in linkage_issues:
        if iss["type"] == "linkage_conflict":
            all_findings.append(
                Finding(
                    finding_id=f"FND-{uuid.uuid4().hex[:8].upper()}",
                    audit_id=audit_id,
                    batch_id=iss.get("batch_id"),
                    supplier_id=iss.get("supplier_id"),
                    rule_id=integrity.get("linkage_conflict_rule_id", "LNK-001"),
                    rule_name="Batch-Supplier Linkage Consistency",
                    rule_version=cfg.rules_version,
                    category=integrity.get("linkage_conflict_category", "Data Integrity - Linkage Conflict"),
                    severity=Severity(integrity.get("linkage_conflict_severity", "critical")),
                    status=FindingStatus.FAIL,
                    expected=iss["expected"],
                    found=iss["found"],
                    message=iss["message"],
                    document_id=iss.get("document_id"),
                    source_filename=iss.get("source_filename"),
                    source_location=iss.get("source_location", "cross-document"),
                    confidence=iss.get("confidence", 1.0),
                    review_status=ReviewStatus.OPEN,
                    created_at=now_iso,
                )
            )
        else:
            all_findings.append(
                Finding(
                    finding_id=f"FND-{uuid.uuid4().hex[:8].upper()}",
                    audit_id=audit_id,
                    batch_id=iss.get("batch_id"),
                    supplier_id=iss.get("supplier_id"),
                    rule_id=integrity.get("unlinked_doc_rule_id", "LNK-002"),
                    rule_name="Document Batch Linkage Check",
                    rule_version=cfg.rules_version,
                    category="Data Integrity - Unlinked / Ambiguous",
                    severity=Severity(integrity.get("unlinked_doc_severity", "major")),
                    status=FindingStatus.REVIEW,
                    expected=iss["expected"],
                    found=iss["found"],
                    message=iss["message"],
                    document_id=iss.get("document_id"),
                    source_filename=iss.get("source_filename"),
                    source_location="document-level",
                    confidence=iss.get("confidence", 0.0),
                    review_status=ReviewStatus.OPEN,
                    created_at=now_iso,
                )
            )

    # Flag any linked unparsed / low-confidence documents explicitly for human review
    for doc in documents:
        if doc.batch_id and doc.extraction_status == ExtractionStatus.UNPARSED:
            all_findings.append(
                Finding(
                    finding_id=f"FND-{uuid.uuid4().hex[:8].upper()}",
                    audit_id=audit_id,
                    batch_id=doc.batch_id,
                    supplier_id=doc.supplier_id,
                    rule_id=integrity.get("low_confidence_rule_id", "EXT-001"),
                    rule_name="Document Readability Check",
                    rule_version=cfg.rules_version,
                    category="Extraction Quality",
                    severity=Severity(integrity.get("low_confidence_severity", "major")),
                    status=FindingStatus.REVIEW,
                    expected="Readable structured evidence",
                    found=f"Unparsed ({doc.extraction_method})",
                    message=f"Linked document '{doc.original_filename}' could not be parsed cleanly: {doc.notes}",
                    document_id=doc.document_id,
                    source_filename=doc.original_filename,
                    source_location="file-level",
                    confidence=doc.avg_confidence,
                    review_status=ReviewStatus.OPEN,
                    created_at=now_iso,
                )
            )

    # Evaluate every batch deterministically
    docs_by_batch: Dict[str, List[DocumentRecord]] = {}
    for d in documents:
        if d.batch_id:
            docs_by_batch.setdefault(d.batch_id, []).append(d)

    for b in batches:
        b_docs = docs_by_batch.get(b.batch_id, [])
        b_findings = evaluate_batch(b, b_docs, records_by_doc, audit_id=audit_id, config=cfg)
        all_findings.extend(b_findings)
        # Include linkage conflict findings belonging to this batch when computing status/score!
        all_b_findings = [f for f in all_findings if f.batch_id == b.batch_id]
        b_status, b_score = compute_batch_status_and_score(all_b_findings, cfg)
        b.audit_status = b_status
        b.score = b_score

    # Compute supplier scorecards
    supplier_metrics = compute_supplier_scorecards(suppliers, batches, all_findings, cfg)

    # Emit repeat-failure indicator findings on supplier scorecard level (informational/major)
    for sm in supplier_metrics:
        for rep in sm.repeat_failure_categories:
            affected_str = ", ".join(
                f"{a['batch_id']} ({a['date']})" for a in rep["affected_batches"]
            )
            all_findings.append(
                Finding(
                    finding_id=f"FND-{uuid.uuid4().hex[:8].upper()}",
                    audit_id=audit_id,
                    batch_id=None,
                    supplier_id=sm.supplier_id,
                    rule_id=integrity.get("repeat_failure_rule_id", "RPT-001"),
                    rule_name=f"Repeat Supplier Failure: {rep['category']}",
                    rule_version=cfg.rules_version,
                    category=rep["category"],
                    severity=Severity(integrity.get("repeat_failure_severity", "major")),
                    status=FindingStatus.FAIL,
                    expected=f"< {cfg.scoring_config.get('supplier_score_formula', {}).get('repeat_failure_min_batches', 2)} batches failing in category",
                    found=f"{rep['batch_count']} batches: {affected_str}",
                    message=f"Supplier {sm.supplier_id} ({sm.supplier_name}) shows repeat failure in '{rep['category']}' across {rep['batch_count']} batches.",
                    source_filename="Multi-batch audit history",
                    source_location=affected_str,
                    confidence=1.0,
                    review_status=ReviewStatus.OPEN,
                    created_at=now_iso,
                )
            )

    elapsed = round(time.perf_counter() - t0, 3)
    completed_at = datetime.utcnow().isoformat()

    totals = {
        "files_ingested": len(documents),
        "processed": sum(1 for d in documents if d.extraction_status == ExtractionStatus.PROCESSED),
        "partially_processed": sum(1 for d in documents if d.extraction_status == ExtractionStatus.PARTIALLY_PROCESSED),
        "unparsed": sum(1 for d in documents if d.extraction_status == ExtractionStatus.UNPARSED),
        "unlinked": sum(1 for d in documents if d.batch_id is None),
        "batches": len(batches),
        "batches_pass": sum(1 for b in batches if b.audit_status == BatchStatus.PASS),
        "batches_fail": sum(1 for b in batches if b.audit_status == BatchStatus.FAIL),
        "batches_incomplete": sum(1 for b in batches if b.audit_status == BatchStatus.INCOMPLETE),
        "findings_pass": sum(1 for f in all_findings if f.status == FindingStatus.PASS),
        "findings_fail": sum(1 for f in all_findings if f.status == FindingStatus.FAIL),
        "findings_missing": sum(1 for f in all_findings if f.status == FindingStatus.MISSING),
        "findings_review": sum(1 for f in all_findings if f.status == FindingStatus.REVIEW),
    }

    if totals["batches_fail"] > 0:
        overall_status = "FAIL"
    elif totals["batches_incomplete"] > 0 or totals["unlinked"] > 0:
        overall_status = "INCOMPLETE"
    else:
        overall_status = "PASS"

    # Persist new raw documents & extracted records to SQLite
    for s in suppliers:
        database.upsert_supplier(s)
    for d in documents:
        database.upsert_document(d)
    for recs in records_by_doc.values():
        database.insert_extracted_records(recs)

    # When keeping previous data (reset_db=False), recompute findings, batch statuses,
    # and supplier scorecards across ALL stored documents (previous + newly uploaded!)
    # so new docs merge into matching batches/product groups cleanly.
    if not reset_db:
        full = reaudit_existing_documents(db=database, config=cfg)
        full["split_events"] = split_events
        return full

    for b in batches:
        database.upsert_batch(b)
    database.replace_findings_for_audit(audit_id, all_findings)
    database.replace_supplier_metrics(supplier_metrics)

    run = AuditRun(
        audit_id=audit_id,
        input_set=input_set_label,
        started_at=started_at,
        completed_at=completed_at,
        rules_version=cfg.rules_version,
        totals=totals,
        overall_status=overall_status,
        elapsed_seconds=elapsed,
    )
    database.insert_audit_run(run)

    return {
        "audit_run": run,
        "suppliers": suppliers,
        "batches": batches,
        "documents": documents,
        "records_by_doc": records_by_doc,
        "findings": all_findings,
        "supplier_metrics": supplier_metrics,
        "split_events": split_events,
    }


def reaudit_existing_documents(
    db: Optional[Database] = None,
    config: Optional[BatchGuardConfig] = None,
) -> Dict:
    """
    Re-evaluate all already-ingested documents & extracted records in SQLite against
    the latest YAML quality rules, required-document policies, and scoring config.
    Preserves archived originals, hashes, and previously saved human-review notes.
    """
    from src.models import Batch, DocumentType, Supplier

    t0 = time.perf_counter()
    started_at = datetime.utcnow().isoformat()
    audit_id = f"REAUD-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:4].upper()}"

    cfg = config or load_config()
    database = db or Database()
    database.upsert_rules(cfg.quality_rules)

    # Carry forward any existing human-review decisions/notes keyed by (batch_id, rule_id, source_filename)
    prev_reviews: Dict[Tuple[Optional[str], str, Optional[str]], Tuple[str, str]] = {}
    for pf in database.get_findings():
        if pf.get("review_status") not in ("not_required", "open") or pf.get("review_notes"):
            prev_reviews[(pf.get("batch_id"), pf["rule_id"], pf.get("source_filename"))] = (
                pf["review_status"],
                pf.get("review_notes") or "",
            )

    raw_docs = database.get_documents()
    raw_recs = database.get_extracted_records()

    documents: List[DocumentRecord] = []
    records_by_doc: Dict[str, List[ExtractedRecord]] = {}
    for d in raw_docs:
        doc_type = (
            DocumentType(d["document_type"])
            if d["document_type"] in {dt.value for dt in DocumentType}
            else DocumentType.UNKNOWN
        )
        ext_status = (
            ExtractionStatus(d["extraction_status"])
            if d["extraction_status"] in {es.value for es in ExtractionStatus}
            else ExtractionStatus.UNPARSED
        )
        documents.append(
            DocumentRecord(
                document_id=d["document_id"],
                batch_id=d.get("batch_id"),
                supplier_id=d.get("supplier_id"),
                document_type=doc_type,
                original_filename=d["original_filename"],
                stored_path=d["stored_path"],
                file_hash=d["file_hash"],
                file_ext=d.get("file_ext") or "",
                page_count=int(d.get("page_count") or 1),
                sheet_names=d.get("sheet_names") or [],
                uploaded_at=d["uploaded_at"],
                extraction_status=ext_status,
                linkage_status=d.get("linkage_status") or "unlinked",
                extraction_method=d.get("extraction_method") or "none",
                avg_confidence=float(d.get("avg_confidence") or 0.0),
                raw_text_preview=d.get("raw_text_preview") or "",
                notes=d.get("notes") or "",
            )
        )

    for r in raw_recs:
        records_by_doc.setdefault(r["document_id"], []).append(
            ExtractedRecord(
                record_id=r["record_id"],
                document_id=r["document_id"],
                batch_id=r.get("batch_id"),
                supplier_id=r.get("supplier_id"),
                field_name=r["field_name"],
                parameter=r["parameter"],
                raw_value=r.get("raw_value") or "",
                normalized_value=r.get("normalized_value") or "",
                numeric_value=r.get("numeric_value"),
                unit=r.get("unit") or "",
                event_datetime=r.get("event_datetime"),
                confidence=float(r.get("confidence") if r.get("confidence") is not None else 1.0),
                parse_status=r.get("parse_status") or "parsed",
                source_location=r.get("source_location") or "",
            )
        )

    suppliers, batches, linkage_issues = link_documents_to_batches_and_suppliers(
        documents, records_by_doc, source_folder="reaudit_existing_db"
    )

    all_findings: List[Finding] = []
    integrity = cfg.integrity_rules
    now_iso = datetime.utcnow().isoformat()

    for iss in linkage_issues:
        if iss["type"] == "linkage_conflict":
            all_findings.append(
                Finding(
                    finding_id=f"FND-{uuid.uuid4().hex[:8].upper()}",
                    audit_id=audit_id,
                    batch_id=iss.get("batch_id"),
                    supplier_id=iss.get("supplier_id"),
                    rule_id=integrity.get("linkage_conflict_rule_id", "LNK-001"),
                    rule_name="Batch-Supplier Linkage Consistency",
                    rule_version=cfg.rules_version,
                    category=integrity.get("linkage_conflict_category", "Data Integrity - Linkage Conflict"),
                    severity=Severity(integrity.get("linkage_conflict_severity", "critical")),
                    status=FindingStatus.FAIL,
                    expected=iss["expected"],
                    found=iss["found"],
                    message=iss["message"],
                    document_id=iss.get("document_id"),
                    source_filename=iss.get("source_filename"),
                    source_location=iss.get("source_location", "cross-document"),
                    confidence=iss.get("confidence", 1.0),
                    review_status=ReviewStatus.OPEN,
                    created_at=now_iso,
                )
            )
        else:
            all_findings.append(
                Finding(
                    finding_id=f"FND-{uuid.uuid4().hex[:8].upper()}",
                    audit_id=audit_id,
                    batch_id=iss.get("batch_id"),
                    supplier_id=iss.get("supplier_id"),
                    rule_id=integrity.get("unlinked_doc_rule_id", "LNK-002"),
                    rule_name="Document Batch Linkage Check",
                    rule_version=cfg.rules_version,
                    category="Data Integrity - Unlinked / Ambiguous",
                    severity=Severity(integrity.get("unlinked_doc_severity", "major")),
                    status=FindingStatus.REVIEW,
                    expected=iss["expected"],
                    found=iss["found"],
                    message=iss["message"],
                    document_id=iss.get("document_id"),
                    source_filename=iss.get("source_filename"),
                    source_location="document-level",
                    confidence=iss.get("confidence", 0.0),
                    review_status=ReviewStatus.OPEN,
                    created_at=now_iso,
                )
            )

    docs_by_batch: Dict[str, List[DocumentRecord]] = {}
    for d in documents:
        if d.batch_id:
            docs_by_batch.setdefault(d.batch_id, []).append(d)

    for b in batches:
        b_docs = docs_by_batch.get(b.batch_id, [])
        all_findings.extend(evaluate_batch(b, b_docs, records_by_doc, audit_id=audit_id, config=cfg))
        all_b_findings = [f for f in all_findings if f.batch_id == b.batch_id]
        b.audit_status, b.score = compute_batch_status_and_score(all_b_findings, cfg)

    supplier_metrics = compute_supplier_scorecards(suppliers, batches, all_findings, cfg)
    for sm in supplier_metrics:
        for rep in sm.repeat_failure_categories:
            affected_str = ", ".join(f"{a['batch_id']} ({a['date']})" for a in rep["affected_batches"])
            all_findings.append(
                Finding(
                    finding_id=f"FND-{uuid.uuid4().hex[:8].upper()}",
                    audit_id=audit_id,
                    batch_id=None,
                    supplier_id=sm.supplier_id,
                    rule_id=integrity.get("repeat_failure_rule_id", "RPT-001"),
                    rule_name=f"Repeat Supplier Failure: {rep['category']}",
                    rule_version=cfg.rules_version,
                    category=rep["category"],
                    severity=Severity(integrity.get("repeat_failure_severity", "major")),
                    status=FindingStatus.FAIL,
                    expected=f"< {cfg.scoring_config.get('supplier_score_formula', {}).get('repeat_failure_min_batches', 2)} batches failing in category",
                    found=f"{rep['batch_count']} batches: {affected_str}",
                    message=f"Supplier {sm.supplier_id} ({sm.supplier_name}) shows repeat failure in '{rep['category']}' across {rep['batch_count']} batches.",
                    source_filename="Multi-batch audit history",
                    source_location=affected_str,
                    confidence=1.0,
                    review_status=ReviewStatus.OPEN,
                    created_at=now_iso,
                )
            )

    # Restore previous review decisions/notes where applicable
    for f in all_findings:
        prev = prev_reviews.get((f.batch_id, f.rule_id, f.source_filename))
        if prev and f.status != FindingStatus.PASS:
            f.review_status = ReviewStatus(prev[0])
            f.review_notes = prev[1]

    # Replace findings table cleanly with fresh re-audit findings
    with database.connect() as conn:
        conn.execute("DELETE FROM findings")
    database.replace_findings_for_audit(audit_id, all_findings)
    for b in batches:
        database.upsert_batch(b)
    database.replace_supplier_metrics(supplier_metrics)

    elapsed = round(time.perf_counter() - t0, 3)
    completed_at = datetime.utcnow().isoformat()
    totals = {
        "files_ingested": len(documents),
        "processed": sum(1 for d in documents if d.extraction_status == ExtractionStatus.PROCESSED),
        "partially_processed": sum(1 for d in documents if d.extraction_status == ExtractionStatus.PARTIALLY_PROCESSED),
        "unparsed": sum(1 for d in documents if d.extraction_status == ExtractionStatus.UNPARSED),
        "unlinked": sum(1 for d in documents if d.batch_id is None),
        "batches": len(batches),
        "batches_pass": sum(1 for b in batches if b.audit_status == BatchStatus.PASS),
        "batches_fail": sum(1 for b in batches if b.audit_status == BatchStatus.FAIL),
        "batches_incomplete": sum(1 for b in batches if b.audit_status == BatchStatus.INCOMPLETE),
        "findings_pass": sum(1 for f in all_findings if f.status == FindingStatus.PASS),
        "findings_fail": sum(1 for f in all_findings if f.status == FindingStatus.FAIL),
        "findings_missing": sum(1 for f in all_findings if f.status == FindingStatus.MISSING),
        "findings_review": sum(1 for f in all_findings if f.status == FindingStatus.REVIEW),
    }
    overall_status = (
        "FAIL" if totals["batches_fail"] > 0 else ("INCOMPLETE" if totals["batches_incomplete"] > 0 or totals["unlinked"] > 0 else "PASS")
    )
    run = AuditRun(
        audit_id=audit_id,
        input_set=f"reaudit (rules {cfg.rules_version})",
        started_at=started_at,
        completed_at=completed_at,
        rules_version=cfg.rules_version,
        totals=totals,
        overall_status=overall_status,
        elapsed_seconds=elapsed,
    )
    database.insert_audit_run(run)
    return {
        "audit_run": run,
        "batches": batches,
        "findings": all_findings,
        "supplier_metrics": supplier_metrics,
    }

