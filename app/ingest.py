from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import aiofiles
from fastapi import UploadFile

from .config import MAX_UPLOAD_BYTES, UPLOADS_DIR
from .util import sanitize_filename


@dataclass(frozen=True)
class StoredUpload:
    original_filename: str
    stored_filename: str
    stored_path: Path
    extension: str | None
    file_size: int
    md5: str
    sha256: str
    head_bytes: bytes


async def store_upload(upload: UploadFile) -> StoredUpload:
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

    original = sanitize_filename(upload.filename or "upload")
    extension = Path(original).suffix.lower().lstrip(".") or None

    stored_filename = (
        f"{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex}_{original}"
    )
    stored_path = UPLOADS_DIR / stored_filename

    md5_hasher = hashlib.md5()
    sha_hasher = hashlib.sha256()

    size = 0
    head = bytearray()

    try:
        async with aiofiles.open(stored_path, "wb") as f:
            while True:
                chunk = await upload.read(1024 * 1024)
                if not chunk:
                    break

                size += len(chunk)
                if size > MAX_UPLOAD_BYTES:
                    raise ValueError(
                        f"File too large. Max allowed is {MAX_UPLOAD_BYTES} bytes."
                    )

                md5_hasher.update(chunk)
                sha_hasher.update(chunk)

                if len(head) < 4096:
                    need = 4096 - len(head)
                    head.extend(chunk[:need])

                await f.write(chunk)
    except Exception:
        try:
            stored_path.unlink(missing_ok=True)
        except Exception:
            pass
        raise

    return StoredUpload(
        original_filename=original,
        stored_filename=stored_filename,
        stored_path=stored_path,
        extension=extension,
        file_size=size,
        md5=md5_hasher.hexdigest(),
        sha256=sha_hasher.hexdigest(),
        head_bytes=bytes(head),
    )


def store_existing_path(path: Path, *, original_filename: str | None = None) -> StoredUpload:
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError(str(path))

    original = sanitize_filename(original_filename or path.name)
    extension = Path(original).suffix.lower().lstrip(".") or None

    stored_filename = (
        f"{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex}_{original}"
    )
    stored_path = UPLOADS_DIR / stored_filename

    md5_hasher = hashlib.md5()
    sha_hasher = hashlib.sha256()

    size = 0
    head = bytearray()

    try:
        with open(path, "rb") as src, open(stored_path, "wb") as dst:
            while True:
                chunk = src.read(1024 * 1024)
                if not chunk:
                    break

                size += len(chunk)
                if size > MAX_UPLOAD_BYTES:
                    raise ValueError(
                        f"File too large. Max allowed is {MAX_UPLOAD_BYTES} bytes."
                    )

                md5_hasher.update(chunk)
                sha_hasher.update(chunk)

                if len(head) < 4096:
                    need = 4096 - len(head)
                    head.extend(chunk[:need])

                dst.write(chunk)
    except Exception:
        try:
            stored_path.unlink(missing_ok=True)
        except Exception:
            pass
        raise

    return StoredUpload(
        original_filename=original,
        stored_filename=stored_filename,
        stored_path=stored_path,
        extension=extension,
        file_size=size,
        md5=md5_hasher.hexdigest(),
        sha256=sha_hasher.hexdigest(),
        head_bytes=bytes(head),
    )
