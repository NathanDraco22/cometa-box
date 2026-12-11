from copy import deepcopy
from typing import Any

import pytest

from appointment_business.repos.v1.common.models import (
    ClientInfo,
    ProductItem,
    SaleItem,
    UserInfo,
)
from appointment_business.repos.v1.invoices import (
    InvoicePaymentTypeTotal,
    InvoicesRepository,
    InvoiceTotals,
    ProductSalesSummary,
    ProductSalesTotal,
)
from appointment_business.services.mongo_collections.v1.invoices_collection import (
    InvoicesCollection,
)


def _sale_item(
    product_id: str,
    name: str,
    quantity: int,
    price: int,
    cost: int,
) -> dict[str, Any]:
    return SaleItem(
        product=ProductItem(id=product_id, name=name),
        quantity=quantity,
        price=price,
        cost=cost,
        total=quantity * price,
    ).model_dump()


def _invoice(
    invoice_id: str,
    *,
    status: str = "completed",
    payment_type: str = "cash",
    total: int,
    amount_paid: int,
    total_cost: int = 0,
    sale_items: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "id": invoice_id,
        "docNumber": f"FAC-{invoice_id}",
        "clientId": "C1",
        "clientInfo": ClientInfo(
            id="C1", fullName="Ana Pérez", phone="88888888"
        ).model_dump(),
        "createdBy": UserInfo(
            id="U1", username="user-U1", fullName="User U1"
        ).model_dump(),
        "status": status,
        "financialStatus": "pending",
        "paymentType": payment_type,
        "total": total,
        "amountPaid": amount_paid,
        "totalCost": total_cost,
        "saleItems": sale_items or [],
        "createdAt": 1,
        "isDeleted": False,
    }


class FakeInvoicesDataSource:
    def __init__(self, documents: list[dict[str, Any]]) -> None:
        self.documents = deepcopy(documents)

    async def get_totals(
        self,
        branch_id: str | None = None,
        status: str | None = None,
        financial_status: str | None = None,
        client_id: str | None = None,
        appointment_id: str | None = None,
        payment_type: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        by_paid_at: bool = False,
        exclude_cancelled: bool = False,
    ) -> InvoiceTotals:
        documents = [doc for doc in self.documents if not doc.get("isDeleted")]
        if status is not None:
            documents = [doc for doc in documents if doc["status"] == status]
        if client_id is not None:
            documents = [
                doc for doc in documents if doc["clientId"] == client_id
            ]
        return InvoiceTotals(
            count=len(documents),
            total=sum(doc["total"] for doc in documents),
            totalCost=sum(doc["totalCost"] for doc in documents),
            amountPaid=sum(doc["amountPaid"] for doc in documents),
            totalRemaining=sum(
                max(0, doc["total"] - doc["amountPaid"])
                for doc in documents
            ),
        )

    async def get_totals_by_payment_type(
        self,
        branch_id: str | None = None,
        status: str | None = None,
        financial_status: str | None = None,
        client_id: str | None = None,
        appointment_id: str | None = None,
        payment_type: str | None = None,
        start_date: int | None = None,
        end_date: int | None = None,
        by_paid_at: bool = False,
        exclude_cancelled: bool = False,
    ) -> list[InvoicePaymentTypeTotal]:
        grouped: dict[str, InvoicePaymentTypeTotal] = {}
        for document in self.documents:
            if document.get("isDeleted"):
                continue
            method = document["paymentType"]
            current = grouped.get(method)
            if current is None:
                grouped[method] = InvoicePaymentTypeTotal(
                    paymentType=method, count=1, total=document["total"]
                )
            else:
                grouped[method] = InvoicePaymentTypeTotal(
                    paymentType=method,
                    count=current.count + 1,
                    total=current.total + document["total"],
                )
        return sorted(grouped.values(), key=lambda item: item.paymentType)

    async def get_product_sales(
        self, branch_id: str | None = None, limit: int = 50
    ) -> list[ProductSalesSummary]:
        grouped: dict[str, ProductSalesSummary] = {}
        for document in self.documents:
            if document.get("isDeleted") or document["status"] != "completed":
                continue
            for item in document["saleItems"]:
                product_id = item["product"]["id"]
                current = grouped.get(product_id)
                quantity = item["quantity"]
                total = item["total"]
                total_cost = item["cost"] * quantity
                if current is None:
                    grouped[product_id] = ProductSalesSummary(
                        productId=product_id,
                        name=item["product"]["name"],
                        quantity=quantity,
                        total=total,
                        totalCost=total_cost,
                    )
                else:
                    grouped[product_id] = ProductSalesSummary(
                        productId=product_id,
                        name=current.name,
                        quantity=current.quantity + quantity,
                        total=current.total + total,
                        totalCost=current.totalCost + total_cost,
                    )
        return sorted(
            grouped.values(), key=lambda item: item.total, reverse=True
        )[:limit]

    async def get_invoices_by_product(
        self,
        product_id: str,
        branch_id: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        results = [
            deepcopy(document)
            for document in self.documents
            if not document.get("isDeleted")
            and any(
                item["product"]["id"] == product_id
                for item in document["saleItems"]
            )
        ]
        return results[offset : offset + limit if limit is not None else None]

    async def get_product_sales_total(
        self, product_id: str, branch_id: str | None = None
    ) -> ProductSalesTotal:
        sales = await self.get_product_sales(limit=1000)
        for item in sales:
            if item.productId == product_id:
                return ProductSalesTotal(**item.model_dump())
        return ProductSalesTotal(productId=product_id)


def _repository(
    documents: list[dict[str, Any]],
) -> InvoicesRepository:
    return InvoicesRepository(
        FakeInvoicesDataSource(documents)  # type: ignore[arg-type]
    )


@pytest.mark.asyncio
async def test_invoice_totals_and_by_payment_type() -> None:
    repository = _repository(
        [
            _invoice(
                "I1",
                payment_type="cash",
                total=10000,
                amount_paid=4000,
                total_cost=1000,
            ),
            _invoice(
                "I2",
                payment_type="card",
                total=5000,
                amount_paid=5000,
                total_cost=500,
            ),
        ]
    )

    totals = await repository.get_totals()
    assert totals == InvoiceTotals(
        count=2,
        total=15000,
        totalCost=1500,
        amountPaid=9000,
        totalRemaining=6000,
    )

    grouped = await repository.get_totals_by_payment_type()
    assert [(item.paymentType, item.count, item.total) for item in grouped] == [
        ("card", 1, 5000),
        ("cash", 1, 10000),
    ]


@pytest.mark.asyncio
async def test_invoice_product_sales_and_by_product() -> None:
    repository = _repository(
        [
            _invoice(
                "I1",
                total=10000,
                amount_paid=10000,
                sale_items=[
                    _sale_item("P1", "Crema", 2, 2500, 500),
                    _sale_item("P2", "Aceite", 1, 5000, 1000),
                ],
            ),
            _invoice(
                "I2",
                total=5000,
                amount_paid=5000,
                sale_items=[_sale_item("P1", "Crema", 1, 5000, 500)],
            ),
            _invoice(
                "I3",
                status="draft",
                total=9999,
                amount_paid=0,
                sale_items=[_sale_item("P1", "Crema", 10, 999, 100)],
            ),
        ]
    )

    sales = await repository.get_product_sales()
    assert [(item.productId, item.quantity, item.total, item.totalCost) for item in sales] == [
        ("P1", 3, 10000, 1500),
        ("P2", 1, 5000, 1000),
    ]

    invoices = await repository.get_invoices_by_product("P1")
    assert [invoice.id for invoice in invoices] == ["I1", "I2", "I3"]

    total = await repository.get_product_sales_total("P1")
    assert total == ProductSalesTotal(
        productId="P1",
        name="Crema",
        quantity=3,
        total=10000,
        totalCost=1500,
    )


def test_invoice_report_filters_share_list_semantics() -> None:
    query = InvoicesCollection._build_report_filters(
        status=None,
        financial_status="pending",
        client_id="C1",
        payment_type="cash",
        start_date=10,
        end_date=20,
        by_paid_at=True,
        exclude_cancelled=True,
    )

    assert query["isDeleted"] == {"$ne": True}
    assert query["status"] == {"$ne": "cancelled"}
    assert query["financialStatus"] == "pending"
    assert query["clientId"] == "C1"
    assert query["paymentType"] == "cash"
    assert query["paidAt"] == {"$gte": 10, "$lte": 20}
