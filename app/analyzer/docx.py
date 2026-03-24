from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from docx import Document

from ..util import isoformat_or_none


def _to_str(value: Any) -> Optional[str]:
    if value is None:
        return None
    s = str(value).strip()
    return s or None


def analyze_docx(path: Path) -> tuple[dict[str, Any], str | None, list[dict[str, Any]]]:
    errors: list[dict[str, Any]] = []

    try:
        doc = Document(str(path))
    except Exception as exc:
        errors.append({"stage": "docx_open", "message": str(exc)})
        return {"metadata": {}, "characteristics": {}}, None, errors

    cp = doc.core_properties

    metadata: dict[str, Any] = {
        "author": _to_str(getattr(cp, "author", None)),
        "last_modified_by": _to_str(getattr(cp, "last_modified_by", None)),
        "title": _to_str(getattr(cp, "title", None)),
        "subject": _to_str(getattr(cp, "subject", None)),
        "keywords": _to_str(getattr(cp, "keywords", None)),
        "category": _to_str(getattr(cp, "category", None)),
        "comments": _to_str(getattr(cp, "comments", None)),
        "content_status": _to_str(getattr(cp, "content_status", None)),
        "created": isoformat_or_none(getattr(cp, "created", None)),
        "modified": isoformat_or_none(getattr(cp, "modified", None)),
        "revision": _to_str(getattr(cp, "revision", None)),
        "version": _to_str(getattr(cp, "version", None)),
    }

    text_parts: list[str] = []

    try:
        for p in doc.paragraphs:
            if p.text:
                text_parts.append(p.text)

        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text:
                        text_parts.append(cell.text)
    except Exception as exc:
        errors.append({"stage": "docx_extract_text", "message": str(exc)})

    extracted_text = "\n".join(t.strip() for t in text_parts if t.strip())
    extracted_text = extracted_text.strip() or None

    text_length = len(extracted_text) if extracted_text else 0
    word_count = len(extracted_text.split()) if extracted_text else 0

    characteristics: dict[str, Any] = {
        "paragraph_count": len(getattr(doc, "paragraphs", []) or []),
        "table_count": len(getattr(doc, "tables", []) or []),
        "extracted_text_length": text_length,
        "word_count": word_count,
        "likely_text_based": True,
    }

    return {"metadata": metadata, "characteristics": characteristics}, extracted_text, errors
