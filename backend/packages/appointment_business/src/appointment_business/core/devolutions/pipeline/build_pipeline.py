from appointment_business.core.devolutions.pipeline.base import Pipeline
from appointment_business.core.devolutions.pipeline.context import (
    CancelDevolutionContext,
    CompleteDevolutionContext,
)
from appointment_business.core.devolutions.pipeline.steps import (
    BuildCancelDevolutionResultStep,
    BuildCompleteDevolutionResultStep,
    LoadDevolutionForCancelStep,
    LoadDevolutionForCompleteStep,
    LoadOriginalInvoiceAndPriorDevolutionsStep,
    MarkDevolutionCancelledStep,
    MarkDevolutionCompletedStep,
    RestoreReturnedStockStep,
    RevertRestoredStockStep,
    ValidateBillingEnabledStep,
    ValidateDevolutionItemsStep,
)
from appointment_business.repos.v1.app_settings import AppSettingsRepository
from appointment_business.repos.v1.devolutions import DevolutionsRepository
from appointment_business.repos.v1.invoices import InvoicesRepository
from appointment_business.repos.v1.product_movements import (
    ProductMovementsRepository,
)
from appointment_business.repos.v1.products import ProductsRepository


def build_complete_devolution_pipeline(
    devolutions_repo: DevolutionsRepository | None = None,
    invoices_repo: InvoicesRepository | None = None,
    products_repo: ProductsRepository | None = None,
    app_settings_repo: AppSettingsRepository | None = None,
    product_movements_repo: ProductMovementsRepository | None = None,
) -> Pipeline[CompleteDevolutionContext]:
    devolutions_repo = (
        devolutions_repo or DevolutionsRepository.get_instance()
    )
    invoices_repo = invoices_repo or InvoicesRepository.get_instance()
    products_repo = products_repo or ProductsRepository.get_instance()
    app_settings_repo = (
        app_settings_repo or AppSettingsRepository.get_instance()
    )
    product_movements_repo = (
        product_movements_repo or ProductMovementsRepository.get_instance()
    )

    return Pipeline(
        [
            LoadDevolutionForCompleteStep(devolutions_repo),
            ValidateBillingEnabledStep(app_settings_repo),
            LoadOriginalInvoiceAndPriorDevolutionsStep(
                invoices_repo, devolutions_repo
            ),
            ValidateDevolutionItemsStep(),
            RestoreReturnedStockStep(products_repo, product_movements_repo),
            MarkDevolutionCompletedStep(devolutions_repo),
            BuildCompleteDevolutionResultStep(devolutions_repo),
        ]
    )


def build_cancel_devolution_pipeline(
    devolutions_repo: DevolutionsRepository | None = None,
    products_repo: ProductsRepository | None = None,
    product_movements_repo: ProductMovementsRepository | None = None,
) -> Pipeline[CancelDevolutionContext]:
    devolutions_repo = (
        devolutions_repo or DevolutionsRepository.get_instance()
    )
    products_repo = products_repo or ProductsRepository.get_instance()
    product_movements_repo = (
        product_movements_repo or ProductMovementsRepository.get_instance()
    )

    return Pipeline(
        [
            LoadDevolutionForCancelStep(devolutions_repo),
            RevertRestoredStockStep(products_repo, product_movements_repo),
            MarkDevolutionCancelledStep(devolutions_repo),
            BuildCancelDevolutionResultStep(devolutions_repo),
        ]
    )


__all__ = [
    "build_cancel_devolution_pipeline",
    "build_complete_devolution_pipeline",
]
