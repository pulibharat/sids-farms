# BatchGuard — Expanded Batch Quality-Document Audit Platform

BatchGuard is a local, evidence-traceable quality-document auditing prototype built in Python and Streamlit. It ingests mixed dairy quality documents (text PDFs, scanned/image-only PDFs, PNG/JPG scans, and Excel workbooks), extracts structured data with source locations and confidence scores, links evidence to batches and suppliers, validates against **configurable YAML quality rules**, and generates audit-ready **PDF/CSV reports** plus **supplier scorecards**.

> **Honesty & Safety Disclaimer**  
> All bundled quality thresholds, required-document policies, supplier names, and sample files are **illustrative synthetic demo placeholders** — they are **not** confirmed Sid's Farm limits, official regulatory determinations, or real operational data. BatchGuard supports quality review and audit preparation only; it does **not** replace laboratory testing, regulatory interpretation by qualified staff, or human batch release approval.

---

## Key Capabilities

- **Mixed-Format Ingestion & Immutable Archiving**: Supports native PDFs (`pdfplumber`), scanned PDFs and image files (`rapidocr-onnxruntime` OCR with optional `pytesseract` fallback), Excel `.xlsx`/`.xls` (`openpyxl`/`xlrd`), `.csv`, and `.zip` folder bundles. Original files are copied unchanged and SHA-256 hashed in `data/processed/<audit_id>/originals/`.
- **Evidence-First Extraction**: Preserves raw extracted text alongside normalized values, units, extraction confidence, and exact source locations (e.g., `page 1 / table 2 / row 3`, `page 1 / OCR line 6`, `ColdLog!B13`).
- **Explicit-ID Batch & Supplier Matching**: Links documents using explicit Batch IDs first. Detects supplier ID contradictions across documents (`LNK-001`), never silently links by filename alone, and routes ambiguous/unlinked/unparsed files to the human-review queue (`LNK-002`).
- **Configurable Rules Engine (Zero Hard-Coded Limits)**: All thresholds, required documents, status policies, and scoring formulas live in:
  - `config/quality_rules.yaml`
  - `config/document_requirements.yaml`
  - `config/scoring_config.yaml`
- **No Silent Passes**: Missing required documents produce `MISSING`; low-confidence or unparseable extractions produce `REVIEW` — uncertainty is never converted into `PASS`.
- **Supplier Scorecards & Repeat Failures**: Transparent, configurable scoring formula displayed in the UI and reports. Highlights repeat failure categories across multiple batches without blaming suppliers for unlinked or low-confidence documents.
- **Audit-Ready Exports**: Generates traceable PDF (ReportLab) and CSV reports per batch and per supplier, including document inventory, SHA-256 prefixes, rule versions, expected vs. found values, source locations, confidence scores, and review notes.
- **Works Completely Locally Without an API Key**: Zero LLM/cloud API keys required.

---

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Generate Synthetic Demo Dataset (Optional — also available in the UI)
```bash
python -m src.generate_synthetic
```
Creates **36 clearly labeled synthetic files** across **7 dairy batches** (`BG-2026-001` to `BG-2026-007`) and **3 synthetic suppliers** (`SUP-A`, `SUP-B`, `SUP-C`), plus `data/synthetic/ground_truth.json`.

### 3. Run the BatchGuard Website (One Command)
```bash
python run.py
```
Opens the FastAPI + HTML/CSS/JS web application at **http://localhost:8000** (100% offline, zero Node.js build step required).

*(Optional legacy Streamlit dashboard: `python run.py --streamlit`.)*

### 4. Run Automated Tests & Ground-Truth Evaluation
```bash
pytest -v
python -m src.evaluation
```

---

## Project Structure

```text
c:\ps3\
├── config/
│   ├── quality_rules.yaml           # Versioned synthetic limit rules (no hard-coded limits)
│   ├── document_requirements.yaml   # Required document policies & integrity rule IDs
│   └── scoring_config.yaml          # Status policy, scoring formulas, OCR thresholds, eval settings
├── data/
│   ├── incoming/                    # Optional staging folder
│   ├── processed/                   # Immutable originals + SHA-256 preserved per audit run
│   ├── reports/                     # Exported PDF / CSV reports
│   ├── synthetic/                   # Generated 36-file demo dataset + ground_truth.json
│   └── database/                    # SQLite persistence (batchguard.sqlite)
├── src/
│   ├── models.py                    # Pydantic entities & enums
│   ├── config_loader.py             # YAML configuration loader
│   ├── db.py                        # SQLite schema & repository layer
│   ├── normalize.py                 # Parameter, value, unit, date, ID & product normalization
│   ├── ocr_extract.py               # RapidOCR (ONNX) + optional pytesseract fallback
│   ├── pdf_extract.py               # Native pdfplumber extraction + automatic OCR for scans
│   ├── excel_extract.py             # openpyxl / xlrd / CSV with worksheet & cell coordinates
│   ├── ingestion.py                 # Hashing, archiving, doc-type detection & extraction
│   ├── matching.py                  # Explicit-ID linking, conflict detection, review routing
│   ├── rules_engine.py              # Deterministic rules & batch status/score evaluation
│   ├── supplier_scorecard.py        # Repeat-failure detection & configurable scorecard formula
│   ├── audit.py                     # End-to-end audit session orchestrator
│   ├── report.py                    # Traceable PDF (ReportLab) & CSV report generators
│   ├── generate_synthetic.py        # 36-file synthetic demo generator + answer key
│   ├── evaluation.py                # Accuracy, recall, precision, confusion matrix & time benchmark
│   └── app.py                       # Multi-view Streamlit dashboard with role switcher
├── tests/
│   ├── test_extraction.py
│   ├── test_matching.py
│   ├── test_rules.py
│   ├── test_missing_documents.py
│   ├── test_reports.py
│   └── test_evaluation.py
├── requirements.txt
├── run.py
└── README.md
```

---

## Demo Walkthrough (Matches Build Brief Section 15)

1. Launch `python run.py` and open **Upload & Audit**.
2. Click **Load & Audit Synthetic Demo Dataset** (or upload your own mixed PDF/image/Excel/zip files).
3. Review the **Document Inventory** showing detected types, extraction methods (`native_pdf`, `ocr_pdf`, `rapidocr`, `openpyxl`), confidence scores, and SHA-256 hashes — including `corrupt_attachment.pdf` (`unparsed`) and `loose_supplier_certificate_unlinked.pdf` (`unlinked`).
4. Open **Batch Overview** and inspect:
   - **`BG-2026-001`** (Clean `PASS`) — all 5 required documents and checks pass with evidence links.
   - **`BG-2026-002`** (Clean OCR `PASS`) — lab report extracted via OCR from PNG scan.
   - **`BG-2026-003`** (Critical `FAIL`) — positive antibiotic residue (`page 1 / table 2`) and cold-storage excursion `8.6 C` (`ColdLog!B13`).
   - **`BG-2026-004`** (Repeat `FAIL`) — second cold-storage excursion for `SUP-B` (`7.4 C` at `ColdLog!B12`).
   - **`BG-2026-005`** (`INCOMPLETE`) — missing cleaning & cold-storage logs flagged `MISSING`, never `PASS`.
   - **`BG-2026-006`** (Scanned PDF + Conflict `FAIL`) — supplier ID mismatch (`SUP-A` vs `SUP-C`) flagged as `LNK-001`.
   - **`BG-2026-007`** (`FAIL`) — incomplete cleaning log and expired supplier certificate (`SUP-001` / `SUP-002`).
5. Click **Source Evidence Preview** inside **Batch Detail** to view the actual PDF page image, scanned image, or Excel sheet with the offending cell highlighted in red.
6. Visit **Exception Queue** to filter non-pass items and save human-review notes/decisions.
7. Visit **Supplier Scorecards** to view the transparent scoring formula, repeat-failure alerts (`SUP-B`), and download PDF/CSV scorecards.
8. Visit **Audit Reports** to generate downloadable batch & supplier PDF/CSV reports.
9. Visit **Rules & Data Status** to verify every active rule version and synthetic/verified flag.
10. Visit **Evaluation & Metrics** and run the ground-truth benchmark to inspect extraction accuracy, defect recall, precision, batch confusion matrix, and automated vs. manual prep time.

---

## Limitations & Next Steps

- **Synthetic Rules Only**: Replace `config/quality_rules.yaml` and `config/document_requirements.yaml` with approved QA specifications from Sid's Farm (and set `is_verified: true`) before operational use.
- **No Built-In Auth**: The sidebar Role View switcher (`Quality Manager`, `Procurement Manager`, `External Auditor`) is a prototype UX aid, not a security/authentication boundary.
- **Manual Time Baseline**: The 4.5 min/document manual comparison figure in `config/scoring_config.yaml` is an illustrative assumption; replace it with an observed stopwatch benchmark with QA staff.
- **OCR Limits**: RapidOCR performs strongly on clean printed scans and scanned PDFs; heavily degraded handwriting or skewed low-DPI photos are intentionally routed to `REVIEW` for human inspection.
- **Optional LLM/Vision Hook**: Core extraction and deterministic pass/fail validation run fully offline without an API key. Irregular multi-column layouts can optionally be extended with a schema-validated vision/LLM parser behind explicit confidence gating.

