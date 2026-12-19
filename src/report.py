"""Audit-ready PDF (ReportLab) and CSV report generation for batches and suppliers."""

from __future__ import annotations

import csv
import io
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from src.config_loader import BatchGuardConfig, REPORTS_DIR, load_config

STATUS_COLORS = {
    "PASS": colors.HexColor("#1B7F4B"),
    "FAIL": colors.HexColor("#C0392B"),
    "MISSING": colors.HexColor("#D97706"),
    "REVIEW": colors.HexColor("#6D28D9"),
    "INCOMPLETE": colors.HexColor("#D97706"),
}

BRAND_DARK = colors.HexColor("#16324F")
BRAND_ACCENT = colors.HexColor("#2A6F97")
LIGHT_BG = colors.HexColor("#F1F5F9")
WARN_BG = colors.HexColor("#FEF3C7")


def _pdf_styles():
    styles = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "BGTitle",
            parent=styles["Heading1"],
            fontSize=18,
            textColor=BRAND_DARK,
            spaceAfter=4,
        ),
        "subtitle": ParagraphStyle(
            "BGSubtitle",
            parent=styles["Normal"],
            fontSize=9,
            textColor=colors.HexColor("#475569"),
            spaceAfter=8,
        ),
        "h2": ParagraphStyle(
            "BGH2",
            parent=styles["Heading2"],
            fontSize=12,
            textColor=BRAND_DARK,
            spaceBefore=10,
            spaceAfter=4,
        ),
        "cell": ParagraphStyle(
            "BGCell",
            parent=styles["Normal"],
            fontSize=7.2,
            leading=9.2,
            textColor=colors.HexColor("#1E293B"),
        ),
        "disclaimer": ParagraphStyle(
            "BGDisclaimer",
            parent=styles["Normal"],
            fontSize=7.5,
            leading=9.5,
            textColor=colors.HexColor("#92400E"),
        ),
    }


def _safe_p(text: Any, style: ParagraphStyle) -> Paragraph:
    raw = str(text if text is not None else "")
    escaped = raw.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return Paragraph(escaped, style)


def generate_batch_csv(
    batch: Dict[str, Any],
    findings: List[Dict[str, Any]],
    documents: List[Dict[str, Any]],
) -> bytes:
    """Return UTF-8 CSV bytes of batch findings with full source traceability."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "batch_id",
            "product",
            "supplier_id",
            "supplier_name",
            "audit_id",
            "rule_id",
            "rule_name",
            "rule_version",
            "severity",
            "status",
            "expected",
            "found",
            "unit",
            "source_filename",
            "source_location",
            "confidence",
            "review_status",
            "review_notes",
            "message",
        ]
    )
    for f in findings:
        writer.writerow(
            [
                batch.get("batch_id", ""),
                batch.get("product", ""),
                batch.get("supplier_id", ""),
                batch.get("supplier_name", ""),
                f.get("audit_id", ""),
                f.get("rule_id", ""),
                f.get("rule_name", ""),
                f.get("rule_version", ""),
                f.get("severity", ""),
                f.get("status", ""),
                f.get("expected", ""),
                f.get("found", ""),
                f.get("unit", ""),
                f.get("source_filename", ""),
                f.get("source_location", ""),
                f.get("confidence", ""),
                f.get("review_status", ""),
                f.get("review_notes", ""),
                f.get("message", ""),
            ]
        )
    return buf.getvalue().encode("utf-8")


def generate_supplier_csv(
    supplier_metric: Dict[str, Any],
    batches: List[Dict[str, Any]],
    findings: List[Dict[str, Any]],
) -> bytes:
    """Return UTF-8 CSV bytes for a supplier summary across batches."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "supplier_id",
            "supplier_name",
            "batch_id",
            "product",
            "received_at",
            "batch_status",
            "batch_score",
            "rule_id",
            "category",
            "severity",
            "finding_status",
            "expected",
            "found",
            "source_filename",
            "source_location",
            "message",
        ]
    )
    b_map = {b["batch_id"]: b for b in batches}
    for f in findings:
        b = b_map.get(f.get("batch_id"), {})
        writer.writerow(
            [
                supplier_metric.get("supplier_id", ""),
                supplier_metric.get("supplier_name", ""),
                f.get("batch_id") or "MULTI-BATCH",
                b.get("product", ""),
                b.get("received_at", ""),
                b.get("audit_status", ""),
                b.get("score", ""),
                f.get("rule_id", ""),
                f.get("category", ""),
                f.get("severity", ""),
                f.get("status", ""),
                f.get("expected", ""),
                f.get("found", ""),
                f.get("source_filename", ""),
                f.get("source_location", ""),
                f.get("message", ""),
            ]
        )
    return buf.getvalue().encode("utf-8")


def generate_batch_pdf(
    batch: Dict[str, Any],
    findings: List[Dict[str, Any]],
    documents: List[Dict[str, Any]],
    config: Optional[BatchGuardConfig] = None,
    save_path: Optional[Path] = None,
) -> bytes:
    """Generate an audit-ready traceable PDF report for a single batch."""
    cfg = config or load_config()
    styles = _pdf_styles()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(A4),
        leftMargin=12 * mm,
        rightMargin=12 * mm,
        topMargin=12 * mm,
        bottomMargin=12 * mm,
    )

    story = []
    story.append(_safe_p(f"LactaOps — Batch Audit Report: {batch.get('batch_id', '')}", styles["title"]))
    audit_ids = sorted({f.get("audit_id", "") for f in findings if f.get("audit_id")})
    generated_at = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    story.append(
        _safe_p(
            f"Generated: {generated_at}  |  Audit Run: {', '.join(audit_ids) or 'N/A'}  |  Rules Version: {cfg.rules_version}",
            styles["subtitle"],
        )
    )

    # Honesty / synthetic disclaimer banner
    if not cfg.is_verified:
        disc_tbl = Table(
            [[_safe_p(
                "NOTICE: Generated using ILLUSTRATIVE SYNTHETIC demo rules (NOT confirmed Sid's Farm limits). "
                "LactaOps supports quality review and audit preparation only and does not replace laboratory testing, "
                "regulatory interpretation, or human release approval.",
                styles["disclaimer"],
            )]],
            colWidths=[270 * mm],
        )
        disc_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), WARN_BG),
                    ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#F59E0B")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(disc_tbl)
        story.append(Spacer(1, 6))

    # Summary strip
    counts = {s: sum(1 for f in findings if f.get("status") == s) for s in ("PASS", "FAIL", "MISSING", "REVIEW")}
    b_status = str(batch.get("audit_status", "INCOMPLETE"))
    meta_rows = [
        ["Batch ID", "Product", "Supplier / Source Centre", "Received Date", "Overall Status", "Score", "Checks (P/F/M/R)"],
        [
            batch.get("batch_id", ""),
            batch.get("product", ""),
            f"{batch.get('supplier_id') or 'Unknown'} — {batch.get('supplier_name') or 'Unlinked'}",
            batch.get("received_at", ""),
            b_status,
            f"{batch.get('score', 0):.1f} / 100",
            f"{counts['PASS']} / {counts['FAIL']} / {counts['MISSING']} / {counts['REVIEW']}",
        ],
    ]
    meta_tbl = Table(meta_rows, colWidths=[30 * mm, 38 * mm, 68 * mm, 28 * mm, 28 * mm, 24 * mm, 54 * mm])
    meta_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), BRAND_DARK),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("BACKGROUND", (0, 1), (-1, 1), LIGHT_BG),
                ("TEXTCOLOR", (4, 1), (4, 1), STATUS_COLORS.get(b_status, BRAND_DARK)),
                ("FONTNAME", (4, 1), (5, 1), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(meta_tbl)
    story.append(Spacer(1, 8))

    # Findings table with full evidence traceability
    story.append(_safe_p("Quality Rule Findings & Evidence Traceability", styles["h2"]))
    hdr = ["Rule", "Rule Name / Version", "Status", "Severity", "Expected", "Found", "Source File & Location", "Conf.", "Notes / Message"]
    rows = [[_safe_p(f"<b>{h}</b>", styles["cell"]) for h in hdr]]
    status_styles = []
    for i, f in enumerate(findings, start=1):
        st = f.get("status", "")
        src_str = f"{f.get('source_filename') or '—'} | {f.get('source_location') or '—'}"
        conf_str = f"{float(f['confidence']):.2f}" if f.get("confidence") is not None else "—"
        msg_str = f.get("message", "")
        if f.get("review_notes"):
            msg_str += f" [Review: {f['review_notes']}]"
        rows.append(
            [
                _safe_p(f.get("rule_id", ""), styles["cell"]),
                _safe_p(f"{f.get('rule_name', '')}\n(v{f.get('rule_version', '')})", styles["cell"]),
                _safe_p(f"<b>{st}</b>", styles["cell"]),
                _safe_p(f.get("severity", ""), styles["cell"]),
                _safe_p(f.get("expected", ""), styles["cell"]),
                _safe_p(f.get("found", ""), styles["cell"]),
                _safe_p(src_str, styles["cell"]),
                _safe_p(conf_str, styles["cell"]),
                _safe_p(msg_str, styles["cell"]),
            ]
        )
        status_styles.append(("TEXTCOLOR", (2, i), (2, i), STATUS_COLORS.get(st, BRAND_DARK)))

    col_widths = [18 * mm, 36 * mm, 16 * mm, 15 * mm, 30 * mm, 31 * mm, 48 * mm, 12 * mm, 64 * mm]
    ftbl = Table(rows, colWidths=col_widths, repeatRows=1)
    ftbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BG),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
            ]
            + status_styles
        )
    )
    story.append(ftbl)
    story.append(Spacer(1, 8))

    # Document inventory table
    story.append(_safe_p("Document Inventory & Integrity Hashes", styles["h2"]))
    dhdr = ["Filename", "Detected Type", "Status", "Method", "Pages/Sheets", "Avg Conf.", "SHA-256 (first 16)"]
    drows = [[_safe_p(f"<b>{h}</b>", styles["cell"]) for h in dhdr]]
    for d in documents:
        drows.append(
            [
                _safe_p(d.get("original_filename", ""), styles["cell"]),
                _safe_p(d.get("document_type", ""), styles["cell"]),
                _safe_p(d.get("extraction_status", ""), styles["cell"]),
                _safe_p(d.get("extraction_method", ""), styles["cell"]),
                _safe_p(str(d.get("page_count", 1)), styles["cell"]),
                _safe_p(f"{float(d.get('avg_confidence', 0)):.2f}", styles["cell"]),
                _safe_p(str(d.get("file_hash", ""))[:16], styles["cell"]),
            ]
        )
    dtbl = Table(drows, colWidths=[68 * mm, 36 * mm, 32 * mm, 26 * mm, 24 * mm, 22 * mm, 62 * mm], repeatRows=1)
    dtbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BG),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    story.append(dtbl)

    doc.build(story)
    pdf_bytes = buf.getvalue()
    if save_path:
        save_path.parent.mkdir(parents=True, exist_ok=True)
        save_path.write_bytes(pdf_bytes)
    return pdf_bytes


def generate_supplier_pdf(
    metric: Dict[str, Any],
    batches: List[Dict[str, Any]],
    findings: List[Dict[str, Any]],
    config: Optional[BatchGuardConfig] = None,
    save_path: Optional[Path] = None,
) -> bytes:
    """Generate a traceable supplier scorecard & repeat-failure PDF summary."""
    cfg = config or load_config()
    styles = _pdf_styles()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
    )

    story = []
    sid = metric.get("supplier_id", "")
    sname = metric.get("supplier_name", sid)
    story.append(_safe_p(f"LactaOps — Supplier Scorecard: {sid}", styles["title"]))
    story.append(
        _safe_p(
            f"{sname}  |  Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}  |  Rules Version: {cfg.rules_version}",
            styles["subtitle"],
        )
    )

    formula_txt = cfg.scoring_config.get("supplier_score_formula", {}).get("formula_text", "")
    story.append(
        _safe_p(
            f"<b>Scoring Formula (Configurable):</b> {formula_txt}<br/>"
            f"<i>Note: Unlinked or low-confidence REVIEW items are never converted into confirmed supplier failures. "
            f"All demo thresholds are synthetic unless marked verified.</i>",
            styles["disclaimer"],
        )
    )
    story.append(Spacer(1, 8))

    kpi_rows = [
        ["Batches Audited", "Pass Rate", "Score", "Fail Checks", "Missing Checks", "Review Checks"],
        [
            str(metric.get("batches_audited", 0)),
            f"{metric.get('pass_rate', 0):.1f}%",
            f"{metric.get('score', 0):.1f} / 100",
            str(metric.get("fail_count", 0)),
            str(metric.get("missing_count", 0)),
            str(metric.get("review_count", 0)),
        ],
    ]
    ktbl = Table(kpi_rows, colWidths=[30 * mm] * 6)
    ktbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), BRAND_ACCENT),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("BACKGROUND", (0, 1), (-1, 1), LIGHT_BG),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(ktbl)

    # Repeat failures
    reps = metric.get("repeat_failure_categories", [])
    story.append(_safe_p("Repeat Failure Categories", styles["h2"]))
    if reps:
        rhdr = ["Category", "Batches Affected", "Batch IDs & Dates"]
        rrows = [[_safe_p(f"<b>{h}</b>", styles["cell"]) for h in rhdr]]
        for r in reps:
            aff = ", ".join(f"{a['batch_id']} ({a['date']})" for a in r.get("affected_batches", []))
            rrows.append([_safe_p(r["category"], styles["cell"]), _safe_p(str(r["batch_count"]), styles["cell"]), _safe_p(aff, styles["cell"])])
        rtbl = Table(rrows, colWidths=[65 * mm, 28 * mm, 87 * mm])
        rtbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#FEE2E2")),
                    ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#FCA5A5")),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(rtbl)
    else:
        story.append(_safe_p("No repeat failure categories detected across audited batches.", styles["cell"]))

    # Audited batches list
    story.append(_safe_p("Audited Batches", styles["h2"]))
    bhdr = ["Batch ID", "Product", "Received Date", "Status", "Score"]
    brows = [[_safe_p(f"<b>{h}</b>", styles["cell"]) for h in bhdr]]
    for b in batches:
        brows.append(
            [
                _safe_p(b.get("batch_id", ""), styles["cell"]),
                _safe_p(b.get("product", ""), styles["cell"]),
                _safe_p(b.get("received_at", ""), styles["cell"]),
                _safe_p(b.get("audit_status", ""), styles["cell"]),
                _safe_p(f"{b.get('score', 0):.1f}", styles["cell"]),
            ]
        )
    btbl = Table(brows, colWidths=[34 * mm, 50 * mm, 34 * mm, 32 * mm, 30 * mm], repeatRows=1)
    btbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BG),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    story.append(btbl)

    # Key non-pass findings
    non_pass = [f for f in findings if f.get("status") != "PASS"]
    story.append(_safe_p(f"Non-Pass Findings ({len(non_pass)})", styles["h2"]))
    if non_pass:
        fhdr = ["Batch", "Rule", "Status", "Expected", "Found", "Source"]
        frows = [[_safe_p(f"<b>{h}</b>", styles["cell"]) for h in fhdr]]
        for f in non_pass[:40]:
            frows.append(
                [
                    _safe_p(f.get("batch_id") or "MULTI", styles["cell"]),
                    _safe_p(f.get("rule_id", ""), styles["cell"]),
                    _safe_p(f.get("status", ""), styles["cell"]),
                    _safe_p(f.get("expected", ""), styles["cell"]),
                    _safe_p(f.get("found", ""), styles["cell"]),
                    _safe_p(f"{f.get('source_filename', '')} | {f.get('source_location', '')}", styles["cell"]),
                ]
            )
        ftbl = Table(frows, colWidths=[24 * mm, 18 * mm, 18 * mm, 32 * mm, 38 * mm, 50 * mm], repeatRows=1)
        ftbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BG),
                    ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ]
            )
        )
        story.append(ftbl)

    doc.build(story)
    pdf_bytes = buf.getvalue()
    if save_path:
        save_path.parent.mkdir(parents=True, exist_ok=True)
        save_path.write_bytes(pdf_bytes)
    return pdf_bytes


def export_batch_report_files(
    batch: Dict[str, Any],
    findings: List[Dict[str, Any]],
    documents: List[Dict[str, Any]],
    config: Optional[BatchGuardConfig] = None,
) -> Dict[str, Path]:
    """Save batch PDF and CSV to data/reports/ and return paths."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    bid = batch["batch_id"]
    pdf_path = REPORTS_DIR / f"batch_report_{bid}.pdf"
    csv_path = REPORTS_DIR / f"batch_report_{bid}.csv"
    generate_batch_pdf(batch, findings, documents, config=config, save_path=pdf_path)
    csv_path.write_bytes(generate_batch_csv(batch, findings, documents))
    return {"pdf": pdf_path, "csv": csv_path}

