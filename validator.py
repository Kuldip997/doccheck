import re
from decimal import Decimal, InvalidOperation

from schemas import clean_number

VERIFIED = "verified"
UNVERIFIED = "unverified"
NUMBER_PATTERN = re.compile(r"\d[\d,]*(?:\.\d+)?")


def normalize(text) -> str:
    """Collapse extra spaces and ignore upper/lower case."""
    return " ".join(str(text).split()).casefold()


def numbers_in(text: str) -> set[Decimal]:
    """Every number in the source, with commas removed."""
    return {Decimal(n.replace(",", "")) for n in NUMBER_PATTERN.findall(text)}

def check_text(value, source: str) -> str:
    if value is None or not normalize(value):
        return UNVERIFIED
    pattern = rf"(?<![\w-]){re.escape(normalize(value))}(?![\w-])"
    return VERIFIED if re.search(pattern, source) else UNVERIFIED


def check_number(value, numbers: set[Decimal]) -> str:
    try:
        number = Decimal(clean_number(str(value)))
    except InvalidOperation:
        return UNVERIFIED
    return VERIFIED if number in numbers else UNVERIFIED

def ground_invoice(data: dict, raw_text: str) -> dict:
    source = normalize(raw_text)
    numbers = numbers_in(raw_text)
    report = {}

    for field in ("invoice_number", "date", "vendor_name"):
        report[field] = check_text(data.get(field), source)

    report["total_amount"] = check_number(data.get("total_amount"), numbers)

    items = data.get("line_items") or []
    if not items:
        report["line_items"] = UNVERIFIED

    for i, item in enumerate(items):
        prefix = f"line_items[{i}]"
        report[f"{prefix}.description"] = check_text(item.get("description"), source)
        report[f"{prefix}.amount"] = check_number(item.get("amount"), numbers)
        for field in ("quantity", "unit_price"):
            if item.get(field) is not None:  # optional fields
                report[f"{prefix}.{field}"] = check_number(item[field], numbers)

    return report


def all_verified(report: dict) -> bool:
    return all(status == VERIFIED for status in report.values())


if __name__ == "__main__":
    source = """Apex Tech Supplies
Invoice: INV-10  Date: 2026-12-10
Mouse 2 600 1,200
Total: 1,200.00"""

    data = {
        "invoice_number": "INV-1",  # wrong
        "date": "2026-12-10",
        "vendor_name": "Apex Tech Supplies",
        "line_items": [{"description": "Mouse", "quantity": "2",
                        "unit_price": "600", "amount": "1200"}],
        "total_amount": "1500",  # hallucinated
    }

    report = ground_invoice(data, source)
    for field, status in report.items():
        print(f"{field}: {status}")
    print("All verified:", all_verified(report))