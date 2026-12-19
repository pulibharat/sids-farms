"""Evaluation harness comparing BatchGuard outputs against manually verified ground truth."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.audit import run_audit_session
from src.config_loader import BatchGuardConfig, load_config
from src.db import Database
from src.generate_synthetic import FILES_DIR, GT_PATH, generate_synthetic_dataset


def _values_match(expected: Any, actual_str: str, actual_num: Optional[float], abs_tol: float, rel_tol: float) -> bool:
    if isinstance(expected, (int, float)):
        if actual_num is None:
            return False
        return math.isclose(float(expected), float(actual_num), abs_tol=abs_tol, rel_tol=rel_tol)
    return str(expected).strip().lower() == str(actual_str).strip().lower()


def run_evaluation(
    gt_path: Path = GT_PATH,
    files_dir: Path = FILES_DIR,
    db_path: Optional[Path] = None,
    config: Optional[BatchGuardConfig] = None,
) -> Dict[str, Any]:
    """Run full audit on synthetic dataset and calculate required evaluation metrics."""
    if not gt_path.exists() or not files_dir.exists() or not any(files_dir.iterdir()):
        generate_synthetic_dataset(force=True)

    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    cfg = config or load_config()
    eval_cfg = cfg.scoring_config.get("evaluation", {})
    abs_tol = float(eval_cfg.get("numeric_tolerance_abs", 0.05))
    rel_tol = float(eval_cfg.get("numeric_tolerance_rel", 0.01))
    manual_min_per_doc = float(eval_cfg.get("manual_minutes_per_document", 4.5))

    eval_db = Database(db_path=db_path) if db_path else Database()
    result = run_audit_session(
        input_paths=[files_dir],
        input_set_label="synthetic_evaluation_dataset",
        db=eval_db,
        config=cfg,
        reset_db=True,
    )

    docs_by_name = {d.original_filename: d for d in result["documents"]}
    records_by_doc = result["records_by_doc"]
    batches_by_id = {b.batch_id: b for b in result["batches"]}
    findings = result["findings"]

    # 1) Extraction accuracy (field-level exact / numeric tolerance)
    field_total = 0
    field_matched = 0
    field_details = []
    for doc_gt in gt.get("documents", []):
        fn = doc_gt["filename"]
        doc_obj = docs_by_name.get(fn)
        recs = records_by_doc.get(doc_obj.document_id, []) if doc_obj else []
        for param, exp_val in doc_gt.get("fields", {}).items():
            field_total += 1
            matching_recs = [r for r in recs if r.parameter == param]
            ok = any(
                _values_match(exp_val, r.normalized_value, r.numeric_value, abs_tol, rel_tol)
                for r in matching_recs
            )
            if ok:
                field_matched += 1
            best_found = matching_recs[0].normalized_value if matching_recs else "NOT_EXTRACTED"
            field_details.append(
                {
                    "filename": fn,
                    "parameter": param,
                    "expected": str(exp_val),
                    "extracted": best_found,
                    "match": ok,
                }
            )
    extraction_accuracy = round((field_matched / field_total) * 100.0, 1) if field_total else 0.0

    # 2) Violation, missing-document & review detection recall
    planted = gt.get("planted_defects", [])
    planted_detected = 0
    defect_details = []
    matched_finding_ids = set()

    for pd in planted:
        bid = pd.get("batch_id")
        rid = pd.get("rule_id")
        exp_st = pd.get("expected_status")
        src = pd.get("source")
        found = False
        for f in findings:
            if f.rule_id == rid and f.status.value == exp_st:
                if bid is None:
                    if f.source_filename == src:
                        found = True
                        matched_finding_ids.add(f.finding_id)
                        break
                elif f.batch_id == bid:
                    found = True
                    matched_finding_ids.add(f.finding_id)
                    break
        if found:
            planted_detected += 1
        defect_details.append(
            {
                "batch_id": bid or "UNLINKED",
                "rule_id": rid,
                "defect_type": pd.get("defect_type"),
                "expected_status": exp_st,
                "detected": found,
                "source": src,
            }
        )

    recall = round((planted_detected / len(planted)) * 100.0, 1) if planted else 0.0

    # 3) Precision / false-alarm rate (exclude RPT-001 multi-batch indicator meta-findings for fair 1:1 count)
    raised_non_pass = [
        f for f in findings if f.status.value in ("FAIL", "MISSING", "REVIEW") and f.rule_id != "RPT-001"
    ]
    correct_raised = sum(1 for f in raised_non_pass if f.finding_id in matched_finding_ids)
    precision = round((correct_raised / len(raised_non_pass)) * 100.0, 1) if raised_non_pass else 0.0
    false_alarm_rate = round(100.0 - precision, 1) if raised_non_pass else 0.0

    # 4) Batch-level status accuracy & confusion matrix
    gt_batches = gt.get("batches", {})
    batch_total = len(gt_batches)
    batch_correct = 0
    labels = ["PASS", "FAIL", "INCOMPLETE"]
    confusion: Dict[str, Dict[str, int]] = {exp: {act: 0 for act in labels} for exp in labels}
    batch_details = []
    for bid, b_gt in gt_batches.items():
        exp_st = b_gt["expected_status"]
        b_obj = batches_by_id.get(bid)
        act_st = b_obj.audit_status.value if b_obj else "MISSING"
        ok = act_st == exp_st
        if ok:
            batch_correct += 1
        if exp_st in confusion and act_st in confusion[exp_st]:
            confusion[exp_st][act_st] += 1
        batch_details.append(
            {
                "batch_id": bid,
                "expected_status": exp_st,
                "actual_status": act_st,
                "match": ok,
                "scenario": b_gt.get("scenario", ""),
            }
        )
    batch_accuracy = round((batch_correct / batch_total) * 100.0, 1) if batch_total else 0.0

    # 5) Manual vs automated audit-report preparation time comparison
    n_files = result["audit_run"].totals["files_ingested"]
    auto_seconds = result["audit_run"].elapsed_seconds
    manual_seconds_est = round(n_files * manual_min_per_doc * 60.0, 1)
    speedup = round(manual_seconds_est / max(auto_seconds, 0.1), 1)

    return {
        "audit_id": result["audit_run"].audit_id,
        "rules_version": cfg.rules_version,
        "files_evaluated": n_files,
        "extraction_accuracy_pct": extraction_accuracy,
        "fields_matched": field_matched,
        "fields_total": field_total,
        "detection_recall_pct": recall,
        "planted_detected": planted_detected,
        "planted_total": len(planted),
        "precision_pct": precision,
        "false_alarm_rate_pct": false_alarm_rate,
        "correct_findings": correct_raised,
        "total_non_pass_findings": len(raised_non_pass),
        "batch_status_accuracy_pct": batch_accuracy,
        "batches_correct": batch_correct,
        "batches_total": batch_total,
        "confusion_matrix": confusion,
        "automated_seconds": auto_seconds,
        "manual_minutes_per_doc_baseline": manual_min_per_doc,
        "manual_seconds_estimate": manual_seconds_est,
        "speedup_factor": speedup,
        "field_details": field_details,
        "defect_details": defect_details,
        "batch_details": batch_details,
        "manual_baseline_note": eval_cfg.get("manual_baseline_note", ""),
    }


if __name__ == "__main__":
    summary = run_evaluation()
    print(json.dumps({k: v for k, v in summary.items() if not k.endswith("_details")}, indent=2))

