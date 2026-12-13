# -*- coding: utf-8 -*-
"""
keyboards/user_kb.py
Foydalanuvchi (User) interfeysi uchun barcha Reply va Inline tugmalar
"""

from aiogram.types import ReplyKeyboardMarkup, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder


def user_panel_keyboard(is_admin: bool = False, is_vip: bool = False) -> ReplyKeyboardMarkup:
    """
    Asosiy foydalanuvchi menyusi:
    🔍 Anime izlash | 🎞 Barcha animelar | 👤 Profil | 📖 Qo'llanma | 💵 Reklama va Homiylik | 💎 VIP olish | ✉️ Admin bilan bog'lanish
    Agar admin bo'lsa, qo'shimcha '🔙 Admin paneli' tugmasi chiqadi.
    """
    builder = ReplyKeyboardBuilder()
    builder.button(text="🔍 Anime izlash")
    builder.button(text="🎞 Barcha animelar")
    builder.button(text="👤 Profil")
    builder.button(text="📖 Qo'llanma")
    builder.button(text="💵 Reklama va Homiylik")
    builder.button(text="💎 VIP olish")
    builder.button(text="✉️ Admin bilan bog'lanish")

    if is_admin:
        builder.button(text="🔙 Admin paneli")
        builder.adjust(2, 2, 2, 1, 1)
    else:
        builder.adjust(2, 2, 2, 1)

    return builder.as_markup(resize_keyboard=True)


def anime_search_menu_keyboard() -> ReplyKeyboardMarkup:
    """
    '🔍 Anime izlash' ichki menyusi
    """
    builder = ReplyKeyboardBuilder()
    builder.button(text="📝 Nomi bilan izlash")
    builder.button(text="🔢 Kodi bilan izlash")
    builder.button(text="🎭 Janr orqali izlash")
    builder.button(text="🎲 Tasodifiy animelar")
    builder.button(text="🏆 10 TOP animelar")
    builder.button(text="📚 Anime ma'lumotlar")
    builder.button(text="🔙 Orqaga")
    builder.adjust(2, 2, 2, 1)
    return builder.as_markup(resize_keyboard=True)


def vip_menu_keyboard() -> ReplyKeyboardMarkup:
    """
    '💎 VIP olish' menyusi
    """
    builder = ReplyKeyboardBuilder()
    builder.button(text="💎 VIP ga nima kiradi?")
    builder.button(text="💰 VIP sotib olish")
    builder.button(text="🔙 Orqaga")
    builder.adjust(2, 1)
    return builder.as_markup(resize_keyboard=True)


def back_keyboard() -> ReplyKeyboardMarkup:
    """
    Universal '🔙 Orqaga' tugmasi
    """
    builder = ReplyKeyboardBuilder()
    builder.button(text="🔙 Orqaga")
    return builder.as_markup(resize_keyboard=True)


def anime_parts_selector_keyboard(code: str, total_parts: int, page: int = 1, current_part: int = None) -> InlineKeyboardMarkup:
    """
    Anime qismlarini tanlash uchun sahifalangan Inline tugmalar
    """
    builder = InlineKeyboardBuilder()
    limit = 20
    start = (page - 1) * limit + 1
    end = min(page * limit, total_parts)

    for p in range(start, end + 1):
        text = f"✅ {p}" if p == current_part else str(p)
        builder.button(text=text, callback_data=f"select_part:{code}:{p}")

    builder.adjust(5)

    # Sahifalarni almashtirish tugmalari
    nav_buttons = []
    if page > 1:
        nav_buttons.append(InlineKeyboardButton(text="⬅️ Oldingi", callback_data=f"nav_part:{code}:{page-1}"))
    if end < total_parts:
        nav_buttons.append(InlineKeyboardButton(text="Keyingi ➡️", callback_data=f"nav_part:{code}:{page+1}"))

    if nav_buttons:
        builder.row(*nav_buttons)

    # Tezkor barchasini yuklab olish tugmasi
    builder.row(InlineKeyboardButton(text="📥 Barchasini yuklab olish", callback_data=f"download_all:{code}"))

    return builder.as_markup()
