from fastapi.testclient import TestClient


def test_index_renders():
    from app.main import app

    with TestClient(app) as client:
        r = client.get("/")
        assert r.status_code == 200
        assert "DocuTrace" in r.text


def test_demo_data_generation_and_analysis():
    from app.demo_data import get_sample_path, ensure_sample_data
    from app.analyzer.analyze import analyze_path

    ensure_sample_data()
    p = get_sample_path("text_pdf")

    head = p.read_bytes()[:4096]
    analysis, extracted_text, indicators, errors, detected_type, *_ = analyze_path(
        path=p,
        provided_extension="pdf",
        head_bytes=head,
        enable_ocr=False,
    )

    assert detected_type == "pdf"
    assert analysis["detected"]["type"] == "pdf"
    assert isinstance(indicators, list)
    assert isinstance(errors, list)
    assert extracted_text is None or isinstance(extracted_text, str)
