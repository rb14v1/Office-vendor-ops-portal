from datetime import date

from pydantic import BaseModel, Field

from app.models.constants import RosterStatus, Shift
from app.schemas.common import PersonName

SHIFT_START_PATTERN = r"^([01]\d|2[0-3]):[0-5]\d$"


class RosterIn(BaseModel):
    employee_name: PersonName
    employee_code: str = Field(min_length=2, max_length=20)
    route_zone: str = Field(min_length=2, max_length=60)
    shift: Shift
    shift_start: str = Field(pattern=SHIFT_START_PATTERN)
    pickup_point: str = Field(min_length=3, max_length=150)
    travel_date: date
    vendor_id: str | None = None
    vehicle_no: str | None = Field(default=None, max_length=20)


class RosterStatusIn(BaseModel):
    status: RosterStatus
    vendor_id: str | None = None
    vehicle_no: str | None = Field(default=None, max_length=20)
