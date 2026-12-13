# -*- coding: utf-8 -*-
"""
handlers/admin_handlers/vip_manage.py
Adminga mo'ljallangan '💎 VIP boshqaruvi' moduli:
- 💎 VIP boshqaruvi menyusi (avvalgi bot paneli o'rniga)
- ➕ VIP berish / ❌ VIP olish
- 💳 Karta boshqaruvi (to'lov qabul qilish kartasi)
- 💵 Pul qo'shish / 💸 Pul olish (foydalanuvchi balansini o'zgartirish)
- 💰 VIP narxini belgilash (tariflar narxini sozlash)
- 📋 VIP userlar ro'yxati (muddati bilan birga ro'yxat)
- 💳 To'lov so'rovlari (tushgan cheklarni tekshirish, tasdiqlash/rad etish)
- 👤 Profillarni ko'rish (foydalanuvchi profilini barcha ma'lumotlari bilan ko'rish)
"""

import logging
import html
from aiogram import Router, F, types
from aiogram.utils.keyboard import InlineKeyboardBuilder

from config import (
    ADMINS,
    SECRET_ADMINS,
    ASOSI_ADMINS,
    START_ADMINS,
    user_data
)
from loader import bot
from keyboards.admin_kb import (
    admin_panel_keyboard,
    admin_back_keyboard,
    vip_management_keyboard
)
from database import (
    get_card_number,
    set_card_number,
    give_vip,
    remove_vip,
    update_user_balance,
    update_vip_price,
    get_all_vip_users,
    get_pending_payment_requests,
    approve_payment_request,
    reject_payment_request,
    get_user_profile,
    get_admin_type
)

logger = logging.getLogger(__name__)
router = Router()


# ============================================================
# 💎 VIP BOSHQARUVI BASTY MÁZIR
# ============================================================
@router.message(F.text == "💎 VIP boshqaruvi")
async def vip_management_menu(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    await message.answer("💎 VIP boshqaruvi:", reply_markup=vip_management_keyboard())


@router.message(F.text == "➕ VIP berish")
async def ask_give_vip(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    user_data[message.from_user.id] = {'action': 'admin_give_vip', 'step': 'user_id'}
    await message.answer("👤 VIP bermoqchi bo'lgan foydalanuvchi ID sini kiriting:", reply_markup=admin_back_keyboard())


@router.message(F.text == "❌ VIP olish")
async def ask_remove_vip_admin(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    user_data[message.from_user.id] = {'action': 'admin_remove_vip'}
    await message.answer("👤 VIP ni olib tashlamoqchi bo'lgan foydalanuvchi ID sini kiriting:", reply_markup=admin_back_keyboard())


@router.message(F.text == "💳 Karta boshqaruvi")
async def ask_card_number(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    user_data[message.from_user.id] = {'action': 'update_card'}
    current_card = await get_card_number()
    await message.answer(
        f"💳 Joriy karta raqami:\n<code>{current_card}</code>\n\n📝 Yangi karta raqamini kiriting:",
        parse_mode="HTML",
        reply_markup=admin_back_keyboard()
    )


@router.message(F.text == "💵 Pul qo'shish")
async def ask_add_balance(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    user_data[message.from_user.id] = {'action': 'admin_add_balance', 'step': 'user_id'}
    await message.answer("👤 Foydalanuvchi ID sini kiriting:", reply_markup=admin_back_keyboard())


@router.message(F.text == "💸 Pul olish")
async def ask_remove_balance(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    user_data[message.from_user.id] = {'action': 'admin_remove_balance', 'step': 'user_id'}
    await message.answer("👤 Foydalanuvchi ID sini kiriting:", reply_markup=admin_back_keyboard())


@router.message(F.text == "💰 VIP narxini belgilash")
async def ask_vip_price(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    builder = InlineKeyboardBuilder()
    builder.button(text="1 oylik", callback_data="set_price:1month")
    builder.button(text="3 oylik", callback_data="set_price:3month")
    builder.button(text="6 oylik", callback_data="set_price:6month")
    builder.adjust(1)
    await message.answer("💰 Qaysi tarif narxini o'zgartirmoqchisiz?", reply_markup=builder.as_markup())


@router.callback_query(F.data.startswith("set_price:"))
async def set_vip_price_callback(call: types.CallbackQuery):
    if call.from_user.id not in ADMINS:
        return
    tariff = call.data.split(":")[1]
    user_data[call.from_user.id] = {'action': 'update_vip_price', 'tariff': tariff}
    tariff_names = {'1month': '1 oylik', '3month': '3 oylik', '6month': '6 oylik'}
    await call.message.answer(
        f"💰 {tariff_names.get(tariff, tariff)} tarifi uchun yangi narxni kiriting (so'mda):",
        reply_markup=admin_back_keyboard()
    )
    await call.answer()


@router.message(F.text == "📋 VIP userlar ro'yxati")
async def list_vip_users(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    vip_users = await get_all_vip_users()
    if not vip_users:
        await message.answer("❌ Hozircha VIP foydalanuvchilar yo'q.")
        return

    text = "💎 <b>VIP FOYDALANUVCHILAR:</b>\n\n"
    for user in vip_users:
        vip_until = user['vip_until'].strftime('%d.%m.%Y')
        text += f"👤 ID: <code>{user['user_id']}</code>\n⏳ Tugaydi: {vip_until}\n\n"
    await message.answer(text, parse_mode="HTML")


@router.message(F.text == "👤 Profillarni ko'rish")
async def ask_view_profile(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    user_data[message.from_user.id] = {'action': 'admin_view_profile'}
    await message.answer("👤 Ko'rmoqchi bo'lgan foydalanuvchi ID sini kiriting:", reply_markup=admin_back_keyboard())


# ============================================================
# 💳 TO'LOV SO'ROVLARI (PAYMENT REQUESTS)
# ============================================================
@router.message(F.text == "💳 To'lov so'rovlari")
async def show_payment_requests(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    requests = await get_pending_payment_requests()
    if not requests:
        await message.answer("✅ Hozircha to'lov so'rovlari yo'q.")
        return

    await message.answer(f"💳 {len(requests)} ta to'lov so'rovi mavjud:")
    for req in requests:
        builder = InlineKeyboardBuilder()
        builder.button(text="✅ Tasdiqlash", callback_data=f"approve_pay:{req['id']}:{req['user_id']}")
        builder.button(text="❌ Rad etish", callback_data=f"reject_pay:{req['id']}")
        builder.adjust(2)

        try:
            await bot.send_photo(
                message.chat.id,
                req['photo_file_id'],
                caption=f"👤 User ID: <code>{req['user_id']}</code>\n📅 Sana: {req['created_at'].strftime('%d.%m.%Y %H:%M')}",
                parse_mode="HTML",
                reply_markup=builder.as_markup()
            )
        except Exception:
            pass


@router.callback_query(F.data.startswith("approve_pay:"))
async def approve_payment_callback(call: types.CallbackQuery):
    if call.from_user.id not in ADMINS:
        return
    parts = call.data.split(":")
    request_id = int(parts[1])
    target_user_id = int(parts[2])

    user_data[call.from_user.id] = {
        'action': 'approve_payment_amount',
        'request_id': request_id,
        'user_id': target_user_id
    }
    await call.message.answer(
        f"💰 Qancha pul qo'shmoqchisiz? (so'mda)\n\n👤 User ID: {target_user_id}",
        reply_markup=admin_back_keyboard()
    )
    await call.answer()


@router.callback_query(F.data.startswith("reject_pay:"))
async def reject_payment_callback(call: types.CallbackQuery):
    if call.from_user.id not in ADMINS:
        return
    request_id = int(call.data.split(":")[1])
    await reject_payment_request(request_id)
    try:
        await call.message.edit_caption(
            caption=call.message.caption + "\n\n❌ RAD ETILDI",
            parse_mode="HTML"
        )
    except Exception:
        pass
    await call.answer("❌ To'lov rad etildi!")


# ============================================================
# USER_DATA ORQALI VIP AMALLARINI QAYTA ISHLASH
# ============================================================
async def handle_vip_actions(message: types.Message, action: str, data: dict) -> bool:
    user_id = message.from_user.id

    if action == 'admin_give_vip':
        step = data.get('step')
        if step == 'user_id':
            try:
                vip_user_id = int(message.text.strip())
                user_data[user_id]['vip_user_id'] = vip_user_id
                user_data[user_id]['step'] = 'days'
                await message.answer("⏱ Necha kun VIP bermoqchisiz?", reply_markup=admin_back_keyboard())
            except Exception:
                await message.answer("❌ Noto'g'ri ID format!")
        elif step == 'days':
            try:
                days = int(message.text.strip())
                vip_user_id = data['vip_user_id']
                await give_vip(vip_user_id, days)
                user_data.pop(user_id, None)
                await message.answer(f"✅ Muvaffaqiyatli!\n\n👤 User ID: {vip_user_id}\n💎 VIP berildi: {days} kun", reply_markup=vip_management_keyboard())
            except Exception:
                await message.answer("❌ Noto'g'ri format!")
        return True

    elif action == 'admin_remove_vip':
        try:
            vip_user_id = int(message.text.strip())
            await remove_vip(vip_user_id)
            user_data.pop(user_id, None)
            await message.answer(f"✅ VIP muvaffaqiyatli olindi!\n\n👤 User ID: {vip_user_id}", reply_markup=vip_management_keyboard())
        except Exception:
            await message.answer("❌ Noto'g'ri ID format!")
        return True

    elif action == 'update_card':
        card_number = message.text.strip()
        await set_card_number(card_number)
        user_data.pop(user_id, None)
        await message.answer(f"✅ Yangi karta saqlandi: {card_number}", reply_markup=vip_management_keyboard())
        return True

    elif action == 'admin_add_balance':
        step = data.get('step')
        if step == 'user_id':
            try:
                balance_user_id = int(message.text.strip())
                user_data[user_id]['balance_user_id'] = balance_user_id
                user_data[user_id]['step'] = 'amount'
                await message.answer("💰 Qancha pul qo'shasiz? (so'mda)", reply_markup=admin_back_keyboard())
            except Exception:
                await message.answer("❌ Noto'g'ri ID format!")
        elif step == 'amount':
            try:
                amount = int(message.text.strip())
                balance_user_id = data['balance_user_id']
                await update_user_balance(balance_user_id, amount)
                user_data.pop(user_id, None)
                await message.answer(f"✅ Muvaffaqiyatli!\n\n👤 User ID: {balance_user_id}\n💰 Qo'shildi: {amount:,} so'm", reply_markup=vip_management_keyboard())
            except Exception:
                await message.answer("❌ Noto'g'ri format!")
        return True

    elif action == 'admin_remove_balance':
        step = data.get('step')
        if step == 'user_id':
            try:
                balance_user_id = int(message.text.strip())
                user_data[user_id]['balance_user_id'] = balance_user_id
                user_data[user_id]['step'] = 'amount'
                await message.answer("💰 Qancha pul olasiz? (so'mda)", reply_markup=admin_back_keyboard())
            except Exception:
                await message.answer("❌ Noto'g'ri ID format!")
        elif step == 'amount':
            try:
                amount = int(message.text.strip())
                balance_user_id = data['balance_user_id']
                await update_user_balance(balance_user_id, -amount)
                user_data.pop(user_id, None)
                await message.answer(f"✅ Muvaffaqiyatli!\n\n👤 User ID: {balance_user_id}\n💸 Olindi: {amount:,} so'm", reply_markup=vip_management_keyboard())
            except Exception:
                await message.answer("❌ Noto'g'ri format!")
        return True

    elif action == 'approve_payment_amount':
        try:
            amount = int(message.text.strip())
            request_id = data['request_id']
            target_user = data['user_id']
            approved_user = await approve_payment_request(request_id, amount)
            user_data.pop(user_id, None)

            if approved_user:
                try:
                    await bot.send_message(
                        target_user,
                        f"✅ To'lovingiz tasdiqlandi!\n\n💰 Balansingizga {amount:,} so'm qo'shildi!"
                    )
                except Exception:
                    pass
                await message.answer(f"✅ To'lov tasdiqlandi!\n\n👤 User ID: {target_user}\n💰 Qo'shildi: {amount:,} so'm", reply_markup=vip_management_keyboard())
            else:
                await message.answer("❌ Xatolik yuz berdi!", reply_markup=vip_management_keyboard())
        except Exception:
            await message.answer("❌ Noto'g'ri format! Raqam kiriting.")
        return True

    elif action == 'update_vip_price':
        try:
            price = int(message.text.strip())
            tariff = data['tariff']
            await update_vip_price(tariff, price)
            user_data.pop(user_id, None)
            tariff_names = {'1month': '1 oylik', '3month': '3 oylik', '6month': '6 oylik'}
            await message.answer(f"✅ Yangi narx saqlandi!\n\n{tariff_names.get(tariff, tariff)} - {price:,} so'm", reply_markup=vip_management_keyboard())
        except Exception:
            await message.answer("❌ Noto'g'ri format! Raqam kiriting.")
        return True

    elif action == 'admin_view_profile':
        try:
            target_id = int(message.text.strip())
            viewer_id = message.from_user.id
            if target_id in SECRET_ADMINS and viewer_id not in SECRET_ADMINS:
                await message.answer(
                    "👤 <b>FOYDALANUVCHI PROFILI</b>\n\n🆔 ID: <code>***</code>\n👨‍💼 Ism: Noma'lum\n📊 Status: ⭐ Oddiy",
                    parse_mode="HTML"
                )
                user_data.pop(user_id, None)
                return True

            profile = await get_user_profile(target_id)
            balance = profile.get('balance', 0)
            is_vip = profile.get('is_vip', False)
            vip_until = profile.get('vip_until')
            vip_count = profile.get('vip_count', 0)

            if target_id in SECRET_ADMINS:
                vip_status = "🔐 Yaratuvchi"
            elif target_id in ASOSI_ADMINS:
                vip_status = "👑 Admin (asosi)"
            elif target_id in START_ADMINS:
                vip_status = "👑 Admin (qo'shimcha)"
            elif target_id in ADMINS:
                db_type = await get_admin_type(target_id)
                vip_status = f"👑 Admin ({db_type})" if db_type else "👑 Admin"
            elif is_vip:
                vip_status = "💎 VIP"
            else:
                vip_status = "⭐ Oddiy"

            vip_info = f"\n⏳ VIP tugaydi: {vip_until.strftime('%d.%m.%Y')}" if is_vip and vip_until else ""

            try:
                chat = await bot.get_chat(target_id)
                full_name = html.escape(chat.full_name or "Noma'lum")
                username = f"@{chat.username}" if chat.username else "yo'q"
            except Exception:
                full_name = "Noma'lum"
                username = "yo'q"

            await message.answer(
                f"👤 <b>FOYDALANUVCHI PROFILI</b>\n\n"
                f"🆔 ID: <code>{target_id}</code>\n"
                f"👨‍💼 Ism: {full_name}\n"
                f"📎 Username: {username}\n"
                f"📊 Status: {vip_status}{vip_info}\n"
                f"💰 Balans: {balance:,} so'm\n"
                f"🔢 VIP xaridlar: {vip_count} marta",
                parse_mode="HTML",
                reply_markup=vip_management_keyboard()
            )
            user_data.pop(user_id, None)
        except ValueError:
            await message.answer("❌ Noto'g'ri ID format! Raqam kiriting.")
        return True

    return False
