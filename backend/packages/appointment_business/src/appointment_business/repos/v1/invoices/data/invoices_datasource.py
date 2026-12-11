from typing import Any

from appointment_business.services.mongo_collections.v1 import (
    InvoicesCollection,
)


class InvoicesDataSource:
    async def create_invoice(
        self, invoice: dict[str, Any], session: Any = None
    ) -> dict[str, Any]:
        collection = InvoicesCollection.get_instance()
        await collection.create_invoice(invoice, session=session)
        return invoice

    async def get_invoice_by_id(
        self, invoice_id: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = InvoicesCollection.get_instance()
        return await collection.fetch_invoice_by_id(
            invoice_id, session=session
        )

    async def get_invoice_by_doc_number(
        self, doc_number: str, session: Any = None
    ) -> dict[str, Any] | None:
        collection = InvoicesCollection.get_instance()
        return await collection.fetch_invoice_by_doc_number(
            doc_number, session=session
        )

    async def get_invoices(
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
        limit: int | None = None,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        collection = InvoicesCollection.get_instance()
        return await collection.fetch_paginated_invoices(
            branch_id=branch_id,
            status=status,
            financial_status=financial_status,
            client_id=client_id,
            appointment_id=appointment_id,
            payment_type=payment_type,
            start_date=start_date,
            end_date=end_date,
            by_paid_at=by_paid_at,
            exclude_cancelled=exclude_cancelled,
            limit=limit,
            offset=offset,
        )

    async def get_invoices_by_client(
        self,
        client_id: str,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        collection = InvoicesCollection.get_instance()
        return await collection.fetch_invoices_by_client(
            client_id, limit=limit, offset=offset
        )

    async def get_pending_invoices_by_client(
        self,
        client_id: str,
        branch_id: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        collection = InvoicesCollection.get_instance()
        return await collection.fetch_pending_invoices_by_client(
            client_id, branch_id=branch_id, limit=limit, offset=offset
        )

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
    ):
        collection = InvoicesCollection.get_instance()
        return await collection.fetch_totals(
            branch_id=branch_id,
            status=status,
            financial_status=financial_status,
            client_id=client_id,
            appointment_id=appointment_id,
            payment_type=payment_type,
            start_date=start_date,
            end_date=end_date,
            by_paid_at=by_paid_at,
            exclude_cancelled=exclude_cancelled,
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
    ):
        collection = InvoicesCollection.get_instance()
        return await collection.fetch_totals_by_payment_type(
            branch_id=branch_id,
            status=status,
            financial_status=financial_status,
            client_id=client_id,
            appointment_id=appointment_id,
            payment_type=payment_type,
            start_date=start_date,
            end_date=end_date,
            by_paid_at=by_paid_at,
            exclude_cancelled=exclude_cancelled,
        )

    async def get_product_sales(
        self, limit: int = 50, branch_id: str | None = None
    ):
        collection = InvoicesCollection.get_instance()
        return await collection.fetch_product_sales(
            limit=limit, branch_id=branch_id
        )

    async def get_invoices_by_product(
        self,
        product_id: str,
        branch_id: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        collection = InvoicesCollection.get_instance()
        return await collection.fetch_invoices_by_product(
            product_id, branch_id=branch_id, limit=limit, offset=offset
        )

    async def get_product_sales_total(
        self, product_id: str, branch_id: str | None = None
    ):
        collection = InvoicesCollection.get_instance()
        return await collection.fetch_product_sales_total(
            product_id, branch_id=branch_id
        )

    async def update_invoice_by_id(
        self,
        invoice_id: str,
        data: dict[str, Any],
        session: Any = None,
    ) -> dict[str, Any] | None:
        collection = InvoicesCollection.get_instance()
        return await collection.update_invoice_by_id(
            invoice_id, data, session=session
        )

    async def delete_invoice_by_id(
        self, invoice_id: str
    ) -> dict[str, Any] | None:
        collection = InvoicesCollection.get_instance()
        return await collection.delete_invoice_by_id(invoice_id)
