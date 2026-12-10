from collections.abc import Callable
from typing import Any

from appointment_business.repos.v1.invoices import (
    CreateInvoice,
    InvoiceInDb,
    InvoicesRepository,
)
from appointment_business.repos.v1.users import UserInDb

from .complete_invoice import complete_invoice
from .pipeline.base import Pipeline
from .pipeline.context import CompleteInvoiceContext


async def create_invoice(
    create: CreateInvoice,
    created_by: UserInDb,
    *,
    invoices_repo: InvoicesRepository | None = None,
    pipeline: Pipeline[CompleteInvoiceContext] | None = None,
    session_factory: Callable[[], Any] | None = None,
) -> InvoiceInDb:
    """Persist an invoice draft and complete it when requested.

    The repository always stores a draft first. If the caller asks for a
    completed invoice, the completion pipeline runs afterwards in its own
    transaction.
    """
    invoices_repo = invoices_repo or InvoicesRepository.get_instance()
    draft = await invoices_repo.create_invoice(create, created_by)

    if create.status != "completed":
        return draft

    return await complete_invoice(
        draft.id,
        created_by,
        pipeline=pipeline,
        session_factory=session_factory,
    )


__all__ = ["create_invoice"]
