from enum import StrEnum, auto


class Role(StrEnum):
    admin = auto()
    ops_manager = auto()
    employee = auto()
    viewer = auto()


class VendorCategory(StrEnum):
    catering = auto()
    pantry = auto()
    cab_transport = auto()
    housekeeping = auto()
    it_facility = auto()


class SlaStatus(StrEnum):
    active = auto()
    expiring_soon = auto()
    paused = auto()


class ItemCategory(StrEnum):
    coffee = auto()
    tea = auto()
    snacks = auto()
    water = auto()
    tissues = auto()
    cleaning = auto()
    other = auto()


class Shift(StrEnum):
    morning = auto()
    general = auto()
    evening = auto()
    late_night = auto()


class RosterStatus(StrEnum):
    requested = auto()
    assigned = auto()
    completed = auto()
    cancelled = auto()


class PaymentStatus(StrEnum):
    pending = auto()
    approved = auto()
    paid = auto()


ADMIN_ROLES = (Role.admin,)
WRITE_ROLES = (Role.admin, Role.ops_manager)
REQUEST_ROLES = (Role.admin, Role.ops_manager, Role.employee)

COLLECTIONS = ("users", "vendors", "supply_items", "restock_orders", "rosters", "invoices")
