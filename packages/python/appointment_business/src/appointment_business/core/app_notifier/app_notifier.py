import logging
import os
from datetime import UTC, datetime
from typing import Any

from appointment_business.repos.v1.app_settings import AppSettingsRepository
from appointment_business.repos.v1.appointment_requests import AppointmentRequestInDb
from appointment_business.repos.v1.appointments import AppointmentInDb
from appointment_business.repos.v1.clients import ClientInDb
from appointment_business.services.telegram_service import TelegramService

logger = logging.getLogger(__name__)


def _format_ms(timestamp_ms: int) -> str:
    return datetime.fromtimestamp(timestamp_ms / 1000, tz=UTC).strftime(
        "%Y-%m-%d %H:%M UTC"
    )


class AppNotifier:
    """Application notifications.

    Every method is called **after** the transaction commit. Failures are
    swallowed/logged so a notification problem never rolls back a business
    operation.
    """

    def __init__(self, telegram: TelegramService | None = None) -> None:
        self.telegram = telegram or TelegramService.get_instance()

    async def _general_chat_id(self) -> str | None:
        """Tenant chat id from ``AppSettings`` with an env fallback for dev.

        Reading settings is fail-safe: a database problem never breaks the
        business operation that triggered the notification.
        """

        try:
            settings = await AppSettingsRepository.get_instance().get_settings()
            if settings is not None and settings.generalChatId:
                return settings.generalChatId
        except Exception as error:  # noqa: BLE001 - fail-safe by design
            logger.warning("Could not read AppSettings chat id: %s", error)

        return os.getenv("TELEGRAM_GENERAL_CHAT_ID")

    async def _send(self, chat_id: str | None, text: str) -> None:
        if not chat_id:
            return
        try:
            await self.telegram.send_message(chat_id, text)
        except Exception as error:  # noqa: BLE001 - fail-safe by design
            logger.warning("Notification to chat %s failed: %s", chat_id, error)

    async def notify_new_request(
        self, appointment_request: AppointmentRequestInDb
    ) -> None:
        await self._send(
            await self._general_chat_id(),
            (
                "Nueva solicitud de cita\n"
                f"Solicitante: {appointment_request.requesterName}\n"
                f"Teléfono: {appointment_request.phone}\n"
                f"Motivo: {appointment_request.reason}"
            ),
        )

    async def notify_appointment_created(
        self,
        appointment: AppointmentInDb,
        assignee_chat_id: str | None,
    ) -> None:
        text = (
            "Nueva cita asignada\n"
            f"Paciente: {appointment.clientName}\n"
            f"Inicio: {_format_ms(appointment.startAt)}\n"
            f"Motivo: {appointment.reason}"
        )
        await self._send(assignee_chat_id, text)
        await self._send(
            await self._general_chat_id(),
            "Se creó una nueva cita en la agenda",
        )

    async def notify_appointment_rescheduled(
        self,
        appointment: AppointmentInDb,
        assignee_chat_id: str | None,
    ) -> None:
        await self._send(
            assignee_chat_id,
            (
                "Cita reprogramada\n"
                f"Paciente: {appointment.clientName}\n"
                f"Nuevo inicio: {_format_ms(appointment.startAt)}"
            ),
        )

    async def notify_appointment_cancelled(
        self,
        appointment: AppointmentInDb,
        assignee_chat_id: str | None,
    ) -> None:
        text = (
            "Cita cancelada\n"
            f"Paciente: {appointment.clientName}\n"
            f"Inicio: {_format_ms(appointment.startAt)}"
        )
        await self._send(assignee_chat_id, text)
        await self._send(await self._general_chat_id(), text)

    async def notify_request_approved(
        self,
        appointment: AppointmentInDb,
        client: ClientInDb,
        appointment_request: AppointmentRequestInDb,
        assignee_chat_id: str | None,
    ) -> None:
        await self._send(
            assignee_chat_id,
            (
                "Solicitud aprobada y convertida en cita\n"
                f"Paciente: {client.fullName}\n"
                f"Inicio: {_format_ms(appointment.startAt)}"
            ),
        )
        await self._send(
            await self._general_chat_id(),
            (
                "Cita aprobada\n"
                f"Solicitante: {appointment_request.requesterName}\n"
                f"Inicio: {_format_ms(appointment.startAt)}"
            ),
        )

    async def notify_invoice_cancellation(self, request_doc: Any) -> None:
        await self._send(
            await self._general_chat_id(),
            (
                "Anulación de factura aprobada\n"
                f"Solicitud: {request_doc.docNumber}\n"
                f"Factura: {request_doc.invoiceDocNumber}\n"
                f"Motivo: {request_doc.reason}"
            ),
        )

    async def notify_receipt_cancellation(self, request_doc: Any) -> None:
        await self._send(
            await self._general_chat_id(),
            (
                "Anulación de recibo aprobada\n"
                f"Solicitud: {request_doc.docNumber}\n"
                f"Recibo: {request_doc.receiptDocNumber}\n"
                f"Motivo: {request_doc.reason}"
            ),
        )
