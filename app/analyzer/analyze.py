from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from .docx import analyze_docx
from .fingerprint import FileKind, guess_kind, is_pdf, looks_like_office_docx, signature_hex
from .image import analyze_image
from .indicators import build_indicators
from .ocr import OcrStatus, get_ocr_status
from .pdf import analyze_pdf


def _classify(
    *,
    path: Path,
    head_bytes: bytes,
    kind: FileKind,
) -> str:
    if is_pdf(head_bytes) or kind.extension == "pdf" or kind.mime == "application/pdf":
        return "pdf"

    if looks_like_office_docx(path, head_bytes):
        return "docx"

    if kind.mime and kind.mime.startswith("image/"):
        return "image"

    if kind.extension in {"png", "jpg", "jpeg", "tif", "tiff", "bmp", "gif", "webp"}:
        return "image"

    return "unknown"


def analyze_path(
    *,
    path: Path,
    provided_extension: str | None,
    head_bytes: bytes,
    enable_ocr: bool,
) -> tuple[
    dict[str, Any],
    str | None,
    list[dict[str, Any]],
    list[dict[str, Any]],
    str,
    str | None,
    str | None,
    str,
    bool,
    bool,
    str,
]:
    kind = guess_kind(head_bytes)
    sig = signature_hex(head_bytes)
    detected_type = _classify(path=path, head_bytes=head_bytes, kind=kind)

    effective_mime = kind.mime
    effective_ext = kind.extension
    if detected_type == "pdf":
        effective_mime = effective_mime or "application/pdf"
        effective_ext = "pdf"
    elif detected_type == "docx":
        effective_mime = (
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        )
        effective_ext = "docx"

    ocr_status: OcrStatus = get_ocr_status()
    ocr_available = ocr_status.available
    ocr_performed = False

    analysis_errors: list[dict[str, Any]] = []

    metadata: dict[str, Any] = {}
    characteristics: dict[str, Any] = {}
    extracted_text: str | None = None

    if detected_type == "pdf":
        parsed, extracted_text, errs = analyze_pdf(path)
        analysis_errors.extend(errs)
        metadata = parsed.get("metadata", {})
        characteristics = parsed.get("characteristics", {})

    elif detected_type == "docx":
        parsed, extracted_text, errs = analyze_docx(path)
        analysis_errors.extend(errs)
        metadata = parsed.get("metadata", {})
        characteristics = parsed.get("characteristics", {})

    elif detected_type == "image":
        parsed, extracted_text, ocr_performed, errs = analyze_image(
            path,
            ocr_status=ocr_status,
            enable_ocr=enable_ocr,
        )
        analysis_errors.extend(errs)
        metadata = parsed.get("metadata", {})
        characteristics = parsed.get("characteristics", {})

    else:
        analysis_errors.append(
            {
                "stage": "classify",
                "message": "Unsupported or unknown file type.",
            }
        )

    indicators = build_indicators(
        provided_extension=provided_extension,
        detected_extension=effective_ext,
        detected_type=detected_type,
        metadata=metadata,
        characteristics=characteristics,
        ocr_available=ocr_available,
        ocr_performed=ocr_performed,
        errors=analysis_errors,
        enable_ocr=enable_ocr,
    )

    analysis: dict[str, Any] = {
        "detected": {
            "type": detected_type,
            "mime": effective_mime,
            "extension": effective_ext,
            "signature_hex": sig,
        },
        "metadata": metadata,
        "characteristics": characteristics,
        "ocr": {
            "available": ocr_available,
            "performed": ocr_performed,
            "status": ocr_status.reason,
            "enabled": enable_ocr,
        },
    }

    return (
        analysis,
        extracted_text,
        indicators,
        analysis_errors,
        detected_type,
        effective_mime,
        effective_ext,
        sig,
        ocr_available,
        ocr_performed,
        ocr_status.reason,
    )
