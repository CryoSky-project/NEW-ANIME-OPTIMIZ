# -*- coding: utf-8 -*-
"""
handlers/user_handlers/all_animes.py
Foydalanuvchiga mo'ljallangan '🎞 Barcha animelar' bo'limi:
- To'liq animelar ro'yxatini ko'rish (Oddiy, Ongoing, VIP)
- Bo'limlar (paginatsiya) bo'yicha saralash (atype_bolim:)
- VIP sotib olishga chaqirish (atype_buy_vip)
"""

import logging
import html
from aiogram import Router, F, types
from aiogram.utils.keyboard import InlineKeyboardBuilder

from config import ADMINS, BOT_USERNAME
from database import (
    is_user_banned,
    get_bot_active,
    get_all_codes,
    get_codes_by_type,
    is_user_vip,
    get_animeler_royxati_mode
)
from utils.subscription import check_subscription

logger = logging.getLogger(__name__)
router = Router()


@router.message(F.text == "🎞 Barcha animelar")
async def show_all_animes(message: types.Message):
    """'🎞 Barcha animelar' ro'yxatini chiqarish"""
    try:
        if await is_user_banned(message.from_user.id):
            await message.answer("⛔️ Siz ban qilingan foydalanuvchisiz.")
            return
    except Exception:
        pass

    if await check_subscription(message):
        return

    try:
        bot_active = await get_bot_active()
    except Exception:
        bot_active = True
    if not bot_active and message.from_user.id not in ADMINS:
        await message.answer("🚫 Bot hozirda vaqtincha to'xtatilgan.")
        return

    try:
        kodlar = await get_all_codes()
        if not kodlar:
            await message.answer("⛔️ Hozircha animelar yo'q.")
            return

        user_is_vip = await is_user_vip(message.from_user.id)
        is_admin = message.from_user.id in ADMINS

        oddiy_list = sorted(
            [k for k in kodlar if k.get('anime_type', 'oddiy') == 'oddiy'],
            key=lambda x: int(x["code"]) if x["code"].isdigit() else float('inf')
        )
        ongoing_list = sorted(
            [k for k in kodlar if k.get('anime_type') == 'ongoing'],
            key=lambda x: int(x["code"]) if x["code"].isdigit() else float('inf')
        )
        vip_list = sorted(
            [k for k in kodlar if k.get('anime_type') == 'vip'],
            key=lambda x: int(x["code"]) if x["code"].isdigit() else float('inf')
        )

        chunk_size = 70
        mode = await get_animeler_royxati_mode()

        if mode == 'all':
            for atype_list, label in [(oddiy_list, '<b>Oddiy animelar:</b>'), (ongoing_list, '<b>Ongoing animelar:</b>')]:
                if not atype_list:
                    continue
                for i in range(0, len(atype_list), chunk_size):
                    chunk = atype_list[i:i + chunk_size]
                    text = label + "\n\n" if i == 0 else ""
                    for row in chunk:
                        parts_count = len(row.get('parts_file_ids') or [])
                        code = row['code']
                        title = html.escape(row['title'] or 'Nomsiz')
                        url = f"https://t.me/{BOT_USERNAME}?start={code}"
                        text += f'[ {code} ] <a href="{url}">{title}</a> [{parts_count} qism]\n'
                    await message.answer(text, parse_mode="HTML", disable_web_page_preview=True)

            if (user_is_vip or is_admin) and vip_list:
                for i in range(0, len(vip_list), chunk_size):
                    chunk = vip_list[i:i + chunk_size]
                    text = '<b>VIP animelar:</b>\n\n' if i == 0 else ""
                    for row in chunk:
                        parts_count = len(row.get('parts_file_ids') or [])
                        code = row['code']
                        title = html.escape(row['title'] or 'Nomsiz')
                        url = f"https://t.me/{BOT_USERNAME}?start={code}"
                        text += f'[ {code} ] <a href="{url}">{title}</a> [{parts_count} qism]\n'
                    await message.answer(text, parse_mode="HTML", disable_web_page_preview=True)
            return

        builder = InlineKeyboardBuilder()

        oddiy_bolimlar = (len(oddiy_list) + chunk_size - 1) // chunk_size if oddiy_list else 0
        for i in range(oddiy_bolimlar):
            start_n = i * chunk_size + 1
            end_n = min((i + 1) * chunk_size, len(oddiy_list))
            builder.button(text=f"{i+1}-bo'lim ({start_n}-{end_n})", callback_data=f"atype_bolim:oddiy:{i}")

        ongoing_bolimlar = (len(ongoing_list) + chunk_size - 1) // chunk_size if ongoing_list else 0
        for i in range(ongoing_bolimlar):
            start_n = i * chunk_size + 1
            end_n = min((i + 1) * chunk_size, len(ongoing_list))
            builder.button(text=f"{i+1}-ongoing ({start_n}-{end_n})", callback_data=f"atype_bolim:ongoing:{i}")

        if (user_is_vip or is_admin) and vip_list:
            vip_bolimlar = (len(vip_list) + chunk_size - 1) // chunk_size
            for i in range(vip_bolimlar):
                start_n = i * chunk_size + 1
                end_n = min((i + 1) * chunk_size, len(vip_list))
                builder.button(text=f"{i+1}-vip ({start_n}-{end_n})", callback_data=f"atype_bolim:vip:{i}")
        elif not user_is_vip and not is_admin and vip_list:
            builder.button(text="VIP olish", callback_data="atype_buy_vip")

        builder.button(text="Hammasini chiqarish", callback_data="atype_bolim:all:0")
        builder.adjust(2)

        await message.answer(
            f"<b>Barcha animelar</b>\n"
            f"Jami: <b>{len(kodlar)} ta</b>\n"
            f"Oddiy: <b>{len(oddiy_list)} ta</b>\n"
            f"Ongoing: <b>{len(ongoing_list)} ta</b>\n"
            f"VIP: <b>{len(vip_list)} ta</b>\n\n"
            f"Bo'limni tanlang:",
            parse_mode="HTML",
            reply_markup=builder.as_markup()
        )
    except Exception as e:
        logger.error(f"[BARCHA ANIMELAR] {e}")
        await message.answer("❌ Animelar ro'yxatini yuklashda xatolik.\nKeyinroq qayta urinib ko'ring.")


@router.callback_query(F.data.startswith("atype_bolim:"))
async def atype_bolim_callback(call: types.CallbackQuery):
    """Tur bo'yicha va bo'lim bo'yicha animelar ro'yxatini chiqarish"""
    if await is_user_banned(call.from_user.id):
        return await call.answer("⛔️ Siz ban qilingan!", show_alert=True)

    parts_data = call.data.split(":")
    anime_type = parts_data[1]
    page = int(parts_data[2])

    if anime_type == 'vip':
        user_is_vip = await is_user_vip(call.from_user.id)
        is_admin = call.from_user.id in ADMINS
        if not user_is_vip and not is_admin:
            return await call.answer("🔒 Bu bo'lim faqat VIP foydalanuvchilar uchun!", show_alert=True)

    if anime_type == 'all':
        kodlar = await get_all_codes()
        user_is_vip = await is_user_vip(call.from_user.id)
        is_admin = call.from_user.id in ADMINS
        chunk_size = 70

        for atype, label in [('oddiy', '<b>Oddiy animelar:</b>'), ('ongoing', '<b>Ongoing animelar:</b>'), ('vip', '<b>VIP animelar:</b>')]:
            if atype == 'vip' and not user_is_vip and not is_admin:
                continue
            type_kodlar = sorted(
                [k for k in kodlar if k.get('anime_type', 'oddiy') == atype],
                key=lambda x: int(x["code"]) if x["code"].isdigit() else float('inf')
            )
            if not type_kodlar:
                continue
            for i in range(0, len(type_kodlar), chunk_size):
                chunk = type_kodlar[i:i + chunk_size]
                text = label + "\n\n" if i == 0 else ""
                for row in chunk:
                    parts_count = len(row.get('parts_file_ids') or [])
                    code = row['code']
                    title = html.escape(row['title'] or 'Nomsiz')
                    url = f"https://t.me/{BOT_USERNAME}?start={code}"
                    text += f'[ {code} ] <a href="{url}">{title}</a> [{parts_count} qism]\n'
                await call.message.answer(text, parse_mode="HTML", disable_web_page_preview=True)
        await call.answer()
        return

    kodlar = await get_codes_by_type(anime_type)
    if not kodlar:
        return await call.answer("Bu turda animelar yo'q!", show_alert=True)

    kodlar = sorted(kodlar, key=lambda x: int(x["code"]) if x["code"].isdigit() else float('inf'))
    jami = len(kodlar)
    chunk_size = 70
    start = page * chunk_size
    chunk = kodlar[start:start + chunk_size]

    type_labels = {'oddiy': 'Oddiy', 'ongoing': 'Ongoing', 'vip': 'VIP'}
    label = type_labels.get(anime_type, anime_type)

    text = f"<b>{label} animelar</b> ({jami} ta):\n\n"
    for row in chunk:
        parts_count = len(row.get('parts_file_ids') or [])
        code = row['code']
        title = html.escape(row['title'] or 'Nomsiz')
        url = f"https://t.me/{BOT_USERNAME}?start={code}"
        text += f'[ {code} ] <a href="{url}">{title}</a> [{parts_count} qism]\n'

    await call.answer()
    await call.message.answer(text, parse_mode="HTML", disable_web_page_preview=True)


@router.callback_query(F.data == "atype_buy_vip")
async def atype_buy_vip_callback(call: types.CallbackQuery):
    """VIP bo'limini ko'rish uchun sotib olish ko'rsatmasini chiqarish"""
    await call.answer("💎 VIP olish uchun pastdagi tugmani bosing!", show_alert=True)
    await call.message.answer(
        "🔒 <b>VIP animelarni ko'rish uchun VIP sotib oling!</b>\n\n"
        "Pastdagi 💎 VIP olish tugmasini bosing.",
        parse_mode="HTML"
    )
