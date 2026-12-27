from pathlib import Path 
import pdfplumber

class PDFExtractionError(Exception):
    """Raised when text cannot be extracted from a PDF."""


def extract_text(path: str) -> str:
    pdf_path =Path(path)

    if not pdf_path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    try:
        with pdfplumber.open(pdf_path) as pdf:
            pages_text =[]
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    pages_text.append(text)
    except Exception as exc:
        raise PDFExtractionError(f"Could not read PDF '{path}': {exc}") from exc

    full_text = "\n".join(pages_text).strip()

    if not full_text:
        raise PDFExtractionError(f"No selectable text founf in '{path}' (image-only or empty).")

    return full_text


