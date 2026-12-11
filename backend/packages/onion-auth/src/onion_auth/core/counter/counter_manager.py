from typing import Any

from onion_auth.protocols import CountersRepositoryProtocol


class CounterManager:
    """Genera correlativos secuenciales formateados (p. ej. '0001', '0002')."""

    def __init__(self, counters_repository: CountersRepositoryProtocol) -> None:
        self.counters_repository = counters_repository

    async def next_number(
        self,
        counter_name: str,
        *,
        prefix: str = "",
        width: int = 4,
        tenant_id: str | None = None,
        period: str | None = None,
        session: Any = None,
    ) -> str:
        """Incrementa el contador de forma atómica y devuelve el valor formateado."""
        key = self._build_key(counter_name, tenant_id, period)
        counter = await self.counters_repository.increment_counter(key, session)
        return f"{prefix}{counter.value:0{width}d}"

    async def next_user_id(
        self,
        *,
        counter_name: str = "userId",
        prefix: str = "",
        width: int = 4,
        tenant_id: str | None = None,
        session: Any = None,
    ) -> str:
        """Genera el siguiente ID de usuario secuencial ('0001', '0002', ...)."""
        return await self.next_number(
            counter_name,
            prefix=prefix,
            width=width,
            tenant_id=tenant_id,
            session=session,
        )

    @staticmethod
    def _build_key(
        counter_name: str,
        tenant_id: str | None,
        period: str | None,
    ) -> str:
        parts = [part for part in (tenant_id, counter_name, period) if part]
        return ":".join(parts)
