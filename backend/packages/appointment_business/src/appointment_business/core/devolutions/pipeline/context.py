from dataclasses import dataclass, field
from typing import Any

from appointment_business.repos.v1.devolutions import DevolutionInDb
from appointment_business.repos.v1.invoices import InvoiceInDb
from appointment_business.repos.v1.users import UserInDb


@dataclass
class CompleteDevolutionContext:
    # Inputs
    devolution_id: str
    completed_by: UserInDb
    session: Any = None

    # Intermediate data
    devolution: DevolutionInDb | None = None
    invoice: InvoiceInDb | None = None
    previously_returned_by_product: dict[str, int] = field(
        default_factory=dict
    )

    # Result
    result: DevolutionInDb | None = None


@dataclass
class CancelDevolutionContext:
    # Inputs
    devolution_id: str
    cancelled_by: UserInDb
    reason: str | None = None
    session: Any = None

    # Intermediate data
    devolution: DevolutionInDb | None = None

    # Result
    result: DevolutionInDb | None = None


__all__ = ["CancelDevolutionContext", "CompleteDevolutionContext"]
