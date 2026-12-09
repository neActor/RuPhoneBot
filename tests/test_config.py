"""Модульные тесты загрузки конфигурации, шлюза API и определения прокси."""

import urllib.request

import pytest

from config import load_config, mask_proxy_url


def test_load_config_reads_token_api_server_and_proxy(monkeypatch: pytest.MonkeyPatch) -> None:
    """Проверяет чтение BOT_TOKEN, BOT_API_SERVER, PROXY_URL и LOG_LEVEL из окружения."""
    monkeypatch.setattr("config.load_dotenv", lambda **kwargs: None)
    monkeypatch.setenv("BOT_TOKEN", "123456:TEST_TOKEN")
    monkeypatch.setenv("BOT_API_SERVER", "https://example.workers.dev/")
    monkeypatch.setenv("PROXY_URL", "127.0.0.1:10809")
    monkeypatch.setenv("LOG_LEVEL", "warning")

    cfg = load_config()
    assert cfg.bot_token == "123456:TEST_TOKEN"
    assert cfg.api_server == "https://example.workers.dev"
    assert cfg.proxy_url == "http://127.0.0.1:10809"
    assert cfg.log_level == 30


def test_load_config_detects_system_proxy(monkeypatch: pytest.MonkeyPatch) -> None:
    """Проверяет автоопределение системного прокси, если переменные прокси не заданы."""
    monkeypatch.setattr("config.load_dotenv", lambda **kwargs: None)
    monkeypatch.setenv("BOT_TOKEN", "123456:TEST_TOKEN")
    for var in ("BOT_API_SERVER", "TELEGRAM_API_SERVER", "PROXY_URL", "BOT_PROXY", "ALL_PROXY", "HTTPS_PROXY", "HTTP_PROXY"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr(urllib.request, "getproxies", lambda: {"https": "http://127.0.0.1:2080"})

    cfg = load_config()
    assert cfg.api_server is None
    assert cfg.proxy_url == "http://127.0.0.1:2080"


def test_load_config_rejects_placeholder(monkeypatch: pytest.MonkeyPatch) -> None:
    """Проверяет, что шаблонный токен отклоняется ошибкой RuntimeError."""
    monkeypatch.setattr("config.load_dotenv", lambda **kwargs: None)
    monkeypatch.setenv("BOT_TOKEN", "your_telegram_bot_token_here")

    with pytest.raises(RuntimeError, match="BOT_TOKEN не задан"):
        load_config()


def test_mask_proxy_url_hides_credentials() -> None:
    """Проверяет маскировку логина и пароля в URL прокси для безопасного логирования."""
    assert mask_proxy_url("socks5://user:secret@127.0.0.1:1080") == "socks5://***@127.0.0.1:1080"
    assert mask_proxy_url("http://127.0.0.1:10809") == "http://127.0.0.1:10809"
