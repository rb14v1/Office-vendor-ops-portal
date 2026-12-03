from datetime import date

from pydantic import BaseModel, Field

from app.models.constants import SlaStatus, VendorCategory
from app.schemas.common import PersonName, PhoneNumber, TodayOrLaterDate, VendorName, WorkEmail


class VendorIn(BaseModel):
    name: VendorName
    category: VendorCategory
    sla_status: SlaStatus
    renewal_date: TodayOrLaterDate
    contact_name: PersonName
    contact_phone: PhoneNumber
    contact_email: WorkEmail
    rating: float | None = Field(default=None, ge=0, le=5)


class VendorUpdate(BaseModel):
    name: VendorName | None = None
    category: VendorCategory | None = None
    sla_status: SlaStatus | None = None
    renewal_date: date | None = None
    contact_name: PersonName | None = None
    contact_phone: PhoneNumber | None = None
    contact_email: WorkEmail | None = None
    rating: float | None = Field(default=None, ge=0, le=5)
