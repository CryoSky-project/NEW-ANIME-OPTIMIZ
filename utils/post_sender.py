# -*- coding: utf-8 -*-
"""
utils/post_sender.py
Anime posterlari, qismlari (video/fayl) va kanalga xabar yuborish xizmati
"""

import json
import html
import asyncio
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from config import ADMINS, MAIN_USERNAMES, MAIN_CHANNELS, BOT_USERNAME
from loader import bot
from database import (
    get_kino_by_code, increment_stat, is_user_vip, get_global_forward_lock
)

async def get_forward_settings(u_id: int, anime_individual_setting: bool, anime_type: str = 'oddiy') -> bool:
    """
    Xabarning boshqalarga yuborilishini (Forward / protect_content) sozlash
    """
    if anime_type == 'vip':
        if u_id in ADMINS:
            return False
        return True

    if u_id in ADMINS:
        return False

    is_v = False
    try:
        is_v = await is_user_vip(u_id)
    except Exception:
        pass

    if is_v:
        return False

    global_lock = await get_global_forward_lock()
    if global_lock:
        return True

    return not anime_individual_setting

async def send_anime_parts(user_id: int, code: str):
    """
    Animening barcha qismlarini (video yoki hujjat sifatida) navbat bilan foydalanuvchiga yuborish
    """
    kino = await get_kino_by_code(code)
    if not kino:
        await bot.send_message(user_id, "❌ Anime kodi topilmadi.")
        return

    title = kino.get('title', 'Noma\'lum')
    parts = kino.get('parts_file_ids') or kino.get('file_ids', [])
    if isinstance(parts, str):
        try:
            parts = json.loads(parts)
        except Exception:
            parts = [parts]

    await bot.send_message(user_id, f"🎬 <b>{title}</b> barcha qismlari yuborilmoqda...", parse_mode="HTML")

    bot_user = await bot.get_me()
    footer_text = f"🤖 @{bot_user.username}"
    if MAIN_USERNAMES and len(MAIN_USERNAMES) > 0 and MAIN_USERNAMES[0]:
        footer_text += f" | @{MAIN_USERNAMES[0]}"

    p_status = await get_forward_settings(user_id, kino.get('forward_enabled', True), kino.get('anime_type', 'oddiy'))

    for idx, f_id in enumerate(parts, 1):
        caption_text = f"📂 <b>{title} [{idx}-qism]</b>\n\n{footer_text}"
        try:
            await bot.send_video(user_id, f_id, caption=caption_text, parse_mode="HTML", protect_content=p_status)
            await asyncio.sleep(0.2)
        except Exception:
            try:
                await bot.send_document(user_id, f_id, caption=caption_text, parse_mode="HTML", protect_content=p_status)
                await asyncio.sleep(0.2)
            except Exception:
                pass

async def send_reklama_post(user_id: int, code: str, is_step2: bool = False):
    """
    Animening 1- yoki 2-postini (havola tugmasi bilan) foydalanuvchiga yuborish
    is_step2 == False -> '🎬 Tomosha qilish' callback tugmasi (tekshiruvdan oldin)
    is_step2 == True  -> Kanalga to'g'ridan-to'g'ri o'tuvchi URL tugmasi (tekshiruvdan o'tgach)
    """
    kino = await get_kino_by_code(code)
    if not kino:
        await bot.send_message(user_id, "❌ Kod topilmadi.")
        return

    title = html.escape(kino.get('title', 'Noma\'lum'))
    parts_count = kino.get('post_count', 0)
    genre = html.escape(kino.get('genre', 'Anime'))
    ovoz_berdi = html.escape(kino.get('ovoz_berdi', ''))

    try:
        bot_user = await bot.get_me()
        my_bot_username = f"@{bot_user.username}"
    except Exception:
        my_bot_username = ""

    caption = f"✽ ──...──:•°⛩°•:──...──╮\n"
    caption += f"    ✨ <b>{title}</b> ✨\n"
    caption += f". . . . . . . . . . . . . . . . . . . . . . . ──\n"
    caption += f"🎞 <b>Qismlar soni :</b> {parts_count}\n"
    caption += f". . . ── . . . . . . . . . . . . . . . . . . . .\n"
    caption += f"🖋 <b>Janri :</b> {genre}\n"
    caption += f". . . . . . . . . . . . . . . . . . . . . . . ──\n"

    if ovoz_berdi:
        caption += f"🎙 <b>Ovoz berdi :</b> {ovoz_berdi}\n"
        caption += f". . . ── . . . . . . . . . . . . . . . . . . . .\n"

    caption += f"💭 <b>Tili :</b> O'zbek\n"
    caption += f". . . ── . . . . . . . . . . . . . . . . . . . .\n"
    caption += f"🔍 <b>Kod :</b> {code}\n"
    caption += f". . .  ── . . . . . . . . . . . . . . . . . . . .\n"

    if my_bot_username:
        caption += f"🌐 Manzil: {my_bot_username}\n"

    anime_searched = kino.get('searched', 0) or 0
    caption += f"\n🔍 <b>Qidirishlar soni :</b> {anime_searched:,}".replace(",", " ")

    poster = kino.get('poster_file_id')
    media_type = kino.get('media_type', 'photo')
    parts_list = kino.get('parts_file_ids') or []
    if isinstance(parts_list, str):
        try:
            parts_list = json.loads(parts_list)
        except Exception:
            parts_list = [parts_list]

    button_url = kino.get('button_url')

    # Faqat 1 ta qism bo'lsa va button_url yo'q bo'lsa — darhol faylni yuboramiz
    if len(parts_list) == 1 and not button_url:
        try:
            if media_type == "video":
                await bot.send_video(user_id, poster, caption=caption, parse_mode="HTML")
            else:
                await bot.send_photo(user_id, poster, caption=caption, parse_mode="HTML")
            await increment_stat(code, "viewed")
            p_status = await get_forward_settings(user_id, kino.get('forward_enabled', True), kino.get('anime_type', 'oddiy'))
            try:
                await bot.send_video(user_id, parts_list[0], caption=f"▶️ 1-qism | {title}", parse_mode="HTML", protect_content=p_status)
            except Exception:
                await bot.send_document(user_id, parts_list[0], caption=f"▶️ 1-qism | {title}", parse_mode="HTML", protect_content=p_status)
        except Exception:
            await bot.send_message(user_id, "❌ Anime yuborishda xatolik yuz berdi.\nIltimos, keyinroq qayta urinib ko'ring.")
        return

    builder = InlineKeyboardBuilder()
    btn_text = kino.get('button_text') or "🎬 Tomosha qilish"
    if button_url:
        if is_step2:
            builder.button(text=btn_text, url=button_url)
        else:
            builder.button(text=btn_text, callback_data=f"watch_step2:{code}")
    else:
        builder.button(text=btn_text, callback_data=f"select_part:{code}:1")

    try:
        if media_type == "video":
            await bot.send_video(user_id, poster, caption=caption, reply_markup=builder.as_markup(), parse_mode="HTML")
        else:
            await bot.send_photo(user_id, poster, caption=caption, reply_markup=builder.as_markup(), parse_mode="HTML")
        await increment_stat(code, "viewed")
    except Exception as e:
        error_text = str(e).lower()
        if "photo as video" in error_text or ("video" in error_text and media_type == "video"):
            try:
                await bot.send_photo(user_id, poster, caption=caption, reply_markup=builder.as_markup(), parse_mode="HTML")
            except Exception:
                await bot.send_message(user_id, "❌ Anime posteri yuborilmadi.")
        elif "photo" in error_text and media_type == "photo":
            try:
                await bot.send_video(user_id, poster, caption=caption, reply_markup=builder.as_markup(), parse_mode="HTML")
            except Exception:
                await bot.send_message(user_id, "❌ Anime videosi yuborilmadi.")
        else:
            await bot.send_message(user_id, "❌ Anime yuborishda kutilmagan xatolik yuz berdi.")

async def send_channel_post(channel_id, kino: dict, code: str):
    """Kanalga yangi anime postini joylash"""
    title = html.escape(kino.get('title', 'Noma\'lum'))
    parts_count = kino.get('post_count', 0)
    genre = html.escape(kino.get('genre', 'Anime'))
    ovoz_berdi = html.escape(kino.get('ovoz_berdi', ''))

    current_username = ""
    if channel_id in MAIN_CHANNELS:
        try:
            idx = MAIN_CHANNELS.index(channel_id)
            if idx < len(MAIN_USERNAMES) and MAIN_USERNAMES[idx]:
                current_username = f"@{MAIN_USERNAMES[idx]}"
        except Exception:
            pass

    caption = "✽ ──...──:•°⛩°•:──...──╮\n"
    caption += f"    ✨ {title} ✨\n"
    caption += ". . . . . . . . . . . . . . . . . . . . . . . ──\n"
    caption += f"🎞 Qismlar soni : {parts_count}\n"
    caption += ". . . ── . . . . . . . . . . . . . . . . . . . .\n"
    caption += f"🖋 Janri : {genre}\n"
    caption += ". . . . . . . . . . . . . . . . . . . . . . . ──\n"

    if ovoz_berdi:
        caption += f"🎙 Ovoz berdi : {ovoz_berdi}\n"
        caption += ". . . ── . . . . . . . . . . . . . . . . . . . .\n"

    caption += "💭 Tili : O'zbek\n"
    caption += ". . . ── . . . . . . . . . . . . . . . . . . . .\n"
    caption += f"🔍 Kod : {code}\n"
    caption += ". . . ── . . . . . . . . . . . . . . . . . . . .\n"

    if current_username:
        caption += f"🌐 Manzil: {html.escape(current_username)}"

    button_text = kino.get('button_text') or "💎 Tomosha qilish 💎"
    button_url = kino.get('button_url') or f"https://t.me/{BOT_USERNAME}?start={code}"

    builder = InlineKeyboardBuilder()
    builder.button(text=button_text, url=button_url)

    media_type = kino.get('media_type', 'photo')
    try:
        if media_type == "photo":
            await bot.send_photo(channel_id, kino['poster_file_id'], caption=caption, reply_markup=builder.as_markup(), parse_mode="HTML")
        elif media_type == "video":
            await bot.send_video(channel_id, kino['poster_file_id'], caption=caption, reply_markup=builder.as_markup(), parse_mode="HTML")
        else:
            await bot.send_document(channel_id, kino['poster_file_id'], caption=caption, reply_markup=builder.as_markup(), parse_mode="HTML")
    except Exception as e:
        print(f"Kanalga ({channel_id}) post yuborishda xatolik: {e}")
