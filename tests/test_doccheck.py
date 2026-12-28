from contextlib import closing
import sqlite3

import pytest
from PIL import Image

import llm_client
import main
from extractor import PDFExtractionError, extract_text
from storage import save_invoice

SOURCE = """Apex Tech Supplies
Invoice INV-1 Date 2026-12-10
Mouse 2 600.00 1,200.00
Total 1,200.00"""


def make_data(**changes):
    data = {
        "invoice_number": "INV-1",
        "date": "2026-12-10",
        "vendor_name": "Apex Tech Supplies",
        "line_items": [{"description": "Mouse", "quantity": "2",
                        "unit_price": "600.00", "amount": "1200.00"}],
        "total_amount": "1200.00",
    }
    return {**data, **changes}


def run_pipeline(monkeypatch, tmp_path, data):
    """Run main.process with a fake PDF reader, fake LLM and temporary database."""
    db = str(tmp_path / "test.db")
    monkeypatch.setattr(main, "extract_text", lambda path: SOURCE)
    monkeypatch.setattr(main, "extract_invoice_fields", lambda text: data)
    monkeypatch.setattr(main, "save_invoice", lambda inv: save_invoice(inv, db))
    return main.process("fake.pdf"), db


def test_valid_invoice_is_saved(monkeypatch, tmp_path):
    audit, db = run_pipeline(monkeypatch, tmp_path, make_data())
    assert audit["status"] == "saved"
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute("SELECT COUNT(*) FROM invoices").fetchone()[0] == 1


def test_missing_field_fails_schema(monkeypatch, tmp_path):
    audit, _ = run_pipeline(monkeypatch, tmp_path, make_data(invoice_number=None))
    assert audit["status"] == "schema_error"


def test_hallucinated_total_is_not_saved(monkeypatch, tmp_path):
    audit, db = run_pipeline(monkeypatch, tmp_path, make_data(total_amount="9999.00"))
    assert audit["status"] == "unverified"
    assert audit["grounding"]["total_amount"] == "unverified"
    assert not (tmp_path / "test.db").exists()

def test_empty_pdf_raises(tmp_path):
    path = tmp_path / "blank.pdf"
    Image.new("RGB", (200, 200), "white").save(path, "PDF")
    with pytest.raises(PDFExtractionError, match="No selectable text"):
        extract_text(str(path))


def test_corrupted_pdf_raises(tmp_path):
    path = tmp_path / "broken.pdf"
    path.write_bytes(b"this is not a pdf")
    with pytest.raises(PDFExtractionError, match="Could not read"):
        extract_text(str(path))

@pytest.mark.parametrize("status", [429, 500])
def test_api_failure_retries_then_raises(monkeypatch, status):
    calls = []

    class FakeResponse:
        status_code = status
        text = "fake error"
        headers = {}

    def fake_post(*args, **kwargs):
        calls.append(1)
        return FakeResponse()

    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setattr(llm_client.requests, "post", fake_post)
    monkeypatch.setattr(llm_client.time, "sleep", lambda seconds: None)

    with pytest.raises(llm_client.LLMError, match=str(status)):
        llm_client.extract_invoice_fields("some text")
    assert len(calls) == llm_client.MAX_ATTEMPTS