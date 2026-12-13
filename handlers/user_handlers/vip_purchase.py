# -*- coding: utf-8 -*-
"""
handlers/user_handlers/vip_purchase.py
Foydalanuvchi uchun '💎 VIP olish' va to'lov qilish moduli:
- 💎 VIP olish / 💰 VIP sotib olish menyusi
- VIP tariflar ro'yxati va xarid qilish mantig'i (buy_vip:)
- VIP ma'lumotlari (💎 VIP ga nima kiradi?)
- 💳 Pul kiritish (Karta raqami va chek yuborish)
- Chek rasmini adminlarga tasdiqlash uchun yuborish (process_payment_upload)
"""

import logging
from aiogram import Router, F, types
from aiogram.utils.keyboard import InlineKeyboardBuilder

from config import ADMINS, user_data
from loader import bot
from keyboards.user_kb import (
    user_panel_keyboard,
    vip_menu_keyboard,
    back_keyboard
)
from database import (
    get_vip_prices,
    get_user_profile,
    update_user_balance,
    give_vip,
    get_card_number,
    add_payment_request,
    is_user_vip
)

logger = logging.getLogger(__name__)
router = Router()


@router.message(F.text == "💎 VIP olish")
async def vip_main_menu(message: types.Message):
    """VIP menyusini yoki tariflarni ko'rsatish"""
    await message.answer("💎 VIP menyusi:", reply_markup=vip_menu_keyboard())


@router.message(F.text == "💎 VIP ga nima kiradi?")
async def vip_info_message(message: types.Message):
    """VIP maqomining afzalliklari haqida ma'lumot"""
    text = (
        "💎 <b>VIP IMKONIYATLARI:</b>\n\n"
        "1. 🚀 <b>Cheklovlarsiz tezlik:</b> Barcha animelarni tezkor yuklash\n"
        "2. 🎬 <b>Maxsus VIP animelar:</b> Faqat VIP foydalanuvchilar ko'ra oladigan eksklyuziv animelar\n"
        "3. 🚫 <b>Majburiy obunalarsiz:</b> Kanallarga obuna bo'lish talablarisiz to'g'ridan-to'g'ri tomosha qilish\n"
        "4. 💬 <b>Ustuvor qo'llab-quvvatlash:</b> Adminlar bilan tezkor aloqa\n\n"
        "VIP olish uchun <b>💰 VIP sotib olish</b> tugmasini bosing!"
    )
    await message.answer(text, parse_mode="HTML")


@router.message(F.text == "💰 VIP sotib olish")
async def buy_vip_menu(message: types.Message):
    """VIP tariflar ro'yxatini Inline tugmalar bilan taqdim etish"""
    prices = await get_vip_prices()
    builder = InlineKeyboardBuilder()

    for tariff, info in prices.items():
        price = info['price']
        tariff_name = {
            '1month': '1 oylik',
            '3month': '3 oylik',
            '6month': '6 oylik'
        }.get(tariff, tariff)
        builder.button(text=f"💎 {tariff_name} - {price:,} so'm", callback_data=f"buy_vip:{tariff}")

    builder.adjust(1)
    await message.answer(
        "💎 VIP TARIFLAR:\n\nKerakli tarifni tanlang:",
        reply_markup=builder.as_markup()
    )


@router.callback_query(F.data == "open_vip_menu")
async def open_vip_menu_callback(call: types.CallbackQuery):
    """Inline shaklida VIP tariflar menyusini ochish"""
    await call.answer()
    prices = await get_vip_prices()
    builder = InlineKeyboardBuilder()
    for tariff, info in prices.items():
        price = info['price']
        tariff_name = {
            '1month': '1 oylik',
            '3month': '3 oylik',
            '6month': '6 oylik'
        }.get(tariff, tariff)
        builder.button(text=f"💎 {tariff_name} - {price:,} so'm", callback_data=f"buy_vip:{tariff}")
    builder.adjust(1)
    await call.message.answer(
        "💎 VIP TARIFLAR:\n\nKerakli tarifni tanlang:",
        reply_markup=builder.as_markup()
    )


@router.callback_query(F.data.startswith("buy_vip:"))
async def buy_vip_callback(call: types.CallbackQuery):
    """Tarif tanlanganda balansdan summani yechish va VIP berish"""
    tariff = call.data.split(":")[1]
    try:
        prices = await get_vip_prices()
    except Exception:
        await call.answer("❌ Tariflarni yuklashda xatolik. Qayta urining.", show_alert=True)
        return

    if tariff not in prices:
        await call.answer("❌ Tarif topilmadi.", show_alert=True)
        return

    price = prices[tariff]['price']
    days = prices[tariff]['days']
    user_id = call.from_user.id

    try:
        profile = await get_user_profile(user_id)
    except Exception:
        await call.answer("❌ Profil ma'lumotini olishda xatolik. Qayta urining.", show_alert=True)
        return

    current_balance = profile.get('balance', 0)

    if current_balance >= price:
        new_balance = current_balance - price
        try:
            await update_user_balance(user_id, -price)
            await give_vip(user_id, days)
        except Exception as e:
            logger.error(f"[VIP SOTIB OLISH] user={user_id} tariff={tariff}: {e}")
            await call.answer("❌ VIP sotib olishda xatolik! Admin bilan bog'laning.", show_alert=True)
            return

        try:
            await call.message.delete()
        except Exception:
            pass

        await call.message.answer(
            f"🎉 <b>Tabriklaymiz!</b>\n\n"
            f"✅ Siz {days} kunlik VIP sotib oldingiz!\n"
            f"💰 Hisobingizdan {price:,} so'm yechildi.\n"
            f"💎 Hozirgi balans: {new_balance:,} so'm.\n\n"
            f"Barcha VIP imkoniyatlar ochildi! /start ni bosing.",
            parse_mode="HTML",
            reply_markup=user_panel_keyboard(is_admin=(user_id in ADMINS), is_vip=True)
        )

        tariff_names = {'1month': '1 oylik', '3month': '3 oylik', '6month': '6 oylik'}
        for admin_id in ADMINS:
            try:
                await bot.send_message(
                    admin_id,
                    f"💰 <b>Yangi VIP savdo!</b>\n\n"
                    f"👤 Foydalanuvchi: <code>{user_id}</code>\n"
                    f"📋 Tarif: {tariff_names.get(tariff, tariff)}\n"
                    f"💵 Summa: {price:,} so'm",
                    parse_mode="HTML"
                )
            except Exception:
                pass
    else:
        diff = price - current_balance
        await call.answer(f"❌ Mablag' yetarli emas! Yana {diff:,} so'm kerak.", show_alert=True)
        await call.message.answer(
            f"❌ <b>Mablag' yetarli emas!</b>\n\n"
            f"Sizning balansingiz: {current_balance:,} so'm\n"
            f"Tarif narxi: {price:,} so'm\n\n"
            f"💳 Iltimos, avval hisobingizni to'ldiring:",
            reply_markup=user_panel_keyboard()
        )


@router.message(F.text == "💳 Pul kiritish")
async def payment_menu(message: types.Message):
    """Balans to'ldirish uchun karta raqamini berish va chek so'rash"""
    card = await get_card_number()
    user_data[message.from_user.id] = {'action': 'payment_upload'}
    await message.answer(
        f"💳 KARTA RAQAMI:\n\n<code>{card}</code>\n\n"
        "📸 To'lov chekini yuboring:\n\n"
        "⚠️ Iltimos, to'lovni amalga oshiring va chek rasmini yuboring.",
        parse_mode="HTML",
        reply_markup=back_keyboard()
    )


async def process_payment_upload(message: types.Message):
    """user_data['action'] == 'payment_upload' bo'lganda to'lov chekini qabul qilish"""
    user_id = message.from_user.id
    if message.text == "🔙 Orqaga":
        user_data.pop(user_id, None)
        from handlers.user_handlers.profile import show_profile
        await show_profile(message)
        return

    if message.photo:
        photo_file_id = message.photo[-1].file_id
        await add_payment_request(user_id, photo_file_id)
        user_data.pop(user_id, None)

        for admin_id in ADMINS:
            try:
                await bot.send_photo(
                    admin_id,
                    photo_file_id,
                    caption=(
                        f"💵 YANGI TO'LOV!\n\n"
                        f"👤 User: @{message.from_user.username or 'no_username'} (ID: <code>{user_id}</code>)\n"
                        f"📸 Chek yuborildi\n\n"
                        f"Tasdiqlash uchun: <b>💳 To'lov so'rovlari</b>"
                    ),
                    parse_mode="HTML"
                )
            except Exception:
                pass

        is_admin = user_id in ADMINS
        is_vip = await is_user_vip(user_id)
        await message.answer(
            "✅ To'lov cheki yuborildi! Admin tasdiqlashi bilan balansingizga qo'shiladi.",
            reply_markup=user_panel_keyboard(is_admin=is_admin, is_vip=is_vip)
        )
    else:
        await message.answer("❌ Iltimos, to'lov cheki rasmini yuboring!")
