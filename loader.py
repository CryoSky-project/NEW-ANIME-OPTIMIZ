# -*- coding: utf-8 -*-
"""
loader.py
Bot va Dispatcher nusxalarini sozlash va initsializatsiya qilish
"""

from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.storage.memory import MemoryStorage
from config import API_TOKEN, LOCAL_BOT_API, logger

try:
    import ujson
    _json_loads = ujson.loads
    _json_dumps = ujson.dumps
except ImportError:
    import json
    _json_loads = json.loads
    _json_dumps = json.dumps

if LOCAL_BOT_API:
    from aiogram.client.session.aiohttp import AiohttpSession
    from aiogram.client.telegram import TelegramAPIServer
    _bot_session = AiohttpSession(
        api=TelegramAPIServer.from_base(LOCAL_BOT_API, is_local=True),
        json_loads=_json_loads,
        json_dumps=_json_dumps,
        timeout=15.0
    )
    bot = Bot(
        token=API_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
        session=_bot_session,
    )
    logger.info(f"⚡ Local Telegram Bot API ulangan: {LOCAL_BOT_API}")
else:
    from aiogram.client.session.aiohttp import AiohttpSession
    _bot_session = AiohttpSession(
        json_loads=_json_loads,
        json_dumps=_json_dumps,
        timeout=15.0
    )
    bot = Bot(
        token=API_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
        session=_bot_session,
    )

import asyncio
try:
    asyncio.get_event_loop()
except RuntimeError:
    asyncio.set_event_loop(asyncio.new_event_loop())

storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# --- Guruh/superguruh xabarlarini e'tiborsiz qoldirish (faqat shaxsiy chatga javob berish) ---
@dp.message.outer_middleware()
async def _ignore_group_messages(handler, event, data):
    try:
        if event.chat and event.chat.type in ("group", "supergroup", "channel"):
            return
    except Exception:
        pass
    return await handler(event, data)
