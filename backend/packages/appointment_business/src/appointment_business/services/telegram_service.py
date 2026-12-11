import logging
import os

import httpx

logger = logging.getLogger(__name__)

TELEGRAM_API_URL = "https://api.telegram.org/bot{token}/sendMessage"


class TelegramService:
    """Best-effort Telegram notifier.

    The service is a no-op when ``TELEGRAM_BOT_TOKEN`` (or the target chat id)
    is missing and never propagates transport errors: notifications are a side
    effect that must not break the business operation that triggered them.
    """

    _instance: "TelegramService | None" = None

    def __init__(self) -> None:
        self._client: httpx.AsyncClient | None = None

    @classmethod
    def get_instance(cls) -> "TelegramService":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=2.0)
        return self._client

    async def send_message(self, chat_id: str | None, text: str) -> None:
        token = os.getenv("TELEGRAM_BOT_TOKEN")
        if not token or not chat_id or not text:
            return

        try:
            client = self._get_client()
            response = await client.post(
                TELEGRAM_API_URL.format(token=token),
                json={"chat_id": chat_id, "text": text},
            )
            response.raise_for_status()
        except httpx.HTTPError as error:
            logger.warning(
                "Telegram notification failed for chat %s: %s", chat_id, error
            )
        except Exception as error:  # noqa: BLE001 - fail-safe by design
            logger.warning(
                "Unexpected Telegram notification error for chat %s: %s",
                chat_id,
                error,
            )
