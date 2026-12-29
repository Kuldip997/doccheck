# DocCheck: PDF Invoice Extractor and Grounding Validator

A command-line tool that extracts invoice fields from a PDF using an LLM and
saves them only if they pass schema validation and source-text grounding.

## Architecture
PDF -> text -> LLM -> schema check -> grounding check -> SQLite + JSON report

| File | Role |
|---|---|
| `extractor.py` | Reads PDF text with pdfplumber |
| `llm_client.py` | Calls the Groq API with timeouts and retries |
| `schemas.py` | Validates fields and types with Pydantic |
| `validator.py` | Checks each value against the PDF text |
| `storage.py` | Saves verified invoices to SQLite |
| `main.py` | Runs the pipeline and writes the audit report |

## Setup (Windows PowerShell)
```powershell
git clone https://github.com/Kuldip997/doccheck.git
cd doccheck
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
Create a `.env` file containing `GROQ_API_KEY=your_key`.

## Usage
```powershell
python main.py samples\invoice_clean_1.pdf
```
The report is written to `output\invoice_clean_1_audit.json`.

Example report (shortened):
```json
{
  "file": "samples\\invoice_clean_1.pdf",
  "extracted": {"invoice_number": "INV-2026-1001", "total_amount": "12550.00"},
  "grounding": {"invoice_number": "verified", "total_amount": "verified"},
  "status": "saved"
}
```

## Failure cases
| Status | Cause | Saved? |
|---|---|---|
| `pdf_error` | Missing, corrupted or image-only PDF | No |
| `llm_error` | Missing key, API failure or unusable reply | No |
| `schema_error` | Missing or wrong-type field | No |
| `unverified` | A value is not found in the PDF | No |
| `duplicate` | Same vendor and invoice number already stored | No |

## Testing
Run `python -m pytest -v`. Result: **7 passed**.
- Automated: valid invoice, missing field, hallucinated total, empty PDF,
  corrupted PDF, API 429 and 500.
- Pipeline tests use a fake PDF reader and LLM. API tests use a fake request.
- Manual: live API run, duplicate run, messy invoice, corrupted PDF, invalid key.

## Limitations
- Grounding checks that a value exists, not that it belongs to that field.
- Scanned pages are not read (no OCR).
- Complex table layouts or wrapped text may cause false `unverified` results.
- Invoice text is sent to a third-party API, so use non-sensitive documents.