from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from PIL import ExifTags, Image

from .ocr import OcrStatus, ocr_image


def _to_str(value: Any) -> Optional[str]:
    if value is None:
        return None
    s = str(value).strip()
    return s or None


def _to_jsonable(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, bytes):
        return None
    if isinstance(value, dict):
        return {str(k): _to_jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_jsonable(v) for v in value]

    try:
        return float(value)
    except Exception:
        return str(value)


def _exif_dict(img: Image.Image) -> dict[str, Any]:
    exif_data: dict[str, Any] = {}
    try:
        exif = img.getexif()
        if not exif:
            return {}

        for tag_id, value in exif.items():
            name = ExifTags.TAGS.get(tag_id, str(tag_id))
            if isinstance(value, bytes):
                continue
            exif_data[name] = _to_jsonable(value)
    except Exception:
        return {}

    return exif_data


def analyze_image(
    path: Path,
    *,
    ocr_status: OcrStatus,
    enable_ocr: bool,
) -> tuple[dict[str, Any], str | None, bool, list[dict[str, Any]]]:
    errors: list[dict[str, Any]] = []

    try:
        with Image.open(path) as img:
            fmt = img.format
            width, height = img.size
            mode = img.mode

            exif = _exif_dict(img)
            dpi = img.info.get("dpi")
            if isinstance(dpi, tuple) and len(dpi) == 2:
                dpi = (float(dpi[0]), float(dpi[1]))

            metadata: dict[str, Any] = {
                "format": _to_str(fmt),
                "mode": _to_str(mode),
                "width": width,
                "height": height,
                "dpi": dpi,
                "exif": exif,
            }

    except Exception as exc:
        errors.append({"stage": "image_open", "message": str(exc)})
        return {"metadata": {}, "characteristics": {}}, None, False, errors

    extracted_text: str | None = None
    ocr_performed = False

    if enable_ocr and ocr_status.available:
        try:
            extracted_text = (ocr_image(path) or "").strip() or None
            ocr_performed = True
        except Exception as exc:
            errors.append({"stage": "ocr", "message": str(exc)})
            ocr_performed = False

    text_length = len(extracted_text) if extracted_text else 0
    word_count = len(extracted_text.split()) if extracted_text else 0

    characteristics: dict[str, Any] = {
        "likely_text_based": False,
        "extracted_text_length": text_length,
        "word_count": word_count,
    }

    return {"metadata": metadata, "characteristics": characteristics}, extracted_text, ocr_performed, errors
