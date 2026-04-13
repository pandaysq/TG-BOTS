import asyncio
import random
import json
import aiosqlite
import time
import os
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from collections import Counter

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from dotenv import load_dotenv

load_dotenv()

try:
    from openai import AsyncOpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False

BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "YOUR_API_KEY")
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
OPENROUTER_MODEL = "deepseek/deepseek-chat"

NEWS_CHANNEL = os.getenv("NEWS_CHANNEL", "@YourChannel")
NEWS_CHANNEL_LINK = os.getenv("NEWS_CHANNEL_LINK", "https://t.me/YourChannel")

PRICE_TICK_INTERVAL = 60 * 60
NEWS_INTERVAL = 60 * 60
EVENT_INTERVAL = 60 * 60 * 3
DAILY_NEWS_TIME = 12
GOLDEN_PUMPKIN_CHANCE = 1 / 100_000

if HAS_OPENAI and OPENROUTER_API_KEY:
    ai_client = AsyncOpenAI(api_key=OPENROUTER_API_KEY, base_url=OPENROUTER_BASE_URL)
else:
    ai_client = None

storage = MemoryStorage()
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=storage)