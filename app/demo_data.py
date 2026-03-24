from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

from .config import SAMPLE_DATA_DIR


@dataclass(frozen=True)
class SampleItem:
    key: str
    filename: str
    title: str
    description: str


SAMPLES: list[SampleItem] = [
    SampleItem(
        key="text_pdf",
        filename="sample_text_report.pdf",
        title="Text-based PDF",
        description="A simple PDF with embedded metadata and extractable text.",
    ),
    SampleItem(
        key="scanned_pdf",
        filename="sample_scanned.pdf",
        title="Image-based PDF",
        description="A PDF containing a scanned image. Text extraction may be limited without OCR.",
    ),
    SampleItem(
        key="docx",
        filename="sample_letter.docx",
        title="DOCX document",
        description="A DOCX file with common document properties.",
    ),
    SampleItem(
        key="scan_png",
        filename="sample_scan.png",
        title="Scanned image (PNG)",
        description="A high-contrast image suitable for OCR when available.",
    ),
    SampleItem(
        key="scan_tiff",
        filename="sample_scan.tiff",
        title="Scanned image (TIFF)",
        description="A TIFF scan-like image. Useful for checking EXIF/format handling.",
    ),
    SampleItem(
        key="mismatch",
        filename="mismatch_image_named_pdf.pdf",
        title="Extension mismatch",
        description="A PNG image saved with a .pdf filename to demonstrate signature/extension mismatch detection.",
    ),
    SampleItem(
        key="corrupted_pdf",
        filename="corrupted.pdf",
        title="Corrupted PDF",
        description="A deliberately malformed PDF to validate error handling.",
    ),
]


def ensure_sample_data() -> None:
    SAMPLE_DATA_DIR.mkdir(parents=True, exist_ok=True)

    _create_sample_scan_images()
    _create_text_pdf()
    _create_scanned_pdf()
    _create_docx()
    _create_mismatch_file()
    _create_corrupted_pdf()


def get_sample_catalog() -> list[SampleItem]:
    ensure_sample_data()
    return SAMPLES


def get_sample_path(key: str) -> Path:
    ensure_sample_data()
    for item in SAMPLES:
        if item.key == key:
            return SAMPLE_DATA_DIR / item.filename
    raise KeyError(key)


def _create_text_pdf() -> None:
    path = SAMPLE_DATA_DIR / "sample_text_report.pdf"
    if path.exists():
        return

    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas

    c = canvas.Canvas(str(path), pagesize=letter)
    c.setTitle("DocuTrace Sample Report")
    c.setAuthor("DocuTrace Demo")
    c.setSubject("Sample document for local forensic analysis")
    c.setKeywords("docutrace, sample, forensics")
    c.setCreator("ReportLab")

    c.setFont("Helvetica", 12)
    c.drawString(72, 720, "DocuTrace - Sample Text-Based PDF")
    c.setFont("Helvetica", 10)
    c.drawString(72, 700, "This file is intended for local testing of metadata and text extraction.")
    c.drawString(72, 680, "Indicators produced by DocuTrace are heuristics, not proof of tampering.")

    c.showPage()
    c.setFont("Helvetica", 12)
    c.drawString(72, 720, "Second page")
    c.setFont("Helvetica", 10)
    c.drawString(72, 700, "The quick brown fox jumps over the lazy dog.")
    c.save()


def _create_docx() -> None:
    path = SAMPLE_DATA_DIR / "sample_letter.docx"
    if path.exists():
        return

    from docx import Document

    doc = Document()
    cp = doc.core_properties
    cp.title = "DocuTrace Sample DOCX"
    cp.subject = "Sample document properties"
    cp.author = "DocuTrace Demo"
    cp.keywords = "docutrace; sample; forensics"

    doc.add_heading("DocuTrace Sample DOCX", level=1)
    doc.add_paragraph(
        "This is a harmless sample document used to demonstrate local metadata inspection."
    )
    doc.add_paragraph(
        "DocuTrace flags indicators for review. Indicators are not proof of tampering."
    )

    doc.save(str(path))


def _create_sample_scan_images() -> None:
    png_path = SAMPLE_DATA_DIR / "sample_scan.png"
    tiff_path = SAMPLE_DATA_DIR / "sample_scan.tiff"

    if png_path.exists() and tiff_path.exists():
        return

    from PIL import Image, ImageDraw, ImageFont

    width, height = 1240, 1754
    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)

    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 36)
    except Exception:
        font = ImageFont.load_default()

    text = (
        "SCANNED DOCUMENT\n\n"
        "DocuTrace Demo\n"
        "Date: 2026-03-22\n\n"
        "This image simulates a scanned page.\n"
        "OCR is optional and will run only if Tesseract is available."
    )

    draw.multiline_text((80, 120), text, fill="black", font=font, spacing=12)

    if not png_path.exists():
        img.save(str(png_path), format="PNG")

    if not tiff_path.exists():
        img.save(str(tiff_path), format="TIFF")


def _create_scanned_pdf() -> None:
    path = SAMPLE_DATA_DIR / "sample_scanned.pdf"
    if path.exists():
        return

    from reportlab.lib.pagesizes import letter
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas

    scan_img = SAMPLE_DATA_DIR / "sample_scan.png"
    if not scan_img.exists():
        _create_sample_scan_images()

    c = canvas.Canvas(str(path), pagesize=letter)
    c.setTitle("DocuTrace Scanned PDF")
    c.setAuthor("DocuTrace Demo")
    c.setCreator("ReportLab")

    img_reader = ImageReader(str(scan_img))
    page_w, page_h = letter

    margin = 36
    draw_w = page_w - 2 * margin
    draw_h = page_h - 2 * margin

    c.drawImage(img_reader, margin, margin, width=draw_w, height=draw_h, preserveAspectRatio=True)
    c.save()


def _create_mismatch_file() -> None:
    mismatch_path = SAMPLE_DATA_DIR / "mismatch_image_named_pdf.pdf"
    if mismatch_path.exists():
        return

    scan_img = SAMPLE_DATA_DIR / "sample_scan.png"
    if not scan_img.exists():
        _create_sample_scan_images()

    shutil.copyfile(scan_img, mismatch_path)


def _create_corrupted_pdf() -> None:
    path = SAMPLE_DATA_DIR / "corrupted.pdf"
    if path.exists():
        return

    payload = b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n1 0 obj\n<< /Type /Catalog >>\nendobj\ntrailer\n<<>>\n%%EOF\n"
    with open(path, "wb") as f:
        f.write(payload)
