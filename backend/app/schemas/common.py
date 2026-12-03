import re
from datetime import date, datetime, timezone
from typing import Annotated, Callable

from pydantic import AfterValidator, EmailStr, Field

ALLOWED_EMAIL_TLDS = {"in", "com", "org"}
LETTERS_AND_SPACES = re.compile(r"[A-Za-z]+(?: [A-Za-z]+)*")
ALNUM_AND_SPACES = re.compile(r"[A-Za-z0-9]+(?: [A-Za-z0-9]+)*")
ALNUM_ONLY = re.compile(r"[A-Za-z0-9]+")
LETTERS_ONLY = re.compile(r"[A-Za-z]+")
VEHICLE_NUMBER = re.compile(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*")
PHONE_RE = re.compile(r"[0-9]{10}")


def _matches(regex: re.Pattern, message: str) -> Callable[[str], str]:
    def check(value: str) -> str:
        if not regex.fullmatch(value):
            raise ValueError(message)
        return value

    return check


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
        raise ValueError("Date cannot be in the past")
    return value


NO_SYMBOLS = "may contain letters, digits and single spaces only (no symbols)"

PersonName = Annotated[
    str,
    Field(min_length=2, max_length=80),
    AfterValidator(_matches(LETTERS_AND_SPACES, "Name may contain letters and single spaces only (no digits or symbols)")),
]
ItemName = Annotated[str, Field(min_length=2, max_length=120), AfterValidator(_matches(ALNUM_AND_SPACES, f"Name {NO_SYMBOLS}"))]
VendorName = ItemName
PlaceName = Annotated[
    str,
    Field(min_length=2, max_length=60),
    AfterValidator(_matches(LETTERS_AND_SPACES, "Route zone may contain letters and single spaces only")),
]
PickupPoint = Annotated[
    str,
    Field(min_length=3, max_length=150),
    AfterValidator(_matches(ALNUM_AND_SPACES, f"Pickup point {NO_SYMBOLS}")),
]
EmployeeCode = Annotated[
    str,
    Field(min_length=2, max_length=20),
    AfterValidator(_matches(ALNUM_ONLY, "Employee code may contain letters and digits only")),
]
UnitName = Annotated[
    str,
    Field(min_length=1, max_length=20),
    AfterValidator(_matches(LETTERS_ONLY, "Unit may contain letters only (e.g. pack, can, box)")),
]
VehicleNumber = Annotated[
    str,
    Field(min_length=1, max_length=20),
    AfterValidator(_matches(VEHICLE_NUMBER, "Vehicle number may contain letters, digits and hyphens only")),
]
WorkEmail = Annotated[EmailStr, AfterValidator(_check_work_email)]
PhoneNumber = Annotated[str, AfterValidator(_check_phone)]
TodayOrLaterDate = Annotated[date, AfterValidator(_check_not_past)]
