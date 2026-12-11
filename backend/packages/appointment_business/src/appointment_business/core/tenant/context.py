"""Per-request tenant context.

The tenant (also called *Servin*) is resolved from the ``X-Servin`` HTTP header
and stored in a :class:`contextvars.ContextVar`. Every MongoDB access resolves
the database name from this context, so one process can safely serve several
tenants without sharing collections or connection state.

The context is intentionally dependency-free: it must be importable from the
service layer without creating circular imports.
"""

from __future__ import annotations

import contextvars
import os
from dataclasses import dataclass

DEFAULT_DATABASE_NAME = "appointment_db"


@dataclass(frozen=True)
class AppointmentContext:
    """Immutable tenant context carried by a request/task."""

    nickname: str = ""
    branchId: str = ""


_DEFAULT_CONTEXT = AppointmentContext()

appointmentCtx: contextvars.ContextVar[AppointmentContext] = contextvars.ContextVar(
    "appointmentCtx", default=_DEFAULT_CONTEXT
)


def current_tenant() -> str | None:
    """Return the tenant nickname of the current context, if any."""

    return appointmentCtx.get().nickname or None


def current_database() -> str | None:
    """Return the database name of the current tenant.

    The tenant nickname **is** the database name; there is no separate control
    database or tenant registry.
    """

    return current_tenant()


def default_database() -> str:
    """Database used when there is no tenant context (single-tenant/dev mode)."""

    return os.getenv("MONGODB_DB_NAME", DEFAULT_DATABASE_NAME)


def resolve_database_direct(nickname: str | None = None) -> str:
    """Resolve a database name: explicit nickname -> context -> environment."""

    return nickname or current_database() or default_database()


def set_tenant(nickname: str, branch_id: str = "") -> contextvars.Token[AppointmentContext]:
    """Set the tenant context and return the reset token."""

    return appointmentCtx.set(
        AppointmentContext(nickname=nickname, branchId=branch_id)
    )


def reset_tenant(token: contextvars.Token[AppointmentContext]) -> None:
    """Restore a previous context (always call this in a ``finally`` block)."""

    appointmentCtx.reset(token)
