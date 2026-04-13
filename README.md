# TG-BOTS

Telegram боты на aiogram 3.x

## Структура

- `bot/` - ZeroTrace ключ-бот
- `shop/` - Магазин с регистрацией и рулеткой  
- `neomercator/` - Бот для NeoMercator с ИИ

## Настройка

1. Установи зависимости:
```bash
pip install aiogram aiosqlite python-dotenv
```

2. Настрой переменные окружения:
```bash
export BOT_TOKEN="YOUR_BOT_TOKEN"
export ADMIN_ID="YOUR_TELEGRAM_ID"
```

3. Запусти:
```bash
python bot.py
```

## Безопасность

- **НИКОГДА** не пушь токены ботов в репозиторий
- Используй `.env` файл или переменные окружения
- Добавь `.env` в `.gitignore`