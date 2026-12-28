import json
import sys
from pathlib import Path

from pydantic import ValidationError

from extractor import PDFExtractionError, extract_text
from llm_client import LLMError, extract_invoice_fields
from schemas import Invoice
from storage import save_invoice
from validator import all_verified, ground_invoice

OUTPUT_DIR = Path("output")


def process(path: str) -> dict:
    audit = {"file": path}
    try:
        text = extract_text(path)
        data = extract_invoice_fields(text)
        audit["extracted"] = data
        invoice = Invoice.model_validate(data)
    except (FileNotFoundError, PDFExtractionError) as exc:
        audit.update(status="pdf_error", error=str(exc))
    except LLMError as exc:
        audit.update(status="llm_error", error=str(exc))
    except ValidationError as exc:
        errors = [f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()]
        audit.update(status="schema_error", error=errors)
    else:
        report = ground_invoice(data, text)
        audit["grounding"] = report
        if not all_verified(report):
            audit["status"] = "unverified"
        elif save_invoice(invoice):
            audit["status"] = "saved"
        else:
            audit["status"] = "duplicate"
    return audit


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: python main.py <invoice.pdf>")

    audit = process(sys.argv[1])

    OUTPUT_DIR.mkdir(exist_ok=True)
    report_path = OUTPUT_DIR / f"{Path(sys.argv[1]).stem}_audit.json"
    report_path.write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Status: {audit['status']}\nReport: {report_path}")


if __name__ == "__main__":
    main()