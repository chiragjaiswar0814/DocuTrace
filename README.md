# DocuTrace

DocuTrace is a **local** Document Forensics Analyzer designed for educational and review workflows.
It inspects PDFs, DOCX files, and scanned document images to extract metadata, compute file fingerprints,
identify heuristic forensic indicators, and generate print-friendly structured reports.

All processing is performed locally. The application does **not** use external APIs, cloud services, or paid dependencies.

## Why this is useful

Document review often requires quickly answering questions such as:

- What hashes identify this file?
- Does the filename extension match the file signature?
- What embedded metadata exists (author, producer, timestamps)?
- Does the file look text-based or scan-based?
- Are there anomalies worth reviewing (indicators)?

DocuTrace provides a practical local workbench for these tasks.

## Major features

- Case management with local history (SQLite)
- Upload PDFs, DOCX, and common scanned image formats (PNG/JPG/TIFF)
- File fingerprinting:
  - MD5 / SHA-256
  - File signature bytes
  - Detected MIME/type
  - Extension mismatch flagging
- Metadata extraction:
  - PDF document info fields
  - DOCX core properties
  - Image EXIF when available
- Content extraction:
  - PDF and DOCX text extraction
  - Optional OCR for images when available
- Forensic indicators:
  - Timestamp anomalies
  - Missing common metadata fields
  - Multiple software traces (where detectable)
  - Extension/type mismatch
  - Clear labeling as indicators (not proof)
- Structured HTML report per case (print-friendly)
- Demo mode using locally generated sample documents

## Architecture summary

- **Backend:** FastAPI
- **Frontend:** Jinja2 templates + Bootstrap (dark UI)
- **Database:** SQLite (auto-initialized on first run)
- **Parsers:** pypdf, python-docx, Pillow
- **Optional OCR:** pytesseract + system `tesseract` (optional)

## Folder structure

- `app/` - FastAPI app, DB models, analysis pipeline
- `templates/` - Jinja2 pages and report template
- `static/` - CSS/JS assets
- `instance/` - SQLite database (created on first run)
- `uploads/` - stored uploads (created on first run)
- `generated/` - generated HTML reports (created on first run)
- `sample_data/` - demo sample documents (generated on first run)
- `tests/` - pytest tests

## Linux setup (exact commands)

```bash
git clone <your-repo-url>
cd DocuTrace

python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt

# Run
bash run.sh

# Or with Make
make install
make run
```

Then open:

- `http://127.0.0.1:8000/`

## OCR (optional)

DocuTrace works without OCR. If you want OCR for scanned images:

```bash
sudo apt-get update
sudo apt-get install -y tesseract-ocr

pip install pytesseract
```

If OCR is not installed, the UI will show a clear message and the rest of the analysis will still work.

## Demo mode

The dashboard includes a **Demo mode** panel. Clicking **Analyze** on a sample will:

- Generate local sample documents (if not already present)
- Create a case in SQLite
- Open the case detail view

## Troubleshooting

- **Port already in use**
  - Run with a different port:
    - `python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload`

- **Pillow TIFF support issues**
  - Ensure you are using a recent Pillow wheel.

- **Password-protected PDF**
  - DocuTrace will record an indicator and proceed with partial extraction.

## Future improvements

- OCR for image-based PDFs via local render + OCR (optional)
- Additional parsers (ODT, XLSX)
- More robust metadata normalization and timeline views
- Side-by-side metadata comparisons between revisions
- Export report bundles with associated uploaded file fingerprints
