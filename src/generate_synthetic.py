"""Generate 34+ clearly labeled synthetic dairy quality documents and ground-truth answer key.

ALL data, supplier names, thresholds, and test results generated here are SYNTHETIC
for prototype demonstration and evaluation ONLY — never real Sid's Farm records.
"""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

import openpyxl
from openpyxl.styles import Font, PatternFill
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas as pdf_canvas
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from src.config_loader import SYNTHETIC_DIR

FILES_DIR = SYNTHETIC_DIR / "files"
GT_PATH = SYNTHETIC_DIR / "ground_truth.json"

SYNTH_BANNER = "SYNTHETIC DEMO RECORD — NOT REAL SID'S FARM DATA"


def _load_font(size: int = 20):
    candidates = [
        r"C:\Windows\Fonts\consola.ttf",
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\DejaVuSans.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def _write_pdf_doc(
    out_path: Path,
    title: str,
    meta_pairs: List[Tuple[str, str]],
    table_headers: List[str],
    table_rows: List[List[str]],
    footer_note: str = "",
) -> None:
    """Create a clean native text/table PDF using ReportLab."""
    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(str(out_path), pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=15 * mm, bottomMargin=15 * mm)
    story = []
    story.append(Paragraph(f"<font color='#B45309' size='8'><b>{SYNTH_BANNER}</b></font>", styles["Normal"]))
    story.append(Spacer(1, 3))
    story.append(Paragraph(f"<b>{title}</b>", styles["Title"]))
    story.append(Spacer(1, 6))

    meta_tbl = Table([[k, v] for k, v in meta_pairs], colWidths=[58 * mm, 118 * mm])
    meta_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9.5),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(meta_tbl)
    story.append(Spacer(1, 10))

    if table_rows:
        n_cols = len(table_headers)
        col_w = [176 * mm / n_cols] * n_cols
        data = [table_headers] + table_rows
        tbl = Table(data, colWidths=col_w)
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#16324F")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9.5),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(tbl)

    if footer_note:
        story.append(Spacer(1, 10))
        story.append(Paragraph(footer_note, styles["Normal"]))
    doc.build(story)


def _render_scan_image(
    title: str,
    lines: List[str],
    size: Tuple[int, int] = (1240, 1500),
    blur_radius: float = 0.0,
) -> Image.Image:
    """Create a realistic crisp or degraded scanned document image."""
    bg_color = (248, 246, 240) if blur_radius > 0 else (255, 255, 255)
    img = Image.new("RGB", size, bg_color)
    draw = ImageDraw.Draw(img)
    f_banner = _load_font(22)
    f_title = _load_font(36)
    f_body = _load_font(28)

    y = 55
    draw.text((70, y), SYNTH_BANNER, fill=(180, 83, 9), font=f_banner)
    y += 45
    draw.text((70, y), title, fill=(22, 50, 79), font=f_title)
    y += 65
    draw.line([(70, y), (size[0] - 70, y)], fill=(120, 130, 145), width=3)
    y += 40

    for line in lines:
        draw.text((70, y), line, fill=(30, 35, 42), font=f_body)
        y += 58

    if blur_radius > 0:
        img = img.filter(ImageFilter.GaussianBlur(radius=blur_radius))
    return img


def _write_scanned_pdf(out_path: Path, title: str, lines: List[str], blur_radius: float = 0.0) -> None:
    """Embed a rasterized scan inside a PDF (no embedded text layer -> triggers OCR!)."""
    img = _render_scan_image(title, lines, blur_radius=blur_radius)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    c = pdf_canvas.Canvas(str(out_path), pagesize=A4)
    w, h = A4
    c.drawImage(ImageReader(buf), 0, 0, width=w, height=h)
    c.showPage()
    c.save()


def _write_collection_excel(
    out_path: Path,
    batch_id: str,
    supplier_id: str,
    supplier_name: str,
    product: str,
    date_str: str,
    temp_c: float,
    fat_pct: float,
    snf_pct: float,
    clr: float,
    acceptance: str,
) -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "CollectionSummary"
    hdr_fill = PatternFill(start_color="16324F", end_color="16324F", fill_type="solid")
    ws["A1"] = SYNTH_BANNER
    ws["A1"].font = Font(color="B45309", bold=True, size=9)
    meta = [
        ("Document Type", "Collection-Centre Readings"),
        ("Batch ID", batch_id),
        ("Supplier ID", supplier_id),
        ("Supplier Name", supplier_name),
        ("Product", product),
        ("Collection Date", date_str),
        ("Reception Temp", temp_c),
        ("Fat %", fat_pct),
        ("SNF %", snf_pct),
        ("CLR", clr),
        ("Acceptance Status", acceptance),
    ]
    for r_idx, (k, v) in enumerate(meta, start=3):
        ws.cell(row=r_idx, column=1, value=k).font = Font(bold=True)
        ws.cell(row=r_idx, column=2, value=v)
    ws.cell(row=9, column=3, value="C")
    ws.cell(row=10, column=3, value="%")
    ws.cell(row=11, column=3, value="%")

    ws2 = wb.create_sheet("SamplingNotes")
    ws2["A1"] = "Note"
    ws2["A1"].fill = hdr_fill
    ws2["A1"].font = Font(color="FFFFFF", bold=True)
    ws2["A2"] = f"Synthetic collection reading sheet for {batch_id}."
    wb.save(str(out_path))


def _write_cold_storage_excel(
    out_path: Path,
    batch_id: str,
    supplier_id: str,
    supplier_name: str,
    product: str,
    date_str: str,
    storage_unit: str,
    readings: List[Tuple[str, float, str]],
) -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "ColdLog"
    hdr_fill = PatternFill(start_color="16324F", end_color="16324F", fill_type="solid")
    ws["A1"] = SYNTH_BANNER
    ws["A1"].font = Font(color="B45309", bold=True, size=9)
    ws["A2"] = "Document Type"
    ws["B2"] = "Cold-Storage Log"
    ws["A3"] = "Batch ID"
    ws["B3"] = batch_id
    ws["A4"] = "Supplier ID"
    ws["B4"] = supplier_id
    ws["A5"] = "Supplier Name"
    ws["B5"] = supplier_name
    ws["A6"] = "Product"
    ws["B6"] = product
    ws["A7"] = "Storage Unit"
    ws["B7"] = storage_unit
    ws["A8"] = "Date"
    ws["B8"] = date_str

    headers = ["Timestamp", "Storage Temp", "Unit", "Alarm Status"]
    for c_idx, h in enumerate(headers, start=1):
        cell = ws.cell(row=10, column=c_idx, value=h)
        cell.fill = hdr_fill
        cell.font = Font(color="FFFFFF", bold=True)

    for i, (ts, temp_val, alarm) in enumerate(readings, start=11):
        ws.cell(row=i, column=1, value=ts)
        ws.cell(row=i, column=2, value=temp_val)
        ws.cell(row=i, column=3, value="C")
        ws.cell(row=i, column=4, value=alarm)

    wb.save(str(out_path))


def _write_lab_pdf(
    out_path: Path,
    batch_id: str,
    supplier_id: str,
    supplier_name: str,
    product: str,
    date_str: str,
    antibiotic: str,
    adulteration: str,
    fat: float,
    snf: float,
    ph: float,
    spc: int,
    acidity: float,
    coliform: int,
) -> None:
    _write_pdf_doc(
        out_path,
        title="Laboratory Quality Test Report",
        meta_pairs=[
            ("Batch ID", batch_id),
            ("Supplier ID", supplier_id),
            ("Supplier Name", supplier_name),
            ("Product", product),
            ("Test Date", date_str),
            ("Laboratory", "Synthetic Central QA Lab"),
            ("Analyst", "Demo Analyst A"),
        ],
        table_headers=["Test Name", "Result", "Unit", "Illustrative Spec"],
        table_rows=[
            ["Antibiotic Residue", antibiotic, "qualitative", "Negative"],
            ["Adulteration Screen", adulteration, "qualitative", "Negative"],
            ["Fat %", str(fat), "%", "Product-specific min"],
            ["SNF %", str(snf), "%", "Product-specific min"],
            ["pH", str(ph), "pH", "6.5 - 6.8 (Milk) / 4.1 - 4.7 (Curd)"],
            ["Total Bacterial Count", f"{spc:,}", "CFU/mL", "<= 200,000"],
            ["Titratable Acidity", str(acidity), "%LA", "0.12 - 0.18"],
            ["Coliform Count", str(coliform), "CFU/mL", "<= 10"],
        ],
        footer_note="Illustrative synthetic lab report generated by BatchGuard.",
    )


def _write_cleaning_pdf(
    out_path: Path,
    batch_id: str,
    supplier_id: str,
    supplier_name: str,
    product: str,
    date_str: str,
    facility: str,
    cleaning_status: str,
    operator: str,
) -> None:
    _write_pdf_doc(
        out_path,
        title="Cleaning & Sanitation (CIP) Log",
        meta_pairs=[
            ("Batch ID", batch_id),
            ("Supplier ID", supplier_id),
            ("Supplier Name", supplier_name),
            ("Product", product),
            ("Cleaning Date", date_str),
            ("Facility / Equipment", facility),
            ("Cleaning Status", cleaning_status),
            ("Operator Sign-off", operator),
        ],
        table_headers=["Checklist Item", "Status", "Notes"],
        table_rows=[
            ["Pre-rinse Cycle", cleaning_status, "Synthetic checklist entry"],
            ["Alkali Wash", cleaning_status, "Synthetic checklist entry"],
            ["Sanitizer Rinse", cleaning_status, "Synthetic checklist entry"],
        ],
    )


def _write_supplier_pdf(
    out_path: Path,
    batch_id: str,
    supplier_id: str,
    supplier_name: str,
    product: str,
    date_str: str,
    valid_until: str,
    cert_status: str,
    cert_no: str,
) -> None:
    _write_pdf_doc(
        out_path,
        title="Supplier Certificate & Source Dispatch Document",
        meta_pairs=[
            ("Batch ID", batch_id),
            ("Supplier ID", supplier_id),
            ("Supplier Name", supplier_name),
            ("Product", product),
            ("Dispatch Date", date_str),
            ("Certificate No", cert_no),
            ("Valid Until", valid_until),
            ("Certificate Status", cert_status),
        ],
        table_headers=["Field", "Value", "Reference"],
        table_rows=[
            ["Certificate Status", cert_status, cert_no],
            ["Valid Until", valid_until, "Synthetic Demo Registry"],
        ],
    )


def generate_synthetic_dataset(force: bool = True) -> Dict[str, Any]:
    """Create 34 synthetic mixed-format files and ground_truth.json answer key."""
    if FILES_DIR.exists() and not force and GT_PATH.exists():
        return json.loads(GT_PATH.read_text(encoding="utf-8"))

    FILES_DIR.mkdir(parents=True, exist_ok=True)
    # Remove stale files inside files dir
    for old in FILES_DIR.glob("*"):
        if old.is_file():
            old.unlink()

    gt_docs: List[Dict[str, Any]] = []
    gt_batches: Dict[str, Dict[str, Any]] = {}
    planted_defects: List[Dict[str, Any]] = []

    def add_clean_hours(date_str: str, base_t: float = 3.2):
        return [
            (f"{date_str} 06:00", base_t, "Normal"),
            (f"{date_str} 08:00", round(base_t + 0.2, 1), "Normal"),
            (f"{date_str} 10:00", round(base_t + 0.4, 1), "Normal"),
            (f"{date_str} 12:00", round(base_t + 0.3, 1), "Normal"),
        ]

    # ---------------- Batch 1: BG-2026-001 (SUP-A, Fresh Whole Milk) — CLEAN PASS ----------------
    b1, s1, sn1, p1, d1 = "BG-2026-001", "SUP-A", "Green Valley Collection Centre (SYNTHETIC)", "Fresh Whole Milk", "2026-11-10"
    _write_lab_pdf(FILES_DIR / "BG-2026-001_lab_report.pdf", b1, s1, sn1, p1, d1, "Negative", "Negative", 3.9, 8.7, 6.65, 85000, 0.14, 2)
    _write_collection_excel(FILES_DIR / "BG-2026-001_collection_readings.xlsx", b1, s1, sn1, p1, d1, 3.8, 3.9, 8.7, 28.5, "Accepted")
    _write_cleaning_pdf(FILES_DIR / "BG-2026-001_cleaning_log.pdf", b1, s1, sn1, p1, d1, "CIP Line-1 / Tank-A", "Completed", "R. Sharma (Synth)")
    _write_cold_storage_excel(FILES_DIR / "BG-2026-001_cold_storage_log.xlsx", b1, s1, sn1, p1, d1, "ColdRoom-1", add_clean_hours(d1, 3.1))
    _write_supplier_pdf(FILES_DIR / "BG-2026-001_supplier_cert.pdf", b1, s1, sn1, p1, d1, "2027-06-30", "Valid", "CERT-SYN-1001")
    gt_batches[b1] = {"supplier_id": s1, "product": p1, "expected_status": "PASS", "scenario": "clean_pass"}
    gt_docs.extend([
        {"filename": "BG-2026-001_lab_report.pdf", "batch_id": b1, "supplier_id": s1, "doc_type": "lab_report", "fields": {"fat_pct": 3.9, "snf_pct": 8.7, "ph": 6.65, "antibiotic_residue": "Negative", "total_bacterial_count": 85000}, "source_hint": "page 1 / table 2"},
        {"filename": "BG-2026-001_collection_readings.xlsx", "batch_id": b1, "supplier_id": s1, "doc_type": "collection_reading", "fields": {"collection_temp_c": 3.8, "acceptance_status": "Accepted"}, "source_hint": "CollectionSummary!B9"},
        {"filename": "BG-2026-001_cleaning_log.pdf", "batch_id": b1, "supplier_id": s1, "doc_type": "cleaning_log", "fields": {"cleaning_status": "Completed"}, "source_hint": "page 1 / table 1"},
        {"filename": "BG-2026-001_cold_storage_log.xlsx", "batch_id": b1, "supplier_id": s1, "doc_type": "cold_storage_log", "fields": {"storage_temp_c": 3.5, "alarm_status": "Normal"}, "source_hint": "ColdLog!B13"},
        {"filename": "BG-2026-001_supplier_cert.pdf", "batch_id": b1, "supplier_id": s1, "doc_type": "supplier_doc", "fields": {"certificate_status": "Valid"}, "source_hint": "page 1 / table 1"},
    ])

    # ---------------- Batch 2: BG-2026-002 (SUP-A, Fresh Whole Milk) — CLEAN PASS WITH OCR ----------------
    b2, s2, sn2, p2, d2 = "BG-2026-002", "SUP-A", "Green Valley Collection Centre (SYNTHETIC)", "Fresh Whole Milk", "2026-11-12"
    scan_lines_b2 = [
        "Laboratory Quality Test Report",
        f"Batch ID: {b2}",
        f"Supplier ID: {s2}",
        f"Product: {p2}",
        f"Test Date: {d2}",
        "Antibiotic Residue: Negative",
        "Adulteration Screen: Negative",
        "Fat: 4.1 %",
        "SNF: 8.8 %",
        "pH: 6.62",
        "Total Bacterial Count: 92000",
    ]
    _render_scan_image("Laboratory Test Report (Scan)", scan_lines_b2).save(FILES_DIR / "BG-2026-002_lab_report_scan.png")
    _write_collection_excel(FILES_DIR / "BG-2026-002_collection_readings.xlsx", b2, s2, sn2, p2, d2, 3.6, 4.1, 8.8, 29.0, "Accepted")
    _write_cleaning_pdf(FILES_DIR / "BG-2026-002_cleaning_log.pdf", b2, s2, sn2, p2, d2, "CIP Line-1 / Tank-B", "Completed", "A. Verma (Synth)")
    _write_cold_storage_excel(FILES_DIR / "BG-2026-002_cold_storage_log.xlsx", b2, s2, sn2, p2, d2, "ColdRoom-1", add_clean_hours(d2, 2.9))
    _write_supplier_pdf(FILES_DIR / "BG-2026-002_supplier_cert.pdf", b2, s2, sn2, p2, d2, "2027-06-30", "Valid", "CERT-SYN-1002")
    gt_batches[b2] = {"supplier_id": s2, "product": p2, "expected_status": "PASS", "scenario": "clean_pass_ocr"}
    gt_docs.extend([
        {"filename": "BG-2026-002_lab_report_scan.png", "batch_id": b2, "supplier_id": s2, "doc_type": "lab_report", "fields": {"fat_pct": 4.1, "snf_pct": 8.8, "ph": 6.62, "antibiotic_residue": "Negative"}, "source_hint": "page 1 / OCR"},
        {"filename": "BG-2026-002_collection_readings.xlsx", "batch_id": b2, "supplier_id": s2, "doc_type": "collection_reading", "fields": {"collection_temp_c": 3.6, "acceptance_status": "Accepted"}, "source_hint": "CollectionSummary!B9"},
        {"filename": "BG-2026-002_cleaning_log.pdf", "batch_id": b2, "supplier_id": s2, "doc_type": "cleaning_log", "fields": {"cleaning_status": "Completed"}, "source_hint": "page 1 / table 1"},
        {"filename": "BG-2026-002_cold_storage_log.xlsx", "batch_id": b2, "supplier_id": s2, "doc_type": "cold_storage_log", "fields": {"storage_temp_c": 3.3, "alarm_status": "Normal"}, "source_hint": "ColdLog!B13"},
        {"filename": "BG-2026-002_supplier_cert.pdf", "batch_id": b2, "supplier_id": s2, "doc_type": "supplier_doc", "fields": {"certificate_status": "Valid"}, "source_hint": "page 1 / table 1"},
    ])

    # ---------------- Batch 3: BG-2026-003 (SUP-B, Toned Milk) — PLANTED CRITICAL FAIL ----------------
    b3, s3, sn3, p3, d3 = "BG-2026-003", "SUP-B", "Deccan Chilling Unit (SYNTHETIC)", "Toned Milk", "2026-11-15"
    _write_lab_pdf(FILES_DIR / "BG-2026-003_lab_report.pdf", b3, s3, sn3, p3, d3, "Positive", "Negative", 2.4, 8.6, 6.60, 145000, 0.15, 3)
    _write_collection_excel(FILES_DIR / "BG-2026-003_collection_readings.xlsx", b3, s3, sn3, p3, d3, 4.2, 2.5, 8.6, 28.0, "Accepted")
    _write_cleaning_pdf(FILES_DIR / "BG-2026-003_cleaning_log.pdf", b3, s3, sn3, p3, d3, "CIP Line-2 / Tank-C", "Completed", "K. Rao (Synth)")
    readings_b3 = [
        (f"{d3} 06:00", 3.4, "Normal"),
        (f"{d3} 08:00", 3.9, "Normal"),
        (f"{d3} 10:00", 8.6, "Alarm"),
        (f"{d3} 12:00", 5.8, "Alarm"),
    ]
    _write_cold_storage_excel(FILES_DIR / "BG-2026-003_cold_storage_log.xlsx", b3, s3, sn3, p3, d3, "ColdRoom-2", readings_b3)
    _write_supplier_pdf(FILES_DIR / "BG-2026-003_supplier_cert.pdf", b3, s3, sn3, p3, d3, "2027-03-31", "Valid", "CERT-SYN-2001")
    gt_batches[b3] = {"supplier_id": s3, "product": p3, "expected_status": "FAIL", "scenario": "planted_critical_fail"}
    gt_docs.extend([
        {"filename": "BG-2026-003_lab_report.pdf", "batch_id": b3, "supplier_id": s3, "doc_type": "lab_report", "fields": {"antibiotic_residue": "Positive", "fat_pct": 2.4, "snf_pct": 8.6, "ph": 6.6}, "source_hint": "page 1 / table 2"},
        {"filename": "BG-2026-003_collection_readings.xlsx", "batch_id": b3, "supplier_id": s3, "doc_type": "collection_reading", "fields": {"collection_temp_c": 4.2, "acceptance_status": "Accepted"}, "source_hint": "CollectionSummary!B9"},
        {"filename": "BG-2026-003_cleaning_log.pdf", "batch_id": b3, "supplier_id": s3, "doc_type": "cleaning_log", "fields": {"cleaning_status": "Completed"}, "source_hint": "page 1 / table 1"},
        {"filename": "BG-2026-003_cold_storage_log.xlsx", "batch_id": b3, "supplier_id": s3, "doc_type": "cold_storage_log", "fields": {"storage_temp_c": 8.6, "alarm_status": "Alarm"}, "source_hint": "ColdLog!B13"},
        {"filename": "BG-2026-003_supplier_cert.pdf", "batch_id": b3, "supplier_id": s3, "doc_type": "supplier_doc", "fields": {"certificate_status": "Valid"}, "source_hint": "page 1 / table 1"},
    ])
    planted_defects.extend([
        {"batch_id": b3, "rule_id": "LAB-001", "expected_status": "FAIL", "defect_type": "antibiotic_positive", "source": "BG-2026-003_lab_report.pdf"},
        {"batch_id": b3, "rule_id": "LAB-003T", "expected_status": "FAIL", "defect_type": "low_fat", "source": "BG-2026-003_lab_report.pdf"},
        {"batch_id": b3, "rule_id": "CLD-001", "expected_status": "FAIL", "defect_type": "cold_storage_excursion", "source": "BG-2026-003_cold_storage_log.xlsx"},
        {"batch_id": b3, "rule_id": "CLD-002", "expected_status": "FAIL", "defect_type": "cold_storage_alarm", "source": "BG-2026-003_cold_storage_log.xlsx"},
    ])

    # ---------------- Batch 4: BG-2026-004 (SUP-B, Fresh Whole Milk) — REPEAT FAILURE! ----------------
    b4, s4, sn4, p4, d4 = "BG-2026-004", "SUP-B", "Deccan Chilling Unit (SYNTHETIC)", "Fresh Whole Milk", "2026-11-18"
    _write_lab_pdf(FILES_DIR / "BG-2026-004_lab_report.pdf", b4, s4, sn4, p4, d4, "Negative", "Negative", 3.1, 8.2, 6.72, 340000, 0.16, 4)
    _write_collection_excel(FILES_DIR / "BG-2026-004_collection_readings.xlsx", b4, s4, sn4, p4, d4, 5.4, 3.1, 8.2, 27.5, "Accepted")
    _write_cleaning_pdf(FILES_DIR / "BG-2026-004_cleaning_log.pdf", b4, s4, sn4, p4, d4, "CIP Line-2 / Tank-C", "Completed", "K. Rao (Synth)")
    readings_b4 = [
        (f"{d4} 06:00", 3.8, "Normal"),
        (f"{d4} 08:00", 7.4, "Alarm"),
        (f"{d4} 10:00", 6.1, "Alarm"),
        (f"{d4} 12:00", 3.9, "Normal"),
    ]
    _write_cold_storage_excel(FILES_DIR / "BG-2026-004_cold_storage_log.xlsx", b4, s4, sn4, p4, d4, "ColdRoom-2", readings_b4)
    _write_supplier_pdf(FILES_DIR / "BG-2026-004_supplier_cert.pdf", b4, s4, sn4, p4, d4, "2027-03-31", "Valid", "CERT-SYN-2002")
    gt_batches[b4] = {"supplier_id": s4, "product": p4, "expected_status": "FAIL", "scenario": "repeat_supplier_failure"}
    gt_docs.extend([
        {"filename": "BG-2026-004_lab_report.pdf", "batch_id": b4, "supplier_id": s4, "doc_type": "lab_report", "fields": {"fat_pct": 3.1, "snf_pct": 8.2, "total_bacterial_count": 340000}, "source_hint": "page 1 / table 2"},
        {"filename": "BG-2026-004_collection_readings.xlsx", "batch_id": b4, "supplier_id": s4, "doc_type": "collection_reading", "fields": {"collection_temp_c": 5.4}, "source_hint": "CollectionSummary!B9"},
        {"filename": "BG-2026-004_cleaning_log.pdf", "batch_id": b4, "supplier_id": s4, "doc_type": "cleaning_log", "fields": {"cleaning_status": "Completed"}, "source_hint": "page 1 / table 1"},
        {"filename": "BG-2026-004_cold_storage_log.xlsx", "batch_id": b4, "supplier_id": s4, "doc_type": "cold_storage_log", "fields": {"storage_temp_c": 7.4, "alarm_status": "Alarm"}, "source_hint": "ColdLog!B12"},
        {"filename": "BG-2026-004_supplier_cert.pdf", "batch_id": b4, "supplier_id": s4, "doc_type": "supplier_doc", "fields": {"certificate_status": "Valid"}, "source_hint": "page 1 / table 1"},
    ])
    planted_defects.extend([
        {"batch_id": b4, "rule_id": "LAB-003", "expected_status": "FAIL", "defect_type": "low_fat", "source": "BG-2026-004_lab_report.pdf"},
        {"batch_id": b4, "rule_id": "LAB-004", "expected_status": "FAIL", "defect_type": "low_snf", "source": "BG-2026-004_lab_report.pdf"},
        {"batch_id": b4, "rule_id": "LAB-006", "expected_status": "FAIL", "defect_type": "high_bacterial_count", "source": "BG-2026-004_lab_report.pdf"},
        {"batch_id": b4, "rule_id": "COL-001", "expected_status": "FAIL", "defect_type": "high_reception_temp", "source": "BG-2026-004_collection_readings.xlsx"},
        {"batch_id": b4, "rule_id": "CLD-001", "expected_status": "FAIL", "defect_type": "cold_storage_excursion_repeat", "source": "BG-2026-004_cold_storage_log.xlsx"},
        {"batch_id": b4, "rule_id": "CLD-002", "expected_status": "FAIL", "defect_type": "cold_storage_alarm_repeat", "source": "BG-2026-004_cold_storage_log.xlsx"},
    ])

    # ---------------- Batch 5: BG-2026-005 (SUP-C, Full Cream Milk) — MISSING CLEANING & COLD LOG ----------------
    b5, s5, sn5, p5, d5 = "BG-2026-005", "SUP-C", "Sahyadri Cooperative (SYNTHETIC)", "Full Cream Milk", "2026-11-20"
    _write_lab_pdf(FILES_DIR / "BG-2026-005_lab_report.pdf", b5, s5, sn5, p5, d5, "Negative", "Negative", 6.3, 9.2, 6.66, 110000, 0.14, 1)
    _write_collection_excel(FILES_DIR / "BG-2026-005_collection_readings.xlsx", b5, s5, sn5, p5, d5, 3.9, 6.3, 9.2, 30.0, "Accepted")
    _write_supplier_pdf(FILES_DIR / "BG-2026-005_supplier_cert.pdf", b5, s5, sn5, p5, d5, "2027-08-31", "Valid", "CERT-SYN-3001")
    gt_batches[b5] = {"supplier_id": s5, "product": p5, "expected_status": "INCOMPLETE", "scenario": "missing_required_docs"}
    gt_docs.extend([
        {"filename": "BG-2026-005_lab_report.pdf", "batch_id": b5, "supplier_id": s5, "doc_type": "lab_report", "fields": {"fat_pct": 6.3, "snf_pct": 9.2, "ph": 6.66}, "source_hint": "page 1 / table 2"},
        {"filename": "BG-2026-005_collection_readings.xlsx", "batch_id": b5, "supplier_id": s5, "doc_type": "collection_reading", "fields": {"collection_temp_c": 3.9}, "source_hint": "CollectionSummary!B9"},
        {"filename": "BG-2026-005_supplier_cert.pdf", "batch_id": b5, "supplier_id": s5, "doc_type": "supplier_doc", "fields": {"certificate_status": "Valid"}, "source_hint": "page 1 / table 1"},
    ])
    planted_defects.extend([
        {"batch_id": b5, "rule_id": "DOC-003", "expected_status": "MISSING", "defect_type": "missing_cleaning_log", "source": "batch_inventory"},
        {"batch_id": b5, "rule_id": "DOC-004", "expected_status": "MISSING", "defect_type": "missing_cold_storage_log", "source": "batch_inventory"},
    ])

    # ---------------- Batch 6: BG-2026-006 (SUP-C, Curd / Set Dahi) — SCANNED PDF + SUPPLIER CONFLICT ----------------
    b6, s6, sn6, p6, d6 = "BG-2026-006", "SUP-C", "Sahyadri Cooperative (SYNTHETIC)", "Curd / Set Dahi", "2026-11-22"
    scan_lines_b6 = [
        "Laboratory Quality Test Report",
        f"Batch ID: {b6}",
        f"Supplier ID: {s6}",
        f"Product: {p6}",
        f"Test Date: {d6}",
        "Antibiotic Residue: Negative",
        "Adulteration Screen: Negative",
        "Fat: 3.4 %",
        "SNF: 8.9 %",
        "pH: 4.45",
    ]
    _write_scanned_pdf(FILES_DIR / "BG-2026-006_lab_report_scanned.pdf", "Laboratory Report (Scanned PDF)", scan_lines_b6, blur_radius=0.0)
    # Intentionally conflicting supplier ID (SUP-A vs SUP-C) on collection sheet!
    _write_collection_excel(FILES_DIR / "BG-2026-006_collection_readings.xlsx", b6, "SUP-A", "Green Valley Collection Centre (SYNTHETIC)", p6, d6, 3.7, 3.4, 8.9, 28.0, "Accepted")
    _write_cleaning_pdf(FILES_DIR / "BG-2026-006_cleaning_log.pdf", b6, s6, sn6, p6, d6, "Curd Incubation Room", "Completed", "P. Nair (Synth)")
    _write_cold_storage_excel(FILES_DIR / "BG-2026-006_cold_storage_log.xlsx", b6, s6, sn6, p6, d6, "ColdRoom-3", add_clean_hours(d6, 3.0))
    _write_supplier_pdf(FILES_DIR / "BG-2026-006_supplier_cert.pdf", b6, s6, sn6, p6, d6, "2027-08-31", "Valid", "CERT-SYN-3002")
    gt_batches[b6] = {"supplier_id": s6, "product": p6, "expected_status": "FAIL", "scenario": "scanned_pdf_and_linkage_conflict"}
    gt_docs.extend([
        {"filename": "BG-2026-006_lab_report_scanned.pdf", "batch_id": b6, "supplier_id": s6, "doc_type": "lab_report", "fields": {"fat_pct": 3.4, "snf_pct": 8.9, "ph": 4.45}, "source_hint": "page 1 / OCR"},
        {"filename": "BG-2026-006_collection_readings.xlsx", "batch_id": b6, "supplier_id": "SUP-A", "doc_type": "collection_reading", "fields": {"collection_temp_c": 3.7}, "source_hint": "CollectionSummary!B5"},
    ])
    planted_defects.extend([
        {"batch_id": b6, "rule_id": "LNK-001", "expected_status": "FAIL", "defect_type": "supplier_id_conflict", "source": "BG-2026-006_collection_readings.xlsx"},
    ])

    # ---------------- Batch 7: BG-2026-007 (SUP-A, Buffalo Milk) — INCOMPLETE CLEANING + EXPIRED CERT ----------------
    b7, s7, sn7, p7, d7 = "BG-2026-007", "SUP-A", "Green Valley Collection Centre (SYNTHETIC)", "Buffalo Milk", "2026-11-25"
    _write_lab_pdf(FILES_DIR / "BG-2026-007_lab_report.pdf", b7, s7, sn7, p7, d7, "Negative", "Negative", 6.4, 9.1, 6.68, 98000, 0.14, 1)
    _write_collection_excel(FILES_DIR / "BG-2026-007_collection_readings.xlsx", b7, s7, sn7, p7, d7, 3.8, 6.4, 9.1, 31.0, "Accepted")
    _write_cleaning_pdf(FILES_DIR / "BG-2026-007_cleaning_log.pdf", b7, s7, sn7, p7, d7, "CIP Line-3 / Tank-D", "Incomplete", "M. Joshi (Synth)")
    _write_cold_storage_excel(FILES_DIR / "BG-2026-007_cold_storage_log.xlsx", b7, s7, sn7, p7, d7, "ColdRoom-1", add_clean_hours(d7, 3.3))
    _write_supplier_pdf(FILES_DIR / "BG-2026-007_supplier_cert.pdf", b7, s7, sn7, p7, d7, "2026-10-15", "Expired", "CERT-SYN-1007")
    gt_batches[b7] = {"supplier_id": s7, "product": p7, "expected_status": "FAIL", "scenario": "incomplete_cleaning_and_expired_cert"}
    planted_defects.extend([
        {"batch_id": b7, "rule_id": "CLN-001", "expected_status": "FAIL", "defect_type": "incomplete_cleaning", "source": "BG-2026-007_cleaning_log.pdf"},
        {"batch_id": b7, "rule_id": "SUP-001", "expected_status": "FAIL", "defect_type": "expired_supplier_cert", "source": "BG-2026-007_supplier_cert.pdf"},
        {"batch_id": b7, "rule_id": "SUP-002", "expected_status": "FAIL", "defect_type": "certificate_date_expired", "source": "BG-2026-007_supplier_cert.pdf"},
    ])

    # ---------------- Extra Review / Edge-Case Files (NEVER silently dropped!) ----------------
    # 1. Blurry/unreadable handwritten-style note image with no batch ID
    blurry = _render_scan_image(
        "Unlabeled Floor Note",
        ["temp check ok?? maybe 4C", "tank ??? illegible"],
        size=(900, 500),
        blur_radius=4.5,
    )
    blurry.save(FILES_DIR / "unknown_blurry_note.png")
    planted_defects.append({"batch_id": None, "rule_id": "LNK-002", "expected_status": "REVIEW", "defect_type": "unreadable_unlinked_image", "source": "unknown_blurry_note.png"})

    # 2. Valid supplier PDF without any batch ID (unlinked -> review queue)
    _write_pdf_doc(
        FILES_DIR / "loose_supplier_certificate_unlinked.pdf",
        title="General Supplier Certificate",
        meta_pairs=[
            ("Supplier Name", "Sahyadri Cooperative (SYNTHETIC)"),
            ("Certificate No", "CERT-GEN-999"),
            ("Valid Until", "2027-12-31"),
            ("Certificate Status", "Valid"),
        ],
        table_headers=["Scope", "Status"],
        table_rows=[["General Dairy Dispatch", "Valid"]],
        footer_note="No Batch ID referenced — must route to Review Queue.",
    )
    planted_defects.append({"batch_id": None, "rule_id": "LNK-002", "expected_status": "REVIEW", "defect_type": "unlinked_supplier_doc", "source": "loose_supplier_certificate_unlinked.pdf"})

    # 3. Corrupt/empty PDF file (must be classified as unparsed, never crash or vanish)
    (FILES_DIR / "corrupt_attachment.pdf").write_bytes(b"%PDF-1.4\nCORRUPT DATA NOT A VALID PDF")
    planted_defects.append({"batch_id": None, "rule_id": "LNK-002", "expected_status": "REVIEW", "defect_type": "corrupt_pdf", "source": "corrupt_attachment.pdf"})

    all_files = sorted(f.name for f in FILES_DIR.iterdir() if f.is_file())
    gt_payload = {
        "metadata": {
            "label": "SYNTHETIC DEMO GROUND TRUTH — NOT REAL SID'S FARM DATA",
            "total_files": len(all_files),
            "total_batches": len(gt_batches),
            "total_planted_defects": len(planted_defects),
        },
        "files": all_files,
        "batches": gt_batches,
        "documents": gt_docs,
        "planted_defects": planted_defects,
    }
    GT_PATH.write_text(json.dumps(gt_payload, indent=2), encoding="utf-8")
    return gt_payload


if __name__ == "__main__":
    data = generate_synthetic_dataset(force=True)
    print(
        f"Generated {data['metadata']['total_files']} synthetic files across "
        f"{data['metadata']['total_batches']} batches with "
        f"{data['metadata']['total_planted_defects']} planted defects."
    )
