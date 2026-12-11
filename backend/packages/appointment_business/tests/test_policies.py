import pytest

from appointment_business.core.policies.appointment_requests import (
    AppointmentRequestPolicy,
)
from appointment_business.core.policies.appointments import AppointmentPolicy
from appointment_business.core.policies.common import PolicyDecision
from appointment_business.core.policies.users import UserPolicy


def test_policy_decision_allow_and_deny() -> None:
    allowed = PolicyDecision.allow()
    denied = PolicyDecision.deny("SOME_CODE", "Algún motivo")

    assert allowed.allowed is True
    assert allowed.code is None
    assert allowed.reason is None
    assert denied.allowed is False
    assert denied.code == "SOME_CODE"
    assert denied.reason == "Algún motivo"


@pytest.mark.parametrize(
    "role,access_level,is_active,is_deleted,expected",
    [
        ("admin", 10, True, False, True),
        ("staff", 100, True, False, True),
        ("staff", 10, True, False, False),
        ("admin", 100, False, False, False),
        ("admin", 100, True, True, False),
    ],
)
def test_user_policy_can_manage_all_appointments(
    role: str,
    access_level: int,
    is_active: bool,
    is_deleted: bool,
    expected: bool,
) -> None:
    policy = UserPolicy(
        user_id="0001",
        role=role,
        access_level=access_level,
        can_receive_appointments=True,
        is_active=is_active,
        is_deleted=is_deleted,
    )

    assert policy.can_manage_all_appointments() is expected


@pytest.mark.parametrize(
    "receives,is_active,is_deleted,expected",
    [
        (True, True, False, True),
        (False, True, False, False),
        (True, False, False, False),
        (True, True, True, False),
    ],
)
def test_user_policy_can_receive_appointments(
    receives: bool,
    is_active: bool,
    is_deleted: bool,
    expected: bool,
) -> None:
    policy = UserPolicy(
        user_id="0001",
        role="staff",
        access_level=10,
        can_receive_appointments=receives,
        is_active=is_active,
        is_deleted=is_deleted,
    )

    assert policy.can_receive_appointments() is expected


@pytest.mark.parametrize(
    "role,access_level,assigned_user_id,expected_allowed,expected_code",
    [
        ("admin", 10, "9999", True, None),
        ("staff", 100, "9999", True, None),
        ("staff", 10, "0001", True, None),
        ("staff", 10, "9999", False, "APPOINTMENT_NOT_ASSIGNED"),
    ],
)
def test_user_policy_can_modify_appointment(
    role: str,
    access_level: int,
    assigned_user_id: str,
    expected_allowed: bool,
    expected_code: str | None,
) -> None:
    policy = UserPolicy(
        user_id="0001",
        role=role,
        access_level=access_level,
        can_receive_appointments=True,
    )

    decision = policy.can_modify_appointment(assigned_user_id)

    assert decision.allowed is expected_allowed
    assert decision.code == expected_code


@pytest.mark.parametrize(
    "is_active,is_deleted,expected_code",
    [
        (False, False, "USER_INACTIVE"),
        (True, True, "USER_DELETED"),
    ],
)
def test_user_policy_rejects_unusable_users(
    is_active: bool,
    is_deleted: bool,
    expected_code: str,
) -> None:
    policy = UserPolicy(
        user_id="0001",
        role="admin",
        access_level=100,
        can_receive_appointments=True,
        is_active=is_active,
        is_deleted=is_deleted,
    )

    decision = policy.can_modify_appointment("9999")

    assert decision.allowed is False
    assert decision.code == expected_code


def _appointment(**overrides: object) -> AppointmentPolicy:
    values = {
        "status": "scheduled",
        "start_at": 1_000,
        "end_at": 2_000,
        "rrule": None,
        "is_deleted": False,
    }
    values.update(overrides)
    return AppointmentPolicy(**values)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "start_at,end_at,expected",
    [
        (1_000, 2_000, True),
        (1_000, 1_001, True),
        (1_000, 1_000, False),
        (2_000, 1_000, False),
    ],
)
def test_appointment_policy_validate_time_range(
    start_at: int, end_at: int, expected: bool
) -> None:
    decision = _appointment().validate_time_range(start_at, end_at)

    assert decision.allowed is expected
    if not expected:
        assert decision.code == "INVALID_TIME_RANGE"


@pytest.mark.parametrize(
    "rrule,expected,expected_code",
    [
        (None, True, None),
        ("FREQ=DAILY;COUNT=5", True, None),
        ("FREQ=WEEKLY;INTERVAL=2", True, None),
        ("FREQ=BOGUS", False, "INVALID_RRULE"),
        ("no es una rrule", False, "INVALID_RRULE"),
    ],
)
def test_appointment_policy_validate_rrule(
    rrule: str | None, expected: bool, expected_code: str | None
) -> None:
    decision = _appointment().validate_rrule(rrule)

    assert decision.allowed is expected
    assert decision.code == expected_code


@pytest.mark.parametrize(
    "rrule,expected",
    [(None, False), ("", False), ("   ", False), ("FREQ=DAILY", True)],
)
def test_appointment_policy_is_recurring(
    rrule: str | None, expected: bool
) -> None:
    assert _appointment(rrule=rrule).is_recurring() is expected


def test_appointment_policy_exception_occurrence() -> None:
    assert _appointment().is_exception_occurrence() is False
    assert (
        _appointment(is_recurrence_exception=True).is_exception_occurrence()
        is True
    )


@pytest.mark.parametrize(
    "status,is_deleted,expected",
    [
        ("scheduled", False, True),
        ("confirmed", False, True),
        ("completed", False, False),
        ("cancelled", False, False),
        ("no_show", False, False),
        ("scheduled", True, False),
    ],
)
def test_appointment_policy_is_active_for_overlap(
    status: str, is_deleted: bool, expected: bool
) -> None:
    policy = _appointment(status=status, is_deleted=is_deleted)

    assert policy.is_active_for_overlap() is expected


@pytest.mark.parametrize(
    "candidate_start,candidate_end,ranges,expected",
    [
        (1_000, 2_000, [(1_500, 2_500)], True),
        (1_000, 2_000, [(2_000, 3_000)], False),
        (1_000, 2_000, [(0, 1_000)], False),
        (1_000, 2_000, [], False),
        (1_000, 2_000, [(0, 1_500), (1_800, 3_000)], True),
        (1_000, 2_000, [(0, 500), (3_000, 4_000)], False),
    ],
)
def test_appointment_policy_has_overlap(
    candidate_start: int,
    candidate_end: int,
    ranges: list[tuple[int, int]],
    expected: bool,
) -> None:
    policy = _appointment()

    assert (
        policy.has_overlap(candidate_start, candidate_end, ranges) is expected
    )


@pytest.mark.parametrize(
    "current_status,next_status,expected_allowed,expected_code",
    [
        ("scheduled", "confirmed", True, None),
        ("scheduled", "cancelled", True, None),
        ("scheduled", "no_show", True, None),
        ("scheduled", "completed", False, "INVALID_STATUS_TRANSITION"),
        ("scheduled", "scheduled", False, "INVALID_STATUS_TRANSITION"),
        ("confirmed", "completed", True, None),
        ("confirmed", "cancelled", True, None),
        ("confirmed", "no_show", True, None),
        ("confirmed", "scheduled", False, "INVALID_STATUS_TRANSITION"),
        ("completed", "confirmed", False, "TERMINAL_STATUS"),
        ("cancelled", "scheduled", False, "TERMINAL_STATUS"),
        ("no_show", "completed", False, "TERMINAL_STATUS"),
        ("unknown", "confirmed", False, "INVALID_STATUS_TRANSITION"),
    ],
)
def test_appointment_policy_status_transitions(
    current_status: str,
    next_status: str,
    expected_allowed: bool,
    expected_code: str | None,
) -> None:
    decision = _appointment(status=current_status).can_transition_status(
        next_status
    )

    assert decision.allowed is expected_allowed
    assert decision.code == expected_code


@pytest.mark.parametrize(
    "status,expected_approve,expected_reject",
    [
        ("pending", True, True),
        ("approved", False, False),
        ("rejected", False, False),
        ("cancelled", False, False),
    ],
)
def test_appointment_request_policy(
    status: str, expected_approve: bool, expected_reject: bool
) -> None:
    policy = AppointmentRequestPolicy(status=status)

    approve = policy.can_approve()
    reject = policy.can_reject()

    assert approve.allowed is expected_approve
    assert reject.allowed is expected_reject
    if status != "pending":
        assert approve.code == "REQUEST_NOT_PENDING"
        assert reject.code == "REQUEST_NOT_PENDING"
