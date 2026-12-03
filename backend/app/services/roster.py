from app.models.constants import RosterStatus as S
from app.services.errors import InvalidTransition

ALLOWED_TRANSITIONS = {
    S.requested: {S.assigned, S.cancelled},
    S.assigned: {S.completed, S.cancelled},
    S.completed: set(),
    S.cancelled: set(),
}


def ensure_roster_transition(current: str, target: str) -> None:
    if S(target) not in ALLOWED_TRANSITIONS[S(current)]:
        raise InvalidTransition(f"Cannot move roster from {current} to {target}")
