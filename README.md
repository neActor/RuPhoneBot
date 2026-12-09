# RuPhoneBot

Лёгкий Telegram-бот на Python (`aiogram 3`), который конвертирует российские номера телефонов из любых форматов в сплошные цифры для быстрого перехода в личные сообщения.

## Возможности
- Принимает номера в форматах `+7 (999) 999-99-99`, `8-999-999-99-99`, `79999999999`, `0079999999999`, `9999999999`, `495 123-45-67`, ссылки `tel:` / `wa.me/` / `t.me/`, а также пересланные контакты Telegram.
- Извлекает номера из произвольного текста (несколько номеров в одном сообщении, без дублей).
- В ответ отправляет:
  - `+79999999999` — кликабельный номер в Telegram (открывает профиль / добавление контакта / копирование);
  - `89999999999` — прямая ссылка `https://t.me/+79999999999` для мгновенного перехода в ЛС.
- Работает в личных сообщениях через long polling.
- Поддерживает прямое подключение, прокси (`PROXY_URL` или системный прокси ОС) и шлюз Cloudflare Worker (`BOT_API_SERVER`).

## Установка на macOS / Linux (сервер)

Требуется **Python 3.11+**.

```bash
git clone https://github.com/<ваш-аккаунт>/RuPhoneBot.git
cd RuPhoneBot

python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

cp .env.example .env
```

Откройте `.env` (например, `nano .env`) и укажите токен бота от `@BotFather`:

```env
BOT_TOKEN=123456:ABC-DEF...
```

Запуск:

```bash
python bot.py
```

### Фоновый запуск на сервере (macOS / Linux)

Через `tmux` или `screen`:

```bash
tmux new -s ruphonebot
cd /путь/к/RuPhoneBot && .venv/bin/python bot.py
# Отключиться от сессии: Ctrl+B, затем D
```

Через Docker:

```bash
docker build -t ruphonebot .
docker run -d --name ruphonebot --restart unless-stopped --env-file .env ruphonebot
```

## Установка на Windows

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
```

Укажите `BOT_TOKEN` в `.env` и запустите:

```powershell
.\.venv\Scripts\python.exe bot.py
```

## Переменные окружения (`.env`)

| Переменная | Обязательна | Описание |
| --- | --- | --- |
| `BOT_TOKEN` | Да | Токен бота от `@BotFather` |
| `LOG_LEVEL` | Нет | Уровень логов (`DEBUG`, `INFO`, `WARNING`, `ERROR`), по умолчанию `INFO` |
| `BOT_API_SERVER` | Нет | URL шлюза Telegram Bot API (например, Cloudflare Worker), если `api.telegram.org` недоступен напрямую |
| `PROXY_URL` | Нет | HTTP/SOCKS5-прокси (например, `socks5://127.0.0.1:1080`) |

## Тесты

```bash
pip install -r requirements-dev.txt
pytest -v
```
