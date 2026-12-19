"""Supplier scorecard calculation using configurable formula and repeat-failure tracking."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Dict, List, Optional, Set, Tuple

from src.config_loader import BatchGuardConfig
from src.models import Batch, BatchStatus, Finding, FindingStatus, Supplier, SupplierMetric


def compute_supplier_scorecards(
    suppliers: List[Supplier],
    batches: List[Batch],
    findings: List[Finding],
    config: BatchGuardConfig,
) -> List[SupplierMetric]:
    """
    Compute supplier performance scorecards using ONLY linked, confirmed evidence.
    Unlinked / low-confidence REVIEW items are counted separately and never treated
    as confirmed supplier faults.
    """
    sc = config.scoring_config.get("supplier_score_formula", {})
    base = float(sc.get("base_score", 100.0))
    fail_w = float(sc.get("fail_weight_per_batch", 25.0))
    miss_w = float(sc.get("missing_weight_per_batch", 15.0))
    rev_w = float(sc.get("review_weight_per_batch", 8.0))
    repeat_pen = float(sc.get("repeat_category_penalty", 10.0))
    repeat_min_batches = int(sc.get("repeat_failure_min_batches", 2))

    batches_by_sup: Dict[str, List[Batch]] = defaultdict(list)
    batch_lookup: Dict[str, Batch] = {}
    for b in batches:
        batch_lookup[b.batch_id] = b
        if b.supplier_id:
            batches_by_sup[b.supplier_id].append(b)

    findings_by_sup: Dict[str, List[Finding]] = defaultdict(list)
    for f in findings:
        # Exclude unlinked findings (batch_id is None) from supplier fault metrics
        if not f.batch_id or not f.supplier_id:
            continue
        findings_by_sup[f.supplier_id].append(f)

    sup_map: Dict[str, Supplier] = {s.supplier_id: s for s in suppliers}
    all_sup_ids = sorted(set(sup_map.keys()) | set(batches_by_sup.keys()))
    metrics: List[SupplierMetric] = []

    for sid in all_sup_ids:
        sup = sup_map.get(sid)
        s_name = sup.supplier_name if sup else sid
        s_centre = sup.source_centre if sup else None
        s_batches = batches_by_sup.get(sid, [])
        s_findings = findings_by_sup.get(sid, [])

        b_count = len(s_batches)
        b_pass = sum(1 for b in s_batches if b.audit_status == BatchStatus.PASS)
        b_fail = sum(1 for b in s_batches if b.audit_status == BatchStatus.FAIL)
        b_inc = sum(1 for b in s_batches if b.audit_status in (BatchStatus.INCOMPLETE, BatchStatus.REVIEW))

        pass_cnt = sum(1 for f in s_findings if f.status == FindingStatus.PASS)
        fail_cnt = sum(1 for f in s_findings if f.status == FindingStatus.FAIL)
        miss_cnt = sum(1 for f in s_findings if f.status == FindingStatus.MISSING)
        rev_cnt = sum(1 for f in s_findings if f.status == FindingStatus.REVIEW)

        # Group confirmed FAIL (and MISSING) findings by category across distinct batches
        cat_batches: Dict[str, Set[Tuple[str, str]]] = defaultdict(set)
        for f in s_findings:
            if f.status == FindingStatus.FAIL and f.batch_id:
                b_obj = batch_lookup.get(f.batch_id)
                b_date = b_obj.received_at if b_obj and b_obj.received_at else ""
                cat_batches[f.category].add((f.batch_id, b_date))

        repeat_cats = []
        for cat, bid_dates in sorted(cat_batches.items()):
            if len(bid_dates) >= repeat_min_batches:
                affected = [
                    {"batch_id": bid, "date": dt}
                    for bid, dt in sorted(bid_dates)
                ]
                repeat_cats.append(
                    {
                        "category": cat,
                        "batch_count": len(bid_dates),
                        "affected_batches": affected,
                    }
                )

        if b_count > 0:
            pass_rate = round((b_pass / b_count) * 100.0, 1)
            score = base
            score -= fail_w * (fail_cnt / b_count)
            score -= miss_w * (miss_cnt / b_count)
            score -= rev_w * (rev_cnt / b_count)
            score -= repeat_pen * len(repeat_cats)
            score = round(max(0.0, min(100.0, score)), 1)
            last_audited = max(
                (b.received_at or b.updated_at[:10]) for b in s_batches
            )
        else:
            pass_rate = 0.0
            score = 0.0
            last_audited = None

        metrics.append(
            SupplierMetric(
                supplier_id=sid,
                supplier_name=s_name,
                source_centre=s_centre,
                batches_audited=b_count,
                batches_passed=b_pass,
                batches_failed=b_fail,
                batches_incomplete=b_inc,
                pass_count=pass_cnt,
                fail_count=fail_cnt,
                missing_count=miss_cnt,
                review_count=rev_cnt,
                pass_rate=pass_rate,
                score=score,
                repeat_failure_categories=repeat_cats,
                last_audited_at=last_audited,
            )
        )

    return metrics

