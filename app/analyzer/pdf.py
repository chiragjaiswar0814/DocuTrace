from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from pypdf import PdfReader
from pypdf.errors import PdfReadError


def _to_str(value: Any) -> Optional[str]:
    if value is None:
        return None
    s = str(value).strip()
    return s or None


def parse_pdf_date(value: str | None) -> Optional[datetime]:
    if not value:
        return None

    s = value.strip()
    if s.startswith("D:"):
        s = s[2:]

    digits = "".join(ch for ch in s if ch.isdigit())
    if len(digits) < 8:
        return None

    fmt = "%Y%m%d"
    if len(digits) >= 14:
        fmt = "%Y%m%d%H%M%S"
        digits = digits[:14]
    else:
        digits = digits[:8]

    try:
        return datetime.strptime(digits, fmt)
    except Exception:
        return None


def analyze_pdf(path: Path) -> tuple[dict[str, Any], str | None, list[dict[str, Any]]]:
    errors: list[dict[str, Any]] = []

    try:
        reader = PdfReader(str(path))
    except PdfReadError as exc:
        errors.append({"stage": "pdf_open", "message": str(exc)})
        return {"metadata": {}, "characteristics": {}}, None, errors
    except Exception as exc:
        errors.append({"stage": "pdf_open", "message": str(exc)})
        return {"metadata": {}, "characteristics": {}}, None, errors

    if getattr(reader, "is_encrypted", False):
        try:
            decrypt_result = reader.decrypt("")
            if decrypt_result == 0:
                errors.append(
                    {
                        "stage": "pdf_decrypt",
                        "message": "PDF appears password-protected (unable to decrypt with empty password).",
                    }
                )
                return {"metadata": {}, "characteristics": {"encrypted": True}}, None, errors
        except Exception as exc:
            errors.append({"stage": "pdf_decrypt", "message": str(exc)})
            return {"metadata": {}, "characteristics": {"encrypted": True}}, None, errors

    meta = getattr(reader, "metadata", None) or {}

    author = _to_str(meta.get("/Author"))
    creator = _to_str(meta.get("/Creator"))
    producer = _to_str(meta.get("/Producer"))
    title = _to_str(meta.get("/Title"))
    subject = _to_str(meta.get("/Subject"))
    keywords = _to_str(meta.get("/Keywords"))

    created_raw = _to_str(meta.get("/CreationDate"))
    modified_raw = _to_str(meta.get("/ModDate"))

    created_dt = parse_pdf_date(created_raw)
    modified_dt = parse_pdf_date(modified_raw)

    extracted_text_parts: list[str] = []
    extracted_chars_by_page: list[int] = []

    page_count = 0

    try:
        page_count = len(reader.pages)
    except Exception:
        page_count = 0

    max_chars = 500_000

    for i in range(page_count):
        if sum(len(p) for p in extracted_text_parts) >= max_chars:
            break
        try:
            page = reader.pages[i]
            text = page.extract_text() or ""
            extracted_text_parts.append(text)
            extracted_chars_by_page.append(len(text))
        except Exception as exc:
            errors.append({"stage": "pdf_extract_text", "page": i + 1, "message": str(exc)})

    extracted_text = "\n".join(t for t in extracted_text_parts if t)
    extracted_text = extracted_text.strip() or None

    extracted_length = len(extracted_text) if extracted_text else 0
    avg_chars_per_page = (
        (sum(extracted_chars_by_page) / page_count) if page_count > 0 else 0.0
    )

    likely_text_based = extracted_length > 200
    if page_count > 0 and avg_chars_per_page < 30:
        likely_text_based = False

    characteristics: dict[str, Any] = {
        "page_count": page_count,
        "extracted_text_length": extracted_length,
        "avg_chars_per_page": round(avg_chars_per_page, 2),
        "likely_text_based": likely_text_based,
        "encrypted": False,
    }

    metadata: dict[str, Any] = {
        "author": author,
        "creator": creator,
        "producer": producer,
        "title": title,
        "subject": subject,
        "keywords": keywords,
        "created_raw": created_raw,
        "modified_raw": modified_raw,
        "created": created_dt.isoformat() if created_dt else None,
        "modified": modified_dt.isoformat() if modified_dt else None,
    }

    return {"metadata": metadata, "characteristics": characteristics}, extracted_text, errors
