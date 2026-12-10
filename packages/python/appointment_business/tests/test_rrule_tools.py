from datetime import UTC, datetime

import pytest

from appointment_business.tools.rrule_tools import RRuleTools


def _ms(
    year: int,
    month: int,
    day: int,
    hour: int = 0,
    minute: int = 0,
) -> int:
    return int(
        datetime(
            year, month, day, hour, minute, tzinfo=UTC
        ).timestamp()
        * 1000
    )


@pytest.mark.parametrize(
    "rrule,expected",
    [
        (None, True),
        ("FREQ=DAILY", True),
        ("FREQ=WEEKLY;INTERVAL=2;COUNT=10", True),
        ("", False),
        ("   ", False),
        ("FREQ=BOGUS", False),
        ("esto no es una rrule", False),
    ],
)
def test_is_valid(rrule: str | None, expected: bool) -> None:
    assert RRuleTools.is_valid(rrule) is expected


def test_expand_daily_occurrences_in_window() -> None:
    start = _ms(2026, 1, 1, 9)
    occurrences = RRuleTools.expand(
        "FREQ=DAILY;COUNT=5",
        dtstart_ms=start,
        window_start_ms=_ms(2026, 1, 1),
        window_end_ms=_ms(2026, 1, 10),
    )

    assert len(occurrences) == 5
    assert occurrences[0] == start
    assert occurrences == sorted(occurrences)


def test_expand_respects_window_boundaries() -> None:
    start = _ms(2026, 1, 1, 9)
    occurrences = RRuleTools.expand(
        "FREQ=DAILY;COUNT=5",
        dtstart_ms=start,
        window_start_ms=_ms(2026, 1, 2),
        window_end_ms=_ms(2026, 1, 3, 23, 59),
    )

    assert occurrences == [_ms(2026, 1, 2, 9), _ms(2026, 1, 3, 9)]


def test_expand_respects_exdate() -> None:
    start = _ms(2026, 1, 1, 9)
    occurrences = RRuleTools.expand(
        "FREQ=DAILY;COUNT=5",
        dtstart_ms=start,
        window_start_ms=_ms(2026, 1, 1),
        window_end_ms=_ms(2026, 1, 10),
        exdate_ms=[_ms(2026, 1, 2, 9), _ms(2026, 1, 4, 9)],
    )

    assert occurrences == [
        _ms(2026, 1, 1, 9),
        _ms(2026, 1, 3, 9),
        _ms(2026, 1, 5, 9),
    ]


def test_expand_weekly_series() -> None:
    start = _ms(2026, 1, 5, 9)  # Monday
    occurrences = RRuleTools.expand(
        "FREQ=WEEKLY;COUNT=3;BYDAY=MO",
        dtstart_ms=start,
        window_start_ms=_ms(2026, 1, 1),
        window_end_ms=_ms(2026, 2, 1),
    )

    assert occurrences == [
        _ms(2026, 1, 5, 9),
        _ms(2026, 1, 12, 9),
        _ms(2026, 1, 19, 9),
    ]


def test_expand_returns_empty_for_invalid_rrule() -> None:
    assert (
        RRuleTools.expand(
            "FREQ=BOGUS",
            dtstart_ms=_ms(2026, 1, 1),
            window_start_ms=_ms(2026, 1, 1),
            window_end_ms=_ms(2026, 1, 10),
        )
        == []
    )


def test_expand_returns_empty_for_none_or_reversed_window() -> None:
    assert (
        RRuleTools.expand(
            None,
            dtstart_ms=_ms(2026, 1, 1),
            window_start_ms=_ms(2026, 1, 1),
            window_end_ms=_ms(2026, 1, 10),
        )
        == []
    )
    assert (
        RRuleTools.expand(
            "FREQ=DAILY",
            dtstart_ms=_ms(2026, 1, 1),
            window_start_ms=_ms(2026, 1, 10),
            window_end_ms=_ms(2026, 1, 1),
        )
        == []
    )
