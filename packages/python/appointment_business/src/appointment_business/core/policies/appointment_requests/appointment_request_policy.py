from dataclasses import dataclass

from appointment_business.core.policies.common import PolicyDecision


@dataclass(frozen=True)
class AppointmentRequestPolicy:
    """Decisiones puras sobre una solicitud de cita entrante."""

    status: str

    def can_approve(self) -> PolicyDecision:
        if self.status != "pending":
            return PolicyDecision.deny(
                code="REQUEST_NOT_PENDING",
                reason=(
                    "Solo las solicitudes pendientes pueden aprobarse "
                    f"(estado actual: {self.status})."
                ),
            )
        return PolicyDecision.allow()

    def can_reject(self) -> PolicyDecision:
        if self.status != "pending":
            return PolicyDecision.deny(
                code="REQUEST_NOT_PENDING",
                reason=(
                    "Solo las solicitudes pendientes pueden rechazarse "
                    f"(estado actual: {self.status})."
                ),
            )
        return PolicyDecision.allow()
