"""Batch and supplier matching with explicit-ID-first logic and conflict flagging."""

from __future__ import annotations

import re
from collections import Counter
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from src.models import Batch, DocumentRecord, ExtractedRecord, ExtractionStatus, Supplier
from src.normalize import (
    SUPPLIER_NAME_MAP,
    normalize_batch_id,
    normalize_date,
    normalize_product,
    normalize_supplier_id,
)


def _find_batch_ids_in_text(text: str) -> List[str]:
    if not text:
        return []
    hits = set()
    for m in re.finditer(r"\b(BG)[\s\-_/]?(\d{4})[\s\-_/]?(\d{3,4})\b", text.upper()):
        hits.add(f"{m.group(1)}-{m.group(2)}-{m.group(3)}")
    return sorted(hits)


def link_documents_to_batches_and_suppliers(
    documents: List[DocumentRecord],
    records_by_doc: Dict[str, List[ExtractedRecord]],
    source_folder: str = "",
) -> Tuple[List[Supplier], List[Batch], List[Dict]]:
    """
    Link each document & extracted record to a batch and supplier.
    Uses explicit IDs first; flags missing, ambiguous, or conflicting links for human review.

    Returns (suppliers, batches, linkage_issues).
    """
    suppliers_map: Dict[str, Supplier] = {}
    batches_map: Dict[str, Batch] = {}
    batch_supplier_votes: Dict[str, List[Tuple[str, str, str]]] = {}  # batch_id -> [(supplier_id, filename, loc)]
    batch_products: Dict[str, List[str]] = {}
    batch_dates: Dict[str, List[str]] = {}
    linkage_issues: List[Dict] = []

    for doc in documents:
        recs = records_by_doc.get(doc.document_id, [])

        # 1) Explicit batch_id extracted records
        explicit_batch_ids = sorted(
            {
                normalize_batch_id(r.normalized_value) or normalize_batch_id(r.raw_value)
                for r in recs
                if r.parameter == "batch_id"
                and (normalize_batch_id(r.normalized_value) or normalize_batch_id(r.raw_value))
            }
        )

        # 2) Fallback: scan full text preview for explicit batch ID pattern
        text_batch_ids = _find_batch_ids_in_text(doc.raw_text_preview)
        # 3) Weak hint: filename only (flagged as ambiguous/review if no explicit ID in content!)
        fn_batch_id = normalize_batch_id(doc.original_filename)

        chosen_batch_id: Optional[str] = None
        if len(explicit_batch_ids) == 1:
            chosen_batch_id = explicit_batch_ids[0]
            doc.linkage_status = "linked_explicit"
        elif len(explicit_batch_ids) > 1:
            doc.linkage_status = "ambiguous_batch"
            doc.extraction_status = ExtractionStatus.PARTIALLY_PROCESSED
            linkage_issues.append(
                {
                    "type": "ambiguous_batch",
                    "document_id": doc.document_id,
                    "source_filename": doc.original_filename,
                    "batch_id": None,
                    "supplier_id": None,
                    "expected": "Single unambiguous batch ID per document",
                    "found": f"Multiple batch IDs found: {', '.join(explicit_batch_ids)}",
                    "message": "Document references multiple batch IDs. Routed to human review instead of guessing.",
                    "confidence": doc.avg_confidence,
                }
            )
        elif len(text_batch_ids) == 1:
            chosen_batch_id = text_batch_ids[0]
            doc.linkage_status = "linked_text"
        elif fn_batch_id:
            # Do NOT silently link by filename alone — mark ambiguous for human review!
            doc.linkage_status = "ambiguous_filename_only"
            chosen_batch_id = None
            linkage_issues.append(
                {
                    "type": "unlinked",
                    "document_id": doc.document_id,
                    "source_filename": doc.original_filename,
                    "batch_id": None,
                    "supplier_id": None,
                    "expected": "Explicit Batch ID inside document content",
                    "found": f"No content Batch ID (filename hint only: {fn_batch_id})",
                    "message": "Filename suggests a batch, but no explicit Batch ID was verified in content. Queued for review.",
                    "confidence": doc.avg_confidence,
                }
            )
        else:
            doc.linkage_status = "unlinked"
            if doc.extraction_status != ExtractionStatus.UNPARSED:
                doc.extraction_status = ExtractionStatus.UNLINKED
            linkage_issues.append(
                {
                    "type": "unlinked",
                    "document_id": doc.document_id,
                    "source_filename": doc.original_filename,
                    "batch_id": None,
                    "supplier_id": None,
                    "expected": "Explicit Batch ID inside document",
                    "found": "No Batch ID found" if doc.extraction_status != ExtractionStatus.UNPARSED else "Unparsed / unreadable document",
                    "message": (
                        "Document could not be parsed cleanly and has no verified batch link."
                        if doc.extraction_status == ExtractionStatus.UNPARSED
                        else "No batch ID detected in document; left unlinked and routed to review queue."
                    ),
                    "confidence": doc.avg_confidence,
                }
            )

        # Extract supplier ID & name
        sup_id: Optional[str] = None
        sup_name: Optional[str] = None
        sup_loc = "document content"
        for r in recs:
            if r.parameter == "supplier_id":
                sid, sname = normalize_supplier_id(r.raw_value)
                if sid:
                    sup_id, sup_name, sup_loc = sid, sname, r.source_location
                    break
        if not sup_id:
            for r in recs:
                if r.parameter == "supplier_name":
                    sid, sname = normalize_supplier_id(r.raw_value)
                    if sid:
                        sup_id, sup_name, sup_loc = sid, sname, r.source_location
                        break
        if not sup_id:
            sid, sname = normalize_supplier_id(doc.raw_text_preview)
            if sid:
                sup_id, sup_name = sid, sname

        if sup_id and sup_id not in suppliers_map:
            known = SUPPLIER_NAME_MAP.get(sup_id.lower())
            final_name = known[1] if known else (sup_name or sup_id)
            suppliers_map[sup_id] = Supplier(
                supplier_id=sup_id,
                supplier_name=final_name,
                source_centre=final_name,
                reference_code=sup_id,
            )

        doc.batch_id = chosen_batch_id
        doc.supplier_id = sup_id

        # Propagate links down to extracted records
        for r in recs:
            r.batch_id = chosen_batch_id
            r.supplier_id = sup_id

        if chosen_batch_id:
            if sup_id:
                batch_supplier_votes.setdefault(chosen_batch_id, []).append(
                    (sup_id, doc.original_filename, sup_loc)
                )
            for r in recs:
                if r.parameter == "product" and r.normalized_value:
                    batch_products.setdefault(chosen_batch_id, []).append(
                        normalize_product(r.normalized_value) or r.normalized_value
                    )
                if r.parameter in ("record_date", "timestamp") and r.normalized_value:
                    dt = normalize_date(r.normalized_value)
                    if dt:
                        batch_dates.setdefault(chosen_batch_id, []).append(dt[:10])

    # Build Batch objects and check supplier ID conflicts
    all_batch_ids = sorted(
        {d.batch_id for d in documents if d.batch_id}
    )
    now_iso = datetime.utcnow().isoformat()

    for bid in all_batch_ids:
        votes = batch_supplier_votes.get(bid, [])
        distinct_sups = sorted({v[0] for v in votes})
        primary_sup: Optional[str] = None

        if len(distinct_sups) == 1:
            primary_sup = distinct_sups[0]
        elif len(distinct_sups) > 1:
            # Pick majority only as display label, ALWAYS emit a critical conflict finding!
            counter = Counter(v[0] for v in votes)
            primary_sup = counter.most_common(1)[0][0]
            detail = "; ".join(f"{sid} ({fn} @ {loc})" for sid, fn, loc in votes)
            linkage_issues.append(
                {
                    "type": "linkage_conflict",
                    "document_id": None,
                    "source_filename": ", ".join(sorted({v[1] for v in votes})),
                    "source_location": "; ".join(f"{v[1]}:{v[2]}" for v in votes),
                    "batch_id": bid,
                    "supplier_id": primary_sup,
                    "expected": "Consistent single supplier ID across all batch documents",
                    "found": f"Conflicting suppliers: {', '.join(distinct_sups)}",
                    "message": f"Batch {bid} has conflicting supplier assignments across documents: {detail}.",
                    "confidence": 1.0,
                }
            )

        prods = batch_products.get(bid, [])
        product = Counter(prods).most_common(1)[0][0] if prods else "Fresh Whole Milk"
        dates = sorted(batch_dates.get(bid, []))
        received_at = dates[0] if dates else now_iso[:10]

        batches_map[bid] = Batch(
            batch_id=bid,
            batch_no=bid,
            supplier_id=primary_sup,
            product=product,
            received_at=received_at,
            source_folder=source_folder,
            created_at=now_iso,
            updated_at=now_iso,
        )

    return list(suppliers_map.values()), list(batches_map.values()), linkage_issues

