import re
from datetime import date, datetime, timezone
from typing import Annotated

from pydantic import AfterValidator, EmailStr, Field

ALLOWED_EMAIL_TLDS = {"in", "com", "org"}
PERSON_NAME_RE = re.compile(r"[A-Za-z]+(?: [A-Za-z]+)*")
VENDOR_NAME_RE = re.compile(r"[A-Za-z0-9]+(?: [A-Za-z0-9]+)*")
PHONE_RE = re.compile(r"[0-9]{10}")


def _check_person_name(value: str) -> str:
    if not PERSON_NAME_RE.fullmatch(value):
        raise ValueError("Name may contain letters and single spaces only (no digits or symbols)")
    return value


def _check_vendor_name(value: str) -> str:
    if not VENDOR_NAME_RE.fullmatch(value):
        raise ValueError("Vendor name may contain letters, digits and single spaces only (no symbols)")
    return value


def _check_work_email(value: str) -> str:
    if value.rsplit(".", 1)[-1].lower() not in ALLOWED_EMAIL_TLDS:
        raise ValueError("Email must end in .in, .com or .org")
    return value


def _check_phone(value: str) -> str:
    if not PHONE_RE.fullmatch(value):
        raise ValueError("Phone number must be exactly 10 digits")
    return value


def _check_not_past(value: date) -> date:
    if value < datetime.now(timezone.utc).date():
        raise ValueError("Renewal date cannot be in the past")
    return value


PersonName = Annotated[str, Field(min_length=2, max_length=80), AfterValidator(_check_person_name)]
VendorName = Annotated[str, Field(min_length=2, max_length=120), AfterValidator(_check_vendor_name)]
WorkEmail = Annotated[EmailStr, AfterValidator(_check_work_email)]
PhoneNumber = Annotated[str, AfterValidator(_check_phone)]
TodayOrLaterDate = Annotated[date, AfterValidator(_check_not_past)]
