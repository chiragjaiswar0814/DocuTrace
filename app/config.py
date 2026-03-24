from __future__ import annotations

import os
from pathlib import Path

APP_NAME = "DocuTrace"

BASE_DIR = Path(__file__).resolve().parents[1]


def _path_from_env(var_name: str, default: Path) -> Path:
    value = os.getenv(var_name)
    if not value:
        return default
    return Path(value).expanduser().resolve()


INSTANCE_DIR = _path_from_env("DOCUTRACE_INSTANCE_DIR", BASE_DIR / "instance")
DB_PATH = _path_from_env("DOCUTRACE_DB_PATH", INSTANCE_DIR / "docutrace.db")

UPLOADS_DIR = _path_from_env("DOCUTRACE_UPLOADS_DIR", BASE_DIR / "uploads")
GENERATED_DIR = _path_from_env("DOCUTRACE_GENERATED_DIR", BASE_DIR / "generated")
SAMPLE_DATA_DIR = _path_from_env("DOCUTRACE_SAMPLE_DATA_DIR", BASE_DIR / "sample_data")

MAX_UPLOAD_BYTES = int(os.getenv("DOCUTRACE_MAX_UPLOAD_BYTES", str(50 * 1024 * 1024)))
