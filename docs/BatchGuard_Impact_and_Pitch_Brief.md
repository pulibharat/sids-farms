# BatchGuard — Project Impact, Before vs. After & Pitch Brief

> **BatchGuard** turns scattered dairy quality PDFs, scanned lab reports, Excel sheets, and operational logs into audit-ready pass/fail proof and **Keep / Watch / Stop** supplier decisions — in seconds, **100% offline**.

**Project:** Problem 3 — Batch Quality-Document Audit (Prototype for Sid's Farm)  
**Rules Version:** `0.1.0-synthetic` (`is_verified: false` — illustrative placeholder limits)  
**Date:** December 2026

---

## 1. Key Proof Points (Verified on Synthetic Benchmark)

- **100.0% Extraction Accuracy** — `48 / 48` values extracted accurately against manually keyed ground truth
- **100.0% Planted-Defect Recall** — `19 / 19` deliberate violations & missing logs caught (`0.0%` false alarms)
- **100.0% Batch Status Accuracy** — `7 / 7` benchmark batches classified accurately (`PASS` / `FAIL` / `INCOMPLETE`)
- **~6.3 sec Processing Time** — Full audit for 36 mixed files *(~14 sec for 18-batch `Oct–Dec 2026` PDF with 36 lab tests + 9 ops checks each)*
- **₹0 API Cost / 100% Offline** — Local OCR, SQLite & ReportLab; zero cloud data leakage
- **14 / 14 Passing Automated Tests** — Core extraction, linking, rules, missing-doc, and report generation tests

*Disclaimer: Benchmark numbers come from our 36-file synthetic ground-truth pack using illustrative rules (not real Sid's Farm data). Real limits and time/cost savings must be validated via a company pilot. BatchGuard supports — never replaces — lab testing, regulatory interpretation, or human batch release approval.*

---

## 2. Before Software vs. After Software

| Parameter | Before Software (Manual) | After Software (BatchGuard — Built & Tested) |
|---|---|---|
| **Time** | Up to 80 min per batch for manual lab-report verification & approval *(illustrative estimate)* | **~6.3 sec for 36 mixed files (7 batches)** on synthetic benchmark *(~14 sec for 18-batch, 36-test/batch PDF)*; human QA sign-off retained |
| **Daily Capacity** | ~8 batches per person per day *(illustrative scenario)* | Processes combined multi-batch PDFs, Excel sheets, scans & logs automatically in bulk, freeing QA for flagged exceptions |
| **Cost & Effort** | High staff time on file chasing, data entry & manual cross-checking | Reduced repetitive labour; **₹0 external API cost** (100% offline open-source stack) |
| **Accuracy & Consistency** | Manual fatigue risks missed limits or missing logs until an auditor asks | **100% extraction accuracy (48/48)**, **100% recall (19/19)**, **0% false alarms** on benchmark |
| **Rules & Thresholds** | Hard to maintain consistently across multiple dairy products | **Zero hard-coded limits** — live **Rules & Limits** YAML studio (`Milk`, `Curd`, `Ghee`, `Butter`, `Paneer`) + one-click re-audit |
| **Data Organisation** | Scattered PDFs, scans, Excel logs, cleaning & cold-storage sheets | **Auto-split & centralised** by product and supplier (`SUP-A`, `SUP-B`, `SUP-C`); originals preserved unchanged via **SHA-256 hash** |
| **Data Retrieval & Root Cause** | Manual folder search to find why a batch failed or repeated | **`Ctrl+K` search**, **Quick Pulse** green/red tiles, **Product Analysis** matrix, **View Proof** preview, and offline **Ask AI** chatbot |
| **Supplier Decisions** | Repeat offenders noticed late via spreadsheets | Flagship **`Decisions` (`KEEP` / `WATCH` / `STOP`)** engine with repeat timelines, root causes, proofs & volume-shift advice |
| **Audit Prep & Governance** | Manual folder assembly; no unified sign-off history | **One-click PDF & CSV reports**, real **role-based login** (`QA Manager`, `Procurement`, `External Auditor`) & **immutable Audit Log** |

---

## 3. Impact Created So Far (Built & Working Today)

### A. Food Safety & Quality Impact
- Automatically catches antibiotic/adulteration positives, Fat/SNF/pH/acidity/SPC/coliform failures, cold-storage excursions (`> 4°C`), incomplete CIP sanitation logs, and expired supplier certificates.
- Never silently auto-passes: missing logs, unlinked files, low-confidence OCR scans, and supplier ID conflicts are flagged explicitly.
- Covers **8 dairy products** (`Fresh Whole Milk`, `Toned Milk`, `Full Cream Milk`, `Buffalo Milk`, `Curd / Set Dahi`, `Ghee`, `Butter`, `Paneer`) via configurable YAML rules.

### B. Procurement & Decision Impact
- Dedicated **`Decisions` (`KEEP` / `WATCH` / `STOP`)** engine separates recurring offenders (`STOP`), conditional suppliers (`WATCH`), and approved leaders (`KEEP`).
- Shows **"Did it happen previously?"** chronological timelines (e.g., `BG-2026-702 → BG-2026-704 → BG-2026-904`) and recommends shifting intake from halted suppliers to the healthiest approved supplier.
- Verified on the **18-batch `Oct–Dec 2026` mixed PDF**: `SUP-B` flagged **`STOP`** (`0%` clean, `4/4` failed, `24` proofs), `SUP-C` flagged **`WATCH`** (`66.7%` clean, `7` proofs), `SUP-A` flagged **`KEEP`** (`100%` clean, `8/8` passed).

### C. Audit Readiness & Security Impact
- Every finding traces to exact **filename, page / line / Excel cell, and confidence score**, with an interactive **View Proof** modal.
- One-click **PDF & CSV exports** per batch, per supplier, and consolidated findings ledger.
- Real **PBKDF2-SHA256 login authentication** enforcing strict permissions on backend routes (`401` unauthenticated, `403` wrong role) plus an **immutable append-only Audit Log** (CSV exportable) recording every sign-in, upload, rule edit, and approval/waiver.
- Tested on a **real 2-page scanned Sid's Farm CoA (`batch1.pdf`)** in addition to the 36-file and 18-batch synthetic packs.

---

## 4. Who Benefits (Persona Impact)

| Role | Before BatchGuard | With BatchGuard (Today) |
|---|---|---|
| **QA Manager** | Manually keys values from PDFs/scans/Excel; chases missing logs | Uploads mixed batches together, focuses only on flagged issues, edits live limits, signs off with full audit trail |
| **Procurement Manager** | Discovers repeat bad suppliers late in spreadsheets | Gets **`STOP` / `WATCH` / `KEEP`** verdicts, repeat history & proof PDFs to share with suppliers |
| **External Auditor** | Waits days while staff assemble folders manually | Uses **read-only login**, inspects exact proof sources, downloads PDF/CSV reports, and verifies the **immutable Audit Log** |

---

## 5. Future Impact & Roadmap (Phase 2 → Production Scale)

| Planned Capability | Expected Business & Operational Impact |
|---|---|
| **Sid's Farm Official Rules Pilot** | Replace `0.1.0-synthetic` placeholders with verified QA limits & measure real plant time/cost savings |
| **Excel / CSV Rule Import + Version Diff** | QA uploads existing rule sheets and previews how many batches flip `PASS ↔ FAIL` before publishing |
| **Auto-Ingestion (Email / Drive / IoT)** | Lab PDFs and chiller logs flow in automatically — zero manual file upload |
| **Proactive Alerts & CAPA Tracking** | Instant WhatsApp / email alerts on critical failures + corrective-action due-date tracking |
| **Certificate Expiry Countdown (30/15/7 days)** | Prevents expired-certificate issues before milk trucks dispatch |
| **Cumulative Cold-Chain Exposure** | Measures total **minutes above 4°C** (not just peak temperature) to catch chronic chiller faults |
| **Auditor `.zip` Evidence Packet** | One-click download containing batch PDF + CSV + all original source files + SHA-256 manifest |
| **OCR Bounding-Box Highlighting** | Highlights the exact value directly on scanned lab sheet previews |
| **Multi-Plant Persistent Deployment** | Production PostgreSQL database (demo auto-reset disabled) spanning multiple plants & collection centres |

---

## 6. Closing 10-Second Pitch Line

> *"BatchGuard doesn't just digitise paperwork — it **protects food safety**, catches **100% of planted defects with exact proof**, tells procurement **which supplier to keep and which to stop**, and cuts audit prep from manual hours to **seconds**, completely offline."*
