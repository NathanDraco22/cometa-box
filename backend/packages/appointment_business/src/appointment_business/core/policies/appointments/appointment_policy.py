from collections.abc import Sequence
from dataclasses import dataclass
from typing import ClassVar

from appointment_business.core.policies.common import PolicyDecision
from appointment_business.tools.rrule_tools import RRuleTools


@dataclass(frozen=True)
class AppointmentPolicy:
    """Decisiones puras sobre una cita: tiempos, recurrencia, solape y estado."""

    status: str
    start_at: int
    end_at: int
    rrule: str | None = None
    is_deleted: bool = False
    is_recurrence_exception: bool = False

    ACTIVE_OVERLAP_STATUSES: ClassVar[frozenset[str]] = frozenset(
        {"scheduled", "confirmed"}
    )
    ALLOWED_TRANSITIONS: ClassVar[dict[str, frozenset[str]]] = {
        "scheduled": frozenset({"confirmed", "cancelled", "no_show"}),
        "confirmed": frozenset({"completed", "cancelled", "no_show"}),
        "completed": frozenset(),
        "cancelled": frozenset(),
        "no_show": frozenset(),
    }
    TERMINAL_STATUSES: ClassVar[frozenset[str]] = frozenset(
        {"completed", "cancelled", "no_show"}
    )

    def validate_time_range(
        self, start_at: int, end_at: int
    ) -> PolicyDecision:
        if end_at <= start_at:
            return PolicyDecision.deny(
                code="INVALID_TIME_RANGE",
                reason="La hora de fin debe ser posterior a la hora de inicio.",
            )
        return PolicyDecision.allow()

    def validate_rrule(self, rrule: str | None) -> PolicyDecision:
        if rrule is None:
            return PolicyDecision.allow()
        if not RRuleTools.is_valid(rrule):
            return PolicyDecision.deny(
                code="INVALID_RRULE",
                reason="La regla de recurrencia RRULE no es válida.",
            )
        return PolicyDecision.allow()

    def is_recurring(self) -> bool:
        return bool(self.rrule and self.rrule.strip())

    def is_exception_occurrence(self) -> bool:
        """Una ocurrencia excepcional pertenece a una serie pero no la repite."""
        return self.is_recurrence_exception

    def is_active_for_overlap(self) -> bool:
        return (
            not self.is_deleted
            and self.status in self.ACTIVE_OVERLAP_STATUSES
        )

    def has_overlap(
        self,
        candidate_start: int,
        candidate_end: int,
        existing_ranges: Sequence[tuple[int, int]],
    ) -> bool:
        """Intersección semiabierta ``[start, end)`` con algún rango existente."""
        for existing_start, existing_end in existing_ranges:
            if candidate_start < existing_end and candidate_end > existing_start:
                return True
        return False

    def can_transition_status(self, next_status: str) -> PolicyDecision:
        if self.status not in self.ALLOWED_TRANSITIONS:
            return PolicyDecision.deny(
                code="INVALID_STATUS_TRANSITION",
                reason=f"Estado actual desconocido: {self.status}.",
            )
        if self.status in self.TERMINAL_STATUSES:
            return PolicyDecision.deny(
                code="TERMINAL_STATUS",
                reason=f"El estado '{self.status}' no admite transiciones.",
            )
        if next_status not in self.ALLOWED_TRANSITIONS[self.status]:
            return PolicyDecision.deny(
                code="INVALID_STATUS_TRANSITION",
                reason=(
                    f"No se puede pasar de '{self.status}' a "
                    f"'{next_status}'."
                ),
            )
        return PolicyDecision.allow()
