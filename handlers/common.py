# -*- coding: utf-8 -*-
"""
handlers/common.py
Umumiy asosiy ishlovchilar (Common Handlers):
- /start komandasi va chuqur havolalar (deep links: code, vip, nav_, _q)
- /cancel va '⬅️ Bekor qilish' universal to'xtatish
- '🔙 Orqaga', '🔙 Admin paneli', '👤 Foydalanuvchi paneli' navigatsiyalari
- 'checksub:' obunani tekshirish callback-i
- 'watch_step2:' 2-bosqichli homiylarni tekshirish tizimi
- Qismlarni tanlash, yuklab olish va xabarni o'chirish callback-lari
- Umumiy matnli xabarlarni yo'naltirish (user_data va avto-qidiruv)
"""

import asyncio
import logging
import json
import html
from aiogram import Router, F, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from aiogram.types import InlineKeyboardButton

from config import ADMINS, SECRET_ADMINS, BOT_USERNAME, user_data, is_admin
from loader import bot
from keyboards.user_kb import (
    user_panel_keyboard,
    anime_search_menu_keyboard,
    anime_parts_selector_keyboard
)
from keyboards.admin_kb import (
    admin_panel_keyboard,
    bot_panel_keyboard,
    kodlar_panel_keyboard,
    vip_management_keyboard,
    admin_menu_keyboard,
    admin_broadcast_menu_keyboard
)
from database import (
    add_user,
    set_user_blocked,
    get_kino_by_code,
    increment_stat,
    is_user_vip,
    is_user_banned,
    get_bot_active
)
from utils.subscription import (
    get_unsubscribed_channels,
    make_unsubscribed_markup,
    mark_user_subscribed,
    get_channel_btn_text
)
from utils.post_sender import (
    send_reklama_post,
    send_anime_parts,
    get_forward_settings
)
from handlers.user_handlers.anime_search import (
    anime_search_menu,
    process_search_by_code,
    process_search_by_name,
    process_anime_info_search,
    process_auto_search
)
from handlers.user_handlers.profile import (
    show_profile,
    process_submit_reklama,
    process_contact_admin
)
from handlers.user_handlers.vip_purchase import (
    buy_vip_menu,
    process_payment_upload
)

logger = logging.getLogger(__name__)
router = Router()


# ============================================================
# /start KOMANDASI VA DEEP LINKLAR
# ============================================================
@router.message(Command('start'))
async def start_handler(message: types.Message, state: FSMContext):
    """/start komandasi va parametrli kirishlarni boshqarish"""
    await state.clear()
    uid = message.from_user.id

    if await is_user_banned(uid):
        await message.answer("⛔️ Siz ban qilingan foydalanuvchisiz.")
        return

    bot_active = await get_bot_active()
    if not bot_active and uid not in ADMINS:
        await message.answer("🚫 Bot hozirda vaqtincha to'xtatilgan.")
        return

    # Foydalanuvchini bazada yangilash / ro'yxatga olish
    await asyncio.gather(
        add_user(uid, message.from_user.full_name, message.from_user.username),
        set_user_blocked(uid, False),
    )

    args = (message.text.split(maxsplit=1)[1] if message.text and len(message.text.split()) > 1 else "").strip()

    # 1. ?start=vip — VIP xarid menyusi
    if args == "vip":
        await buy_vip_menu(message)
        return

    # 2. ?start=nav_KOD_BET — qismlar sahifasi
    if args.startswith("nav_"):
        parts = args.split("_")
        if len(parts) == 3:
            nav_code = parts[1]
            nav_page = int(parts[2]) if parts[2].isdigit() else 1
            kino = await get_kino_by_code(nav_code)
            if kino:
                total_parts = kino.get('post_count', 0)
                kb = anime_parts_selector_keyboard(nav_code, total_parts, page=nav_page)
                await message.answer(f"📂 {kino.get('title', '')} — {nav_page}-bet:", reply_markup=kb)
            else:
                await message.answer("❌ Anime topilmadi.")
        return

    # 3. ?start=CODE_qPART — bitta aniq qismni yuborish
    if '_q' in args:
        arg_parts = args.split('_q', 1)
        code = arg_parts[0]
        qism_num_str = arg_parts[1]
        if code.isdigit() and qism_num_str.isdigit():
            qism_num = int(qism_num_str)
            await increment_stat(code, "init")
            await increment_stat(code, "searched")

            unsubscribed = await get_unsubscribed_channels(uid)
            if unsubscribed:
                markup = await make_unsubscribed_markup(uid, args, unsubscribed=unsubscribed)
                await message.answer("❗ Animeni olishdan oldin quyidagi kanal(lar)ga obuna bo'ling:", reply_markup=markup)
                return

            kino = await get_kino_by_code(code)
            if not kino:
                await message.answer("❌ Kod topilmadi.")
                return

            if kino.get('anime_type') == 'vip' and uid not in ADMINS:
                if not await is_user_vip(uid):
                    vip_builder = InlineKeyboardBuilder()
                    vip_builder.button(text="💎 VIP olish", callback_data="open_vip_menu")
                    await message.answer(
                        f"🔒 <b>Ushbu anime VIP anime sifatida tanlangan!</b>\n\n"
                        f"Shu animeni ko'rish uchun VIP sotib oling.\nPastdagi tugmani bosing:",
                        parse_mode="HTML",
                        reply_markup=vip_builder.as_markup()
                    )
                    return

            parts_list = kino.get('parts_file_ids') or []
            if isinstance(parts_list, str):
                try:
                    parts_list = json.loads(parts_list)
                except Exception:
                    parts_list = [parts_list]

            if qism_num < 1 or qism_num > len(parts_list):
                await message.answer(f"❌ {qism_num}-qism topilmadi.")
                return

            f_id = parts_list[qism_num - 1]
            title = kino.get('title', "Noma'lum")
            p_status = await get_forward_settings(uid, kino.get('forward_enabled', True), kino.get('anime_type', 'oddiy'))
            caption = f"📂 <b>{html.escape(title)} [{qism_num}-qism]</b>"

            try:
                await bot.send_video(uid, f_id, caption=caption, parse_mode="HTML", protect_content=p_status)
            except Exception:
                try:
                    await bot.send_document(uid, f_id, caption=caption, parse_mode="HTML", protect_content=p_status)
                except Exception:
                    await message.answer("❌ Faylni yuborishda xatolik.")
                    return

            full_url = f"https://t.me/{BOT_USERNAME}?start={code}"
            yuklap_btn = InlineKeyboardBuilder()
            yuklap_btn.button(text="📥 Qolgan qismlarni ko'rish", url=full_url)
            await bot.send_message(
                uid,
                "Qolgan hamma qismni ko'rish uchun 👇\nPastdagi tugmani bosing",
                reply_markup=yuklap_btn.as_markup()
            )
            return

    # 4. ?start=CODE — kod orqali to'g'ridan-to'g'ri animeni izlash
    if args and args.isdigit():
        code = args
        await increment_stat(code, "init")
        await increment_stat(code, "searched")

        unsubscribed = await get_unsubscribed_channels(uid)
        if unsubscribed:
            markup = await make_unsubscribed_markup(uid, code, unsubscribed=unsubscribed)
            await message.answer("❗ Animeni olishdan oldin quyidagi kanal(lar)ga obuna bo'ling:", reply_markup=markup)
        else:
            await send_reklama_post(uid, code)
        return

    # 5. Standart /start: obunani tekshirish
    unsubscribed = await get_unsubscribed_channels(uid)
    if unsubscribed:
        markup = await make_unsubscribed_markup(uid, "start", unsubscribed=unsubscribed)
        await message.answer("❗ Botdan foydalanishdan oldin quyidagi kanal(lar)ga obuna bo'ling:", reply_markup=markup)
        return

    # Admin menyusi
    if uid in ADMINS:
        await message.answer(
            f"👑 <b>Xush kelibsiz, Ho'jayin {html.escape(message.from_user.first_name)}!</b>\n\nBugun nima qilamiz?",
            reply_markup=admin_panel_keyboard(),
            parse_mode="HTML"
        )
        return

    # Oddiy yoki VIP foydalanuvchi menyusi
    is_vip = await is_user_vip(uid)
    if is_vip:
        welcome_text = (
            "━━━━━━━━━━━━━━━━━━━━\n"
            "💎 <b>Assalomu alaykum!</b> 💎\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            f"⭐ <b>{html.escape(message.from_user.first_name)}</b>, VIP foydalanuvchi!\n\n"
            "🎬 Anime izlash  •  🎞 Barcha animelar\n"
            "📚 Ma'lumotlar  •  🎭 Janrlar\n\n"
            "✨ <i>Barcha imkoniyatlar sizga ochiq!</i>\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "🔥 <b>Anime dunyosiga xush kelibsiz!</b>\n"
            "━━━━━━━━━━━━━━━━━━━━"
        )
        await message.answer(welcome_text, reply_markup=user_panel_keyboard(is_vip=True), parse_mode="HTML")
    else:
        welcome_text = (
            "━━━━━━━━━━━━━━━━━━━━\n"
            "🎭 <b>Assalomu alaykum!</b> 🎭\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            f"👤 <b>{html.escape(message.from_user.first_name)}</b>, xush kelibsiz!\n\n"
            "🎬 Yuzlab anime  •  🔍 Qidirish\n"
            "📚 Ma'lumotlar  •  🎭 Janrlar\n\n"
            "✨ <i>O'zingizga yoqqan animeni toping!</i>\n\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "🔥 <b>Anime dunyosiga xush kelibsiz!</b>\n"
            "━━━━━━━━━━━━━━━━━━━━"
        )
        await message.answer(welcome_text, reply_markup=user_panel_keyboard(is_vip=False), parse_mode="HTML")


# ============================================================
# CANCEL VA BEKOR QILISH
# ============================================================
@router.message(Command('cancel'))
@router.message(F.text == "⬅️ Bekor qilish")
async def cancel_handler(message: types.Message, state: FSMContext):
    """Amaldagi jarayonni bekor qilish va tegishli panelga qaytish (1 qadam orqaga)"""
    await state.clear()
    uid = message.from_user.id
    data = user_data.get(uid, {})
    action = data.get('action', '')
    user_data.pop(uid, None)

    if await is_admin(uid):
        if action in ['delete_code', 'edit_code_select', 'view_stat', 'edit_post', 'edit_code_menu', 'edit_code_name', 'add_part', 'delete_part', 'delete_part_code', 'delete_part_num', 'edit_title_name', 'edit_title_code']:
            await message.answer("🚫 Amal bekor qilindi.", reply_markup=kodlar_panel_keyboard())
        elif action in ['admin_give_vip', 'admin_remove_vip', 'update_card', 'admin_add_balance', 'admin_remove_balance', 'update_vip_price', 'approve_payment_amount', 'admin_view_profile']:
            await message.answer("🚫 Amal bekor qilindi.", reply_markup=vip_management_keyboard())
        elif action in ['add_admin', 'remove_admin', 'change_admin_type', 'add_admin_type']:
            await message.answer("🚫 Amal bekor qilindi.", reply_markup=admin_menu_keyboard())
        elif action in ['broadcast_single_id', 'broadcast_choose_mode', 'broadcast_text_input', 'broadcast_post_input', 'broadcast_single_message', 'broadcast_link_input', 'broadcast_post_code_input']:
            await message.answer("🚫 Amal bekor qilindi.", reply_markup=admin_broadcast_menu_keyboard())
        elif action in ['upload_db', 'add_users', 'anime_status_code']:
            await message.answer("🚫 Amal bekor qilindi.", reply_markup=bot_panel_keyboard(is_secret=(uid in SECRET_ADMINS)))
        else:
            await message.answer("🚫 Amal bekor qilindi.", reply_markup=admin_panel_keyboard())
    else:
        if action in ['search_by_name', 'search_by_code', 'anime_info_search']:
            await message.answer("🔍 Anime izlash menyusi:", reply_markup=anime_search_menu_keyboard())
        elif action == 'payment_upload':
            await show_profile(message)
        else:
            is_vip = await is_user_vip(uid)
            await message.answer("🚫 Amal bekor qilindi.", reply_markup=user_panel_keyboard(is_vip=is_vip))


# ============================================================
# ORQAGA VA PANELLARARO O'TISH
# ============================================================
@router.message(F.text == "🔙 Orqaga")
async def back_to_user_panel(message: types.Message, state: FSMContext):
    """Foydalanuvchi paneli ichidagi '🔙 Orqaga' tugmasi (1 qadam orqaga)"""
    await state.clear()
    uid = message.from_user.id
    data = user_data.get(uid, {})
    current_action = data.get('action')

    if current_action in ['search_by_name', 'search_by_code', 'anime_info_search']:
        user_data.pop(uid, None)
        await message.answer("🔍 Anime izlash menyusi:", reply_markup=anime_search_menu_keyboard())
        return

    if current_action == 'payment_upload':
        user_data.pop(uid, None)
        await show_profile(message)
        return

    if await is_admin(uid):
        if current_action in ['delete_code', 'edit_code_select', 'view_stat', 'edit_post', 'edit_code_menu', 'edit_code_name', 'add_part', 'delete_part', 'delete_part_code', 'delete_part_num', 'edit_title_name', 'edit_title_code']:
            user_data.pop(uid, None)
            await message.answer("🚫 Amal bekor qilindi.", reply_markup=kodlar_panel_keyboard())
            return
        elif current_action in ['admin_give_vip', 'admin_remove_vip', 'update_card', 'admin_add_balance', 'admin_remove_balance', 'update_vip_price', 'approve_payment_amount', 'admin_view_profile']:
            user_data.pop(uid, None)
            await message.answer("🚫 Amal bekor qilindi.", reply_markup=vip_management_keyboard())
            return
        elif current_action in ['add_admin', 'remove_admin', 'change_admin_type', 'add_admin_type']:
            user_data.pop(uid, None)
            await message.answer("🚫 Amal bekor qilindi.", reply_markup=admin_menu_keyboard())
            return
        elif current_action in ['broadcast_single_id', 'broadcast_choose_mode', 'broadcast_text_input', 'broadcast_post_input', 'broadcast_single_message', 'broadcast_link_input', 'broadcast_post_code_input']:
            user_data.pop(uid, None)
            await message.answer("🚫 Amal bekor qilindi.", reply_markup=admin_broadcast_menu_keyboard())
            return
        elif current_action in ['upload_db', 'add_users', 'anime_status_code']:
            user_data.pop(uid, None)
            await message.answer("🤖 <b>Bot paneli:</b>", parse_mode="HTML", reply_markup=bot_panel_keyboard(is_secret=(uid in SECRET_ADMINS)))
            return

    user_data.pop(uid, None)
    is_adm = await is_admin(uid)
    is_vip = await is_user_vip(uid)
    await message.answer("👤 Foydalanuvchi paneli:", reply_markup=user_panel_keyboard(is_admin=is_adm, is_vip=is_vip))


@router.message(F.text == "🔙 Admin paneli")
async def back_to_admin_panel(message: types.Message, state: FSMContext):
    """Admin paneli ichidagi '🔙 Admin paneli' tugmasi"""
    await state.clear()
    if not await is_admin(message.from_user.id):
        return

    user_data.pop(message.from_user.id, None)
    await message.answer("👑 Admin paneli:", reply_markup=admin_panel_keyboard())


@router.message(F.text == "🔙 Bot paneli")
async def back_to_bot_panel(message: types.Message, state: FSMContext):
    """'🔙 Bot paneli' tugmasi"""
    await state.clear()
    if message.from_user.id not in ADMINS:
        return

    user_data.pop(message.from_user.id, None)
    is_secret = message.from_user.id in SECRET_ADMINS
    await message.answer("🤖 <b>Bot paneli sozlamalari:</b>", parse_mode="HTML", reply_markup=bot_panel_keyboard(is_secret=is_secret))


@router.message(F.text == "👤 Foydalanuvchi paneli")
async def switch_to_user_panel(message: types.Message, state: FSMContext):
    """Admin uchun foydalanuvchi ko'rinishiga o'tish tugmasi"""
    await state.clear()
    user_data.pop(message.from_user.id, None)
    is_vip = await is_user_vip(message.from_user.id)
    await message.answer("👤 Foydalanuvchi paneli:", reply_markup=user_panel_keyboard(is_admin=True, is_vip=is_vip))


# ============================================================
# 2-BOSQICHLI DEMEUSHI TEKSHIRISH (WATCH_STEP2)
# ============================================================
@router.callback_query(F.data.startswith("watch_step2:"))
async def watch_step2_handler(call: types.CallbackQuery):
    """
    2-bosqichli tekshiruv:
    1-postdagi tugma bosilganda homiy kanallarni tekshiradi.
    Agar obuna bo'lmasa -> homiy kanallarni ko'rsatadi (step2_CODE).
    Agar to'liq obuna bo'lsa -> 2-postni yuboradi (haqiqiy silka bilan).
    """
    await call.answer()
    code = call.data.split(":")[1]
    unsubscribed = await get_unsubscribed_channels(call.from_user.id, force_check=True, ignore_admin=True)

    if unsubscribed:
        markup = await make_unsubscribed_markup(call.from_user.id, f"step2_{code}", unsubscribed=unsubscribed)
        await call.message.answer("❗ Animeni olishdan oldin quyidagi kanal(lar)ga obuna bo'ling:", reply_markup=markup)
        return

    await send_reklama_post(call.from_user.id, code, is_step2=True)


# ============================================================
# OBUNANI TEKSHIRISH CALLBACK'I (CHECKSUB:)
# ============================================================
@router.callback_query(F.data.startswith("checksub:"))
async def check_subscription_callback(call: types.CallbackQuery):
    """'✅ Tekshirish' tugmasi bosilganda kanallarni qayta tekshirish"""
    bot_active = await get_bot_active()
    if not bot_active and call.from_user.id not in ADMINS:
        await call.answer("🚫 Bot vaqtincha to'xtatilgan.", show_alert=True)
        return

    code = call.data.split(":")[1]
    is_step2_req = code.startswith("step2_")
    unsubscribed_channels = await get_unsubscribed_channels(call.from_user.id, force_check=True, ignore_admin=is_step2_req)

    if unsubscribed_channels:
        builder = InlineKeyboardBuilder()
        for channel_id, channel_link in unsubscribed_channels:
            btn_text = get_channel_btn_text(channel_id)
            builder.button(text=btn_text, url=channel_link)

        builder.adjust(1)
        builder.row(InlineKeyboardButton(text="✅ Yana tekshirish", callback_data=f"checksub:{code}"))

        try:
            await call.message.edit_text(
                "❗ Hali ham obuna bo'lmagan yoki so'rov yuborilmagan kanal(lar):",
                reply_markup=builder.as_markup()
            )
        except Exception:
            pass

        await call.answer(
            "🔄 Tekshirildi. Ro'yxatdagi kanallarga so'rov yuboring va qaytadan tekshiring.",
            show_alert=True,
            cache_time=1
        )
    else:
        mark_user_subscribed(call.from_user.id)
        try:
            await call.message.delete()
        except Exception:
            pass

        if code == "start":
            await call.answer("✅ Obuna tasdiqlandi! Botga xush kelibsiz!")
            is_vip = await is_user_vip(call.from_user.id)
            welcome_text = "🔥 <b>Anime dunyosiga xush kelibsiz!</b>"
            if call.from_user.id in ADMINS:
                await call.message.answer(welcome_text, reply_markup=admin_panel_keyboard(), parse_mode="HTML")
            else:
                await call.message.answer(welcome_text, reply_markup=user_panel_keyboard(is_vip=is_vip), parse_mode="HTML")

        elif is_step2_req:
            actual_code = code.replace("step2_", "")
            await send_reklama_post(call.from_user.id, actual_code, is_step2=True)
            await increment_stat(actual_code, "searched")
            await call.answer("✅ Obuna tasdiqlandi!")
        elif code == "search_menu":
            await call.answer("✅ Obuna tasdiqlandi!")
            await call.message.answer("🔍 Anime izlash menyusi:", reply_markup=anime_search_menu_keyboard())
        else:
            kino = await get_kino_by_code(code)
            if kino and kino.get('button_url'):
                await send_reklama_post(call.from_user.id, code, is_step2=True)
            else:
                await send_reklama_post(call.from_user.id, code)
            await increment_stat(code, "searched")
            await call.answer("✅ Obuna tasdiqlandi! Anime yuborilmoqda...")


# ============================================================
# SERIYALARNI KORSATISH VA YUKLASH CALLBACKLARI
# ============================================================
@router.callback_query(F.data.startswith('select_part:'))
async def send_part_with_buttons(callback_query: types.CallbackQuery):
    """Tanlangan anime qismini foydalanuvchiga yuborish"""
    await callback_query.answer()
    c_data = callback_query.data.split(":")
    a_code = c_data[1]
    p_idx = int(c_data[2])

    kino = await get_kino_by_code(a_code)
    if not kino:
        await callback_query.bot.send_message(callback_query.from_user.id, "❌ Ma'lumot topilmadi!")
        return

    parts_list = kino.get('parts_file_ids') or kino.get('file_ids', [])
    if isinstance(parts_list, str):
        try:
            parts_list = json.loads(parts_list)
        except Exception:
            parts_list = [parts_list]

    if p_idx < 1 or p_idx > len(parts_list):
        await callback_query.bot.send_message(callback_query.from_user.id, "❌ Qism topilmadi!")
        return

    f_id = parts_list[p_idx - 1]
    title = kino.get('title', "Noma'lum")
    bot_user = await callback_query.bot.get_me()
    caption_text = f"📂 <b>{title} [{p_idx}-qism]</b>\n\n🤖 @{bot_user.username}"

    current_page = (p_idx - 1) // 50 + 1
    markup = anime_parts_selector_keyboard(a_code, len(parts_list), page=current_page, current_part=p_idx)

    user_id = callback_query.from_user.id
    p_status = await get_forward_settings(user_id, kino.get('forward_enabled', True), kino.get('anime_type', 'oddiy'))

    try:
        await callback_query.message.answer_video(
            video=f_id,
            caption=caption_text,
            parse_mode="HTML",
            reply_markup=markup,
            protect_content=p_status
        )
    except Exception:
        try:
            await callback_query.message.answer_document(
                document=f_id,
                caption=caption_text,
                parse_mode="HTML",
                reply_markup=markup,
                protect_content=p_status
            )
        except Exception:
            await callback_query.bot.send_message(user_id, "❌ Qism yuborishda xatolik. Qayta urinib ko'ring.")


@router.callback_query(F.data.startswith("nav_anime:") | F.data.startswith("nav_part:"))
async def navigate_anime_pages(call: types.CallbackQuery):
    """Qismlar ro'yxatida sahifalarni almashtirish"""
    await call.answer()
    parts = call.data.split(":")
    code = parts[1]
    page = int(parts[2])

    kino = await get_kino_by_code(code)
    if not kino:
        return

    total_parts = kino.get('post_count', 0)
    kb = anime_parts_selector_keyboard(code, total_parts, page=page)
    try:
        await call.message.edit_reply_markup(reply_markup=kb)
    except Exception:
        pass


@router.callback_query(F.data.startswith("batch_down:"))
async def download_batch_handler(call: types.CallbackQuery):
    """Sahifadagi barcha qismlarni birdaniga yuborish"""
    parts_data = call.data.split(":")
    code = parts_data[1]
    page = int(parts_data[2])

    kino = await get_kino_by_code(code)
    if not kino:
        await call.answer("❌ Anime topilmadi.", show_alert=True)
        return

    parts = kino.get('parts_file_ids', [])
    if isinstance(parts, str):
        try:
            parts = json.loads(parts)
        except Exception:
            parts = [parts]

    limit = 50
    start_index = (page - 1) * limit
    end_index = min(start_index + limit, len(parts))
    batch = parts[start_index:end_index]

    if not batch:
        await call.answer("❌ Bu sahifada qismlar yo'q.", show_alert=True)
        return

    await call.answer("📥 Yuklash boshlandi...")
    p_status = await get_forward_settings(call.from_user.id, kino.get('forward_enabled', True), kino.get('anime_type', 'oddiy'))
    title = kino.get('title', "Noma'lum")

    for idx, f_id in enumerate(batch, start=start_index + 1):
        caption = f"📂 <b>{title} [{idx}-qism]</b>"
        try:
            await bot.send_video(call.from_user.id, f_id, caption=caption, parse_mode="HTML", protect_content=p_status)
            await asyncio.sleep(0.2)
        except Exception:
            try:
                await bot.send_document(call.from_user.id, f_id, caption=caption, parse_mode="HTML", protect_content=p_status)
                await asyncio.sleep(0.2)
            except Exception:
                pass


@router.callback_query(F.data.startswith('download_all:'))
async def process_download_all(callback_query: types.CallbackQuery):
    """Barcha qismlarni to'liq yuklab berish"""
    anime_code = callback_query.data.split(":")[1]
    await callback_query.answer("🚀 Yuklash boshlandi...")
    await send_anime_parts(callback_query.from_user.id, anime_code)


@router.callback_query(F.data == "delete_msg")
async def delete_message_handler(call: types.CallbackQuery):
    """Xabarni o'chirish"""
    try:
        await call.message.delete()
    except Exception:
        await call.answer("O'chirib bo'lmadi!", show_alert=True)


# ============================================================
# MATNLARNI VA STATIK HARAKATLARNI QABUL QILUVCHI ASOSIY HANDLER
# ============================================================
@router.message()
async def common_message_fallback(message: types.Message):
    """
    user_data bo'yicha amallarni yoki avto-izlashni qayta ishlaydi.
    Admin amallari bo'lsa ularni o'z joyiga uzatadi.
    """
    user_id = message.from_user.id
    data = user_data.get(user_id, {})
    action = data.get('action')

    # Foydalanuvchi amallari
    if action == 'search_by_code':
        await process_search_by_code(message)
        return
    elif action == 'search_by_name':
        await process_search_by_name(message)
        return
    elif action == 'anime_info_search':
        await process_anime_info_search(message)
        return
    elif action == 'payment_upload':
        await process_payment_upload(message)
        return
    elif action == 'submit_reklama':
        await process_submit_reklama(message)
        return
    elif action == 'contact_admin':
        await process_contact_admin(message)
        return

    # Admin amallari: admin_handlers moduli orqali bajariladi
    from handlers.admin_handlers import handle_admin_action
    if action and await handle_admin_action(message, action, data):
        return

    # Agar hech qanday harakat bo'lmasa — avto-izlashni tekshiramiz
    handled = await process_auto_search(message)
    if handled:
        return
