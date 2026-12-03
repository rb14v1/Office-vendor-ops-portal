from pydantic import BaseModel, Field

from app.models.constants import RosterStatus, Shift
from app.schemas.common import EmployeeCode, PersonName, PickupPoint, PlaceName, TodayOrLaterDate, VehicleNumber

SHIFT_START_PATTERN = r"^([01]\d|2[0-3]):[0-5]\d$"


class RosterIn(BaseModel):
    employee_name: PersonName
    employee_code: EmployeeCode
    route_zone: PlaceName
    shift: Shift
    shift_start: str = Field(pattern=SHIFT_START_PATTERN)
    pickup_point: PickupPoint
    travel_date: TodayOrLaterDate
    vendor_id: str | None = None
    vehicle_no: VehicleNumber | None = None


class RosterStatusIn(BaseModel):
    status: RosterStatus
    vendor_id: str | None = None
    vehicle_no: VehicleNumber | None = None
