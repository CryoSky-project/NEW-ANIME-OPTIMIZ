# -*- coding: utf-8 -*-
"""
utils/middleware.py
Foydalanuvchilar faolligini keshlab, ma'lumotlar bazasiga tejamkor yozish (RAM-saving middleware)
"""

import time
import asyncio
import logging
from aiogram import BaseMiddleware
from database import update_users_activity_batch

logger = logging.getLogger(__name__)

_activity_buffer = set()
_activity_last_logged = {}  # {user_id: timestamp} 24 soatlik kesh
ACTIVITY_FLUSH_INTERVAL = 30  # soniya


class ActivityMiddleware(BaseMiddleware):
    """
    Foydalanuvchini har 24 soatda faqat 1 marta ma'lumotlar bazasiga yozish (Server xotirasini tejash)
    """
    async def __call__(self, handler, event, data: dict):
        user = None
        if hasattr(event, "from_user"):
            user = event.from_user
        elif hasattr(event, "message") and hasattr(event.message, "from_user"):
            user = event.message.from_user

        if user and user.id:
            now = time.time()
            last_time = _activity_last_logged.get(user.id, 0)
            if now - last_time > 86400:  # 24 soat
                _activity_buffer.add(user.id)
                _activity_last_logged[user.id] = now
                # Kesh juda kattalashib ketmasligi uchun (50 000 dan oshsa) eskilarni tozalash
                if len(_activity_last_logged) > 50000:
                    oldest = sorted(_activity_last_logged, key=lambda k: _activity_last_logged[k])[:20000]
                    for k in oldest:
                        _activity_last_logged.pop(k, None)

        return await handler(event, data)


async def activity_flush_loop():
    """Har 30 soniyada yig'ilgan foydalanuvchilar faolligini DB-ga batch shaklda yozish"""
    while True:
        try:
            await asyncio.sleep(ACTIVITY_FLUSH_INTERVAL)
            if not _activity_buffer:
                continue
            ids = list(_activity_buffer)
            _activity_buffer.clear()
            try:
                await update_users_activity_batch(ids)
            except Exception as e:
                _activity_buffer.update(ids)
                logger.error(f"[ACTIVITY FLUSH] {e}")
        except asyncio.CancelledError:
            if _activity_buffer:
                try:
                    await update_users_activity_batch(list(_activity_buffer))
                except Exception:
                    pass
            raise
        except Exception as e:
            logger.error(f"[ACTIVITY LOOP] {e}")
