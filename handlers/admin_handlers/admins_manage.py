# -*- coding: utf-8 -*-
"""
handlers/admin_handlers/admins_manage.py
Adminlarni boshqarish, statistika va umumiy ma'muriy vositalar moduli:
- 👥 Adminlar (Adminlar menyusi)
- ➕ Admin qo'shish / ➖ Admin o'chirish
- 👥 Adminlar ro'yxati (Asosiy / Qo'shimcha adminlar ro'yxati)
- 🔄 Admin turini o'zgartirish
- 🚪 O'zimni adminlikdan chiqarish
- 📊 Statistika (To'liq foydalanuvchilar, animelar va faollik hisoboti)
- 🏓 Ping (Bot va ma'lumotlar bazasi tezligi)
- 🔗 Link o'zgartirish (Anime havolasini yangilash)
"""

import time
import logging
import re
import html
from aiogram import Router, F, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder

from config import (
    ADMINS,
    SECRET_ADMINS,
    ASOSI_ADMINS,
    START_ADMINS,
    is_asosi_admin,
    user_data,
    LinkChangeStates
)
from loader import bot
from keyboards.admin_kb import (
    admin_panel_keyboard,
    admin_back_keyboard,
    admin_menu_keyboard,
    kodlar_panel_keyboard
)
from keyboards.user_kb import user_panel_keyboard
from database import (
    get_all_admins,
    add_admin,
    remove_admin,
    get_admin_type,
    set_admin_type,
    get_full_stat_data,
    get_conn,
    get_kino_by_code,
    search_anime_by_name,
    update_anime_button_link
)

logger = logging.getLogger(__name__)
router = Router()


# ============================================================
# 👥 ADMINLAR BASTY MÁZIR
# ============================================================
@router.message(F.text == "👥 Adminlar")
async def admin_management(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    await message.answer("👥 Admin boshqaruvi:", reply_markup=admin_menu_keyboard())


@router.message(F.text == "➕ Admin qo'shish")
async def ask_add_admin(message: types.Message):
    uid = message.from_user.id
    if not await is_asosi_admin(uid):
        await message.answer("❌ Sizda admin qo'shish huquqi yo'q!")
        return
    user_data[uid] = {'action': 'add_admin'}
    await message.answer("👤 Yangi admin ID sini kiriting:", reply_markup=admin_back_keyboard())


@router.message(F.text == "➖ Admin o'chirish")
async def ask_remove_admin(message: types.Message):
    uid = message.from_user.id
    if not await is_asosi_admin(uid):
        await message.answer("❌ Sizda admin o'chirish huquqi yo'q!")
        return
    user_data[uid] = {'action': 'remove_admin'}
    await message.answer("👤 O'chirish kerak bo'lgan admin ID sini kiriting:", reply_markup=admin_back_keyboard())


@router.message(F.text == "👥 Adminlar ro'yxati")
async def list_admins(message: types.Message):
    if message.from_user.id not in ADMINS:
        return

    db_admins = await get_all_admins()

    async def get_name(uid):
        try:
            u = await bot.get_chat(uid)
            return u.full_name
        except Exception:
            return "Noma'lum"

    text = "👥 <b>Adminlar ro'yxati:</b>\n\n"
    asosi_ids = list(ASOSI_ADMINS)
    for uid, atype in db_admins.items():
        if atype == "asosi" and uid not in asosi_ids and uid not in SECRET_ADMINS:
            asosi_ids.append(uid)

    text += "👑 <b>Asosi adminlar:</b>\n"
    if asosi_ids:
        for admin_id in asosi_ids:
            name = await get_name(admin_id)
            text += f"• Ism: {name}\n  ID: <code>{admin_id}</code>\n"
    else:
        text += "— yo'q\n"

    text += "\n"
    qoshimcha_ids = list(set(START_ADMINS) - set(ASOSI_ADMINS) - set(SECRET_ADMINS))
    for uid, atype in db_admins.items():
        if atype == "qoshimcha" and uid not in ASOSI_ADMINS and uid not in SECRET_ADMINS and uid not in qoshimcha_ids:
            qoshimcha_ids.append(uid)

    text += "➕ <b>Qo'shimcha adminlar:</b>\n"
    if qoshimcha_ids:
        for admin_id in qoshimcha_ids:
            name = await get_name(admin_id)
            text += f"• Ism: {name}\n  ID: <code>{admin_id}</code>\n"
    else:
        text += "— yo'q\n"

    await message.answer(text, parse_mode="HTML")


@router.message(F.text == "🔄 Admin turini o'zgartirish")
async def change_admin_type_start(message: types.Message):
    uid = message.from_user.id
    if not await is_asosi_admin(uid):
        await message.answer("❌ Sizda bu huquq yo'q!")
        return
    user_data[uid] = {'action': 'change_admin_type', 'step': 'id'}
    await message.answer("👤 Turini o'zgartirmoqchi bo'lgan admin ID sini kiriting:", reply_markup=admin_back_keyboard())


@router.message(F.text == "🚪 O'zimni adminlikdan chiqarish")
async def remove_self_admin(message: types.Message):
    uid = message.from_user.id
    if uid not in ADMINS:
        return
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Ha, chiqaman", callback_data="confirm_leave_admin:yes")
    builder.button(text="❌ Yo'q, qolaman", callback_data="confirm_leave_admin:no")
    builder.adjust(2)
    await message.answer(
        "⚠️ <b>Siz chindan ham adminlikdan chiqmoqchimisiz?</b>\n\nBu amalni qaytarib bo'lmaydi!",
        parse_mode="HTML",
        reply_markup=builder.as_markup()
    )


@router.callback_query(F.data.startswith("confirm_leave_admin:"))
async def confirm_leave_admin(call: types.CallbackQuery):
    uid = call.from_user.id
    answer = call.data.split(":")[1]
    if answer == "yes":
        await remove_admin(uid)
        ADMINS.discard(uid)
        if uid in SECRET_ADMINS:
            SECRET_ADMINS.remove(uid)
        await call.message.edit_text("✅ Siz adminlikdan chiqarildingiz!")
        await call.message.answer("👤 Foydalanuvchi paneli:", reply_markup=user_panel_keyboard())
    else:
        await call.message.edit_text("✅ Adminlikda qoldingiz.")
    await call.answer()


@router.callback_query(F.data.startswith("addadm_type:"))
async def addadm_type_callback(call: types.CallbackQuery):
    uid = call.from_user.id
    if not await is_asosi_admin(uid):
        await call.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    parts = call.data.split(":")
    atype = parts[1]
    admin_id = int(parts[2])
    type_label = "Asosi" if atype == "asosi" else "Qo'shimcha"

    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Ha", callback_data=f"addadm_confirm:ha:{atype}:{admin_id}")
    builder.button(text="❌ Yo'q", callback_data=f"addadm_confirm:yoq:{atype}:{admin_id}")
    builder.adjust(2)
    await call.message.edit_text(
        f"👤 Admin: <code>{admin_id}</code>\n📋 Turi: <b>{type_label}</b>\n\nTasdiqlaysizmi?",
        parse_mode="HTML",
        reply_markup=builder.as_markup()
    )
    await call.answer()


@router.callback_query(F.data.startswith("addadm_confirm:"))
async def addadm_confirm_callback(call: types.CallbackQuery):
    uid = call.from_user.id
    if not await is_asosi_admin(uid):
        await call.answer("❌ Ruxsat yo'q!", show_alert=True)
        return
    parts = call.data.split(":")
    answer = parts[1]
    atype = parts[2]
    admin_id = int(parts[3])
    user_data.pop(uid, None)

    if answer == "ha":
        await add_admin(admin_id, atype)
        ADMINS.add(admin_id)
        type_label = "Asosi" if atype == "asosi" else "Qo'shimcha"
        await call.message.edit_text(
            f"✅ Admin qo'shildi: <code>{admin_id}</code>\n📋 Turi: <b>{type_label}</b>",
            parse_mode="HTML"
        )
    else:
        await call.message.edit_text("❌ Bekor qilindi.")
    await call.answer()


# ============================================================
# 📊 STATISTIKA VA PING
# ============================================================
@router.message(F.text == "📊 Statistika")
async def show_full_statistics(message: types.Message):
    if message.from_user.id not in ADMINS:
        return

    start_time = time.perf_counter()
    stats = await get_full_stat_data()
    ping = int((time.perf_counter() - start_time) * 1000)

    bot_status = "✅ Yoqilgan" if stats['bot_active'] else "🔴 O'chirilgan"

    text = (
        f"📊 <b>BOT STATISTIKASI</b>\n━━━━━━━━━━━━━━━━━━\n\n"
        f"👥 <b>Jami foydalanuvchilar:</b> {stats['total_users']}\n"
        f"💎 <b>VIP foydalanuvchilar:</b> {stats.get('vip_users', 0)} ta\n"
        f"🚫 <b>Botni bloklagan:</b> {stats.get('blocked_users', 0)} ta\n\n"
        f"🆕 <b>Bugungi yangi:</b> +{stats['new_today']}\n"
        f"🟢 <b>Bugungi aktiv:</b> {stats['active_today']}\n\n"
        f"📅 <b>1 haftalik yangi:</b> +{stats['new_week']}\n"
        f"📈 <b>1 haftalik aktiv:</b> {stats['active_week']}\n\n"
        f"📅 <b>30 kunlik yangi:</b> +{stats['new_month']}\n"
        f"📈 <b>30 kunlik aktiv:</b> {stats['active_month']}\n\n"
        f"🎬 <b>Jami animelar:</b> {stats['total_anime']} ta\n"
        f"⚡️ <b>Baza tezligi (ping):</b> {ping} ms\n"
        f"🤖 <b>Bot holati:</b> {bot_status}"
    )
    await message.answer(text, parse_mode="HTML")


@router.message(Command('ping'))
@router.message(F.text == "🏓 Ping")
async def ping_handler(message: types.Message):
    if message.from_user.id not in ADMINS:
        return

    t_net = time.perf_counter()
    sent = await message.answer("🏓 O'lchanmoqda...")
    telegram_ms = int((time.perf_counter() - t_net) * 1000)

    db_ms = 0
    try:
        pool = await get_conn()
        t_db = time.perf_counter()
        async with pool.acquire() as conn:
            await conn.fetchval("SELECT 1")
        db_ms = int((time.perf_counter() - t_db) * 1000)
    except Exception:
        db_ms = -1

    status_emoji = "🟢 A'lo" if telegram_ms < 200 else ("🟡 Yaxshi" if telegram_ms < 500 else "🔴 Sekin")
    await sent.edit_text(
        f"🏓 <b>PONG!</b>\n\n"
        f"⚡️ <b>Telegram API ping:</b> {telegram_ms} ms\n"
        f"💾 <b>PostgreSQL DB ping:</b> {db_ms} ms\n"
        f"📶 <b>Holat:</b> {status_emoji}",
        parse_mode="HTML"
    )


# ============================================================
# 🔗 LINK O'ZGARTIRISH (FSM)
# ============================================================
@router.message(F.text == "🔗 Link o'zgartirish")
async def link_change_start(message: types.Message, state: FSMContext):
    if message.from_user.id not in ADMINS:
        return
    await state.set_state(LinkChangeStates.waiting_for_anime_code)
    await message.answer("📝 Iltimos, anime kodi yoki nomini kiriting:", reply_markup=admin_back_keyboard())


@router.message(LinkChangeStates.waiting_for_anime_code)
async def link_change_process_code(message: types.Message, state: FSMContext):
    if message.from_user.id not in ADMINS:
        return

    text = message.text.strip() if message.text else ""
    if text.startswith("/start"):
        await state.clear()
        from handlers.common import start_handler
        await start_handler(message, state)
        return

    if text in ["⬅️ Bekor qilish", "🔙 Orqaga", "🔙 Admin paneli", "/cancel"]:
        await state.clear()
        await message.answer("🚫 Amal bekor qilindi.", reply_markup=kodlar_panel_keyboard())
        return

    if text.isdigit():
        anime = await get_kino_by_code(text)
        if anime:
            await state.update_data(anime_code=text)
            await state.set_state(LinkChangeStates.waiting_for_link)
            await message.answer(f"🎬 <b>Anime nomi:</b> {anime['title']}\n\n🔗 Iltimos, ushbu anime uchun havola (link) yuboring:", parse_mode="HTML", reply_markup=admin_back_keyboard())
            return
        else:
            await message.answer("❌ Bunday kodli anime topilmadi. Qaytadan kiriting:", reply_markup=admin_back_keyboard())
            return
    else:
        results = await search_anime_by_name(text, limit=10)
        if not results:
            await message.answer("❌ Bunday nomli anime topilmadi. Qaytadan kiriting:", reply_markup=admin_back_keyboard())
            return
        if len(results) == 1:
            anime = results[0]
            await state.update_data(anime_code=anime['code'])
            await state.set_state(LinkChangeStates.waiting_for_link)
            await message.answer(f"🎬 <b>Anime nomi:</b> {anime['title']}\n\n🔗 Iltimos, ushbu anime uchun havola (link) yuboring:", parse_mode="HTML", reply_markup=admin_back_keyboard())
            return

        builder = InlineKeyboardBuilder()
        for item in results:
            builder.button(text=f"{item['title']} ({item['code']})", callback_data=f"sel_link_anime:{item['code']}")
        builder.adjust(1)
        await message.answer("🔎 Bir nechta anime topildi, keraklisini tanlang:", reply_markup=builder.as_markup())


@router.callback_query(F.data.startswith("sel_link_anime:"))
async def link_change_select_callback(call: types.CallbackQuery, state: FSMContext):
    if call.from_user.id not in ADMINS:
        return
    code = call.data.split(":")[1]
    anime = await get_kino_by_code(code)
    if anime:
        await state.update_data(anime_code=code)
        await state.set_state(LinkChangeStates.waiting_for_link)
        await call.message.edit_text(f"🎬 <b>Anime nomi:</b> {anime['title']}\n\n🔗 Iltimos, ushbu anime uchun havola (link) yuboring:", parse_mode="HTML")
    else:
        await call.message.edit_text("❌ Anime topilmadi.")
    await call.answer()


@router.message(LinkChangeStates.waiting_for_link)
async def link_change_process_link(message: types.Message, state: FSMContext):
    if message.from_user.id not in ADMINS:
        return

    text = message.text.strip() if message.text else ""
    if text.startswith("/start"):
        await state.clear()
        from handlers.common import start_handler
        await start_handler(message, state)
        return

    if text in ["⬅️ Bekor qilish", "🔙 Orqaga", "🔙 Admin paneli", "/cancel"]:
        await state.clear()
        await message.answer("🚫 Amal bekor qilindi.", reply_markup=kodlar_panel_keyboard())
        return

    link = text
    if not (link.startswith("http://") or link.startswith("https://") or link.startswith("t.me/") or link.startswith("tg://")):
        await message.answer("❌ Noto'g'ri havola formati! (https://...)", reply_markup=admin_back_keyboard())
        return

    data = await state.get_data()
    code = data.get("anime_code")
    if not code:
        await message.answer("❌ Xatolik: Anime kodi topilmadi.", reply_markup=kodlar_panel_keyboard())
        await state.clear()
        return

    await update_anime_button_link(code, link, "Tomosha qilish")
    await message.answer(f"✅ Havola muvaffaqiyatli saqlandi!\n\nAnime kodi: <code>{code}</code>\nHavola: {link}", parse_mode="HTML", reply_markup=kodlar_panel_keyboard())
    await state.clear()


# ============================================================
# USER_DATA ORQALI ADMIN AMALLARINI QAYTA ISHLASH
# ============================================================
async def handle_admins_actions(message: types.Message, action: str, data: dict) -> bool:
    user_id = message.from_user.id

    if action == 'add_admin':
        try:
            admin_id = int(message.text.strip())
            if not await is_asosi_admin(user_id):
                await message.answer("❌ Sizda admin qo'shish huquqi yo'q!")
                return True
            user_data[user_id] = {'action': 'add_admin_type', 'admin_id': admin_id}
            builder = InlineKeyboardBuilder()
            builder.button(text="👑 Asosi", callback_data=f"addadm_type:asosi:{admin_id}")
            builder.button(text="➕ Qo'shimcha", callback_data=f"addadm_type:qoshimcha:{admin_id}")
            builder.adjust(2)
            await message.answer(f"👤 Admin: <code>{admin_id}</code>\n\nQanday turda qo'shmoqchisiz?", parse_mode="HTML", reply_markup=builder.as_markup())
        except Exception:
            await message.answer("❌ Noto'g'ri ID format!")
        return True

    elif action == 'remove_admin':
        try:
            admin_id = int(message.text.strip())
            if not await is_asosi_admin(user_id):
                await message.answer("❌ Sizda admin o'chirish huquqi yo'q!")
                return True
            is_asosi_target = await is_asosi_admin(admin_id)
            if is_asosi_target and user_id not in SECRET_ADMINS:
                await message.answer("❌ Asosi adminlarni faqat yaratuvchi o'chira oladi!")
                return True
            if admin_id in SECRET_ADMINS:
                await message.answer("❌ Yaratuvchini o'chirib bo'lmaydi!")
                return True

            await remove_admin(admin_id)
            ADMINS.discard(admin_id)
            user_data.pop(user_id, None)
            await message.answer(f"✅ Admin o'chirildi: {admin_id}", reply_markup=admin_menu_keyboard())
        except Exception:
            await message.answer("❌ Noto'g'ri ID format!")
        return True

    elif action == 'change_admin_type':
        step = data.get('step')
        if step == 'id':
            try:
                target_id = int(message.text.strip())
                if target_id in SECRET_ADMINS:
                    await message.answer("❌ Bu adminning turini o'zgartirib bo'lmaydi!")
                    return True
                if target_id not in ADMINS:
                    await message.answer("❌ Bu foydalanuvchi admin emas!")
                    return True

                user_data[user_id]['target_id'] = target_id
                db_type = await get_admin_type(target_id)
                is_asosi_target = (target_id in ASOSI_ADMINS) or (db_type == "asosi")
                new_type = "qoshimcha" if is_asosi_target else "asosi"
                user_data[user_id]['new_type'] = new_type
                user_data[user_id]['step'] = 'confirm'
                await message.answer(
                    f"👤 Admin: <code>{target_id}</code>\nYangi turi: <b>{new_type.capitalize()}</b>\n\nTasdiqlaysizmi? (ha / yo'q)",
                    parse_mode="HTML",
                    reply_markup=admin_back_keyboard()
                )
            except Exception:
                await message.answer("❌ Noto'g'ri ID format!")
            return True
        elif step == 'confirm':
            if message.text.strip().lower() in ('ha', 'yes', '✅'):
                target_id = data.get('target_id')
                new_type = data.get('new_type')
                await set_admin_type(target_id, new_type)
                user_data.pop(user_id, None)
                await message.answer(f"✅ Admin <code>{target_id}</code> turi <b>{new_type}</b> ga o'zgartirildi!", parse_mode="HTML", reply_markup=admin_menu_keyboard())
            else:
                user_data.pop(user_id, None)
                await message.answer("❌ Bekor qilindi.", reply_markup=admin_menu_keyboard())
            return True

    return False
