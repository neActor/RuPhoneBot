"""Telegram-бот для приведения российских номеров телефонов к формату 8XXXXXXXXXX."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer
from aiogram.enums import ChatType, ParseMode
from aiogram.exceptions import TelegramNetworkError, TelegramUnauthorizedError
from aiogram.filters import Command, CommandStart
from aiogram.types import LinkPreviewOptions, Message

from config import Config, load_config, mask_proxy_url
from phone_normalizer import extract_ru_phones, normalize_single_phone, to_plus7

logger = logging.getLogger(__name__)

# Роутер работает только в личных сообщениях с ботом.
router = Router(name="private_phone_converter")
router.message.filter(F.chat.type == ChatType.PRIVATE)

WELCOME_TEXT = (
    "Отправьте российский номер телефона в любом формате — "
    "я преобразую его в формат для быстрого перехода в личные сообщения.\n\n"
    "Примеры:\n"
    "• <code>+7 (999) 999-99-99</code>\n"
    "• <code>8-999-999-99-99</code>\n"
    "• <code>79999999999</code>\n"
    "• <code>999 999 99 99</code>\n\n"
    "Также можно переслать контакт. Нажмите на номер в ответе, чтобы открыть профиль или написать в ЛС."
)

NOT_FOUND_TEXT = (
    "Не удалось распознать российский номер телефона.\n"
    "Отправьте 10- или 11-значный номер (например, <code>+7 (999) 999-99-99</code> "
    "или <code>9999999999</code>)."
)


def format_phones_reply(phones: list[str]) -> str:
    """Формирует ответ с кликабельным +7-номером (меню профиля Telegram) и ссылкой на ЛС с текстом 8..."""
    lines: list[str] = []
    for phone_8 in phones:
        phone_plus7 = to_plus7(phone_8)
        # +7XXXXXXXXXX сервер Telegram автоматически распознаёт как сущность phone_number
        # (открывает меню «Показать профиль / Добавить контакт / Копировать телефон»),
        # а ссылка 8XXXXXXXXXX позволяет сразу перейти в ЛС по t.me/+7...
        lines.append(f'{phone_plus7}\n<a href="https://t.me/{phone_plus7}">{phone_8}</a>')
    return "\n\n".join(lines)


@router.message(CommandStart())
async def handle_start(message: Message) -> None:
    """Обработчик команды /start."""
    await message.answer(WELCOME_TEXT)


@router.message(Command("help"))
async def handle_help(message: Message) -> None:
    """Обработчик команды /help."""
    await message.answer(WELCOME_TEXT)


@router.message(F.contact)
async def handle_contact(message: Message) -> None:
    """Обработчик пересланных или отправленных контактов Telegram."""
    phone = normalize_single_phone(message.contact.phone_number)
    if not phone:
        await message.answer(NOT_FOUND_TEXT)
        return
    await message.answer(
        format_phones_reply([phone]),
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )


@router.message(F.text | F.caption)
async def handle_text(message: Message) -> None:
    """Обработчик текстовых сообщений и подписей к медиафайлам."""
    content = message.text or message.caption or ""
    phones = extract_ru_phones(content)
    if not phones:
        await message.answer(NOT_FOUND_TEXT)
        return

    await message.answer(
        format_phones_reply(phones),
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )


async def _try_connect(
    token: str,
    session: AiohttpSession,
    label: str,
    timeout: float = 10.0,
) -> Bot | None:
    """Проверяет подключение к Telegram Bot API через переданную сессию.

    При успехе возвращает готовый объект Bot; при сетевой ошибке закрывает сессию и возвращает None.
    """
    bot = Bot(
        token=token,
        session=session,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    try:
        bot_user = await asyncio.wait_for(bot.get_me(), timeout=timeout)
        logger.info("Подключение установлено (%s), бот: @%s", label, bot_user.username)
        return bot
    except TelegramUnauthorizedError:
        await bot.session.close()
        raise
    except (TelegramNetworkError, TimeoutError, OSError) as exc:
        logger.warning("Не удалось подключиться (%s): %s", label, exc)
        await bot.session.close()
        return None
    except Exception:
        await bot.session.close()
        raise


async def init_bot(config: Config) -> Bot:
    """Подбирает рабочий канал связи с Telegram API: шлюз Cloudflare, прямое подключение или прокси."""
    attempts: list[tuple[str, Callable[[], AiohttpSession]]] = []

    # 1. Шлюз-зеркало (например, Cloudflare Worker), если указан BOT_API_SERVER.
    if config.api_server:
        api_server = TelegramAPIServer.from_base(config.api_server)
        attempts.append((f"шлюз {config.api_server}", lambda s=api_server: AiohttpSession(api=s)))

    # 2. Прямое подключение к официальному api.telegram.org.
    attempts.append(("прямое подключение api.telegram.org", AiohttpSession))

    # 3. Прокси (PROXY_URL / BOT_PROXY / системный прокси ОС), если найден.
    if config.proxy_url:
        proxy_url = config.proxy_url
        attempts.append(
            (f"прокси {mask_proxy_url(proxy_url)}", lambda p=proxy_url: AiohttpSession(proxy=p))
        )

    for label, make_session in attempts:
        logger.info("Пробуем подключиться через %s...", label)
        bot = await _try_connect(config.bot_token, make_session(), label)
        if bot is not None:
            return bot

    raise TelegramNetworkError(
        method="getMe",
        message="Ни один из каналов подключения к Telegram Bot API не ответил.",
    )


async def main() -> None:
    """Точка входа: инициализирует логирование, подключение к API и запускает long polling."""
    config = load_config()
    logging.basicConfig(
        level=config.log_level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    bot: Bot | None = None

    try:
        bot = await init_bot(config)
        dp = Dispatcher()
        dp.include_router(router)

        await bot.delete_webhook(drop_pending_updates=True)
        # Подписываемся только на используемые типы обновлений (message), снижая лишний трафик.
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    except TelegramUnauthorizedError as exc:
        logger.error("Токен бота отклонён Telegram API (Unauthorized). Проверьте BOT_TOKEN.")
        raise SystemExit(1) from exc
    except TelegramNetworkError as exc:
        logger.error(
            "Не удалось подключиться к Telegram Bot API (%s). "
            "Проверьте BOT_API_SERVER (Cloudflare Worker), VPN или PROXY_URL в файле .env.",
            exc,
        )
        raise SystemExit(1) from exc
    finally:
        if bot is not None:
            await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
