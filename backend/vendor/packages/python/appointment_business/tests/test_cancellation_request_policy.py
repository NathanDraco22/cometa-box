import pytest

from appointment_business.core.policies.cancellations import (
    CancellationRequestPolicy,
)


class TestCanCreateInvoiceRequest:
    def test_allows_when_enabled_completed_and_clean(self) -> None:
        decision = CancellationRequestPolicy.can_create_invoice_request(
            enabled=True,
            invoice_status="completed",
            has_pending_request=False,
            has_active_receipts=False,
        )
        assert decision.allowed is True
        assert decision.code is None

    def test_denies_when_disabled(self) -> None:
        decision = CancellationRequestPolicy.can_create_invoice_request(
            enabled=False,
            invoice_status="completed",
            has_pending_request=False,
            has_active_receipts=False,
        )
        assert decision.allowed is False
        assert decision.code == "INVOICE_CANCELLATIONS_DISABLED"

    @pytest.mark.parametrize("status", ["draft", "cancelled"])
    def test_denies_when_invoice_not_completed(self, status: str) -> None:
        decision = CancellationRequestPolicy.can_create_invoice_request(
            enabled=True,
            invoice_status=status,
            has_pending_request=False,
            has_active_receipts=False,
        )
        assert decision.allowed is False
        assert decision.code == "INVOICE_NOT_COMPLETED"

    def test_denies_when_pending_request_exists(self) -> None:
        decision = CancellationRequestPolicy.can_create_invoice_request(
            enabled=True,
            invoice_status="completed",
            has_pending_request=True,
            has_active_receipts=False,
        )
        assert decision.allowed is False
        assert decision.code == "CANCELLATION_REQUEST_ALREADY_PENDING"

    def test_denies_when_active_receipts_exist(self) -> None:
        decision = CancellationRequestPolicy.can_create_invoice_request(
            enabled=True,
            invoice_status="completed",
            has_pending_request=False,
            has_active_receipts=True,
        )
        assert decision.allowed is False
        assert decision.code == "INVOICE_HAS_ACTIVE_RECEIPTS"


class TestCanCreateReceiptRequest:
    def test_allows_when_enabled_active_non_mixed_and_clean(self) -> None:
        decision = CancellationRequestPolicy.can_create_receipt_request(
            enabled=True,
            is_deleted=False,
            is_mixed_payment=False,
            has_pending_request=False,
        )
        assert decision.allowed is True
        assert decision.code is None

    def test_denies_when_disabled(self) -> None:
        decision = CancellationRequestPolicy.can_create_receipt_request(
            enabled=False,
            is_deleted=False,
            is_mixed_payment=False,
            has_pending_request=False,
        )
        assert decision.allowed is False
        assert decision.code == "RECEIPT_CANCELLATIONS_DISABLED"

    def test_denies_when_already_deleted(self) -> None:
        decision = CancellationRequestPolicy.can_create_receipt_request(
            enabled=True,
            is_deleted=True,
            is_mixed_payment=False,
            has_pending_request=False,
        )
        assert decision.allowed is False
        assert decision.code == "RECEIPT_ALREADY_CANCELLED"

    def test_denies_when_mixed_payment(self) -> None:
        decision = CancellationRequestPolicy.can_create_receipt_request(
            enabled=True,
            is_deleted=False,
            is_mixed_payment=True,
            has_pending_request=False,
        )
        assert decision.allowed is False
        assert decision.code == "RECEIPT_MIXED_CANNOT_CANCEL_DIRECTLY"

    def test_denies_when_pending_request_exists(self) -> None:
        decision = CancellationRequestPolicy.can_create_receipt_request(
            enabled=True,
            is_deleted=False,
            is_mixed_payment=False,
            has_pending_request=True,
        )
        assert decision.allowed is False
        assert decision.code == "CANCELLATION_REQUEST_ALREADY_PENDING"


class TestCanReview:
    def test_allows_admin_on_pending(self) -> None:
        decision = CancellationRequestPolicy.can_review(
            current_status="pending",
            reviewer_role="admin",
        )
        assert decision.allowed is True
        assert decision.code is None

    @pytest.mark.parametrize("status", ["approved", "rejected", "cancelled"])
    def test_denies_when_not_pending(self, status: str) -> None:
        decision = CancellationRequestPolicy.can_review(
            current_status=status,
            reviewer_role="admin",
        )
        assert decision.allowed is False
        assert decision.code == "CANCELLATION_REQUEST_NOT_PENDING"

    def test_denies_non_admin_reviewer(self) -> None:
        decision = CancellationRequestPolicy.can_review(
            current_status="pending",
            reviewer_role="staff",
        )
        assert decision.allowed is False
        assert decision.code == "CANCELLATION_REVIEW_FORBIDDEN"


class TestCanCancelOwnRequest:
    def test_allows_requester_on_pending(self) -> None:
        decision = CancellationRequestPolicy.can_cancel_own_request(
            current_status="pending",
            requester_id="user-1",
            actor_id="user-1",
            actor_role="staff",
        )
        assert decision.allowed is True
        assert decision.code is None

    def test_allows_admin_on_others_pending_request(self) -> None:
        decision = CancellationRequestPolicy.can_cancel_own_request(
            current_status="pending",
            requester_id="user-1",
            actor_id="admin-1",
            actor_role="admin",
        )
        assert decision.allowed is True
        assert decision.code is None

    @pytest.mark.parametrize("status", ["approved", "rejected", "cancelled"])
    def test_denies_when_not_pending(self, status: str) -> None:
        decision = CancellationRequestPolicy.can_cancel_own_request(
            current_status=status,
            requester_id="user-1",
            actor_id="user-1",
            actor_role="admin",
        )
        assert decision.allowed is False
        assert decision.code == "CANCELLATION_REQUEST_NOT_PENDING"

    def test_denies_other_non_admin_user(self) -> None:
        decision = CancellationRequestPolicy.can_cancel_own_request(
            current_status="pending",
            requester_id="user-1",
            actor_id="user-2",
            actor_role="staff",
        )
        assert decision.allowed is False
        assert decision.code == "CANCELLATION_CANCEL_FORBIDDEN"
