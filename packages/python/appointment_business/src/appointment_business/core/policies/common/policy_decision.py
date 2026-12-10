from dataclasses import dataclass


@dataclass(frozen=True)
class PolicyDecision:
    """Resultado puro de una validación de negocio.

    ``allowed`` indica si la acción está permitida. Cuando se deniega, ``code``
    identifica el motivo de forma estable y ``reason`` lo describe para humanos.
    """

    allowed: bool
    code: str | None = None
    reason: str | None = None

    @classmethod
    def allow(cls) -> "PolicyDecision":
        return cls(allowed=True)

    @classmethod
    def deny(cls, code: str, reason: str) -> "PolicyDecision":
        return cls(allowed=False, code=code, reason=reason)
