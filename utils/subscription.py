# -*- coding: utf-8 -*-
from __future__ import annotations
"""
utils/subscription.py
Majburiy va homiy kanallarga obunani tekshirish xizmati
"""

import time
import asyncio
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from config import (
    ADMINS, CHANNELS, LINKS, MAIN_CHANNELS, EXTRA_LINKS, BOT_USERNAME
)
from loader import bot
from database import remove_pending_request, is_request_pending

# ====================== OBUNA KESHI TIZIMI ======================
_user_sub_cache: dict[int, float] = {}
_USER_SUB_CACHE_TTL = 3600  # 1 soat (yoki chat_member hodisasi orqali tozalanadi)

def invalidate_subscription_cache(user_id: int | None = None):
    """Obuna keshini tozalash"""
    if user_id is None:
        _user_sub_cache.clear()
    else:
        _user_sub_cache.pop(user_id, None)

def mark_user_subscribed(user_id: int):
    """Foydalanuvchining barcha kanallarga to'liq obuna bo'lganini keshlaydi"""
    _user_sub_cache[user_id] = time.time()
    if len(_user_sub_cache) > 10000:
        oldest = sorted(_user_sub_cache, key=lambda k: _user_sub_cache[k])[:3000]
        for k in oldest:
            _user_sub_cache.pop(k, None)

async def _check_single_channel(channel_id, idx: int, user_id: int):
    """Bitta kanal bo'yicha foydalanuvchining a'zoligini yoki so'rovini tekshirish"""
    try:
        cid_int = int(channel_id)
    except (TypeError, ValueError):
        cid_int = channel_id

    link = LINKS[idx] if idx < len(LINKS) else ""

    try:
        member = await bot.get_chat_member(channel_id, user_id)
        if member.status in ("member", "administrator", "creator"):
            try:
                await remove_pending_request(user_id, cid_int)
            except Exception:
                pass
            return None
        elif member.status in ("left", "kicked"):
            is_pending = False
            try:
                is_pending = await is_request_pending(user_id, cid_int)
            except Exception:
                pass
            if not is_pending:
                return (channel_id, link)
            return None
        else:
            is_pending = False
            try:
                is_pending = await is_request_pending(user_id, cid_int)
            except Exception:
                pass
            if not is_pending:
                return (channel_id, link)
            return None
    except Exception:
        is_pending = False
        try:
            is_pending = await is_request_pending(user_id, cid_int)
        except Exception:
            pass
        if not is_pending:
            return (channel_id, link)
        return None

async def get_unsubscribed_channels(user_id: int, force_check: bool = False, ignore_admin: bool = False) -> list:
    """
    Foydalanuvchining kanallarga obunasini parallel va kesh bilan tekshiradi.
    To'liq obuna bo'lsa darhol [] qaytaradi.
    """
    if not ignore_admin and user_id in ADMINS:
        return []

    # 1. Keshni tekshirish
    if not force_check:
        cached_ts = _user_sub_cache.get(user_id)
        if cached_ts and (time.time() - cached_ts < _USER_SUB_CACHE_TTL):
            return []

    if not CHANNELS:
        return []

    # 2. Barcha kanallarni bir vaqtda parallel tekshirish
    tasks = [
        _check_single_channel(channel_id, idx, user_id)
        for idx, channel_id in enumerate(CHANNELS)
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    unsubscribed = []
    for res in results:
        if isinstance(res, tuple):
            unsubscribed.append(res)

    # 3. Keshni yangilash
    if not unsubscribed:
        mark_user_subscribed(user_id)
    else:
        invalidate_subscription_cache(user_id)

    return unsubscribed

def get_channel_btn_text(channel_id) -> str:
    """Kanal uchun tugma matnini qaytarish: Asosiy yoki Homiy kanal"""
    if channel_id in MAIN_CHANNELS:
        return "➕ Asosiy kanal"
    return "➕ Homiy kanal"

async def make_unsubscribed_markup(user_id: int, code: str = None, unsubscribed: list = None) -> InlineKeyboardMarkup | None:
    """Obuna bo'lish kerak bo'lgan kanallar ro'yxatini Inline tugma sifatida shakllantiradi"""
    if unsubscribed is None:
        unsubscribed = await get_unsubscribed_channels(user_id)

    if not unsubscribed:
        return None

    builder = InlineKeyboardBuilder()

    for channel_id, channel_link in unsubscribed:
        btn_text = get_channel_btn_text(channel_id)
        builder.button(text=btn_text, url=channel_link)

    if EXTRA_LINKS:
        for name, link in EXTRA_LINKS:
            if link.startswith("http"):
                builder.button(text=f"🔗 {name}", url=link)

    builder.adjust(1)
    check_data = f"checksub:{code}" if code else "checksub:0"
    builder.row(InlineKeyboardButton(text="✅ Tekshirish", callback_data=check_data))
    builder.row(InlineKeyboardButton(text="💎 VIP olish", url=f"https://t.me/{BOT_USERNAME}?start=vip"))

    return builder.as_markup()

async def check_subscription(message_or_call, code: str = None) -> bool:
    """
    Umumiy tekshirish funksiyasi. Obuna bo'lmagan bo'lsa, ogohlantirish yuborib True qaytaradi (jarayonni to'xtatish uchun).
    """
    if hasattr(message_or_call, 'from_user'):
        user_id = message_or_call.from_user.id
    else:
        return False

    if user_id in ADMINS:
        return False

    unsubscribed = await get_unsubscribed_channels(user_id)
    if unsubscribed:
        markup = await make_unsubscribed_markup(user_id, code, unsubscribed=unsubscribed)
        text = "❗ Kanallarga obuna bo'ling, bot ishlamaydi!\n\nQuyidagi kanal(lar)ga obuna bo'ling:"
        if hasattr(message_or_call, 'message') and message_or_call.message:
            await message_or_call.message.answer(text, reply_markup=markup)
        else:
            await message_or_call.answer(text, reply_markup=markup)
        return True
    return False
