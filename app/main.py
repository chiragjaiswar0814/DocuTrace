from __future__ import annotations

from datetime import datetime
from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session

from .analyzer.analyze import analyze_path
from .analyzer.ocr import get_ocr_status
from .config import APP_NAME, GENERATED_DIR, INSTANCE_DIR, SAMPLE_DATA_DIR, UPLOADS_DIR, BASE_DIR
from .db import init_db
from .demo_data import get_sample_catalog, get_sample_path
from .deps import get_db
from .ingest import StoredUpload, store_existing_path, store_upload
from .models import Case
from .reporting import write_case_report
from .util import human_bytes


app = FastAPI(title=APP_NAME)

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
templates.env.filters["human_bytes"] = human_bytes

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


@app.on_event("startup")
def _startup() -> None:
    INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    SAMPLE_DATA_DIR.mkdir(parents=True, exist_ok=True)

    init_db()

    try:
        from .demo_data import ensure_sample_data

        ensure_sample_data()
    except Exception:
        pass


@app.get("/", response_class=HTMLResponse)
def index(request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    cases = db.execute(select(Case).order_by(Case.created_at.desc())).scalars().all()
    samples = get_sample_catalog()

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "app_name": APP_NAME,
            "cases": cases,
            "samples": samples,
        },
    )


@app.get("/cases/new", response_class=HTMLResponse)
def new_case(request: Request) -> HTMLResponse:
    ocr_status = get_ocr_status()

    return templates.TemplateResponse(
        "upload.html",
        {
            "request": request,
            "app_name": APP_NAME,
            "ocr_status": ocr_status,
            "error": None,
        },
    )


@app.post("/cases/new", response_class=HTMLResponse)
async def create_case(
    request: Request,
    label: str = Form(...),
    analyst_notes: str | None = Form(None),
    enable_ocr: bool = Form(False),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    ocr_status = get_ocr_status()

    try:
        stored: StoredUpload = await store_upload(file)
    except Exception as exc:
        return templates.TemplateResponse(
            "upload.html",
            {
                "request": request,
                "app_name": APP_NAME,
                "ocr_status": ocr_status,
                "error": str(exc),
            },
            status_code=400,
        )

    (
        analysis,
        extracted_text,
        indicators,
        analysis_errors,
        detected_type,
        detected_mime,
        detected_extension,
        sig,
        ocr_available,
        ocr_performed,
        _ocr_reason,
    ) = analyze_path(
        path=stored.stored_path,
        provided_extension=stored.extension,
        head_bytes=stored.head_bytes,
        enable_ocr=enable_ocr,
    )

    status = "complete"
    if detected_type == "unknown":
        status = "unsupported"
    if analysis_errors:
        status = "partial" if status == "complete" else status

    case = Case(
        label=label.strip(),
        analyst_notes=(analyst_notes.strip() if analyst_notes else None),
        original_filename=stored.original_filename,
        stored_filename=stored.stored_filename,
        stored_path=str(stored.stored_path),
        file_size=stored.file_size,
        extension=stored.extension,
        detected_type=detected_type,
        detected_mime=detected_mime,
        detected_extension=detected_extension,
        signature_hex=sig,
        md5=stored.md5,
        sha256=stored.sha256,
        status=status,
        analysis=analysis,
        extracted_text=extracted_text,
        ocr_available=ocr_available,
        ocr_performed=ocr_performed,
        analysis_errors=analysis_errors,
        indicators=indicators,
        analyzed_at=datetime.utcnow(),
    )

    db.add(case)
    db.commit()
    db.refresh(case)

    try:
        report_path = write_case_report(case)
        case.report_path = str(report_path)
        db.commit()
    except Exception:
        pass

    return RedirectResponse(url=f"/cases/{case.id}", status_code=303)


@app.get("/cases/{case_id}", response_class=HTMLResponse)
def case_detail(case_id: int, request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    case = db.get(Case, case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    return templates.TemplateResponse(
        "case_detail.html",
        {
            "request": request,
            "app_name": APP_NAME,
            "case": case,
        },
    )


def _safe_resolve_under(root: Path, target: Path) -> Path:
    root_r = root.resolve()
    target_r = target.resolve()

    if root_r == target_r:
        return target_r

    if root_r not in target_r.parents:
        raise HTTPException(status_code=400, detail="Unsafe path")

    return target_r


@app.get("/cases/{case_id}/download")
def download_original(case_id: int, db: Session = Depends(get_db)) -> FileResponse:
    case = db.get(Case, case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    path = _safe_resolve_under(UPLOADS_DIR, Path(case.stored_path))

    return FileResponse(
        str(path),
        media_type="application/octet-stream",
        filename=case.original_filename,
    )


@app.get("/cases/{case_id}/report", response_class=HTMLResponse)
def view_report(case_id: int, db: Session = Depends(get_db)) -> HTMLResponse:
    case = db.get(Case, case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    if not case.report_path:
        report_path = write_case_report(case)
        case.report_path = str(report_path)
        db.commit()

    report_path = _safe_resolve_under(GENERATED_DIR, Path(case.report_path))

    if not report_path.exists():
        report_path = write_case_report(case)
        case.report_path = str(report_path)
        db.commit()

    return HTMLResponse(report_path.read_text(encoding="utf-8"))


@app.get("/demo/analyze/{sample_key}")
def demo_analyze(sample_key: str, db: Session = Depends(get_db)) -> RedirectResponse:
    try:
        sample_path = get_sample_path(sample_key)
    except KeyError:
        raise HTTPException(status_code=404, detail="Sample not found")

    stored = store_existing_path(sample_path, original_filename=sample_path.name)

    (
        analysis,
        extracted_text,
        indicators,
        analysis_errors,
        detected_type,
        detected_mime,
        detected_extension,
        sig,
        ocr_available,
        ocr_performed,
        _ocr_reason,
    ) = analyze_path(
        path=stored.stored_path,
        provided_extension=stored.extension,
        head_bytes=stored.head_bytes,
        enable_ocr=False,
    )

    status = "complete"
    if detected_type == "unknown":
        status = "unsupported"
    if analysis_errors:
        status = "partial" if status == "complete" else status

    case = Case(
        label=f"Demo: {sample_path.name}",
        analyst_notes="Generated from local sample data.",
        original_filename=stored.original_filename,
        stored_filename=stored.stored_filename,
        stored_path=str(stored.stored_path),
        file_size=stored.file_size,
        extension=stored.extension,
        detected_type=detected_type,
        detected_mime=detected_mime,
        detected_extension=detected_extension,
        signature_hex=sig,
        md5=stored.md5,
        sha256=stored.sha256,
        status=status,
        analysis=analysis,
        extracted_text=extracted_text,
        ocr_available=ocr_available,
        ocr_performed=ocr_performed,
        analysis_errors=analysis_errors,
        indicators=indicators,
        analyzed_at=datetime.utcnow(),
    )

    db.add(case)
    db.commit()
    db.refresh(case)

    try:
        report_path = write_case_report(case)
        case.report_path = str(report_path)
        db.commit()
    except Exception:
        pass

    return RedirectResponse(url=f"/cases/{case.id}", status_code=303)
