from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Optional


_filename_strip_re = re.compile(r"[^A-Za-z0-9._-]+")


def sanitize_filename(filename: str) -> str:
    name = (filename or "").strip().replace("\\", "/").split("/")[-1]
    name = _filename_strip_re.sub("_", name)
    name = name.lstrip(".")
    if not name:
        name = f"upload_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
    if len(name) > 180:
        name = name[:180]
    return name


def isoformat_or_none(dt: Any) -> Optional[str]:
    if not dt:
        return None
    if isinstance(dt, datetime):
        return dt.isoformat()
    return str(dt)


def human_bytes(num_bytes: int) -> str:
    if num_bytes < 1024:
        return f"{num_bytes} B"
    units = ["KB", "MB", "GB", "TB"]
    size = float(num_bytes)
    for unit in units:
        size /= 1024.0
        if size < 1024.0:
            return f"{size:.2f} {unit}"
    return f"{size:.2f} PB"
