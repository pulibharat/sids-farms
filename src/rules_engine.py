"""Deterministic configurable rules engine for BatchGuard."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from src.config_loader import BatchGuardConfig
from src.models import (
    Batch,
    BatchStatus,
    DocumentRecord,
    ExtractedRecord,
    ExtractionStatus,
    Finding,
    FindingStatus,
    QualityRule,
    ReviewStatus,
    Severity,
)
from src.normalize import parse_datetime_obj


def _applies(applicability: List[str], target: Optional[str]) -> bool:
    if not applicability or "*" in applicability:
        return True
    if not target:
        return False
    low = target.lower()
    return any(item.lower() == low for item in applicability)


def _eval_record_against_rule(
    rule: QualityRule, rec: ExtractedRecord, batch_date: Optional[str]
) -> Tuple[FindingStatus, str]:
    """Evaluate a single ExtractedRecord deterministically against a QualityRule."""
    op = rule.operator

    # Numeric rules
    if op in ("min", "max", "range"):
        if rec.numeric_value is None:
            return FindingStatus.REVIEW, f"Could not parse numeric value from '{rec.raw_value}'."
        val = rec.numeric_value
        if op == "min" and rule.min_value is not None:
            ok = val >= rule.min_value
            return (
                (FindingStatus.PASS, f"Value {val:g} {rec.unit} meets minimum >= {rule.min_value}.")
                if ok
                else (FindingStatus.FAIL, f"Value {val:g} {rec.unit} is below minimum {rule.min_value}.")
            )
        if op == "max" and rule.max_value is not None:
            ok = val <= rule.max_value
            return (
                (FindingStatus.PASS, f"Value {val:g} {rec.unit} meets maximum <= {rule.max_value}.")
                if ok
                else (FindingStatus.FAIL, f"Value {val:g} {rec.unit} exceeds maximum {rule.max_value}.")
            )
        if op == "range" and rule.min_value is not None and rule.max_value is not None:
            ok = rule.min_value <= val <= rule.max_value
            return (
                (FindingStatus.PASS, f"Value {val:g} {rec.unit} is within [{rule.min_value}, {rule.max_value}].")
                if ok
                else (FindingStatus.FAIL, f"Value {val:g} {rec.unit} is outside allowed range [{rule.min_value}, {rule.max_value}].")
            )

    # Equality check
    if op == "eq":
        expected = str(rule.limit_value).strip().lower()
        found = str(rec.normalized_value).strip().lower()
        if found == expected:
            return FindingStatus.PASS, f"Value '{rec.normalized_value}' matches required '{rule.limit_value}'."
        return FindingStatus.FAIL, f"Value '{rec.normalized_value}' does not match required '{rule.limit_value}'."

    # Allowed set of values
    if op == "in":
        allowed = [a.strip().lower() for a in rule.allowed_values]
        found = str(rec.normalized_value).strip().lower()
        if found in allowed:
            return FindingStatus.PASS, f"Value '{rec.normalized_value}' is in allowed set {rule.allowed_values}."
        # Also catch raw match just in case
        if str(rec.raw_value).strip().lower() in allowed:
            return FindingStatus.PASS, f"Raw value '{rec.raw_value}' is in allowed set {rule.allowed_values}."
        return FindingStatus.FAIL, f"Value '{rec.normalized_value}' (raw: '{rec.raw_value}') is not in allowed set {rule.allowed_values}."

    # Presence check
    if op == "not_empty":
        if str(rec.normalized_value).strip():
            return FindingStatus.PASS, f"Present: '{rec.normalized_value}'."
        return FindingStatus.MISSING, "Required field is empty."

    # Date validity check
    if op == "date_not_before_batch":
        doc_dt = parse_datetime_obj(rec.normalized_value)
        bat_dt = parse_datetime_obj(batch_date) if batch_date else None
        if not doc_dt:
            return FindingStatus.REVIEW, f"Could not parse expiry date from '{rec.raw_value}'."
        if not bat_dt:
            return FindingStatus.REVIEW, "Batch received date unavailable for expiry comparison."
        if doc_dt.date() >= bat_dt.date():
            return FindingStatus.PASS, f"Valid until {doc_dt.strftime('%Y-%m-%d')} (batch date {bat_dt.strftime('%Y-%m-%d')})."
        return FindingStatus.FAIL, f"Expired on {doc_dt.strftime('%Y-%m-%d')} before batch date {bat_dt.strftime('%Y-%m-%d')}."

    return FindingStatus.REVIEW, f"Unsupported rule operator '{op}'."


def _pick_representative_record(
    rule: QualityRule, candidates: List[Tuple[ExtractedRecord, DocumentRecord, FindingStatus, str]]
) -> Tuple[ExtractedRecord, DocumentRecord, FindingStatus, str]:
    """
    When multiple records match a rule (e.g., hourly cold-storage Excel rows),
    pick the first FAIL if any, else REVIEW if any, else the tightest boundary value.
    """
    fails = [c for c in candidates if c[2] == FindingStatus.FAIL]
    if fails:
        if rule.operator in ("max",):
            return max(fails, key=lambda c: c[0].numeric_value if c[0].numeric_value is not None else -1e18)
        if rule.operator in ("min",):
            return min(fails, key=lambda c: c[0].numeric_value if c[0].numeric_value is not None else 1e18)
        return fails[0]

    reviews = [c for c in candidates if c[2] == FindingStatus.REVIEW]
    if reviews:
        return reviews[0]

    passes = [c for c in candidates if c[2] == FindingStatus.PASS]
    if passes:
        if rule.operator == "max":
            return max(passes, key=lambda c: c[0].numeric_value if c[0].numeric_value is not None else -1e18)
        if rule.operator == "min":
            return min(passes, key=lambda c: c[0].numeric_value if c[0].numeric_value is not None else 1e18)
        return passes[0]

    return candidates[0]


def evaluate_batch(
    batch: Batch,
    batch_docs: List[DocumentRecord],
    records_by_doc: Dict[str, List[ExtractedRecord]],
    audit_id: str,
    config: BatchGuardConfig,
) -> List[Finding]:
    """Evaluate required documents and all applicable quality rules for one batch."""
    findings: List[Finding] = []
    min_conf = config.min_confidence_for_auto_pass
    now_iso = datetime.utcnow().isoformat()

    # 1) Required document completeness checks
    present_doc_types = {d.document_type.value for d in batch_docs}
    docs_by_type: Dict[str, List[DocumentRecord]] = {}
    for d in batch_docs:
        docs_by_type.setdefault(d.document_type.value, []).append(d)

    for req in config.required_documents:
        if not req.required:
            continue
        if not _applies(req.product_applicability, batch.product):
            continue
        if not _applies(req.supplier_applicability, batch.supplier_id):
            continue

        if req.document_type not in present_doc_types:
            findings.append(
                Finding(
                    finding_id=f"FND-{uuid.uuid4().hex[:8].upper()}",
                    audit_id=audit_id,
                    batch_id=batch.batch_id,
                    supplier_id=batch.supplier_id,
                    rule_id=req.rule_id,
                    rule_name=req.rule_name,
                    rule_version=config.doc_policy_metadata.get("policy_version", config.rules_version),
                    category=req.category,
                    severity=req.severity,
                    status=FindingStatus.MISSING,
                    expected=f"At least 1 '{req.document_type}' document",
                    found="Not found in uploaded evidence",
                    message=f"Required document type '{req.document_type}' is missing for batch {batch.batch_id}.",
                    review_status=ReviewStatus.OPEN,
                    created_at=now_iso,
                )
            )
        else:
            matched_doc = docs_by_type[req.document_type][0]
            if matched_doc.extraction_status == ExtractionStatus.UNPARSED:
                findings.append(
                    Finding(
                        finding_id=f"FND-{uuid.uuid4().hex[:8].upper()}",
                        audit_id=audit_id,
                        batch_id=batch.batch_id,
                        supplier_id=batch.supplier_id,
                        rule_id=req.rule_id,
                        rule_name=req.rule_name,
                        rule_version=config.doc_policy_metadata.get("policy_version", config.rules_version),
                        category=req.category,
                        severity=req.severity,
                        status=FindingStatus.REVIEW,
                        expected=f"Readable '{req.document_type}' document",
                        found=f"Unparsed: {matched_doc.original_filename}",
                        message=f"Document '{matched_doc.original_filename}' could not be parsed cleanly. Manual review required.",
                        document_id=matched_doc.document_id,
                        source_filename=matched_doc.original_filename,
                        source_location="file-level",
                        confidence=matched_doc.avg_confidence,
                        review_status=ReviewStatus.OPEN,
                        created_at=now_iso,
                    )
                )
            else:
                findings.append(
                    Finding(
                        finding_id=f"FND-{uuid.uuid4().hex[:8].upper()}",
                        audit_id=audit_id,
                        batch_id=batch.batch_id,
                        supplier_id=batch.supplier_id,
                        rule_id=req.rule_id,
                        rule_name=req.rule_name,
                        rule_version=config.doc_policy_metadata.get("policy_version", config.rules_version),
                        category=req.category,
                        severity=req.severity,
                        status=FindingStatus.PASS,
                        expected=f"At least 1 '{req.document_type}' document",
                        found=f"Present: {matched_doc.original_filename}",
                        message=f"Required document '{matched_doc.original_filename}' received ({matched_doc.extraction_status.value}).",
                        document_id=matched_doc.document_id,
                        source_filename=matched_doc.original_filename,
                        source_location=f"{matched_doc.page_count} page(s)/sheet(s)",
                        confidence=matched_doc.avg_confidence,
                        review_status=ReviewStatus.NOT_REQUIRED,
                        created_at=now_iso,
                    )
                )

    # 2) Parameter-level quality rules
    for rule in config.quality_rules:
        if not _applies(rule.product_applicability, batch.product):
            continue
        if not _applies(rule.supplier_applicability, batch.supplier_id):
            continue

        # Only evaluate parameter rules against documents of matching doc type present in batch
        relevant_docs = docs_by_type.get(rule.document_type, [])
        if not relevant_docs:
            # Missing entire document is already captured by required_documents check above
            continue

        candidates: List[Tuple[ExtractedRecord, DocumentRecord, FindingStatus, str]] = []
        for doc in relevant_docs:
            for rec in records_by_doc.get(doc.document_id, []):
                if rec.parameter == rule.parameter:
                    status, msg = _eval_record_against_rule(rule, rec, batch.received_at)
                    # Never auto-pass low-confidence extraction!
                    if status == FindingStatus.PASS and rec.confidence < min_conf:
                        status = FindingStatus.REVIEW
                        msg = (
                            f"Low extraction confidence ({rec.confidence:.2f} < {min_conf:.2f}) — "
                            f"cannot auto-pass '{rec.normalized_value}'. Verify source document."
                        )
                    elif status == FindingStatus.FAIL and rec.confidence < min_conf:
                        # Low confidence potential failure -> route to human review
                        status = FindingStatus.REVIEW
                        msg = (
                            f"Low extraction confidence ({rec.confidence:.2f} < {min_conf:.2f}) on "
                            f"apparent violation '{rec.raw_value}'. Verify before confirming fail."
                        )
                    candidates.append((rec, doc, status, msg))

        if not candidates:
            if rule.required:
                primary_doc = relevant_docs[0]
                findings.append(
                    Finding(
                        finding_id=f"FND-{uuid.uuid4().hex[:8].upper()}",
                        audit_id=audit_id,
                        batch_id=batch.batch_id,
                        supplier_id=batch.supplier_id,
                        rule_id=rule.rule_id,
                        rule_name=rule.rule_name,
                        rule_version=rule.rule_version,
                        category=rule.category,
                        severity=rule.severity,
                        status=FindingStatus.MISSING,
                        expected=rule.expected_display(),
                        found="Parameter not found",
                        unit=rule.unit,
                        message=f"Required parameter '{rule.parameter}' was not found in {primary_doc.original_filename}.",
                        document_id=primary_doc.document_id,
                        source_filename=primary_doc.original_filename,
                        source_location="document-level",
                        confidence=primary_doc.avg_confidence,
                        review_status=ReviewStatus.OPEN,
                        created_at=now_iso,
                    )
                )
            continue

        best_rec, best_doc, best_status, best_msg = _pick_representative_record(rule, candidates)
        extra_note = ""
        if len(candidates) > 1:
            fail_cnt = sum(1 for c in candidates if c[2] == FindingStatus.FAIL)
            extra_note = f" (checked {len(candidates)} rows; {fail_cnt} violation(s))"

        found_disp = best_rec.normalized_value
        if best_rec.raw_value and best_rec.raw_value != best_rec.normalized_value:
            found_disp = f"{best_rec.normalized_value} (raw: {best_rec.raw_value})"

        findings.append(
            Finding(
                finding_id=f"FND-{uuid.uuid4().hex[:8].upper()}",
                audit_id=audit_id,
                batch_id=batch.batch_id,
                supplier_id=batch.supplier_id,
                rule_id=rule.rule_id,
                rule_name=rule.rule_name,
                rule_version=rule.rule_version,
                category=rule.category,
                severity=rule.severity,
                status=best_status,
                expected=rule.expected_display(),
                found=found_disp,
                unit=best_rec.unit or rule.unit,
                message=f"{best_msg}{extra_note}",
                document_id=best_doc.document_id,
                source_filename=best_doc.original_filename,
                source_location=best_rec.source_location,
                confidence=best_rec.confidence,
                review_status=(
                    ReviewStatus.NOT_REQUIRED
                    if best_status == FindingStatus.PASS
                    else ReviewStatus.OPEN
                ),
                created_at=now_iso,
            )
        )

    return findings


def compute_batch_status_and_score(
    findings: List[Finding], config: BatchGuardConfig
) -> Tuple[BatchStatus, float]:
    """Compute overall batch status and 0-100 score strictly from scoring_config.yaml."""
    policy = config.scoring_config.get("batch_status_policy", {})
    fail_severities = {s.lower() for s in policy.get("fail_on_severities", ["critical"])}
    fail_on_major_gte = int(policy.get("fail_on_major_count_gte", 99))
    incomplete_on_missing = bool(policy.get("incomplete_on_missing", True))
    incomplete_on_review = bool(policy.get("incomplete_on_review", True))

    formula = config.scoring_config.get("batch_score_formula", {})
    base = float(formula.get("base_score", 100.0))
    penalties = formula.get("penalties", {})

    crit_fail = 0
    major_fail = 0
    minor_fail = 0
    missing = 0
    review = 0

    for f in findings:
        if f.status == FindingStatus.FAIL:
            if f.severity == Severity.CRITICAL:
                crit_fail += 1
            elif f.severity == Severity.MAJOR:
                major_fail += 1
            else:
                minor_fail += 1
        elif f.status == FindingStatus.MISSING:
            missing += 1
        elif f.status == FindingStatus.REVIEW:
            review += 1

    # Status decision
    if any(
        f.status == FindingStatus.FAIL and f.severity.value.lower() in fail_severities
        for f in findings
    ):
        status = BatchStatus.FAIL
    elif major_fail >= fail_on_major_gte:
        status = BatchStatus.FAIL
    elif (incomplete_on_missing and missing > 0) or (incomplete_on_review and review > 0):
        status = BatchStatus.INCOMPLETE
    elif major_fail > 0 or minor_fail > 0:
        status = BatchStatus.FAIL
    else:
        status = BatchStatus.PASS

    score = base
    score -= crit_fail * float(penalties.get("critical_fail", 25.0))
    score -= major_fail * float(penalties.get("major_fail", 12.0))
    score -= minor_fail * float(penalties.get("minor_fail", 5.0))
    score -= missing * float(penalties.get("missing", 15.0))
    score -= review * float(penalties.get("review", 8.0))
    score = round(max(0.0, min(100.0, score)), 1)

    return status, score

