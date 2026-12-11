from dataclasses import dataclass
from typing import TYPE_CHECKING

from appointment_business.core.policies.common import PolicyDecision

if TYPE_CHECKING:
    from appointment_business.repos.v1.app_settings.models.app_setting_model import (
        AppSettingInDb,
    )


@dataclass(frozen=True)
class ProductPolicy:
    """Decisiones puras sobre la creación y el stock de un producto."""

    product_type: str
    quantity: int = 0
    cost: int = 0
    price1: int = 0
    price2: int = 0
    price3: int = 0

    def tracks_inventory(self) -> bool:
        return self.product_type == "item"

    def effective_quantity(self, quantity: int) -> int:
        return quantity if self.tracks_inventory() else 0

    @staticmethod
    def validate_products_module(enabled: bool) -> PolicyDecision:
        if not enabled:
            return PolicyDecision.deny(
                code="PRODUCTS_MODULE_DISABLED",
                reason=(
                    "El módulo de productos está deshabilitado."
                ),
            )
        return PolicyDecision.allow()

    def validate_creation(
        self, app_settings: "AppSettingInDb"
    ) -> PolicyDecision:
        if self.tracks_inventory():
            return self.validate_products_module(
                app_settings.enableProductsModule
            )
        return PolicyDecision.allow()

    def validate_stock_adjustment(self, delta: int) -> PolicyDecision:
        if not self.tracks_inventory():
            return PolicyDecision.deny(
                code="PRODUCT_NOT_INVENTORY",
                reason=(
                    "Solo los productos de tipo item controlan inventario."
                ),
            )
        if self.quantity + delta < 0:
            return PolicyDecision.deny(
                code="INSUFFICIENT_STOCK",
                reason=(
                    "El ajuste dejaría el stock en negativo "
                    f"(actual: {self.quantity}, ajuste: {delta})."
                ),
            )
        return PolicyDecision.allow()

    def price_for_level(self, level: int) -> int:
        if level == 1:
            return self.price1
        if level == 2:
            return self.price2
        if level == 3:
            return self.price3
        return 0
