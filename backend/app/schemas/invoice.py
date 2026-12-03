from datetime import date

from pydantic import BaseModel, Field, model_validator

from app.models.constants import PaymentStatus

INVOICE_NUMBER_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9/_-]{2,39}$"


class InvoiceIn(BaseModel):
    invoice_number: str = Field(pattern=INVOICE_NUMBER_PATTERN)
    vendor_id: str
    billing_period_start: date
    billing_period_end: date
    amount_inr: float = Field(gt=0, le=100_000_000)
    due_date: date
    notes: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def check_billing_period(self) -> "InvoiceIn":
        if self.billing_period_end < self.billing_period_start:
            raise ValueError("billing_period_end must be on or after billing_period_start")
        return self


class InvoiceUpdate(BaseModel):
    amount_inr: float | None = Field(default=None, gt=0, le=100_000_000)
    due_date: date | None = None
    notes: str | None = Field(default=None, max_length=500)


class PaymentStatusIn(BaseModel):
    payment_status: PaymentStatus
