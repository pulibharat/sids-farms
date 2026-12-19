"""SQLite persistence layer for BatchGuard."""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.config_loader import DEFAULT_DB_PATH
from src.models import (
    AuditRun,
    Batch,
    DocumentRecord,
    ExtractedRecord,
    Finding,
    QualityRule,
    Supplier,
    SupplierMetric,
)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS suppliers (
    supplier_id TEXT PRIMARY KEY,
    supplier_name TEXT NOT NULL,
    source_centre TEXT,
    contact_info TEXT,
    reference_code TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS batches (
    batch_id TEXT PRIMARY KEY,
    batch_no TEXT NOT NULL,
    supplier_id TEXT,
    product TEXT NOT NULL,
    received_at TEXT,
    audit_status TEXT NOT NULL,
    score REAL NOT NULL DEFAULT 0,
    source_folder TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id)
);

CREATE TABLE IF NOT EXISTS documents (
    document_id TEXT PRIMARY KEY,
    batch_id TEXT,
    supplier_id TEXT,
    document_type TEXT NOT NULL,
    original_filename TEXT NOT NULL,
    stored_path TEXT NOT NULL,
    file_hash TEXT NOT NULL,
    file_ext TEXT,
    page_count INTEGER DEFAULT 1,
    sheet_names TEXT,
    uploaded_at TEXT NOT NULL,
    extraction_status TEXT NOT NULL,
    linkage_status TEXT NOT NULL,
    extraction_method TEXT,
    avg_confidence REAL DEFAULT 0,
    raw_text_preview TEXT,
    notes TEXT,
    FOREIGN KEY (batch_id) REFERENCES batches(batch_id),
    FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id)
);

CREATE TABLE IF NOT EXISTS extracted_records (
    record_id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    batch_id TEXT,
    supplier_id TEXT,
    field_name TEXT NOT NULL,
    parameter TEXT NOT NULL,
    raw_value TEXT,
    normalized_value TEXT,
    numeric_value REAL,
    unit TEXT,
    event_datetime TEXT,
    confidence REAL DEFAULT 1.0,
    parse_status TEXT NOT NULL,
    source_location TEXT,
    FOREIGN KEY (document_id) REFERENCES documents(document_id)
);

CREATE TABLE IF NOT EXISTS quality_rules (
    rule_id TEXT PRIMARY KEY,
    rule_name TEXT NOT NULL,
    category TEXT,
    document_type TEXT NOT NULL,
    parameter TEXT NOT NULL,
    operator TEXT NOT NULL,
    limit_value TEXT,
    min_value REAL,
    max_value REAL,
    allowed_values TEXT,
    unit TEXT,
    required INTEGER DEFAULT 1,
    severity TEXT NOT NULL,
    product_applicability TEXT,
    supplier_applicability TEXT,
    effective_date TEXT,
    rule_source TEXT,
    rule_version TEXT,
    is_verified INTEGER DEFAULT 0,
    description TEXT
);

CREATE TABLE IF NOT EXISTS findings (
    finding_id TEXT PRIMARY KEY,
    audit_id TEXT NOT NULL,
    batch_id TEXT,
    supplier_id TEXT,
    rule_id TEXT NOT NULL,
    rule_name TEXT NOT NULL,
    rule_version TEXT,
    category TEXT,
    severity TEXT NOT NULL,
    status TEXT NOT NULL,
    expected TEXT,
    found TEXT,
    unit TEXT,
    message TEXT,
    document_id TEXT,
    source_filename TEXT,
    source_location TEXT,
    confidence REAL,
    review_status TEXT DEFAULT 'not_required',
    review_notes TEXT DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_runs (
    audit_id TEXT PRIMARY KEY,
    input_set TEXT NOT NULL,
    started_at TEXT NOT NULL,
    completed_at TEXT NOT NULL,
    rules_version TEXT NOT NULL,
    totals_json TEXT NOT NULL,
    overall_status TEXT NOT NULL,
    report_path TEXT,
    elapsed_seconds REAL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS supplier_metrics (
    supplier_id TEXT PRIMARY KEY,
    supplier_name TEXT NOT NULL,
    source_centre TEXT,
    batches_audited INTEGER DEFAULT 0,
    batches_passed INTEGER DEFAULT 0,
    batches_failed INTEGER DEFAULT 0,
    batches_incomplete INTEGER DEFAULT 0,
    pass_count INTEGER DEFAULT 0,
    fail_count INTEGER DEFAULT 0,
    missing_count INTEGER DEFAULT 0,
    review_count INTEGER DEFAULT 0,
    pass_rate REAL DEFAULT 0,
    score REAL DEFAULT 100,
    repeat_failure_categories TEXT,
    last_audited_at TEXT
);

CREATE TABLE IF NOT EXISTS users (
    username TEXT PRIMARY KEY,
    display_name TEXT NOT NULL,
    role TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY,
    username TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (username) REFERENCES users(username)
);

CREATE TABLE IF NOT EXISTS activity_log (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    username TEXT NOT NULL,
    role TEXT NOT NULL,
    action TEXT NOT NULL,
    target_type TEXT,
    target_id TEXT,
    details_json TEXT
);

CREATE INDEX IF NOT EXISTS idx_docs_batch ON documents(batch_id);
CREATE INDEX IF NOT EXISTS idx_records_batch ON extracted_records(batch_id);
CREATE INDEX IF NOT EXISTS idx_records_doc ON extracted_records(document_id);
CREATE INDEX IF NOT EXISTS idx_findings_batch ON findings(batch_id);
CREATE INDEX IF NOT EXISTS idx_findings_audit ON findings(audit_id);
CREATE INDEX IF NOT EXISTS idx_findings_status ON findings(status);
CREATE INDEX IF NOT EXISTS idx_activity_ts ON activity_log(timestamp);
"""


def _hash_password(password: str, salt: Optional[str] = None) -> str:
    salt_hex = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_hex.encode("utf-8"), 100_000)
    return f"pbkdf2_sha256${salt_hex}${dk.hex()}"


def _verify_password(password: str, stored: str) -> bool:
    try:
        _, salt_hex, expected_hex = stored.split("$", 2)
        actual = _hash_password(password, salt=salt_hex).split("$", 2)[2]
        return hmac.compare_digest(actual, expected_hex)
    except Exception:
        return False


_INITIALIZED_DBS: set[str] = set()


class Database:
    """Thin SQLite repository wrapper for BatchGuard."""

    def __init__(self, db_path: Path | str | None = None) -> None:
        self.db_path = Path(db_path) if db_path else DEFAULT_DB_PATH
        key = str(self.db_path.resolve())
        if key not in _INITIALIZED_DBS or not self.db_path.exists():
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            self.init_schema()
            _INITIALIZED_DBS.add(key)

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(SCHEMA_SQL)
            cnt = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            if cnt == 0:
                now = datetime.now(timezone.utc).isoformat()
                demo_users = [
                    ("qa_admin", "QA Manager (Demo)", "quality", _hash_password("qa123"), now),
                    ("procurement", "Procurement Manager (Demo)", "procurement", _hash_password("proc123"), now),
                    ("auditor", "External Auditor (Demo)", "auditor", _hash_password("audit123"), now),
                ]
                conn.executemany(
                    "INSERT INTO users (username, display_name, role, password_hash, created_at) VALUES (?, ?, ?, ?, ?)",
                    demo_users,
                )

    # ---------------- Auth & Immutable Activity Log ----------------
    def verify_user(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        uname = (username or "").strip().lower()
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE lower(username) = ?", (uname,)).fetchone()
            if not row or not _verify_password(password or "", row["password_hash"]):
                return None
            return {
                "username": row["username"],
                "display_name": row["display_name"],
                "role": row["role"],
                "created_at": row["created_at"],
            }

    def create_user(self, username: str, display_name: str, role: str, password: str) -> Dict[str, Any]:
        uname = (username or "").strip().lower()
        now = datetime.now(timezone.utc).isoformat()
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO users (username, display_name, role, password_hash, created_at) VALUES (?, ?, ?, ?, ?)",
                (uname, display_name.strip() or uname, role, _hash_password(password), now),
            )
        return {"username": uname, "display_name": display_name.strip() or uname, "role": role, "created_at": now}

    def list_users(self) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT username, display_name, role, created_at FROM users ORDER BY role, username"
            ).fetchall()
            return self._rows_to_dicts(rows)

    def create_session(self, username: str) -> str:
        token = secrets.token_urlsafe(32)
        now = datetime.now(timezone.utc).isoformat()
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO sessions (token, username, created_at) VALUES (?, ?, ?)",
                (token, username, now),
            )
        return token

    def get_session_user(self, token: str) -> Optional[Dict[str, Any]]:
        if not token:
            return None
        with self.connect() as conn:
            row = conn.execute(
                """
                SELECT u.username, u.display_name, u.role, u.created_at
                FROM sessions s
                JOIN users u ON s.username = u.username
                WHERE s.token = ?
                """,
                (token,),
            ).fetchone()
            return dict(row) if row else None

    def delete_session(self, token: str) -> None:
        if not token:
            return
        with self.connect() as conn:
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))

    def append_activity(
        self,
        username: str,
        role: str,
        action: str,
        target_type: str = "",
        target_id: str = "",
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Append an immutable entry to the audit-user activity log."""
        now = datetime.now(timezone.utc).isoformat()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO activity_log (timestamp, username, role, action, target_type, target_id, details_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (now, username, role, action, target_type, target_id, json.dumps(details or {})),
            )

    def get_activity_log(
        self,
        limit: int = 200,
        username: Optional[str] = None,
        action: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        clauses = []
        params: List[Any] = []
        if username:
            clauses.append("lower(username) = ?")
            params.append(username.strip().lower())
        if action:
            clauses.append("action = ?")
            params.append(action.strip())
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(max(1, min(1000, int(limit))))
        with self.connect() as conn:
            rows = self._rows_to_dicts(
                conn.execute(
                    f"SELECT * FROM activity_log {where} ORDER BY log_id DESC LIMIT ?",
                    params,
                ).fetchall()
            )
            for r in rows:
                r["details"] = json.loads(r["details_json"]) if r.get("details_json") else {}
            return rows

    def clear_all_data(self) -> None:
        """Reset all operational tables (useful for clean demo reloads/tests)."""
        tables = [
            "findings",
            "extracted_records",
            "documents",
            "batches",
            "suppliers",
            "audit_runs",
            "supplier_metrics",
        ]
        with self.connect() as conn:
            for tbl in tables:
                conn.execute(f"DELETE FROM {tbl}")

    # ---------------- Upserts ----------------
    def upsert_rules(self, rules: List[QualityRule]) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM quality_rules")
            conn.executemany(
                """
                INSERT INTO quality_rules (
                    rule_id, rule_name, category, document_type, parameter, operator,
                    limit_value, min_value, max_value, allowed_values, unit, required,
                    severity, product_applicability, supplier_applicability,
                    effective_date, rule_source, rule_version, is_verified, description
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        r.rule_id,
                        r.rule_name,
                        r.category,
                        r.document_type,
                        r.parameter,
                        r.operator,
                        json.dumps(r.limit_value) if r.limit_value is not None else None,
                        r.min_value,
                        r.max_value,
                        json.dumps(r.allowed_values),
                        r.unit,
                        1 if r.required else 0,
                        r.severity.value,
                        json.dumps(r.product_applicability),
                        json.dumps(r.supplier_applicability),
                        r.effective_date,
                        r.rule_source,
                        r.rule_version,
                        1 if r.is_verified else 0,
                        r.description,
                    )
                    for r in rules
                ],
            )

    def upsert_supplier(self, s: Supplier) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO suppliers (supplier_id, supplier_name, source_centre, contact_info, reference_code, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(supplier_id) DO UPDATE SET
                    supplier_name=COALESCE(NULLIF(excluded.supplier_name, ''), suppliers.supplier_name),
                    source_centre=COALESCE(excluded.source_centre, suppliers.source_centre)
                """,
                (s.supplier_id, s.supplier_name, s.source_centre, s.contact_info, s.reference_code, s.created_at),
            )

    def upsert_batch(self, b: Batch) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO batches (
                    batch_id, batch_no, supplier_id, product, received_at,
                    audit_status, score, source_folder, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(batch_id) DO UPDATE SET
                    supplier_id=COALESCE(excluded.supplier_id, batches.supplier_id),
                    product=excluded.product,
                    received_at=COALESCE(excluded.received_at, batches.received_at),
                    audit_status=excluded.audit_status,
                    score=excluded.score,
                    source_folder=COALESCE(excluded.source_folder, batches.source_folder),
                    updated_at=excluded.updated_at
                """,
                (
                    b.batch_id,
                    b.batch_no,
                    b.supplier_id,
                    b.product,
                    b.received_at,
                    b.audit_status.value if hasattr(b.audit_status, "value") else str(b.audit_status),
                    b.score,
                    b.source_folder,
                    b.created_at,
                    b.updated_at,
                ),
            )

    def upsert_document(self, d: DocumentRecord) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO documents (
                    document_id, batch_id, supplier_id, document_type, original_filename,
                    stored_path, file_hash, file_ext, page_count, sheet_names, uploaded_at,
                    extraction_status, linkage_status, extraction_method, avg_confidence,
                    raw_text_preview, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(document_id) DO UPDATE SET
                    batch_id=excluded.batch_id,
                    supplier_id=excluded.supplier_id,
                    document_type=excluded.document_type,
                    extraction_status=excluded.extraction_status,
                    linkage_status=excluded.linkage_status,
                    avg_confidence=excluded.avg_confidence,
                    notes=excluded.notes
                """,
                (
                    d.document_id,
                    d.batch_id,
                    d.supplier_id,
                    d.document_type.value if hasattr(d.document_type, "value") else str(d.document_type),
                    d.original_filename,
                    d.stored_path,
                    d.file_hash,
                    d.file_ext,
                    d.page_count,
                    json.dumps(d.sheet_names),
                    d.uploaded_at,
                    d.extraction_status.value if hasattr(d.extraction_status, "value") else str(d.extraction_status),
                    d.linkage_status,
                    d.extraction_method,
                    d.avg_confidence,
                    d.raw_text_preview[:4000],
                    d.notes,
                ),
            )

    def insert_extracted_records(self, records: List[ExtractedRecord]) -> None:
        if not records:
            return
        with self.connect() as conn:
            conn.executemany(
                """
                INSERT OR REPLACE INTO extracted_records (
                    record_id, document_id, batch_id, supplier_id, field_name, parameter,
                    raw_value, normalized_value, numeric_value, unit, event_datetime,
                    confidence, parse_status, source_location
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        r.record_id,
                        r.document_id,
                        r.batch_id,
                        r.supplier_id,
                        r.field_name,
                        r.parameter,
                        r.raw_value,
                        r.normalized_value,
                        r.numeric_value,
                        r.unit,
                        r.event_datetime,
                        r.confidence,
                        r.parse_status,
                        r.source_location,
                    )
                    for r in records
                ],
            )

    def replace_findings_for_audit(self, audit_id: str, findings: List[Finding]) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM findings WHERE audit_id = ?", (audit_id,))
            conn.executemany(
                """
                INSERT INTO findings (
                    finding_id, audit_id, batch_id, supplier_id, rule_id, rule_name,
                    rule_version, category, severity, status, expected, found, unit,
                    message, document_id, source_filename, source_location, confidence,
                    review_status, review_notes, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        f.finding_id,
                        f.audit_id,
                        f.batch_id,
                        f.supplier_id,
                        f.rule_id,
                        f.rule_name,
                        f.rule_version,
                        f.category,
                        f.severity.value if hasattr(f.severity, "value") else str(f.severity),
                        f.status.value if hasattr(f.status, "value") else str(f.status),
                        f.expected,
                        f.found,
                        f.unit,
                        f.message,
                        f.document_id,
                        f.source_filename,
                        f.source_location,
                        f.confidence,
                        f.review_status.value if hasattr(f.review_status, "value") else str(f.review_status),
                        f.review_notes,
                        f.created_at,
                    )
                    for f in findings
                ],
            )

    def insert_audit_run(self, run: AuditRun) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO audit_runs (
                    audit_id, input_set, started_at, completed_at, rules_version,
                    totals_json, overall_status, report_path, elapsed_seconds
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run.audit_id,
                    run.input_set,
                    run.started_at,
                    run.completed_at,
                    run.rules_version,
                    json.dumps(run.totals),
                    run.overall_status,
                    run.report_path,
                    run.elapsed_seconds,
                ),
            )

    def replace_supplier_metrics(self, metrics: List[SupplierMetric]) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM supplier_metrics")
            conn.executemany(
                """
                INSERT INTO supplier_metrics (
                    supplier_id, supplier_name, source_centre, batches_audited,
                    batches_passed, batches_failed, batches_incomplete,
                    pass_count, fail_count, missing_count, review_count,
                    pass_rate, score, repeat_failure_categories, last_audited_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        m.supplier_id,
                        m.supplier_name,
                        m.source_centre,
                        m.batches_audited,
                        m.batches_passed,
                        m.batches_failed,
                        m.batches_incomplete,
                        m.pass_count,
                        m.fail_count,
                        m.missing_count,
                        m.review_count,
                        m.pass_rate,
                        m.score,
                        json.dumps(m.repeat_failure_categories),
                        m.last_audited_at,
                    )
                    for m in metrics
                ],
            )

    def update_finding_review(self, finding_id: str, review_status: str, review_notes: str) -> None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE findings SET review_status = ?, review_notes = ? WHERE finding_id = ?",
                (review_status, review_notes, finding_id),
            )

    # ---------------- Queries ----------------
    def _rows_to_dicts(self, rows: List[sqlite3.Row]) -> List[Dict[str, Any]]:
        return [dict(r) for r in rows]

    def get_suppliers(self) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            return self._rows_to_dicts(
                conn.execute("SELECT * FROM suppliers ORDER BY supplier_id").fetchall()
            )

    def get_batches(self) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            return self._rows_to_dicts(
                conn.execute(
                    """
                    SELECT b.*, s.supplier_name, s.source_centre
                    FROM batches b
                    LEFT JOIN suppliers s ON b.supplier_id = s.supplier_id
                    ORDER BY b.received_at DESC, b.batch_id
                    """
                ).fetchall()
            )

    def get_batch(self, batch_id: str) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            row = conn.execute(
                """
                SELECT b.*, s.supplier_name, s.source_centre
                FROM batches b
                LEFT JOIN suppliers s ON b.supplier_id = s.supplier_id
                WHERE b.batch_id = ?
                """,
                (batch_id,),
            ).fetchone()
            return dict(row) if row else None

    def get_documents(self, batch_id: Optional[str] = None) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            if batch_id:
                rows = conn.execute(
                    "SELECT * FROM documents WHERE batch_id = ? ORDER BY document_type, original_filename",
                    (batch_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM documents ORDER BY uploaded_at DESC, original_filename"
                ).fetchall()
            out = self._rows_to_dicts(rows)
            for d in out:
                d["sheet_names"] = json.loads(d["sheet_names"]) if d.get("sheet_names") else []
            return out

    def get_document(self, document_id: str) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM documents WHERE document_id = ?", (document_id,)).fetchone()
            if not row:
                return None
            d = dict(row)
            d["sheet_names"] = json.loads(d["sheet_names"]) if d.get("sheet_names") else []
            return d

    def get_extracted_records(
        self, batch_id: Optional[str] = None, document_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            if document_id:
                rows = conn.execute(
                    "SELECT * FROM extracted_records WHERE document_id = ? ORDER BY source_location, parameter",
                    (document_id,),
                ).fetchall()
            elif batch_id:
                rows = conn.execute(
                    """
                    SELECT er.*, d.original_filename, d.document_type
                    FROM extracted_records er
                    JOIN documents d ON er.document_id = d.document_id
                    WHERE er.batch_id = ?
                    ORDER BY d.document_type, er.source_location
                    """,
                    (batch_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT er.*, d.original_filename, d.document_type
                    FROM extracted_records er
                    JOIN documents d ON er.document_id = d.document_id
                    ORDER BY er.document_id, er.source_location
                    """
                ).fetchall()
            return self._rows_to_dicts(rows)

    def get_findings(
        self,
        batch_id: Optional[str] = None,
        supplier_id: Optional[str] = None,
        audit_id: Optional[str] = None,
        statuses: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        clauses = []
        params: List[Any] = []
        if batch_id:
            clauses.append("batch_id = ?")
            params.append(batch_id)
        if supplier_id:
            clauses.append("supplier_id = ?")
            params.append(supplier_id)
        if audit_id:
            clauses.append("audit_id = ?")
            params.append(audit_id)
        if statuses:
            placeholders = ",".join("?" for _ in statuses)
            clauses.append(f"status IN ({placeholders})")
            params.extend(statuses)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self.connect() as conn:
            rows = conn.execute(
                f"""
                SELECT * FROM findings {where}
                ORDER BY
                    CASE status WHEN 'FAIL' THEN 1 WHEN 'MISSING' THEN 2 WHEN 'REVIEW' THEN 3 ELSE 4 END,
                    CASE severity WHEN 'critical' THEN 1 WHEN 'major' THEN 2 ELSE 3 END,
                    batch_id, rule_id
                """,
                params,
            ).fetchall()
            return self._rows_to_dicts(rows)

    def get_audit_runs(self) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = self._rows_to_dicts(
                conn.execute("SELECT * FROM audit_runs ORDER BY started_at DESC").fetchall()
            )
            for r in rows:
                r["totals"] = json.loads(r["totals_json"]) if r.get("totals_json") else {}
            return rows

    def get_latest_audit_run(self) -> Optional[Dict[str, Any]]:
        runs = self.get_audit_runs()
        return runs[0] if runs else None

    def get_supplier_metrics(self) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = self._rows_to_dicts(
                conn.execute("SELECT * FROM supplier_metrics ORDER BY score ASC, supplier_id").fetchall()
            )
            for r in rows:
                r["repeat_failure_categories"] = (
                    json.loads(r["repeat_failure_categories"])
                    if r.get("repeat_failure_categories")
                    else []
                )
            return rows

