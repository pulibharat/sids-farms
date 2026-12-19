"""Pydantic data models for BatchGuard entities and configurations."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class DocumentType(str, Enum):
    LAB_REPORT = "lab_report"
    COLLECTION_READING = "collection_reading"
    CLEANING_LOG = "cleaning_log"
    COLD_STORAGE_LOG = "cold_storage_log"
    SUPPLIER_DOC = "supplier_doc"
    UNKNOWN = "unknown"


DOCUMENT_TYPE_LABELS: Dict[str, str] = {
    "lab_report": "Laboratory Report",
    "collection_reading": "Collection-Centre Readings",
    "cleaning_log": "Cleaning & Sanitation Log",
    "cold_storage_log": "Cold-Storage Log",
    "supplier_doc": "Supplier / Source Document",
    "unknown": "Unknown / Unclassified",
}


class ExtractionStatus(str, Enum):
    PROCESSED = "processed"
    PARTIALLY_PROCESSED = "partially_processed"
    UNPARSED = "unparsed"
    UNLINKED = "unlinked"


class FindingStatus(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    MISSING = "MISSING"
    REVIEW = "REVIEW"


class BatchStatus(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    INCOMPLETE = "INCOMPLETE"
    REVIEW = "REVIEW"


class Severity(str, Enum):
    CRITICAL = "critical"
    MAJOR = "major"
    MINOR = "minor"


class ReviewStatus(str, Enum):
    OPEN = "open"
    CONFIRMED = "confirmed"
    RESOLVED = "resolved"
    WAIVED = "waived"
    NOT_REQUIRED = "not_required"


class Supplier(BaseModel):
    supplier_id: str
    supplier_name: str
    source_centre: Optional[str] = None
    contact_info: Optional[str] = None
    reference_code: Optional[str] = None
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class Batch(BaseModel):
    batch_id: str
    batch_no: str
    supplier_id: Optional[str] = None
    product: str = "Fresh Whole Milk"
    received_at: Optional[str] = None
    audit_status: BatchStatus = BatchStatus.INCOMPLETE
    score: float = 0.0
    source_folder: Optional[str] = None
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class DocumentRecord(BaseModel):
    document_id: str
    batch_id: Optional[str] = None
    supplier_id: Optional[str] = None
    document_type: DocumentType = DocumentType.UNKNOWN
    original_filename: str
    stored_path: str
    file_hash: str
    file_ext: str = ""
    page_count: int = 1
    sheet_names: List[str] = Field(default_factory=list)
    uploaded_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    extraction_status: ExtractionStatus = ExtractionStatus.UNPARSED
    linkage_status: str = "unlinked"
    extraction_method: str = "none"
    avg_confidence: float = 0.0
    raw_text_preview: str = ""
    notes: str = ""


class ExtractedRecord(BaseModel):
    record_id: str
    document_id: str
    batch_id: Optional[str] = None
    supplier_id: Optional[str] = None
    field_name: str
    parameter: str
    raw_value: str
    normalized_value: str
    numeric_value: Optional[float] = None
    unit: Optional[str] = None
    event_datetime: Optional[str] = None
    confidence: float = 1.0
    parse_status: str = "parsed"
    source_location: str = ""


class QualityRule(BaseModel):
    rule_id: str
    rule_name: str
    category: str = "General"
    document_type: str
    parameter: str
    operator: str
    limit_value: Optional[Any] = None
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    allowed_values: List[str] = Field(default_factory=list)
    unit: str = ""
    required: bool = True
    severity: Severity = Severity.MAJOR
    product_applicability: List[str] = Field(default_factory=lambda: ["*"])
    supplier_applicability: List[str] = Field(default_factory=lambda: ["*"])
    effective_date: str = "2026-01-01"
    rule_source: str = "Synthetic Demo Placeholder"
    rule_version: str = "0.1.0-synthetic"
    is_verified: bool = False
    description: str = ""

    def expected_display(self) -> str:
        unit_suffix = f" {self.unit}" if self.unit and self.unit not in ("qualitative", "status", "text", "date") else ""
        if self.operator == "min":
            return f">= {self.min_value}{unit_suffix}"
        if self.operator == "max":
            return f"<= {self.max_value}{unit_suffix}"
        if self.operator == "range":
            return f"[{self.min_value}, {self.max_value}]{unit_suffix}"
        if self.operator == "eq":
            return f"== {self.limit_value}{unit_suffix}"
        if self.operator == "in":
            return "in {" + ", ".join(self.allowed_values) + "}"
        if self.operator == "not_empty":
            return "Non-empty value present"
        if self.operator == "date_not_before_batch":
            return "Date >= batch received date"
        return f"{self.operator} {self.limit_value or ''}".strip()


class RequiredDocRule(BaseModel):
    rule_id: str
    document_type: str
    rule_name: str
    category: str = "Missing Evidence"
    severity: Severity = Severity.CRITICAL
    required: bool = True
    product_applicability: List[str] = Field(default_factory=lambda: ["*"])
    supplier_applicability: List[str] = Field(default_factory=lambda: ["*"])
    description: str = ""


class Finding(BaseModel):
    finding_id: str
    audit_id: str
    batch_id: Optional[str] = None
    supplier_id: Optional[str] = None
    rule_id: str
    rule_name: str
    rule_version: str = "0.1.0-synthetic"
    category: str = "General"
    severity: Severity = Severity.MAJOR
    status: FindingStatus
    expected: str = ""
    found: str = ""
    unit: str = ""
    message: str = ""
    document_id: Optional[str] = None
    source_filename: Optional[str] = None
    source_location: Optional[str] = None
    confidence: Optional[float] = None
    review_status: ReviewStatus = ReviewStatus.NOT_REQUIRED
    review_notes: str = ""
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class AuditRun(BaseModel):
    audit_id: str
    input_set: str
    started_at: str
    completed_at: str
    rules_version: str
    totals: Dict[str, int] = Field(default_factory=dict)
    overall_status: str = "INCOMPLETE"
    report_path: Optional[str] = None
    elapsed_seconds: float = 0.0


class SupplierMetric(BaseModel):
    supplier_id: str
    supplier_name: str
    source_centre: Optional[str] = None
    batches_audited: int = 0
    batches_passed: int = 0
    batches_failed: int = 0
    batches_incomplete: int = 0
    pass_count: int = 0
    fail_count: int = 0
    missing_count: int = 0
    review_count: int = 0
    pass_rate: float = 0.0
    score: float = 100.0
    repeat_failure_categories: List[Dict[str, Any]] = Field(default_factory=list)
    last_audited_at: Optional[str] = None

