from __future__ import annotations

import importlib.util
import shutil
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class OcrStatus:
    available: bool
    reason: str


def get_ocr_status() -> OcrStatus:
    if importlib.util.find_spec("pytesseract") is None:
        return OcrStatus(
            available=False,
            reason="pytesseract is not installed.",
        )

    if shutil.which("tesseract") is None:
        return OcrStatus(
            available=False,
            reason="tesseract binary not found on PATH.",
        )

    return OcrStatus(available=True, reason="Tesseract OCR available.")


def ocr_image(path: Path) -> str:
    from PIL import Image

    import pytesseract

    with Image.open(path) as img:
        return pytesseract.image_to_string(img)
