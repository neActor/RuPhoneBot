"""Модульные тесты обработчиков сообщений Telegram-бота."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

from aiogram.types import LinkPreviewOptions

from bot import (
    NOT_FOUND_TEXT,
    WELCOME_TEXT,
    format_phones_reply,
    handle_contact,
    handle_start,
    handle_text,
)


def _make_message(*, text: str | None = None, caption: str | None = None, phone: str | None = None):
    """Создаёт упрощённую заглушку объекта Message для проверки обработчиков."""
    contact = SimpleNamespace(phone_number=phone) if phone is not None else None
    return SimpleNamespace(
        text=text,
        caption=caption,
        contact=contact,
        answer=AsyncMock(),
    )


def test_handle_start() -> None:
    """Проверяет ответ на команду /start."""
    msg = _make_message(text="/start")
    asyncio.run(handle_start(msg))
    msg.answer.assert_awaited_once_with(WELCOME_TEXT)


def test_handle_text_converts_phone() -> None:
    """Проверяет ответ со ссылкой перехода в ЛС и кликабельным +7-номером."""
    msg = _make_message(text="+7 (999) 999-99-99")
    asyncio.run(handle_text(msg))
    msg.answer.assert_awaited_once_with(
        '+79999999999\n<a href="https://t.me/+79999999999">89999999999</a>',
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )


def test_handle_text_invalid() -> None:
    """Проверяет ответ при отсутствии номера в сообщении."""
    msg = _make_message(text="неизвестный текст")
    asyncio.run(handle_text(msg))
    msg.answer.assert_awaited_once_with(NOT_FOUND_TEXT)


def test_handle_contact_converts_phone() -> None:
    """Проверяет конвертацию номера из пересланного контакта Telegram."""
    msg = _make_message(phone="79991234567")
    asyncio.run(handle_contact(msg))
    msg.answer.assert_awaited_once_with(
        '+79991234567\n<a href="https://t.me/+79991234567">89991234567</a>',
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )


def test_format_phones_reply_multiple() -> None:
    """Проверяет форматирование нескольких номеров в одном ответе."""
    result = format_phones_reply(["89147260908", "89991112233"])
    assert result == (
        '+79147260908\n<a href="https://t.me/+79147260908">89147260908</a>\n\n'
        '+79991112233\n<a href="https://t.me/+79991112233">89991112233</a>'
    )
