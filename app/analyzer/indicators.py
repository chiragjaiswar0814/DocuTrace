from __future__ import annotations

from datetime import datetime
from typing import Any, Optional


def _norm_ext(ext: str | None) -> str | None:
    if not ext:
        return None
    e = ext.lower().lstrip(".")
    if e == "jpeg":
        return "jpg"
    if e == "tif":
        return "tiff"
    return e


def _parse_iso_dt(value: Any) -> Optional[datetime]:
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value)
        except Exception:
            return None
    return None


def indicator(severity: str, title: str, description: str, category: str) -> dict[str, Any]:
    return {
        "severity": severity,
        "title": title,
        "description": description,
        "category": category,
    }


def build_indicators(
    *,
    provided_extension: str | None,
    detected_extension: str | None,
    detected_type: str,
    metadata: dict[str, Any],
    characteristics: dict[str, Any],
    ocr_available: bool,
    ocr_performed: bool,
    errors: list[dict[str, Any]],
    enable_ocr: bool,
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    prov = _norm_ext(provided_extension)
    det = _norm_ext(detected_extension)

    if prov and det and prov != det:
        out.append(
            indicator(
                "high",
                "Extension mismatch",
                f"Filename extension is '{prov}', but file signature looks like '{det}'.",
                "fingerprint",
            )
        )

    if detected_type == "unknown":
        out.append(
            indicator(
                "medium",
                "Unsupported or unknown file type",
                "The file signature could not be confidently classified as PDF, DOCX, or an image.",
                "fingerprint",
            )
        )

    if any(e.get("stage") == "pdf_decrypt" for e in errors):
        out.append(
            indicator(
                "high",
                "Password-protected PDF",
                "The PDF appears encrypted/password-protected. Metadata/text extraction may be incomplete.",
                "content",
            )
        )

    created = _parse_iso_dt(metadata.get("created"))
    modified = _parse_iso_dt(metadata.get("modified"))
    if created and modified and created > modified:
        out.append(
            indicator(
                "high",
                "Timestamp anomaly",
                "The creation timestamp is later than the modification timestamp.",
                "metadata",
            )
        )

    missing_fields = []
    for key in ("author", "title", "creator", "producer", "created", "modified"):
        if key in metadata and not metadata.get(key):
            missing_fields.append(key)

    if detected_type in {"pdf", "docx"} and missing_fields:
        out.append(
            indicator(
                "low",
                "Missing common metadata fields",
                "Some commonly present document properties are empty or absent: "
                + ", ".join(missing_fields)
                + ".",
                "metadata",
            )
        )

    creator = (metadata.get("creator") or "") if isinstance(metadata.get("creator"), str) else ""
    producer = (metadata.get("producer") or "") if isinstance(metadata.get("producer"), str) else ""
    if creator and producer and creator.strip().lower() != producer.strip().lower():
        out.append(
            indicator(
                "medium",
                "Multiple software traces",
                "Creator and Producer fields differ, which may indicate the file passed through multiple tools.",
                "metadata",
            )
        )

    if detected_type == "image" and enable_ocr and not ocr_available:
        out.append(
            indicator(
                "low",
                "OCR not available",
                "OCR is enabled, but Tesseract is not available. The rest of the analysis is still valid.",
                "ocr",
            )
        )

    if detected_type == "image" and enable_ocr and ocr_available and not ocr_performed:
        out.append(
            indicator(
                "low",
                "OCR not performed",
                "OCR was available but could not be completed (see analysis errors).",
                "ocr",
            )
        )

    text_len = characteristics.get("extracted_text_length")
    if detected_type in {"pdf", "docx"} and isinstance(text_len, int) and text_len == 0:
        out.append(
            indicator(
                "low",
                "No extractable text",
                "No readable text could be extracted. The document may be image-based or restricted.",
                "content",
            )
        )

    exif = metadata.get("exif") if isinstance(metadata.get("exif"), dict) else None
    if detected_type == "image" and exif:
        software = exif.get("Software")
        if software:
            out.append(
                indicator(
                    "medium",
                    "Software tag present",
                    "EXIF indicates the image was processed by software: " + str(software),
                    "metadata",
                )
            )

    return out
