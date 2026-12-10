from dataclasses import dataclass

from appointment_business.core.policies.common import PolicyDecision


@dataclass(frozen=True, init=False)
class UserPolicy:
    """Decisiones puras de autorización sobre un usuario.

    ``can_receive_appointments`` se recibe como bandera del usuario, pero también
    existe como método de negocio (que además exige que el usuario esté activo).
    Por eso la bandera se almacena internamente como ``receives_appointments`` y
    el constructor conserva el nombre público ``can_receive_appointments``.
    """

    user_id: str
    role: str
    access_level: int
    receives_appointments: bool
    is_active: bool
    is_deleted: bool

    def __init__(
        self,
        user_id: str,
        role: str,
        access_level: int,
        can_receive_appointments: bool = False,
        is_active: bool = True,
        is_deleted: bool = False,
    ) -> None:
        object.__setattr__(self, "user_id", user_id)
        object.__setattr__(self, "role", role)
        object.__setattr__(self, "access_level", access_level)
        object.__setattr__(
            self, "receives_appointments", can_receive_appointments
        )
        object.__setattr__(self, "is_active", is_active)
        object.__setattr__(self, "is_deleted", is_deleted)

    @property
    def is_usable(self) -> bool:
        """El usuario puede operar: está activo y no fue eliminado."""
        return self.is_active and not self.is_deleted

    def can_manage_all_appointments(self) -> bool:
        """Admin o nivel de acceso alto puede gestionar cualquier cita."""
        if not self.is_usable:
            return False
        return self.role == "admin" or self.access_level >= 100

    def can_receive_appointments(self) -> bool:
        """El usuario está habilitado y vigente para recibir citas."""
        return self.is_usable and self.receives_appointments

    def can_modify_appointment(
        self, assigned_user_id: str
    ) -> PolicyDecision:
        """Puede modificar la cita asignada a ``assigned_user_id``."""
        if self.is_deleted:
            return PolicyDecision.deny(
                code="USER_DELETED",
                reason="El usuario fue eliminado.",
            )
        if not self.is_active:
            return PolicyDecision.deny(
                code="USER_INACTIVE",
                reason="El usuario está inactivo.",
            )
        if self.can_manage_all_appointments():
            return PolicyDecision.allow()
        if assigned_user_id == self.user_id:
            return PolicyDecision.allow()
        return PolicyDecision.deny(
            code="APPOINTMENT_NOT_ASSIGNED",
            reason="La cita no está asignada a este usuario.",
        )
