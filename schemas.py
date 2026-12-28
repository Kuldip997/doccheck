import re
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, Field, StringConstraints, ValidationError


def clean_number(value):
    """Turn '₹1,200' or 'Rs. 1,200.00' into a plain number string."""
    if isinstance(value, str):
        return re.sub(r"(?i)rs\.?|inr|₹|\$|,|\s", "", value)
    return value


Money = Annotated[Decimal, BeforeValidator(clean_number)]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]

class LineItem(BaseModel):
    description: Text
    quantity: Money | None = None
    unit_price: Money | None = None
    amount: Money


class Invoice(BaseModel):
    invoice_number: Text
    date: Text
    vendor_name: Text
    line_items: list[LineItem] = Field(min_length=1)
    total_amount: Money

if __name__ == "__main__":
    good = {
        "invoice_number": "INV-1",
        "date": "2026-12-10",
        "vendor_name": "Apex",
        "line_items": [{"description": "Mouse", "amount": "₹1,200"}],
        "total_amount": "Rs. 1,200.00",
    }
    print(Invoice.model_validate(good))

    bad = {**good, "invoice_number": None, "total_amount": "twelve hundred"}
    try:
        Invoice.model_validate(bad)
    except ValidationError as exc:
        print(exc)