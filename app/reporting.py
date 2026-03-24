from __future__ import annotations

from datetime import datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from .config import BASE_DIR, GENERATED_DIR
from .models import Case
from .util import human_bytes


_env = Environment(
    loader=FileSystemLoader(str(BASE_DIR / "templates")),
    autoescape=select_autoescape(["html", "xml"]),
)


def write_case_report(case: Case) -> Path:
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)

    template = _env.get_template("report.html")
    html = template.render(
        app_name="DocuTrace",
        case=case,
        analysis=case.analysis or {},
        extracted_text=case.extracted_text,
        indicators=case.indicators or [],
        errors=case.analysis_errors or [],
        generated_at=datetime.utcnow(),
        human_bytes=human_bytes,
    )

    report_path = GENERATED_DIR / f"case_{case.id}_report.html"
    report_path.write_text(html, encoding="utf-8")
    return report_path
