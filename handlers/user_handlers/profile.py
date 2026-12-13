# -*- coding: utf-8 -*-
"""
handlers/user_handlers/profile.py
Foydalanuvchi profili va ma'muriyat bilan bog'lanish moduli:
- 👤 Profil (foydalanuvchi profili, balansi va maqomi)
- 💵 Reklama va Homiylik (reklama bo'yicha ariza yuborish)
- /contact (ma'muriyat bilan bog'lanish)
"""

import logging
import html
from aiogram import Router, F, types
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

from config import ADMINS, SECRET_ADMINS, ASOSI_ADMINS, START_ADMINS, user_data
from loader import bot
from keyboards.user_kb import user_panel_keyboard
from database import (
    get_user_profile,
    get_admin_type,
    is_user_vip,
    is_user_banned
)

logger = logging.getLogger(__name__)
router = Router()


@router.message(F.text == "👤 Profil")
async def show_profile(message: types.Message):
    """Foydalanuvchining shaxsiy profili va balansini ko'rsatish"""
    user_id = message.from_user.id
    try:
        profile = await get_user_profile(user_id)
    except Exception as e:
        logger.error(f"[PROFIL] {e}")
        await message.answer("❌ Profil ma'lumotini yuklashda xatolik.\nKeyinroq qayta urinib ko'ring.")
        return

    balance = profile.get('balance', 0)
    is_vip = profile.get('is_vip', False)
    vip_until = profile.get('vip_until')
    vip_count = profile.get('vip_count', 0)

    # Maqomni aniqlash: secret admin > asosi admin > qoshimcha admin > vip > oddiy
    if user_id in SECRET_ADMINS:
        vip_status = "🔐 Yaratuvchi"
    elif user_id in ASOSI_ADMINS:
        vip_status = "👑 Admin (asosi)"
    elif user_id in START_ADMINS:
        vip_status = "👑 Admin (qo'shimcha)"
    elif user_id in ADMINS:
        db_type = await get_admin_type(user_id)
        if db_type == "asosi":
            vip_status = "👑 Admin (asosi)"
        elif db_type == "qoshimcha":
            vip_status = "👑 Admin (qo'shimcha)"
        else:
            vip_status = "👑 Admin"
    elif is_vip:
        vip_status = "💎 VIP"
    else:
        vip_status = "⭐ Oddiy"

    vip_info = ""
    if is_vip and vip_until:
        vip_info = f"\n⏳ VIP tugaydi: {vip_until.strftime('%d.%m.%Y')}"

    kb = ReplyKeyboardBuilder()
    kb.button(text="💳 Pul kiritish")
    kb.button(text="🔙 Orqaga")
    kb.adjust(1)

    await message.answer(
        f"👤 PROFIL\n\n"
        f"🆔 ID: <code>{user_id}</code>\n"
        f"👨‍💼 Ism: {html.escape(message.from_user.full_name)}\n"
        f"📊 Status: {vip_status}{vip_info}\n"
        f"💰 Balans: {balance:,} so'm\n"
        f"🔢 VIP xaridlar: {vip_count} marta",
        parse_mode="HTML",
        reply_markup=kb.as_markup(resize_keyboard=True)
    )


@router.message(F.text == "💵 Reklama va Homiylik")
async def ask_reklama_proposal(message: types.Message):
    """Reklama yoki homiylik taklifini qabul qilishga kirish"""
    user_id = message.from_user.id
    user_data[user_id] = {'action': 'submit_reklama'}

    text = (
        "💼 <b>Reklama va Homiylik bo'limi</b>\n\n"
        "Assalomu alaykum! Agar kanalingiz yoki mahsulotingizni reklama qilmoqchi bo'lsangiz, "
        "taklifingizni shu yerga yozing.\n\n"
        "<i>Adminlar tez orada siz bilan bog'lanishadi.</i>\n\n"
        "✍️ <b>Xabaringizni yozing:</b>"
    )
    builder = ReplyKeyboardBuilder()
    builder.button(text="🔙 Orqaga")
    await message.answer(text, parse_mode="HTML", reply_markup=builder.as_markup(resize_keyboard=True))


@router.message(Command('contact'))
@router.message(F.text == "✉️ Admin bilan bog'lanish")
async def contact_command(message: types.Message):
    """Ma'muriyatga to'g'ridan-to'g'ri xabar yozish buyrug'i"""
    user_id = message.from_user.id
    if await is_user_banned(user_id):
        user_data[user_id] = {'action': 'contact_admin'}
        await message.answer("✍️ Adminlarga yubormoqchi bo'lgan xabaringizni yozing.")
    else:
        user_data[user_id] = {'action': 'contact_admin'}
        builder = ReplyKeyboardBuilder()
        builder.button(text="🔙 Orqaga")
        await message.answer("✍️ Adminlarga yubormoqchi bo'lgan xabaringizni yozing:", reply_markup=builder.as_markup(resize_keyboard=True))


async def process_submit_reklama(message: types.Message):
    """user_data['action'] == 'submit_reklama' bo'lganda xabarni adminlarga tarqatish"""
    user_id = message.from_user.id
    if message.text == "🔙 Orqaga":
        user_data.pop(user_id, None)
        is_admin = user_id in ADMINS
        is_vip = await is_user_vip(user_id)
        await message.answer("👤 Foydalanuvchi paneli:", reply_markup=user_panel_keyboard(is_admin=is_admin, is_vip=is_vip))
        return

    user_data.pop(user_id, None)
    full_name = html.escape(message.from_user.full_name)
    name_link = f"<a href='tg://user?id={user_id}'>{full_name}</a>"
    username_text = f"@{message.from_user.username}" if message.from_user.username else "noma'lum"

    admin_text = (
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"💵 <b>YANGI REKLAMA TAKLIFI!</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n\n"
        f"👤 <b>Ism:</b> {name_link}\n"
        f"📎 <b>Username:</b> {username_text}\n"
        f"🆔 <b>ID:</b> <code>{user_id}</code>\n\n"
        f"💬 <b>Xabar:</b>\n"
    )

    builder = InlineKeyboardBuilder()
    builder.button(text="✉️ Javob yozish", callback_data=f"reply_user:{user_id}")
    keyboard_markup = builder.as_markup()

    sent_message_ids = {}
    for admin_id in ADMINS:
        try:
            if message.text:
                sent = await bot.send_message(admin_id, admin_text + html.escape(message.text), parse_mode="HTML", reply_markup=keyboard_markup)
            elif message.photo:
                sent = await bot.send_photo(admin_id, message.photo[-1].file_id, caption=admin_text + "(Rasm)", parse_mode="HTML", reply_markup=keyboard_markup)
            elif message.video:
                sent = await bot.send_video(admin_id, message.video.file_id, caption=admin_text + "(Video)", parse_mode="HTML", reply_markup=keyboard_markup)
            else:
                sent = await bot.send_message(admin_id, admin_text + "(Boshqa fayl)", parse_mode="HTML", reply_markup=keyboard_markup)
            sent_message_ids[admin_id] = sent.message_id
        except Exception:
            pass

    if sent_message_ids:
        if '_contact_messages' not in user_data:
            user_data['_contact_messages'] = {}
        user_data['_contact_messages'][str(user_id)] = sent_message_ids

    is_admin = user_id in ADMINS
    is_vip = await is_user_vip(user_id)
    await message.answer(
        "✅ <b>Xabaringiz qabul qilindi!</b>\n\nAdminlar ko'rib chiqib, o'zlari sizga aloqaga chiqishadi.",
        parse_mode="HTML",
        reply_markup=user_panel_keyboard(is_admin=is_admin, is_vip=is_vip)
    )


async def process_contact_admin(message: types.Message):
    """user_data['action'] == 'contact_admin' bo'lganda xabarni adminlarga yetkazish"""
    user_id = message.from_user.id
    if message.text == "🔙 Orqaga":
        user_data.pop(user_id, None)
        is_admin = user_id in ADMINS
        is_vip = await is_user_vip(user_id)
        await message.answer("👤 Foydalanuvchi paneli:", reply_markup=user_panel_keyboard(is_admin=is_admin, is_vip=is_vip))
        return

    user_data.pop(user_id, None)
    is_vip = await is_user_vip(user_id)
    status_text = "💎 VIP USER" if is_vip else "👤 Foydalanuvchi"
    status_emoji = "💎" if is_vip else "👤"
    full_name = html.escape(message.from_user.full_name)
    name_link = f"<a href='tg://user?id={user_id}'>{full_name}</a>"
    username_text = f"@{message.from_user.username}" if message.from_user.username else "noma'lum"
    msg_text = message.text or message.caption or "(Media)"

    builder = InlineKeyboardBuilder()
    builder.button(text="✉️ Javob yozish", callback_data=f"reply_user:{user_id}")
    keyboard_markup = builder.as_markup()

    info_text = (
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"📩 <b>Yangi xabar</b> ({status_text}):\n"
        f"━━━━━━━━━━━━━━━━━━━━\n\n"
        f"{status_emoji} <b>Ism:</b> {name_link}\n"
        f"📎 <b>Username:</b> {username_text}\n"
        f"🆔 <b>ID:</b> <code>{user_id}</code>\n\n"
        f"💬 <b>Xabar:</b>\n{html.escape(msg_text)}"
    )

    sent_message_ids = {}
    for admin_id in ADMINS:
        try:
            sent = await bot.send_message(admin_id, info_text, parse_mode="HTML", reply_markup=keyboard_markup)
            sent_message_ids[admin_id] = sent.message_id
            has_media = message.photo or message.video or message.audio or message.document or message.voice
            if has_media:
                await bot.copy_message(chat_id=admin_id, from_chat_id=message.chat.id, message_id=message.message_id)
        except Exception:
            pass

    if sent_message_ids:
        if '_contact_messages' not in user_data:
            user_data['_contact_messages'] = {}
        user_data['_contact_messages'][str(user_id)] = {
            'msg_ids': sent_message_ids,
            'text': info_text
        }

    is_admin_user = user_id in ADMINS
    await message.answer(
        "✅ Xabaringiz yuborildi. Admin tez orada javob beradi.",
        reply_markup=user_panel_keyboard(is_admin=is_admin_user, is_vip=is_vip)
    )
