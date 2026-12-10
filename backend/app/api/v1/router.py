from fastapi import APIRouter, Depends

from middleware.depends import require_tenant

from .app_settings.app_settings_router import app_settings_router
from .appointment_requests.appointment_requests_router import (
    appointment_requests_router,
)
from .appointments.appointments_router import appointments_router
from .bank_accounts.bank_accounts_router import bank_accounts_router
from .branches.branches_router import branches_router
from .cash_movements.cash_movements_router import cash_movements_router
from .clients.clients_router import clients_router
from .core_settings.core_settings_router import core_settings_router
from .devolutions.devolutions_router import devolutions_router
from .invoice_cancellation_requests.invoice_cancellation_requests_router import (
    invoice_cancellation_requests_router,
)
from .invoices.invoices_router import invoices_router
from .product_accounts.product_accounts_router import product_accounts_router
from .product_movements.product_movements_router import product_movements_router
from .products.products_router import products_router
from .receipt_cancellation_requests.receipt_cancellation_requests_router import (
    receipt_cancellation_requests_router,
)
from .receipts.receipts_router import receipts_router
from .users.users_router import users_router

router_v1 = APIRouter(
    tags=["apiV1"],
    dependencies=[Depends(require_tenant)],
)

router_v1.include_router(app_settings_router, prefix="/app-settings")
router_v1.include_router(
    appointment_requests_router, prefix="/appointment-requests"
)
router_v1.include_router(appointments_router, prefix="/appointments")
router_v1.include_router(bank_accounts_router, prefix="/bank-accounts")
router_v1.include_router(branches_router, prefix="/branches")
router_v1.include_router(cash_movements_router, prefix="/cash-movements")
router_v1.include_router(clients_router, prefix="/clients")
router_v1.include_router(core_settings_router, prefix="/core-settings")
router_v1.include_router(devolutions_router, prefix="/devolutions")
router_v1.include_router(
    invoice_cancellation_requests_router,
    prefix="/invoice-cancellation-requests",
)
router_v1.include_router(invoices_router, prefix="/invoices")
router_v1.include_router(
    product_accounts_router, prefix="/product-accounts"
)
router_v1.include_router(
    product_movements_router, prefix="/product-movements"
)
router_v1.include_router(products_router, prefix="/products")
router_v1.include_router(
    receipt_cancellation_requests_router,
    prefix="/receipt-cancellation-requests",
)
router_v1.include_router(receipts_router, prefix="/receipts")
router_v1.include_router(users_router, prefix="/users")
