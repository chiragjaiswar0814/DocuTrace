from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from .db import Base


class Case(Base):
    __tablename__ = "cases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    label: Mapped[str] = mapped_column(String(200), nullable=False)
    analyst_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    original_filename: Mapped[str] = mapped_column(String(512), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(512), nullable=False)
    stored_path: Mapped[str] = mapped_column(String(1024), nullable=False)

    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    extension: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)

    detected_type: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    detected_mime: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    detected_extension: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    signature_hex: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)

    md5: Mapped[str] = mapped_column(String(64), nullable=False)
    sha256: Mapped[str] = mapped_column(String(128), nullable=False)

    status: Mapped[str] = mapped_column(String(32), default="complete", nullable=False)

    analysis: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    extracted_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    ocr_available: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    ocr_performed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    analysis_errors: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    indicators: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(JSON, nullable=True)

    report_path: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    analyzed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
