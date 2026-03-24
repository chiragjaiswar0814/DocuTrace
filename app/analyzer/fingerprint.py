from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import filetype


@dataclass(frozen=True)
class FileKind:
    mime: Optional[str]
    extension: Optional[str]


def signature_hex(head_bytes: bytes, n: int = 16) -> str:
    return head_bytes[:n].hex()


def guess_kind(head_bytes: bytes) -> FileKind:
    kind = filetype.guess(head_bytes)
    if not kind:
        return FileKind(mime=None, extension=None)
    return FileKind(mime=kind.mime, extension=kind.extension)


def is_pdf(head_bytes: bytes) -> bool:
    return head_bytes.startswith(b"%PDF-")


def is_zip(head_bytes: bytes) -> bool:
    return head_bytes.startswith(b"PK\x03\x04")


def looks_like_office_docx(path: Path, head_bytes: bytes) -> bool:
    if not is_zip(head_bytes):
        return False
    try:
        import zipfile

        with zipfile.ZipFile(path) as zf:
            names = set(zf.namelist())
            return "word/document.xml" in names and "[Content_Types].xml" in names
    except Exception:
        return False
