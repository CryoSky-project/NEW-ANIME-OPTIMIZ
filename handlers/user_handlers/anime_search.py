# -*- coding: utf-8 -*-
"""
handlers/user_handlers/anime_search.py
Foydalanuvchi uchun anime izlash moduli:
- 🔍 Anime izlash menyusi
- 📝 Nomi bilan izlash (nomi bo'yicha izlash)
- 🔢 Kodi bilan izlash (kodi bo'yicha izlash)
- 🎭 Janr orqali izlash (janrlar ro'yxati va natijalar)
- 🎲 Tasodifiy animelar (tasodifiy animelarni ko'rish)
- 🏆 10 TOP animelar (eng ko'p ko'rilgan animelar)
- 📚 Anime ma'lumotlar (ma'lumotnoma)
- Avto-qidiruv (chatga to'g'ridan-to'g'ri raqam yoki nom yozganda)
"""

import logging
from aiogram import Router, F, types, html
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

from config import ADMINS, BOT_USERNAME, user_data
from loader import bot
from keyboards.user_kb import (
    anime_search_menu_keyboard,
    back_keyboard,
    user_panel_keyboard,
    anime_parts_selector_keyboard
)
from database import (
    is_user_banned,
    get_bot_active,
    update_user_activity,
    get_all_genres,
    get_anime_by_genre,
    get_random_anime,
    get_kino_by_code,
    get_top_anime,
    search_anime_by_name,
    get_anime_info_count,
    get_anime_info_by_id,
    add_anime_info_request,
    get_auto_search_mode,
    is_user_vip,
    increment_stat
)
from utils.subscription import (
    check_subscription,
    get_unsubscribed_channels,
    make_unsubscribed_markup
)
from utils.post_sender import send_reklama_post

logger = logging.getLogger(__name__)
router = Router()


# ============================================================
# 🔍 ANIME IZLASH ASOSIY MENYUSI
# ============================================================
@router.message(F.text == "🔍 Anime izlash")
async def anime_search_menu(message: types.Message):
    """Anime izlash asosiy menyusini chiqarish"""
    user_id = message.from_user.id
    if await is_user_banned(user_id):
        await message.answer("⛔️ Siz ban qilingan foydalanuvchisiz.")
        return

    bot_active = await get_bot_active()
    if not bot_active and user_id not in ADMINS:
        await message.answer("🚫 Bot hozirda vaqtincha to'xtatilgan.")
        return

    unsubscribed = await get_unsubscribed_channels(user_id)
    if unsubscribed:
        markup = await make_unsubscribed_markup(user_id, "search_menu")
        await message.answer("❗ Bu bo'limga kirish uchun quyidagi kanallarga obuna bo'ling:", reply_markup=markup)
        return

    await update_user_activity(user_id)
    await message.answer("🔍 Anime izlash menyusi:", reply_markup=anime_search_menu_keyboard())


# ============================================================
# 📝 NOMI BILAN IZLASH
# ============================================================
@router.message(F.text == "📝 Nomi bilan izlash")
async def anime_search_by_name_start(message: types.Message):
    """Nomi bo'yicha qidirishni boshlash"""
    user_id = message.from_user.id
    if await is_user_banned(user_id):
        await message.answer("⛔️ Siz ban qilingan foydalanuvchisiz.")
        return

    user_data[user_id] = {'action': 'search_by_name'}
    await message.answer("📝 Anime nomini kiriting:\n\nMisol: 'Naruto'", reply_markup=back_keyboard())


# ============================================================
# 🔢 KODI BILAN IZLASH
# ============================================================
@router.message(F.text == "🔢 Kodi bilan izlash")
async def anime_search_by_code_start(message: types.Message):
    """Kodi bo'yicha qidirishni boshlash"""
    user_id = message.from_user.id
    if await is_user_banned(user_id):
        await message.answer("⛔️ Siz ban qilingan foydalanuvchisiz.")
        return

    user_data[user_id] = {'action': 'search_by_code'}
    await message.answer("🔢 Anime kodini kiriting:\n\nMisol: '147'", reply_markup=back_keyboard())


# ============================================================
# 🎭 JANR ORQALI IZLASH
# ============================================================
@router.message(F.text == "🎭 Janr orqali izlash")
async def genre_search_menu(message: types.Message):
    """Barcha mavjud janrlar ro'yxatini ko'rsatish"""
    try:
        if await is_user_banned(message.from_user.id):
            await message.answer("⛔️ Siz ban qilingan foydalanuvchisiz.")
            return

        genres = await get_all_genres()
        if not genres:
            await message.answer("❌ Hozircha janrlar yo'q.")
            return

        builder = InlineKeyboardBuilder()
        for genre in genres:
            builder.button(text=f"🎭 {genre}", callback_data=f"genre:{genre}")

        builder.adjust(2)
        await message.answer("🎭 Kerakli janrni tanlang:", reply_markup=builder.as_markup())
    except Exception as e:
        logger.error(f"[JANR MENU] {e}")
        await message.answer("❌ Janrlarni yuklashda xatolik.\nKeyinroq qayta urinib ko'ring.")


@router.callback_query(F.data.startswith("genre:"))
async def show_genre_animes(call: types.CallbackQuery):
    """Tanlangan janrdagi animelar ro'yxatini chiqarish"""
    genre_name = call.data.split(":", 1)[1]
    try:
        animes = await get_anime_by_genre(genre_name, limit=100)
        if not animes:
            await call.message.answer(f"❌ '{genre_name}' janrida anime topilmadi.")
            await call.answer()
            return

        text = f"💎👑--[ - Animelar Ro'yxati - ]--👑💎\n\n"
        text += f"💎👑--[ - Janr: {genre_name.upper()} - ]--👑💎\n\n"

        for anime in animes:
            title = anime.get('title', 'Nomsiz')
            link = f"https://t.me/{BOT_USERNAME}?start={anime['code']}"
            text += f"🔹 [ {title} ]({link})\n"

        if len(text) > 4000:
            text = text[:4000] + "\n... (davomi bor)"

        builder = InlineKeyboardBuilder()
        builder.button(text="🔙 Orqaga", callback_data="back_to_genres")

        await call.message.answer(
            text,
            parse_mode="Markdown",
            reply_markup=builder.as_markup(),
            disable_web_page_preview=True
        )
        await call.answer()
    except Exception as e:
        logger.error(f"[JANR ANIME] {e}")
        await call.message.answer("❌ Animelarni yuklashda xatolik.\nKeyinroq qayta urinib ko'ring.")
        await call.answer()


@router.callback_query(F.data == "back_to_genres")
async def back_to_genres_callback(call: types.CallbackQuery):
    """Janrlar ro'yxatiga qaytish"""
    await call.answer()
    try:
        await call.message.delete()
    except Exception:
        pass
    await genre_search_menu(call.message)


# ============================================================
# 🎲 TASODIFIY ANIMELAR
# ============================================================
async def show_random_anime_smart(message_obj, user_id: int, is_new: bool = False):
    """Tasodifiy animeni ko'rsatish va oldinga/orqaga navigatsiyasini sozlash"""
    data = user_data.get(user_id, {})
    history = data.get('random_history', [])
    index = data.get('history_index', 0)

    if not history:
        await bot.send_message(user_id, "❌ Xatolik. Qaytadan kiring.")
        return

    current_code = history[index]
    kino = await get_kino_by_code(current_code)
    if not kino:
        await bot.send_message(user_id, "❌ Anime topilmadi.")
        return

    title = kino.get('title', "Noma'lum")
    genre = kino.get('genre', 'Anime')
    parts_list = kino.get('parts_file_ids') or []
    if isinstance(parts_list, str):
        try:
            parts_list = json.loads(parts_list)
        except Exception:
            parts_list = [parts_list]
    parts_count = len(parts_list) if parts_list else (kino.get('post_count', 0) or 0)

    caption = (
        f"🎲 <b>TASODIFIY ANIME</b>\n\n"
        f"📺 <b>{title}</b>\n"
        f"🎭 Janr: {genre}\n"
        f"📦 Qismlar: {parts_count} ta\n"
        f"🔢 Kod: <code>{current_code}</code>"
    )

    builder = InlineKeyboardBuilder()
    builder.button(text="⬅️ Orqaga", callback_data="history:prev")
    builder.button(text="📥 Yuklab olish", callback_data=f"download_anime:{current_code}")
    builder.button(text="Oldinga ➡️", callback_data="history:next")
    builder.adjust(3)

    media_type = kino.get('media_type', 'photo')
    file_id = kino.get('poster_file_id')

    try:
        if is_new:
            if media_type == "video":
                await bot.send_video(user_id, file_id, caption=caption, reply_markup=builder.as_markup(), parse_mode="HTML")
            else:
                await bot.send_photo(user_id, file_id, caption=caption, reply_markup=builder.as_markup(), parse_mode="HTML")
        else:
            media = (
                types.InputMediaVideo(media=file_id, caption=caption, parse_mode="HTML")
                if media_type == 'video'
                else types.InputMediaPhoto(media=file_id, caption=caption, parse_mode="HTML")
            )
            await message_obj.edit_media(media=media, reply_markup=builder.as_markup())
    except Exception:
        if not is_new:
            try:
                await message_obj.delete()
            except Exception:
                pass
            if media_type == "video":
                await bot.send_video(user_id, file_id, caption=caption, reply_markup=builder.as_markup(), parse_mode="HTML")
            else:
                await bot.send_photo(user_id, file_id, caption=caption, reply_markup=builder.as_markup(), parse_mode="HTML")


@router.message(F.text == "🎲 Tasodifiy animelar")
async def random_anime_start(message: types.Message):
    """Tasodifiy anime ko'rishni boshlash"""
    user_id = message.from_user.id
    if await is_user_banned(user_id):
        await message.answer("⛔️ Siz ban qilingan foydalanuvchisiz.")
        return

    if await check_subscription(message):
        return

    random_anime = await get_random_anime(1)
    if not random_anime:
        await message.answer("❌ Hozircha animelar yo'q.")
        return

    code = random_anime[0]['code']
    user_data[user_id] = {
        'random_history': [code],
        'history_index': 0
    }
    await show_random_anime_smart(message, user_id, is_new=True)


@router.callback_query(F.data.startswith("history:"))
async def history_navigation_handler(call: types.CallbackQuery):
    """Tasodifiy anime tarixi bo'yicha oldinga/orqaga harakatlanish"""
    user_id = call.from_user.id
    action = call.data.split(":")[1]

    data = user_data.get(user_id, {})
    history = data.get('random_history', [])
    index = data.get('history_index', 0)

    if not history:
        await call.answer("❌ Sessiya eskirgan.", show_alert=True)
        return

    if action == "prev":
        if index > 0:
            await call.answer()
            index -= 1
            user_data[user_id]['history_index'] = index
            await show_random_anime_smart(call.message, user_id, is_new=False)
        else:
            await call.answer("⚠️ Bu birinchi anime! Orqaga yo'l yo'q.", show_alert=True)
            return

    elif action == "next":
        if index < len(history) - 1:
            await call.answer()
            index += 1
            user_data[user_id]['history_index'] = index
            await show_random_anime_smart(call.message, user_id, is_new=False)
        else:
            new_anime = await get_random_anime(1)
            if new_anime:
                await call.answer()
                new_code = new_anime[0]['code']
                history.append(new_code)
                index += 1
                user_data[user_id]['random_history'] = history
                user_data[user_id]['history_index'] = index
                await show_random_anime_smart(call.message, user_id, is_new=False)
            else:
                await call.answer("❌ Boshqa anime qolmadi.")
                return


# ============================================================
# 🏆 10 TOP ANIMELAR
# ============================================================
@router.message(F.text == "🏆 10 TOP animelar")
async def top_10_animes(message: types.Message):
    """Eng ko'p ko'rilgan 10 ta animeni ko'rsatish"""
    user_id = message.from_user.id
    if await is_user_banned(user_id):
        await message.answer("⛔️ Siz ban qilingan foydalanuvchisiz.")
        return

    if await check_subscription(message):
        return

    top_animes = await get_top_anime(10)
    if not top_animes:
        await message.answer("❌ Hozircha animelar yo'q.")
        return

    text = "🏆 TOP 10 ANIMELAR:\n\n"
    builder = InlineKeyboardBuilder()

    for idx, anime in enumerate(top_animes, 1):
        title = anime.get('title', "Noma'lum")
        searched = anime.get('searched', 0)
        code = anime.get('code', '')
        text += f"{idx}. 📺 {title} — 🔎 {searched} marta\n"
        builder.button(text=f"{idx}. {title}", callback_data=f"select_anime:{code}")

    builder.adjust(1)
    await message.answer(text, reply_markup=builder.as_markup())


@router.callback_query(F.data.startswith("select_anime:"))
async def select_anime_callback(call: types.CallbackQuery):
    """Ro'yxatdan animeni tanlaganda reklama postini yoki taklifni yuborish"""
    await call.answer()
    code = call.data.split(":")[1]
    try:
        await call.message.delete()
    except Exception:
        pass

    user_id = call.from_user.id
    unsubscribed = await get_unsubscribed_channels(user_id)
    if unsubscribed:
        markup = await make_unsubscribed_markup(user_id, code)
        await call.message.answer("❗ Animeni olishdan oldin quyidagi kanal(lar)ga obuna bo'ling:", reply_markup=markup)
    else:
        await send_reklama_post(user_id, code)


@router.callback_query(F.data.startswith("download_anime:"))
async def download_anime_callback(call: types.CallbackQuery):
    """Tasodifiy animedan 'Yuklab olish' bosilganda"""
    await call.answer()
    code = call.data.split(":")[1]
    kino = await get_kino_by_code(code)
    if not kino:
        await call.message.answer("❌ Anime kodi topilmadi.")
        return

    parts_list = kino.get('parts_file_ids') or []
    if isinstance(parts_list, str):
        try:
            parts_list = json.loads(parts_list)
        except Exception:
            parts_list = [parts_list]

    total_parts = len(parts_list) if parts_list else (kino.get('post_count', 0) or 0)
    has_button_url = bool(kino.get('button_url'))

    if total_parts == 0 and not has_button_url:
        await call.message.answer(
            f"⚠️ <b>'{kino.get('title', 'Ushbu anime')}' uchun hali qismlar yuklanmagan.</b>\n"
            f"📌 Adminlar tez orada qismlarni yuklashadi.",
            parse_mode="HTML"
        )
        return

    await send_reklama_post(call.from_user.id, code)

    if total_parts > 1 and not has_button_url:
        kb = anime_parts_selector_keyboard(code, total_parts, page=1)
        title = kino.get('title', "Noma'lum")
        caption_text = f"🎬 <b>{title}</b>\n\n📦 Jami qismlar: {total_parts} ta\n👇 Qaysi qismni yuklab olmoqchisiz?"
        await call.message.answer(caption_text, reply_markup=kb, parse_mode="HTML")


# ============================================================
# 📚 ANIME MA'LUMOTLAR BO'LIMI
# ============================================================
@router.message(F.text == "📚 Anime ma'lumotlar")
async def anime_info_menu(message: types.Message, state: FSMContext):
    """Anime ma'lumotlar bazasi ma'lumotnomasi"""
    await state.clear()
    count = await get_anime_info_count()
    text = (
        f"📚 <b>Anime ma'lumotlar bazasi</b>\n\n"
        f"📊 Jami: <b>{count}</b> ta anime haqida ma'lumot bor\n\n"
        f"🔍 Anime nomini yozing — qidirib topamiz!\n"
        f"Har qanday tilda yozishingiz mumkin (O'zbek, Rus, Ingliz)\n\n"
        f"Masalan: <i>Naruto</i>, <i>Attack on Titan</i>, <i>Ванпанчмен</i>"
    )
    user_data[message.from_user.id] = {'action': 'anime_info_search'}
    kb = ReplyKeyboardBuilder()
    kb.button(text="🔙 Orqaga")
    await message.answer(text, parse_mode="HTML", reply_markup=kb.as_markup(resize_keyboard=True))


@router.callback_query(F.data.startswith("view_ainfo:"))
async def view_anime_info_callback(call: types.CallbackQuery):
    """Anime haqida to'liq ma'lumot sahifasini ko'rsatish (1 va 2-sahifa)"""
    await call.answer()
    parts = call.data.split(":")
    info_id = int(parts[1])
    page = int(parts[2]) if len(parts) > 2 else 1

    info = await get_anime_info_by_id(info_id)
    if not info:
        return

    # Botdagi anime kodini qidirish
    bot_code = None
    for search_name in [info.get('name_uz', ''), info.get('name_en', ''), info.get('name_ru', '')]:
        if search_name:
            results = await search_anime_by_name(search_name, limit=1)
            if results:
                bot_code = results[0].get('code')
                break

    if page == 1:
        text = "╔══════════════════════════════╗\n"
        text += f"  📚 <b>{html.escape(info.get('name_uz', 'Nomalum'))}</b>\n"
        text += "╚══════════════════════════════╝\n\n"

        text += "🌐 <b>NOMLARI:</b>\n"
        text += f"  🇺🇿 {html.escape(info.get('name_uz', '-'))}\n"
        text += f"  🇷🇺 {html.escape(info.get('name_ru', '-'))}\n"
        text += f"  🇬🇧 {html.escape(info.get('name_en', '-'))}\n"

        if bot_code:
            text += f"\n📌 <b>Bot kodi:</b> <code>{bot_code}</code>\n"

        text += "\n┌─────────────────────────────\n"
        year_text = html.escape(str(info.get('year', '-')))
        end_year = info.get('end_year', '')
        if end_year:
            year_text += f" — {html.escape(str(end_year))}"
        elif str(info.get('status', '')).lower() in ['davom etmoqda', 'ongoing']:
            year_text += " — hozir"
        text += f"│ 📅 <b>Yil:</b> {year_text}\n"
        text += f"│ 🌍 <b>Mamlakat:</b> {html.escape(str(info.get('country', 'Yaponiya')))}\n"
        text += f"│ 🎭 <b>Janr:</b> {html.escape(str(info.get('genre', '-')))}\n"
        text += f"│ 📺 <b>Qismlar:</b> {html.escape(str(info.get('episodes', '-')))}\n"

        status_raw = info.get('status', '-')
        status_lower = str(status_raw).lower()
        if status_lower in ['davom etmoqda', 'ongoing']:
            status_icon = "🟢"
        elif status_lower in ['tugagan', 'completed', 'finished']:
            status_icon = "🔴"
        else:
            status_icon = "📊"
        text += f"│ {status_icon} <b>Holat:</b> {html.escape(str(status_raw))}\n"

        if info.get('rating'):
            text += f"│ ⭐ <b>Reyting:</b> {html.escape(str(info['rating']))}\n"

        air = info.get('air_schedule', '')
        if air and status_lower in ['davom etmoqda', 'ongoing']:
            text += f"│ 🗓 <b>Yangi qism:</b> har <b>{html.escape(str(air))}</b> kuni\n"

        text += "└─────────────────────────────\n"
        if bot_code:
            text += f"\n💡 Botga <code>{bot_code}</code> yozib animeni oling!"

        is_approved = info.get('approved', False)
        is_admin = call.from_user.id in ADMINS
        if not is_approved:
            text += "\n\n⚠️ <b>Tasdiqlanmagan!</b>"

        builder = InlineKeyboardBuilder()
        builder.button(text="📖 Batafsil syujet ▶", callback_data=f"view_ainfo:{info_id}:2")
        builder.adjust(1)
        await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())

    elif page == 2:
        name = html.escape(info.get('name_uz', ''))
        desc = info.get('description') or "Tavsif hali kiritilmagan."

        text = f"📖 <b>{name}</b>\n"
        text += "━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"

        desc_escaped = html.escape(desc)
        paragraphs = [p.strip() for p in desc_escaped.split('\n') if p.strip()]
        if paragraphs:
            text += "\n\n".join(paragraphs)
        else:
            text += desc_escaped
        text += "\n"

        if bot_code:
            text += f"\n\n📌 Botda mavjud! Kod: <code>{bot_code}</code>"

        builder = InlineKeyboardBuilder()
        builder.button(text="◀ Asosiy malumotlar", callback_data=f"view_ainfo:{info_id}:1")
        builder.adjust(1)
        await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())

    await call.answer()


@router.callback_query(F.data.startswith("ainfo_request:"))
async def anime_info_request_callback(call: types.CallbackQuery):
    """Anime ma'lumoti topilmagan taqdirda adminlarga so'rov yuborish"""
    anime_name = call.data.split(":", 1)[1]
    user_id = call.from_user.id
    await add_anime_info_request(user_id, anime_name)

    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Bajarildi", callback_data="ainfo_req_done:0")
    builder.button(text="❌ Rad etish", callback_data="ainfo_req_reject:0")
    builder.adjust(2)

    for admin_id in ADMINS:
        try:
            await bot.send_message(
                admin_id,
                f"📋 <b>Yangi anime so'rovi!</b>\n\n"
                f"👤 User: {user_id}\n"
                f"🎬 Anime: <b>{html.escape(anime_name)}</b>\n\n"
                f"Foydalanuvchi bu anime haqida ma'lumot so'ramoqda.",
                parse_mode="HTML",
                reply_markup=builder.as_markup()
            )
        except Exception:
            pass

    await call.answer("✅ So'rovingiz adminlarga yuborildi!", show_alert=True)


# ============================================================
# FAOL QIDIRUV VA AVTO-QIDIRUVNI QAYTA ISHLOVCHI FUNKSIYALAR
# (handlers/common.py yoki umumiy dispetcherdan chaqiriladi)
# ============================================================
async def process_search_by_code(message: types.Message):
    """user_data['action'] == 'search_by_code' bo'lganda chaqiriladi"""
    user_id = message.from_user.id
    if message.text == "🔙 Orqaga":
        user_data.pop(user_id, None)
        await anime_search_menu(message)
        return

    code = message.text.strip()
    if not code.isdigit():
        await message.answer("❌ Iltimos, faqat raqam (kod) kiriting.")
        return

    kino = await get_kino_by_code(code)
    if kino:
        unsubscribed = await get_unsubscribed_channels(user_id)
        if unsubscribed:
            markup = await make_unsubscribed_markup(user_id, code)
            await message.answer("❗ Animeni olishdan oldin quyidagi kanal(lar)ga obuna bo'ling:", reply_markup=markup)
        else:
            await increment_stat(code, "init", user_id=user_id)
            await increment_stat(code, "searched", user_id=user_id)
            await send_reklama_post(user_id, code)
    else:
        await message.answer("❌ Bu kod topilmadi. Boshqa kod yozib ko'ring:")


async def process_search_by_name(message: types.Message):
    """user_data['action'] == 'search_by_name' bo'lganda chaqiriladi"""
    user_id = message.from_user.id
    if message.text == "🔙 Orqaga":
        user_data.pop(user_id, None)
        await anime_search_menu(message)
        return

    query = message.text.strip()
    if len(query) < 2:
        await message.answer("❌ Qisqa nom. To'liqroq yozing.")
        return

    results = await search_anime_by_name(query, limit=20)
    if results:
        builder = InlineKeyboardBuilder()
        for anime in results[:20]:
            builder.button(text=f"{anime['title']}", callback_data=f"select_anime:{anime['code']}")
        builder.adjust(1)
        await message.answer(f"🔎 {len(results)} ta anime topildi. Yana nom yozishingiz mumkin:", reply_markup=builder.as_markup())
    else:
        await message.answer("❌ Hech narsa topilmadi. Boshqa nom yozib ko'ring:")


async def process_anime_info_search(message: types.Message):
    """user_data['action'] == 'anime_info_search' bo'lganda chaqiriladi"""
    user_id = message.from_user.id
    if message.text == "🔙 Orqaga":
        user_data.pop(user_id, None)
        await anime_search_menu(message)
        return

    query = message.text.strip()
    if len(query) < 2:
        await message.answer("❌ Kamida 2 ta harf yozing.")
        return

    from database import search_anime_info
    results = await search_anime_info(query, limit=10)
    if results:
        builder = InlineKeyboardBuilder()
        for info in results:
            name = info.get('name_uz') or info.get('name_en') or info.get('name_ru', '?')
            builder.button(text=f"📖 {name}", callback_data=f"view_ainfo:{info['id']}")
        builder.adjust(1)
        await message.answer(
            f"📚 <b>{len(results)}</b> ta anime topildi!\nBatafsil ko'rish uchun bosing:",
            parse_mode="HTML",
            reply_markup=builder.as_markup()
        )
    else:
        safe_query = query[:50]
        builder = InlineKeyboardBuilder()
        builder.button(text="📩 Adminlarga so'rov yuborish", callback_data=f"ainfo_request:{safe_query}")
        builder.adjust(1)
        await message.answer(
            f"❌ <b>{html.escape(query)}</b> haqida ma'lumot topilmadi.\n\n"
            f"📩 Adminlarga so'rov yuborishingiz mumkin — ular bu anime haqida ma'lumot kiritadi.",
            parse_mode="HTML",
            reply_markup=builder.as_markup()
        )


async def process_auto_search(message: types.Message) -> bool:
    """
    Foydalanuvchi hech qanday buyruqsiz to'g'ridan-to'g'ri raqam yoki so'z yuborganda avto-qidiruv.
    Agar mos kelsa va qayta ishlansa True, aks holda False qaytaradi.
    """
    text = message.text
    if not text:
        return False

    text = text.strip()
    user_id = message.from_user.id
    is_admin = user_id in ADMINS

    auto_on = await get_auto_search_mode('admin' if is_admin else 'user')
    if not auto_on:
        return False

    # 1. To'g'ridan-to'g'ri raqam yuborilsa (Kod bo'yicha avto-qidiruv)
    if text.isdigit():
        if not is_admin:
            if await check_subscription(message, text):
                return True
        kino = await get_kino_by_code(text)
        if kino:
            if not is_admin and kino.get('anime_type') == 'vip':
                if not await is_user_vip(user_id):
                    vip_builder = InlineKeyboardBuilder()
                    vip_builder.button(text="💎 VIP olish", callback_data="open_vip_menu")
                    await message.answer(
                        f"🔒 <b>Ushbu anime VIP anime sifatida tanlangan!</b>\n\n"
                        f"Shu animeni ko'rish uchun VIP sotib oling.\n"
                        f"Pastdagi tugmani bosing:",
                        parse_mode="HTML",
                        reply_markup=vip_builder.as_markup()
                    )
                    return True
            await increment_stat(text, "init", user_id=user_id)
            await increment_stat(text, "searched", user_id=user_id)
            await send_reklama_post(user_id, text)
            return True
        return False

    # 2. Matn yuborilsa (Nomi bo'yicha avto-qidiruv)
    if len(text) >= 2:
        if not is_admin:
            if await check_subscription(message):
                return True
        results = await search_anime_by_name(text, limit=20)
        if results:
            builder = InlineKeyboardBuilder()
            for anime in results:
                builder.button(text=f"{anime['title']}", callback_data=f"select_anime:{anime['code']}")
            builder.adjust(1)
            await message.answer(f"🔎 {len(results)} ta anime topildi:", reply_markup=builder.as_markup())
            return True

    return False
