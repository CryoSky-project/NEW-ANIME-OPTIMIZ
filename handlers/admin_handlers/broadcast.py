# -*- coding: utf-8 -*-
"""
handlers/admin_handlers/broadcast.py
Adminga mo'ljallangan ommaviy xabar tarqatish (Broadcast) tizimi:
- ✉️ Xabar yuborish menyusi
- 👤 Bitta foydalanuvchiga (shaxsiy foydalanuvchiga yuborish)
- 👥 Barcha foydalanuvchilarga / 💎 VIP / ⭐️ Oddiy
- ✍️ Matn yozish / 🔗 Post (kodi orqali) / 📎 Post (link orqali)
- background_broadcast (fondagi rejimda tarqatish, limitlarni qayta ishlash, sessiyani nazorat qilish)
- 2-bosqichli tekshirish tugmasi (watch_step2:)
- Reklama yoki bog'lanish xabarlariga javob yozish (reply_to_user)
"""

import asyncio
import time
import logging
import re
import html
from aiogram import Router, F, types
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

from config import ADMINS, BOT_USERNAME, user_data
from loader import bot
from keyboards.admin_kb import (
    admin_panel_keyboard,
    admin_back_keyboard,
    admin_broadcast_menu_keyboard
)
from database import (
    get_all_user_ids,
    get_all_vip_user_ids,
    get_all_regular_user_ids,
    get_kino_by_code,
    set_user_blocked
)

logger = logging.getLogger(__name__)
router = Router()

# Broadcast holatini kuzatish o'zgaruvchilari
BROADCAST_RUNNING = False
broadcast_session = {
    'running': False,
    'success': 0,
    'fail': 0,
    'total': 0,
    'start_time': 0,
    'flood_wait': 0,
    'status_msg_id': None,
    'admin_id': None
}


def broadcast_session_keyboard():
    """Broadcast sessiyasini boshqarish tugmalari"""
    builder = InlineKeyboardBuilder()
    builder.button(text="🔴 Sessiya yopish", callback_data="broadcast_close")
    builder.button(text="👁 Sessiya ko'rish", callback_data="broadcast_view")
    builder.adjust(2)
    return builder.as_markup()


def show_broadcast_type_keyboard():
    """Xabar tarqatish turini tanlash tugmalari"""
    builder = ReplyKeyboardBuilder()
    builder.button(text="✍️ Matn yozish")
    builder.button(text="🔗 Post (kodi orqali)")
    builder.button(text="📎 Post (link orqali)")
    builder.button(text="🔙 Admin paneli")
    builder.adjust(3, 1)
    return builder.as_markup(resize_keyboard=True)


# ============================================================
# BROADCAST BASTY MÁZIR
# ============================================================
@router.message(F.text == "✉️ Xabar yuborish")
async def broadcast_menu(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    await message.answer("Kimga xabar yubormoqchisiz?", reply_markup=admin_broadcast_menu_keyboard(running=BROADCAST_RUNNING))


@router.message(F.text == "👤 Bitta foydalanuvchiga")
async def broadcast_single_start(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    user_data[message.from_user.id] = {'action': 'broadcast_single_id'}
    await message.answer("👤 Foydalanuvchi ID sini kiriting:", reply_markup=admin_back_keyboard())


@router.message(F.text == "👥 Barcha foydalanuvchilarga")
async def broadcast_all_start(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    await show_broadcast_type_menu(message.from_user.id, 'all')


@router.message(F.text == "💎 VIP foydalanuvchilarga")
async def broadcast_vip_start(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    await show_broadcast_type_menu(message.from_user.id, 'vip')


@router.message(F.text == "⭐️ Oddiy foydalanuvchilarga")
async def broadcast_regular_start(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    await show_broadcast_type_menu(message.from_user.id, 'regular')


async def show_broadcast_type_menu(user_id: int, target_type: str):
    user_data[user_id] = {
        'action': 'broadcast_choose_mode',
        'target_group': target_type
    }
    await bot.send_message(
        user_id,
        f"📢 <b>{target_type.upper()}</b> foydalanuvchilarga xabar yuborish.\n\nQaysi usulda yuborasiz?",
        reply_markup=show_broadcast_type_keyboard(),
        parse_mode="HTML"
    )


# ============================================================
# SESSIYANI NAZORAT QILISH VA KO'RISH
# ============================================================
@router.callback_query(F.data == "broadcast_close")
async def broadcast_session_close(call: types.CallbackQuery):
    if call.from_user.id not in ADMINS:
        await call.answer("❌ Sizda huquq yo'q!", show_alert=True)
        return
    try:
        await call.message.delete()
    except Exception:
        pass
    broadcast_session['status_msg_id'] = None
    await call.answer("✅ Sessiya yopildi. Broadcast fonida davom etmoqda.", show_alert=True)


@router.callback_query(F.data == "broadcast_view")
async def broadcast_session_view(call: types.CallbackQuery):
    if call.from_user.id not in ADMINS:
        await call.answer("❌ Sizda huquq yo'q!", show_alert=True)
        return
    if not broadcast_session.get('running'):
        await call.answer("Hozir aktiv broadcast yo'q.", show_alert=True)
        return
    elapsed = round(time.time() - broadcast_session['start_time'], 1)
    total = broadcast_session['total']
    done = broadcast_session['success'] + broadcast_session['fail']
    percent = int((done / total) * 100) if total > 0 else 0
    if percent > 100:
        percent = 100
    flood_text = f"\n⏳ Telegram cheklov: {broadcast_session['flood_wait']} soniya kutilmoqda..." if broadcast_session.get('flood_wait') else ""

    new_msg = await bot.send_message(
        call.from_user.id,
        f"🔄 <b>Broadcast jarayoni... {percent}%</b>\n\n"
        f"✅ Yuborildi: {broadcast_session['success']}\n"
        f"❌ O'xshamadi: {broadcast_session['fail']}\n"
        f"📊 Jami: {total}\n"
        f"⏱ Vaqt: {elapsed} soniya{flood_text}\n\n"
        f"🛑 <i>To'xtatish uchun: /cancel</i>",
        parse_mode="HTML",
        reply_markup=broadcast_session_keyboard()
    )
    broadcast_session['status_msg_id'] = new_msg.message_id
    await call.answer()


@router.message(F.text == "👁 Sessiya ko'rish")
async def broadcast_session_view_button(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    if not broadcast_session.get('running'):
        await message.answer("Hozir aktiv broadcast yo'q.", reply_markup=admin_broadcast_menu_keyboard())
        return
    elapsed = round(time.time() - broadcast_session['start_time'], 1)
    total = broadcast_session['total']
    done = broadcast_session['success'] + broadcast_session['fail']
    percent = int((done / total) * 100) if total > 0 else 0
    if percent > 100:
        percent = 100
    flood_text = f"\n⏳ Telegram cheklov: {broadcast_session['flood_wait']} soniya kutilmoqda..." if broadcast_session.get('flood_wait') else ""

    new_msg = await message.answer(
        f"🔄 <b>Broadcast jarayoni... {percent}%</b>\n\n"
        f"✅ Yuborildi: {broadcast_session['success']}\n"
        f"❌ O'xshamadi: {broadcast_session['fail']}\n"
        f"📊 Jami: {total}\n"
        f"⏱ Vaqt: {elapsed} soniya{flood_text}\n\n"
        f"🛑 <i>To'xtatish uchun: /cancel</i>",
        parse_mode="HTML",
        reply_markup=broadcast_session_keyboard()
    )
    broadcast_session['status_msg_id'] = new_msg.message_id


@router.callback_query(F.data.startswith("reply_user:"))
async def reply_user_callback(call: types.CallbackQuery):
    """Foydalanuvchiga shaxsiy javob yozish oynasini ochish"""
    if call.from_user.id not in ADMINS:
        return await call.answer("❌ Huquq yo'q!", show_alert=True)
    target_id = int(call.data.split(":")[1])
    user_data[call.from_user.id] = {
        'action': 'reply_to_user',
        'target_user': target_id
    }
    await call.message.answer(
        f"✍️ <code>{target_id}</code> ga javob xabaringizni yozing:",
        parse_mode="HTML",
        reply_markup=admin_back_keyboard()
    )
    await call.answer()


# ============================================================
# FONDA TARQATISH ALGORITMI (BACKGROUND_BROADCAST)
# ============================================================
async def background_broadcast(message: types.Message, users: list, broadcast_info: dict):
    global BROADCAST_RUNNING, broadcast_session
    BROADCAST_RUNNING = True

    success = 0
    fail = 0
    total_users = len(users)
    BATCH_SIZE = 30
    BATCH_DELAY = 1.0

    admin_id = message.chat.id
    from_chat_id = broadcast_info.get('from_chat_id')
    message_id = broadcast_info.get('message_id')
    mode = broadcast_info.get('mode', 'copy')
    reply_markup = broadcast_info.get('reply_markup')

    broadcast_session['running'] = True
    broadcast_session['success'] = 0
    broadcast_session['fail'] = 0
    broadcast_session['total'] = total_users
    broadcast_session['start_time'] = time.time()
    broadcast_session['flood_wait'] = 0
    broadcast_session['admin_id'] = admin_id

    async def send_func(user_id):
        nonlocal success, fail
        retries = 0
        max_retries = 3

        while retries < max_retries:
            try:
                if mode == 'forward':
                    await bot.forward_message(chat_id=user_id, from_chat_id=from_chat_id, message_id=message_id)
                else:
                    await bot.copy_message(chat_id=user_id, from_chat_id=from_chat_id, message_id=message_id, reply_markup=reply_markup)
                return True
            except TelegramForbiddenError:
                await set_user_blocked(user_id, True)
                return False
            except TelegramRetryAfter as e:
                wait_total = e.retry_after
                broadcast_session['flood_wait'] = wait_total
                waited = 0
                while waited < wait_total:
                    qolgan = wait_total - waited
                    qolgan_text = f"{qolgan // 60} daqiqa {qolgan % 60} soniya" if qolgan >= 60 else f"{qolgan} soniya"
                    try:
                        if broadcast_session.get('status_msg_id'):
                            await bot.edit_message_text(
                                chat_id=admin_id,
                                message_id=broadcast_session['status_msg_id'],
                                text=f"⏳ <b>Telegram cheklov!</b>\n\n"
                                     f"🕐 Jami kutish: {wait_total} soniya\n"
                                     f"⏳ Qolgan: {qolgan_text}\n\n"
                                     f"✅ Yuborildi: {success}\n"
                                     f"❌ O'xshamadi: {fail}\n"
                                     f"📊 Jami: {total_users}",
                                parse_mode="HTML",
                                reply_markup=broadcast_session_keyboard()
                            )
                    except Exception:
                        pass
                    kutish = min(10, wait_total - waited)
                    await asyncio.sleep(kutish)
                    waited += kutish
                broadcast_session['flood_wait'] = 0
                retries += 1
            except Exception:
                await asyncio.sleep(1)
                retries += 1

        return False

    status_msg = await bot.send_message(
        admin_id,
        f"🚀 <b>Xabar yuborish boshlandi!</b>\n📊 Jami foydalanuvchilar: {total_users}\n\n🛑 <i>To'xtatish uchun: /cancel</i>",
        parse_mode="HTML",
        reply_markup=broadcast_session_keyboard()
    )
    broadcast_session['status_msg_id'] = status_msg.message_id
    start_time = time.time()

    for i in range(0, total_users, BATCH_SIZE):
        if not BROADCAST_RUNNING:
            try:
                if broadcast_session.get('status_msg_id'):
                    await bot.edit_message_text(
                        chat_id=admin_id,
                        message_id=broadcast_session['status_msg_id'],
                        text=f"🛑 <b>BROADCAST MAJBURIY TO'XTATILDI!</b>\n\n"
                             f"✅ Yetib bordi: {success}\n"
                             f"❌ Yetib bormadi: {fail}\n"
                             f"📊 Qolib ketdi: {total_users - (success + fail)}",
                        parse_mode="HTML"
                    )
            except Exception:
                pass
            broadcast_session['running'] = False
            return

        batch = [uid for uid in users[i:i+BATCH_SIZE] if uid != admin_id]
        results = await asyncio.gather(*[send_func(uid) for uid in batch], return_exceptions=True)
        for r in results:
            if r is True:
                success += 1
            else:
                fail += 1

        broadcast_session['success'] = success
        broadcast_session['fail'] = fail
        await asyncio.sleep(BATCH_DELAY)

        if not broadcast_session.get('status_msg_id'):
            continue

        try:
            percent = int(((i + len(batch)) / total_users) * 100)
            if percent > 100:
                percent = 100
            elapsed = round(time.time() - start_time, 1)
            flood_text = f"\n⏳ Telegram cheklov: {broadcast_session['flood_wait']} soniya kutilmoqda..." if broadcast_session.get('flood_wait') else ""

            await bot.edit_message_text(
                chat_id=admin_id,
                message_id=broadcast_session['status_msg_id'],
                text=f"🔄 <b>Jarayon ketmoqda... {percent}%</b>\n\n"
                     f"✅ Yuborildi: {success}\n"
                     f"❌ O'xshamadi: {fail}\n"
                     f"📊 Jami: {total_users}\n"
                     f"⏱ Vaqt: {elapsed} soniya{flood_text}\n\n"
                     f"🛑 <i>To'xtatish uchun: /cancel</i>",
                parse_mode="HTML",
                reply_markup=broadcast_session_keyboard()
            )
        except Exception:
            pass

    duration = round(time.time() - start_time, 1)
    BROADCAST_RUNNING = False
    broadcast_session['running'] = False

    try:
        await bot.send_message(
            admin_id,
            f"✅ <b>Xabar yuborish yakunlandi!</b>\n\n"
            f"⏱ Ketgan vaqt: {duration} soniya\n"
            f"✅ Muvaffaqiyatli: {success} ta\n"
            f"❌ Yuborilmadi: {fail} ta\n"
            f"📊 Jami: {total_users} ta",
            parse_mode="HTML",
            reply_markup=admin_panel_keyboard()
        )
    except Exception:
        pass


# ============================================================
# MA'LUMOT QADAMLARINI QAYTA ISHLASH
# ============================================================
async def handle_broadcast_actions(message: types.Message, action: str, data: dict) -> bool:
    """Umumiy dispetcherdan keladigan broadcast amallarini qayta ishlash"""
    user_id = message.from_user.id

    if action == 'broadcast_single_id':
        try:
            target_id = int(message.text.strip())
            user_data[user_id] = {'action': 'broadcast_single_message', 'target_id': target_id}
            await message.answer(f"📝 {target_id} ga yuboriladigan xabarni yozing:", reply_markup=admin_back_keyboard())
        except Exception:
            await message.answer("❌ Noto'g'ri ID format!")
        return True

    elif action == 'broadcast_single_message':
        target_id = data.get('target_id')
        user_data.pop(user_id, None)
        try:
            await bot.send_message(target_id, f"📢 <b>Xabar:</b>\n\n{message.text}", parse_mode="HTML")
            await message.answer(f"✅ Xabar {target_id} ga yuborildi.", reply_markup=admin_broadcast_menu_keyboard())
        except Exception as e:
            logger.error(f"[XABAR YUBORISH] {e}")
            await message.answer("❌ Xabar yuborilmadi.\nFoydalanuvchi botni bloklagan bo'lishi mumkin.", reply_markup=admin_broadcast_menu_keyboard())
        return True

    elif action == 'broadcast_choose_mode':
        target = data.get('target_group')
        if message.text == "✍️ Matn yozish":
            user_data[user_id] = {'action': 'broadcast_text_input', 'target_group': target}
            await message.answer(f"📝 {target.upper()} guruhiga xabarni yozing:", reply_markup=admin_back_keyboard())
        elif message.text == "🔗 Post (kodi orqali)":
            user_data[user_id] = {'action': 'broadcast_post_code_input', 'target_group': target}
            await message.answer(
                "🔗 <b>Anime kodini yuboring:</b>\n\nMasalan: <code>50</code>\n\n"
                "ℹ️ <i>Bot bazadan topib, barcha userlarga yuboradi.</i>",
                parse_mode="HTML",
                reply_markup=admin_back_keyboard()
            )
        elif message.text == "📎 Post (link orqali)":
            user_data[user_id] = {'action': 'broadcast_link_input', 'target_group': target}
            await message.answer(
                "🔗 <b>Kanal postining linkini yuboring:</b>\n\nMasalan: <code>https://t.me/kanal_nomi/123</code>\n\n"
                "ℹ️ <i>Bot shu postni barcha userlarga forward qiladi.</i>",
                parse_mode="HTML",
                reply_markup=admin_back_keyboard()
            )
        else:
            await message.answer("❌ Iltimos, tugmalardan birini tanlang.")
        return True

    elif action == 'broadcast_link_input':
        target = data.get('target_group')
        link_text = message.text.strip() if message.text else ""
        match = re.search(r't\.me/(?:c/(\d+)|(\w+))/(\d+)', link_text)
        if not match:
            await message.answer("❌ Noto'g'ri link format!\nMasalan: https://t.me/kanal_nomi/123")
            return True

        msg_id = int(match.group(3))
        try:
            if match.group(1):
                from_chat_id = int(f"-100{match.group(1)}")
            else:
                from_chat_id = f"@{match.group(2)}"
                chat_info = await bot.get_chat(from_chat_id)
                from_chat_id = chat_info.id
        except Exception as e:
            logger.error(f"[KANAL TOPILMADI] {e}")
            await message.answer("❌ Kanalni topa olmadim.\nLink to'g'riligini tekshiring.")
            return True

        user_data.pop(user_id, None)
        if target == 'all':
            users = await get_all_user_ids()
        elif target == 'vip':
            users = await get_all_vip_user_ids()
        elif target == 'regular':
            users = await get_all_regular_user_ids()
        else:
            users = []

        if not users:
            await message.answer("📭 Yuboradigan foydalanuvchi topilmadi.")
            return True

        status_msg = await message.answer(f"📤 Forward boshlanmoqda...\n👥 Jami: {len(users)} ta foydalanuvchi")
        success = 0
        fail = 0
        for uid in users:
            try:
                await bot.forward_message(chat_id=uid, from_chat_id=from_chat_id, message_id=msg_id)
                success += 1
            except Exception:
                fail += 1
            if success % 50 == 0 and success > 0:
                await asyncio.sleep(1)
                try:
                    await status_msg.edit_text(f"📤 Forward davom etmoqda...\n✅ {success} | ❌ {fail} | 👥 {len(users)}")
                except Exception:
                    pass

        try:
            await status_msg.edit_text(
                f"✅ <b>Forward tugadi!</b>\n\n👥 Jami: {len(users)}\n✅ Muvaffaqiyatli: {success}\n❌ Xatolik: {fail}",
                parse_mode="HTML"
            )
        except Exception:
            pass
        return True

    elif action == 'broadcast_text_input':
        target = data.get('target_group')
        user_data.pop(user_id, None)

        if target == 'all':
            users = await get_all_user_ids()
        elif target == 'vip':
            users = await get_all_vip_user_ids()
        elif target == 'regular':
            users = await get_all_regular_user_ids()
        else:
            users = []

        broadcast_info = {
            'from_chat_id': user_id,
            'message_id': message.message_id
        }
        asyncio.create_task(background_broadcast(message, users, broadcast_info))
        return True

    elif action == 'broadcast_post_code_input':
        code = message.text.strip()
        target = data.get('target_group')
        kino = await get_kino_by_code(code)
        if not kino:
            await message.answer("❌ Bunday kod topilmadi! Qaytadan kiriting:")
            return True

        user_data.pop(user_id, None)
        if target == 'all':
            users = await get_all_user_ids()
        elif target == 'vip':
            users = await get_all_vip_user_ids()
        elif target == 'regular':
            users = await get_all_regular_user_ids()
        else:
            users = []

        poster = kino.get('poster_file_id')
        media_type = kino.get('media_type', 'photo')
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

        builder = InlineKeyboardBuilder()
        btn_text = kino.get('button_text') or "🎬 Tomosha qilish"
        if kino.get('button_url'):
            builder.button(text=btn_text, callback_data=f"watch_step2:{code}")
        else:
            builder.button(text=btn_text, callback_data=f"select_part:{code}:1")

        try:
            if media_type == "video":
                sent_msg = await bot.send_video(
                    user_id, poster, caption=caption,
                    reply_markup=builder.as_markup(), parse_mode="HTML"
                )
            else:
                sent_msg = await bot.send_photo(
                    user_id, poster, caption=caption,
                    reply_markup=builder.as_markup(), parse_mode="HTML"
                )

            broadcast_info = {
                'from_chat_id': user_id,
                'message_id': sent_msg.message_id,
                'reply_markup': builder.as_markup()
            }

            await message.answer(
                f"🔄 <b>Yuborish boshlandi!</b>\n\n"
                f"🎬 Anime: {kino.get('title', code)}\n"
                f"🔢 Kod: {code}\n"
                f"👥 Userlar: {len(users)} ta",
                parse_mode="HTML"
            )
            asyncio.create_task(background_broadcast(message, users, broadcast_info))
        except Exception as e:
            logger.error(f"[BROADCAST] {e}")
            await message.answer("❌ Xabar yuborishda xatolik yuz berdi.\nMa'lumotlarni tekshiring.")
        return True

    elif action == 'reply_to_user':
        target = data.get('target_user')
        user_data.pop(user_id, None)
        admin_name = message.from_user.full_name

        try:
            await bot.send_message(
                target,
                f"📨 <b>Admindan javob:</b>\n\n💬 {html.escape(message.text or '')}",
                parse_mode="HTML"
            )
            await message.answer("✅ Javob foydalanuvchiga yuborildi.", reply_markup=admin_panel_keyboard())

            contact_data = user_data.get('_contact_messages', {}).get(str(target), {})
            msg_ids = contact_data.get('msg_ids', {})
            old_text = contact_data.get('text', '')
            updated_text = (
                f"{old_text}\n\n"
                f"━━━━━━━━━━━━━━━━━━━━\n"
                f"✅ <b>{html.escape(admin_name)}</b> javob yozdi:\n"
                f"💬 {html.escape(message.text or '')}"
            )
            for adm_id, msg_id in msg_ids.items():
                adm_id = int(adm_id)
                try:
                    await bot.edit_message_text(
                        text=updated_text,
                        chat_id=adm_id,
                        message_id=msg_id,
                        parse_mode="HTML",
                        reply_markup=None
                    )
                except Exception:
                    pass

            if '_contact_messages' in user_data and str(target) in user_data['_contact_messages']:
                del user_data['_contact_messages'][str(target)]
        except Exception as e:
            logger.error(f"[JAVOB YUBORISH] {e}")
            await message.answer("❌ Javob yuborishda xatolik yuz berdi.\nFoydalanuvchi botni bloklagan bo'lishi mumkin.", reply_markup=admin_panel_keyboard())
        return True

    return False
