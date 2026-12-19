"""Deep forensic root-cause investigator and evidence-backed BatchGuard chatbot.

100% offline and deterministic: every number, timestamp, supplier conflict, delta,
and cause-and-effect link comes directly from verified SQLite audit records.
"""

from __future__ import annotations

import re
from collections import defaultdict
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from src.config_loader import BatchGuardConfig
from src.db import Database
from src.normalize import parse_datetime_obj


def _first_rec(
    recs: List[Dict[str, Any]],
    param: str,
    doc_ids: Optional[set] = None,
) -> Optional[Dict[str, Any]]:
    for r in recs:
        if r.get("parameter") == param and (doc_ids is None or r.get("document_id") in doc_ids):
            return r
    return None


def _all_recs(
    recs: List[Dict[str, Any]],
    param: str,
    doc_ids: Optional[set] = None,
) -> List[Dict[str, Any]]:
    return [
        r for r in recs
        if r.get("parameter") == param and (doc_ids is None or r.get("document_id") in doc_ids)
    ]


def _extract_cold_storage_summary(
    batch_id: str,
    docs: List[Dict[str, Any]],
    recs: List[Dict[str, Any]],
    temp_limit: float,
) -> Dict[str, Any]:
    """Assemble chronological cold-storage temperature & alarm readings for one batch."""
    cold_docs = [d for d in docs if d.get("document_type") == "cold_storage_log"]
    cold_doc_ids = {d["document_id"] for d in cold_docs}
    cold_recs = [r for r in recs if r.get("document_id") in cold_doc_ids]

    by_row: Dict[str, Dict[str, Any]] = {}
    coverage_hours: Optional[float] = None
    storage_unit: Optional[str] = None

    for r in cold_recs:
        param = r.get("parameter")
        loc = r.get("source_location") or ""
        if param == "log_coverage_hours" and r.get("numeric_value") is not None:
            coverage_hours = float(r["numeric_value"])
            continue
        if param == "storage_unit" and r.get("normalized_value"):
            storage_unit = r["normalized_value"]
            continue
        if param not in ("storage_temp_c", "alarm_status", "timestamp"):
            continue

        row_m = re.search(r"!([A-Z]+)(\d+)$", loc)
        row_key = row_m.group(2) if row_m else (r.get("event_datetime") or loc)
        entry = by_row.setdefault(
            row_key,
            {
                "timestamp": r.get("event_datetime") or "",
                "temp_c": None,
                "alarm_status": "",
                "source_location": loc,
                "document_id": r.get("document_id"),
                "source_filename": r.get("original_filename") or "",
                "breach": False,
            },
        )
        if param == "timestamp":
            entry["timestamp"] = r.get("normalized_value") or r.get("raw_value") or entry["timestamp"]
        elif param == "storage_temp_c" and r.get("numeric_value") is not None:
            val = float(r["numeric_value"])
            entry["temp_c"] = round(val, 2)
            entry["breach"] = val > temp_limit
            entry["source_location"] = loc
            entry["document_id"] = r.get("document_id")
            entry["source_filename"] = r.get("original_filename") or ""
        elif param == "alarm_status":
            entry["alarm_status"] = r.get("normalized_value") or r.get("raw_value") or ""

    readings = sorted(
        [e for e in by_row.values() if e["temp_c"] is not None or e["alarm_status"]],
        key=lambda x: (x["timestamp"], x["source_location"]),
    )
    temps = [e["temp_c"] for e in readings if e["temp_c"] is not None]
    excursions = [e for e in readings if e["breach"]]
    alarms = [e for e in readings if e["alarm_status"].lower() in ("alarm", "alert", "breach", "active")]

    return {
        "has_log": bool(cold_docs),
        "filename": cold_docs[0]["original_filename"] if cold_docs else None,
        "document_id": cold_docs[0]["document_id"] if cold_docs else None,
        "storage_unit": storage_unit,
        "limit_c": temp_limit,
        "coverage_hours": coverage_hours,
        "reading_count": len(readings),
        "peak_temp_c": max(temps) if temps else None,
        "min_temp_c": min(temps) if temps else None,
        "avg_temp_c": round(sum(temps) / len(temps), 2) if temps else None,
        "excursion_count": len(excursions),
        "alarm_count": len(alarms),
        "readings": readings,
    }


def _extract_quick_context(docs: List[Dict[str, Any]], recs: List[Dict[str, Any]]) -> Dict[str, Any]:
    def first_val(doc_type: str, param: str) -> Optional[str]:
        doc_ids = {d["document_id"] for d in docs if d.get("document_type") == doc_type}
        r = _first_rec(recs, param, doc_ids)
        if not r:
            return None
        unit = r.get("unit") or ""
        suffix = f" {unit}" if unit and unit not in ("status", "date", "qualitative", "text") else ""
        return f"{r.get('normalized_value')}{suffix}".strip()

    def first_num(doc_type: str, param: str) -> Optional[float]:
        doc_ids = {d["document_id"] for d in docs if d.get("document_type") == doc_type}
        r = _first_rec(recs, param, doc_ids)
        return float(r["numeric_value"]) if r and r.get("numeric_value") is not None else None

    return {
        "reception_temp": first_val("collection_reading", "collection_temp_c"),
        "reception_temp_num": first_num("collection_reading", "collection_temp_c"),
        "reception_acceptance": first_val("collection_reading", "acceptance_status"),
        "cleaning_status": first_val("cleaning_log", "cleaning_status"),
        "cleaning_operator": first_val("cleaning_log", "operator_signoff"),
        "cleaning_facility": first_val("cleaning_log", "facility"),
        "cert_status": first_val("supplier_doc", "certificate_status"),
        "cert_valid_until": first_val("supplier_doc", "valid_until"),
        "cert_no": first_val("supplier_doc", "certificate_no"),
        "antibiotic": first_val("lab_report", "antibiotic_residue"),
        "adulteration": first_val("lab_report", "adulteration_test"),
        "fat": first_val("lab_report", "fat_pct"),
        "fat_num": first_num("lab_report", "fat_pct"),
        "snf": first_val("lab_report", "snf_pct"),
        "snf_num": first_num("lab_report", "snf_pct"),
        "ph": first_val("lab_report", "ph"),
        "ph_num": first_num("lab_report", "ph"),
        "bacterial_count": first_val("lab_report", "total_bacterial_count"),
        "bacterial_num": first_num("lab_report", "total_bacterial_count"),
        "lab_name": first_val("lab_report", "lab_name"),
        "analyst": first_val("lab_report", "analyst"),
    }


def _find_supplier_conflicts(docs: List[Dict[str, Any]], recs: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    """Find exact conflicting supplier_id assignments across documents in the same batch."""
    seen: Dict[str, List[Dict[str, str]]] = defaultdict(list)
    doc_map = {d["document_id"]: d for d in docs}
    for r in recs:
        if r.get("parameter") in ("supplier_id", "supplier_name"):
            sid = r.get("supplier_id") or r.get("normalized_value")
            if sid and sid.upper().startswith("SUP-"):
                d = doc_map.get(r["document_id"], {})
                seen[sid.upper()].append(
                    {
                        "supplier_id": sid.upper(),
                        "filename": d.get("original_filename", ""),
                        "location": r.get("source_location", ""),
                        "raw_value": r.get("raw_value", ""),
                    }
                )
    if len(seen) <= 1:
        return []
    out = []
    for sid, items in sorted(seen.items()):
        out.append(items[0])
    return out


def _rule_limit(cfg: BatchGuardConfig, rule_id: str) -> Optional[Dict[str, Any]]:
    r = next((x for x in cfg.quality_rules if x.rule_id == rule_id), None)
    if not r:
        return None
    return {
        "min": r.min_value,
        "max": r.max_value,
        "unit": r.unit,
        "expected": r.expected_display(),
    }


def _build_forensic_chain(
    batch: Dict[str, Any],
    problems: List[Dict[str, Any]],
    cold: Dict[str, Any],
    ctx: Dict[str, Any],
    conflicts: List[Dict[str, str]],
    similar_same_sup: List[Dict[str, Any]],
    cfg: BatchGuardConfig,
) -> Tuple[List[str], List[str], List[str]]:
    """
    Build:
      1. forensic_steps: exact evidence-backed cause-and-effect timeline/deltas
      2. likely_causes: concise root-cause hypotheses
      3. recommended_actions: targeted corrective steps
    """
    steps: List[str] = []
    causes: List[str] = []
    actions: List[str] = []
    rule_ids = {p["rule_id"] for p in problems}
    by_rule = {p["rule_id"]: p for p in problems}

    # --- Food Safety: Antibiotic / Adulteration ---
    if "LAB-001" in rule_ids:
        p = by_rule["LAB-001"]
        steps.append(
            f"**Antibiotic contamination:** Lab test recorded **{ctx.get('antibiotic') or p['found']}** "
            f"(required: Negative) in `{p['source_filename']}` @ `{p['source_location']}`"
            + (f" — Lab: {ctx['lab_name']}" if ctx.get("lab_name") else "") + "."
        )
        causes.append("Antibiotic residue tested Positive — medicated milk likely entered the collection stream before the drug withdrawal period ended.")
        actions.append("Quarantine batch immediately, trace farm-level collection logs with supplier, and do NOT release.")

    if "LAB-002" in rule_ids:
        p = by_rule["LAB-002"]
        steps.append(f"**Adulteration failure:** Screened **{p['found']}** (required: Negative) in `{p['source_filename']}` @ `{p['source_location']}`.")
        causes.append("Adulteration panel failed — possible foreign substance (urea/detergent/neutralizer/starch) introduced during collection or transit.")
        actions.append("Hold batch and run confirmatory lab testing on a sealed retain sample.")

    # --- Cold-Chain Correlation (Reception Temp -> Storage Spikes -> Alarms -> Bacteria) ---
    cold_room = cold.get("storage_unit") or "cold storage"
    if "COL-001" in rule_ids:
        p = by_rule["COL-001"]
        lim = _rule_limit(cfg, "COL-001")
        delta = ""
        if ctx.get("reception_temp_num") is not None and lim and lim["max"] is not None:
            diff = round(ctx["reception_temp_num"] - lim["max"], 2)
            delta = f" (**+{diff}°C above** limit {lim['max']}°C)"
        steps.append(
            f"**Warm reception:** Milk arrived at **{ctx.get('reception_temp') or p['found']}**{delta} "
            f"in `{p['source_filename']}` @ `{p['source_location']}`."
        )
        causes.append(f"Milk entered the facility already too warm ({ctx.get('reception_temp') or p['found']}), giving bacteria a head start before chilling.")
        actions.append("Check supplier chilling unit and insulated tanker transit duration before reception.")

    if "CLD-001" in rule_ids or "CLD-002" in rule_ids:
        excs = [r for r in cold.get("readings", []) if r.get("breach")]
        peak = cold.get("peak_temp_c")
        lim_c = cold.get("limit_c", 4.0)
        diff = round(peak - lim_c, 2) if peak is not None else None
        times_str = ", ".join(
            f"{(r['timestamp'][-5:] if r['timestamp'] else r['source_location'])}: **{r['temp_c']}°C** (`{r['source_location']}`)"
            for r in excs[:4]
        )
        steps.append(
            f"**Cold-chain spike in {cold_room}:** Peaked at **{peak}°C**"
            + (f" (**+{diff}°C over** safe limit {lim_c}°C)" if diff is not None else "")
            + f" across **{cold.get('excursion_count', 0)}** reading(s) with **{cold.get('alarm_count', 0)}** alarm(s)"
            + (f" — {times_str}" if times_str else "") + "."
        )
        # Check if same cold room failed previously!
        same_room_prev = [
            h for h in similar_same_sup if h.get("storage_unit") and h["storage_unit"] == cold.get("storage_unit")
        ]
        room_note = (
            f" Note: **{cold_room}** also had an excursion on **{', '.join(h['batch_id'] for h in same_room_prev)}** — pointing straight to an equipment/door/power fault in that unit!"
            if same_room_prev else ""
        )
        causes.append(
            f"Cold-chain breakdown in **{cold_room}** (peak **{peak}°C** vs limit ≤ **{lim_c}°C**, {cold.get('alarm_count', 0)} alarm(s)).{room_note}"
        )
        actions.append(f"Inspect **{cold_room}** thermostat/compressor, door seals, and backup power logs immediately.")

    if "LAB-006" in rule_ids:
        p = by_rule["LAB-006"]
        lim = _rule_limit(cfg, "LAB-006")
        mult = ""
        if ctx.get("bacterial_num") is not None and lim and lim["max"]:
            ratio = round(ctx["bacterial_num"] / lim["max"], 2)
            over = int(ctx["bacterial_num"] - lim["max"])
            mult = f" (**+{over:,} CFU/mL over**, **{ratio}×** the max limit {int(lim['max']):,})"
        steps.append(
            f"**Bacterial spike:** Total Bacterial Count hit **{ctx.get('bacterial_count') or p['found']}**{mult} "
            f"in `{p['source_filename']}` @ `{p['source_location']}`."
        )
        link_txt = (
            " This directly follows the warm reception / cold-storage temperature spike above!"
            if ("COL-001" in rule_ids or "CLD-001" in rule_ids)
            else " Often caused by delayed cooling or incomplete equipment sanitation."
        )
        causes.append(f"High microbial load (**{ctx.get('bacterial_count') or p['found']}**).{link_txt}")
        actions.append("Audit full cold-chain timeline from milking to storage + swab-test processing line.")

    # --- Composition: Fat / SNF / pH ---
    for fat_rid in ("LAB-003", "LAB-003T", "LAB-003F"):
        if fat_rid in rule_ids:
            p = by_rule[fat_rid]
            lim = _rule_limit(cfg, fat_rid)
            delta = ""
            if ctx.get("fat_num") is not None and lim and lim["min"] is not None:
                delta = f" (**{round(ctx['fat_num'] - lim['min'], 2)}% below** min {lim['min']}%)"
            steps.append(f"**Low fat:** Measured **{ctx.get('fat') or p['found']}**{delta} in `{p['source_filename']}` @ `{p['source_location']}`.")
            causes.append(f"Milk fat below spec for {batch.get('product')} — possible water dilution, partial skimming, or seasonal feed drop.")
            actions.append("Compare collection-centre analyzer readings with central lab results and run freezing-point check.")

    for snf_rid in ("LAB-004", "LAB-004F"):
        if snf_rid in rule_ids:
            p = by_rule[snf_rid]
            lim = _rule_limit(cfg, snf_rid)
            delta = ""
            if ctx.get("snf_num") is not None and lim and lim["min"] is not None:
                delta = f" (**{round(ctx['snf_num'] - lim['min'], 2)}% below** min {lim['min']}%)"
            steps.append(f"**Low SNF:** Measured **{ctx.get('snf') or p['found']}**{delta} in `{p['source_filename']}` @ `{p['source_location']}`.")
            causes.append("Solids-Not-Fat below spec — commonly indicates dilution or low protein/lactose content.")

    for ph_rid in ("LAB-005", "LAB-005C"):
        if ph_rid in rule_ids:
            p = by_rule[ph_rid]
            steps.append(f"**pH out of range:** Recorded **{ctx.get('ph') or p['found']}** (allowed: {p['expected']}) in `{p['source_filename']}` @ `{p['source_location']}`.")
            causes.append("Abnormal pH suggests early souring/acidification or neutralizer addition.")

    # --- Hygiene / Cleaning ---
    if "CLN-001" in rule_ids:
        p = by_rule["CLN-001"]
        who = f" by operator **{ctx['cleaning_operator']}**" if ctx.get("cleaning_operator") else ""
        where = f" on **{ctx['cleaning_facility']}**" if ctx.get("cleaning_facility") else ""
        steps.append(f"**Cleaning incomplete:** CIP log marked **{p['found']}**{where}{who} in `{p['source_filename']}` @ `{p['source_location']}`.")
        causes.append(f"Sanitation log was not completed{where} before processing — hygiene readiness unverified.")
        actions.append(f"Follow up with {ctx.get('cleaning_operator') or 'the shift operator'} to complete & verify CIP before next batch.")

    # --- Supplier Certificate Expiry (Exact Days Calculation!) ---
    if "SUP-001" in rule_ids or "SUP-002" in rule_ids:
        p = by_rule.get("SUP-002") or by_rule.get("SUP-001")
        days_msg = ""
        exp_dt = parse_datetime_obj(ctx.get("cert_valid_until"))
        bat_dt = parse_datetime_obj(batch.get("received_at"))
        if exp_dt and bat_dt:
            days_over = (bat_dt.date() - exp_dt.date()).days
            if days_over > 0:
                days_msg = f" (**{days_over} days expired** before batch arrived on {batch.get('received_at')})"
        cert_ref = f" `{ctx['cert_no']}`" if ctx.get("cert_no") else ""
        steps.append(
            f"**Supplier certificate expired:** Certificate{cert_ref} status is **{ctx.get('cert_status') or p['found']}**, "
            f"valid until **{ctx.get('cert_valid_until') or 'unknown'}**{days_msg} (`{p['source_filename']}` @ `{p['source_location']}`)."
        )
        causes.append(f"Supplier certificate{cert_ref} expired{days_msg or ' before batch date'} — compliance paperwork out of date.")
        actions.append("Hold future dispatches until Procurement uploads a renewed valid certificate.")

    # --- Supplier ID Conflict Across Documents ---
    if "LNK-001" in rule_ids or conflicts:
        if len(conflicts) >= 2:
            pair_txt = " vs. ".join(f"**{c['supplier_id']}** in `{c['filename']}` (`{c['location']}`)" for c in conflicts)
            steps.append(f"**Supplier mismatch / chain-of-custody conflict:** {pair_txt}.")
            causes.append(f"Documents for the same batch disagree on who supplied it ({', '.join(c['supplier_id'] for c in conflicts)}) — possible mislabeled sample or wrong sheet attached.")
        else:
            p = by_rule["LNK-001"]
            steps.append(f"**Supplier linkage conflict:** {p['message']}")
            causes.append("Conflicting supplier IDs found across documents for this batch.")
        actions.append("Verify the physical dispatch challan and lab sample label to confirm the true supplier.")

    # --- Missing Documents ---
    missing_docs = [p for p in problems if p["status"] == "MISSING" and p["rule_id"].startswith("DOC-")]
    if missing_docs:
        m_names = ", ".join(f"**{p['rule_name'].replace('Required ', '')}**" for p in missing_docs)
        steps.append(f"**Missing required evidence:** {m_names} were not found in the uploaded files.")
        causes.append(f"Audit trail is incomplete — missing {m_names}. LactaOps never converts missing evidence into a pass.")
        actions.append(f"Upload the missing {m_names} for batch {batch['batch_id']} and re-run the check.")

    # --- Low Confidence / Review ---
    reviews = [p for p in problems if p["status"] == "REVIEW"]
    for rv in reviews:
        steps.append(f"**Needs manual check ({rv['rule_name']}):** {rv['message']} (`{rv['source_filename']}` @ `{rv['source_location']}`).")
        causes.append("Low OCR/extraction confidence or ambiguous linkage — routed for human check rather than guessing.")

    # --- Cross-batch repeat note ---
    if similar_same_sup:
        prev_ids = ", ".join(f"**{h['batch_id']}** ({h['date']})" for h in similar_same_sup)
        steps.append(f"**Repeated supplier pattern:** Supplier **{batch.get('supplier_id')}** had the exact same problem on {prev_ids}.")
        causes.append(f"This is NOT a one-off slip — **{batch.get('supplier_id')}** previously failed the same way on {prev_ids}.")
        actions.append("Initiate supplier CAPA review and increase incoming QC sampling frequency.")

    if not causes and problems:
        causes.append("One or more configured quality rules failed or lacked readable evidence.")
    if not actions:
        actions.append("No corrective action needed — continue routine monitoring.")

    return steps, causes, actions


def investigate_batch(
    batch_id: str,
    db: Optional[Database] = None,
    config: Optional[BatchGuardConfig] = None,
) -> Optional[Dict[str, Any]]:
    """Produce a full forensic root-cause investigation report for any batch."""
    from src.config_loader import load_config

    cfg = config or load_config()
    database = db or Database()
    batch = database.get_batch(batch_id)
    if not batch:
        return None

    docs = database.get_documents(batch_id=batch_id)
    recs = database.get_extracted_records(batch_id=batch_id)
    findings = database.get_findings(batch_id=batch_id)
    problems = [f for f in findings if f["status"] != "PASS"]
    problem_cats = {f.get("category", "") for f in problems if f["status"] in ("FAIL", "MISSING")}

    cld_rule = next((r for r in cfg.quality_rules if r.rule_id == "CLD-001"), None)
    temp_limit = float(cld_rule.max_value) if cld_rule and cld_rule.max_value is not None else 4.0

    cold = _extract_cold_storage_summary(batch_id, docs, recs, temp_limit)
    quick_ctx = _extract_quick_context(docs, recs)
    conflicts = _find_supplier_conflicts(docs, recs)

    sup_id = batch.get("supplier_id")
    sup_metrics = database.get_supplier_metrics()
    sup_metric = next((m for m in sup_metrics if m["supplier_id"] == sup_id), None)

    all_batches = database.get_batches()
    all_findings = database.get_findings()
    findings_by_batch: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for f in all_findings:
        if f.get("batch_id"):
            findings_by_batch[f["batch_id"]].append(f)

    same_supplier_history = []
    similar_failures = []
    other_supplier_similar = []

    for ob in all_batches:
        ob_id = ob["batch_id"]
        if ob_id == batch_id:
            continue
        ob_f = findings_by_batch.get(ob_id, [])
        ob_probs = [f for f in ob_f if f["status"] in ("FAIL", "MISSING")]
        ob_cats = {f.get("category", "") for f in ob_probs}
        shared_cats = sorted(problem_cats & ob_cats)

        ob_recs = database.get_extracted_records(batch_id=ob_id)
        ob_temps = [float(r["numeric_value"]) for r in ob_recs if r.get("parameter") == "storage_temp_c" and r.get("numeric_value") is not None]
        ob_peak = round(max(ob_temps), 2) if ob_temps else None
        ob_unit_rec = _first_rec(ob_recs, "storage_unit")

        hist_entry = {
            "batch_id": ob_id,
            "date": ob.get("received_at") or "",
            "product": ob.get("product") or "",
            "supplier_id": ob.get("supplier_id") or "—",
            "status": ob["audit_status"],
            "score": float(ob.get("score") or 0),
            "peak_temp_c": ob_peak,
            "storage_unit": ob_unit_rec.get("normalized_value") if ob_unit_rec else None,
            "shared_categories": shared_cats,
            "problem_count": len(ob_probs),
            "top_reasons": [f["rule_name"] for f in ob_probs[:3]],
        }
        if ob.get("supplier_id") == sup_id:
            same_supplier_history.append(hist_entry)
            if shared_cats:
                similar_failures.append(hist_entry)
        elif shared_cats:
            other_supplier_similar.append(hist_entry)

    repeat_cats = sorted({c for h in similar_failures for c in h["shared_categories"]})
    is_repeat = len(similar_failures) > 0
    forensic_steps, likely_causes, recommended_actions = _build_forensic_chain(
        batch, problems, cold, quick_ctx, conflicts, similar_failures, cfg
    )

    if batch["audit_status"] == "PASS":
        verdict_summary = f"Batch {batch_id} passed all required documents and quality checks with a score of {batch['score']}/100."
    elif batch["audit_status"] == "INCOMPLETE":
        verdict_summary = (
            f"Batch {batch_id} is incomplete because {sum(1 for p in problems if p['status'] == 'MISSING')} required item(s) "
            f"are missing or unresolved. Supplied by {batch.get('supplier_id')} ({batch.get('supplier_name') or 'Unknown'})."
        )
    else:
        top_names = ", ".join(p["rule_name"] for p in problems[:3])
        rep_note = f" Repeat pattern: {len(similar_failures)} earlier batch(es) from {sup_id} failed similarly." if is_repeat else ""
        verdict_summary = (
            f"Batch {batch_id} was rejected due to {len(problems)} issue(s) ({top_names}). "
            f"Supplied by {batch.get('supplier_id')} ({batch.get('supplier_name') or 'Unknown'}).{rep_note}"
        )

    # Cross-supplier cold-storage & performance comparison ("from which diff suppliers")
    sup_cold_temps: Dict[str, List[float]] = defaultdict(list)
    sup_cold_alarms: Dict[str, int] = defaultdict(int)
    for ob in all_batches:
        osid = ob.get("supplier_id")
        if not osid:
            continue
        o_recs = database.get_extracted_records(batch_id=ob["batch_id"])
        o_temps = [float(r["numeric_value"]) for r in o_recs if r.get("parameter") == "storage_temp_c" and r.get("numeric_value") is not None]
        if o_temps:
            sup_cold_temps[osid].append(max(o_temps))
        sup_cold_alarms[osid] += sum(
            1 for r in o_recs
            if r.get("parameter") == "alarm_status" and (r.get("normalized_value") or "").lower() in ("alarm", "alert", "breach", "active")
        )

    all_suppliers_compare = []
    for sm in sup_metrics:
        sid_m = sm["supplier_id"]
        peaks = sup_cold_temps.get(sid_m, [])
        all_suppliers_compare.append(
            {
                "supplier_id": sid_m,
                "supplier_name": sm["supplier_name"],
                "is_current": sid_m == sup_id,
                "is_conflicting": any(c["supplier_id"] == sid_m for c in conflicts),
                "batches_audited": sm["batches_audited"],
                "pass_rate": sm["pass_rate"],
                "score": sm["score"],
                "fail_count": sm["fail_count"],
                "peak_cold_temp_c": round(max(peaks), 2) if peaks else None,
                "avg_peak_temp_c": round(sum(peaks) / len(peaks), 2) if peaks else None,
                "alarm_count": sup_cold_alarms.get(sid_m, 0),
                "breach": bool(peaks and max(peaks) > temp_limit),
            }
        )
    all_suppliers_compare.sort(key=lambda x: (not x["is_current"], not x["is_conflicting"], x["score"]))

    # Visual 5-Stage Chain-of-Custody Flow (Supplier -> Reception -> Cleaning -> Cold Storage -> Lab)
    def _stage_doc(dtype: str) -> Optional[Dict[str, Any]]:
        return next((d for d in docs if d.get("document_type") == dtype), None)

    def _stage_status(rule_ids_chk: List[str], dtype: Optional[str] = None) -> str:
        rel = [f for f in findings if f["rule_id"] in rule_ids_chk]
        if any(f["status"] == "FAIL" for f in rel):
            return "FAIL"
        if any(f["status"] == "REVIEW" for f in rel):
            return "REVIEW"
        if any(f["status"] == "MISSING" for f in rel):
            return "MISSING"
        if rel:
            return "PASS"
        if dtype and not _stage_doc(dtype):
            return "MISSING"
        return "NA"

    sup_doc = _stage_doc("supplier_doc")
    col_doc = _stage_doc("collection_reading")
    cln_doc = _stage_doc("cleaning_log")
    lab_doc = _stage_doc("lab_report")
    cold_breach_r = next((r for r in cold.get("readings", []) if r.get("breach")), cold["readings"][0] if cold.get("readings") else None)

    chain_stages = [
        {
            "key": "supplier",
            "icon": "🏭",
            "title": "Supplier",
            "status": "FAIL" if conflicts else _stage_status(["SUP-001", "SUP-002", "DOC-005"], "supplier_doc"),
            "headline": f"{', '.join(c['supplier_id'] for c in conflicts)} (Conflict!)" if conflicts else (sup_id or "Not specified"),
            "sub": (quick_ctx.get("cert_status") or ("Missing cert" if not sup_doc else "Verified")) + (f" • Exp {quick_ctx['cert_valid_until']}" if quick_ctx.get("cert_valid_until") else ""),
            "document_id": sup_doc["document_id"] if sup_doc else None,
            "location": "",
        },
        {
            "key": "reception",
            "icon": "🥛",
            "title": "Reception",
            "status": _stage_status(["COL-001", "COL-002", "DOC-002"], "collection_reading"),
            "headline": quick_ctx.get("reception_temp") or ("Missing" if not col_doc else "Recorded"),
            "sub": quick_ctx.get("reception_acceptance") or ("No sheet" if not col_doc else "Collection log"),
            "document_id": col_doc["document_id"] if col_doc else None,
            "location": "",
        },
        {
            "key": "cleaning",
            "icon": "🧼",
            "title": "Cleaning (CIP)",
            "status": _stage_status(["CLN-001", "CLN-002", "DOC-003"], "cleaning_log"),
            "headline": quick_ctx.get("cleaning_status") or ("Missing" if not cln_doc else "Recorded"),
            "sub": quick_ctx.get("cleaning_operator") or quick_ctx.get("cleaning_facility") or ("No CIP log" if not cln_doc else "Sanitation log"),
            "document_id": cln_doc["document_id"] if cln_doc else None,
            "location": "",
        },
        {
            "key": "cold_storage",
            "icon": "❄️",
            "title": cold.get("storage_unit") or "Cold Storage",
            "status": _stage_status(["CLD-001", "CLD-002", "DOC-004"], "cold_storage_log"),
            "headline": f"{cold['peak_temp_c']}°C peak" if cold.get("peak_temp_c") is not None else ("Missing log" if not cold.get("has_log") else "Logged"),
            "sub": f"{cold['excursion_count']} high · {cold['alarm_count']} alarm(s)" if cold.get("has_log") else f"Safe limit ≤ {temp_limit}°C",
            "document_id": cold.get("document_id"),
            "location": cold_breach_r["source_location"] if cold_breach_r else "",
        },
        {
            "key": "lab",
            "icon": "🧪",
            "title": "Lab Test",
            "status": _stage_status(["LAB-001", "LAB-002", "LAB-003", "LAB-003T", "LAB-003F", "LAB-004", "LAB-004F", "LAB-005", "LAB-005C", "LAB-006", "DOC-001"], "lab_report"),
            "headline": f"Fat {quick_ctx['fat']}" if quick_ctx.get("fat") else ("Missing" if not lab_doc else "Tested"),
            "sub": f"AB: {quick_ctx.get('antibiotic') or '—'} • SNF: {quick_ctx.get('snf') or '—'}",
            "document_id": lab_doc["document_id"] if lab_doc else None,
            "location": "",
        },
    ]

    return {
        "batch_id": batch_id,
        "status": batch["audit_status"],
        "score": float(batch.get("score") or 0),
        "product": batch.get("product"),
        "received_at": batch.get("received_at"),
        "verdict_summary": verdict_summary,
        "supplier": {
            "supplier_id": sup_id,
            "supplier_name": batch.get("supplier_name") or sup_id or "Unknown",
            "batches_audited": sup_metric["batches_audited"] if sup_metric else 1,
            "pass_rate": sup_metric["pass_rate"] if sup_metric else 0.0,
            "score": sup_metric["score"] if sup_metric else 0.0,
            "fail_count": sup_metric["fail_count"] if sup_metric else 0,
            "missing_count": sup_metric["missing_count"] if sup_metric else 0,
            "repeat_failure_categories": sup_metric["repeat_failure_categories"] if sup_metric else [],
        },
        "rejection_reasons": [
            {
                "rule_id": p["rule_id"],
                "rule_name": p["rule_name"],
                "category": p.get("category") or "",
                "status": p["status"],
                "severity": p["severity"],
                "expected": p.get("expected") or "",
                "found": p.get("found") or "",
                "message": p.get("message") or "",
                "source_filename": p.get("source_filename") or "",
                "source_location": p.get("source_location") or "",
                "document_id": p.get("document_id"),
                "confidence": p.get("confidence"),
            }
            for p in problems
        ],
        "cold_storage": cold,
        "context_values": quick_ctx,
        "supplier_conflicts": conflicts,
        "all_suppliers_compare": all_suppliers_compare,
        "chain_stages": chain_stages,
        "forensic_steps": forensic_steps,
        "likely_causes": likely_causes,
        "recommended_actions": recommended_actions,
        "previous_history": {
            "is_repeat_issue": is_repeat,
            "repeat_categories": repeat_cats,
            "same_supplier_batches": same_supplier_history,
            "similar_failures_same_supplier": similar_failures,
            "similar_failures_other_suppliers": other_supplier_similar[:4],
        },
    }


def _find_mentioned_batch(
    text: str,
    all_batches: List[Dict[str, Any]],
    fallback_batch_id: Optional[str],
) -> Optional[str]:
    up = text.upper()
    m = re.search(r"\b(BG)[\s\-_]?(\d{4})[\s\-_]?(\d{2,4})\b", up)
    if m:
        cand = f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
        if any(b["batch_id"] == cand for b in all_batches):
            return cand
    # Short forms like "batch 3", "#004", "007"
    m2 = re.search(r"(?:BATCH|#|BG)\s*0*(\d{1,3})\b", up)
    if m2:
        cand = f"BG-2026-{int(m2.group(1)):03d}"
        if any(b["batch_id"] == cand for b in all_batches):
            return cand
    # Exact match for any custom split batch ID
    for b in all_batches:
        if b["batch_id"].upper() in up:
            return b["batch_id"]
    # Follow-up pronoun / implicit reference to current conversation batch
    if fallback_batch_id and any(
        w in text.lower()
        for w in (
            "this", "that", "it", "same", "before", "prev", "operator", "who signed",
            "cold room", "which room", "cell", "proof", "where", "fix", "how much",
            "how many days", "exact", "why", "cause", "happen", "conflict", "mismatch",
        )
    ):
        return fallback_batch_id
    return None


def _find_mentioned_suppliers(text: str, metrics: List[Dict[str, Any]]) -> List[str]:
    found = []
    up = text.upper()
    for m in re.finditer(r"\b(SUP)[\s\-_]?([A-Z0-9])\b", up):
        cand = f"{m.group(1)}-{m.group(2)}"
        if any(s["supplier_id"] == cand for s in metrics) and cand not in found:
            found.append(cand)
    low = text.lower()
    for s in metrics:
        tok = s["supplier_name"].lower().split()[0]
        if tok and len(tok) >= 4 and tok in low and s["supplier_id"] not in found:
            found.append(s["supplier_id"])
    return found


def build_supplier_decisions(
    db: Optional[Database] = None,
    config: Optional[BatchGuardConfig] = None,
) -> Dict[str, Any]:
    """Build deterministic, evidence-backed Keep / Watch / Stop supplier decisions with proofs & repeat history."""
    from src.config_loader import load_config

    cfg = config or load_config()
    database = db or Database()
    batches = database.get_batches()
    metrics = database.get_supplier_metrics()
    all_findings = database.get_findings()

    if not batches and not metrics:
        return {
            "summary": {"total_suppliers": 0, "stop_count": 0, "watch_count": 0, "keep_count": 0},
            "recommended_primary": None,
            "stop_list": [],
            "watch_list": [],
            "keep_list": [],
            "suppliers": [],
            "recommendation_text": "Upload mixed documents to generate Keep / Watch / Stop supplier recommendations.",
        }

    # Build lookup by supplier
    batches_by_sup: Dict[str, List[Dict[str, Any]]] = {}
    for b in batches:
        sid = b.get("supplier_id") or "UNASSIGNED"
        batches_by_sup.setdefault(sid, []).append(b)
    for arr in batches_by_sup.values():
        arr.sort(key=lambda x: (x.get("received_at") or "", x["batch_id"]))

    findings_by_sup: Dict[str, List[Dict[str, Any]]] = {}
    for f in all_findings:
        sid = f.get("supplier_id") or "UNASSIGNED"
        findings_by_sup.setdefault(sid, []).append(f)

    # First pass: compute raw verdicts so we can identify the best KEEP supplier for volume shift advice
    prelim: List[Dict[str, Any]] = []
    metric_by_id = {m["supplier_id"]: m for m in metrics}
    sup_ids = sorted(set(metric_by_id.keys()) | {k for k in batches_by_sup.keys() if k != "UNASSIGNED"})

    SAFETY_RULES = {"LAB-001", "LAB-002"}
    for sid in sup_ids:
        m = metric_by_id.get(sid, {})
        s_batches = batches_by_sup.get(sid, [])
        s_findings = findings_by_sup.get(sid, [])
        bad_findings = [f for f in s_findings if f["status"] in ("FAIL", "MISSING", "REVIEW")]
        fail_findings = [f for f in s_findings if f["status"] == "FAIL"]
        miss_findings = [f for f in s_findings if f["status"] == "MISSING"]
        safety_hits = [f for f in fail_findings if f.get("rule_id") in SAFETY_RULES]
        repeats = m.get("repeat_failure_categories") or []

        total_b = len(s_batches)
        pass_b = sum(1 for b in s_batches if b["audit_status"] == "PASS")
        fail_b = sum(1 for b in s_batches if b["audit_status"] == "FAIL")
        inc_b = sum(1 for b in s_batches if b["audit_status"] == "INCOMPLETE")
        pass_rate = round((pass_b / total_b) * 100.0, 1) if total_b else float(m.get("pass_rate") or 0.0)
        score = float(m.get("score") if m.get("score") is not None else 100.0)

        # Determine Keep / Watch / Stop verdict deterministically
        if safety_hits or score < 50.0 or (len(repeats) >= 1 and pass_rate < 60.0) or fail_b >= 2 and pass_rate < 55.0:
            decision = "STOP"
        elif score < 85.0 or pass_rate < 85.0 or fail_b > 0 or inc_b > 0 or len(repeats) >= 1:
            decision = "WATCH"
        else:
            decision = "KEEP"

        # Group failed/missing reasons plainly + track whether they happened previously
        reason_map: Dict[str, Dict[str, Any]] = {}
        for f in bad_findings:
            key = f.get("rule_id") or f.get("category") or "ISSUE"
            ent = reason_map.setdefault(
                key,
                {
                    "rule_id": f.get("rule_id"),
                    "rule_name": f.get("rule_name") or f.get("category") or key,
                    "category": f.get("category") or "Quality",
                    "status": f["status"],
                    "severity": f.get("severity") or "major",
                    "batches": [],
                    "samples": [],
                },
            )
            bid = f.get("batch_id") or "UNLINKED"
            if bid not in ent["batches"]:
                ent["batches"].append(bid)
            if len(ent["samples"]) < 3:
                ent["samples"].append(
                    {
                        "batch_id": bid,
                        "expected": f.get("expected") or "",
                        "found": f.get("found") or "",
                        "source_filename": f.get("source_filename") or "",
                        "source_location": f.get("source_location") or "",
                        "document_id": f.get("document_id"),
                    }
                )
        top_reasons = sorted(
            reason_map.values(),
            key=lambda x: (0 if x["rule_id"] in SAFETY_RULES else 1, -len(x["batches"]), 0 if x["severity"] == "critical" else 1),
        )

        # Concise helper to strip noisy "(raw: ...)" and duplicate flagged tokens
        def _clean_val(val: str) -> str:
            s = (val or "").strip()
            m_flag = re.search(r"flagged:\s*([^)]+)", s, re.I)
            if m_flag:
                uniq = list(dict.fromkeys(x.strip() for x in m_flag.group(1).split(",") if x.strip()))
                base = s.split("(raw:")[0].strip()
                return f"{base} ({', '.join(uniq)})"
            return re.sub(r"\s*\(raw:.*?\)\s*$", "", s, flags=re.I).strip() or "Missing"

        def _clean_exp(val: str) -> str:
            s = (val or "").strip()
            if s.lower().startswith("in {") and s.endswith("}"):
                first = s[4:-1].split(",")[0].strip()
                return first
            return s

        # Concise "Why It Happened" (deduplicated, executive-readable)
        why_lines: List[str] = []
        for r in top_reasons[:4]:
            b_short = ", ".join(b.replace("BG-2026-", "#") for b in r["batches"])
            b_cnt = len(r["batches"])
            ex = r["samples"][0]
            if r["status"] == "MISSING":
                lbl = r["rule_name"].replace("Required ", "")
                why_lines.append(f"Missing {lbl} ({b_short})")
            else:
                f_str = _clean_val(ex["found"])
                e_str = _clean_exp(ex["expected"])
                tag = f"×{b_cnt} batches: {b_short}" if b_cnt >= 2 else b_short
                why_lines.append(f"{r['rule_name']}: {f_str} (limit: {e_str}) — {tag}")
        if not why_lines:
            why_lines.append(f"All {total_b} batch(es) passed every check.")

        # Chronological trend verdict ("Happened Previously?")
        timeline = [
            {
                "batch_id": b["batch_id"],
                "date": b.get("received_at") or "",
                "product": b.get("product") or "",
                "status": b["audit_status"],
                "score": float(b.get("score") or 0),
                "issue_count": sum(1 for x in bad_findings if x.get("batch_id") == b["batch_id"]),
            }
            for b in s_batches
        ]
        prev_repeat_count = sum(1 for r in top_reasons if len(r["batches"]) >= 2)
        if len(s_batches) >= 2 and fail_b >= 2:
            history_verdict = f"YES — {fail_b}/{total_b} failed ({prev_repeat_count} repeated defect type(s))"
        elif prev_repeat_count > 0:
            history_verdict = f"YES — {prev_repeat_count} defect type(s) repeated"
        elif fail_b + inc_b >= 2:
            history_verdict = f"PARTIAL — {fail_b} failed, {inc_b} missing docs (no repeat)"
        elif fail_b == 1 or inc_b == 1:
            history_verdict = "NO — isolated 1-batch incident"
        else:
            history_verdict = "CLEAN — 0 failures"

        # Build concise proofs list (skip redundant UNLINKED repeat summary rows — already shown as chips!)
        proofs = [
            {
                "finding_id": f["finding_id"],
                "batch_id": f.get("batch_id") or "UNLINKED",
                "rule_id": f.get("rule_id") or "",
                "rule_name": f.get("rule_name") or "",
                "status": f["status"],
                "severity": f.get("severity") or "",
                "expected": _clean_exp(f.get("expected") or ""),
                "found": _clean_val(f.get("found") or ""),
                "source_filename": f.get("source_filename") or "",
                "source_location": f.get("source_location") or "",
                "document_id": f.get("document_id"),
                "confidence": f.get("confidence"),
            }
            for f in sorted(
                [x for x in bad_findings if x.get("batch_id") or x.get("document_id")],
                key=lambda x: (0 if x.get("rule_id") in SAFETY_RULES else 1, 0 if x["status"] == "FAIL" else 1, x.get("batch_id") or ""),
            )
        ][:24]

        prelim.append(
            {
                "supplier_id": sid,
                "supplier_name": m.get("supplier_name") or sid,
                "decision": decision,
                "score": round(score, 1),
                "pass_rate": pass_rate,
                "batches_total": total_b,
                "batches_passed": pass_b,
                "batches_failed": fail_b,
                "batches_incomplete": inc_b,
                "fail_checks": len(fail_findings),
                "missing_checks": len(miss_findings),
                "safety_fail_count": len(safety_hits),
                "repeat_categories": repeats,
                "happened_previously": prev_repeat_count > 0 or fail_b >= 2,
                "history_verdict": history_verdict,
                "why_reasons": why_lines,
                "top_issues": top_reasons[:6],
                "timeline": timeline,
                "proofs": proofs,
                "actions": [],
            }
        )

    keep_list = sorted([s for s in prelim if s["decision"] == "KEEP"], key=lambda x: (-x["score"], -x["pass_rate"], -x["batches_total"]))
    watch_list = sorted([s for s in prelim if s["decision"] == "WATCH"], key=lambda x: (x["score"], x["pass_rate"]))
    stop_list = sorted([s for s in prelim if s["decision"] == "STOP"], key=lambda x: (x["score"], -x["safety_fail_count"]))
    best_keep = keep_list[0] if keep_list else None

    for s in prelim:
        if s["decision"] == "STOP":
            fail_short = ", ".join(t["batch_id"].replace("BG-2026-", "#") for t in s["timeline"] if t["status"] == "FAIL")
            s["actions"] = [
                f"Halt intake from {s['supplier_id']} pending CAPA.",
                f"Quarantine {fail_short} & share proof PDF.",
            ]
            if best_keep:
                s["actions"].append(f"Shift volume → {best_keep['supplier_id']} ({best_keep['pass_rate']}% clean).")
        elif s["decision"] == "WATCH":
            s["actions"] = [
                f"Inspect next 3 batches from {s['supplier_id']} strictly.",
                "Require missing logs / valid cert before dispatch.",
                "Escalate to STOP if any issue repeats.",
            ]
        else:
            s["actions"] = [
                f"Keep {s['supplier_id']} as primary approved supplier.",
                "Ready to absorb volume from halted suppliers.",
            ]

    ordered = stop_list + watch_list + keep_list
    if stop_list and best_keep:
        rec_text = (
            f"Stop taking stock from {', '.join(s['supplier_id'] for s in stop_list)} "
            f"and shift volume to {best_keep['supplier_id']} ({best_keep['pass_rate']}% clean across {best_keep['batches_total']} batch(es))."
        )
    elif stop_list:
        rec_text = f"Stop intake from {', '.join(s['supplier_id'] for s in stop_list)} and require emergency re-qualification."
    elif watch_list and best_keep:
        rec_text = f"Primary KEEP supplier: {best_keep['supplier_id']}. Monitor {', '.join(s['supplier_id'] for s in watch_list)} closely before full approval."
    elif best_keep:
        rec_text = f"All suppliers are currently healthy. Top approved supplier: {best_keep['supplier_id']} ({best_keep['score']}/100)."
    else:
        rec_text = "Review supplier watch list below with QA and Procurement."

    return {
        "summary": {
            "total_suppliers": len(ordered),
            "stop_count": len(stop_list),
            "watch_count": len(watch_list),
            "keep_count": len(keep_list),
        },
        "recommended_primary": best_keep["supplier_id"] if best_keep else None,
        "recommendation_text": rec_text,
        "stop_list": [s["supplier_id"] for s in stop_list],
        "watch_list": [s["supplier_id"] for s in watch_list],
        "keep_list": [s["supplier_id"] for s in keep_list],
        "suppliers": ordered,
    }


def answer_chat_query(
    message: str,
    db: Optional[Database] = None,
    config: Optional[BatchGuardConfig] = None,
    active_batch_id: Optional[str] = None,
    last_batch_id: Optional[str] = None,
    last_supplier_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Forensic, conversational, zero-hallucination BatchGuard Assistant."""
    from src.config_loader import load_config

    cfg = config or load_config()
    database = db or Database()
    q = (message or "").strip()
    low = q.lower()

    batches = database.get_batches()
    metrics = database.get_supplier_metrics()
    all_findings = database.get_findings()

    if not batches:
        return {
            "answer": "I don't have any checked batches yet. Upload your mixed documents on **Home** or click **Try Sample Mixed Data**!",
            "actions": [{"label": "Go to Home", "type": "navigate", "page": "overview"}],
            "suggestions": ["What file types do you support?"],
            "context_batch_id": None,
            "context_supplier_id": None,
        }

    fallback_bid = active_batch_id or last_batch_id
    mentioned_batch = _find_mentioned_batch(q, batches, fallback_bid)
    mentioned_sups = _find_mentioned_suppliers(q, metrics)

    # A0) Flagship Decision Engine Query: "Which supplier to keep/stop?", "Should we stop SUP-B?", "Happened previously?"
    decision_keywords = (
        "keep", "stop", "drop", "block", "halt", "suspend", "blacklist",
        "recommend", "approve", "decision", "which supplier", "best supplier",
        "worst supplier", "who to buy", "switch supplier", "replace",
    )
    if any(w in low for w in decision_keywords) and not (len(mentioned_sups) >= 2 and "compare" in low):
        dec = build_supplier_decisions(database, cfg)
        actions: List[Dict[str, Any]] = [{"label": "Open Supplier Decisions", "type": "navigate", "page": "decisions"}]
        if mentioned_sups:
            sid = mentioned_sups[0]
            ds = next((s for s in dec["suppliers"] if s["supplier_id"] == sid), None)
            if ds:
                icon = "🛑" if ds["decision"] == "STOP" else "⚠️" if ds["decision"] == "WATCH" else "✅"
                why_txt = "\n".join(f"- {w}" for w in ds["why_reasons"])
                act_txt = "\n".join(f"- {a}" for a in ds["actions"])
                if ds["proofs"] and ds["proofs"][0].get("document_id"):
                    p0 = ds["proofs"][0]
                    actions.append({"label": f"View Proof ({p0['batch_id']})", "type": "preview_doc", "document_id": p0["document_id"], "location": p0["source_location"]})
                return {
                    "answer": (
                        f"{icon} **Decision for {ds['supplier_id']} ({ds['supplier_name']}): `{ds['decision']}`**\n"
                        f"Score: **{ds['score']}/100** | Pass Rate: **{ds['pass_rate']}%** ({ds['batches_passed']}/{ds['batches_total']} batches passed, {ds['batches_failed']} failed)\n\n"
                        f"**Did this happen previously?**\n{ds['history_verdict']}\n\n"
                        f"**Why this happened (with proofs):**\n{why_txt}\n\n"
                        f"**Recommended action:**\n{act_txt}"
                    ),
                    "actions": actions,
                    "suggestions": ["Which suppliers should we keep and stop?", f"Compare {dec['recommended_primary'] or 'SUP-A'} and {ds['supplier_id']}", "Why is cold storage failing?"],
                    "context_batch_id": ds["timeline"][-1]["batch_id"] if ds["timeline"] else None,
                    "context_supplier_id": sid,
                }
        lines = []
        for s in dec["suppliers"]:
            icon = "🛑" if s["decision"] == "STOP" else "⚠️" if s["decision"] == "WATCH" else "✅"
            top_why = s["why_reasons"][0] if s["why_reasons"] else ""
            lines.append(
                f"- {icon} **{s['decision']} — {s['supplier_id']}** ({s['pass_rate']}% clean, score **{s['score']}/100**): "
                f"{s['history_verdict']} · {top_why}"
            )
        first_stop = next((s for s in dec["suppliers"] if s["decision"] == "STOP" and s["proofs"]), None)
        if first_stop and first_stop["proofs"][0].get("document_id"):
            p0 = first_stop["proofs"][0]
            actions.append({"label": f"View Top Proof ({p0['batch_id']})", "type": "preview_doc", "document_id": p0["document_id"], "location": p0["source_location"]})
        return {
            "answer": (
                f"**Supplier Keep / Watch / Stop Recommendation:**\n"
                f"{dec['recommendation_text']}\n\n"
                + "\n".join(lines)
            ),
            "actions": actions,
            "suggestions": [
                f"Should we stop {dec['stop_list'][0]}?" if dec["stop_list"] else "Which batches failed?",
                f"Why keep {dec['keep_list'][0]}?" if dec["keep_list"] else "Summary",
                "Why is cold storage failing?",
            ],
            "context_batch_id": None,
            "context_supplier_id": dec["stop_list"][0] if dec["stop_list"] else None,
        }

    # A) Compare two suppliers (e.g. "compare SUP-A and SUP-B")
    if len(mentioned_sups) >= 2 and any(w in low for w in ("compare", "vs", "versus", "better", "worse", "diff")):
        s1, s2 = (next(s for s in metrics if s["supplier_id"] == sid) for sid in mentioned_sups[:2])
        winner = s1 if s1["score"] >= s2["score"] else s2
        loser = s2 if winner == s1 else s1
        gap = round(winner["score"] - loser["score"], 1)
        return {
            "answer": (
                f"**{s1['supplier_id']} vs {s2['supplier_id']} Comparison:**\n\n"
                f"- **{s1['supplier_id']} ({s1['supplier_name']})**: Score **{s1['score']}/100**, Pass Rate **{s1['pass_rate']}%**, "
                f"Fails **{s1['fail_count']}**, Missing **{s1['missing_count']}**, Repeats **{len(s1['repeat_failure_categories'])}**\n"
                f"- **{s2['supplier_id']} ({s2['supplier_name']})**: Score **{s2['score']}/100**, Pass Rate **{s2['pass_rate']}%**, "
                f"Fails **{s2['fail_count']}**, Missing **{s2['missing_count']}**, Repeats **{len(s2['repeat_failure_categories'])}**\n\n"
                f"**Takeaway:** **{winner['supplier_id']}** is **+{gap} points healthier** than **{loser['supplier_id']}**."
                + (f" Main reason **{loser['supplier_id']}** trails: repeated issues in {', '.join(r['category'] for r in loser['repeat_failure_categories'])}." if loser["repeat_failure_categories"] else "")
            ),
            "actions": [{"label": "Open Suppliers", "type": "navigate", "page": "suppliers"}],
            "suggestions": [f"Why is {loser['supplier_id']} bad?", "Which batches failed?"],
            "context_batch_id": None,
            "context_supplier_id": loser["supplier_id"],
        }

    # B) Follow-up: Exact fix / how to resolve a batch
    if mentioned_batch and any(w in low for w in ("fix", "solve", "resolve", "what should", "action", "next step", "do now", "prevent")):
        inv = investigate_batch(mentioned_batch, database, cfg)
        acts_txt = "\n".join(f"- {a}" for a in inv["recommended_actions"])
        return {
            "answer": f"**How to Fix {mentioned_batch} ({inv['status']}):**\n\n{acts_txt}",
            "actions": [{"label": f"Open {mentioned_batch}", "type": "open_batch", "batch_id": mentioned_batch}],
            "suggestions": [f"Why exactly did {mentioned_batch} fail?", f"Show proof for {mentioned_batch}"],
            "context_batch_id": mentioned_batch,
            "context_supplier_id": inv["supplier"]["supplier_id"],
        }

    # C) Follow-up: Exact operator / cold room / certificate / lab details
    if mentioned_batch and any(w in low for w in ("operator", "who signed", "cleaned", "facility", "which room", "storage unit", "cert", "expir", "lab name", "analyst")):
        inv = investigate_batch(mentioned_batch, database, cfg)
        ctx = inv["context_values"]
        cs = inv["cold_storage"]
        lines = [
            f"- **Cleaning Status:** {ctx.get('cleaning_status') or 'Missing'} | **Operator:** {ctx.get('cleaning_operator') or 'N/A'} | **Facility:** {ctx.get('cleaning_facility') or 'N/A'}",
            f"- **Cold Room / Unit:** {cs.get('storage_unit') or 'Missing log'} (Peak: **{cs.get('peak_temp_c') or '—'}°C**, Limit ≤ {cs.get('limit_c')}°C)",
            f"- **Certificate:** `{ctx.get('cert_no') or 'N/A'}` — Status: **{ctx.get('cert_status') or 'Missing'}**, Valid until: **{ctx.get('cert_valid_until') or 'N/A'}**",
            f"- **Lab / Analyst:** {ctx.get('lab_name') or 'N/A'} / {ctx.get('analyst') or 'N/A'}",
        ]
        return {
            "answer": f"**Exact People, Unit & Certificate Details — {mentioned_batch}:**\n\n" + "\n".join(lines),
            "actions": [{"label": f"Open {mentioned_batch}", "type": "open_batch", "batch_id": mentioned_batch}],
            "suggestions": [f"Why exactly did {mentioned_batch} fail?", f"Did {inv['supplier']['supplier_id']} have this before?"],
            "context_batch_id": mentioned_batch,
            "context_supplier_id": inv["supplier"]["supplier_id"],
        }

    # D) Specific Batch Cold-Storage timeline & cell proof
    if mentioned_batch and any(w in low for w in ("cold", "temp", "storage", "chiller", "excursion", "alarm", "degree", "cell", "over the limit", "how much over")):
        inv = investigate_batch(mentioned_batch, database, cfg)
        cs = inv["cold_storage"]
        if not cs["has_log"]:
            return {
                "answer": f"Batch **{mentioned_batch}** does **NOT** have a cold-storage log uploaded — so it is marked **MISSING** (never Passed). Upload the missing log to clear this check.",
                "actions": [{"label": f"Open {mentioned_batch}", "type": "open_batch", "batch_id": mentioned_batch}],
                "suggestions": [f"Why is {mentioned_batch} incomplete?", f"How to fix {mentioned_batch}?"],
                "context_batch_id": mentioned_batch,
                "context_supplier_id": inv["supplier"]["supplier_id"],
            }
        rows_txt = "\n".join(
            f"- **{r['timestamp'] or r['source_location']}**: **{r['temp_c']}°C**"
            + (f" (**+{round(r['temp_c'] - cs['limit_c'], 1)}°C over limit** ⚠️)" if r["breach"] else " (OK)")
            + (f" — Alarm: {r['alarm_status']}" if r["alarm_status"] else "")
            + f" (`{r['source_location']}`)"
            for r in cs["readings"][:10]
        )
        verdict = (
            f"🚨 **Temperature breach in {cs.get('storage_unit') or 'cold room'}!** Peak hit **{cs['peak_temp_c']}°C** (**+{round(cs['peak_temp_c'] - cs['limit_c'], 1)}°C above** safe limit ≤ **{cs['limit_c']}°C**) with **{cs['alarm_count']}** alarm(s)."
            if cs["excursion_count"] > 0
            else f"✅ All readings in **{cs.get('storage_unit') or 'cold room'}** stayed safe (≤ **{cs['limit_c']}°C**). Peak: **{cs['peak_temp_c']}°C**."
        )
        actions = [{"label": f"Open {mentioned_batch}", "type": "open_batch", "batch_id": mentioned_batch}]
        if cs.get("document_id"):
            br = next((r for r in cs["readings"] if r["breach"]), cs["readings"][0] if cs["readings"] else None)
            actions.append({"label": "See Exact Excel Cell", "type": "preview_doc", "document_id": cs["document_id"], "location": br["source_location"] if br else ""})
        return {
            "answer": (
                f"**Cold-Storage Exact Readings — {mentioned_batch}** (`{cs['filename']}`)\n"
                f"{verdict}\n\n"
                f"- Range: **{cs['min_temp_c']}°C – {cs['peak_temp_c']}°C** (Avg: {cs['avg_temp_c']}°C, Coverage: {cs['coverage_hours'] or 'N/A'} hrs)\n\n"
                f"**Timeline:**\n{rows_txt}"
            ),
            "actions": actions,
            "suggestions": [f"Why exactly did {mentioned_batch} fail?", f"How to fix {mentioned_batch}?", f"Did {inv['supplier']['supplier_id']} have this before?"],
            "context_batch_id": mentioned_batch,
            "context_supplier_id": inv["supplier"]["supplier_id"],
        }

    # E) Exact Proof / Where Did You Find That
    if mentioned_batch and any(w in low for w in ("proof", "source", "where did you", "evidence", "which file", "document")):
        inv = investigate_batch(mentioned_batch, database, cfg)
        items = inv["rejection_reasons"]
        if not items:
            return {
                "answer": f"**{mentioned_batch}** has no failing items — all proof files passed!",
                "actions": [{"label": f"Open {mentioned_batch}", "type": "open_batch", "batch_id": mentioned_batch}],
                "suggestions": ["Which batches failed?"],
                "context_batch_id": mentioned_batch,
                "context_supplier_id": inv["supplier"]["supplier_id"],
            }
        lines = "\n".join(
            f"- **{r['rule_name']}** ({r['status']}): Found `{r['found']}` in **`{r['source_filename'] or 'missing'}`** @ `{r['source_location'] or 'document-level'}`"
            for r in items
        )
        actions = [{"label": f"Open {mentioned_batch}", "type": "open_batch", "batch_id": mentioned_batch}]
        if items[0].get("document_id"):
            actions.append({"label": "Open First Proof File", "type": "preview_doc", "document_id": items[0]["document_id"], "location": items[0]["source_location"]})
        return {
            "answer": f"**Exact Proof Sources for {mentioned_batch}:**\n\n{lines}",
            "actions": actions,
            "suggestions": [f"Why exactly did {mentioned_batch} fail?", f"How to fix {mentioned_batch}?"],
            "context_batch_id": mentioned_batch,
            "context_supplier_id": inv["supplier"]["supplier_id"],
        }

    # F) DEEP "WHY DID IT HAPPEN, EXACTLY?" Investigation (Main hero handler!)
    if mentioned_batch and any(w in low for w in ("why", "reject", "fail", "cause", "happen", "investigat", "detail", "reason", "prev", "before", "history", "repeat", "who", "supplier", "conflict", "mismatch", "incomplete")):
        inv = investigate_batch(mentioned_batch, database, cfg)
        sup = inv["supplier"]
        prev = inv["previous_history"]

        steps_txt = "\n".join(f"{i}. {s}" for i, s in enumerate(inv["forensic_steps"], start=1)) if inv["forensic_steps"] else "No issues — every check passed!"
        causes_txt = "\n".join(f"- {c}" for c in inv["likely_causes"])
        if prev["is_repeat_issue"]:
            prev_txt = "⚠️ **YES — Repeat pattern!** Same supplier failed similarly before:\n" + "\n".join(
                f"- **{h['batch_id']}** ({h['date']}): {', '.join(h['shared_categories'])}"
                + (f" — peak **{h['peak_temp_c']}°C**" if h["peak_temp_c"] is not None else "")
                + (f" ({h['storage_unit']})" if h.get("storage_unit") else "")
                for h in prev["similar_failures_same_supplier"]
            )
        elif prev["same_supplier_batches"]:
            prev_txt = f"No exact repeat. Other batch(es) from **{sup['supplier_id']}**: " + ", ".join(
                f"**{h['batch_id']}** ({h['status']})" for h in prev["same_supplier_batches"]
            )
        else:
            prev_txt = "No earlier batches from this supplier yet."

        actions = [{"label": f"Open {mentioned_batch}", "type": "open_batch", "batch_id": mentioned_batch}]
        cs = inv["cold_storage"]
        if cs.get("document_id") and cs.get("excursion_count", 0) > 0:
            br = next(r for r in cs["readings"] if r["breach"])
            actions.append({"label": "See Cold-Storage Proof", "type": "preview_doc", "document_id": cs["document_id"], "location": br["source_location"]})
        elif inv["rejection_reasons"] and inv["rejection_reasons"][0].get("document_id"):
            r0 = inv["rejection_reasons"][0]
            actions.append({"label": "See Proof File", "type": "preview_doc", "document_id": r0["document_id"], "location": r0["source_location"]})

        return {
            "answer": (
                f"**Exact Breakdown — Why {mentioned_batch} Was {inv['status']} (Score {inv['score']}/100)**\n"
                f"**Product:** {inv['product']} | **Date:** {inv['received_at']}\n"
                f"**Supplier:** {sup['supplier_id']} — {sup['supplier_name']} (Score **{sup['score']}/100**, Pass rate **{sup['pass_rate']}%**)\n\n"
                f"**Exact Evidence Found:**\n{steps_txt}\n\n"
                f"**Why It Happened (Root Cause):**\n{causes_txt}\n\n"
                f"**Happened Before?**\n{prev_txt}\n\n"
                f"**Recommended First Step:** {inv['recommended_actions'][0]}"
            ),
            "actions": actions,
            "suggestions": [
                f"Show exact proof for {mentioned_batch}",
                f"Cold storage readings for {mentioned_batch}",
                f"Who was the operator / cold room?",
                f"How to fix {mentioned_batch}?",
            ],
            "context_batch_id": mentioned_batch,
            "context_supplier_id": sup["supplier_id"],
        }

    # G) Cross-batch "Why is cold storage / cleaning / X failing?"
    if "why" in low and any(w in low for w in ("cold", "temp", "clean", "fat", "antibiotic", "bacterial", "cert", "missing")):
        kw_map = [
            (("cold", "temp"), "Cold Chain"),
            (("clean",), "Hygiene"),
            (("fat",), "Fat"),
            (("antibiotic",), "Antibiotic"),
            (("bacterial", "spc"), "Bacterial"),
            (("cert",), "Supplier Compliance"),
            (("missing",), "Missing Evidence"),
        ]
        target_cat = next((cat for kws, cat in kw_map if any(k in low for k in kws)), "")
        matched_f = [
            f for f in all_findings
            if f["status"] in ("FAIL", "MISSING") and f.get("rule_id") != "RPT-001"
            and target_cat.lower() in (f.get("category", "") + " " + f.get("rule_name", "")).lower()
        ]
        if matched_f:
            by_sup = defaultdict(list)
            for f in matched_f:
                by_sup[f.get("supplier_id") or "UNLINKED"].append(f)
            sup_lines = "\n".join(
                f"- **{sid}** ({len(flist)} issue(s)): " + "; ".join(f"**{x.get('batch_id')}** (`{x.get('found')}` @ `{x.get('source_location')}`)" for x in flist[:4])
                for sid, flist in sorted(by_sup.items(), key=lambda x: len(x[1]), reverse=True)
            )
            top_sup = max(by_sup.items(), key=lambda x: len(x[1]))[0]
            return {
                "answer": (
                    f"**Why '{target_cat}' Issues Are Happening ({len(matched_f)} total):**\n\n"
                    f"{sup_lines}\n\n"
                    f"**Pattern:** **{top_sup}** accounts for the most `{target_cat}` failures."
                ),
                "actions": [{"label": f"Inspect {matched_f[0].get('batch_id')}", "type": "open_batch", "batch_id": matched_f[0].get("batch_id")}] if matched_f[0].get("batch_id") else [],
                "suggestions": [f"Tell me about {top_sup}", "Which supplier is worst?"],
                "context_batch_id": matched_f[0].get("batch_id"),
                "context_supplier_id": top_sup if top_sup != "UNLINKED" else None,
            }

    # H) Product-specific query ("how is ghee / milk / curd doing?")
    prod_hit = next((b["product"] for b in batches if b["product"].lower() in low or any(w in b["product"].lower() for w in ("ghee", "curd", "buffalo", "toned", "full cream", "paneer", "butter") if w in low)), None)
    if prod_hit:
        pb = [b for b in batches if b["product"] == prod_hit]
        lines = "\n".join(f"- **{b['batch_id']}** ({b['received_at']}, {b.get('supplier_id')}): **{b['audit_status']}** — Score **{b['score']}/100**" for b in pb)
        failed_b = next((b["batch_id"] for b in pb if b["audit_status"] == "FAIL"), pb[0]["batch_id"])
        return {
            "answer": f"**{prod_hit} — {len(pb)} batch(es):**\n\n{lines}",
            "actions": [{"label": f"Open {failed_b}", "type": "open_batch", "batch_id": failed_b}],
            "suggestions": [f"Why exactly did {failed_b} fail?", "Which supplier is worst?"],
            "context_batch_id": failed_b,
            "context_supplier_id": None,
        }

    # I) Supplier query (specific or ranking)
    sup_target = mentioned_sups[0] if mentioned_sups else (last_supplier_id if "they" in low or "this supplier" in low else None)
    if sup_target or any(w in low for w in ("worst supplier", "best supplier", "repeat", "scorecard", "which supplier", "why is sup")):
        if sup_target and not any(w in low for w in ("all supplier", "rank", "compare all")):
            sm = next(s for s in metrics if s["supplier_id"] == sup_target)
            s_batches = [b for b in batches if b.get("supplier_id") == sup_target]
            b_list = "\n".join(f"- **{b['batch_id']}** ({b['received_at']}, {b['product']}): **{b['audit_status']}** — Score **{b['score']}**" for b in s_batches)
            rep_list = (
                "\n".join(f"- **{r['category']}** across **{r['batch_count']} batches** ({', '.join(a['batch_id'] for a in r['affected_batches'])})" for r in sm["repeat_failure_categories"])
                if sm["repeat_failure_categories"] else "- None"
            )
            worst_b = min(s_batches, key=lambda x: x["score"])["batch_id"] if s_batches else None
            return {
                "answer": (
                    f"**Why {sm['supplier_id']} ({sm['supplier_name']}) Has Score {sm['score']}/100:**\n\n"
                    f"- Pass Rate: **{sm['pass_rate']}%** across **{sm['batches_audited']}** batch(es)\n"
                    f"- Failed checks: **{sm['fail_count']}** | Missing: **{sm['missing_count']}** | Review: **{sm['review_count']}**\n\n"
                    f"**Batches:**\n{b_list}\n\n"
                    f"**Repeat Failure Patterns:**\n{rep_list}"
                ),
                "actions": [{"label": f"Investigate {worst_b}", "type": "open_batch", "batch_id": worst_b}] if worst_b else [],
                "suggestions": [f"Why exactly did {worst_b} fail?" if worst_b else "Summary", "Compare SUP-A and SUP-B"],
                "context_batch_id": worst_b,
                "context_supplier_id": sup_target,
            }
        ordered = sorted(metrics, key=lambda x: x["score"])
        lines = "\n".join(
            f"- **{s['supplier_id']}** ({s['supplier_name']}): Score **{s['score']}/100**, Pass **{s['pass_rate']}%**, Fails **{s['fail_count']}**, Repeats **{len(s['repeat_failure_categories'])}**"
            for s in ordered
        )
        worst = ordered[0]
        return {
            "answer": f"**Supplier Ranking (Lowest First):**\n\n{lines}\n\n⚠️ Worst performer: **{worst['supplier_id']}** (Score **{worst['score']}/100**).",
            "actions": [{"label": "Open Suppliers", "type": "navigate", "page": "suppliers"}],
            "suggestions": [f"Why is {worst['supplier_id']} bad?", f"Compare {ordered[-1]['supplier_id']} and {worst['supplier_id']}"],
            "context_batch_id": None,
            "context_supplier_id": worst["supplier_id"],
        }

    # J) Batch lists (failed / missing / passed)
    if any(w in low for w in ("which batch", "failed", "rejected", "missing", "incomplete", "passed", "clean", "list")):
        if "miss" in low or "incomplete" in low:
            target = [b for b in batches if b["audit_status"] == "INCOMPLETE"]
            title = "Batches Missing Documents / Incomplete"
        elif "pass" in low or "clean" in low:
            target = [b for b in batches if b["audit_status"] == "PASS"]
            title = "Passed Batches"
        else:
            target = [b for b in batches if b["audit_status"] == "FAIL"]
            title = "Failed / Rejected Batches"
        if not target:
            return {"answer": f"No batches currently match **{title}**.", "actions": [], "suggestions": ["Summary"], "context_batch_id": None, "context_supplier_id": None}
        lines = "\n".join(f"- **{b['batch_id']}** ({b['product']}, {b.get('supplier_id')}, {b.get('received_at')}) — Score **{b['score']}**" for b in target)
        return {
            "answer": f"**{title} ({len(target)}):**\n\n{lines}",
            "actions": [{"label": f"Investigate {target[0]['batch_id']}", "type": "open_batch", "batch_id": target[0]["batch_id"]}],
            "suggestions": [f"Why exactly did {target[0]['batch_id']} fail?", "Why is cold storage failing?"],
            "context_batch_id": target[0]["batch_id"],
            "context_supplier_id": target[0].get("supplier_id"),
        }

    # K) Active rules / thresholds query
    if any(w in low for w in ("rule", "limit", "threshold", "allowed")):
        relevant = [
            r for r in cfg.quality_rules
            if any(k in low for k in (r.parameter.lower(), r.rule_id.lower(), r.parameter.split("_")[0].lower()))
            or ("temp" in low and "temp" in r.parameter)
            or ("limit" in low or "threshold" in low or "rule" in low)
        ][:8]
        lines = "\n".join(f"- **{r.rule_id} ({r.rule_name})**: `{r.expected_display()}` ({r.severity.value})" for r in relevant)
        return {
            "answer": f"**Active Quality Limits (v{cfg.rules_version}):**\n\n{lines}\n\nYou can adjust any limit manually in **Rules & Limits**.",
            "actions": [{"label": "Open Rules & Limits", "type": "navigate", "page": "rules"}],
            "suggestions": ["Which batches failed?", "Why is cold storage failing?"],
            "context_batch_id": None,
            "context_supplier_id": None,
        }

    # L) Default Executive Summary
    p_cnt = sum(1 for b in batches if b["audit_status"] == "PASS")
    f_cnt = sum(1 for b in batches if b["audit_status"] == "FAIL")
    i_cnt = sum(1 for b in batches if b["audit_status"] == "INCOMPLETE")
    open_exc = sum(1 for f in all_findings if f["status"] in ("FAIL", "MISSING", "REVIEW") and f.get("review_status") == "open")
    sample = next((b["batch_id"] for b in batches if b["audit_status"] == "FAIL"), batches[0]["batch_id"])
    return {
        "answer": (
            f"**LactaOps Summary ({len(batches)} batches):**\n"
            f"- ✅ Passed: **{p_cnt}** | ❌ Failed: **{f_cnt}** | ⚠️ Missing Docs: **{i_cnt}**\n"
            f"- Open issues: **{open_exc}**\n\n"
            f"I remember what we're talking about — try asking:\n"
            f"- *\"Why exactly did {sample} fail?\"*\n"
            f"- *\"Why is cold storage failing?\"*\n"
            f"- *\"Compare SUP-A and SUP-B\"*\n"
            f"- *\"How do I fix BG-2026-007?\"*"
        ),
        "actions": [{"label": f"Investigate {sample}", "type": "open_batch", "batch_id": sample}],
        "suggestions": [
            f"Why exactly did {sample} fail?",
            "Why is cold storage failing?",
            "Compare SUP-A and SUP-B",
            "Which batches are missing documents?",
        ],
        "context_batch_id": sample,
        "context_supplier_id": None,
    }
