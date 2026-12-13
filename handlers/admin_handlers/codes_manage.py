# -*- coding: utf-8 -*-
"""
handlers/admin_handlers/codes_manage.py
Animelar va kodlarni boshqarish moduli (Codes Management):
- 🎬 Anime yuklash / ➕ Anime qo'shish (FSM orqali to'liq anime qo'shish)
- ➕ Qism qo'shish (Mavjud animega yangi qismlar qo'shish)
- 📋 Kodlar paneli (Kodlarni tahrirlash menyusi)
- 📄 Kodlar ro'yxati (Barcha kodlar ro'yxati va toifalari)
- 📈 Kod statistikasi (Anime statistikasi va reytingi)
- ❌ Kodni o'chirish (Animeni bazadan o'chirish)
- 🔄 Nomini o'zgartirish (Nomi va kodini o'zgartirish)
- ➖ Qisim o'chirish (Alohida seriyasini o'chirish)
- ✏️ Postni tahrirlash (Post posterini, janrini yoki nomini to'g'rilash)
"""

import asyncio
import logging
import json
import html
from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter
from aiogram.utils.keyboard import InlineKeyboardBuilder

from config import (
    ADMINS,
    is_admin,
    BOT_USERNAME,
    MAIN_CHANNELS,
    MAIN_USERNAMES,
    user_data,
    AddAnimeStates,
    AdminStates
)
from loader import bot
from keyboards.admin_kb import (
    admin_panel_keyboard,
    admin_back_keyboard,
    kodlar_panel_keyboard,
    edit_code_menu_keyboard,
    skip_parts_keyboard
)
from database import (
    get_auto_kod_mode,
    get_next_code,
    get_kino_by_code,
    search_anime_by_name,
    add_anime,
    add_part_to_anime,
    delete_part_from_anime,
    delete_kino_code,
    update_anime_code,
    update_anime_title,
    update_anime_genre,
    update_anime_ovoz,
    update_anime_poster,
    get_code_stat,
    get_all_codes,
    get_codes_by_type,
    get_kodlar_royxati_mode,
    get_auto_post_mode
)
from utils.post_sender import send_channel_post

logger = logging.getLogger(__name__)
router = Router()
upload_lock = asyncio.Lock()


# ============================================================
# 🛑 FSM BEKOR QILISH (AddAnimeStates va AdminStates)
# ============================================================
@router.message(
    StateFilter(AddAnimeStates),
    F.text.in_({"⬅️ Bekor qilish", "🔙 Orqaga", "/cancel", "Bekor qilish", "bekor qilish"})
)
async def cancel_add_anime_fsm(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("🚫 Anime yuklash bekor qilindi.", reply_markup=admin_panel_keyboard())


@router.message(
    StateFilter(AdminStates),
    F.text.in_({"⬅️ Bekor qilish", "🔙 Orqaga", "/cancel", "Bekor qilish", "bekor qilish"})
)
async def cancel_admin_states_fsm(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("🚫 Amal bekor qilindi.", reply_markup=kodlar_panel_keyboard())


# ============================================================
# ➕ ANIME QO'SHISH (FSM)
# ============================================================
@router.message(F.text.in_({"🎬 Anime yuklash", "➕ Anime qo'shish"}))
async def start_add_anime(message: types.Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return

    auto_kod_yoqilgan = await get_auto_kod_mode()
    if auto_kod_yoqilgan:
        auto_code = await get_next_code()
        await state.update_data(code=auto_code)
        await message.answer(
            f"📝 <b>Anime nomini kiriting:</b>\n(Kod avtomatik: <b>{auto_code}</b>)",
            parse_mode="HTML",
            reply_markup=admin_back_keyboard()
        )
        await state.set_state(AddAnimeStates.waiting_for_title)
    else:
        await message.answer(
            "🔢 <b>Anime kodini kiriting:</b>\n(Masalan: 101, 205)",
            parse_mode="HTML",
            reply_markup=admin_back_keyboard()
        )
        await state.set_state(AddAnimeStates.waiting_for_code)


@router.message(StateFilter(AddAnimeStates.waiting_for_code))
async def anime_code_handler(message: types.Message, state: FSMContext):
    if message.text in ["⬅️ Bekor qilish", "🔙 Orqaga", "/cancel", "Bekor qilish", "bekor qilish"]:
        await state.clear()
        await message.answer("🚫 Anime yuklash bekor qilindi.", reply_markup=admin_panel_keyboard())
        return

    code = message.text.strip()
    await state.update_data(code=code)
    await message.answer("📝 <b>Anime nomini kiriting:</b>", parse_mode="HTML", reply_markup=admin_back_keyboard())
    await state.set_state(AddAnimeStates.waiting_for_title)


@router.message(StateFilter(AddAnimeStates.waiting_for_title))
async def anime_title_handler(message: types.Message, state: FSMContext):
    if message.text in ["⬅️ Bekor qilish", "🔙 Orqaga", "/cancel", "Bekor qilish", "bekor qilish"]:
        await state.clear()
        await message.answer("🚫 Anime yuklash bekor qilindi.", reply_markup=admin_panel_keyboard())
        return

    title = message.text.strip()
    all_found = await search_anime_by_name(title, limit=10)

    if all_found:
        txt = "⚠️ <b>Shu nomga o'xshash anime(lar) bor:</b>\n\n"
        for r in all_found[:8]:
            txt += f"📌 Kod: <b>{r['code']}</b> — {html.escape(str(r['title']))}\n"
        txt += (
            "\n❓ Agar siz qo'shayotgan anime bulardan boshqa bo'lsa — /skip buyrug'i orqali davom eting.\n"
            "🔙 Bekor qilish uchun — ⬅️ Bekor qilish tugmasini bosing."
        )
        await state.update_data(title=title, anime_type='oddiy')
        await message.answer(txt, parse_mode="HTML", reply_markup=admin_back_keyboard())
        await state.set_state(AddAnimeStates.waiting_for_title_confirm)
        return

    await state.update_data(title=title, anime_type='oddiy')
    await message.answer(
        "🎭 <b>Anime janrini kiriting:</b>\n(Masalan: Action, Comedy)\n/skip - o'tkazib yuborish",
        parse_mode="HTML",
        reply_markup=admin_back_keyboard()
    )
    await state.set_state(AddAnimeStates.waiting_for_genre)


@router.message(StateFilter(AddAnimeStates.waiting_for_title_confirm))
async def anime_title_confirm_handler(message: types.Message, state: FSMContext):
    if message.text in ["⬅️ Bekor qilish", "🔙 Orqaga", "/cancel", "Bekor qilish", "bekor qilish"]:
        await state.clear()
        await message.answer("🚫 Anime yuklash bekor qilindi.", reply_markup=admin_panel_keyboard())
        return

    if message.text and message.text.strip() == '/skip':
        await message.answer(
            "🎭 <b>Anime janrini kiriting:</b>\n(Masalan: Action, Comedy)\n/skip - o'tkazib yuborish",
            parse_mode="HTML",
            reply_markup=admin_back_keyboard()
        )
        await state.set_state(AddAnimeStates.waiting_for_genre)
        return
    await state.set_state(AddAnimeStates.waiting_for_title)
    await anime_title_handler(message, state)


@router.message(StateFilter(AddAnimeStates.waiting_for_genre))
async def anime_genre_handler(message: types.Message, state: FSMContext):
    if message.text in ["⬅️ Bekor qilish", "🔙 Orqaga", "/cancel", "Bekor qilish", "bekor qilish"]:
        await state.clear()
        await message.answer("🚫 Anime yuklash bekor qilindi.", reply_markup=admin_panel_keyboard())
        return

    genre = "Anime" if message.text == '/skip' else message.text.strip()
    await state.update_data(genre=genre)
    await message.answer(
        "🎙 <b>Ovoz bergan studiya:</b>\n/skip - o'tkazib yuborish",
        parse_mode="HTML",
        reply_markup=admin_back_keyboard()
    )
    await state.set_state(AddAnimeStates.waiting_for_ovoz)


@router.message(StateFilter(AddAnimeStates.waiting_for_ovoz))
async def anime_ovoz_handler(message: types.Message, state: FSMContext):
    if message.text in ["⬅️ Bekor qilish", "🔙 Orqaga", "/cancel", "Bekor qilish", "bekor qilish"]:
        await state.clear()
        await message.answer("🚫 Anime yuklash bekor qilindi.", reply_markup=admin_panel_keyboard())
        return

    ovoz = "" if message.text == '/skip' else message.text.strip()
    await state.update_data(ovoz_berdi=ovoz)
    await message.answer("📸 <b>Posterni yuboring (Rasm/Video).</b>", parse_mode="HTML", reply_markup=admin_back_keyboard())
    await state.set_state(AddAnimeStates.waiting_for_poster)


@router.message(StateFilter(AddAnimeStates.waiting_for_poster), F.text)
async def anime_poster_text_handler(message: types.Message, state: FSMContext):
    if message.text in ["⬅️ Bekor qilish", "🔙 Orqaga", "/cancel", "Bekor qilish", "bekor qilish"]:
        await state.clear()
        await message.answer("🚫 Anime yuklash bekor qilindi.", reply_markup=admin_panel_keyboard())
        return
    await message.answer("❌ Iltimos, rasm yoki video yuboring!\nBekor qilish uchun: ⬅️ Bekor qilish", reply_markup=admin_back_keyboard())


@router.message(StateFilter(AddAnimeStates.waiting_for_poster), F.photo | F.video | F.document)
async def anime_poster_handler(message: types.Message, state: FSMContext):
    poster_file_id = None
    media_type = 'photo'
    if message.photo:
        poster_file_id = message.photo[-1].file_id
        media_type = 'photo'
    elif message.video:
        poster_file_id = message.video.file_id
        media_type = 'video'
    elif message.document:
        poster_file_id = message.document.file_id
        media_type = 'document'
    else:
        await message.answer("❌ Rasm yoki video yuboring!")
        return

    await state.update_data(poster_file_id=poster_file_id, media_type=media_type, parts=[])
    await message.answer(
        "📥 <b>Endi qismlarni yuboring.</b>\n\n"
        "Agar qismlar bo'lmasa, pastdagi <b>⏭ O'tkazib yuborish</b> tugmasini bosing.\n"
        "Tugatgach: <b>/done</b> deb yozing.",
        parse_mode="HTML",
        reply_markup=skip_parts_keyboard()
    )
    await state.set_state(AddAnimeStates.waiting_for_parts)


@router.message(StateFilter(AddAnimeStates.waiting_for_parts), F.text.in_({"⬅️ Bekor qilish", "🔙 Orqaga", "/cancel", "Bekor qilish", "bekor qilish"}))
async def anime_parts_cancel_handler(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("🚫 Anime yuklash bekor qilindi.", reply_markup=admin_panel_keyboard())


@router.message(StateFilter(AddAnimeStates.waiting_for_parts), F.video | F.document)
async def anime_parts_handler(message: types.Message, state: FSMContext):
    async with upload_lock:
        data = await state.get_data()
        parts = data.get("parts", [])
        file_id = message.video.file_id if message.video else message.document.file_id
        parts.append({'file_id': file_id, 'message_id': message.message_id})
        await state.update_data(parts=parts)
        await message.answer(
            f"✅ <b>{len(parts)}-qism qo'shildi.</b>\nKeyingi qismni jo'nating yoki /done bilan tugating.",
            parse_mode="HTML"
        )


@router.message(StateFilter(AddAnimeStates.waiting_for_parts), (F.text == "⏭ O'tkazib yuborish") | (F.text.lower() == "/skip"))
async def anime_skip_parts_handler(message: types.Message, state: FSMContext):
    await message.answer("⏳ <b>Saqlanmoqda...</b>", parse_mode="HTML")
    data = await state.get_data()
    code = data['code']
    title = data['title']
    genre = data['genre']
    ovoz = data['ovoz_berdi']
    poster = data['poster_file_id']
    m_type = data['media_type']
    anime_type = data.get('anime_type', 'oddiy')

    try:
        ch_username = MAIN_USERNAMES[0] if MAIN_USERNAMES else ""
        await add_anime(code, title, poster, [], "", m_type, genre, True, ch_username, ovoz, anime_type)
        await message.answer(
            f"✅ <b>Anime saqlandi (qismlarsiz)!</b>\n📌 Kod: {code}\n🎬 Nomi: {title}",
            parse_mode="HTML",
            reply_markup=admin_panel_keyboard()
        )
    except Exception as e:
        await message.answer(f"❌ Xatolik yuz berdi: {e}", reply_markup=admin_panel_keyboard())
    await state.clear()


@router.message(StateFilter(AddAnimeStates.waiting_for_parts), F.text.lower() == "/done")
async def anime_done_handler(message: types.Message, state: FSMContext):
    data = await state.get_data()
    parts_data = data.get("parts", [])
    if not parts_data:
        await message.answer("❌ Qismlar yo'q!")
        return

    await message.answer("⏳ <b>Saqlanmoqda...</b>", parse_mode="HTML")
    parts_data.sort(key=lambda x: x['message_id'])
    final_parts_ids = [item['file_id'] for item in parts_data]

    code = data['code']
    title = data['title']
    genre = data['genre']
    ovoz = data['ovoz_berdi']
    poster = data['poster_file_id']
    m_type = data['media_type']
    anime_type = data.get('anime_type', 'oddiy')

    try:
        ch_username = MAIN_USERNAMES[0] if MAIN_USERNAMES else ""
        await add_anime(code, title, poster, final_parts_ids, "", m_type, genre, True, ch_username, ovoz, anime_type)
        await message.answer(
            f"✅ <b>Anime saqlandi!</b>\n📌 Kod: {code}\n📺 Nomi: {title}\n📦 Jami: {len(final_parts_ids)} qism.",
            parse_mode="HTML",
            reply_markup=admin_panel_keyboard()
        )

        auto_post_on = await get_auto_post_mode()
        if auto_post_on and MAIN_CHANNELS:
            kino = await get_kino_by_code(code)
            if kino:
                for ch_id in MAIN_CHANNELS:
                    try:
                        await send_channel_post(ch_id, kino, code)
                    except Exception:
                        pass
    except Exception as e:
        logger.error(f"[ANIME YUKLASH] {e}")
        await message.answer("❌ Anime yuklashda xatolik yuz berdi.", reply_markup=admin_panel_keyboard())
    await state.clear()


# ============================================================
# ➕ QISM QO'SHISH (FSM)
# ============================================================
@router.message(F.text == "➕ Qism qo'shish")
async def start_add_parts_fsm(message: types.Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return
    await message.answer(
        "🎬 <b>Qism qo'shish rejimi</b>\n\nQaysi kinoga qism qo'shmoqchisiz? Kodini yozing:",
        parse_mode="HTML",
        reply_markup=admin_back_keyboard()
    )
    await state.set_state(AdminStates.wait_for_part_code)


@router.message(StateFilter(AdminStates.wait_for_part_code), F.text)
async def receive_part_code_fsm(message: types.Message, state: FSMContext):
    if message.text in ["🔙 Orqaga", "⬅️ Bekor qilish", "/cancel", "Bekor qilish", "bekor qilish"]:
        await state.clear()
        await message.answer("🚫 Amal bekor qilindi.", reply_markup=kodlar_panel_keyboard())
        return

    code = message.text.strip()
    kino = await get_kino_by_code(code)
    if not kino:
        await message.answer("❌ Bunday kodli kino topilmadi. Qayta yozing:")
        return

    await state.update_data(code=code, buffer=[], title=kino['title'])
    await message.answer(
        f"✅ <b>Kino topildi:</b> {kino['title']}\n\n"
        "Endi qismlarni (Video, Fayl) tashlang.\n"
        "Hammasini tashlab bo'lgach <b>/done</b> deb yozing.\n"
        "Bekor qilish uchun: ⬅️ Bekor qilish",
        parse_mode="HTML",
        reply_markup=skip_parts_keyboard()
    )
    await state.set_state(AdminStates.wait_for_part_files)


@router.message(StateFilter(AdminStates.wait_for_part_files))
async def receive_part_files_fsm(message: types.Message, state: FSMContext):
    if message.text in ["🔙 Orqaga", "⬅️ Bekor qilish", "/cancel", "Bekor qilish", "bekor qilish"]:
        await state.clear()
        await message.answer("🚫 Amal bekor qilindi.", reply_markup=kodlar_panel_keyboard())
        return

    if message.text and message.text.strip().lower() in ['/done', 'done']:
        data = await state.get_data()
        code = data.get('code')
        buffer_list = data.get('buffer', [])
        if not buffer_list:
            await message.answer("⚠️ Hech narsa tashlamadingiz. Bekor qilindi.", reply_markup=kodlar_panel_keyboard())
            await state.clear()
            return

        msg = await message.answer(f"⏳ <b>{len(buffer_list)} ta fayl saqlanmoqda...</b>", parse_mode="HTML")
        buffer_list.sort(key=lambda x: x['msg_id'])
        for item in buffer_list:
            await add_part_to_anime(code, item['file_id'])

        try:
            await msg.delete()
        except Exception:
            pass
        await message.answer(f"✅ {len(buffer_list)} ta qism muvaffaqiyatli qo'shildi!", reply_markup=kodlar_panel_keyboard())
        await state.clear()
        return

    file_id = message.video.file_id if message.video else (message.document.file_id if message.document else None)
    if file_id:
        data = await state.get_data()
        buffer_list = data.get('buffer', [])
        buffer_list.append({'file_id': file_id, 'msg_id': message.message_id})
        await state.update_data(buffer=buffer_list)
        await message.answer(f"📥 {len(buffer_list)}-fayl qabul qilindi. Yana yuboring yoki /done yozing.")


# ============================================================
# 📋 KODLAR PANELI VA RO'YXATI
# ============================================================
@router.message(F.text == "📋 Kodlar paneli")
async def kodlar_panel_menu(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    await message.answer("📋 Kodlar paneli:", reply_markup=kodlar_panel_keyboard())


@router.message(F.text == "📄 Kodlar ro'yxati")
async def show_all_codes_admin(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    kodlar = await get_all_codes()
    if not kodlar:
        await message.answer("Hozircha kodlar yo'q.")
        return

    chunk_size = 70
    jami = len(kodlar)
    mode = await get_kodlar_royxati_mode()

    oddiy_list = sorted([k for k in kodlar if k.get('anime_type', 'oddiy') == 'oddiy'], key=lambda x: int(x["code"]) if x["code"].isdigit() else float('inf'))
    ongoing_list = sorted([k for k in kodlar if k.get('anime_type') == 'ongoing'], key=lambda x: int(x["code"]) if x["code"].isdigit() else float('inf'))
    vip_list = sorted([k for k in kodlar if k.get('anime_type') == 'vip'], key=lambda x: int(x["code"]) if x["code"].isdigit() else float('inf'))

    if mode == 'all':
        for atype_list, label in [(oddiy_list, '<b>Oddiy animelar:</b>'), (ongoing_list, '<b>Ongoing animelar:</b>'), (vip_list, '<b>VIP animelar:</b>')]:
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
                await message.answer(text, parse_mode="HTML")
        return

    builder = InlineKeyboardBuilder()
    oddiy_bolimlar = (len(oddiy_list) + chunk_size - 1) // chunk_size if oddiy_list else 0
    for i in range(oddiy_bolimlar):
        start_n = i * chunk_size + 1
        end_n = min((i + 1) * chunk_size, len(oddiy_list))
        builder.button(text=f"{i+1}-bo'lim ({start_n}-{end_n})", callback_data=f"kodbolim:oddiy:{i}")

    ongoing_bolimlar = (len(ongoing_list) + chunk_size - 1) // chunk_size if ongoing_list else 0
    for i in range(ongoing_bolimlar):
        start_n = i * chunk_size + 1
        end_n = min((i + 1) * chunk_size, len(ongoing_list))
        builder.button(text=f"{i+1}-ongoing ({start_n}-{end_n})", callback_data=f"kodbolim:ongoing:{i}")

    vip_bolimlar = (len(vip_list) + chunk_size - 1) // chunk_size if vip_list else 0
    for i in range(vip_bolimlar):
        start_n = i * chunk_size + 1
        end_n = min((i + 1) * chunk_size, len(vip_list))
        builder.button(text=f"{i+1}-vip ({start_n}-{end_n})", callback_data=f"kodbolim:vip:{i}")

    builder.button(text="Hammasini chiqarish", callback_data="kodbolim:all:0")
    builder.adjust(2)

    await message.answer(
        f"<b>Kodlar ro'yxati</b>\nJami: <b>{jami} ta</b>\nOddiy: <b>{len(oddiy_list)} ta</b>\nOngoing: <b>{len(ongoing_list)} ta</b>\nVIP: <b>{len(vip_list)} ta</b>\n\nBo'limni tanlang:",
        parse_mode="HTML",
        reply_markup=builder.as_markup()
    )


@router.callback_query(F.data.startswith("kodbolim:"))
async def kodlar_bolim_callback(callback: types.CallbackQuery):
    if callback.from_user.id not in ADMINS:
        return
    parts_data = callback.data.split(":")
    anime_type = parts_data[1]
    page = int(parts_data[2])
    chunk_size = 70
    await callback.answer()

    if anime_type == 'all':
        kodlar = await get_all_codes()
        for atype, label in [('oddiy', '<b>Oddiy animelar:</b>'), ('ongoing', '<b>Ongoing animelar:</b>'), ('vip', '<b>VIP animelar:</b>')]:
            type_kodlar = sorted([k for k in kodlar if k.get('anime_type', 'oddiy') == atype], key=lambda x: int(x["code"]) if x["code"].isdigit() else float('inf'))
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
                await callback.message.answer(text, parse_mode="HTML", disable_web_page_preview=True)
        return

    kodlar = await get_codes_by_type(anime_type)
    if not kodlar:
        return
    kodlar = sorted(kodlar, key=lambda x: int(x["code"]) if x["code"].isdigit() else float('inf'))
    jami = len(kodlar)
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
    await callback.message.answer(text, parse_mode="HTML", disable_web_page_preview=True)


# ============================================================
# AMALLAR BO'YICHA BUYRUQLAR
# ============================================================
@router.message(F.text == "📈 Kod statistikasi")
async def ask_stat_code(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    user_data[message.from_user.id] = {'action': 'view_stat'}
    await message.answer("📝 Qaysi kod statistikasini ko'rmoqchisiz? Kodni kiriting:", reply_markup=admin_back_keyboard())


@router.message(F.text == "❌ Kodni o'chirish")
async def ask_delete_code(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    user_data[message.from_user.id] = {'action': 'delete_code'}
    await message.answer("🔢 O'chirmoqchi bo'lgan anime KODini kiriting:\nMasalan: <code>147</code>", parse_mode="HTML", reply_markup=admin_back_keyboard())


@router.message(F.text.in_(["➖ Qism o'chirish", "➖ Qisim o'chirish"]))
async def ask_delete_part_code(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    user_data[message.from_user.id] = {'action': 'delete_part_code'}
    await message.answer(
        "🎬 <b>Qism o'chirish rejimi</b>\n\nQaysi animening qismini o'chirmoqchisiz? Kodini kiriting:\nMasalan: <code>1</code>",
        parse_mode="HTML",
        reply_markup=admin_back_keyboard()
    )


@router.message(F.text == "✏️ Postni tahrirlash")
async def ask_edit_post(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    user_data[message.from_user.id] = {'action': 'edit_post', 'step': 'code'}
    await message.answer("📝 Qaysi anime postini tahrirlamoqchisiz? Kodni kiriting:", reply_markup=admin_back_keyboard())


@router.message(F.text == "🔄 Nomini o'zgartirish")
async def edit_code_name_start(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    data = user_data.get(message.from_user.id, {})
    if data.get('action') != 'edit_code_menu':
        return
    user_data[message.from_user.id] = {'action': 'edit_code_name', 'code': data.get('code'), 'step': 'new_code'}
    await message.answer("📝 Yangi kodni kiriting:", reply_markup=admin_back_keyboard())


@router.message(F.text == "➖ Qisim o'chirish")
async def delete_part_start(message: types.Message):
    if message.from_user.id not in ADMINS:
        return
    data = user_data.get(message.from_user.id, {})
    code = data.get('code')
    if not code:
        await message.answer("❌ Avval kodni tanlang!")
        return
    kino = await get_kino_by_code(code)
    parts_count = kino.get('post_count', 0) if kino else 0
    if parts_count == 0:
        await message.answer("❌ Bu kodda qismlar yo'q.")
        return
    user_data[message.from_user.id] = {'action': 'delete_part', 'code': code}
    await message.answer(f"📂 Jami {parts_count} ta qism mavjud.\n🔢 O'chirmoqchi bo'lgan qism raqamini kiriting:", reply_markup=admin_back_keyboard())


# ============================================================
# USER_DATA ORQALI AMALLARNI QAYTA ISHLASH
# ============================================================
async def handle_codes_actions(message: types.Message, action: str, data: dict) -> bool:
    user_id = message.from_user.id

    if action == 'delete_code':
        code = message.text.strip()
        if await delete_kino_code(code):
            user_data.pop(user_id, None)
            await message.answer(f"✅ Kod {code} o'chirildi!", reply_markup=kodlar_panel_keyboard())
        else:
            await message.answer("❌ Kod topilmadi yoki o'chirishda xatolik.")
        return True

    elif action == 'edit_code_select':
        code = message.text.strip()
        kino = await get_kino_by_code(code)
        if not kino:
            await message.answer("❌ Kod topilmadi.")
            return True
        user_data[user_id] = {'action': 'edit_code_menu', 'code': code}
        await message.answer(
            f"📝 Kod: {code}\n📺 Nomi: {kino['title']}\n\nQaysi amalni bajarmoqchisiz?",
            reply_markup=edit_code_menu_keyboard()
        )
        return True

    elif action == 'edit_code_name':
        step = data.get('step')
        code = data.get('code')
        if step == 'new_code':
            user_data[user_id]['new_code'] = message.text.strip()
            user_data[user_id]['step'] = 'new_title'
            await message.answer("📝 Yangi nomini kiriting:", reply_markup=admin_back_keyboard())
        elif step == 'new_title':
            new_code = data['new_code']
            new_title = message.text.strip()
            res = await update_anime_code(code, new_code, new_title)
            user_data.pop(user_id, None)
            if res == "exists":
                await message.answer(f"❌ <b>{new_code}</b> kodi allaqachon mavjud!", parse_mode="HTML", reply_markup=kodlar_panel_keyboard())
            else:
                await message.answer(f"✅ Muvaffaqiyatli!\n\n📝 Yangi kod: {new_code}\n📺 Yangi nom: {new_title}", reply_markup=kodlar_panel_keyboard())
        return True

    elif action == 'delete_part_code':
        code = message.text.strip()
        kino = await get_kino_by_code(code)
        if not kino:
            await message.answer("❌ Bunday kodli anime topilmadi. Qayta yozing:")
            return True
        parts_list = kino.get('parts_file_ids') or []
        if isinstance(parts_list, str):
            try:
                parts_list = json.loads(parts_list)
            except Exception:
                parts_list = [parts_list]
        parts_count = len(parts_list) if parts_list else (kino.get('post_count', 0) or 0)
        if parts_count == 0:
            user_data.pop(user_id, None)
            await message.answer(f"❌ <b>'{kino.get('title', code)}'</b> da qismlar mavjud emas!", parse_mode="HTML", reply_markup=kodlar_panel_keyboard())
            return True
        user_data[user_id] = {'action': 'delete_part_num', 'code': code, 'total': parts_count}
        kino_title = kino.get('title') or "Noma'lum"
        await message.answer(
            f"🎬 <b>{kino_title}</b>\n"
            f"📦 Jami qismlar: <b>{parts_count}</b> ta\n\n"
            f"🔢 O'chirmoqchi bo'lgan qism raqamini kiriting (1 dan {parts_count} gacha):",
            parse_mode="HTML",
            reply_markup=admin_back_keyboard()
        )
        return True

    elif action == 'delete_part_num':
        code = data.get('code')
        total = data.get('total', 1)
        text = message.text.strip()
        if not text.isdigit():
            await message.answer(f"❌ Iltimos, 1 dan {total} gacha raqam kiriting:")
            return True
        part_number = int(text)
        if part_number < 1 or part_number > total:
            await message.answer(f"❌ Noto'g'ri qism raqami! 1 dan {total} gacha raqam kiriting:")
            return True
        success = await delete_part_from_anime(code, part_number)
        user_data.pop(user_id, None)
        if success:
            await message.answer(
                f"✅ <b>{code}</b> kodli animening <b>{part_number}-qismi</b> muvaffaqiyatli o'chirildi!\n"
                f"📦 Qolgan qismlar: {total - 1} ta.",
                parse_mode="HTML",
                reply_markup=kodlar_panel_keyboard()
            )
        else:
            await message.answer("❌ Qismni o'chirishda xatolik yuz berdi.", reply_markup=kodlar_panel_keyboard())
        return True

    elif action == 'delete_part':
        code = data.get('code')
        try:
            part_number = int(message.text.strip())
            success = await delete_part_from_anime(code, part_number)
            user_data.pop(user_id, None)
            if success:
                await message.answer(f"✅ {part_number}-qism o'chirildi!", reply_markup=kodlar_panel_keyboard())
            else:
                await message.answer("❌ Noto'g'ri qism raqami.", reply_markup=kodlar_panel_keyboard())
        except Exception:
            await message.answer("❌ Iltimos raqam kiriting!", reply_markup=kodlar_panel_keyboard())
        return True

    elif action == 'view_stat':
        code = message.text.strip()
        stat = await get_code_stat(code)
        if stat:
            user_data.pop(user_id, None)
            rank = stat['rank']
            medal = "🥇" if rank == 1 else "🥈" if rank == 2 else "🥉" if rank == 3 else "🏅"
            await message.answer(
                f"📊 <b>KOD: {code} STATISTIKASI</b>\n━━━━━━━━━━━━━━━━━━\n"
                f"🔎 <b>QIDIRISH:</b>\n├ Jami: {stat['total_searched']}\n└ 👤 Odamlar soni: <b>{stat['unique_searched']}</b>\n\n"
                f"👁 <b>KO'RISH:</b>\n├ Jami: {stat['total_viewed']}\n└ 👤 Odamlar soni: <b>{stat['unique_viewed']}</b>\n"
                f"━━━━━━━━━━━━━━━━━━\n{medal} <b>REYTING:</b> {rank}-o'rin",
                reply_markup=kodlar_panel_keyboard(),
                parse_mode="HTML"
            )
        else:
            await message.answer("❌ Bu kod bazada topilmadi.")
        return True

    elif action == 'edit_post':
        step = data.get('step')
        if step == 'code':
            code = message.text.strip()
            kino = await get_kino_by_code(code)
            if not kino:
                await message.answer("❌ Kod topilmadi.")
                return True
            user_data[user_id]['code'] = code
            user_data[user_id]['step'] = 'new_title'
            await message.answer(f"✏️ Hozirgi nom: <b>{html.escape(kino.get('title',''))}</b>\nYangi nom yoki /skip:", parse_mode="HTML", reply_markup=admin_back_keyboard())
        elif step == 'new_title':
            if message.text and message.text.strip() != '/skip':
                await update_anime_title(data['code'], message.text.strip())
            user_data[user_id]['step'] = 'new_genre'
            await message.answer("🎭 Yangi janr yoki /skip:", reply_markup=admin_back_keyboard())
        elif step == 'new_genre':
            if message.text and message.text.strip() != '/skip':
                await update_anime_genre(data['code'], message.text.strip())
            user_data[user_id]['step'] = 'new_ovoz'
            await message.answer("🎙 Yangi ovoz beruvchi yoki /skip:", reply_markup=admin_back_keyboard())
        elif step == 'new_ovoz':
            if message.text and message.text.strip() != '/skip':
                await update_anime_ovoz(data['code'], message.text.strip())
            user_data[user_id]['step'] = 'new_poster'
            await message.answer("🖼 Yangi poster (rasm/video) yoki /skip:", reply_markup=admin_back_keyboard())
        elif step == 'new_poster':
            code = data['code']
            kino = await get_kino_by_code(code)
            poster = kino['poster_file_id']
            media_type = kino['media_type']
            if message.photo:
                poster = message.photo[-1].file_id
                media_type = 'photo'
            elif message.video:
                poster = message.video.file_id
                media_type = 'video'
            elif message.document:
                poster = message.document.file_id
                media_type = 'document'
            button_url = f"https://t.me/{BOT_USERNAME}?start={code}"
            await update_anime_poster(code, poster, "", media_type, kino.get('button_text'), button_url)
            user_data.pop(user_id, None)
            await message.answer("✅ Post muvaffaqiyatli tahrirlandi!", reply_markup=kodlar_panel_keyboard())
        return True

    return False
