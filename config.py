"""Загрузка и валидация конфигурации приложения из переменных окружения и .env."""

from __future__ import annotations

import logging
import os
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse, urlunparse

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"
_PLACEHOLDER_TOKEN = "your_telegram_bot_token_here"


@dataclass(frozen=True)
class Config:
    """Настройки Telegram-бота."""

    bot_token: str
    api_server: str | None = None
    proxy_url: str | None = None
    log_level: int = logging.INFO


def _normalize_url(raw: str, default_scheme: str) -> str | None:
    """Очищает URL и при необходимости добавляет схему по умолчанию."""
    value = raw.strip().rstrip("/")
    if not value:
        return None
    if "://" not in value:
        value = f"{default_scheme}://{value}"
    return value


def _detect_api_server() -> str | None:
    """Возвращает адрес шлюза Telegram Bot API (например, Cloudflare Worker) из окружения."""
    for var in ("BOT_API_SERVER", "TELEGRAM_API_SERVER"):
        value = os.getenv(var, "")
        normalized = _normalize_url(value, default_scheme="https")
        if normalized:
            return normalized
    return None


def _detect_proxy_url() -> str | None:
    """Определяет URL прокси из переменных окружения или системных настроек ОС."""
    for var in ("PROXY_URL", "BOT_PROXY", "ALL_PROXY", "HTTPS_PROXY", "HTTP_PROXY"):
        value = os.getenv(var, "")
        normalized = _normalize_url(value, default_scheme="http")
        if normalized:
            return normalized

    # Если прокси не задан явно, пробуем системный прокси ОС (например, от VPN-клиента).
    system_proxies = urllib.request.getproxies()
    for key in ("https", "http"):
        if key in system_proxies:
            normalized = _normalize_url(system_proxies[key], default_scheme="http")
            if normalized:
                return normalized

    return None


def _parse_log_level(raw: str) -> int:
    """Преобразует строковый уровень логирования в числовую константу logging."""
    name = raw.strip().upper()
    if not name:
        return logging.INFO
    level = logging.getLevelNamesMapping().get(name)
    return level if isinstance(level, int) else logging.INFO


def mask_proxy_url(proxy_url: str) -> str:
    """Скрывает логин и пароль в URL прокси перед выводом в лог."""
    parsed = urlparse(proxy_url)
    if parsed.username or parsed.password:
        host = parsed.hostname or ""
        port = f":{parsed.port}" if parsed.port else ""
        netloc = f"***@{host}{port}"
        return urlunparse(parsed._replace(netloc=netloc))
    return proxy_url


def load_config() -> Config:
    """Загружает конфигурацию из .env рядом с проектом и проверяет обязательный токен."""
    load_dotenv(dotenv_path=ENV_PATH)
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token or token == _PLACEHOLDER_TOKEN:
        raise RuntimeError(
            f"BOT_TOKEN не задан. Откройте {ENV_PATH} или задайте переменную окружения BOT_TOKEN."
        )
    return Config(
        bot_token=token,
        api_server=_detect_api_server(),
        proxy_url=_detect_proxy_url(),
        log_level=_parse_log_level(os.getenv("LOG_LEVEL", "INFO")),
    )
