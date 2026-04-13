import sqlite3
import secrets
import asyncio
import logging
import os
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

API_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
MAIN_ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
DB_PATH = 'ZeroTrace.db'

logging.basicConfig(level=logging.INFO)
bot = Bot(token=API_TOKEN)
dp = Dispatcher()

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute('''CREATE TABLE IF NOT EXISTS keys (
            key TEXT PRIMARY KEY,
            duration TEXT,
            expiry_date DATETIME,
            hwid TEXT,
            status TEXT DEFAULT 'active',
            creator_id INTEGER,
            created_at DATETIME
        )''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS admins (
            user_id INTEGER PRIMARY KEY,
            added_by INTEGER
        )''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS news (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT,
            date DATETIME
        )''')
        conn.commit()

init_db()

def is_admin(user_id):
    if user_id == MAIN_ADMIN_ID: return True
    with sqlite3.connect(DB_PATH) as conn:
        res = conn.execute("SELECT 1 FROM admins WHERE user_id = ?", (user_id,)).fetchone()
    return res is not None

def get_main_kb(user_id):
    kb = [
        [InlineKeyboardButton(text="📊 Статистика", callback_data="stats"),
         InlineKeyboardButton(text="📰 Обновить новости", callback_data="news_menu")],
        [InlineKeyboardButton(text="🔑 Сгенерировать ключ", callback_data="choose_duration")],
        [InlineKeyboardButton(text="⚙️ Управление ключами", callback_data="manage")],
        [InlineKeyboardButton(text="🔍 Найти информацию по ключу", callback_data="find_key")]
    ]
    if user_id == MAIN_ADMIN_ID:
        kb.append([InlineKeyboardButton(text="👤 Добавить администратора", callback_data="add_admin")])
    return InlineKeyboardMarkup(inline_keyboard=kb)

@dp.message(Command("start"))
async def start_cmd(message: types.Message):
    if not is_admin(message.from_user.id):
        return
    await message.answer("🛠 **ZeroTrace Premium Control Center**\nДобро пожаловать в админ-панель.", 
                         reply_markup=get_main_kb(message.from_user.id), parse_mode="Markdown")

@dp.callback_query(F.data == "news_menu")
async def news_menu(callback: types.CallbackQuery):
    await callback.message.edit_text("Для обновления новостей в лаунчере используй команду:\n\n`/setnews [Ваш текст]`", 
                                   parse_mode="Markdown", 
                                   reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_main")]]))

@dp.message(Command("setnews"))
async def set_news(message: types.Message):
    if not is_admin(message.from_user.id): return
    news_text = message.text.replace("/setnews ", "").strip()
    if not news_text:
        return await message.answer("⚠️ Ошибка: Пустой текст новости.")
    
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("DELETE FROM news")
        conn.execute("INSERT INTO news (content, date) VALUES (?, ?)", (news_text, datetime.now()))
    
    await message.answer(f"✅ **НОВОСТИ ОБНОВЛЕНЫ**\n\nТекст: `{news_text}`", parse_mode="Markdown")
    await bot.send_message(MAIN_ADMIN_ID, f"🔔 Лог: Админ `{message.from_user.id}` обновил новости лаунчера.")

@dp.callback_query(F.data == "choose_duration")
async def choose_dur(callback: types.CallbackQuery):
    durations = [("1 День", "1d"), ("3 Дня", "3d"), ("Неделя", "7d"), ("Месяц", "30d"), ("Навсегда", "inf")]
    kb = []
    for text, data in durations:
        kb.append([InlineKeyboardButton(text=text, callback_data=f"gen_{data}")])
    kb.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_main")])
    await callback.message.edit_text("Выберите срок жизни ключа:", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))

@dp.callback_query(F.data.startswith("gen_"))
async def generate_key(callback: types.CallbackQuery):
    dur_str = callback.data.split("_")[1]
    duration_map = {"1d": 1, "3d": 3, "7d": 7, "30d": 30, "inf": 99999}
    days = duration_map[dur_str]
    
    new_key = f"ZT-{secrets.token_hex(4).upper()}-{secrets.token_hex(2).upper()}"
    expiry = datetime.now() + timedelta(days=days) if days < 90000 else None
    
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("INSERT INTO keys (key, duration, expiry_date, creator_id, created_at) VALUES (?, ?, ?, ?, ?)",
                     (new_key, dur_str, expiry, callback.from_user.id, datetime.now()))
    
    await callback.message.edit_text(f"💎 **КЛЮЧ СГЕНЕРИРОВАН**\n\nКлюч: `{new_key}`\nСрок: `{dur_str}`", 
                                   parse_mode="Markdown", reply_markup=get_main_kb(callback.from_user.id))
    
    await bot.send_message(MAIN_ADMIN_ID, f"🔑 **Лог генерации**\nАдмин: `{callback.from_user.id}`\nКлюч: `{new_key}`\nСрок: `{dur_str}`")

@dp.message(Command("find"))
async def find_key_info(message: types.Message):
    if not is_admin(message.from_user.id): return
    key_input = message.text.replace("/find ", "").strip()
    
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        res = conn.execute("SELECT * FROM keys WHERE key = ?", (key_input,)).fetchone()
    
    if not res:
        return await message.answer("❌ Ключ не найден в базе.")
    
    info = (f"🔍 **Информация о ключе:**\n"
            f"Ключ: `{res['key']}`\n"
            f"Статус: `{res['status']}`\n"
            f"Срок: `{res['duration']}`\n"
            f"HWID: `{res['hwid'] if res['hwid'] else 'Не привязан'}`\n"
            f"Создан: `{res['created_at']}`\n"
            f"ID Создателя: `{res['creator_id']}`")
    await message.answer(info, parse_mode="Markdown")

@dp.message(Command("ban"))
async def ban_key(message: types.Message):
    if not is_admin(message.from_user.id): return
    key_text = message.text.split()[1] if len(message.text.split()) > 1 else None
    if not key_text: return
    
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("UPDATE keys SET status = 'banned' WHERE key = ?", (key_text,))
    await message.answer(f"🚫 Ключ `{key_text}` заблокирован.")
    await bot.send_message(MAIN_ADMIN_ID, f"🚨 **ВНИМАНИЕ**: Админ `{message.from_user.id}` забанил ключ `{key_text}`")

@dp.message(Command("resethwid"))
async def reset_hwid(message: types.Message):
    if not is_admin(message.from_user.id): return
    key_text = message.text.split()[1] if len(message.text.split()) > 1 else None
    if not key_text: return
    
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("UPDATE keys SET hwid = NULL WHERE key = ?", (key_text,))
    await message.answer(f"♻️ HWID сброшен для: `{key_text}`")

@dp.callback_query(F.data == "back_to_main")
async def go_back(callback: types.CallbackQuery):
    await callback.message.edit_text("🛠 **ZeroTrace Premium Control Center**", 
                                   reply_markup=get_main_kb(callback.from_user.id), parse_mode="Markdown")

@dp.callback_query(F.data == "manage")
async def manage_info(callback: types.CallbackQuery):
    text = ("🛠 **Команды управления**\n\n"
            "• `/find [КЛЮЧ]` — инфо о ключе\n"
            "• `/resethwid [КЛЮЧ]` — сбросить привязку\n"
            "• `/ban [КЛЮЧ]` — бан ключа\n"
            "• `/unban [КЛЮЧ]` — разбан ключа")
    await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_main")]]))

async def main():
    print("Бот запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())