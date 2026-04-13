import asyncio
import logging
import sqlite3
import random
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton

API_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
ADMIN_IDS = [int(os.getenv("ADMIN_ID", "0"))]
DB_NAME = 'shop_pulse.db'

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute('''CREATE TABLE IF NOT EXISTS users 
                   (id INTEGER PRIMARY KEY, username TEXT, custom_nick TEXT, balance REAL DEFAULT 0)''')
    cur.execute('''CREATE TABLE IF NOT EXISTS products 
                   (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, desc TEXT, photo TEXT, weight TEXT, base TEXT)''')
    cur.execute('''CREATE TABLE IF NOT EXISTS settings 
                   (key TEXT PRIMARY KEY, value TEXT)''')
    cur.execute("INSERT OR IGNORE INTO settings VALUES ('start_text', 'Добро пожаловать в GitMC Shop!')")
    conn.commit()
    conn.close()

class Registration(StatesGroup):
    waiting_captcha = State()
    waiting_nick = State()

class AddProduct(StatesGroup):
    name = State()
    desc = State()
    weight = State()
    photo = State()
    base = State()

bot = Bot(token=API_TOKEN)
dp = Dispatcher()

def main_menu_kb():
    kb = [
        [KeyboardButton(text="🛒 Товары"), KeyboardButton(text="👤 Профиль")],
        [KeyboardButton(text="🎡 Рулетка"), KeyboardButton(text="💳 Пополнить")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

@dp.message(F.text == "👤 Профиль")
async def user_profile(message: types.Message):
    conn = sqlite3.connect(DB_NAME)
    user = conn.execute("SELECT custom_nick, balance FROM users WHERE id = ?", (message.from_user.id,)).fetchone()
    conn.close()
    if user:
        await message.answer(f"👤 **Профиль**\n\nНик: {user[0]}\nБаланс: {user[1]} руб.")
    else:
        await message.answer("Вы не зарегистрированы! Напишите /start")

@dp.message(F.text == "🛒 Товары")
async def show_prods(message: types.Message):
    conn = sqlite3.connect(DB_NAME)
    prods = conn.execute("SELECT name, desc, weight, photo FROM products").fetchall()
    conn.close()
    if not prods:
        await message.answer("В магазине пока пусто.")
        return
    for p in prods:
        cap = f"📦 **{p[0]}**\n\n{p[1]}\n⚖️ Вес: {p[2]}"
        try:
            await message.answer_photo(photo=p[3], caption=cap)
        except:
            await message.answer(cap + "\n(Ошибка фото)")

@dp.message(F.text == "💳 Пополнить")
async def top_up(message: types.Message):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="CryptoBot", callback_data="pay_crypto")],
        [InlineKeyboardButton(text="Карта (РФ)", callback_data="pay_card")]
    ])
    await message.answer("Выберите способ оплаты:", reply_markup=kb)

@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    conn = sqlite3.connect(DB_NAME)
    user = conn.execute("SELECT id FROM users WHERE id = ?", (message.from_user.id,)).fetchone()
    if user:
        text = conn.execute("SELECT value FROM settings WHERE key = 'start_text'").fetchone()[0]
        await message.answer(text, reply_markup=main_menu_kb())
        await state.clear()
    else:
        n1, n2 = random.randint(1, 10), random.randint(1, 10)
        await state.update_data(res=n1+n2)
        await message.answer(f"🤖 **Капча**: Сколько будет {n1} + {n2}?")
        await state.set_state(Registration.waiting_captcha)

@dp.message(Registration.waiting_captcha)
async def process_captcha(message: types.Message, state: FSMContext):
    data = await state.get_data()
    try:
        if int(message.text) == data['res']:
            await state.set_state(Registration.waiting_nick)
            await message.answer("✅ Верно! Введите ваш ник:")
        else:
            await message.answer("❌ Неверно, попробуйте ещё раз /start")
            await state.clear()
    except:
        await state.clear()

@dp.message(Registration.waiting_nick)
async def process_nick(message: types.Message, state: FSMContext):
    conn = sqlite3.connect(DB_NAME)
    conn.execute("INSERT INTO users (id, username, custom_nick) VALUES (?, ?, ?)",
               (message.from_user.id, message.from_user.username, message.text))
    conn.commit()
    conn.close()
    await state.clear()
    await message.answer("✅ Регистрация завершена!", reply_markup=main_menu_kb())

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())