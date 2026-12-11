from datetime import UTC, datetime

from dateutil.rrule import rrulestr


class RRuleTools:
    """Utilidades puras para validar y expandir reglas iCalendar (RRULE)."""

    @staticmethod
    def is_valid(rrule: str | None) -> bool:
        """``None``/vacío representa ausencia de recurrencia (válido).

        Cualquier sintaxis inválida se reporta como ``False`` sin lanzar.
        """
        if rrule is None:
            return True
        if not isinstance(rrule, str) or not rrule.strip():
            return False

        try:
            rrulestr(
                rrule,
                dtstart=datetime(1970, 1, 1, tzinfo=UTC),
            )
        except Exception:  # noqa: BLE001
            return False
        return True

    @staticmethod
    def expand(
        rrule: str | None,
        dtstart_ms: int,
        window_start_ms: int,
        window_end_ms: int,
        exdate_ms: list[int] | None = None,
    ) -> list[int]:
        """Expande ``rrule`` a timestamps Unix (ms) dentro de la ventana.

        Las fechas se interpretan siempre en UTC. ``exdate_ms`` elimina
        ocurrencias puntuales además de las declaradas dentro de la RRULE.
        Ante una regla inválida o una ventana inconsistente retorna ``[]``.
        """
        if rrule is None or not RRuleTools.is_valid(rrule):
            return []
        if window_end_ms < window_start_ms:
            return []

        try:
            dtstart = datetime.fromtimestamp(
                dtstart_ms / 1000, tz=UTC
            )
            window_start = datetime.fromtimestamp(
                window_start_ms / 1000, tz=UTC
            )
            window_end = datetime.fromtimestamp(
                window_end_ms / 1000, tz=UTC
            )

            rule = rrulestr(rrule, dtstart=dtstart)
            occurrences = rule.between(window_start, window_end, inc=True)

            excluded = set(exdate_ms or [])
            result: list[int] = []
            for occurrence in occurrences:
                if occurrence.tzinfo is None:
                    occurrence = occurrence.replace(tzinfo=UTC)
                occurrence_ms = int(occurrence.timestamp() * 1000)
                if occurrence_ms not in excluded:
                    result.append(occurrence_ms)

            return sorted(set(result))
        except Exception:  # noqa: BLE001
            return []
