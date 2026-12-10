import logging

import httpx
import pytest

from appointment_business.services.telegram_service import TelegramService


class FailingClient:
    async def post(self, *args: object, **kwargs: object) -> object:
        raise httpx.ConnectError("telegram is down")


@pytest.fixture
def telegram_service() -> TelegramService:
    return TelegramService()


@pytest.mark.asyncio
async def test_telegram_is_noop_without_token(
    telegram_service: TelegramService,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.setattr(
        telegram_service,
        "_get_client",
        lambda: pytest.fail("HTTP client must not be created"),
    )

    await telegram_service.send_message("123", "hola")


@pytest.mark.asyncio
async def test_telegram_is_noop_without_chat_id(
    telegram_service: TelegramService,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "token")
    monkeypatch.setattr(
        telegram_service,
        "_get_client",
        lambda: pytest.fail("HTTP client must not be created"),
    )

    await telegram_service.send_message(None, "hola")


@pytest.mark.asyncio
async def test_telegram_swallows_transport_errors(
    telegram_service: TelegramService,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "token")
    monkeypatch.setattr(
        telegram_service, "_get_client", lambda: FailingClient()
    )

    with caplog.at_level(logging.WARNING):
        await telegram_service.send_message("123", "hola")

    assert "Telegram notification failed" in caplog.text
