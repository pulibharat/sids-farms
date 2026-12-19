"""FastAPI web backend for LactaOps — serves REST API + modern offline SPA website."""

from __future__ import annotations

import csv
import io
import json
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from src.config_loader import (
    CONFIG_DIR,
    RUNTIME_CONFIG_DIR,
    ensure_data_dirs,
    load_config,
    save_document_requirements,
    save_quality_rules,
    save_scoring_config,
)
from src.db import Database
from src.investigator import answer_chat_query, build_supplier_decisions, investigate_batch
from src.models import DOCUMENT_TYPE_LABELS, QualityRule, RequiredDocRule, Severity

WEB_DIR = Path(__file__).resolve().parent / "web"

app = FastAPI(title="LactaOps Audit Platform", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

try:
    ensure_data_dirs()
except OSError:
    pass
if WEB_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")


def _ctx():
    return load_config(), Database()


class ReviewUpdateRequest(BaseModel):
    review_status: str
    review_notes: str = ""


class QualityRulePayload(BaseModel):
    rule_id: str
    rule_name: str
    category: str = "Custom"
    document_type: str
    parameter: str
    operator: str
    limit_value: Optional[Any] = None
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    allowed_values: List[str] = []
    unit: str = ""
    required: bool = True
    severity: str = "major"
    product_applicability: List[str] = ["*"]
    supplier_applicability: List[str] = ["*"]
    effective_date: str = "2026-01-01"
    rule_source: str = "Manual Web Edit"
    rule_version: Optional[str] = None
    is_verified: bool = False
    description: str = ""


class RequiredDocPayload(BaseModel):
    rule_id: str
    document_type: str
    rule_name: str
    category: str = "Missing Evidence"
    severity: str = "critical"
    required: bool = True
    product_applicability: List[str] = ["*"]
    supplier_applicability: List[str] = ["*"]
    description: str = ""


class RulesMetadataPayload(BaseModel):
    rule_set_name: Optional[str] = None
    rules_version: str
    effective_date: str
    is_verified: bool = False
    rule_source: str
    disclaimer: Optional[str] = None


# ---------------- Frontend Entry ----------------
@app.get("/", response_class=HTMLResponse)
def serve_index() -> HTMLResponse:
    index_path = WEB_DIR / "index.html"
    if not index_path.exists():
        return HTMLResponse("<h1>BatchGuard frontend not found.</h1>", status_code=500)
    return HTMLResponse(index_path.read_text(encoding="utf-8"))


@app.get("/api/health")
def health() -> Dict[str, Any]:
    cfg, db = _ctx()
    return {
        "status": "ok",
        "rules_version": cfg.rules_version,
        "batches": len(db.get_batches()),
    }


# ---------------- Overview & Metadata ----------------
@app.get("/api/overview")
def get_overview() -> Dict[str, Any]:
    cfg, db = _ctx()
    batches = db.get_batches()
    all_findings = db.get_findings()
    docs = db.get_documents()
    metrics = db.get_supplier_metrics()
    latest = db.get_latest_audit_run()

    findings_by_batch: Dict[str, List[Dict[str, Any]]] = {}
    for f in all_findings:
        if f.get("batch_id"):
            findings_by_batch.setdefault(f["batch_id"], []).append(f)

    enriched_batches = []
    for b in batches:
        bf = findings_by_batch.get(b["batch_id"], [])
        enriched_batches.append(
            {
                **b,
                "pass_count": sum(1 for x in bf if x["status"] == "PASS"),
                "fail_count": sum(1 for x in bf if x["status"] == "FAIL"),
                "missing_count": sum(1 for x in bf if x["status"] == "MISSING"),
                "review_count": sum(1 for x in bf if x["status"] == "REVIEW"),
            }
        )

    return {
        "rules_version": cfg.rules_version,
        "is_verified": cfg.is_verified,
        "rule_source": cfg.rules_metadata.get("rule_source", ""),
        "disclaimer": cfg.rules_metadata.get("disclaimer", ""),
        "latest_run": latest,
        "kpis": {
            "total_batches": len(batches),
            "batches_pass": sum(1 for b in batches if b["audit_status"] == "PASS"),
            "batches_fail": sum(1 for b in batches if b["audit_status"] == "FAIL"),
            "batches_incomplete": sum(1 for b in batches if b["audit_status"] == "INCOMPLETE"),
            "total_docs": len(docs),
            "unlinked_docs": sum(1 for d in docs if not d.get("batch_id")),
            "unparsed_docs": sum(1 for d in docs if d.get("extraction_status") == "unparsed"),
            "open_exceptions": sum(
                1 for f in all_findings if f["status"] in ("FAIL", "MISSING", "REVIEW") and f["review_status"] == "open"
            ),
            "total_exceptions": sum(1 for f in all_findings if f["status"] in ("FAIL", "MISSING", "REVIEW")),
            "repeat_failure_count": sum(len(m["repeat_failure_categories"]) for m in metrics),
        },
        "batches": enriched_batches,
        "supplier_metrics": metrics,
        "document_type_labels": DOCUMENT_TYPE_LABELS,
    }


ROLE_PERMISSIONS: Dict[str, Dict[str, Any]] = {
    "quality": {
        "label": "QA Manager (Full Authority)",
        "can_upload": True,
        "can_edit_rules": True,
        "can_triage": True,
        "can_reaudit": True,
        "can_run_eval": True,
    },
    "procurement": {
        "label": "Procurement (View & Reports)",
        "can_upload": False,
        "can_edit_rules": False,
        "can_triage": False,
        "can_reaudit": False,
        "can_run_eval": False,
    },
    "auditor": {
        "label": "Auditor (Read-Only)",
        "can_upload": False,
        "can_edit_rules": False,
        "can_triage": False,
        "can_reaudit": False,
        "can_run_eval": False,
    },
}


def _extract_token(request: Request) -> str:
    auth = (request.headers.get("Authorization") or "").strip()
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return (request.headers.get("X-Auth-Token") or "").strip()


def _get_auth_user(request: Request) -> Optional[Dict[str, Any]]:
    tok = _extract_token(request)
    if not tok:
        return None
    _, db = _ctx()
    return db.get_session_user(tok)


def _require_permission(request: Request, perm_key: str, action_desc: str) -> Dict[str, Any]:
    user = _get_auth_user(request)
    if not user:
        raise HTTPException(
            status_code=401,
            detail=f"Sign in required to {action_desc}. Please log in with an authorized account.",
        )
    role = user["role"] if user["role"] in ROLE_PERMISSIONS else "auditor"
    if not ROLE_PERMISSIONS[role].get(perm_key, False):
        role_label = ROLE_PERMISSIONS[role]["label"]
        raise HTTPException(
            status_code=403,
            detail=f"Restricted: {user['username']} ({role_label}) cannot {action_desc}.",
        )
    return user


def _log_action(
    user: Dict[str, Any],
    action: str,
    target_type: str = "",
    target_id: str = "",
    details: Optional[Dict[str, Any]] = None,
) -> None:
    try:
        _, db = _ctx()
        db.append_activity(user["username"], user["role"], action, target_type, target_id, details)
    except Exception:
        pass


class LoginPayload(BaseModel):
    username: str
    password: str


class CreateUserPayload(BaseModel):
    username: str
    display_name: str
    role: str
    password: str


@app.post("/api/auth/login")
def auth_login(payload: LoginPayload) -> Dict[str, Any]:
    _, db = _ctx()
    user = db.verify_user(payload.username, payload.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid username or password.")
    token = db.create_session(user["username"])
    db.append_activity(user["username"], user["role"], "login", "session", user["username"], {"display_name": user["display_name"]})
    role_meta = ROLE_PERMISSIONS.get(user["role"], ROLE_PERMISSIONS["auditor"])
    return {"token": token, "user": user, "permissions": role_meta}


@app.post("/api/auth/logout")
def auth_logout(request: Request) -> Dict[str, Any]:
    tok = _extract_token(request)
    user = _get_auth_user(request)
    _, db = _ctx()
    if tok:
        db.delete_session(tok)
    if user:
        db.append_activity(user["username"], user["role"], "logout", "session", user["username"], {})
    return {"logged_out": True}


@app.get("/api/auth/me")
def auth_me(request: Request) -> Dict[str, Any]:
    user = _get_auth_user(request)
    if not user:
        return {"authenticated": False, "user": None, "permissions": ROLE_PERMISSIONS["auditor"]}
    role_meta = ROLE_PERMISSIONS.get(user["role"], ROLE_PERMISSIONS["auditor"])
    return {"authenticated": True, "user": user, "permissions": role_meta}


@app.get("/api/auth/users")
def auth_list_users(request: Request) -> Dict[str, Any]:
    _require_permission(request, "can_edit_rules", "view user accounts")
    _, db = _ctx()
    return {"users": db.list_users()}


@app.post("/api/auth/users")
def auth_create_user(request: Request, payload: CreateUserPayload) -> Dict[str, Any]:
    actor = _require_permission(request, "can_edit_rules", "create user accounts")
    uname = payload.username.strip().lower()
    if len(uname) < 3 or len(payload.password) < 4:
        raise HTTPException(status_code=400, detail="Username must be >= 3 chars and password >= 4 chars.")
    if payload.role not in ROLE_PERMISSIONS:
        raise HTTPException(status_code=400, detail=f"Role must be one of {list(ROLE_PERMISSIONS.keys())}.")
    _, db = _ctx()
    try:
        created = db.create_user(uname, payload.display_name, payload.role, payload.password)
    except Exception:
        raise HTTPException(status_code=409, detail=f"Username '{uname}' already exists.")
    _log_action(actor, "create_user", "user", uname, {"role": payload.role, "display_name": created["display_name"]})
    return {"created": True, "user": created}


@app.get("/api/audit-log")
def get_audit_log(
    limit: int = Query(200, ge=1, le=1000),
    username: Optional[str] = Query(None),
    action: Optional[str] = Query(None),
) -> Dict[str, Any]:
    _, db = _ctx()
    entries = db.get_activity_log(limit=limit, username=username, action=action)
    all_users = sorted({e["username"] for e in entries})
    all_actions = sorted({e["action"] for e in entries})
    return {"entries": entries, "users": all_users, "actions": all_actions}


@app.get("/api/audit-log.csv")
def export_audit_log_csv() -> Response:
    _, db = _ctx()
    entries = db.get_activity_log(limit=1000)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["log_id", "timestamp", "username", "role", "action", "target_type", "target_id", "details"])
    for e in entries:
        w.writerow([e["log_id"], e["timestamp"], e["username"], e["role"], e["action"], e["target_type"], e["target_id"], e["details_json"]])
    return Response(
        content=buf.getvalue().encode("utf-8"),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="batchguard_immutable_audit_log.csv"'},
    )


@app.get("/api/permissions")
def get_permissions(request: Request) -> Dict[str, Any]:
    user = _get_auth_user(request)
    role = user["role"] if user and user["role"] in ROLE_PERMISSIONS else "auditor"
    return {
        "authenticated": bool(user),
        "user": user,
        "role": role,
        **ROLE_PERMISSIONS[role],
        "matrix": ROLE_PERMISSIONS,
    }


# ---------------- Upload & Audit Actions ----------------
@app.post("/api/audit/reset")
def reset_all_records(request: Request) -> Dict[str, Any]:
    """Clear all operational batch/document/finding/supplier records while preserving rules & audit log."""
    actor = _require_permission(request, "can_upload", "reset audit records")
    _, db = _ctx()
    db.clear_all_data()
    _log_action(actor, "reset_records", "database", "operational_tables", {"note": "Cleared operational records; rules & audit log preserved"})
    return {"cleared": True, "batches": 0}


@app.post("/api/audit/demo")
def run_demo_audit(request: Request) -> Dict[str, Any]:
    actor = _require_permission(request, "can_upload", "load or run demo audits")
    cfg, db = _ctx()
    from src.audit import run_audit_session
    from src.generate_synthetic import FILES_DIR, generate_synthetic_dataset

    if not FILES_DIR.exists() or not any(FILES_DIR.iterdir()):
        generate_synthetic_dataset(force=True)
    res = run_audit_session(
        input_paths=[FILES_DIR],
        input_set_label="synthetic_demo_36_files",
        db=db,
        config=cfg,
        reset_db=True,
    )
    run = res["audit_run"]
    _log_action(actor, "demo_audit", "audit_run", run.audit_id, {"batches": run.totals.get("batches", 0), "status": run.overall_status})
    return {
        "audit_id": run.audit_id,
        "overall_status": run.overall_status,
        "elapsed_seconds": run.elapsed_seconds,
        "totals": run.totals,
        "split_events": res.get("split_events", []),
    }


@app.post("/api/audit/upload")
async def upload_and_audit(
    request: Request,
    files: List[UploadFile] = File(...),
    reset_existing: bool = Form(False),
) -> Dict[str, Any]:
    actor = _require_permission(request, "can_upload", "upload documents")
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded.")
    cfg, db = _ctx()
    with tempfile.TemporaryDirectory() as tmpdir:
        saved_paths: List[Path] = []
        orig_names: Dict[str, str] = {}
        for uf in files:
            safe_name = Path(uf.filename or "upload.bin").name
            dest = Path(tmpdir) / safe_name
            content = await uf.read()
            dest.write_bytes(content)
            saved_paths.append(dest)
            orig_names[str(dest)] = safe_name

        from src.audit import run_audit_session

        res = run_audit_session(
            input_paths=saved_paths,
            input_set_label=f"web_upload_{len(saved_paths)}_files",
            db=db,
            config=cfg,
            reset_db=reset_existing,
            original_names=orig_names,
        )
    run = res["audit_run"]
    _log_action(
        actor,
        "upload_audit",
        "audit_run",
        run.audit_id,
        {"files": list(orig_names.values()), "reset_existing": reset_existing, "batches": run.totals.get("batches", 0)},
    )
    return {
        "audit_id": run.audit_id,
        "overall_status": run.overall_status,
        "elapsed_seconds": run.elapsed_seconds,
        "totals": run.totals,
        "split_events": res.get("split_events", []),
    }


class PasteAuditRequest(BaseModel):
    text: str
    label: str = "pasted_unstructured_notes.txt"
    reset_existing: bool = False


@app.post("/api/audit/paste")
def paste_and_audit(request: Request, payload: PasteAuditRequest) -> Dict[str, Any]:
    """Accept completely unstructured pasted text (even multiple batches combined),
    auto-split into individual batch records, store in SQLite, and run all checks."""
    actor = _require_permission(request, "can_upload", "paste and audit text")
    body = (payload.text or "").strip()
    if not body:
        raise HTTPException(status_code=400, detail="Please paste some text to audit.")
    cfg, db = _ctx()
    safe_label = Path(payload.label or "pasted_unstructured_notes.txt").name
    if not safe_label.lower().endswith((".txt", ".log", ".md")):
        safe_label += ".txt"
    with tempfile.TemporaryDirectory() as tmpdir:
        fpath = Path(tmpdir) / safe_label
        fpath.write_text(body, encoding="utf-8")
        from src.audit import run_audit_session

        res = run_audit_session(
            input_paths=[fpath],
            input_set_label=f"paste:{safe_label}",
            db=db,
            config=cfg,
            reset_db=payload.reset_existing,
            original_names={str(fpath): safe_label},
        )
    run = res["audit_run"]
    _log_action(actor, "paste_audit", "audit_run", run.audit_id, {"label": safe_label, "batches": run.totals.get("batches", 0)})
    return {
        "audit_id": run.audit_id,
        "overall_status": run.overall_status,
        "elapsed_seconds": run.elapsed_seconds,
        "totals": run.totals,
        "split_events": res.get("split_events", []),
        "batches_found": [b.batch_id for b in res.get("batches", [])],
    }


# ---------------- Documents & Evidence Preview ----------------
@app.get("/api/documents")
def list_documents(batch_id: Optional[str] = Query(None)) -> List[Dict[str, Any]]:
    _, db = _ctx()
    docs = db.get_documents(batch_id=batch_id)
    for d in docs:
        d["document_type_label"] = DOCUMENT_TYPE_LABELS.get(d["document_type"], d["document_type"])
    return docs


@app.get("/api/documents/{document_id}/preview")
def preview_document(document_id: str, location: str = Query("")) -> Dict[str, Any]:
    _, db = _ctx()
    doc = db.get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    fpath = Path(doc["stored_path"])
    ext = fpath.suffix.lower()
    base = {
        "document_id": doc["document_id"],
        "original_filename": doc["original_filename"],
        "document_type": doc["document_type"],
        "extraction_method": doc.get("extraction_method"),
        "extraction_status": doc.get("extraction_status"),
        "avg_confidence": doc.get("avg_confidence", 0),
        "file_hash": doc.get("file_hash", ""),
        "notes": doc.get("notes", ""),
        "ext": ext,
        "location": location,
        "exists": fpath.exists(),
    }
    if not fpath.exists():
        return {**base, "preview_type": "missing"}

    if ext == ".pdf":
        page_count = max(1, int(doc.get("page_count") or 1))
        target_page = 1
        pm = re.search(r"page\s+(\d+)", location or "", re.I)
        if pm:
            target_page = max(1, min(page_count, int(pm.group(1))))
        return {
            **base,
            "preview_type": "pdf",
            "page_count": page_count,
            "default_page": target_page,
            "raw_text_preview": doc.get("raw_text_preview", ""),
        }

    if ext in {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}:
        return {
            **base,
            "preview_type": "image",
            "image_url": f"/api/documents/{document_id}/raw",
            "raw_text_preview": doc.get("raw_text_preview", ""),
        }

    if ext in {".xlsx", ".xlsm"}:
        try:
            import openpyxl

            wb = openpyxl.load_workbook(str(fpath), data_only=True)
            sheets_data = []
            for sname in wb.sheetnames:
                ws = wb[sname]
                rows = [["" if c is None else str(c) for c in r] for r in ws.iter_rows(values_only=True)]
                if not rows:
                    sheets_data.append({"name": sname, "columns": [], "rows": []})
                    continue
                max_c = max(len(r) for r in rows)
                cols = [openpyxl.utils.get_column_letter(i + 1) for i in range(max_c)]
                padded = [r + [""] * (max_c - len(r)) for r in rows]
                sheets_data.append({"name": sname, "columns": cols, "rows": padded})
            wb.close()

            highlight = None
            cm = re.search(r"([^!|]+)!([A-Z]+)(\d+)", location or "")
            if cm:
                s_cand = cm.group(1).strip()
                col_letters = cm.group(2)
                row_num = int(cm.group(3)) - 1
                col_idx = 0
                for ch in col_letters:
                    col_idx = col_idx * 26 + (ord(ch) - ord("A") + 1)
                highlight = {"sheet": s_cand, "row": row_num, "col": col_idx - 1, "cell_ref": f"{col_letters}{row_num + 1}"}

            return {
                **base,
                "preview_type": "excel",
                "sheets": sheets_data,
                "highlight": highlight,
            }
        except Exception as exc:
            return {**base, "preview_type": "text", "raw_text_preview": f"Preview error: {exc}"}

    if ext == ".csv":
        try:
            with fpath.open("r", encoding="utf-8-sig", errors="replace") as fh:
                rows = list(csv.reader(fh))
            max_c = max((len(r) for r in rows), default=0)
            import openpyxl

            cols = [openpyxl.utils.get_column_letter(i + 1) for i in range(max_c)]
            padded = [r + [""] * (max_c - len(r)) for r in rows]
            return {
                **base,
                "preview_type": "excel",
                "sheets": [{"name": fpath.stem, "columns": cols, "rows": padded}],
                "highlight": None,
            }
        except Exception as exc:
            return {**base, "preview_type": "text", "raw_text_preview": f"Preview error: {exc}"}

    return {**base, "preview_type": "text", "raw_text_preview": doc.get("raw_text_preview", "")}


@app.get("/api/documents/{document_id}/page/{page_no}")
def render_document_page(document_id: str, page_no: int) -> Response:
    _, db = _ctx()
    doc = db.get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    fpath = Path(doc["stored_path"])
    if not fpath.exists() or fpath.suffix.lower() != ".pdf":
        raise HTTPException(status_code=404, detail="PDF file unavailable.")
    try:
        from src.pdf_extract import render_pdf_page_image

        img = render_pdf_page_image(fpath, page_no=page_no, scale=1.7)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return Response(content=buf.getvalue(), media_type="image/png")
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Could not render PDF page: {exc}")


@app.get("/api/documents/{document_id}/raw")
def get_raw_document(document_id: str) -> FileResponse:
    _, db = _ctx()
    doc = db.get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    fpath = Path(doc["stored_path"])
    if not fpath.exists():
        raise HTTPException(status_code=404, detail="Archived file missing.")
    return FileResponse(path=str(fpath), filename=doc["original_filename"])


# ---------------- Batches ----------------
@app.get("/api/batches")
def list_batches() -> List[Dict[str, Any]]:
    return get_overview()["batches"]


@app.get("/api/batches/{batch_id}")
def get_batch_detail(batch_id: str) -> Dict[str, Any]:
    cfg, db = _ctx()
    batch = db.get_batch(batch_id)
    if not batch:
        raise HTTPException(status_code=404, detail=f"Batch '{batch_id}' not found.")
    docs = db.get_documents(batch_id=batch_id)
    findings = db.get_findings(batch_id=batch_id)
    records = db.get_extracted_records(batch_id=batch_id)

    present_types = {d["document_type"] for d in docs}
    checklist = []
    for req in cfg.required_documents:
        matched = [d["original_filename"] for d in docs if d["document_type"] == req.document_type]
        checklist.append(
            {
                "rule_id": req.rule_id,
                "document_type": req.document_type,
                "document_type_label": DOCUMENT_TYPE_LABELS.get(req.document_type, req.document_type),
                "required": req.required,
                "status": "PRESENT" if req.document_type in present_types else "MISSING",
                "files": matched,
                "description": req.description,
            }
        )

    for d in docs:
        d["document_type_label"] = DOCUMENT_TYPE_LABELS.get(d["document_type"], d["document_type"])

    return {
        "batch": batch,
        "documents": docs,
        "findings": findings,
        "extracted_records": records,
        "checklist": checklist,
    }


class ChatRequest(BaseModel):
    message: str
    active_batch_id: Optional[str] = None
    last_batch_id: Optional[str] = None
    last_supplier_id: Optional[str] = None


@app.get("/api/batches/{batch_id}/investigation")
def get_batch_investigation(batch_id: str) -> Dict[str, Any]:
    cfg, db = _ctx()
    report = investigate_batch(batch_id, db=db, config=cfg)
    if not report:
        raise HTTPException(status_code=404, detail=f"Batch '{batch_id}' not found.")
    return report


@app.post("/api/chat")
def chat_with_assistant(payload: ChatRequest) -> Dict[str, Any]:
    cfg, db = _ctx()
    return answer_chat_query(
        message=payload.message,
        db=db,
        config=cfg,
        active_batch_id=payload.active_batch_id,
        last_batch_id=payload.last_batch_id,
        last_supplier_id=payload.last_supplier_id,
    )


@app.get("/api/batches/{batch_id}/report.pdf")
def download_batch_pdf(batch_id: str) -> Response:
    cfg, db = _ctx()
    batch = db.get_batch(batch_id)
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found.")
    from src.report import generate_batch_pdf

    pdf_bytes = generate_batch_pdf(batch, db.get_findings(batch_id=batch_id), db.get_documents(batch_id=batch_id), config=cfg)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="batch_report_{batch_id}.pdf"'},
    )


@app.get("/api/batches/{batch_id}/report.csv")
def download_batch_csv(batch_id: str) -> Response:
    _, db = _ctx()
    batch = db.get_batch(batch_id)
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found.")
    from src.report import generate_batch_csv

    csv_bytes = generate_batch_csv(batch, db.get_findings(batch_id=batch_id), db.get_documents(batch_id=batch_id))
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="batch_report_{batch_id}.csv"'},
    )


# ---------------- Findings & Review Queue ----------------
@app.get("/api/findings")
def list_findings(
    statuses: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    review_status: Optional[str] = Query(None),
    supplier_id: Optional[str] = Query(None),
    batch_id: Optional[str] = Query(None),
) -> List[Dict[str, Any]]:
    _, db = _ctx()
    st_list = [s.strip().upper() for s in statuses.split(",") if s.strip()] if statuses else None
    rows = db.get_findings(batch_id=batch_id, supplier_id=supplier_id, statuses=st_list)
    if severity:
        rows = [r for r in rows if r["severity"] == severity]
    if review_status:
        rows = [r for r in rows if r["review_status"] == review_status]
    return rows


@app.patch("/api/findings/{finding_id}/review")
def update_finding_review(request: Request, finding_id: str, payload: ReviewUpdateRequest) -> Dict[str, Any]:
    actor = _require_permission(request, "can_triage", "triage or edit issue review notes")
    allowed = {"open", "confirmed", "resolved", "waived"}
    if payload.review_status not in allowed:
        raise HTTPException(status_code=400, detail=f"review_status must be one of {sorted(allowed)}.")
    _, db = _ctx()
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    clean_note = (payload.review_notes or "").strip()
    # Preserve clean note while tagging the real authenticated actor for traceability
    stamped_note = clean_note if f"[by {actor['username']}" in clean_note else (f"{clean_note} [by {actor['username']} @ {stamp}]".strip())
    db.update_finding_review(finding_id, payload.review_status, stamped_note)
    _log_action(
        actor,
        "review_finding",
        "finding",
        finding_id,
        {"review_status": payload.review_status, "note": clean_note},
    )
    return {
        "finding_id": finding_id,
        "review_status": payload.review_status,
        "review_notes": stamped_note,
        "reviewed_by": actor["username"],
    }


# ---------------- Suppliers ----------------
@app.get("/api/decisions")
def get_supplier_decisions() -> Dict[str, Any]:
    """Evidence-backed Keep / Watch / Stop supplier recommendation engine with repeat history & proofs."""
    cfg, db = _ctx()
    return build_supplier_decisions(db=db, config=cfg)


@app.get("/api/suppliers")
def list_suppliers() -> Dict[str, Any]:
    cfg, db = _ctx()
    metrics = db.get_supplier_metrics()
    batches = db.get_batches()
    return {
        "formula": cfg.scoring_config.get("supplier_score_formula", {}),
        "suppliers": metrics,
        "batches": batches,
    }


@app.get("/api/suppliers/{supplier_id}/report.pdf")
def download_supplier_pdf(supplier_id: str) -> Response:
    cfg, db = _ctx()
    metrics = db.get_supplier_metrics()
    m = next((x for x in metrics if x["supplier_id"] == supplier_id), None)
    if not m:
        raise HTTPException(status_code=404, detail="Supplier not found.")
    s_batches = [b for b in db.get_batches() if b.get("supplier_id") == supplier_id]
    s_findings = db.get_findings(supplier_id=supplier_id)
    from src.report import generate_supplier_pdf

    pdf_bytes = generate_supplier_pdf(m, s_batches, s_findings, config=cfg)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="supplier_scorecard_{supplier_id}.pdf"'},
    )


@app.get("/api/suppliers/{supplier_id}/report.csv")
def download_supplier_csv(supplier_id: str) -> Response:
    _, db = _ctx()
    metrics = db.get_supplier_metrics()
    m = next((x for x in metrics if x["supplier_id"] == supplier_id), None)
    if not m:
        raise HTTPException(status_code=404, detail="Supplier not found.")
    s_batches = [b for b in db.get_batches() if b.get("supplier_id") == supplier_id]
    s_findings = db.get_findings(supplier_id=supplier_id)
    from src.report import generate_supplier_csv

    csv_bytes = generate_supplier_csv(m, s_batches, s_findings)
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="supplier_scorecard_{supplier_id}.csv"'},
    )


# ---------------- Rules, History, Records & Evaluation ----------------
@app.get("/api/rules")
def get_rules() -> Dict[str, Any]:
    cfg, _ = _ctx()
    return {
        "rules_version": cfg.rules_version,
        "is_verified": cfg.is_verified,
        "rules_metadata": cfg.rules_metadata,
        "doc_policy_metadata": cfg.doc_policy_metadata,
        "quality_rules": [
            {
                **r.model_dump(),
                "severity": r.severity.value,
                "expected_display": r.expected_display(),
            }
            for r in cfg.quality_rules
        ],
        "required_documents": [
            {**rd.model_dump(), "severity": rd.severity.value}
            for rd in cfg.required_documents
        ],
        "scoring_config": cfg.scoring_config,
    }


@app.get("/api/audit-runs")
def list_audit_runs() -> List[Dict[str, Any]]:
    _, db = _ctx()
    return db.get_audit_runs()


@app.get("/api/extracted-records")
def list_extracted_records(
    batch_id: Optional[str] = Query(None), document_id: Optional[str] = Query(None)
) -> List[Dict[str, Any]]:
    _, db = _ctx()
    return db.get_extracted_records(batch_id=batch_id, document_id=document_id)


@app.get("/api/matrix")
def get_health_matrix(
    product: Optional[str] = Query(None),
    month: Optional[str] = Query(None),
) -> Dict[str, Any]:
    """
    Reference-inspired Batch Health Matrix & Monthly Analytics API.
    Supports filtering by Product dropdown and Month dropdown.
    """
    from datetime import datetime as _dt

    _, db = _ctx()
    all_batches = db.get_batches()
    all_findings = db.get_findings()

    def _fmt_month(ym: str) -> str:
        try:
            return _dt.strptime(ym, "%Y-%m").strftime("%b %Y")
        except Exception:
            return ym

    available_products = sorted({b["product"] for b in all_batches if b.get("product")})
    available_months_raw = sorted(
        {(b.get("received_at") or "")[:7] for b in all_batches if len(b.get("received_at") or "") >= 7}
    )
    available_months = [{"value": m, "label": _fmt_month(m)} for m in available_months_raw]

    # Filter batches by selected product & month
    batches = [
        b for b in all_batches
        if (not product or b.get("product") == product)
        and (not month or (b.get("received_at") or "")[:7] == month)
    ]
    batches.sort(key=lambda x: (x.get("received_at") or "", x["batch_id"]))

    findings_by_batch: Dict[str, List[Dict[str, Any]]] = {}
    for f in all_findings:
        if f.get("batch_id"):
            findings_by_batch.setdefault(f["batch_id"], []).append(f)

    # Matrix columns representing the key dairy quality checks (including Ghee, Butter & Paneer!)
    MATRIX_COLS = [
        {"key": "LAB-001", "short": "ANTIB.", "name": "Antibiotic Residue", "rules": ["LAB-001"]},
        {"key": "LAB-002", "short": "ADULT.", "name": "Adulteration Screen", "rules": ["LAB-002"]},
        {"key": "FAT", "short": "FAT %", "name": "Fat %", "rules": ["LAB-003", "LAB-003T", "LAB-003F", "LAB-003G", "LAB-003B", "LAB-003P"]},
        {"key": "SNF", "short": "SNF %", "name": "Solids-Not-Fat %", "rules": ["LAB-004", "LAB-004F"]},
        {"key": "MOIST", "short": "MOIST.", "name": "Moisture %", "rules": ["LAB-009G", "LAB-009B", "LAB-009P"]},
        {"key": "PH", "short": "pH", "name": "pH Level", "rules": ["LAB-005", "LAB-005C", "LAB-005P"]},
        {"key": "COL-001", "short": "RECEPT.", "name": "Reception Temp", "rules": ["COL-001"]},
        {"key": "CLN-001", "short": "CLEAN", "name": "Cleaning Log", "rules": ["CLN-001", "DOC-003"]},
        {"key": "CLD-001", "short": "COLD °C", "name": "Cold Storage Temp", "rules": ["CLD-001", "DOC-004"]},
        {"key": "SUP-001", "short": "CERT", "name": "Supplier Certificate", "rules": ["SUP-001", "SUP-002", "DOC-005"]},
    ]

    matrix_rows = []
    col_totals = {c["key"]: {"passed": 0, "total": 0} for c in MATRIX_COLS}
    sup_agg: Dict[str, Dict[str, Any]] = {}
    checks_passed_all = 0
    checks_total_all = 0
    missing_docs_count = 0
    review_count = 0

    for b in batches:
        bf = findings_by_batch.get(b["batch_id"], [])
        f_by_rule = {f["rule_id"]: f for f in bf}
        cells: Dict[str, Dict[str, Any]] = {}
        r_pass = 0
        r_tot = 0

        for col in MATRIX_COLS:
            matched_findings = [f_by_rule[rid] for rid in col["rules"] if rid in f_by_rule]
            if not matched_findings:
                cells[col["key"]] = {
                    "status": "NA",
                    "short": col["short"],
                    "name": col["name"],
                    "detail": "Not recorded",
                }
                continue
            # Worst status wins (FAIL > MISSING > REVIEW > PASS)
            order = {"FAIL": 1, "MISSING": 2, "REVIEW": 3, "PASS": 4}
            picked = min(matched_findings, key=lambda x: order.get(x["status"], 5))
            st = picked["status"]
            cells[col["key"]] = {
                "status": st,
                "short": col["short"],
                "name": col["name"],
                "found": picked.get("found") or "",
                "expected": picked.get("expected") or "",
                "detail": picked.get("message") or "",
                "source_filename": picked.get("source_filename") or "",
                "source_location": picked.get("source_location") or "",
                "document_id": picked.get("document_id"),
            }
            r_tot += 1
            checks_total_all += 1
            col_totals[col["key"]]["total"] += 1
            if st == "PASS":
                r_pass += 1
                checks_passed_all += 1
                col_totals[col["key"]]["passed"] += 1
            elif st == "MISSING":
                missing_docs_count += 1
            elif st == "REVIEW":
                review_count += 1

        # Also count linkage conflicts or other failures for supplier summary
        sid = b.get("supplier_id") or "Unknown"
        s_entry = sup_agg.setdefault(
            sid,
            {
                "supplier_id": sid,
                "supplier_name": b.get("supplier_name") or sid,
                "batches_total": 0,
                "batches_passed": 0,
                "batches_failed": 0,
                "checks_passed": 0,
                "checks_total": 0,
            },
        )
        s_entry["batches_total"] += 1
        if b["audit_status"] == "PASS":
            s_entry["batches_passed"] += 1
        elif b["audit_status"] == "FAIL":
            s_entry["batches_failed"] += 1
        s_entry["checks_passed"] += r_pass
        s_entry["checks_total"] += r_tot

        # Short display date like "10 Nov"
        dt_raw = b.get("received_at") or ""
        try:
            dt_short = _dt.strptime(dt_raw[:10], "%Y-%m-%d").strftime("%d %b")
        except Exception:
            dt_short = dt_raw[:10]

        matrix_rows.append(
            {
                "batch_id": b["batch_id"],
                "date": dt_raw,
                "date_short": dt_short,
                "month": dt_raw[:7],
                "product": b.get("product") or "",
                "supplier_id": sid,
                "supplier_name": b.get("supplier_name") or sid,
                "audit_status": b["audit_status"],
                "score": float(b.get("score") or 0),
                "cells": cells,
                "row_passed": r_pass,
                "row_total": r_tot,
            }
        )

    # Test-wise pass rate (ascending — worst first, just like Image 1!)
    test_stats = []
    for col in MATRIX_COLS:
        ct = col_totals[col["key"]]
        pct = round((ct["passed"] / ct["total"]) * 100.0, 1) if ct["total"] else 0.0
        test_stats.append(
            {
                "key": col["key"],
                "name": col["name"],
                "short": col["short"],
                "passed": ct["passed"],
                "total": ct["total"],
                "pct": pct,
                "below_75": ct["total"] > 0 and pct < 75.0,
            }
        )
    test_stats.sort(key=lambda x: (x["total"] == 0, x["pct"], x["name"]))

    # Supplier-wise check pass rate (ascending — worst supplier first!)
    supplier_stats = []
    for s in sup_agg.values():
        pct = round((s["checks_passed"] / s["checks_total"]) * 100.0, 1) if s["checks_total"] else 0.0
        supplier_stats.append(
            {
                **s,
                "passed": s["checks_passed"],
                "total": s["checks_total"],
                "pct": pct,
                "below_75": s["checks_total"] > 0 and pct < 75.0,
            }
        )
    supplier_stats.sort(key=lambda x: (x["pct"], x["supplier_id"]))

    # Trend points (chronological batch pass rate — like Image 2!)
    trend_points = [
        {
            "batch_id": r["batch_id"],
            "label": r["date_short"],
            "date": r["date"],
            "pct": round((r["row_passed"] / r["row_total"]) * 100.0, 1) if r["row_total"] else 0.0,
            "passed": r["row_passed"],
            "total": r["row_total"],
            "status": r["audit_status"],
            "supplier_id": r["supplier_id"],
        }
        for r in matrix_rows
    ]

    # Monthly summary across ALL batches matching the selected product (for monthly view!)
    monthly_map: Dict[str, Dict[str, Any]] = {}
    for b in all_batches:
        if product and b.get("product") != product:
            continue
        ym = (b.get("received_at") or "")[:7] or "Unknown"
        me = monthly_map.setdefault(
            ym,
            {
                "month": ym,
                "label": _fmt_month(ym),
                "total_batches": 0,
                "passed_batches": 0,
                "failed_batches": 0,
                "incomplete_batches": 0,
                "bad_suppliers": {},
                "failed_tests": {},
            },
        )
        me["total_batches"] += 1
        if b["audit_status"] == "PASS":
            me["passed_batches"] += 1
        elif b["audit_status"] == "FAIL":
            me["failed_batches"] += 1
            sid = b.get("supplier_id") or "Unknown"
            me["bad_suppliers"][sid] = me["bad_suppliers"].get(sid, 0) + 1
        else:
            me["incomplete_batches"] += 1
        for f in findings_by_batch.get(b["batch_id"], []):
            if f["status"] == "FAIL" and f.get("rule_id") != "RPT-001":
                rn = f["rule_name"]
                me["failed_tests"][rn] = me["failed_tests"].get(rn, 0) + 1

    monthly_summary = []
    for ym in sorted(monthly_map.keys()):
        me = monthly_map[ym]
        worst_sup = max(me["bad_suppliers"].items(), key=lambda x: x[1])[0] if me["bad_suppliers"] else "None"
        worst_test = max(me["failed_tests"].items(), key=lambda x: x[1])[0] if me["failed_tests"] else "None"
        pr = round((me["passed_batches"] / me["total_batches"]) * 100.0, 1) if me["total_batches"] else 0.0
        monthly_summary.append(
            {
                "month": ym,
                "label": me["label"],
                "total_batches": me["total_batches"],
                "passed_batches": me["passed_batches"],
                "failed_batches": me["failed_batches"],
                "incomplete_batches": me["incomplete_batches"],
                "pass_rate": pr,
                "worst_supplier": worst_sup,
                "worst_test": worst_test,
            }
        )

    overall_pct = round((checks_passed_all / checks_total_all) * 100.0, 1) if checks_total_all else 0.0
    below_75_tests = [t for t in test_stats if t["below_75"]]
    below_75_sups = [s for s in supplier_stats if s["below_75"]]

    return {
        "available_products": available_products,
        "available_months": available_months,
        "selected_product": product or "",
        "selected_month": month or "",
        "kpis": {
            "overall_pass_rate": overall_pct,
            "checks_passed": checks_passed_all,
            "checks_total": checks_total_all,
            "batches_clean": sum(1 for b in batches if b["audit_status"] == "PASS"),
            "batches_total": len(batches),
            "batches_failed": sum(1 for b in batches if b["audit_status"] == "FAIL"),
            "below_75_tests": len(below_75_tests),
            "below_75_suppliers": len(below_75_sups),
            "missing_docs": missing_docs_count,
            "review_count": review_count,
        },
        "columns": MATRIX_COLS,
        "matrix_rows": matrix_rows,
        "column_totals": col_totals,
        "test_stats": test_stats,
        "supplier_stats": supplier_stats,
        "below_75_tests": below_75_tests,
        "below_75_suppliers": below_75_sups,
        "trend_points": trend_points,
        "monthly_summary": monthly_summary,
    }


@app.get("/api/analytics")
def get_analytics() -> Dict[str, Any]:
    """Rich dashboard analytics: score trends, cold-chain temps, Pareto categories, extraction health."""
    cfg, db = _ctx()
    batches = db.get_batches()
    findings = db.get_findings()
    docs = db.get_documents()
    recs = db.get_extracted_records()
    metrics = db.get_supplier_metrics()

    # 1) Score trend sorted chronologically
    trend = sorted(
        [
            {
                "batch_id": b["batch_id"],
                "date": b.get("received_at") or "",
                "product": b.get("product") or "",
                "supplier_id": b.get("supplier_id") or "—",
                "status": b["audit_status"],
                "score": float(b.get("score") or 0.0),
            }
            for b in batches
        ],
        key=lambda x: (x["date"], x["batch_id"]),
    )

    # 2) Finding status totals
    finding_counts = {
        s: sum(1 for f in findings if f["status"] == s)
        for s in ("PASS", "FAIL", "MISSING", "REVIEW")
    }

    # 3) Top failure / missing / review categories (Pareto)
    cat_map: Dict[str, Dict[str, Any]] = {}
    for f in findings:
        if f["status"] in ("FAIL", "MISSING", "REVIEW") and f.get("rule_id") != "RPT-001":
            cat = f.get("category") or "Other"
            entry = cat_map.setdefault(cat, {"category": cat, "FAIL": 0, "MISSING": 0, "REVIEW": 0, "total": 0})
            entry[f["status"]] += 1
            entry["total"] += 1
    top_categories = sorted(cat_map.values(), key=lambda x: x["total"], reverse=True)[:8]

    # 4) Cold-storage peak temperature per batch vs active configured CLD-001 limit
    cld_rule = next((r for r in cfg.quality_rules if r.rule_id == "CLD-001"), None)
    temp_limit = float(cld_rule.max_value) if cld_rule and cld_rule.max_value is not None else 4.0
    temp_by_batch: Dict[str, Dict[str, Any]] = {}
    for r in recs:
        if r.get("parameter") == "storage_temp_c" and r.get("numeric_value") is not None and r.get("batch_id"):
            bid = r["batch_id"]
            val = float(r["numeric_value"])
            if bid not in temp_by_batch or val > temp_by_batch[bid]["max_temp_c"]:
                temp_by_batch[bid] = {
                    "batch_id": bid,
                    "max_temp_c": round(val, 2),
                    "limit_c": temp_limit,
                    "source_location": r.get("source_location") or "",
                    "breach": val > temp_limit,
                }
    cold_chain = sorted(temp_by_batch.values(), key=lambda x: x["batch_id"])

    # 5) Extraction method breakdown
    method_counts: Dict[str, int] = {}
    for d in docs:
        m = d.get("extraction_method") or "unknown"
        method_counts[m] = method_counts.get(m, 0) + 1
    extraction_methods = [
        {"method": k, "count": v}
        for k, v in sorted(method_counts.items(), key=lambda x: x[1], reverse=True)
    ]

    # 6) Extraction status breakdown
    ext_status_counts: Dict[str, int] = {}
    for d in docs:
        es = d.get("extraction_status") or "unknown"
        ext_status_counts[es] = ext_status_counts.get(es, 0) + 1

    # 7) Priority open action items (critical fails, missing, conflicts, review)
    priority_items = [
        {
            "finding_id": f["finding_id"],
            "batch_id": f.get("batch_id") or "UNLINKED",
            "supplier_id": f.get("supplier_id") or "—",
            "rule_id": f["rule_id"],
            "rule_name": f["rule_name"],
            "status": f["status"],
            "severity": f["severity"],
            "found": f.get("found") or "",
            "expected": f.get("expected") or "",
            "document_id": f.get("document_id"),
            "source_filename": f.get("source_filename") or "",
            "source_location": f.get("source_location") or "",
        }
        for f in findings
        if f["status"] in ("FAIL", "MISSING", "REVIEW") and f.get("review_status") == "open"
    ][:6]

    # 8) Supplier score sparklines (chronological batch scores per supplier)
    supplier_trends: Dict[str, List[Dict[str, Any]]] = {}
    for t in trend:
        if t["supplier_id"] and t["supplier_id"] != "—":
            supplier_trends.setdefault(t["supplier_id"], []).append(
                {"batch_id": t["batch_id"], "date": t["date"], "score": t["score"], "status": t["status"]}
            )

    avg_score = round(sum(t["score"] for t in trend) / len(trend), 1) if trend else 0.0
    pass_rate = (
        round((sum(1 for t in trend if t["status"] == "PASS") / len(trend)) * 100.0, 1)
        if trend
        else 0.0
    )
    avg_conf = (
        round(sum(float(d.get("avg_confidence") or 0) for d in docs if d.get("extraction_status") != "unparsed") / max(1, sum(1 for d in docs if d.get("extraction_status") != "unparsed")) * 100.0, 1)
        if docs
        else 0.0
    )

    return {
        "avg_score": avg_score,
        "pass_rate_pct": pass_rate,
        "avg_ocr_conf_pct": avg_conf,
        "temp_limit_c": temp_limit,
        "score_trend": trend,
        "finding_counts": finding_counts,
        "top_categories": top_categories,
        "cold_chain": cold_chain,
        "extraction_methods": extraction_methods,
        "extraction_status_counts": ext_status_counts,
        "priority_items": priority_items,
        "supplier_trends": supplier_trends,
        "supplier_count": len(metrics),
    }


@app.get("/api/export/all-findings.csv")
def export_all_findings_csv() -> Response:
    """Download a single consolidated CSV ledger of every finding across all batches."""
    _, db = _ctx()
    findings = db.get_findings()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "finding_id", "audit_id", "batch_id", "supplier_id", "rule_id", "rule_name",
            "rule_version", "category", "severity", "status", "expected", "found", "unit",
            "source_filename", "source_location", "confidence", "review_status", "review_notes", "message",
        ]
    )
    for f in findings:
        writer.writerow(
            [
                f.get("finding_id", ""), f.get("audit_id", ""), f.get("batch_id") or "UNLINKED",
                f.get("supplier_id") or "", f.get("rule_id", ""), f.get("rule_name", ""),
                f.get("rule_version", ""), f.get("category", ""), f.get("severity", ""),
                f.get("status", ""), f.get("expected", ""), f.get("found", ""), f.get("unit", ""),
                f.get("source_filename", ""), f.get("source_location", ""), f.get("confidence", ""),
                f.get("review_status", ""), f.get("review_notes", ""), f.get("message", ""),
            ]
        )
    return Response(
        content=buf.getvalue().encode("utf-8"),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="batchguard_all_findings.csv"'},
    )


@app.get("/api/search")
def global_search(q: str = Query(..., min_length=1)) -> Dict[str, Any]:
    """Quick search across batches, suppliers, rules, and findings."""
    cfg, db = _ctx()
    needle = q.strip().lower()
    batches = [
        {"batch_id": b["batch_id"], "product": b["product"], "status": b["audit_status"], "score": b["score"], "supplier_id": b.get("supplier_id")}
        for b in db.get_batches()
        if needle in f"{b['batch_id']} {b['product']} {b.get('supplier_id','')} {b.get('supplier_name','')}".lower()
    ][:6]
    suppliers = [
        {"supplier_id": s["supplier_id"], "supplier_name": s["supplier_name"], "score": s["score"]}
        for s in db.get_supplier_metrics()
        if needle in f"{s['supplier_id']} {s['supplier_name']}".lower()
    ][:5]
    rules = [
        {"rule_id": r.rule_id, "rule_name": r.rule_name, "parameter": r.parameter, "expected": r.expected_display()}
        for r in cfg.quality_rules
        if needle in f"{r.rule_id} {r.rule_name} {r.parameter} {r.category}".lower()
    ][:6]
    findings = [
        {"finding_id": f["finding_id"], "batch_id": f.get("batch_id") or "UNLINKED", "rule_id": f["rule_id"], "status": f["status"], "message": f.get("message", "")[:90]}
        for f in db.get_findings()
        if needle in f"{f['rule_id']} {f['rule_name']} {f.get('batch_id','')} {f.get('source_filename','')} {f.get('found','')}".lower()
    ][:6]
    return {"query": q, "batches": batches, "suppliers": suppliers, "rules": rules, "findings": findings}


@app.post("/api/evaluation/run")
def execute_evaluation(request: Request) -> Dict[str, Any]:
    actor = _require_permission(request, "can_run_eval", "run evaluation benchmarks")
    cfg, _ = _ctx()
    from src.evaluation import run_evaluation

    res = run_evaluation(config=cfg)
    _log_action(actor, "run_evaluation", "evaluation", cfg.rules_version, {"extraction_accuracy": res.get("extraction_accuracy_pct")})
    return res


# ---------------- Rules, Thresholds & Scoring Live Editor ----------------
@app.post("/api/audit/reaudit")
def run_reaudit(request: Request) -> Dict[str, Any]:
    actor = _require_permission(request, "can_reaudit", "re-audit batches")
    cfg, db = _ctx()
    if not db.get_documents():
        raise HTTPException(status_code=400, detail="No ingested documents found in database to re-audit.")
    from src.audit import reaudit_existing_documents

    res = reaudit_existing_documents(db=db, config=cfg)
    run = res["audit_run"]
    _log_action(actor, "reaudit", "audit_run", run.audit_id, {"rules_version": run.rules_version, "overall_status": run.overall_status})
    return {
        "audit_id": run.audit_id,
        "rules_version": run.rules_version,
        "overall_status": run.overall_status,
        "elapsed_seconds": run.elapsed_seconds,
        "totals": run.totals,
    }


def _build_quality_rule(payload: QualityRulePayload, fallback_version: str) -> QualityRule:
    allowed_ops = {"min", "max", "range", "eq", "in", "not_empty", "date_not_before_batch"}
    if payload.operator not in allowed_ops:
        raise HTTPException(status_code=400, detail=f"Unsupported operator '{payload.operator}'.")
    try:
        sev = Severity(payload.severity.lower())
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid severity '{payload.severity}'.")
    return QualityRule(
        rule_id=payload.rule_id.strip(),
        rule_name=payload.rule_name.strip(),
        category=payload.category.strip() or "General",
        document_type=payload.document_type.strip(),
        parameter=payload.parameter.strip(),
        operator=payload.operator,
        limit_value=payload.limit_value if payload.operator == "eq" else None,
        min_value=payload.min_value if payload.operator in ("min", "range") else None,
        max_value=payload.max_value if payload.operator in ("max", "range") else None,
        allowed_values=[v.strip() for v in payload.allowed_values if v.strip()] if payload.operator == "in" else [],
        unit=payload.unit.strip(),
        required=bool(payload.required),
        severity=sev,
        product_applicability=[p.strip() for p in payload.product_applicability if p.strip()] or ["*"],
        supplier_applicability=[s.strip() for s in payload.supplier_applicability if s.strip()] or ["*"],
        effective_date=payload.effective_date.strip() or "2026-01-01",
        rule_source=payload.rule_source.strip() or "Manual Web Edit",
        rule_version=(payload.rule_version or fallback_version).strip(),
        is_verified=bool(payload.is_verified),
        description=payload.description.strip(),
    )


@app.put("/api/rules/quality/{rule_id}")
def update_quality_rule(request: Request, rule_id: str, payload: QualityRulePayload) -> Dict[str, Any]:
    actor = _require_permission(request, "can_edit_rules", "modify quality limits")
    cfg, db = _ctx()
    updated = _build_quality_rule(payload, cfg.rules_version)
    rules = list(cfg.quality_rules)
    idx = next((i for i, r in enumerate(rules) if r.rule_id == rule_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail=f"Rule '{rule_id}' not found.")
    rules[idx] = updated
    save_quality_rules(cfg.rules_metadata, rules)
    db.upsert_rules(rules)
    _log_action(actor, "update_rule", "quality_rule", rule_id, {"parameter": updated.parameter, "expected": updated.expected_display(), "severity": updated.severity.value})
    return {
        "saved": True,
        "rule": {**updated.model_dump(), "severity": updated.severity.value, "expected_display": updated.expected_display()},
    }


@app.post("/api/rules/quality")
def create_quality_rule(request: Request, payload: QualityRulePayload) -> Dict[str, Any]:
    actor = _require_permission(request, "can_edit_rules", "create quality rules")
    cfg, db = _ctx()
    new_rule = _build_quality_rule(payload, cfg.rules_version)
    if not new_rule.rule_id:
        raise HTTPException(status_code=400, detail="Rule ID is required.")
    if any(r.rule_id == new_rule.rule_id for r in cfg.quality_rules):
        raise HTTPException(status_code=409, detail=f"Rule ID '{new_rule.rule_id}' already exists.")
    rules = list(cfg.quality_rules) + [new_rule]
    save_quality_rules(cfg.rules_metadata, rules)
    db.upsert_rules(rules)
    _log_action(actor, "create_rule", "quality_rule", new_rule.rule_id, {"parameter": new_rule.parameter, "expected": new_rule.expected_display()})
    return {
        "saved": True,
        "rule": {**new_rule.model_dump(), "severity": new_rule.severity.value, "expected_display": new_rule.expected_display()},
    }


@app.delete("/api/rules/quality/{rule_id}")
def delete_quality_rule(request: Request, rule_id: str) -> Dict[str, Any]:
    actor = _require_permission(request, "can_edit_rules", "delete quality rules")
    cfg, db = _ctx()
    rules = [r for r in cfg.quality_rules if r.rule_id != rule_id]
    if len(rules) == len(cfg.quality_rules):
        raise HTTPException(status_code=404, detail=f"Rule '{rule_id}' not found.")
    save_quality_rules(cfg.rules_metadata, rules)
    db.upsert_rules(rules)
    _log_action(actor, "delete_rule", "quality_rule", rule_id, {})
    return {"deleted": True, "rule_id": rule_id}


@app.put("/api/rules/metadata")
def update_rules_metadata(request: Request, payload: RulesMetadataPayload) -> Dict[str, Any]:
    actor = _require_permission(request, "can_edit_rules", "update rule set metadata")
    cfg, db = _ctx()
    meta = dict(cfg.rules_metadata)
    if payload.rule_set_name is not None:
        meta["rule_set_name"] = payload.rule_set_name.strip()
    meta["rules_version"] = payload.rules_version.strip()
    meta["effective_date"] = payload.effective_date.strip()
    meta["is_verified"] = bool(payload.is_verified)
    meta["rule_source"] = payload.rule_source.strip()
    if payload.disclaimer is not None:
        meta["disclaimer"] = payload.disclaimer.strip()

    # Keep rule_version synced across rules when user updates the active rule-set version
    updated_rules = [
        r.model_copy(update={"rule_version": meta["rules_version"], "is_verified": meta["is_verified"]})
        for r in cfg.quality_rules
    ]
    save_quality_rules(meta, updated_rules)
    db.upsert_rules(updated_rules)
    _log_action(actor, "update_rules_metadata", "rule_set", meta["rules_version"], {"is_verified": meta["is_verified"]})
    return {"saved": True, "metadata": meta}


@app.put("/api/rules/documents/{rule_id}")
def update_required_doc(request: Request, rule_id: str, payload: RequiredDocPayload) -> Dict[str, Any]:
    actor = _require_permission(request, "can_edit_rules", "modify required document policies")
    cfg, _ = _ctx()
    try:
        sev = Severity(payload.severity.lower())
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid severity '{payload.severity}'.")
    docs = list(cfg.required_documents)
    idx = next((i for i, d in enumerate(docs) if d.rule_id == rule_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail=f"Document policy '{rule_id}' not found.")
    updated = RequiredDocRule(
        rule_id=payload.rule_id.strip(),
        document_type=payload.document_type.strip(),
        rule_name=payload.rule_name.strip(),
        category=payload.category.strip() or "Missing Evidence",
        severity=sev,
        required=bool(payload.required),
        product_applicability=[p.strip() for p in payload.product_applicability if p.strip()] or ["*"],
        supplier_applicability=[s.strip() for s in payload.supplier_applicability if s.strip()] or ["*"],
        description=payload.description.strip(),
    )
    docs[idx] = updated
    save_document_requirements(cfg.doc_policy_metadata, docs, cfg.integrity_rules)
    _log_action(actor, "update_doc_policy", "document_policy", rule_id, {"required": updated.required, "severity": updated.severity.value})
    return {"saved": True, "document_policy": {**updated.model_dump(), "severity": updated.severity.value}}


@app.post("/api/rules/documents")
def create_required_doc(request: Request, payload: RequiredDocPayload) -> Dict[str, Any]:
    actor = _require_permission(request, "can_edit_rules", "create required document policies")
    cfg, _ = _ctx()
    if any(d.rule_id == payload.rule_id.strip() for d in cfg.required_documents):
        raise HTTPException(status_code=409, detail=f"Document policy '{payload.rule_id}' already exists.")
    try:
        sev = Severity(payload.severity.lower())
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid severity '{payload.severity}'.")
    new_doc = RequiredDocRule(
        rule_id=payload.rule_id.strip(),
        document_type=payload.document_type.strip(),
        rule_name=payload.rule_name.strip(),
        category=payload.category.strip() or "Missing Evidence",
        severity=sev,
        required=bool(payload.required),
        product_applicability=[p.strip() for p in payload.product_applicability if p.strip()] or ["*"],
        supplier_applicability=[s.strip() for s in payload.supplier_applicability if s.strip()] or ["*"],
        description=payload.description.strip(),
    )
    docs = list(cfg.required_documents) + [new_doc]
    save_document_requirements(cfg.doc_policy_metadata, docs, cfg.integrity_rules)
    _log_action(actor, "create_doc_policy", "document_policy", new_doc.rule_id, {"document_type": new_doc.document_type})
    return {"saved": True, "document_policy": {**new_doc.model_dump(), "severity": new_doc.severity.value}}


@app.delete("/api/rules/documents/{rule_id}")
def delete_required_doc(request: Request, rule_id: str) -> Dict[str, Any]:
    actor = _require_permission(request, "can_edit_rules", "delete required document policies")
    cfg, _ = _ctx()
    docs = [d for d in cfg.required_documents if d.rule_id != rule_id]
    if len(docs) == len(cfg.required_documents):
        raise HTTPException(status_code=404, detail=f"Document policy '{rule_id}' not found.")
    save_document_requirements(cfg.doc_policy_metadata, docs, cfg.integrity_rules)
    _log_action(actor, "delete_doc_policy", "document_policy", rule_id, {})
    return {"deleted": True, "rule_id": rule_id}


@app.put("/api/rules/scoring")
def update_scoring_config(request: Request, payload: Dict[str, Any]) -> Dict[str, Any]:
    actor = _require_permission(request, "can_edit_rules", "modify scoring or confidence limits")
    cfg, _ = _ctx()
    merged = dict(cfg.scoring_config)
    for section in ("batch_status_policy", "batch_score_formula", "supplier_score_formula", "extraction_thresholds", "evaluation"):
        if section in payload and isinstance(payload[section], dict):
            existing = dict(merged.get(section, {}))
            existing.update(payload[section])
            merged[section] = existing

    # Regenerate human-readable formula strings transparently
    bf = merged.get("batch_score_formula", {})
    bp = bf.get("penalties", {})
    bf["formula_text"] = (
        f"max(0, {bf.get('base_score', 100)} - {bp.get('critical_fail', 25)}*critical_fail "
        f"- {bp.get('major_fail', 12)}*major_fail - {bp.get('minor_fail', 5)}*minor_fail "
        f"- {bp.get('missing', 15)}*missing - {bp.get('review', 8)}*review)"
    )
    sf = merged.get("supplier_score_formula", {})
    sf["formula_text"] = (
        f"max(0, {sf.get('base_score', 100)} - {sf.get('fail_weight_per_batch', 25)}*(fail_count/batches) "
        f"- {sf.get('missing_weight_per_batch', 15)}*(missing_count/batches) "
        f"- {sf.get('review_weight_per_batch', 8)}*(review_count/batches) "
        f"- {sf.get('repeat_category_penalty', 10)}*repeat_failure_categories_count)"
    )
    save_scoring_config(merged)
    _log_action(actor, "update_scoring", "scoring_config", "scoring_config.yaml", {"sections": list(payload.keys())})
    return {"saved": True, "scoring_config": merged}


# ---------------- Wastage & Financial Loss Impact Engine ----------------
_WASTAGE_RATES_PATH = RUNTIME_CONFIG_DIR / "wastage_rates.json"
_WASTAGE_RATES_FALLBACK = CONFIG_DIR / "wastage_rates.json"

DEFAULT_WASTAGE_RATES: Dict[str, Dict[str, Any]] = {
    "Fresh Whole Milk": {"default_qty": 1000, "unit": "L", "rate_inr": 56},
    "Toned Milk": {"default_qty": 1000, "unit": "L", "rate_inr": 48},
    "Full Cream Milk": {"default_qty": 1000, "unit": "L", "rate_inr": 64},
    "Buffalo Milk": {"default_qty": 800, "unit": "L", "rate_inr": 72},
    "Curd / Set Dahi": {"default_qty": 500, "unit": "kg", "rate_inr": 70},
    "Paneer": {"default_qty": 250, "unit": "kg", "rate_inr": 380},
    "Butter": {"default_qty": 200, "unit": "kg", "rate_inr": 520},
    "Ghee": {"default_qty": 150, "unit": "kg", "rate_inr": 650},
    "_default": {"default_qty": 500, "unit": "L", "rate_inr": 55},
}


def _load_wastage_rates() -> Dict[str, Dict[str, Any]]:
    rates = {k: dict(v) for k, v in DEFAULT_WASTAGE_RATES.items()}
    read_path = _WASTAGE_RATES_PATH if _WASTAGE_RATES_PATH.exists() else _WASTAGE_RATES_FALLBACK
    if read_path.exists():
        try:
            saved = json.loads(read_path.read_text(encoding="utf-8"))
            if isinstance(saved, dict):
                for k, v in saved.items():
                    if isinstance(v, dict) and "rate_inr" in v and "default_qty" in v:
                        rates[k] = {
                            "default_qty": max(0.0, float(v["default_qty"])),
                            "unit": str(v.get("unit") or "L").strip() or "L",
                            "rate_inr": max(0.0, float(v["rate_inr"])),
                        }
        except Exception:
            pass
    return rates


def _save_wastage_rates(rates: Dict[str, Dict[str, Any]]) -> None:
    _WASTAGE_RATES_PATH.parent.mkdir(parents=True, exist_ok=True)
    _WASTAGE_RATES_PATH.write_text(json.dumps(rates, indent=2), encoding="utf-8")


def _extract_batch_qty(batch_id: str, recs: List[Dict[str, Any]]) -> Optional[tuple]:
    """Return (qty, unit) if an extracted document explicitly stated batch quantity/volume."""
    import re as _re

    for r in recs:
        if r.get("batch_id") != batch_id:
            continue
        p = str(r.get("parameter") or "").lower()
        if any(k in p for k in ("qty", "quantity", "volume", "batch_size", "weight", "net_wt")):
            raw = str(r.get("normalized_value") or r.get("raw_value") or "")
            m = _re.search(r"(\d[\d,]*(?:\.\d+)?)\s*(l|ltr|litre|litres|liter|liters|kg|kgs|g|gm|ml)?", raw, _re.I)
            if m:
                val = float(m.group(1).replace(",", ""))
                u_raw = (m.group(2) or r.get("unit") or "").lower()
                if u_raw in ("l", "ltr", "litre", "litres", "liter", "liters"):
                    return (val, "L")
                if u_raw in ("kg", "kgs"):
                    return (val, "kg")
                if u_raw in ("ml",):
                    return (round(val / 1000.0, 2), "L")
                if u_raw in ("g", "gm"):
                    return (round(val / 1000.0, 2), "kg")
                if val > 0:
                    return (val, "L")
    return None


@app.get("/api/wastage")
def get_wastage_summary(
    product: Optional[str] = Query(None),
    month: Optional[str] = Query(None),
    supplier_id: Optional[str] = Query(None),
) -> Dict[str, Any]:
    """Compute wasted / rejected stock (FAIL) and on-hold / at-risk stock (INCOMPLETE)
    overall, per batch, per supplier, per product, and per supplier x product."""
    _, db = _ctx()
    rates = _load_wastage_rates()
    all_batches = db.get_batches()
    recs = db.get_extracted_records()
    all_findings = db.get_findings()
    findings_by_batch: Dict[str, List[Dict[str, Any]]] = {}
    for f in all_findings:
        if f.get("batch_id") and f.get("status") in ("FAIL", "MISSING"):
            findings_by_batch.setdefault(f["batch_id"], []).append(f)

    def _short_rule_label(f: Dict[str, Any]) -> str:
        rid = str(f.get("rule_id") or "")
        rn = str(f.get("rule_name") or "").replace("Required ", "").replace(" Percentage", "").replace(" Limit", "")
        if f.get("status") == "MISSING":
            return f"Missing {rn.replace(' & Sanitation Log', ' Log').replace(' Temperature Log', ' Log')}"
        if rid == "LAB-001":
            return "Antibiotic +"
        if rid == "LAB-002":
            return "Adulteration +"
        if rid == "CLD-001":
            return "Cold temp high"
        if rid == "CLD-002":
            return "Cold alarm"
        if rid == "COL-001":
            return "Recept. temp"
        if rid == "CLN-001":
            return "CIP incomplete"
        if rid == "LAB-006":
            return "High bacteria"
        if rid == "LAB-008":
            return "High coliform"
        if rid.startswith("LAB-003"):
            return "Low fat %"
        if rid.startswith("LAB-004"):
            return "Low SNF %"
        if rid.startswith("LAB-005"):
            return "pH out of range"
        if rid == "LAB-007":
            return "High acidity"
        if rid.startswith("SUP-"):
            return "Expired cert"
        if rid.startswith("LAB-009"):
            return "Moisture high"
        if rid.startswith("LAB-010"):
            return "High FFA"
        return rn[:20]

    def _batch_short_reason(bid: str) -> str:
        items = findings_by_batch.get(bid, [])
        if not items:
            return ""
        items_sorted = sorted(items, key=lambda x: (0 if x.get("rule_id") in ("LAB-001", "LAB-002") else 1, 0 if x.get("severity") == "critical" else 1, 0 if x.get("status") == "FAIL" else 1))
        labels = list(dict.fromkeys(_short_rule_label(x) for x in items_sorted))
        if len(labels) <= 2:
            return " · ".join(labels)
        return f"{labels[0]} · {labels[1]} +{len(labels) - 2}"

    batches = [
        b for b in all_batches
        if (not product or b.get("product") == product)
        and (not month or (b.get("received_at") or "")[:7] == month)
        and (not supplier_id or b.get("supplier_id") == supplier_id)
    ]

    by_batch: Dict[str, Dict[str, Any]] = {}
    sup_map: Dict[str, Dict[str, Any]] = {}
    prod_map: Dict[str, Dict[str, Any]] = {}
    sp_map: Dict[str, Dict[str, Any]] = {}

    total_wasted_val = 0.0
    total_hold_val = 0.0
    total_clean_val = 0.0
    total_wasted_l = 0.0
    total_wasted_kg = 0.0
    total_hold_l = 0.0
    total_hold_kg = 0.0
    total_l = 0.0
    total_kg = 0.0
    wasted_batches = 0
    hold_batches = 0
    clean_batches = 0
    any_estimated = False

    for b in batches:
        bid = b["batch_id"]
        prod = b.get("product") or "Other"
        sid = b.get("supplier_id") or "UNLINKED"
        sname = b.get("supplier_name") or sid
        st = b.get("audit_status") or "PASS"
        spec = rates.get(prod) or rates.get("_default") or {"default_qty": 500, "unit": "L", "rate_inr": 55}

        extracted = _extract_batch_qty(bid, recs)
        if extracted:
            qty, unit = extracted
            is_est = False
        else:
            qty, unit = float(spec["default_qty"]), str(spec["unit"])
            is_est = True
            any_estimated = True

        rate_inr = float(spec["rate_inr"])
        batch_val = round(qty * rate_inr, 2)
        wasted_val = batch_val if st == "FAIL" else 0.0
        hold_val = batch_val if st == "INCOMPLETE" else 0.0
        clean_val = batch_val if st == "PASS" else 0.0
        short_reason = _batch_short_reason(bid) if st in ("FAIL", "INCOMPLETE") else ""
        batch_reasons = list(dict.fromkeys(_short_rule_label(x) for x in findings_by_batch.get(bid, []))) if st in ("FAIL", "INCOMPLETE") else []

        by_batch[bid] = {
            "batch_id": bid,
            "product": prod,
            "supplier_id": sid,
            "supplier_name": sname,
            "status": st,
            "quantity": qty,
            "unit": unit,
            "rate_inr": rate_inr,
            "batch_value_inr": batch_val,
            "wasted_value_inr": wasted_val,
            "hold_value_inr": hold_val,
            "clean_value_inr": clean_val,
            "short_reason": short_reason,
            "is_estimated": is_est,
        }

        total_wasted_val += wasted_val
        total_hold_val += hold_val
        total_clean_val += clean_val
        if unit == "kg":
            total_kg += qty
        else:
            total_l += qty
        if st == "FAIL":
            wasted_batches += 1
            if unit == "kg":
                total_wasted_kg += qty
            else:
                total_wasted_l += qty
        elif st == "INCOMPLETE":
            hold_batches += 1
            if unit == "kg":
                total_hold_kg += qty
            else:
                total_hold_l += qty
        else:
            clean_batches += 1

        # Supplier aggregation
        s_row = sup_map.setdefault(
            sid,
            {
                "supplier_id": sid,
                "supplier_name": sname,
                "batches_total": 0,
                "wasted_batches": 0,
                "hold_batches": 0,
                "wasted_value_inr": 0.0,
                "hold_value_inr": 0.0,
                "clean_value_inr": 0.0,
                "total_value_inr": 0.0,
                "wasted_liters": 0.0,
                "wasted_kg": 0.0,
                "hold_liters": 0.0,
                "hold_kg": 0.0,
                "products_wasted": {},
                "_reasons": [],
            },
        )
        s_row["batches_total"] += 1
        s_row["total_value_inr"] += batch_val
        s_row["wasted_value_inr"] += wasted_val
        s_row["hold_value_inr"] += hold_val
        s_row["clean_value_inr"] += clean_val
        if st == "FAIL":
            s_row["wasted_batches"] += 1
            if unit == "kg":
                s_row["wasted_kg"] += qty
            else:
                s_row["wasted_liters"] += qty
            pw = s_row["products_wasted"].setdefault(prod, {"qty": 0.0, "unit": unit, "value_inr": 0.0, "batches": 0, "_reasons": []})
            pw["qty"] += qty
            pw["value_inr"] += wasted_val
            pw["batches"] += 1
            pw["_reasons"].extend(batch_reasons)
            s_row["_reasons"].extend(batch_reasons)
        elif st == "INCOMPLETE":
            s_row["hold_batches"] += 1
            if unit == "kg":
                s_row["hold_kg"] += qty
            else:
                s_row["hold_liters"] += qty
            s_row["_reasons"].extend(batch_reasons)

        # Product aggregation
        p_row = prod_map.setdefault(
            prod,
            {
                "product": prod,
                "unit": unit,
                "rate_inr": rate_inr,
                "batches_total": 0,
                "total_qty": 0.0,
                "wasted_batches": 0,
                "hold_batches": 0,
                "wasted_qty": 0.0,
                "hold_qty": 0.0,
                "wasted_value_inr": 0.0,
                "hold_value_inr": 0.0,
                "clean_value_inr": 0.0,
                "total_value_inr": 0.0,
                "suppliers_wasted": {},
                "_reasons": [],
            },
        )
        p_row["batches_total"] += 1
        p_row["total_qty"] += qty
        p_row["total_value_inr"] += batch_val
        p_row["wasted_value_inr"] += wasted_val
        p_row["hold_value_inr"] += hold_val
        p_row["clean_value_inr"] += clean_val
        if st == "FAIL":
            p_row["wasted_batches"] += 1
            p_row["wasted_qty"] += qty
            p_row["suppliers_wasted"][sid] = p_row["suppliers_wasted"].get(sid, 0.0) + qty
            p_row["_reasons"].extend(batch_reasons)
        elif st == "INCOMPLETE":
            p_row["hold_batches"] += 1
            p_row["hold_qty"] += qty
            p_row["_reasons"].extend(batch_reasons)

        # Supplier × Product matrix
        sp_key = f"{sid}||{prod}"
        sp_row = sp_map.setdefault(
            sp_key,
            {
                "supplier_id": sid,
                "supplier_name": sname,
                "product": prod,
                "unit": unit,
                "batches_total": 0,
                "wasted_batches": 0,
                "hold_batches": 0,
                "wasted_qty": 0.0,
                "hold_qty": 0.0,
                "wasted_value_inr": 0.0,
                "hold_value_inr": 0.0,
                "_reasons": [],
            },
        )
        sp_row["batches_total"] += 1
        if st == "FAIL":
            sp_row["wasted_batches"] += 1
            sp_row["wasted_qty"] += qty
            sp_row["wasted_value_inr"] += wasted_val
            sp_row["_reasons"].extend(batch_reasons)
        elif st == "INCOMPLETE":
            sp_row["hold_batches"] += 1
            sp_row["hold_qty"] += qty
            sp_row["hold_value_inr"] += hold_val
            sp_row["_reasons"].extend(batch_reasons)

    def _top_reason_str(rlist: List[str], limit: int = 2) -> str:
        uniq = list(dict.fromkeys(rlist))
        if not uniq:
            return ""
        if len(uniq) <= limit:
            return " · ".join(uniq)
        return f"{' · '.join(uniq[:limit])} +{len(uniq) - limit}"

    total_val = total_wasted_val + total_hold_val + total_clean_val
    total_batch_cnt = max(1, len(batches))
    by_supplier = []
    for s in sup_map.values():
        s["waste_share_pct"] = round((s["wasted_batches"] / wasted_batches * 100.0) if wasted_batches > 0 else 0.0, 1)
        s["loss_rate_pct"] = round((s["wasted_batches"] / s["batches_total"] * 100.0) if s["batches_total"] > 0 else 0.0, 1)
        s["short_reason"] = _top_reason_str(s.pop("_reasons", []))
        for pv in s["products_wasted"].values():
            pv["short_reason"] = _top_reason_str(pv.pop("_reasons", []))
        top_p = max(s["products_wasted"].items(), key=lambda x: x[1]["qty"])[0] if s["products_wasted"] else ""
        s["top_wasted_product"] = top_p
        by_supplier.append(s)
    by_supplier.sort(key=lambda x: (-(x["wasted_liters"] + x["wasted_kg"]), -x["wasted_batches"], -(x["hold_liters"] + x["hold_kg"]), x["supplier_id"]))

    by_product = []
    for p in prod_map.values():
        p["waste_share_pct"] = round((p["wasted_qty"] / p["total_qty"] * 100.0) if p["total_qty"] > 0 else 0.0, 1)
        p["loss_rate_pct"] = round((p["wasted_batches"] / p["batches_total"] * 100.0) if p["batches_total"] > 0 else 0.0, 1)
        p["short_reason"] = _top_reason_str(p.pop("_reasons", []))
        worst_s = max(p["suppliers_wasted"].items(), key=lambda x: x[1])[0] if p["suppliers_wasted"] else ""
        p["worst_supplier_id"] = worst_s
        by_product.append(p)
    by_product.sort(key=lambda x: (-x["wasted_qty"], -x["hold_qty"], x["product"]))

    by_supplier_product = []
    for x in sp_map.values():
        if x["wasted_qty"] > 0 or x["hold_qty"] > 0:
            x["short_reason"] = _top_reason_str(x.pop("_reasons", []))
            by_supplier_product.append(x)
    by_supplier_product.sort(key=lambda x: (-x["wasted_qty"], -x["hold_qty"], x["supplier_id"]))

    return {
        "totals": {
            "total_batches": len(batches),
            "wasted_batches": wasted_batches,
            "hold_batches": hold_batches,
            "clean_batches": clean_batches,
            "total_wasted_value_inr": round(total_wasted_val, 2),
            "total_hold_value_inr": round(total_hold_val, 2),
            "total_clean_value_inr": round(total_clean_val, 2),
            "total_audited_value_inr": round(total_val, 2),
            "total_liters": round(total_l, 2),
            "total_kg": round(total_kg, 2),
            "total_wasted_liters": round(total_wasted_l, 2),
            "total_wasted_kg": round(total_wasted_kg, 2),
            "total_hold_liters": round(total_hold_l, 2),
            "total_hold_kg": round(total_hold_kg, 2),
            "wastage_pct": round((wasted_batches / total_batch_cnt * 100.0) if batches else 0.0, 1),
            "hold_pct": round((hold_batches / total_batch_cnt * 100.0) if batches else 0.0, 1),
        },
        "is_estimated": any_estimated,
        "rates": rates,
        "by_batch": by_batch,
        "by_supplier": by_supplier,
        "by_product": by_product,
        "by_supplier_product": by_supplier_product,
    }


@app.put("/api/wastage/rates")
def update_wastage_rates(request: Request, payload: Dict[str, Any]) -> Dict[str, Any]:
    actor = _require_permission(request, "can_edit_rules", "update wastage batch sizes and unit rates")
    rates = _load_wastage_rates()
    incoming = payload.get("rates") if isinstance(payload.get("rates"), dict) else payload
    updated_keys = []
    for prod, cfg_item in incoming.items():
        if not isinstance(cfg_item, dict):
            continue
        try:
            qty = max(0.0, float(cfg_item.get("default_qty", rates.get(prod, {}).get("default_qty", 500))))
            rate = max(0.0, float(cfg_item.get("rate_inr", rates.get(prod, {}).get("rate_inr", 55))))
            unit = str(cfg_item.get("unit") or rates.get(prod, {}).get("unit") or "L").strip() or "L"
            rates[str(prod)] = {"default_qty": qty, "unit": unit, "rate_inr": rate}
            updated_keys.append(str(prod))
        except (TypeError, ValueError):
            raise HTTPException(status_code=400, detail=f"Invalid rate values for '{prod}'.")
    _save_wastage_rates(rates)
    _log_action(actor, "update_wastage_rates", "wastage_rates", "wastage_rates.json", {"products": updated_keys})
    return {"saved": True, "rates": rates}


