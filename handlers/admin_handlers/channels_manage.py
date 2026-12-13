# -*- coding: utf-8 -*-
"""
handlers/admin_handlers/channels_manage.py
Kanallarni boshqarish va postlarni kanallarga joylash moduli:
- 📡 Kanal boshqaruvi (Majburiy obuna, Asosiy kanallar, Instagram/Qo'shimcha)
- Kanallarni qo'shish, o'chirish va ro'yxatini ko'rish
- 📤 Post qilish (Anime posterini tanlangan yoki barcha asosiy kanallarga joylash)
- 🎬 Qism post qilish (Alohida seriyani matni bilan kanallarga joylash)
"""

import asyncio
import logging
import json
import html
from aiogram import Router, F, types
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

import config
from config import (
    ADMINS,
    is_admin,
    BOT_USERNAME,
    CHANNELS,
    LINKS,
    CHANNEL_USERNAMES,
    CHANNEL_NAMES,
    MAIN_CHANNELS,
    MAIN_LINKS,
    MAIN_USERNAMES,
    MAIN_CHANNEL_NAMES,
    EXTRA_LINKS,
    user_data,
    load_channels
)
from loader import bot
from keyboards.admin_kb import admin_panel_keyboard, admin_back_keyboard
from database import (
    add_channel_to_db,
    delete_channel_from_db,
    add_extra_link,
    delete_extra_link,
    get_all_extra_links_with_ids,
    get_kino_by_code
)
from utils.subscription import invalidate_subscription_cache
from utils.post_sender import send_channel_post

logger = logging.getLogger(__name__)
router = Router()


# ============================================================
# 📡 KANAL BOSHQARUVI
# ============================================================
@router.message(F.text == "📡 Kanal boshqaruvi")
async def channel_management(message: types.Message):
    if not await is_admin(message.from_user.id):
        return
    builder = InlineKeyboardBuilder()
    builder.button(text="📢 Majburiy obuna", callback_data="channel_type:sub")
    builder.button(text="📌 Asosiy kanallar", callback_data="channel_type:main")
    builder.button(text="🔗 Instagram va boshqalari", callback_data="channel_type:extra")
    builder.adjust(2, 1)
    await message.answer("📡 Kanal boshqaruvi:", reply_markup=builder.as_markup())


@router.callback_query(F.data.startswith("channel_type:"))
async def select_channel_type(callback: types.CallbackQuery):
    if not await is_admin(callback.from_user.id):
        return
    ctype = callback.data.split(":")[1]
    user_data[callback.from_user.id] = {'channel_type': ctype}

    builder = InlineKeyboardBuilder()
    builder.button(text="➕ Qo'shish", callback_data="action:add")
    builder.button(text="📋 Ro'yxat", callback_data="action:list")
    builder.button(text="❌ O'chirish", callback_data="action:delete")
    builder.button(text="🔙 Orqaga", callback_data="action:back_channel_menu")
    builder.adjust(2, 2)

    if ctype == "sub":
        text = "📡 Majburiy obuna kanallari menyusi:"
    elif ctype == "main":
        text = "📌 Asosiy kanallar menyusi:"
    else:
        text = "🔗 Instagram va boshqa havolalar menyusi (Majburiy emas):"

    await callback.message.edit_text(text, reply_markup=builder.as_markup())
    await callback.answer()


@router.callback_query(F.data.startswith("action:"))
async def channel_actions(callback: types.CallbackQuery):
    if not await is_admin(callback.from_user.id):
        return
    action = callback.data.split(":")[1]
    data = user_data.get(callback.from_user.id, {})
    ctype = data.get("channel_type")

    if not ctype and action not in ("back_admin", "back_channel_menu"):
        await callback.answer("❗ Avval kanal turini tanlang.")
        return

    if action == "add":
        if ctype == "extra":
            user_data[callback.from_user.id]['action'] = 'add_extra_name'
            await callback.message.answer(
                "✍️ Havola nomini kiriting:\nMisol: <b>Instagram</b>, <b>YouTube</b> yoki <b>TikTok</b>",
                parse_mode="HTML",
                reply_markup=admin_back_keyboard()
            )
        else:
            user_data[callback.from_user.id]['action'] = 'add_channel'
            user_data[callback.from_user.id]['step'] = 'id'
            await callback.message.answer("🆔 Kanal ID yuboring (masalan: -1001234567890):", reply_markup=admin_back_keyboard())

    elif action == "list":
        await load_channels()
        if ctype == "sub":
            channels = list(zip(config.CHANNELS, config.LINKS, config.CHANNEL_USERNAMES))
            title = "📢 <b>Majburiy obuna kanallari</b>"
            type_label = "Majburiy"
        elif ctype == "main":
            channels = list(zip(config.MAIN_CHANNELS, config.MAIN_LINKS, config.MAIN_USERNAMES))
            title = "📌 <b>Asosiy kanallar</b>"
            type_label = "Asosiy"
        else:
            channels = config.EXTRA_LINKS
            title = "🔗 <b>Qo'shimcha havolalar</b>"
            type_label = "Qo'shimcha"

        if not channels:
            await callback.message.answer("📭 Hali hech narsa yo'q.")
        else:
            text = f"{title}\n{'━' * 25}\n\n"
            if ctype == "extra":
                for i, (name, link) in enumerate(channels, 1):
                    text += f"<b>{i}.</b> 🔗 <b>{html.escape(name)}</b>\n    📎 Silka: {html.escape(link)}\n\n"
            else:
                for i, (cid, link, username) in enumerate(channels, 1):
                    ch_name = ""
                    try:
                        chat = await bot.get_chat(cid)
                        ch_name = chat.title or ""
                    except Exception:
                        pass
                    text += f"<b>{i}.</b> 📢 <b>{html.escape(ch_name) if ch_name else 'Noaniq'}</b>\n"
                    text += f"    📋 Turi: {type_label}\n    🆔 ID: <code>{cid}</code>\n    🔗 Silka: {link}\n"
                    if username:
                        text += f"    👤 Username: @{username}\n"
                    text += "\n"
            text += f"{'━' * 25}\n📊 Jami: <b>{len(channels)}</b> ta"
            await callback.message.answer(text, parse_mode="HTML")

    elif action == "delete":
        await load_channels()
        prefix = ""
        items_to_show = []

        async def _resolve_name(cid):
            try:
                chat = await bot.get_chat(cid)
                if chat.title:
                    return chat.title
            except Exception:
                pass
            return str(cid)

        if ctype == "sub":
            for i, cid in enumerate(config.CHANNELS):
                name = config.CHANNEL_NAMES[i] if i < len(config.CHANNEL_NAMES) and config.CHANNEL_NAMES[i] else await _resolve_name(cid)
                items_to_show.append((cid, name))
            prefix = "del_sub"
        elif ctype == "main":
            for i, cid in enumerate(config.MAIN_CHANNELS):
                name = config.MAIN_CHANNEL_NAMES[i] if i < len(config.MAIN_CHANNEL_NAMES) and config.MAIN_CHANNEL_NAMES[i] else await _resolve_name(cid)
                items_to_show.append((cid, name))
            prefix = "del_main"
        else:
            extra_with_ids = await get_all_extra_links_with_ids()
            items_to_show = [(str(item[0]), item[1]) for item in extra_with_ids]
            prefix = "del_extra"

        if not items_to_show:
            await callback.message.answer("📭 O'chirish uchun hech narsa yo'q.")
            return

        builder = InlineKeyboardBuilder()
        for identifier, name in items_to_show:
            builder.button(text=f"❌ {name}", callback_data=f"{prefix}:{identifier}")
        builder.adjust(1)
        await callback.message.answer("❌ Qaysi kanalni o'chirmoqchisiz?", reply_markup=builder.as_markup())

    elif action == "back_channel_menu":
        user_data.pop(callback.from_user.id, None)
        builder2 = InlineKeyboardBuilder()
        builder2.button(text="📢 Majburiy obuna", callback_data="channel_type:sub")
        builder2.button(text="📌 Asosiy kanallar", callback_data="channel_type:main")
        builder2.button(text="🔗 Instagram va boshqalari", callback_data="channel_type:extra")
        builder2.adjust(2, 1)
        await callback.message.edit_text("📡 Kanal boshqaruvi:", reply_markup=builder2.as_markup())

    elif action == "back_admin":
        user_data.pop(callback.from_user.id, None)
        try:
            await callback.message.delete()
        except Exception:
            pass
        await callback.message.answer("👑 Admin paneli:", reply_markup=admin_panel_keyboard())

    await callback.answer()


@router.callback_query(F.data.startswith(("del_sub:", "del_main:", "del_extra:")))
async def delete_channel_callback(callback: types.CallbackQuery):
    if not await is_admin(callback.from_user.id):
        return
    parts = callback.data.split(":")
    prefix = parts[0]
    identifier = ":".join(parts[1:])

    try:
        if prefix == "del_sub":
            await delete_channel_from_db(int(identifier), "sub")
            await callback.answer("✅ Majburiy obuna kanali o'chirildi!", show_alert=True)
        elif prefix == "del_main":
            await delete_channel_from_db(int(identifier), "main")
            await callback.answer("✅ Asosiy kanal o'chirildi!", show_alert=True)
        elif prefix == "del_extra":
            await delete_extra_link(int(identifier))
            await callback.answer("✅ Qo'shimcha havola o'chirildi!", show_alert=True)

        await load_channels()
        invalidate_subscription_cache()
    except Exception as e:
        logger.error(f"[KANAL O'CHIRISH] {e}")
        await callback.answer("❌ O'chirishda xatolik yuz berdi.", show_alert=True)


# ============================================================
# 📤 POST QILISH (KANALLARGA ANIME YUBORISH)
# ============================================================
async def generate_channel_selection_keyboard(user_id: int, code: str):
    await load_channels()
    data = user_data.get(user_id, {})
    selected = data.get('selected_channels', set())
    builder = InlineKeyboardBuilder()

    for idx, channel_id in enumerate(config.MAIN_CHANNELS):
        name = config.MAIN_USERNAMES[idx] if idx < len(config.MAIN_USERNAMES) else ""
        ch_title = config.MAIN_CHANNEL_NAMES[idx] if idx < len(config.MAIN_CHANNEL_NAMES) else ""
        display_name = f"@{name}" if name else (ch_title if ch_title else f"ID: {channel_id}")
        mark = "✅" if channel_id in selected else "⬜️"
        builder.button(text=f"{mark} {display_name}", callback_data=f"post_toggle_ch:{channel_id}:{code}")

    builder.adjust(1)
    builder.row(InlineKeyboardButton(text="📢 Barchasiga yuborish", callback_data=f"post_send_all:{code}"))
    builder.row(InlineKeyboardButton(text="📤 Tanlanganlarga yuborish", callback_data=f"post_send_selected:{code}"))
    builder.row(InlineKeyboardButton(text="❌ Bekor qilish", callback_data="post_cancel"))
    return builder.as_markup()


@router.message(F.text == "📤 Post qilish")
async def start_post_process(message: types.Message):
    if not await is_admin(message.from_user.id):
        return
    await load_channels()
    if not config.MAIN_CHANNELS:
        await message.answer("❌ Asosiy kanal belgilanmagan!\nAvval \"📡 Kanal boshqaruvi\" -> \"📌 Asosiy kanallar\" bo'limidan asosiy kanal qo'shing.", reply_markup=admin_panel_keyboard())
        return
    user_data[message.from_user.id] = {'action': 'post_to_channel'}
    await message.answer("🔢 Qaysi anime KODini kanalga yubormoqchisiz?\nMasalan: <code>147</code>", parse_mode="HTML", reply_markup=admin_back_keyboard())


@router.callback_query(F.data.startswith("post_"))
async def post_selection_callback(call: types.CallbackQuery):
    user_id = call.from_user.id
    if not await is_admin(user_id):
        return

    parts = call.data.split(":")
    action_part = parts[0]
    code = parts[2] if action_part == "post_toggle_ch" else (parts[1] if len(parts) > 1 else "")

    data = user_data.setdefault(user_id, {})

    if action_part == "post_toggle_ch":
        try:
            channel_id = int(parts[1])
            if 'selected_channels' not in data:
                data['selected_channels'] = set()
            if channel_id in data['selected_channels']:
                data['selected_channels'].remove(channel_id)
                await call.answer("Olib tashlandi")
            else:
                data['selected_channels'].add(channel_id)
                await call.answer("Tanlandi")
            new_kb = await generate_channel_selection_keyboard(user_id, code)
            await call.message.edit_reply_markup(reply_markup=new_kb)
        except Exception:
            await call.answer("❌ Xatolik!")

    elif action_part in ["post_send_all", "post_send_selected"]:
        await load_channels()
        target_channels = config.MAIN_CHANNELS if action_part == "post_send_all" else list(data.get('selected_channels', []))
        if not target_channels:
            await call.answer("❌ Hech qaysi kanal tanlanmadi!", show_alert=True)
            return

        kino = await get_kino_by_code(code)
        if not kino:
            await call.message.edit_text("❌ Anime kodi topilmadi!")
            user_data.pop(user_id, None)
            return

        await call.answer("📤 Post yuborilmoqda...")
        success = 0
        fail = 0
        for ch_id in target_channels:
            try:
                await send_channel_post(ch_id, kino, code)
                success += 1
                await asyncio.sleep(0.5)
            except Exception:
                fail += 1

        await call.message.answer(
            f"✅ Post qilish tugadi!\n\n👍 Muvaffaqiyatli: {success} ta kanal\n👎 Xatolik: {fail} ta kanal",
            reply_markup=admin_panel_keyboard()
        )
        user_data.pop(user_id, None)

    elif action_part == "post_cancel":
        user_data.pop(user_id, None)
        try:
            await call.message.edit_text("Post qilish bekor qilindi.")
        except Exception:
            pass
        await call.answer()


# ============================================================
# USER_DATA ORQALI KANAL AMALLARINI QAYTA ISHLASH
# ============================================================
async def handle_channels_actions(message: types.Message, action: str, data: dict) -> bool:
    user_id = message.from_user.id

    if action == 'post_to_channel':
        code = message.text.strip()
        kino = await get_kino_by_code(code)
        if not kino:
            await message.answer("❌ Kod topilmadi.")
            return True
        await load_channels()
        if not config.MAIN_CHANNELS:
            await message.answer("❌ Asosiy kanal belgilanmagan!\nAvval \"📡 Kanal boshqaruvi\" -> \"📌 Asosiy kanallar\" bo'limidan asosiy kanal qo'shing.", reply_markup=admin_panel_keyboard())
            user_data.pop(user_id, None)
            return True

        user_data[user_id] = {
            'action': 'post_channel_select',
            'code': code,
            'selected_channels': set()
        }
        kb = await generate_channel_selection_keyboard(user_id, code)
        anime_title = kino.get('title') or "Noma'lum"
        await message.answer(
            f"🎬 Anime: <b>{html.escape(anime_title)}</b>\n\n📡 Qaysi asosiy kanal(lar)ga post qilmoqchisiz? Tanlang:",
            reply_markup=kb,
            parse_mode="HTML"
        )
        return True

    elif action == 'add_extra_name':
        name = message.text.strip()
        user_data[user_id]['temp_name'] = name
        user_data[user_id]['action'] = 'add_extra_link'
        await message.answer(f"✅ Tushunarli: <b>{name}</b>.\n\nEndi ushbu tarmoq uchun havolani (link) yuboring:", parse_mode="HTML")
        return True

    elif action == 'add_extra_link':
        link = message.text.strip()
        if not link.startswith("http"):
            await message.answer("⚠️ Iltimos, to'g'ri havola yuboring (http yoki https bilan).")
            return True
        name = user_data[user_id].get('temp_name', 'Link')
        try:
            await add_extra_link(name, link)
            await message.answer(f"✅ <b>{name}</b> muvaffaqiyatli qo'shildi!", parse_mode="HTML", reply_markup=admin_panel_keyboard())
            await load_channels()
        except Exception as e:
            logger.error(f"[QO'SHIMCHA HAVOLA] {e}")
            await message.answer("❌ Xatolik yuz berdi.", reply_markup=admin_panel_keyboard())
        user_data.pop(user_id, None)
        return True

    elif action == 'add_channel':
        step = data.get('step')
        ctype = data.get('channel_type')

        if step == 'id':
            try:
                channel_id = int(message.text.strip())
                user_data[user_id]['channel_id'] = channel_id
                user_data[user_id]['step'] = 'link'
                await message.answer("🔗 Endi kanal HTTPS linkini yuboring (masalan: https://t.me/kanalingiz):", reply_markup=admin_back_keyboard())
            except Exception:
                await message.answer("❌ Noto'g'ri format. Raqam kiriting!")
            return True

        elif step == 'link':
            channel_link = message.text.strip()
            if not channel_link.startswith('http'):
                await message.answer("❌ Iltimos HTTPS link yuboring! (https://t.me/...)")
                return True

            user_data[user_id]['channel_link'] = channel_link
            raw_str = str(data.get('channel_id')).strip()
            clean_digits = raw_str.lstrip('-')
            if clean_digits.startswith('100'):
                fixed_id = -int(clean_digits)
            else:
                fixed_id = -int(f"100{clean_digits}")

            if ctype == 'main':
                user_data[user_id]['fixed_id'] = fixed_id
                user_data[user_id]['step'] = 'username'
                await message.answer("👤 Endi kanal username kiriting (@kanal yoki kanal):", reply_markup=admin_back_keyboard())
            else:
                try:
                    bot_user = await bot.get_me()
                    member = await bot.get_chat_member(fixed_id, bot_user.id)
                    if member.status not in ['administrator', 'creator']:
                        await message.answer("❌ Bot ushbu kanalda admin emas! Uni admin qiling va qaytadan kanal qo'shing.")
                        return True

                    ch_title = ""
                    ch_user = ""
                    try:
                        chat_info = await bot.get_chat(fixed_id)
                        ch_title = chat_info.title or ""
                        ch_user = chat_info.username or ""
                    except Exception:
                        pass

                    res = await add_channel_to_db(fixed_id, channel_link, ctype, ch_user, ch_title)
                    await load_channels()
                    invalidate_subscription_cache()
                    if res == "exists":
                        await message.answer("✅ <b>Majburiy obuna kanali ma'lumotlari yangilandi!</b>", parse_mode="HTML", reply_markup=admin_panel_keyboard())
                    else:
                        await message.answer("✅ <b>Majburiy obuna kanali muvaffaqiyatli qo'shildi!</b>", parse_mode="HTML", reply_markup=admin_panel_keyboard())

                    user_data.pop(user_id, None)
                except Exception as e:
                    logger.error(f"[OBUNA KANAL] {e}")
                    await message.answer(f"❌ Kanal qo'shishda xatolik: {e}\nBotni kanalga admin qiling va qayta urining.", reply_markup=admin_panel_keyboard())
                    user_data.pop(user_id, None)
            return True

        elif step == 'username':
            username = message.text.strip().replace('@', '')
            fixed_id = data.get('fixed_id')
            channel_link = data.get('channel_link')
            try:
                bot_user = await bot.get_me()
                member = await bot.get_chat_member(fixed_id, bot_user.id)
                if member.status not in ['administrator', 'creator']:
                    await message.answer("❌ Bot ushbu kanalda admin emas! Uni admin qiling va qayta urining.")
                    return True

                ch_title = ""
                try:
                    chat_info = await bot.get_chat(fixed_id)
                    ch_title = chat_info.title or ""
                    if not username and chat_info.username:
                        username = chat_info.username
                except Exception:
                    pass

                res = await add_channel_to_db(fixed_id, channel_link, ctype, username, ch_title)
                await load_channels()
                if res == "exists":
                    await message.answer(f"✅ <b>Asosiy kanal ma'lumotlari yangilandi!</b>\n📌 Username: @{username}", parse_mode="HTML", reply_markup=admin_panel_keyboard())
                else:
                    await message.answer(f"✅ <b>Asosiy kanal muvaffaqiyatli qo'shildi!</b>\n📌 Username: @{username}", parse_mode="HTML", reply_markup=admin_panel_keyboard())

                user_data.pop(user_id, None)
            except Exception as e:
                logger.error(f"[KANAL QO'SHISH] {e}")
                await message.answer(f"❌ Kanal qo'shishda xatolik yuz berdi: {e}", reply_markup=admin_panel_keyboard())
                user_data.pop(user_id, None)
            return True

    return False
