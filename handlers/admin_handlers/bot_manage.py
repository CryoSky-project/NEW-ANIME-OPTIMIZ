# -*- coding: utf-8 -*-
"""
handlers/admin_handlers/bot_manage.py
Admin '🤖 Bot paneli' menyusi:
- 🤖 Bot holati (Yoqish / O'chirish)
- 🗄 Bazalar bo'yicha (Baza olish, Baza yuklash, User qo'shish)
- 💎 VIP boshqaruvi
- 🎬 Anime statusi (Forward holati)
- ⚙️ Sozlamalar (Auto kod, Auto Post, Global Forward, Kodlar bo'yicha, Anime izlash auto)
- /clear_cache komandasi (Keshni tozalash)
- 🔙 Admin paneli
"""

import os
import re
import json
import uuid
import time
import shutil
import asyncio
import subprocess
import logging
from datetime import datetime, timedelta
import html
from aiogram import Router, F, types
from aiogram.filters import Command
from aiogram.types import FSInputFile, BufferedInputFile, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from config import ADMINS, SECRET_ADMINS, BOT_USERNAME, user_data
from loader import bot
from keyboards.admin_kb import (
    admin_panel_keyboard,
    admin_back_keyboard,
    bot_panel_keyboard,
    bot_status_keyboard,
    logs_keyboard,
    vip_management_keyboard,
    sozlamalar_keyboard,
    kodlar_boyicha_keyboard,
    bazalar_keyboard,
    baza_olish_keyboard
)
from utils.logger_manager import (
    get_log_lines,
    get_error_lines,
    get_full_log_bytes,
    clear_all_logs,
    get_logs_status_info
)
from database import (
    get_auto_kod_mode,
    set_auto_kod_mode,
    get_auto_post_mode,
    set_auto_post_mode,
    get_kodlar_royxati_mode,
    set_kodlar_royxati_mode,
    get_animeler_royxati_mode,
    set_animeler_royxati_mode,
    get_bot_active,
    set_bot_active,
    get_global_forward_lock,
    set_global_forward_lock,
    get_auto_search_mode,
    set_auto_search_mode,
    get_full_database_dump,
    get_users_database_dump,
    get_animes_database_dump,
    restore_database_from_dump,
    smart_restore_database,
    date_converter,
    add_multiple_users,
    clear_all_caches,
    get_kino_by_code,
    get_anime_forward_status,
    set_anime_forward_status,
    get_bot_setting,
    set_bot_setting
)

logger = logging.getLogger(__name__)
router = Router()

# Vaqtinchalik tasdiqlash kutayotgan baza yuklamalari: {token: {'users': [], 'kinos': [], 'channels': [], 'admin_id': int, 'time': float}}
_pending_restores: dict[str, dict] = {}


# ============================================================
# 🧹 /clear_cache KOMANDASI
# ============================================================
@router.message(Command('clear_cache'))
async def manual_clear_cache_handler(message: types.Message):
    """Barcha kesh va hotiralarni qo'lda tozalash"""
    if message.from_user.id not in ADMINS:
        return
    user_data.clear()
    clear_all_caches()
    await message.answer("🧹 <b>Barcha keshlar (RAM va DB) muvaffaqiyatli tozalandi!</b>", parse_mode="HTML")


# ============================================================
# 🤖 BOT PANELI ASOSIY MENYUSI
# ============================================================
@router.message(F.text == "🤖 Bot paneli")
async def bot_panel_menu(message: types.Message):
    """'🤖 Bot paneli' menyusini ochish"""
    if message.from_user.id not in ADMINS:
        return
    user_data.pop(message.from_user.id, None)
    is_secret = message.from_user.id in SECRET_ADMINS
    await message.answer(
        "🤖 <b>Bot paneli sozlamalari:</b>\n\nQuyidagi sozlamalardan birini tanlang:",
        parse_mode="HTML",
        reply_markup=bot_panel_keyboard(is_secret=is_secret)
    )


# ============================================================
# 🤖 BOT HOLATI (YOQISH / O'CHIRISH)
# ============================================================
@router.message(F.text == "🤖 Bot holati")
async def bot_holati_menu(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    is_active = await get_bot_active()
    status_text = "🟢 <b>FAOL (Ishlamoqda)</b>" if is_active else "🔴 <b>TO'XTATILGAN</b>"
    await message.answer(
        f"🤖 <b>Bot holati</b>\n\nHozirgi holat: {status_text}\n\nKerakli amalni tanlang:",
        parse_mode="HTML",
        reply_markup=bot_status_keyboard()
    )


@router.message(F.text == "✅ Botni yoqish")
async def botni_yoqish_handler(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    await set_bot_active(True)
    await message.answer("✅ <b>Bot muvaffaqiyatli yoqildi!</b> Endi barcha foydalanuvchilar undan foydalana oladi.", parse_mode="HTML")


@router.message(F.text == "⛔️ Botni o'chirish")
async def botni_ochirish_handler(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    await set_bot_active(False)
    await message.answer("⛔️ <b>Bot to'xtatildi!</b> Faqat adminlar foydalana oladi.", parse_mode="HTML")


# ============================================================
# 📜 LOGLAR BOSHQARUVI (2-3 KUNDA AVTO-TOZALASH VA QO'LDA TOZALASH)
# ============================================================
async def _send_log_lines(message: types.Message, lines: list, header: str):
    if not lines:
        await message.answer(f"{header}\n\n📭 Log bo'sh.", reply_markup=logs_keyboard())
        return
    text = "\n".join(lines)
    full = f"{header}\n\n<pre>{html.escape(text)}</pre>"
    if len(full) <= 4000:
        await message.answer(full, parse_mode="HTML", reply_markup=logs_keyboard())
    else:
        data = text.encode("utf-8")
        await message.answer_document(
            BufferedInputFile(data, filename=f"bot_log_{int(time.time())}.txt"),
            caption=header,
            reply_markup=logs_keyboard()
        )


@router.message(F.text == "📜 Loglar boshqaruvi")
async def logs_menu_handler(message: types.Message):
    """Loglar boshqaruvi bosh menyusi"""
    if message.from_user.id not in ADMINS:
        return
    info = await get_logs_status_info()
    text = (
        "📜 <b>Loglar boshqaruvi tizimi</b>\n\n"
        f"📊 Hozirgi loglar: <b>{info['total_lines']}</b> / {info['max_lines']} qator\n"
        f"⏱ Avto-tozalash davri: <b>{info['interval_days']}</b>\n"
        f"🧹 Oxirgi tozalangan: <b>{info['last_cleaned']}</b>\n"
        f"⏳ Keyingi tozalash: <b>{info['next_clean']}</b>\n\n"
        "<i>Kerakli amalni tanlang:</i>"
    )
    await message.answer(text, parse_mode="HTML", reply_markup=logs_keyboard())


@router.message(F.text == "📜 So'nggi 50 qator")
async def logs_last_50_handler(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    lines = get_log_lines(50)
    await _send_log_lines(message, lines, f"📜 <b>So'nggi {len(lines)} qator loglar:</b>")


@router.message(F.text == "📜 So'nggi 100 qator")
async def logs_last_100_handler(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    lines = get_log_lines(100)
    await _send_log_lines(message, lines, f"📜 <b>So'nggi {len(lines)} qator loglar:</b>")


@router.message(F.text == "⚠️ Faqat xatolar")
async def logs_errors_only_handler(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    err_lines = get_error_lines(100)
    await _send_log_lines(message, err_lines, f"⚠️ <b>So'nggi {len(err_lines)} ta xato / ogohlantirish:</b>")


@router.message(F.text == "📂 To'liq log fayl")
async def logs_full_file_handler(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    data, count = get_full_log_bytes()
    if count == 0:
        await message.answer("📭 Hozircha hech qanday log mavjud emas.", reply_markup=logs_keyboard())
        return
    await message.answer_document(
        BufferedInputFile(data, filename=f"bot_full_log_{datetime.now().strftime('%Y_%m_%d_%H_%M')}.txt"),
        caption=f"📂 <b>To'liq log fayli</b> ({count} qator)",
        parse_mode="HTML",
        reply_markup=logs_keyboard()
    )


@router.message(F.text == "🗑 Logni tozalash")
async def logs_clear_handler(message: types.Message):
    """Qo'lda darhol loglarni to'liq tozalash"""
    if message.from_user.id not in ADMINS and message.from_user.id not in SECRET_ADMINS:
        await message.answer("⛔️ Bu amal faqat adminlar uchun.", reply_markup=logs_keyboard())
        return
    cleared = await clear_all_logs()
    info = await get_logs_status_info()
    await message.answer(
        f"🗑 <b>Loglar to'liq tozalandi!</b>\n\n"
        f"🧹 O'chirilgan qatorlar: <b>{cleared}</b> ta\n"
        f"💾 RAM buferi va fayllar (bot.log, nohup.out) tozalandi.\n"
        f"⏰ Keyingi avtomatik tozalash: <b>{info['next_clean']}</b>",
        parse_mode="HTML",
        reply_markup=logs_keyboard()
    )


@router.message(F.text == "🔙 Bot holati")
async def logs_back_to_status(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    await bot_holati_menu(message)

@router.message(F.text == "⚙️ Sozlamalar")
@router.message(F.text == "🔙 Sozlamalar")
async def sozlamalar_menu(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    user_data.pop(message.from_user.id, None)
    await message.answer("⚙️ <b>Sozlamalar menyusi:</b>", parse_mode="HTML", reply_markup=sozlamalar_keyboard())


# --- 📋 Kodlar bo'yicha ---
@router.message(F.text == "📋 Kodlar bo'yicha")
async def kodlar_boyicha_menu(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    mode = await get_kodlar_royxati_mode()
    rejim_text = "✅ Hozirgi rejim: <b>Birdaniga hammasi</b>" if mode == 'all' else "✅ Hozirgi rejim: <b>Bo'lim-bo'lim</b>"
    await message.answer(f"📋 <b>Kodlar bo'yicha:</b>\n\n{rejim_text}", parse_mode="HTML", reply_markup=kodlar_boyicha_keyboard())


@router.message(F.text == "📄 Kodlar rejimi")
async def auto_kodlar_menu(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    mode = await get_kodlar_royxati_mode()
    builder = InlineKeyboardBuilder()
    if mode == 'all':
        builder.button(text="🔄 Bo'lim-bo'limga o'tkazish", callback_data="rejim_kodlar:bolim")
        rejim_text = "Hozirgi rejim: <b>Hammasi birdan</b>"
    else:
        builder.button(text="🔄 Hammasi birdanga o'tkazish", callback_data="rejim_kodlar:all")
        rejim_text = "Hozirgi rejim: <b>Bo'lim-bo'lim</b>"
    builder.adjust(1)
    await message.answer(
        f"📋 <b>Kodlar ro'yxati rejimi</b>\n\n{rejim_text}\n\nO'zgartirish uchun bosing:",
        parse_mode="HTML",
        reply_markup=builder.as_markup()
    )


@router.callback_query(F.data.startswith("rejim_kodlar:"))
async def rejim_kodlar_toggle_callback(call: types.CallbackQuery):
    await call.answer()
    if call.from_user.id not in ADMINS:
        return
    new_mode = call.data.split(":")[1]
    await set_kodlar_royxati_mode(new_mode == 'all')
    builder = InlineKeyboardBuilder()
    if new_mode == 'all':
        builder.button(text="🔄 Bo'lim-bo'limga o'tkazish", callback_data="rejim_kodlar:bolim")
        rejim_text = "Hozirgi rejim: <b>Hammasi birdan</b>"
    else:
        builder.button(text="🔄 Hammasi birdanga o'tkazish", callback_data="rejim_kodlar:all")
        rejim_text = "Hozirgi rejim: <b>Bo'lim-bo'lim</b>"
    builder.adjust(1)
    try:
        await call.message.edit_text(
            f"📋 <b>Kodlar ro'yxati rejimi</b>\n\n{rejim_text}\n\nO'zgartirish uchun bosing:",
            parse_mode="HTML",
            reply_markup=builder.as_markup()
        )
    except Exception:
        pass


@router.message(F.text == "📋 Animeler rejimi")
async def auto_barcha_animelar_menu(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    mode = await get_animeler_royxati_mode()
    builder = InlineKeyboardBuilder()
    if mode == 'all':
        builder.button(text="🔄 Bo'lim-bo'limga o'tkazish", callback_data="rejim_animeler:bolim")
        rejim_text = "Hozirgi rejim: <b>Hammasi birdan</b>"
    else:
        builder.button(text="🔄 Hammasi birdanga o'tkazish", callback_data="rejim_animeler:all")
        rejim_text = "Hozirgi rejim: <b>Bo'lim-bo'lim</b>"
    builder.adjust(1)
    await message.answer(
        f"🎞 <b>Barcha animelar rejimi</b>\n\n{rejim_text}\n\nO'zgartirish uchun bosing:",
        parse_mode="HTML",
        reply_markup=builder.as_markup()
    )


@router.callback_query(F.data.startswith("rejim_animeler:"))
async def rejim_animeler_toggle_callback(call: types.CallbackQuery):
    await call.answer()
    if call.from_user.id not in ADMINS:
        return
    new_mode = call.data.split(":")[1]
    await set_animeler_royxati_mode(new_mode == 'all')
    builder = InlineKeyboardBuilder()
    if new_mode == 'all':
        builder.button(text="🔄 Bo'lim-bo'limga o'tkazish", callback_data="rejim_animeler:bolim")
        rejim_text = "Hozirgi rejim: <b>Hammasi birdan</b>"
    else:
        builder.button(text="🔄 Hammasi birdanga o'tkazish", callback_data="rejim_animeler:all")
        rejim_text = "Hozirgi rejim: <b>Bo'lim-bo'lim</b>"
    builder.adjust(1)
    try:
        await call.message.edit_text(
            f"🎞 <b>Barcha animelar rejimi</b>\n\n{rejim_text}\n\nO'zgartirish uchun bosing:",
            parse_mode="HTML",
            reply_markup=builder.as_markup()
        )
    except Exception:
        pass


# --- 🔢 Auto kod ---
@router.message(F.text == "🔢 Auto kod")
async def auto_kod_menu(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    is_on = await get_auto_kod_mode()
    holat = "✅ Yoqilgan" if is_on else "❌ O'chirilgan"
    builder = InlineKeyboardBuilder()
    if is_on:
        builder.button(text="❌ O'chirish", callback_data="auto_kod:off")
    else:
        builder.button(text="✅ Yoqish", callback_data="auto_kod:on")
    await message.answer(
        f"🔢 <b>Auto kod rejimi</b>\n\n"
        f"Hozirgi holat: <b>{holat}</b>\n\n"
        f"• <b>Yoqilgan</b> — anime yuklashda kod avtomatik qo'yiladi (1, 2, 3...)\n"
        f"• <b>O'chirilgan</b> — kodni admin o'zi kiritadi",
        parse_mode="HTML",
        reply_markup=builder.as_markup()
    )


@router.callback_query(F.data.startswith("auto_kod:"))
async def auto_kod_toggle_callback(call: types.CallbackQuery):
    await call.answer()
    if call.from_user.id not in ADMINS:
        return
    action = call.data.split(":")[1]
    is_on = (action == "on")
    await set_auto_kod_mode(is_on)
    holat = "✅ Yoqilgan" if is_on else "❌ O'chirilgan"
    builder = InlineKeyboardBuilder()
    if is_on:
        builder.button(text="❌ O'chirish", callback_data="auto_kod:off")
    else:
        builder.button(text="✅ Yoqish", callback_data="auto_kod:on")
    try:
        await call.message.edit_text(
            f"🔢 <b>Auto kod rejimi</b>\n\n"
            f"Hozirgi holat: <b>{holat}</b>\n\n"
            f"• <b>Yoqilgan</b> — anime yuklashda kod avtomatik qo'yiladi (1, 2, 3...)\n"
            f"• <b>O'chirilgan</b> — kodni admin o'zi kiritadi",
            parse_mode="HTML",
            reply_markup=builder.as_markup()
        )
    except Exception:
        pass


# --- 🔒 Global Forward ---
@router.message(F.text == "🔒 Global Forward")
async def global_forward_status_menu(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    is_locked = await get_global_forward_lock()
    status_text = "🚫 <b>BLOKLANGAN (OFF)</b>" if is_locked else "✅ <b>RUXSAT BERILGAN (ON)</b>"
    text = (
        f"🔒 <b>GLOBAL FORWARD SOZLAMASI</b>\n\n"
        f"Hozirgi holat: {status_text}\n\n"
        f"Agar <b>BLOKLANGAN</b> bo'lsa, hech kim (Admin/VIP dan tashqari) videoni forward qila olmaydi.\n"
        f"Agar <b>RUXSAT BERILGAN</b> bo'lsa, har bir anime o'z sozlamasi bo'yicha ishlaydi.\n\n"
        f"O'zgartirish uchun pastdagi tugmani bosing:"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="🔓 Yoqish (ON)", callback_data="g_fwd:on")
    builder.button(text="🔒 O'chirish (OFF)", callback_data="g_fwd:off")
    builder.adjust(2)
    await message.answer(text, reply_markup=builder.as_markup(), parse_mode="HTML")


@router.callback_query(F.data.startswith("g_fwd:"))
async def global_forward_callback(call: types.CallbackQuery):
    if call.from_user.id not in ADMINS:
        return
    action = call.data.split(":")[1]
    if action == "off":
        await set_global_forward_lock(True)
        new_status = "🚫 <b>BLOKLANGAN (OFF)</b>"
        await call.answer("🔒 Barcha animelar bloklandi!")
    else:
        await set_global_forward_lock(False)
        new_status = "✅ <b>RUXSAT BERILGAN (ON)</b>"
        await call.answer("🔓 Cheklov olib tashlandi!")

    text = (
        f"🔒 <b>GLOBAL FORWARD SOZLAMASI</b>\n\n"
        f"Hozirgi holat: {new_status}\n\n"
        f"Agar <b>BLOKLANGAN</b> bo'lsa, hech kim (Admin/VIP dan tashqari) videoni forward qila olmaydi.\n"
        f"Agar <b>RUXSAT BERILGAN</b> bo'lsa, har bir anime o'z sozlamasi bo'yicha ishlaydi.\n\n"
        f"O'zgartirish uchun pastdagi tugmani bosing:"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="🔓 Yoqish (ON)", callback_data="g_fwd:on")
    builder.button(text="🔒 O'chirish (OFF)", callback_data="g_fwd:off")
    builder.adjust(2)
    try:
        await call.message.edit_text(text, reply_markup=builder.as_markup(), parse_mode="HTML")
    except Exception:
        pass


# --- 📢 Auto Post ---
@router.message(F.text == "📢 Auto Post")
@router.message(F.text == "📢 Auto post")
async def auto_post_menu(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    is_on = await get_auto_post_mode()
    holat = "✅ Yoqilgan" if is_on else "❌ O'chirilgan"
    builder = InlineKeyboardBuilder()
    if is_on:
        builder.button(text="❌ O'chirish", callback_data="auto_post:off")
    else:
        builder.button(text="✅ Yoqish", callback_data="auto_post:on")
    await message.answer(
        f"📢 <b>Auto post rejimi</b>\n\n"
        f"Hozirgi holat: <b>{holat}</b>\n\n"
        f"• <b>Yoqilgan</b> — yangi anime qo'shilganda asosiy kanallarga avtomatik post yuboriladi\n"
        f"• <b>O'chirilgan</b> — anime qo'shiladi lekin kanalga avtomatik post ketmaydi",
        parse_mode="HTML",
        reply_markup=builder.as_markup()
    )


@router.callback_query(F.data.startswith("auto_post:"))
async def auto_post_toggle_callback(call: types.CallbackQuery):
    await call.answer()
    if call.from_user.id not in ADMINS:
        return
    action = call.data.split(":")[1]
    is_on = (action == "on")
    await set_auto_post_mode(is_on)
    holat = "✅ Yoqilgan" if is_on else "❌ O'chirilgan"
    builder = InlineKeyboardBuilder()
    if is_on:
        builder.button(text="❌ O'chirish", callback_data="auto_post:off")
    else:
        builder.button(text="✅ Yoqish", callback_data="auto_post:on")
    try:
        await call.message.edit_text(
            f"📢 <b>Auto post rejimi</b>\n\n"
            f"Hozirgi holat: <b>{holat}</b>\n\n"
            f"• <b>Yoqilgan</b> — yangi anime qo'shilganda asosiy kanallarga avtomatik post yuboriladi\n"
            f"• <b>O'chirilgan</b> — anime qo'shiladi lekin kanalga avtomatik post ketmaydi",
            parse_mode="HTML",
            reply_markup=builder.as_markup()
        )
    except Exception:
        pass


# --- 🔍 Anime izlash auto ---
@router.message(F.text == "🔍 Anime izlash auto")
async def auto_search_sozlamalar(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    user_on = await get_auto_search_mode('user')
    admin_on = await get_auto_search_mode('admin')

    user_icon = "✅" if user_on else "❌"
    admin_icon = "✅" if admin_on else "❌"

    builder = InlineKeyboardBuilder()
    builder.button(
        text=f"👤 User panel: {user_icon}",
        callback_data=f"auto_search:user:{'off' if user_on else 'on'}"
    )
    builder.button(
        text=f"👮 Admin panel: {admin_icon}",
        callback_data=f"auto_search:admin:{'off' if admin_on else 'on'}"
    )
    builder.adjust(1)

    await message.answer(
        f"🔍 <b>Anime izlash auto rejimi</b>\n\n"
        f"👤 User panel uchun: <b>{user_icon} {'Yoqilgan' if user_on else 'Ochirilgan'}</b>\n"
        f"👮 Admin panel uchun: <b>{admin_icon} {'Yoqilgan' if admin_on else 'Ochirilgan'}</b>\n\n"
        f"• <b>Yoqilgan</b> — foydalanuvchi to'g'ridan-to'g'ri anime nomi yoki kodini yuborganda avtomatik izlaydi\n"
        f"• <b>O'chirilgan</b> — faqat \"🔍 Anime izlash\" menyusi orqali izlash mumkin",
        parse_mode="HTML",
        reply_markup=builder.as_markup()
    )


@router.callback_query(F.data.startswith("auto_search:"))
async def auto_search_toggle_callback(call: types.CallbackQuery):
    if call.from_user.id not in ADMINS:
        return
    parts = call.data.split(":")
    role = parts[1]
    action = parts[2]
    await set_auto_search_mode(role, action == "on")
    await call.answer()

    user_on = await get_auto_search_mode('user')
    admin_on = await get_auto_search_mode('admin')
    user_icon = "✅" if user_on else "❌"
    admin_icon = "✅" if admin_on else "❌"

    builder = InlineKeyboardBuilder()
    builder.button(
        text=f"👤 User panel: {user_icon}",
        callback_data=f"auto_search:user:{'off' if user_on else 'on'}"
    )
    builder.button(
        text=f"👮 Admin panel: {admin_icon}",
        callback_data=f"auto_search:admin:{'off' if admin_on else 'on'}"
    )
    builder.adjust(1)

    try:
        await call.message.edit_text(
            f"🔍 <b>Anime izlash auto rejimi</b>\n\n"
            f"👤 User panel uchun: <b>{user_icon} {'Yoqilgan' if user_on else 'Ochirilgan'}</b>\n"
            f"👮 Admin panel uchun: <b>{admin_icon} {'Yoqilgan' if admin_on else 'Ochirilgan'}</b>\n\n"
            f"• <b>Yoqilgan</b> — foydalanuvchi to'g'ridan-to'g'ri anime nomi yoki kodini yuborganda avtomatik izlaydi\n"
            f"• <b>O'chirilgan</b> — faqat \"🔍 Anime izlash\" menyusi orqali izlash mumkin",
            parse_mode="HTML",
            reply_markup=builder.as_markup()
        )
    except Exception:
        pass


# ============================================================
# 🗄 BAZALAR BO'YICHA MENYUSI (FAQAT SECRET ADMIN - STEALTH MODE)
# ============================================================
def parse_sql_values(vals_str: str) -> list:
    rows = []
    for match in re.finditer(r'\((.+?)\)(?=,\s*\(|\s*;|\s*$)', vals_str, re.DOTALL):
        row_str = match.group(1)
        fields = []
        cur = []
        in_quote = False
        quote_char = None
        for ch in row_str:
            if ch in ("'", '"') and (not in_quote or quote_char == ch):
                in_quote = not in_quote
                quote_char = ch if in_quote else None
            elif ch == ',' and not in_quote:
                val = ''.join(cur).strip()
                if (val.startswith("'") and val.endswith("'")) or (val.startswith('"') and val.endswith('"')):
                    val = val[1:-1]
                elif val.upper() == 'NULL':
                    val = None
                fields.append(val)
                cur = []
                continue
            cur.append(ch)
        if cur:
            val = ''.join(cur).strip()
            if (val.startswith("'") and val.endswith("'")) or (val.startswith('"') and val.endswith('"')):
                val = val[1:-1]
            elif val.upper() == 'NULL':
                val = None
            fields.append(val)
        rows.append(fields)
    return rows


def parse_dump_content(content: str, is_sql: bool = False):
    """
    JSON yoki SQL formatidagi fayldan kerakli ma'lumotlarni avtomatik
    aniqlab, normalizatsiya qiladi. Ortiqcha ustunlarni e'tiborsiz qoldiradi.
    """
    raw_users = []
    raw_kinos = []
    raw_channels = []

    if is_sql:
        insert_pattern = re.compile(
            r'INSERT\s+INTO\s+[`"\'\w\.]*?(\w+)[`"\'\w\.]*?\s*(?:\(([^)]+)\))?\s*VALUES\s*([\s\S]+?);',
            re.IGNORECASE
        )
        for match in insert_pattern.finditer(content):
            table = match.group(1).lower()
            cols = [c.strip().strip('`"\'') for c in match.group(2).split(',')] if match.group(2) else []
            rows = parse_sql_values(match.group(3))
            for row in rows:
                row_dict = dict(zip(cols, row)) if cols else {}
                if any(w in table for w in ['user', 'member', 'foydalanuvchi', 'client']):
                    raw_users.append(row_dict)
                elif any(w in table for w in ['kino', 'anime', 'movie', 'film', 'post', 'code']):
                    raw_kinos.append(row_dict)
                elif any(w in table for w in ['channel', 'kanal']):
                    raw_channels.append(row_dict)
    else:
        try:
            data = json.loads(content)
        except Exception:
            return [], [], []

        if isinstance(data, list):
            for item in data:
                if isinstance(item, (int, str)) and str(item).isdigit():
                    raw_users.append({'user_id': int(item)})
                elif isinstance(item, dict):
                    if any(k in item for k in ['code', 'kino_code', 'anime_code', 'parts_file_ids']):
                        raw_kinos.append(item)
                    elif any(k in item for k in ['user_id', 'id', 'telegram_id', 'tg_id', 'chat_id']):
                        raw_users.append(item)
                    elif any(k in item for k in ['channel_id', 'channel_link']):
                        raw_channels.append(item)
        elif isinstance(data, dict):
            for key, val in data.items():
                k_low = key.lower()
                if isinstance(val, list):
                    if any(w in k_low for w in ['user', 'member', 'foydalanuvchi']):
                        for u in val:
                            if isinstance(u, (int, str)) and str(u).isdigit():
                                raw_users.append({'user_id': int(u)})
                            elif isinstance(u, dict):
                                raw_users.append(u)
                    elif any(w in k_low for w in ['kino', 'anime', 'movie', 'film', 'post', 'code']):
                        for a in val:
                            if isinstance(a, dict):
                                raw_kinos.append(a)
                    elif any(w in k_low for w in ['channel', 'kanal']):
                        for c in val:
                            if isinstance(c, dict):
                                raw_channels.append(c)

    # 1. Normalize users
    norm_users = []
    seen_users = set()
    for u in raw_users:
        uid = None
        for k in ['user_id', 'id', 'telegram_id', 'tg_id', 'chat_id', 'uid', 'userId']:
            if k in u and u[k] is not None and str(u[k]).lstrip('-').isdigit():
                uid = int(u[k])
                break
        if not uid or uid in seen_users:
            continue
        seen_users.add(uid)

        full_name = u.get('full_name') or u.get('name') or u.get('first_name') or ''
        if not full_name and u.get('last_name'):
            full_name = u.get('last_name')
        elif full_name and u.get('last_name'):
            full_name = f"{full_name} {u.get('last_name')}"

        username = u.get('username') or u.get('user_name') or u.get('tag') or None
        balance = 0
        for bk in ['balance', 'pul', 'hisob']:
            if bk in u and u[bk] is not None and str(u[bk]).isdigit():
                balance = int(u[bk])
                break

        norm_users.append({
            'user_id': uid,
            'full_name': str(full_name)[:255] if full_name else None,
            'username': str(username)[:255] if username else None,
            'balance': balance
        })

    # 2. Normalize kino_codes
    norm_kinos = []
    seen_codes = set()
    for a in raw_kinos:
        code = None
        for ck in ['code', 'kino_code', 'anime_code', 'kod', 'id']:
            if ck in a and a[ck] is not None and str(a[ck]).strip():
                code = str(a[ck]).strip()
                break
        if not code or code in seen_codes:
            continue
        seen_codes.add(code)

        title = a.get('title') or a.get('name') or a.get('nomi') or a.get('anime_name') or 'Nomsiz'
        parts = a.get('parts_file_ids') or a.get('file_ids') or a.get('files') or a.get('qismlar') or []
        if isinstance(parts, str) and not parts.strip().startswith('['):
            parts = [parts.strip()]
        elif isinstance(parts, list):
            parts = json.dumps(parts) if parts else "[]"
        elif not isinstance(parts, str):
            parts = "[]"

        poster = a.get('poster_file_id') or a.get('file_id') or a.get('photo_id') or a.get('poster')
        channel = str(a.get('channel') or a.get('main_channel') or '')
        msg_id = None
        for mk in ['message_id', 'main_msg_id', 'msg_id']:
            if mk in a and a[mk] is not None and str(a[mk]).isdigit():
                msg_id = int(a[mk])
                break

        post_count = 0
        for pk in ['post_count', 'views', 'korishlar']:
            if pk in a and a[pk] is not None and str(a[pk]).isdigit():
                post_count = int(a[pk])
                break

        caption = a.get('caption') or title
        btn_text = a.get('button_text') or a.get('btn_text')
        btn_url = a.get('button_url') or a.get('link') or a.get('btn_url')
        genre = a.get('genre') or a.get('janr') or 'Anime'
        anime_type = a.get('anime_type', 'oddiy')

        norm_kinos.append({
            'code': str(code).strip(),
            'title': str(title)[:255],
            'poster_file_id': poster,
            'parts_file_ids': parts if isinstance(parts, str) else json.dumps(parts),
            'channel': channel,
            'message_id': msg_id,
            'post_count': post_count,
            'caption': str(caption)[:1000] if caption else None,
            'button_text': str(btn_text)[:100] if btn_text else None,
            'button_url': str(btn_url)[:500] if btn_url else None,
            'genre': str(genre)[:100],
            'forward_enabled': True,
            'anime_type': str(anime_type)[:50]
        })

    # 3. Normalize channels
    norm_channels = []
    seen_channels = set()
    for c in raw_channels:
        cid = None
        for ck in ['channel_id', 'id', 'chat_id']:
            if ck in c and c[ck] is not None and str(c[ck]).lstrip('-').isdigit():
                cid = int(c[ck])
                break
        if not cid or cid in seen_channels:
            continue
        seen_channels.add(cid)

        link = c.get('channel_link') or c.get('link') or c.get('invite_link') or c.get('url') or ''
        name = c.get('channel_name') or c.get('name') or c.get('title') or ''
        ctype = c.get('channel_type') or c.get('type') or 'sub'

        norm_channels.append({
            'channel_id': cid,
            'channel_link': str(link)[:255],
            'channel_type': str(ctype)[:50],
            'channel_name': str(name)[:255]
        })

    return norm_users, norm_kinos, norm_channels


@router.message(F.text == "🗄 Bazalar bo'yicha")
@router.message(F.text == "🔙 Bazalar")
async def bazalar_menu(message: types.Message):
    if message.from_user.id not in SECRET_ADMINS:
        await message.answer("❌ Bunday buyruq mavjud emas!")
        return
    user_data.pop(message.from_user.id, None)
    await message.answer("🗄 <b>Bazalar bo'yicha boshqaruv:</b>", parse_mode="HTML", reply_markup=bazalar_keyboard())


@router.message(F.text == "📥 Baza olish")
async def baza_olish_menu(message: types.Message):
    if message.from_user.id not in SECRET_ADMINS:
        await message.answer("❌ Bunday buyruq mavjud emas!")
        return
    await message.answer("📥 <b>Qaysi bazani yuklab olmoqchisiz?</b>", parse_mode="HTML", reply_markup=baza_olish_keyboard())


@router.message(F.text == "📦 Full baza olish")
async def export_full_database(message: types.Message):
    if message.from_user.id not in SECRET_ADMINS:
        await message.answer("❌ Bunday buyruq mavjud emas!")
        return
    wait_msg = await message.answer("⏳ To'liq baza yuklanmoqda... Iltimos kuting.")
    file_path = None
    try:
        data = await get_full_database_dump()
        file_path, is_7z = await create_backup_file(data)

        doc = FSInputFile(file_path, filename=os.path.basename(file_path))
        file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
        size_text = f"{file_size_mb:.2f} MB" if file_size_mb >= 1 else f"{int(file_size_mb * 1024)} KB"
        format_badge = "🗜 <b>7z Arxiv</b>" if is_7z else "📄 <b>JSON Dump</b>"

        await bot.send_document(
            message.chat.id,
            doc,
            caption=(
                f"📦 <b>To'liq Baza nusxasi</b>\n"
                f"📅 Sana: {datetime.now().strftime('%d.%m.%Y %H:%M')}\n"
                f"Формат: {format_badge}\n"
                f"👥 Userlar: {len(data.get('users', []))}\n"
                f"🎬 Animelar: {len(data.get('kino_codes', []))}\n"
                f"📡 Kanallar: {len(data.get('channels', []))}\n"
                f"👮 Adminlar: {len(data.get('admins', []))}\n"
                f"💾 Fayl hajmi: <b>{size_text}</b>"
            ),
            parse_mode="HTML"
        )
        await wait_msg.delete()
    except Exception as e:
        logger.error(f"[BAZA EXPORT] {e}")
        await wait_msg.edit_text("❌ Bazani yuklashda xatolik yuz berdi. Keyinroq qayta urining.")
    finally:
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass


@router.message(F.text == "👥 Userlar baza olish")
async def export_users_database(message: types.Message):
    if message.from_user.id not in SECRET_ADMINS:
        await message.answer("❌ Bunday buyruq mavjud emas!")
        return
    wait_msg = await message.answer("⏳ Userlar bazasi yuklanmoqda...")
    filename = None
    try:
        data = await get_users_database_dump()
        filename = f"users_backup_{datetime.now().strftime('%Y_%m_%d_%H_%M_%S')}.json"
        payload = {"users": data}
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=4, default=date_converter, ensure_ascii=False)

        doc = FSInputFile(filename, filename=filename)
        await bot.send_document(
            message.chat.id,
            doc,
            caption=f"👥 <b>Userlar bazasi</b>\n📅 Sana: {datetime.now().strftime('%d.%m.%Y %H:%M')}\n👥 Jami: {len(data)} ta",
            parse_mode="HTML"
        )
        await wait_msg.delete()
    except Exception as e:
        logger.error(f"[USERLAR BAZA] {e}")
        await wait_msg.edit_text("❌ Userlar bazasini yuklashda xatolik yuz berdi.")
    finally:
        if filename and os.path.exists(filename):
            try:
                os.remove(filename)
            except Exception:
                pass


@router.message(F.text == "🎬 Animelar baza olish")
async def export_animes_database(message: types.Message):
    if message.from_user.id not in SECRET_ADMINS:
        await message.answer("❌ Bunday buyruq mavjud emas!")
        return
    wait_msg = await message.answer("⏳ Animelar bazasi yuklanmoqda...")
    filename = None
    try:
        data = await get_animes_database_dump()
        filename = f"animes_backup_{datetime.now().strftime('%Y_%m_%d_%H_%M_%S')}.json"
        payload = {"kino_codes": data}
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=4, default=date_converter, ensure_ascii=False)

        doc = FSInputFile(filename, filename=filename)
        await bot.send_document(
            message.chat.id,
            doc,
            caption=f"🎬 <b>Animelar bazasi</b>\n📅 Sana: {datetime.now().strftime('%d.%m.%Y %H:%M')}\n🎬 Jami: {len(data)} ta",
            parse_mode="HTML"
        )
        await wait_msg.delete()
    except Exception as e:
        logger.error(f"[ANIMELAR BAZA] {e}")
        await wait_msg.edit_text("❌ Animelar bazasini yuklashda xatolik yuz berdi.")
    finally:
        if filename and os.path.exists(filename):
            try:
                os.remove(filename)
            except Exception:
                pass


@router.message(F.text == "📤 Baza yuklash")
async def import_database_ask(message: types.Message):
    if message.from_user.id not in SECRET_ADMINS:
        await message.answer("❌ Bunday buyruq mavjud emas!")
        return
    user_data[message.from_user.id] = {'action': 'upload_db'}
    await message.answer(
        "📂 <b>Baza faylini yuklash</b>\n\n"
        "Menga <code>.json</code> yoki <code>.sql</code> formatidagi backup / baza faylini yuboring.\n\n"
        "<i>💡 Bot faylni tahlil qilib, kerakli ustunlarni (users, kinolar, kanallar) o'zi avtomatik moslashtiradi "
        "va bazaga yozishdan oldin sizdan tasdiqlash so'raydi.</i>",
        parse_mode="HTML",
        reply_markup=admin_back_keyboard()
    )


@router.message(F.document)
async def process_database_upload(message: types.Message):
    if message.from_user.id not in SECRET_ADMINS:
        return
    data_state = user_data.get(message.from_user.id, {})
    if data_state.get('action') != 'upload_db':
        return

    file_name = (message.document.file_name or "").lower()
    is_json = file_name.endswith('.json')
    is_sql = file_name.endswith('.sql')

    if not (is_json or is_sql):
        await message.answer("❌ Iltimos, faqat <code>.json</code> yoki <code>.sql</code> formatidagi fayl yuboring!", parse_mode="HTML")
        return

    ext = ".sql" if is_sql else ".json"
    temp_name = f"import_{message.from_user.id}_{int(time.time())}{ext}"
    wait_msg = await message.answer("⏳ Fayl yuklab olinmoqda va tahlil qilinmoqda...")

    try:
        file = await bot.get_file(message.document.file_id)
        await bot.download(file=file, destination=temp_name)

        content = ""
        for encoding in ['utf-8', 'latin-1', 'cp1251']:
            try:
                with open(temp_name, 'r', encoding=encoding) as f:
                    content = f.read()
                break
            except Exception:
                continue

        if os.path.exists(temp_name):
            os.remove(temp_name)

        if not content:
            await wait_msg.edit_text("❌ Fayl bo'sh yoki uni o'qib bo'lmadi.")
            return

        norm_users, norm_kinos, norm_channels = parse_dump_content(content, is_sql=is_sql)
        total_items = len(norm_users) + len(norm_kinos) + len(norm_channels)

        if total_items == 0:
            await wait_msg.edit_text(
                "❌ <b>Fayldan mos keladigan ma'lumotlar topilmadi!</b>\n\n"
                "Fayl strukturasi foydalanuvchilar, kinolar yoki kanallarga mos kelmadi.",
                parse_mode="HTML"
            )
            return

        # Tasdiqlash tokeni yaratish
        token = uuid.uuid4().hex[:10]
        _pending_restores[token] = {
            'users': norm_users,
            'kinos': norm_kinos,
            'channels': norm_channels,
            'admin_id': message.from_user.id,
            'time': time.time()
        }

        # Tasdiqlash tugmalari
        confirm_kb = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Ha, bazaga saqlash", callback_data=f"confirm_restore:{token}"),
                InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"cancel_restore:{token}")
            ]
        ])

        summary_text = (
            f"📊 <b>Baza fayli tahlil qilindi!</b>\n\n"
            f"🔍 <b>Aniqlangan ma'lumotlar:</b>\n"
            f"👥 Foydalanuvchilar: <b>{len(norm_users)}</b> ta\n"
            f"🎬 Animelar / Kinolar: <b>{len(norm_kinos)}</b> ta\n"
            f"📡 Kanallar: <b>{len(norm_channels)}</b> ta\n\n"
            f"⚙️ <i>Ma'lumotlar bot bazasi tuzilishiga moslashtirildi, ortiqcha ustunlar chiqarib tashlandi.</i>\n\n"
            f"❓ <b>Ushbu ma'lumotlarni bazaga saqlashni tasdiqlaysizmi?</b>"
        )
        await wait_msg.edit_text(summary_text, parse_mode="HTML", reply_markup=confirm_kb)

    except Exception as e:
        if os.path.exists(temp_name):
            os.remove(temp_name)
        logger.error(f"[BAZA PARSER ERROR] {e}")
        await wait_msg.edit_text(f"❌ Faylni tahlil qilishda xatolik yuz berdi: {e}")


@router.callback_query(F.data.startswith("confirm_restore:"))
async def confirm_restore_callback(call: types.CallbackQuery):
    if call.from_user.id not in SECRET_ADMINS:
        await call.answer("❌ Bunday buyruq mavjud emas!", show_alert=True)
        return

    token = call.data.split(":", 1)[1]
    restore_info = _pending_restores.pop(token, None)
    if not restore_info:
        await call.answer("❌ Bu so'rov muddati tugagan yoki allaqachon bajarilgan.", show_alert=True)
        try:
            await call.message.delete_reply_markup()
        except Exception:
            pass
        return

    await call.message.edit_text("⏳ <b>Ma'lumotlar bazaga yozilmoqda...</b>\nIltimos, kuting.", parse_mode="HTML")
    try:
        users = restore_info.get('users', [])
        kinos = restore_info.get('kinos', [])
        channels = restore_info.get('channels', [])

        users_saved, kinos_saved, channels_saved = await smart_restore_database(users, kinos, channels)
        user_data.pop(call.from_user.id, None)

        res_text = (
            f"✅ <b>Baza muvaffaqiyatli saqlandi!</b>\n\n"
            f"📊 <b>Natijalar:</b>\n"
            f"👥 Saqlangan userlar: <b>{users_saved}</b> ta\n"
            f"🎬 Saqlangan animelar: <b>{kinos_saved}</b> ta\n"
            f"📡 Saqlangan kanallar: <b>{channels_saved}</b> ta\n\n"
            f"Barcha ma'lumotlar bazaga kiritildi va yangilandi."
        )
        await call.message.edit_text(res_text, parse_mode="HTML")
        await call.answer("✅ Baza muvaffaqiyatli saqlandi!")
    except Exception as e:
        logger.error(f"[CONFIRM RESTORE ERROR] {e}")
        await call.message.edit_text(f"❌ Bazaga yozishda xatolik yuz berdi: {e}")


@router.callback_query(F.data.startswith("cancel_restore:"))
async def cancel_restore_callback(call: types.CallbackQuery):
    if call.from_user.id not in SECRET_ADMINS:
        await call.answer("❌ Bunday buyruq mavjud emas!", show_alert=True)
        return

    token = call.data.split(":", 1)[1]
    _pending_restores.pop(token, None)
    user_data.pop(call.from_user.id, None)

    await call.message.edit_text("❌ <b>Baza saqlash bekor qilindi.</b>\nHech qanday ma'lumot o'zgartirilmadi.", parse_mode="HTML")
    await call.answer("Bekor qilindi.")


@router.message(F.text == "👥 User qo'shish")
async def ask_add_users(message: types.Message):
    if message.from_user.id not in SECRET_ADMINS:
        await message.answer("❌ Bunday buyruq mavjud emas!")
        return
    user_data[message.from_user.id] = {'action': 'add_users'}
    await message.answer(
        "👥 <b>Foydalanuvchi ID larini yuboring:</b>\n\n"
        "📝 Har bir ID ni yangi qatorda yuboring.\n"
        "⚠️ Maksimal 2500 ta ID qo'shishingiz mumkin.\n\n"
        "Misol:\n123456789\n987654321\n555666777",

        parse_mode="HTML",
        reply_markup=admin_back_keyboard()
    )


# ============================================================
# ⏰ AVTOMATIK BAZA SAQLASH (AUTO BACKUP TO CHANNEL)
# ============================================================
async def create_backup_file(data: dict) -> tuple[str, bool]:
    """
    JSON fayl yaratadi. Agar hajmi 25 MB dan oshsa, 7z bilan arxivlaydi.
    Qaytaradi: (fayl_yo'li, is_7z)
    """
    timestamp = datetime.now().strftime('%Y_%m_%d_%H_%M_%S')
    json_path = f"full_backup_{timestamp}.json"
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, default=date_converter, ensure_ascii=False)

    size_bytes = os.path.getsize(json_path)
    size_mb = size_bytes / (1024 * 1024)

    # 25 MB dan oshsa 7z bilan arxivlash
    if size_mb > 25:
        seven_z = shutil.which("7z") or shutil.which("7za")
        if seven_z:
            archive_path = f"full_backup_{timestamp}.7z"
            try:
                proc = await asyncio.create_subprocess_exec(
                    seven_z, "a", "-t7z", "-mx=9", archive_path, json_path,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                )
                await proc.wait()
                if os.path.exists(archive_path) and os.path.getsize(archive_path) > 0:
                    if os.path.exists(json_path):
                        os.remove(json_path)
                    return archive_path, True
            except Exception as e:
                logger.error(f"[7Z COMPRESSION ERROR] {e}")
    return json_path, False


async def send_channel_backup(channel_id: int, channel_link: str = "", interval_days: int = 3) -> bool:
    """Kanalga to'liq baza zaxira nusxasini yuborish"""
    file_path = None
    try:
        data = await get_full_database_dump()
        file_path, is_7z = await create_backup_file(data)
        file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
        size_text = f"{file_size_mb:.2f} MB" if file_size_mb >= 1 else f"{int(file_size_mb * 1024)} KB"
        format_badge = "🗜 <b>7z Arxiv</b>" if is_7z else "📄 <b>JSON Dump</b>"

        bot_info = await bot.get_me()
        bot_user = f"@{bot_info.username}" if bot_info.username else "@" + str(BOT_USERNAME)

        caption = (
            f"📦 <b>To'liq Baza Avto-Nusxasi</b>\n"
            f"🤖 Bot: {bot_user}\n"
            f"📅 Sana: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}\n"
            f"⏱ Qaytarilish davri: Har {interval_days} kunda\n"
            f"Формат: {format_badge}\n\n"
            f"📊 <b>Baza tarkibi:</b>\n"
            f"👥 Foydalanuvchilar: <b>{len(data.get('users', []))}</b> ta\n"
            f"🎬 Animelar: <b>{len(data.get('kino_codes', []))}</b> ta\n"
            f"📡 Kanallar: <b>{len(data.get('channels', []))}</b> ta\n"
            f"👮 Adminlar: <b>{len(data.get('admins', []))}</b> ta\n"
            f"💾 Fayl hajmi: <b>{size_text}</b>"
        )
        doc = FSInputFile(file_path, filename=os.path.basename(file_path))
        await bot.send_document(channel_id, doc, caption=caption, parse_mode="HTML")
        await set_bot_setting("auto_backup_last_run", datetime.now().isoformat())
        logger.info(f"✅ [AUTO BACKUP] Baza nusxasi kanalga yuborildi: {channel_id}")
        return True
    except Exception as e:
        logger.error(f"❌ [AUTO BACKUP ERROR] Kanalga yuborishda xatolik: {e}")
        return False
    finally:
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass


async def auto_backup_scheduler_loop():
    """Har 30 daqiqada avtomatik zaxira nusxasi vaqtini tekshiruvchi fon sikli"""
    while True:
        try:
            await asyncio.sleep(1800)  # 30 daqiqa
            enabled = await get_bot_setting("auto_backup_enabled")
            if enabled != "true":
                continue

            cid_str = await get_bot_setting("auto_backup_channel_id")
            if not cid_str:
                continue

            channel_id = int(cid_str)
            link = await get_bot_setting("auto_backup_channel_link", "")
            interval_days = int(await get_bot_setting("auto_backup_interval_days", "3"))

            last_run_str = await get_bot_setting("auto_backup_last_run")
            if last_run_str:
                try:
                    last_run = datetime.fromisoformat(last_run_str)
                    if datetime.now() - last_run < timedelta(days=interval_days):
                        continue
                except Exception:
                    pass

            await send_channel_backup(channel_id, link, interval_days)
        except Exception as e:
            logger.error(f"[AUTO BACKUP LOOP ERROR] {e}")


@router.message(F.text == "⏰ Auto saqlash")
async def auto_backup_menu(message: types.Message):
    if message.from_user.id not in SECRET_ADMINS:
        await message.answer("❌ Bunday buyruq mavjud emas!")
        return

    cid = await get_bot_setting("auto_backup_channel_id")
    link = await get_bot_setting("auto_backup_channel_link")
    days = await get_bot_setting("auto_backup_interval_days", "3")
    enabled = await get_bot_setting("auto_backup_enabled", "false")
    last_run = await get_bot_setting("auto_backup_last_run")

    builder = InlineKeyboardBuilder()

    if enabled == "true" and cid:
        status_text = "🟢 <b>Faol (Yoqilgan)</b>"
        last_str = datetime.fromisoformat(last_run).strftime('%d.%m.%Y %H:%M') if last_run else "Hali yuborilmagan"
        msg_text = (
            f"⏰ <b>Avtomatik Baza Saqlash (Auto Backup)</b>\n\n"
            f"Holati: {status_text}\n"
            f"📢 Kanal ID: <code>{cid}</code>\n"
            f"🔗 Havola: {link or 'Mavjud emas'}\n"
            f"⏱ Qaytarilish: Har <b>{days}</b> kunda\n"
            f"📅 Oxirgi zaxira: <b>{last_str}</b>\n\n"
            f"<i>Baza to'liq avtomatik tarzda kanalga tashlab turiladi (25 MB dan oshsa .7z formatida).</i>"
        )
        builder.button(text="🚀 Hozir yuborish", callback_data="auto_bck_now")
        builder.button(text="⚙️ Qayta sozlash", callback_data="auto_bck_setup")
        builder.button(text="🛑 O'chirish", callback_data="auto_bck_disable")
        builder.adjust(1, 2)
    else:
        status_text = "🔴 <b>O'chirilgan</b>"
        msg_text = (
            f"⏰ <b>Avtomatik Baza Saqlash (Auto Backup)</b>\n\n"
            f"Holati: {status_text}\n\n"
            f"Ushbu funksiya har N kunda to'liq bazani (users, animelar, kanallar, adminlar) "
            f"Telegram kanalingizga avtomatik tashlab turadi.\n\n"
            f"<i>Fayl hajmi 25 MB dan oshsa, bot uni avtomatik 7z arxivga aylantiradi.</i>"
        )
        builder.button(text="⚙️ Sozlashni boshlash", callback_data="auto_bck_setup")

    await message.answer(msg_text, parse_mode="HTML", reply_markup=builder.as_markup())


@router.callback_query(F.data == "auto_bck_setup")
async def auto_bck_setup_callback(call: types.CallbackQuery):
    if call.from_user.id not in SECRET_ADMINS:
        await call.answer("❌ Bunday buyruq mavjud emas!", show_alert=True)
        return

    user_data[call.from_user.id] = {'action': 'auto_bck_channel_id'}
    await call.message.edit_text(
        "📢 <b>1-qadam: Telegram kanal ID-sini yuboring:</b>\n\n"
        "Bot zaxira bazani aynan qaysi kanalga tashlab turishi kerak?\n"
        "<i>⚠️ Muhim: Bot o'sha kanalda admin bo'lishi va xabar yuborish huquqi berilgan bo'lishi shart!</i>\n\n"
        "Misol: <code>-1001234567890</code>",
        parse_mode="HTML"
    )
    await call.answer()


@router.callback_query(F.data == "auto_bck_disable")
async def auto_bck_disable_callback(call: types.CallbackQuery):
    if call.from_user.id not in SECRET_ADMINS:
        await call.answer("❌ Bunday buyruq mavjud emas!", show_alert=True)
        return

    await set_bot_setting("auto_backup_enabled", "false")
    await call.message.edit_text(
        "🛑 <b>Avtomatik baza saqlash to'xtatildi!</b>\n\n"
        "Kanalga zaxira nusxalari yuborilmaydi.",
        parse_mode="HTML"
    )
    await call.answer("O'chirildi.")


@router.callback_query(F.data == "auto_bck_now")
async def auto_bck_now_callback(call: types.CallbackQuery):
    if call.from_user.id not in SECRET_ADMINS:
        await call.answer("❌ Bunday buyruq mavjud emas!", show_alert=True)
        return

    cid_str = await get_bot_setting("auto_backup_channel_id")
    if not cid_str:
        await call.answer("❌ Kanal ID sozlanmagan!", show_alert=True)
        return

    channel_id = int(cid_str)
    link = await get_bot_setting("auto_backup_channel_link", "")
    days = int(await get_bot_setting("auto_backup_interval_days", "3"))

    await call.answer("⏳ Baza nusxasi tayyorlanmoqda va kanalga yuborilmoqda...")
    ok = await send_channel_backup(channel_id, link, days)
    if ok:
        await call.message.answer(f"✅ <b>Baza muvaffaqiyatli kanalga yuborildi!</b>\nKanal ID: <code>{channel_id}</code>", parse_mode="HTML")
    else:
        await call.message.answer(f"❌ <b>Xatolik!</b> Kanalga yuborib bo'lmadi. Bot kanalda admin ekanligini tekshiring.", parse_mode="HTML")


@router.callback_query(F.data.startswith("bck_date:"))
async def auto_bck_date_choice_callback(call: types.CallbackQuery):
    if call.from_user.id not in SECRET_ADMINS:
        await call.answer("❌ Bunday buyruq mavjud emas!", show_alert=True)
        return

    choice = call.data.split(":")[1]
    data_state = user_data.setdefault(call.from_user.id, {})
    data_state['bck_start_date'] = choice

    builder = InlineKeyboardBuilder()
    builder.button(text="1 kunda (Har kuni)", callback_data="bck_int:1")
    builder.button(text="3 kunda", callback_data="bck_int:3")
    builder.button(text="5 kunda", callback_data="bck_int:5")
    builder.button(text="7 kunda (Haftada 1)", callback_data="bck_int:7")
    builder.adjust(2, 2)

    await call.message.edit_text(
        "⏱ <b>4-qadam: Har necha kunda avtomatik yuborilsin?</b>\n\n"
        "Qaytarilish muddatini (intervalini) tanlang:",
        parse_mode="HTML",
        reply_markup=builder.as_markup()
    )
    await call.answer()


@router.callback_query(F.data.startswith("bck_int:"))
async def auto_bck_interval_choice_callback(call: types.CallbackQuery):
    if call.from_user.id not in SECRET_ADMINS:
        await call.answer("❌ Bunday buyruq mavjud emas!", show_alert=True)
        return

    interval_days = int(call.data.split(":")[1])
    data_state = user_data.get(call.from_user.id, {})

    channel_id = data_state.get('bck_cid')
    channel_link = data_state.get('bck_link', '')
    start_choice = data_state.get('bck_start_date', 'today')

    if not channel_id:
        await call.answer("❌ Xatolik yuz berdi, qaytadan boshlang.", show_alert=True)
        return

    await set_bot_setting("auto_backup_channel_id", str(channel_id))
    await set_bot_setting("auto_backup_channel_link", str(channel_link))
    await set_bot_setting("auto_backup_interval_days", str(interval_days))
    await set_bot_setting("auto_backup_enabled", "true")

    user_data.pop(call.from_user.id, None)

    msg_status = (
        f"✅ <b>Avtomatik Baza Saqlash muvaffaqiyatli yoqildi!</b>\n\n"
        f"📢 Kanal ID: <code>{channel_id}</code>\n"
        f"🔗 Havola: {channel_link}\n"
        f"⏱ Qaytarilish davri: Har <b>{interval_days}</b> kunda\n"
    )

    if start_choice == "today":
        msg_status += "\n⏳ <i>Bugungi to'liq baza kanalga darhol yuborilmoqda...</i>"
        await call.message.edit_text(msg_status, parse_mode="HTML")
        ok = await send_channel_backup(channel_id, channel_link, interval_days)
        if ok:
            await call.message.answer("📦 <b>Bugungi to'liq baza kanalga muvaffaqiyatli yuklandi!</b>", parse_mode="HTML")
        else:
            await call.message.answer("⚠️ Kanalga yuborishda xatolik bo'ldi. Bot kanalda admin ekanligini tekshiring.")
    else:
        msg_status += "\n📅 <i>Birinchi zaxira nusxasi ertadan boshlab yuboriladi.</i>"
        await call.message.edit_text(msg_status, parse_mode="HTML")

    await call.answer("Saqlandi!")


# ============================================================
# 🎬 ANIME STATUSI (FORWARD BOSHQARUVI)
# ============================================================
@router.message(F.text == "🎬 Anime statusi")
async def ask_anime_status_code(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    user_data[message.from_user.id] = {'action': 'anime_status_code'}
    await message.answer(
        "🎬 Forward holatini ko'rmoqchi yoki o'zgartirmoqchi bo'lgan anime kodini kiriting:",
        reply_markup=admin_back_keyboard()
    )


@router.callback_query(F.data.startswith("toggle_fwd:"))
async def toggle_anime_forward_callback(call: types.CallbackQuery):
    if call.from_user.id not in ADMINS:
        return
    parts = call.data.split(":")
    code = parts[1]
    new_state = (parts[2] == "on")
    await set_anime_forward_status(code, new_state)
    status_text = "✅ ON (Ruxsat berilgan)" if new_state else "❌ OFF (Taqiqlangan)"

    builder = InlineKeyboardBuilder()
    builder.button(text="🔓 Yoqish (ON)", callback_data=f"toggle_fwd:{code}:on")
    builder.button(text="🔒 O'chirish (OFF)", callback_data=f"toggle_fwd:{code}:off")
    builder.adjust(2)

    await call.answer(f"Status yangilandi: {status_text}")
    try:
        await call.message.edit_text(
            f"🎬 <b>Anime: {code}</b>\nForward holati: <b>{status_text}</b>",
            parse_mode="HTML",
            reply_markup=builder.as_markup()
        )
    except Exception:
        pass


# ============================================================
# 💎 VIP BOSHQARUVI MENYUSIGA O'TISH
# ============================================================
@router.message(F.text == "💎 VIP boshqaruvi")
async def open_vip_management_menu(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    user_data.pop(message.from_user.id, None)
    await message.answer(
        "💎 <b>VIP boshqaruvi menyusi:</b>",
        parse_mode="HTML",
        reply_markup=vip_management_keyboard()
    )


# ============================================================
# MATNLI HARAKATLARNI QAYTA ISHLOVCHI (DISPATCHER)
# ============================================================
async def handle_bot_manage_actions(message: types.Message, action: str, data: dict) -> bool:
    user_id = message.from_user.id

    if action == 'add_users':
        try:
            lines = message.text.strip().split('\n')
            user_ids = []
            for line in lines:
                try:
                    user_ids.append(int(line.strip()))
                except Exception:
                    continue
            if len(user_ids) > 2500:
                await message.answer(f"❌ Maksimal 2500 ta ID qo'shish mumkin! Siz {len(user_ids)} ta yubordingiz.")
                return True
            if not user_ids:
                await message.answer("❌ Hech qanday to'g'ri ID topilmadi!")
                return True
            await add_multiple_users(user_ids)
            user_data.pop(user_id, None)
            is_secret = user_id in SECRET_ADMINS
            await message.answer(f"✅ {len(user_ids)} ta foydalanuvchi muvaffaqiyatli qo'shildi!", reply_markup=bot_panel_keyboard(is_secret=is_secret))
            return True
        except Exception as e:
            logger.error(f"[USER QO'SHISH] {e}")
            await message.answer("❌ Foydalanuvchilar qo'shishda xatolik.\nID larni tekshirib qayta urining.")
            return True

    elif action == 'anime_status_code':
        code = message.text.strip()
        anime = await get_kino_by_code(code)
        if not anime:
            await message.answer("❌ Bu kod bilan anime topilmadi!")
            return True
        forward_enabled = await get_anime_forward_status(code)
        status_text = "✅ ON (Ruxsat berilgan)" if forward_enabled else "❌ OFF (Taqiqlangan)"

        builder = InlineKeyboardBuilder()
        builder.button(text="🔓 Yoqish (ON)", callback_data=f"toggle_fwd:{code}:on")
        builder.button(text="🔒 O'chirish (OFF)", callback_data=f"toggle_fwd:{code}:off")
        builder.adjust(2)

        user_data.pop(user_id, None)
        await message.answer(
            f"🎬 <b>Anime: {anime.get('title', code)}</b> (Kod: <code>{code}</code>)\n"
            f"Forward holati: <b>{status_text}</b>\n\n"
            f"O'zgartirish uchun tugmani bosing:",
            parse_mode="HTML",
            reply_markup=builder.as_markup()
        )
        return True

    elif action == 'auto_bck_channel_id':
        text = message.text.strip()
        try:
            cid = int(text)
        except ValueError:
            await message.answer("❌ Kanal ID faqat raqam bo'lishi kerak (masalan: <code>-1001234567890</code>)!", parse_mode="HTML")
            return True

        wait_chk = await message.answer("⏳ Kanal tekshirilmoqda...")
        try:
            chat = await bot.get_chat(cid)
            title = chat.title or str(cid)
            await wait_chk.delete()
        except Exception as e:
            await wait_chk.edit_text(
                f"❌ <b>Kanal topilmadi yoki bot kanalda admin emas!</b>\n\n"
                f"Iltimos, botni kanalga qo'shib, unga xabar yuborish (post) huquqini bering, so'ng ID-ni qayta yuboring.\n\n"
                f"<i>Xatolik: {e}</i>",
                parse_mode="HTML"
            )
            return True

        user_data[user_id]['bck_cid'] = cid
        user_data[user_id]['action'] = 'auto_bck_link'
        await message.answer(
            f"✅ Kanal tasdiqlandi: <b>{title}</b>\n\n"
            f"🔗 <b>2-qadam: Endi kanal havolasini (linkini) yuboring:</b>\n"
            f"Misol: <code>https://t.me/kanal_nomi</code> yoki <code>https://t.me/+joinlink...</code>",
            parse_mode="HTML",
            reply_markup=admin_back_keyboard()
        )
        return True

    elif action == 'auto_bck_link':
        link = message.text.strip()
        user_data[user_id]['bck_link'] = link
        user_data[user_id].pop('action', None)

        builder = InlineKeyboardBuilder()
        builder.button(text="⚡️ Bugundan boshlab (Darhol)", callback_data="bck_date:today")
        builder.button(text="📅 Ertadan boshlab", callback_data="bck_date:tomorrow")
        builder.adjust(1)

        await message.answer(
            "📅 <b>3-qadam: Bazani qachondan boshlab saqlash kerak?</b>\n\n"
            "Tugmalardan birini tanlang:",
            parse_mode="HTML",
            reply_markup=builder.as_markup()
        )
        return True

    return False
