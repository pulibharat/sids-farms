"""BatchGuard — Streamlit Dashboard for Evidence-Traceable Dairy Quality Auditing."""

from __future__ import annotations

import io
import json
import re
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

# Ensure project root is importable when invoked via `streamlit run src/app.py`
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import openpyxl
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.audit import run_audit_session
from src.config_loader import ensure_data_dirs, load_config
from src.db import Database
from src.evaluation import run_evaluation
from src.generate_synthetic import FILES_DIR, GT_PATH, generate_synthetic_dataset
from src.models import DOCUMENT_TYPE_LABELS
from src.pdf_extract import render_pdf_page_image
from src.report import (
    generate_batch_csv,
    generate_batch_pdf,
    generate_supplier_csv,
    generate_supplier_pdf,
)

# ---------------- Page Config & Styling ----------------
st.set_page_config(
    page_title="BatchGuard — Quality-Document Audit Platform",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    .bg-banner {
        background: #FEF3C7;
        border: 1px solid #F59E0B;
        border-radius: 8px;
        padding: 10px 14px;
        color: #78350F;
        font-size: 0.88rem;
        margin-bottom: 14px;
    }
    .bg-verified {
        background: #DCFCE7;
        border: 1px solid #16A34A;
        border-radius: 8px;
        padding: 10px 14px;
        color: #14532D;
        font-size: 0.88rem;
        margin-bottom: 14px;
    }
    .status-badge {
        display: inline-block;
        padding: 2px 10px;
        border-radius: 12px;
        font-weight: 700;
        font-size: 0.78rem;
        color: white;
        letter-spacing: 0.3px;
    }
    .badge-PASS { background-color: #1B7F4B; }
    .badge-FAIL { background-color: #C0392B; }
    .badge-MISSING { background-color: #D97706; }
    .badge-INCOMPLETE { background-color: #D97706; }
    .badge-REVIEW { background-color: #6D28D9; }
    .metric-card {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 12px 16px;
        text-align: center;
    }
    .metric-card .val {
        font-size: 1.7rem;
        font-weight: 800;
        color: #16324F;
        line-height: 1.1;
    }
    .metric-card .lbl {
        font-size: 0.78rem;
        color: #64748B;
        margin-top: 4px;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    div[data-testid="stSidebar"] {
        background-color: #0F2537;
    }
    div[data-testid="stSidebar"] * {
        color: #F1F5F9;
    }
    div[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] * {
        color: #0F172A !important;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

ensure_data_dirs()
cfg = load_config()
db = Database()


def badge_html(status: str) -> str:
    st_up = str(status or "UNKNOWN").upper()
    return f'<span class="status-badge badge-{st_up}">{st_up}</span>'


def kpi_card(label: str, value: Any, color: str = "#16324F") -> None:
    st.markdown(
        f'<div class="metric-card"><div class="val" style="color:{color};">{value}</div>'
        f'<div class="lbl">{label}</div></div>',
        unsafe_allow_html=True,
    )


def render_disclaimer_banner() -> None:
    if not cfg.is_verified:
        st.markdown(
            f'<div class="bg-banner">⚠️ <b>Illustrative Synthetic Demo Mode</b> — Active ruleset '
            f'<code>{cfg.rules_version}</code> contains <b>synthetic demo thresholds</b> (NOT confirmed '
            f'Sid\'s Farm limits). BatchGuard supports quality review and audit preparation only; it does '
            f'not replace laboratory testing, regulatory interpretation, or human release approval.</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f'<div class="bg-verified">✅ <b>Verified Ruleset Active:</b> <code>{cfg.rules_version}</code> '
            f'({cfg.rules_metadata.get("rule_source", "")}). Always retain human QA sign-off for batch release.</div>',
            unsafe_allow_html=True,
        )


def _preview_source_document(doc: Dict[str, Any], highlight_location: str = "") -> None:
    """Inline evidence preview for PDFs (rendered page), images, and Excel (highlighted cell)."""
    if not doc:
        st.info("No source document attached to this finding.")
        return
    fpath = Path(doc["stored_path"])
    st.markdown(f"**File:** `{doc['original_filename']}` &nbsp;|&nbsp; **Type:** `{doc['document_type']}` &nbsp;|&nbsp; **Method:** `{doc.get('extraction_method')}` &nbsp;|&nbsp; **Avg Conf:** `{float(doc.get('avg_confidence', 0)):.2f}`")
    st.caption(f"SHA-256: `{doc.get('file_hash', '')}`")
    if highlight_location:
        st.markdown(f"**Referenced Location:** `{highlight_location}`")

    if not fpath.exists():
        st.warning(f"Archived source file not found at `{fpath}`.")
        return

    ext = fpath.suffix.lower()
    if ext == ".pdf":
        page_count = max(1, int(doc.get("page_count") or 1))
        default_page = 1
        pm = re.search(r"page\s+(\d+)", highlight_location or "", re.I)
        if pm:
            default_page = max(1, min(page_count, int(pm.group(1))))
        page_no = (
            st.number_input("Page", min_value=1, max_value=page_count, value=default_page, key=f"pg_{doc['document_id']}_{highlight_location}")
            if page_count > 1
            else default_page
        )
        try:
            img = render_pdf_page_image(fpath, page_no=page_no, scale=1.6)
            st.image(img, caption=f"{doc['original_filename']} — Page {page_no}/{page_count}", use_container_width=True)
        except Exception as exc:
            st.error(f"Could not render PDF preview (may be corrupt): {exc}")
            if doc.get("raw_text_preview"):
                st.text_area("Extracted Text Preview", doc["raw_text_preview"], height=200)

    elif ext in {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}:
        try:
            st.image(str(fpath), caption=doc["original_filename"], use_container_width=True)
        except Exception as exc:
            st.error(f"Could not display image: {exc}")
        with st.expander("View OCR Extracted Text"):
            st.text(doc.get("raw_text_preview") or "(No text extracted)")

    elif ext in {".xlsx", ".xlsm"}:
        try:
            wb = openpyxl.load_workbook(str(fpath), data_only=True)
            sheets = wb.sheetnames
            default_sheet = sheets[0]
            target_row = None
            target_col = None
            # Parse Sheet!B13
            cm = re.search(r"([^!|]+)!([A-Z]+)(\d+)", highlight_location or "")
            if cm:
                s_cand = cm.group(1).strip()
                if s_cand in sheets:
                    default_sheet = s_cand
                col_letters = cm.group(2)
                target_row = int(cm.group(3)) - 1  # 0-based df index
                col_idx = 0
                for ch in col_letters:
                    col_idx = col_idx * 26 + (ord(ch) - ord("A") + 1)
                target_col = col_idx - 1

            chosen_sheet = st.selectbox(
                "Worksheet",
                sheets,
                index=sheets.index(default_sheet),
                key=f"ws_{doc['document_id']}_{highlight_location}",
            )
            ws = wb[chosen_sheet]
            rows = [["" if c is None else str(c) for c in r] for r in ws.iter_rows(values_only=True)]
            wb.close()
            if rows:
                max_c = max(len(r) for r in rows)
                cols = [openpyxl.utils.get_column_letter(i + 1) for i in range(max_c)]
                padded = [r + [""] * (max_c - len(r)) for r in rows]
                df_sheet = pd.DataFrame(padded, columns=cols)
                df_sheet.index = [str(i + 1) for i in range(len(df_sheet))]

                def _highlight(data: pd.DataFrame):
                    styles = pd.DataFrame("", index=data.index, columns=data.columns)
                    if chosen_sheet == default_sheet and target_row is not None and 0 <= target_row < len(data):
                        if target_col is not None and 0 <= target_col < len(data.columns):
                            styles.iloc[target_row, :] = "background-color: #FEF3C7;"
                            styles.iloc[target_row, target_col] = "background-color: #FCA5A5; font-weight: bold;"
                    return styles

                st.dataframe(df_sheet.style.apply(_highlight, axis=None), use_container_width=True, height=340)
            else:
                st.info("Worksheet is empty.")
        except Exception as exc:
            st.error(f"Could not preview Excel workbook: {exc}")
    elif ext == ".csv":
        try:
            st.dataframe(pd.read_csv(fpath), use_container_width=True)
        except Exception as exc:
            st.error(f"Could not preview CSV: {exc}")
    else:
        st.text(doc.get("raw_text_preview") or "(No text preview available)")


# ---------------- Sidebar ----------------
with st.sidebar:
    st.markdown("## 🛡️ BatchGuard")
    st.caption("Expanded Quality-Document Audit Platform")
    st.markdown("---")

    role = st.selectbox(
        "User Role View",
        ["Quality Manager", "Procurement Manager", "External Auditor (Read-Only)"],
        help="Lightweight prototype role switcher reflecting Section 2 of the build brief.",
    )

    if role == "Quality Manager":
        pages = [
            "Upload & Audit",
            "Batch Overview",
            "Batch Detail",
            "Exception Queue",
            "Supplier Scorecards",
            "Audit Reports",
            "Rules & Data Status",
            "Evaluation & Metrics",
        ]
    elif role == "Procurement Manager":
        pages = [
            "Supplier Scorecards",
            "Batch Overview",
            "Audit Reports",
            "Exception Queue",
            "Rules & Data Status",
        ]
    else:
        pages = [
            "Batch Overview",
            "Batch Detail",
            "Audit Reports",
            "Supplier Scorecards",
            "Rules & Data Status",
            "Evaluation & Metrics",
        ]

    # Allow programmatic navigation jump from Batch Overview -> Batch Detail
    if "nav_page" in st.session_state and st.session_state["nav_page"] in pages:
        default_idx = pages.index(st.session_state.pop("nav_page"))
    else:
        default_idx = 0

    selected_page = st.radio("Navigation", pages, index=default_idx)

    st.markdown("---")
    latest_run = db.get_latest_audit_run()
    batches_all = db.get_batches()
    open_exc = len(db.get_findings(statuses=["FAIL", "MISSING", "REVIEW"]))
    st.markdown(f"**Rules Version:** `{cfg.rules_version}`")
    st.markdown(f"**Batches in DB:** `{len(batches_all)}`")
    st.markdown(f"**Non-Pass Findings:** `{open_exc}`")
    if latest_run:
        st.caption(f"Last Run: `{latest_run['audit_id']}` ({latest_run['elapsed_seconds']}s)")


# ---------------- Main Title + Banner ----------------
st.title("BatchGuard — Batch Quality-Document Audit Platform")
render_disclaimer_banner()


# =====================================================================
# PAGE 1: UPLOAD & AUDIT
# =====================================================================
if selected_page == "Upload & Audit":
    st.header("Upload & Audit Session")
    st.write(
        "Upload a batch of mixed quality documents (**PDF text & scanned, PNG/JPG images, Excel `.xlsx`/`.xls`/`.csv`, or a `.zip` folder**) "
        "or load the built-in **synthetic 34-file demo dataset** covering clean, failing, repeat-failure, missing, scanned OCR, conflict, and unlinked edge cases."
    )

    col_u1, col_u2 = st.columns([2, 1])
    with col_u1:
        uploaded = st.file_uploader(
            "Select multiple files or a .zip folder",
            type=["pdf", "png", "jpg", "jpeg", "tif", "tiff", "xlsx", "xlsm", "xls", "csv", "zip"],
            accept_multiple_files=True,
        )
        reset_existing = st.checkbox("Replace previous audit data (clean session)", value=True)
        run_uploaded = st.button("🚀 Run Audit on Uploaded Files", type="primary", disabled=not uploaded)

    with col_u2:
        st.markdown("##### Quick Demo Flow")
        st.info("Generates/loads **34 clearly-labeled synthetic documents** across **7 dairy batches** & **3 suppliers**.")
        run_demo = st.button("📦 Load & Audit Synthetic Demo Dataset", use_container_width=True)

    if run_demo:
        if not FILES_DIR.exists() or not any(FILES_DIR.iterdir()):
            with st.spinner("Generating synthetic demo documents and answer key..."):
                generate_synthetic_dataset(force=True)
        prog = st.progress(0, text="Starting synthetic audit run...")

        def _cb(cur, tot, msg):
            prog.progress(min(1.0, cur / max(1, tot)), text=msg)

        res = run_audit_session(
            input_paths=[FILES_DIR],
            input_set_label="synthetic_demo_34_files",
            db=db,
            config=cfg,
            reset_db=True,
            progress_cb=_cb,
        )
        prog.progress(1.0, text="Audit complete!")
        st.success(
            f"Completed audit `{res['audit_run'].audit_id}`: **{res['audit_run'].totals['files_ingested']} files** across "
            f"**{res['audit_run'].totals['batches']} batches** in **{res['audit_run'].elapsed_seconds}s**."
        )
        st.rerun()

    if run_uploaded and uploaded:
        with tempfile.TemporaryDirectory() as tmpdir:
            saved_paths: List[Path] = []
            orig_names: Dict[str, str] = {}
            for uf in uploaded:
                dest = Path(tmpdir) / uf.name
                dest.write_bytes(uf.getvalue())
                saved_paths.append(dest)
                orig_names[str(dest)] = uf.name

            prog = st.progress(0, text="Preparing uploaded files...")

            def _cb(cur, tot, msg):
                prog.progress(min(1.0, cur / max(1, tot)), text=msg)

            res = run_audit_session(
                input_paths=saved_paths,
                input_set_label=f"upload_{len(saved_paths)}_files",
                db=db,
                config=cfg,
                reset_db=reset_existing,
                progress_cb=_cb,
                original_names=orig_names,
            )
            prog.progress(1.0, text="Audit complete!")
            st.success(
                f"Audit `{res['audit_run'].audit_id}` finished in **{res['audit_run'].elapsed_seconds}s** "
                f"({res['audit_run'].totals['files_ingested']} files, {res['audit_run'].totals['batches']} batches)."
            )
            st.rerun()

    # Show current document inventory & latest run summary
    latest = db.get_latest_audit_run()
    docs = db.get_documents()
    if latest and docs:
        st.markdown("---")
        st.subheader(f"Latest Audit Run Summary — `{latest['audit_id']}`")
        t = latest["totals"]
        c1, c2, c3, c4, c5, c6 = st.columns(6)
        with c1: kpi_card("Files Ingested", t.get("files_ingested", 0))
        with c2: kpi_card("Processed", t.get("processed", 0), "#1B7F4B")
        with c3: kpi_card("Partially Parsed", t.get("partially_processed", 0), "#D97706")
        with c4: kpi_card("Unparsed", t.get("unparsed", 0), "#C0392B")
        with c5: kpi_card("Unlinked", t.get("unlinked", 0), "#6D28D9")
        with c6: kpi_card("Runtime (sec)", latest.get("elapsed_seconds", 0), "#2A6F97")

        st.subheader("Document Inventory (Every File Accounted For)")
        df_docs = pd.DataFrame(
            [
                {
                    "Filename": d["original_filename"],
                    "Type": DOCUMENT_TYPE_LABELS.get(d["document_type"], d["document_type"]),
                    "Batch": d["batch_id"] or "UNLINKED",
                    "Supplier": d["supplier_id"] or "—",
                    "Extraction Status": d["extraction_status"],
                    "Linkage": d["linkage_status"],
                    "Method": d["extraction_method"],
                    "Conf": round(float(d["avg_confidence"] or 0), 2),
                    "SHA-256 (12)": str(d["file_hash"])[:12],
                    "Notes": d["notes"],
                }
                for d in docs
            ]
        )
        st.dataframe(df_docs, use_container_width=True, height=340)

        with st.expander("View All Extracted Records (Raw vs Normalized)"):
            recs = db.get_extracted_records()
            if recs:
                df_recs = pd.DataFrame(
                    [
                        {
                            "Filename": r.get("original_filename", ""),
                            "Batch": r.get("batch_id") or "UNLINKED",
                            "Parameter": r["parameter"],
                            "Raw Value": r["raw_value"],
                            "Normalized": r["normalized_value"],
                            "Unit": r["unit"],
                            "Conf": r["confidence"],
                            "Parse Status": r["parse_status"],
                            "Source Location": r["source_location"],
                        }
                        for r in recs
                    ]
                )
                st.dataframe(df_recs, use_container_width=True, height=320)
    else:
        st.info("No audit runs yet. Upload files above or click **Load & Audit Synthetic Demo Dataset**.")


# =====================================================================
# PAGE 2: BATCH OVERVIEW
# =====================================================================
elif selected_page == "Batch Overview":
    st.header("Batch Overview")
    batches = db.get_batches()
    if not batches:
        st.info("No audited batches found. Run an audit in **Upload & Audit** first.")
        st.stop()

    all_findings = db.get_findings()
    findings_by_batch: Dict[str, List[Dict[str, Any]]] = {}
    for f in all_findings:
        if f.get("batch_id"):
            findings_by_batch.setdefault(f["batch_id"], []).append(f)

    p_cnt = sum(1 for b in batches if b["audit_status"] == "PASS")
    f_cnt = sum(1 for b in batches if b["audit_status"] == "FAIL")
    i_cnt = sum(1 for b in batches if b["audit_status"] == "INCOMPLETE")
    unlinked_docs = sum(1 for d in db.get_documents() if not d.get("batch_id"))

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1: kpi_card("Total Batches", len(batches))
    with c2: kpi_card("PASS", p_cnt, "#1B7F4B")
    with c3: kpi_card("FAIL", f_cnt, "#C0392B")
    with c4: kpi_card("INCOMPLETE", i_cnt, "#D97706")
    with c5: kpi_card("Unlinked Docs", unlinked_docs, "#6D28D9")

    st.markdown("---")
    fc1, fc2, fc3, fc4 = st.columns(4)
    with fc1:
        search_q = st.text_input("Search Batch ID / Product", "")
    with fc2:
        status_filter = st.multiselect("Status", ["PASS", "FAIL", "INCOMPLETE", "REVIEW"], default=[])
    with fc3:
        sup_opts = sorted({b["supplier_id"] for b in batches if b.get("supplier_id")})
        sup_filter = st.multiselect("Supplier", sup_opts, default=[])
    with fc4:
        prod_opts = sorted({b["product"] for b in batches if b.get("product")})
        prod_filter = st.multiselect("Product", prod_opts, default=[])

    rows = []
    for b in batches:
        if search_q and search_q.lower() not in f"{b['batch_id']} {b['product']} {b.get('supplier_name','')}".lower():
            continue
        if status_filter and b["audit_status"] not in status_filter:
            continue
        if sup_filter and b.get("supplier_id") not in sup_filter:
            continue
        if prod_filter and b.get("product") not in prod_filter:
            continue
        bf = findings_by_batch.get(b["batch_id"], [])
        rows.append(
            {
                "Batch ID": b["batch_id"],
                "Product": b["product"],
                "Supplier": f"{b.get('supplier_id') or 'Unknown'} — {b.get('supplier_name') or ''}",
                "Received Date": b["received_at"],
                "Status": b["audit_status"],
                "Score": float(b["score"]),
                "PASS": sum(1 for x in bf if x["status"] == "PASS"),
                "FAIL": sum(1 for x in bf if x["status"] == "FAIL"),
                "MISSING": sum(1 for x in bf if x["status"] == "MISSING"),
                "REVIEW": sum(1 for x in bf if x["status"] == "REVIEW"),
            }
        )

    df_b = pd.DataFrame(rows)
    if df_b.empty:
        st.warning("No batches match the selected filters.")
    else:
        st.dataframe(
            df_b,
            use_container_width=True,
            column_config={
                "Score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100, format="%.1f"),
            },
            hide_index=True,
        )

        # Quick distribution chart + jump to detail
        ch1, ch2 = st.columns([1.2, 1])
        with ch1:
            fig = px.bar(
                df_b,
                x="Batch ID",
                y="Score",
                color="Status",
                color_discrete_map={"PASS": "#1B7F4B", "FAIL": "#C0392B", "INCOMPLETE": "#D97706", "REVIEW": "#6D28D9"},
                title="Batch Audit Scores by Status",
            )
            fig.update_layout(yaxis_range=[0, 105], height=300)
            st.plotly_chart(fig, use_container_width=True)
        with ch2:
            st.markdown("##### Open Batch Detail")
            jump_bid = st.selectbox("Select Batch", df_b["Batch ID"].tolist())
            if st.button("Inspect Evidence & Report →", type="primary"):
                st.session_state["selected_batch_id"] = jump_bid
                st.session_state["nav_page"] = "Batch Detail"
                st.rerun()


# =====================================================================
# PAGE 3: BATCH DETAIL & EVIDENCE
# =====================================================================
elif selected_page == "Batch Detail":
    st.header("Batch Detail & Evidence Traceability")
    batches = db.get_batches()
    if not batches:
        st.info("No batches available. Run an audit first.")
        st.stop()

    bid_list = [b["batch_id"] for b in batches]
    pre_sel = st.session_state.get("selected_batch_id", bid_list[0])
    idx_sel = bid_list.index(pre_sel) if pre_sel in bid_list else 0
    selected_bid = st.selectbox("Select Batch", bid_list, index=idx_sel)
    st.session_state["selected_batch_id"] = selected_bid

    batch = db.get_batch(selected_bid)
    b_docs = db.get_documents(batch_id=selected_bid)
    b_findings = db.get_findings(batch_id=selected_bid)
    b_recs = db.get_extracted_records(batch_id=selected_bid)

    st.markdown(
        f"### {batch['batch_id']} &nbsp; {badge_html(batch['audit_status'])}",
        unsafe_allow_html=True,
    )
    st.caption(
        f"Product: **{batch['product']}**  |  Supplier: **{batch.get('supplier_id')} — {batch.get('supplier_name')}**  |  "
        f"Received: **{batch.get('received_at')}**  |  Score: **{batch.get('score'):.1f}/100**"
    )

    tab_f, tab_ev, tab_chk, tab_rec, tab_exp = st.tabs(
        ["Findings", "Source Evidence Preview", "Document Checklist", "Extracted Records", "Export Report"]
    )

    with tab_f:
        df_f = pd.DataFrame(
            [
                {
                    "Rule": f["rule_id"],
                    "Rule Name": f["rule_name"],
                    "Status": f["status"],
                    "Severity": f["severity"],
                    "Expected": f["expected"],
                    "Found": f["found"],
                    "Unit": f["unit"],
                    "Source File": f["source_filename"] or "—",
                    "Location": f["source_location"] or "—",
                    "Conf": round(float(f["confidence"]), 2) if f.get("confidence") is not None else None,
                    "Review": f["review_status"],
                    "Message": f["message"],
                }
                for f in b_findings
            ]
        )
        st.dataframe(df_f, use_container_width=True, height=380, hide_index=True)

    with tab_ev:
        st.write("Select any finding or document to preview its **original source page/image/Excel cell**.")
        ev_options = [
            f"[{f['status']}] {f['rule_id']} — {f['rule_name']} ({f.get('source_filename') or 'no file'})"
            for f in b_findings
            if f.get("document_id")
        ]
        doc_map = {d["document_id"]: d for d in b_docs}
        if ev_options:
            sel_ev_idx = st.selectbox(
                "Trace Finding to Source",
                range(len(ev_options)),
                format_func=lambda i: ev_options[i],
            )
            linked_findings = [f for f in b_findings if f.get("document_id")]
            f_chosen = linked_findings[sel_ev_idx]
            st.markdown(
                f"**{f_chosen['rule_id']} ({f_chosen['rule_name']})** &nbsp; {badge_html(f_chosen['status'])} "
                f"&nbsp; Expected: `{f_chosen['expected']}` | Found: `{f_chosen['found']}`",
                unsafe_allow_html=True,
            )
            st.info(f_chosen["message"])
            _preview_source_document(
                doc_map.get(f_chosen["document_id"]),
                highlight_location=f_chosen.get("source_location") or "",
            )
        elif b_docs:
            d_sel = st.selectbox("Select Document", b_docs, format_func=lambda d: d["original_filename"])
            _preview_source_document(d_sel)
        else:
            st.info("No linked documents to preview for this batch.")

    with tab_chk:
        present_types = {d["document_type"] for d in b_docs}
        chk_rows = []
        for req in cfg.required_documents:
            matched = [d["original_filename"] for d in b_docs if d["document_type"] == req.document_type]
            chk_rows.append(
                {
                    "Rule ID": req.rule_id,
                    "Document Type": DOCUMENT_TYPE_LABELS.get(req.document_type, req.document_type),
                    "Required": "Yes" if req.required else "No",
                    "Status": "PRESENT" if req.document_type in present_types else "MISSING",
                    "File(s)": ", ".join(matched) if matched else "—",
                }
            )
        st.dataframe(pd.DataFrame(chk_rows), use_container_width=True, hide_index=True)

    with tab_rec:
        if b_recs:
            df_r = pd.DataFrame(
                [
                    {
                        "Document": r.get("original_filename", ""),
                        "Doc Type": r.get("document_type", ""),
                        "Field Label": r["field_name"],
                        "Canonical Parameter": r["parameter"],
                        "Raw Value": r["raw_value"],
                        "Normalized Value": r["normalized_value"],
                        "Unit": r["unit"],
                        "Conf": r["confidence"],
                        "Parse Status": r["parse_status"],
                        "Source Location": r["source_location"],
                    }
                    for r in b_recs
                ]
            )
            st.dataframe(df_r, use_container_width=True, height=380, hide_index=True)
        else:
            st.info("No extracted records found.")

    with tab_exp:
        pdf_bytes = generate_batch_pdf(batch, b_findings, b_docs, config=cfg)
        csv_bytes = generate_batch_csv(batch, b_findings, b_docs)
        ec1, ec2 = st.columns(2)
        with ec1:
            st.download_button(
                "📄 Download Batch Audit PDF",
                data=pdf_bytes,
                file_name=f"batch_report_{selected_bid}.pdf",
                mime="application/pdf",
                use_container_width=True,
                type="primary",
            )
        with ec2:
            st.download_button(
                "📊 Download Batch Findings CSV",
                data=csv_bytes,
                file_name=f"batch_report_{selected_bid}.csv",
                mime="text/csv",
                use_container_width=True,
            )


# =====================================================================
# PAGE 4: EXCEPTION QUEUE
# =====================================================================
elif selected_page == "Exception Queue":
    st.header("Exception & Human-Review Queue")
    st.write(
        "All **FAIL**, **MISSING**, and **REVIEW** items (including low-confidence OCR, unparsed attachments, "
        "supplier conflicts, and unlinked files) sorted by severity."
    )
    exc = db.get_findings(statuses=["FAIL", "MISSING", "REVIEW"])
    if not exc:
        st.success("No exceptions found — all audited checks passed!")
        st.stop()

    ec1, ec2, ec3 = st.columns(3)
    with ec1:
        st_fil = st.multiselect("Finding Status", ["FAIL", "MISSING", "REVIEW"], default=["FAIL", "MISSING", "REVIEW"])
    with ec2:
        sev_fil = st.multiselect("Severity", ["critical", "major", "minor"], default=[])
    with ec3:
        rev_fil = st.multiselect("Review Status", ["open", "confirmed", "resolved", "waived"], default=[])

    filtered = [
        f
        for f in exc
        if (not st_fil or f["status"] in st_fil)
        and (not sev_fil or f["severity"] in sev_fil)
        and (not rev_fil or f["review_status"] in rev_fil)
    ]

    c1, c2, c3, c4 = st.columns(4)
    with c1: kpi_card("Total Shown", len(filtered))
    with c2: kpi_card("FAIL", sum(1 for x in filtered if x["status"] == "FAIL"), "#C0392B")
    with c3: kpi_card("MISSING", sum(1 for x in filtered if x["status"] == "MISSING"), "#D97706")
    with c4: kpi_card("REVIEW", sum(1 for x in filtered if x["status"] == "REVIEW"), "#6D28D9")

    df_exc = pd.DataFrame(
        [
            {
                "Finding ID": f["finding_id"],
                "Batch": f["batch_id"] or "UNLINKED / MULTI",
                "Supplier": f["supplier_id"] or "—",
                "Rule": f["rule_id"],
                "Status": f["status"],
                "Severity": f["severity"],
                "Category": f["category"],
                "Expected": f["expected"],
                "Found": f["found"],
                "Source": f"{f.get('source_filename') or '—'} | {f.get('source_location') or '—'}",
                "Conf": round(float(f["confidence"]), 2) if f.get("confidence") is not None else None,
                "Review": f["review_status"],
                "Review Notes": f["review_notes"],
            }
            for f in filtered
        ]
    )
    st.dataframe(df_exc, use_container_width=True, height=340, hide_index=True)

    # Human review triage form (Quality Manager only)
    if role == "Quality Manager" and filtered:
        st.markdown("---")
        st.subheader("Triage / Record Human-Review Note")
        sel_fid = st.selectbox(
            "Select Exception to Review",
            [f["finding_id"] for f in filtered],
            format_func=lambda fid: next(
                f"{x['finding_id']} | [{x['status']}] {x['rule_id']} ({x.get('batch_id') or 'UNLINKED'})"
                for x in filtered
                if x["finding_id"] == fid
            ),
        )
        cur_f = next(x for x in filtered if x["finding_id"] == sel_fid)
        st.markdown(f"**Message:** {cur_f['message']}")

        rc1, rc2 = st.columns([1, 2])
        with rc1:
            new_rev = st.selectbox(
                "Review Decision",
                ["open", "confirmed", "resolved", "waived"],
                index=["open", "confirmed", "resolved", "waived"].index(cur_f["review_status"])
                if cur_f["review_status"] in ["open", "confirmed", "resolved", "waived"]
                else 0,
            )
        with rc2:
            new_note = st.text_input("Reviewer Note", value=cur_f.get("review_notes") or "")
        if st.button("💾 Save Review Decision", type="primary"):
            db.update_finding_review(sel_fid, new_rev, new_note)
            st.success(f"Updated `{sel_fid}` → `{new_rev}`.")
            st.rerun()

        if cur_f.get("document_id"):
            with st.expander("Preview Source Document for This Exception"):
                doc_obj = db.get_document(cur_f["document_id"])
                _preview_source_document(doc_obj, cur_f.get("source_location") or "")


# =====================================================================
# PAGE 5: SUPPLIER SCORECARDS
# =====================================================================
elif selected_page == "Supplier Scorecards":
    st.header("Supplier Scorecards & Repeat Failures")
    sc_cfg = cfg.scoring_config.get("supplier_score_formula", {})
    with st.expander("📐 Transparent Configurable Scoring Formula (View Details)", expanded=False):
        st.code(sc_cfg.get("formula_text", ""), language="text")
        st.caption(sc_cfg.get("note", ""))

    metrics = db.get_supplier_metrics()
    batches_all = db.get_batches()
    if not metrics:
        st.info("No supplier metrics yet. Run an audit session first.")
        st.stop()

    fc1, fc2 = st.columns(2)
    with fc1:
        sup_sel = st.multiselect("Filter Suppliers", [m["supplier_id"] for m in metrics], default=[])
    with fc2:
        cat_all = sorted({f["category"] for f in db.get_findings() if f.get("category")})
        cat_sel = st.multiselect("Filter Finding Category (for drill-down)", cat_all, default=[])

    shown = [m for m in metrics if not sup_sel or m["supplier_id"] in sup_sel]

    df_sm = pd.DataFrame(
        [
            {
                "Supplier ID": m["supplier_id"],
                "Supplier Name": m["supplier_name"],
                "Batches Audited": m["batches_audited"],
                "Pass Rate %": m["pass_rate"],
                "Score": m["score"],
                "Fail Checks": m["fail_count"],
                "Missing Checks": m["missing_count"],
                "Review Checks": m["review_count"],
                "Repeat Failure Categories": len(m["repeat_failure_categories"]),
                "Last Audited": m["last_audited_at"],
            }
            for m in shown
        ]
    )
    st.dataframe(
        df_sm,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100, format="%.1f"),
            "Pass Rate %": st.column_config.ProgressColumn("Pass Rate %", min_value=0, max_value=100, format="%.1f%%"),
        },
    )

    ch1, ch2 = st.columns(2)
    with ch1:
        fig_sc = px.bar(
            df_sm,
            x="Supplier ID",
            y="Score",
            color="Supplier ID",
            title="Supplier Quality Score (0–100)",
            text="Score",
        )
        fig_sc.update_layout(yaxis_range=[0, 110], showlegend=False, height=320)
        st.plotly_chart(fig_sc, use_container_width=True)
    with ch2:
        fig_bd = go.Figure()
        fig_bd.add_bar(name="Fail Checks", x=df_sm["Supplier ID"], y=df_sm["Fail Checks"], marker_color="#C0392B")
        fig_bd.add_bar(name="Missing Checks", x=df_sm["Supplier ID"], y=df_sm["Missing Checks"], marker_color="#D97706")
        fig_bd.add_bar(name="Review Checks", x=df_sm["Supplier ID"], y=df_sm["Review Checks"], marker_color="#6D28D9")
        fig_bd.update_layout(barmode="stack", title="Non-Pass Checks by Supplier", height=320)
        st.plotly_chart(fig_bd, use_container_width=True)

    # Repeat failure details & batch drill-down
    st.subheader("Repeat Failure Highlights")
    rep_rows = []
    for m in shown:
        for r in m["repeat_failure_categories"]:
            if cat_sel and r["category"] not in cat_sel:
                continue
            rep_rows.append(
                {
                    "Supplier": f"{m['supplier_id']} — {m['supplier_name']}",
                    "Failure Category": r["category"],
                    "Batches Affected": r["batch_count"],
                    "Batch IDs & Dates": ", ".join(f"{a['batch_id']} ({a['date']})" for a in r["affected_batches"]),
                }
            )
    if rep_rows:
        st.error(f"Detected **{len(rep_rows)}** repeat-failure category pattern(s)!")
        st.dataframe(pd.DataFrame(rep_rows), use_container_width=True, hide_index=True)
    else:
        st.success("No repeat-failure categories detected for the selected suppliers/categories.")

    st.markdown("---")
    st.subheader("Supplier Drill-Down & Export")
    drill_sid = st.selectbox("Select Supplier to Drill Down", [m["supplier_id"] for m in shown])
    drill_metric = next(m for m in shown if m["supplier_id"] == drill_sid)
    sup_batches = [b for b in batches_all if b.get("supplier_id") == drill_sid]
    sup_findings = db.get_findings(supplier_id=drill_sid)
    if cat_sel:
        sup_findings = [f for f in sup_findings if f["category"] in cat_sel]

    dc1, dc2 = st.columns(2)
    with dc1:
        st.download_button(
            f"📄 Download {drill_sid} Scorecard PDF",
            data=generate_supplier_pdf(drill_metric, sup_batches, sup_findings, config=cfg),
            file_name=f"supplier_scorecard_{drill_sid}.pdf",
            mime="application/pdf",
            use_container_width=True,
            type="primary",
        )
    with dc2:
        st.download_button(
            f"📊 Download {drill_sid} Findings CSV",
            data=generate_supplier_csv(drill_metric, sup_batches, sup_findings),
            file_name=f"supplier_scorecard_{drill_sid}.csv",
            mime="text/csv",
            use_container_width=True,
        )

    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Batch ID": b["batch_id"],
                    "Product": b["product"],
                    "Received": b["received_at"],
                    "Status": b["audit_status"],
                    "Score": b["score"],
                }
                for b in sup_batches
            ]
        ),
        use_container_width=True,
        hide_index=True,
    )


# =====================================================================
# PAGE 6: AUDIT REPORTS
# =====================================================================
elif selected_page == "Audit Reports":
    st.header("Audit-Ready Reports Center")
    batches = db.get_batches()
    metrics = db.get_supplier_metrics()
    runs = db.get_audit_runs()

    rc1, rc2 = st.columns(2)
    with rc1:
        st.subheader("Per-Batch Reports")
        if batches:
            bid = st.selectbox("Choose Batch", [b["batch_id"] for b in batches], key="rep_bid")
            b_obj = db.get_batch(bid)
            b_docs = db.get_documents(batch_id=bid)
            b_f = db.get_findings(batch_id=bid)
            st.download_button(
                "📄 Generate & Download Batch PDF",
                data=generate_batch_pdf(b_obj, b_f, b_docs, config=cfg),
                file_name=f"batch_report_{bid}.pdf",
                mime="application/pdf",
                use_container_width=True,
                type="primary",
            )
            st.download_button(
                "📊 Generate & Download Batch CSV",
                data=generate_batch_csv(b_obj, b_f, b_docs),
                file_name=f"batch_report_{bid}.csv",
                mime="text/csv",
                use_container_width=True,
            )
        else:
            st.info("No batches available yet.")

    with rc2:
        st.subheader("Per-Supplier Summary Reports")
        if metrics:
            sid = st.selectbox("Choose Supplier", [m["supplier_id"] for m in metrics], key="rep_sid")
            m_obj = next(m for m in metrics if m["supplier_id"] == sid)
            s_batches = [b for b in batches if b.get("supplier_id") == sid]
            s_f = db.get_findings(supplier_id=sid)
            st.download_button(
                "📄 Generate & Download Supplier PDF",
                data=generate_supplier_pdf(m_obj, s_batches, s_f, config=cfg),
                file_name=f"supplier_scorecard_{sid}.pdf",
                mime="application/pdf",
                use_container_width=True,
                type="primary",
            )
            st.download_button(
                "📊 Generate & Download Supplier CSV",
                data=generate_supplier_csv(m_obj, s_batches, s_f),
                file_name=f"supplier_scorecard_{sid}.csv",
                mime="text/csv",
                use_container_width=True,
            )
        else:
            st.info("No supplier metrics available yet.")

    st.markdown("---")
    st.subheader("Audit Run History")
    if runs:
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Audit ID": r["audit_id"],
                        "Input Set": r["input_set"],
                        "Started (UTC)": r["started_at"][:19],
                        "Rules Version": r["rules_version"],
                        "Status": r["overall_status"],
                        "Files": r["totals"].get("files_ingested", 0),
                        "Batches": r["totals"].get("batches", 0),
                        "Runtime (s)": r["elapsed_seconds"],
                    }
                    for r in runs
                ]
            ),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No audit runs recorded yet.")


# =====================================================================
# PAGE 7: RULES & DATA STATUS
# =====================================================================
elif selected_page == "Rules & Data Status":
    st.header("Rules & Data Status")
    m1, m2, m3, m4 = st.columns(4)
    with m1: kpi_card("Rules Version", cfg.rules_version)
    with m2: kpi_card("Verification", "VERIFIED" if cfg.is_verified else "SYNTHETIC DEMO", "#1B7F4B" if cfg.is_verified else "#D97706")
    with m3: kpi_card("Quality Rules", len(cfg.quality_rules))
    with m4: kpi_card("Required Doc Policies", len(cfg.required_documents))

    st.info(
        f"**Rule Source:** {cfg.rules_metadata.get('rule_source', '')}\n\n"
        f"**Effective Date:** {cfg.rules_metadata.get('effective_date', '')}  |  "
        f"**Config Files:** `config/quality_rules.yaml`, `config/document_requirements.yaml`, `config/scoring_config.yaml`  |  "
        "No thresholds are hard-coded in Python."
    )

    tab_r1, tab_r2, tab_r3 = st.tabs(["Quality Limit Rules", "Required Document Policies", "Scoring & Confidence Policy"])
    with tab_r1:
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Rule ID": r.rule_id,
                        "Rule Name": r.rule_name,
                        "Doc Type": r.document_type,
                        "Parameter": r.parameter,
                        "Operator": r.operator,
                        "Expected": r.expected_display(),
                        "Severity": r.severity.value,
                        "Products": ", ".join(r.product_applicability),
                        "Verified": "✅ Yes" if r.is_verified else "⚠️ Synthetic Demo",
                        "Version": r.rule_version,
                    }
                    for r in cfg.quality_rules
                ]
            ),
            use_container_width=True,
            hide_index=True,
            height=420,
        )
    with tab_r2:
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Rule ID": r.rule_id,
                        "Doc Type": r.document_type,
                        "Rule Name": r.rule_name,
                        "Required": "Yes" if r.required else "No",
                        "Severity": r.severity.value,
                        "Products": ", ".join(r.product_applicability),
                        "Description": r.description,
                    }
                    for r in cfg.required_documents
                ]
            ),
            use_container_width=True,
            hide_index=True,
        )
    with tab_r3:
        st.json(cfg.scoring_config)


# =====================================================================
# PAGE 8: EVALUATION & METRICS
# =====================================================================
elif selected_page == "Evaluation & Metrics":
    st.header("Evaluation & Benchmark Metrics")
    st.write(
        "Evaluates BatchGuard against the **manually verified synthetic ground-truth answer key** "
        "(`data/synthetic/ground_truth.json`), reporting extraction accuracy, defect/missing-doc recall, "
        "precision/false-alarm rate, batch status confusion matrix, and manual vs automated preparation time."
    )

    if st.button("🧪 Run Ground-Truth Evaluation", type="primary"):
        with st.spinner("Running full audit pipeline on synthetic evaluation dataset..."):
            ev = run_evaluation(config=cfg)
            st.session_state["eval_result"] = ev

    ev = st.session_state.get("eval_result")
    if not ev:
        st.info("Click **Run Ground-Truth Evaluation** to measure accuracy, recall, precision, and audit-time speedup.")
        st.stop()

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1: kpi_card("Extraction Accuracy", f"{ev['extraction_accuracy_pct']}%", "#1B7F4B")
    with c2: kpi_card("Defect Recall", f"{ev['detection_recall_pct']}%", "#1B7F4B")
    with c3: kpi_card("Precision", f"{ev['precision_pct']}%", "#2A6F97")
    with c4: kpi_card("Batch Status Acc.", f"{ev['batch_status_accuracy_pct']}%", "#1B7F4B")
    with c5: kpi_card("Speedup vs Manual", f"{ev['speedup_factor']}×", "#6D28D9")

    st.caption(
        f"Fields matched: {ev['fields_matched']}/{ev['fields_total']}  |  "
        f"Planted defects detected: {ev['planted_detected']}/{ev['planted_total']}  |  "
        f"False-alarm rate: {ev['false_alarm_rate_pct']}%  |  "
        f"Batches exact: {ev['batches_correct']}/{ev['batches_total']}"
    )

    ch1, ch2 = st.columns(2)
    with ch1:
        labels = ["PASS", "FAIL", "INCOMPLETE"]
        cm_z = [[ev["confusion_matrix"][exp][act] for act in labels] for exp in labels]
        fig_cm = px.imshow(
            cm_z,
            x=labels,
            y=labels,
            text_auto=True,
            color_continuous_scale="Blues",
            labels={"x": "Actual Batch Status", "y": "Expected Batch Status"},
            title="Batch-Level Status Confusion Matrix",
        )
        fig_cm.update_layout(height=340)
        st.plotly_chart(fig_cm, use_container_width=True)

    with ch2:
        time_df = pd.DataFrame(
            [
                {"Workflow": "Manual Baseline (est.)", "Minutes": round(ev["manual_seconds_estimate"] / 60.0, 2)},
                {"Workflow": "BatchGuard Automated", "Minutes": round(ev["automated_seconds"] / 60.0, 3)},
            ]
        )
        fig_t = px.bar(
            time_df,
            x="Workflow",
            y="Minutes",
            color="Workflow",
            text="Minutes",
            color_discrete_map={"Manual Baseline (est.)": "#94A3B8", "BatchGuard Automated": "#1B7F4B"},
            title=f"Audit-Report Prep Time ({ev['files_evaluated']} Mixed Files)",
        )
        fig_t.update_layout(showlegend=False, height=340)
        st.plotly_chart(fig_t, use_container_width=True)
        st.caption(ev.get("manual_baseline_note", ""))

    with st.expander("Detailed Field Extraction Comparison"):
        st.dataframe(pd.DataFrame(ev["field_details"]), use_container_width=True, hide_index=True)
    with st.expander("Planted Defects & Missing-Doc Detection"):
        st.dataframe(pd.DataFrame(ev["defect_details"]), use_container_width=True, hide_index=True)
    with st.expander("Batch Status Comparison"):
        st.dataframe(pd.DataFrame(ev["batch_details"]), use_container_width=True, hide_index=True)

