# -*- coding: utf-8 -*-
"""
keyboards/admin_kb.py
Administrator (Admin) interfeysi uchun tugmalar
Talab bo'yicha: 'Bot paneli' o'rniga '💎 VIP boshqaruvi' to'g'ridan-to'g'ri qo'yildi,
va '👤 Foydalanuvchi paneli' to'liq qamrab olindi.
"""

from aiogram.types import ReplyKeyboardMarkup, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder


def admin_panel_keyboard() -> ReplyKeyboardMarkup:
    """
    Asosiy ma'muriy panel
    """
    builder = ReplyKeyboardBuilder()
    builder.button(text="📡 Kanal boshqaruvi")
    builder.button(text="📄 Kodlar ro'yxati")
    builder.button(text="🎬 Anime yuklash")
    builder.button(text="📊 Statistika")
    builder.button(text="👥 Adminlar")
    builder.button(text="✉️ Xabar yuborish")
    builder.button(text="📤 Post qilish")
    builder.button(text="📋 Kodlar paneli")
    builder.button(text="🤖 Bot paneli")
    builder.button(text="🏓 Ping")
    builder.button(text="📖 Qo'llanma")
    builder.button(text="👤 Foydalanuvchi paneli")  # Foydalanuvchi menyusiga o'tish
    builder.adjust(1, 2, 2, 2, 2, 2, 1)
    return builder.as_markup(resize_keyboard=True)


def admin_back_keyboard() -> ReplyKeyboardMarkup:
    """
    Ma'muriy amallarni to'xtatish uchun universal tugma
    """
    builder = ReplyKeyboardBuilder()
    builder.button(text="⬅️ Bekor qilish")
    return builder.as_markup(resize_keyboard=True)


def kodlar_panel_keyboard() -> ReplyKeyboardMarkup:
    """
    '📋 Kodlar paneli' menyusi
    """
    builder = ReplyKeyboardBuilder()
    builder.button(text="❌ Kodni o'chirish")
    builder.button(text="➖ Qism o'chirish")
    builder.button(text="📈 Kod statistikasi")
    builder.button(text="✏️ Postni tahrirlash")
    builder.button(text="➕ Qism qo'shish")
    builder.button(text="🔗 Link o'zgartirish")
    builder.button(text="🔙 Admin paneli")
    builder.adjust(2, 2, 2, 1)
    return builder.as_markup(resize_keyboard=True)


def bot_panel_keyboard(is_secret: bool = False) -> ReplyKeyboardMarkup:
    """
    '🤖 Bot paneli' menyusi
    """
    builder = ReplyKeyboardBuilder()
    builder.button(text="🤖 Bot holati")
    if is_secret:
        builder.button(text="🗄 Bazalar bo'yicha")
    builder.button(text="💎 VIP boshqaruvi")
    builder.button(text="🎬 Anime statusi")
    builder.button(text="⚙️ Sozlamalar")
    builder.button(text="🔙 Admin paneli")
    if is_secret:
        builder.adjust(2, 2, 2)
    else:
        builder.adjust(2, 2, 1)
    return builder.as_markup(resize_keyboard=True)


def bot_status_keyboard() -> ReplyKeyboardMarkup:
    """
    '🤖 Bot holati' menyusi
    """
    builder = ReplyKeyboardBuilder()
    builder.button(text="✅ Botni yoqish")
    builder.button(text="⛔️ Botni o'chirish")
    builder.button(text="📜 Loglar boshqaruvi")
    builder.button(text="🔙 Bot paneli")
    builder.adjust(2, 1, 1)
    return builder.as_markup(resize_keyboard=True)


def logs_keyboard() -> ReplyKeyboardMarkup:
    """
    '📜 Loglar boshqaruvi' menyusi
    """
    builder = ReplyKeyboardBuilder()
    builder.button(text="📜 So'nggi 50 qator")
    builder.button(text="📜 So'nggi 100 qator")
    builder.button(text="⚠️ Faqat xatolar")
    builder.button(text="📂 To'liq log fayl")
    builder.button(text="🗑 Logni tozalash")
    builder.button(text="🔙 Bot holati")
    builder.adjust(2, 2, 1, 1)
    return builder.as_markup(resize_keyboard=True)


def sozlamalar_keyboard() -> ReplyKeyboardMarkup:
    """
    '⚙️ Sozlamalar' menyusi
    """
    builder = ReplyKeyboardBuilder()
    builder.button(text="📋 Kodlar bo'yicha")
    builder.button(text="🔢 Auto kod")
    builder.button(text="🔒 Global Forward")
    builder.button(text="📢 Auto Post")
    builder.button(text="🔍 Anime izlash auto")
    builder.button(text="🔙 Bot paneli")
    builder.adjust(2, 2, 1, 1)
    return builder.as_markup(resize_keyboard=True)


def kodlar_boyicha_keyboard() -> ReplyKeyboardMarkup:
    """
    '📋 Kodlar bo'yicha' menyusi
    """
    builder = ReplyKeyboardBuilder()
    builder.button(text="📄 Kodlar rejimi")
    builder.button(text="📋 Animeler rejimi")
    builder.button(text="🔙 Sozlamalar")
    builder.adjust(2, 1)
    return builder.as_markup(resize_keyboard=True)


def bazalar_keyboard() -> ReplyKeyboardMarkup:
    """
    '🗄 Bazalar bo'yicha' menyusi
    """
    builder = ReplyKeyboardBuilder()
    builder.button(text="📥 Baza olish")
    builder.button(text="📤 Baza yuklash")
    builder.button(text="👥 User qo'shish")
    builder.button(text="⏰ Auto saqlash")
    builder.button(text="🔙 Bot paneli")
    builder.adjust(2, 2, 1)
    return builder.as_markup(resize_keyboard=True)


def baza_olish_keyboard() -> ReplyKeyboardMarkup:
    """
    '📥 Baza olish' menyusi
    """
    builder = ReplyKeyboardBuilder()
    builder.button(text="📦 Full baza olish")
    builder.button(text="👥 Userlar baza olish")
    builder.button(text="🎬 Animelar baza olish")
    builder.button(text="🔙 Bazalar")
    builder.adjust(1, 2, 1)
    return builder.as_markup(resize_keyboard=True)


def vip_management_keyboard() -> ReplyKeyboardMarkup:
    """
    '💎 VIP boshqaruvi' menyusi (Foydalanuvchilarning VIP maqomini boshqarish)
    """
    builder = ReplyKeyboardBuilder()
    builder.button(text="➕ VIP berish")
    builder.button(text="❌ VIP olish")
    builder.button(text="💳 Karta boshqaruvi")
    builder.button(text="💵 Pul qo'shish")
    builder.button(text="💸 Pul olish")
    builder.button(text="💰 VIP narxini belgilash")
    builder.button(text="📋 VIP userlar ro'yxati")
    builder.button(text="💳 To'lov so'rovlari")
    builder.button(text="👤 Profillarni ko'rish")
    builder.button(text="🔙 Admin paneli")
    builder.adjust(2, 2, 2, 2, 1, 1)
    return builder.as_markup(resize_keyboard=True)


def admin_menu_keyboard() -> ReplyKeyboardMarkup:
    """
    '👥 Adminlar' menyusi
    """
    builder = ReplyKeyboardBuilder()
    builder.button(text="➕ Admin qo'shish")
    builder.button(text="➖ Admin o'chirish")
    builder.button(text="🔄 Admin turini o'zgartirish")
    builder.button(text="👥 Adminlar ro'yxati")
    builder.button(text="🚪 O'zimni adminlikdan chiqarish")
    builder.button(text="🔙 Admin paneli")
    builder.adjust(2, 2, 1, 1)
    return builder.as_markup(resize_keyboard=True)


def admin_broadcast_menu_keyboard(running: bool = False) -> ReplyKeyboardMarkup:
    """
    '✉️ Xabar yuborish' menyusi
    """
    builder = ReplyKeyboardBuilder()
    builder.button(text="👤 Bitta foydalanuvchiga")
    builder.button(text="👥 Barcha foydalanuvchilarga")
    builder.button(text="💎 VIP foydalanuvchilarga")
    builder.button(text="⭐️ Oddiy foydalanuvchilarga")
    if running:
        builder.button(text="👁 Sessiya ko'rish")
    builder.button(text="🔙 Admin paneli")
    builder.adjust(2, 2, 1, 1)
    return builder.as_markup(resize_keyboard=True)


def edit_code_menu_keyboard() -> ReplyKeyboardMarkup:
    """
    Anime kodini tahrirlash menyusi
    """
    builder = ReplyKeyboardBuilder()
    builder.button(text="🔄 Nomini o'zgartirish")
    builder.button(text="➕ Qism qo'shish")
    builder.button(text="➖ Qisim o'chirish")
    builder.button(text="🔙 Admin paneli")
    builder.adjust(1, 2, 1)
    return builder.as_markup(resize_keyboard=True)


def skip_parts_keyboard() -> ReplyKeyboardMarkup:
    """
    Qismlarni yuklash paytida o'tkazib yuborish tugmasi
    """
    builder = ReplyKeyboardBuilder()
    builder.button(text="⏭ O'tkazib yuborish")
    builder.button(text="⬅️ Bekor qilish")
    builder.adjust(1, 1)
    return builder.as_markup(resize_keyboard=True)
