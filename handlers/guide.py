# -*- coding: utf-8 -*-
"""
handlers/guide.py
📖 Qo'llanma moduli (Admin va Foydalanuvchilar uchun)
"""

import logging
from aiogram import Router, F, types
from aiogram.utils.keyboard import InlineKeyboardBuilder
from config import ADMINS

logger = logging.getLogger(__name__)
router = Router()

@router.message(F.text == "📖 Qo'llanma")
async def qollanma_menu(message: types.Message):
    # Admin bo'lsa — admin qo'llanma
    if message.from_user.id in ADMINS:
        text = (
            "━━━━━━━━━━━━━━━━━━━━\n"
            "📖 <b>ADMIN QO'LLANMASI</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            "Qanday tushuntirish kerak?"
        )
        builder = InlineKeyboardBuilder()
        builder.button(text="⚡ Qisqa tushuntirish", callback_data="aqoll:qisqa")
        builder.button(text="📘 Batafsil tushuntirish", callback_data="aqoll:batafsil")
        builder.adjust(1)
        await message.answer(text, parse_mode="HTML", reply_markup=builder.as_markup())
        return

    # Oddiy user — user qo'llanma
    text = (
        "━━━━━━━━━━━━━━━━━━━━\n"
        "📖 <b>BOT QO'LLANMASI</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "Qanday tushuntirish kerak?"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="⚡ Qisqa tushuntirish", callback_data="qoll:qisqa")
    builder.button(text="📘 Batafsil tushuntirish", callback_data="qoll:batafsil")
    builder.adjust(1)
    await message.answer(text, parse_mode="HTML", reply_markup=builder.as_markup())


# ============================================================
# 📖 ADMIN QO'LLANMA CALLBACK'LARI
# ============================================================

# --- ADMIN QISQA ---
@router.callback_query(F.data == "aqoll:qisqa")
async def admin_qollanma_qisqa(call: types.CallbackQuery):
    text = (
        "━━━━━━━━━━━━━━━━━━━━\n"
        "⚡ <b>ADMIN QISQA QO'LLANMA</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "📡 <b>Kanal boshqaruvi</b>\n"
        "Majburiy obuna kanallari qo'shish/o'chirish\n\n"
        "📄 <b>Kodlar ro'yxati</b>\n"
        "Barcha anime kodlarini ko'rish\n\n"
        "🎬 <b>Anime yuklash</b>\n"
        "Yangi anime qo'shish — nom, rasm, video yuborish\n\n"
        "📊 <b>Statistika</b>\n"
        "Foydalanuvchilar, animelar, VIP soni\n\n"
        "👥 <b>Adminlar</b>\n"
        "Admin qo'shish/o'chirish/ro'yxat\n\n"
        "✉️ <b>Xabar yuborish</b>\n"
        "Barcha foydalanuvchilarga broadcast xabar\n\n"
        "📤 <b>Post qilish</b>\n"
        "Kanallarga post yuborish\n\n"
        "📋 <b>Kodlar paneli</b>\n"
        "Kod o'chirish, tahrirlash, statistika\n\n"
        "🤖 <b>Bot paneli</b>\n"
        "Bot holati, sozlamalar\n\n"
        "🎬 <b>Qism post qilish</b>\n"
        "Anime qismlarini kanallarga post qilish\n\n"
        
        "━━━━━━━━━━━━━━━━━━━━"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll:back")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()


# --- ADMIN BATAFSIL ---
@router.callback_query(F.data == "aqoll:batafsil")
async def admin_qollanma_batafsil(call: types.CallbackQuery):
    text = (
        "━━━━━━━━━━━━━━━━━━━━\n"
        "📘 <b>ADMIN BATAFSIL QO'LLANMA</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "Bo'limni tanlang:"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="📡 Kanal boshqaruvi", callback_data="aqoll_d:kanal")
    builder.button(text="🎬 Anime yuklash", callback_data="aqoll_d:yuklash")
    builder.button(text="📊 Statistika", callback_data="aqoll_d:stat")
    builder.button(text="👥 Adminlar", callback_data="aqoll_d:adminlar")
    builder.button(text="✉️ Xabar yuborish", callback_data="aqoll_d:xabar")
    builder.button(text="📤 Post qilish", callback_data="aqoll_d:post")
    builder.button(text="📋 Kodlar paneli", callback_data="aqoll_d:kodlar")
    builder.button(text="🤖 Bot paneli", callback_data="aqoll_d:botpanel")
    builder.button(text="🔙 Orqaga", callback_data="aqoll:back")
    builder.adjust(2, 2, 2, 2, 1, 1)
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()


@router.callback_query(F.data == "aqoll:back")
async def admin_qollanma_back(call: types.CallbackQuery):
    text = (
        "━━━━━━━━━━━━━━━━━━━━\n"
        "📖 <b>ADMIN QO'LLANMASI</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "Qanday tushuntirish kerak?"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="⚡ Qisqa tushuntirish", callback_data="aqoll:qisqa")
    builder.button(text="📘 Batafsil tushuntirish", callback_data="aqoll:batafsil")
    builder.adjust(1)
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()


# --- ADMIN BATAFSIL BO'LIMLAR ---

# ===== 📡 KANAL BOSHQARUVI =====
@router.callback_query(F.data == "aqoll_d:kanal")
async def aqoll_kanal(call: types.CallbackQuery):
    text = (
        "━━━━━━━━━━━━━━━━━━━━\n"
        "📡 <b>KANAL BOSHQARUVI</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "3 xil kanal turi bor. Tanlang:"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="📢 Majburiy obuna", callback_data="aqoll_k:sub")
    builder.button(text="📌 Asosiy kanallar", callback_data="aqoll_k:main")
    builder.button(text="🔗 Instagram va boshqa", callback_data="aqoll_k:extra")
    builder.button(text="🔙 Orqaga", callback_data="aqoll:batafsil")
    builder.adjust(1)
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_k:sub")
async def aqoll_k_sub(call: types.CallbackQuery):
    text = (
        "📢 <b>Majburiy obuna kanallari</b>\n\n"
        "User shu kanallarga obuna bo\'lmasa — bot ishlamaydi.\n\n"
        "➕ <b>Qo\'shish</b>\n"
        "1. \"📡 Kanal boshqaruvi\" → \"📢 Majburiy obuna\" → \"➕ Qo\'shish\"\n"
        "2. Kanal username yozing (masalan: @kanal_nomi)\n"
        "3. Bot kanal mavjudligini tekshiradi\n"
        "4. ✅ Kanal ro\'yxatga qo\'shiladi\n\n"
        "📋 <b>Ro\'yxat</b>\n"
        "Barcha majburiy obuna kanallarini ko\'rsatadi\n\n"
        "❌ <b>O\'chirish</b>\n"
        "1. Ro\'yxatdan kanalni tanlang\n"
        "2. Kanal o\'chiriladi\n\n"
        "⚠️ Kanal noto\'g\'ri yoki bot admin emas — avtomatik o\'chadi"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_d:kanal")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_k:main")
async def aqoll_k_main(call: types.CallbackQuery):
    text = (
        "📌 <b>ASOSIY KANALLAR</b>\n\n"
        "<b>Bu nima?</b>\n"
        "Anime post qilinadigan kanallar. \"📤 Post qilish\"\n"
        "bosilganda shu kanallarga yuboriladi.\n\n"
        "<b>Qanday ishlatiladi:</b>\n\n"
        "➕ <b>Qo\'shish:</b>\n"
        "1. \"📡 Kanal boshqaruvi\" → \"📌 Asosiy kanallar\" → \"➕\"\n"
        "2. Kanal username yozing (masalan: @kanal_nomi)\n"
        "3. Bot kanal mavjudligini tekshiradi\n"
        "4. Kanal ro\'yxatga qo\'shiladi\n\n"
        "📋 <b>Ro\'yxat:</b>\n"
        "Barcha asosiy kanallar ko\'rinadi.\n\n"
        "❌ <b>O\'chirish:</b>\n"
        "Ro\'yxatdan kanalni tanlab o\'chirasiz.\n\n"
        "⚠️ <i>Bot kanalda admin bo\'lishi kerak!</i>"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_d:kanal")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_k:extra")
async def aqoll_k_extra(call: types.CallbackQuery):
    text = (
        "🔗 <b>INSTAGRAM VA BOSHQA LINKLAR</b>\n\n"
        "<b>Bu nima?</b>\n"
        "Qo\'shimcha ijtimoiy tarmoq havolalari.\n"
        "Instagram, YouTube, Telegram va boshqa linklar.\n"
        "Userlar profilda yoki botda ko\'radi.\n\n"
        "<b>Qanday ishlatiladi:</b>\n\n"
        "➕ <b>Qo\'shish:</b>\n"
        "1. \"📡 Kanal boshqaruvi\" → \"🔗 Instagram\" → \"➕\"\n"
        "2. Link nomini yozing (masalan: Instagram)\n"
        "3. Havolani yozing (masalan: https://instagram.com/...)\n"
        "4. Ro\'yxatga qo\'shiladi\n\n"
        "📋 <b>Ro\'yxat:</b>\n"
        "Barcha qo\'shilgan linklar ko\'rinadi.\n\n"
        "❌ <b>O\'chirish:</b>\n"
        "Keraksiz linkni tanlab o\'chirasiz."
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_d:kanal")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()


# ===== 🎬 ANIME YUKLASH =====
@router.callback_query(F.data == "aqoll_d:yuklash")
async def aqoll_yuklash(call: types.CallbackQuery):
    text = (
        "━━━━━━━━━━━━━━━━━━━━\n"
        "🎬 <b>ANIME YUKLASH</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "1. \"🎬 Anime yuklash\" tugmasini bosing\n"
        "2. Anime nomini yozing (masalan: Naruto)\n"
        "3. Anime rasmini (poster) yuboring\n"
        "4. Videolarni ketma-ket yuboring\n"
        "   Bot har birini sanaydi: \"1-qism qo\'shildi\"\n"
        "5. Barcha videolarni yuborgach <code>/done</code> bosing\n"
        "6. Bot anime turini so\'raydi (Ongoing/Tugallangan)\n"
        "7. Anime bazaga saqlanadi va kod beriladi\n\n"
        "💡 Video ustiga avtomatik rasm (thumbnail) qo\'yiladi"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll:batafsil")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()


# ===== 📊 STATISTIKA =====
@router.callback_query(F.data == "aqoll_d:stat")
async def aqoll_stat(call: types.CallbackQuery):
    text = (
        "━━━━━━━━━━━━━━━━━━━━\n"
        "📊 <b>STATISTIKA</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "<b>Bu nima?</b>\n"
        "Bot haqida to\'liq raqamli ma\'lumot.\n"
        "Bir tugma bilan barcha statistikani ko\'rasiz.\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. Admin panelda \"📊 Statistika\" tugmasini bosing\n"
        "2. Bot quyidagilarni ko\'rsatadi:\n"
        "   • 👥 Jami foydalanuvchilar soni\n"
        "   • 📅 Bugun qo\'shilganlar soni\n"
        "   • 🎬 Jami animelar soni\n"
        "   • 📹 Jami qismlar soni\n"
        "   • 💎 VIP foydalanuvchilar soni\n\n"
        "💡 <i>Har kuni bir marta tekshirib turing!</i>"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll:batafsil")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()


# ===== 👥 ADMINLAR =====
@router.callback_query(F.data == "aqoll_d:adminlar")
async def aqoll_adminlar(call: types.CallbackQuery):
    text = (
        "━━━━━━━━━━━━━━━━━━━━\n"
        "👥 <b>ADMINLAR</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "Ichidagi buyruqni tanlang:"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="➕ Admin qo\'shish", callback_data="aqoll_a:add")
    builder.button(text="➖ Admin o\'chirish", callback_data="aqoll_a:del")
    builder.button(text="🔄 Tur o\'zgartirish", callback_data="aqoll_a:type")
    builder.button(text="👥 Ro\'yxat", callback_data="aqoll_a:list")
    builder.button(text="🔙 Orqaga", callback_data="aqoll:batafsil")
    builder.adjust(2, 2, 1)
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_a:add")
async def aqoll_a_add(call: types.CallbackQuery):
    text = ("➕ <b>ADMIN QO\'SHISH</b>\n\n"
        "<b>Bu nima?</b>\n"
        "Yangi odamni admin qilish. Admin bo\'lgan odam\n"
        "bot panelidan foydalana oladi.\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. \"👥 Adminlar\" → \"➕ Admin qo\'shish\" ni bosing\n"
        "2. Yangi admin bo\'ladigan odamning Telegram ID sini yozing\n"
        "3. Bot shu odamni admin qiladi\n\n"
        "⚠️ <b>Eslatma:</b>\n"
        "• Faqat ASOSI admin boshqa admin qo\'sha oladi\n"
        "• ID ni bilish uchun: odamga @userinfobot ga /start\n"
        "  yozdiring — ID chiqadi")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_d:adminlar")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_a:del")
async def aqoll_a_del(call: types.CallbackQuery):
    text = ("➖ <b>ADMIN O\'CHIRISH</b>\n\n"
        "<b>Bu nima?</b>\n"
        "Adminni adminlik huquqidan mahrum qilish.\n"
        "O\'chirilgan odam oddiy user bo\'lib qoladi.\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. \"👥 Adminlar\" → \"➖ Admin o\'chirish\" ni bosing\n"
        "2. O\'chirmoqchi bo\'lgan admin ID sini yozing\n"
        "3. Adminlik huquqi olib tashlanadi\n\n"
        "⚠️ <b>Eslatma:</b>\n"
        "• ASOSI adminni o\'chirib bo\'lmaydi\n"
        "• Faqat ASOSI admin boshqalarni o\'chira oladi")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_d:adminlar")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_a:type")
async def aqoll_a_type(call: types.CallbackQuery):
    text = ("🔄 <b>ADMIN TURINI O\'ZGARTIRISH</b>\n\n"
        "<b>Bu nima?</b>\n"
        "Adminning turini (darajasini) o\'zgartirish.\n"
        "Har bir tur turlicha huquqqa ega.\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. \"👥 Adminlar\" → \"🔄 Tur o\'zgartirish\" ni bosing\n"
        "2. Admin ID sini yozing\n"
        "3. Yangi turni tanlang\n\n"
        "<b>Admin turlari:</b>\n"
        "• <b>ASOSI</b> — to\'liq huquq (admin qo\'shish/o\'chirish)\n"
        "• <b>SECRET</b> — yashirin admin (userlar ko\'rmaydi)\n"
        "• <b>START</b> — oddiy admin (asosiy funksiyalar)\n\n"
        "💡 <i>Ishonchli odamga ASOSI, yangi adminga\n"
        "START bering</i>")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_d:adminlar")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_a:list")
async def aqoll_a_list(call: types.CallbackQuery):
    text = ("👥 <b>ADMINLAR RO\'YXATI</b>\n\n"
        "<b>Bu nima?</b>\n"
        "Botdagi barcha adminlar ro\'yxatini ko\'rish.\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. \"👥 Adminlar\" → \"👥 Ro\'yxat\" ni bosing\n"
        "2. Barcha adminlar ko\'rinadi:\n"
        "   • Admin ID raqami\n"
        "   • Admin ismi\n"
        "   • Admin turi (ASOSI/SECRET/START)\n\n"
        "💡 <i>Kimlar admin ekanini tekshirish uchun\n"
        "ishlatiladi</i>")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_d:adminlar")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()


# ===== ✉️ XABAR YUBORISH =====
@router.callback_query(F.data == "aqoll_d:xabar")
async def aqoll_xabar(call: types.CallbackQuery):
    text = (
        "━━━━━━━━━━━━━━━━━━━━\n"
        "✉️ <b>XABAR YUBORISH</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "Kimga yuborish? Tanlang:"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="👤 Bitta userga", callback_data="aqoll_x:bitta")
    builder.button(text="👥 Barchaga", callback_data="aqoll_x:barcha")
    builder.button(text="💎 VIP larga", callback_data="aqoll_x:vip")
    builder.button(text="⭐️ Oddiy userlarga", callback_data="aqoll_x:oddiy")
    builder.button(text="🔙 Orqaga", callback_data="aqoll:batafsil")
    builder.adjust(2, 2, 1)
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_x:bitta")
async def aqoll_x_bitta(call: types.CallbackQuery):
    text = ("👤 <b>BITTA FOYDALANUVCHIGA</b>\n\n"
        "<b>Bu nima?</b>\n"
        "Aniq bir foydalanuvchiga xabar yuborish.\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. \"✉️ Xabar yuborish\" → \"👤 Bitta foydalanuvchiga\"\n"
        "2. User Telegram ID sini yozing\n"
        "3. Xabar yozing (matn, rasm yoki video)\n"
        "4. Bot shu userga yuboradi\n\n"
        "💡 <i>ID ni bilish uchun: user profilida yoki\n"
        "admin panelda ko\'ring</i>")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_d:xabar")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_x:barcha")
async def aqoll_x_barcha(call: types.CallbackQuery):
    text = ("👥 <b>BARCHA FOYDALANUVCHILARGA</b>\n\n"
        "<b>Bu nima?</b>\n"
        "Botdagi BARCHA userlarga bir vaqtda xabar\n"
        "yuborish (ommaviy xabar).\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. \"✉️ Xabar yuborish\" → \"👥 Barchaga\" ni bosing\n"
        "2. Xabar yozing (matn, rasm yoki video)\n"
        "3. Bot barcha userlarga ketma-ket yuboradi\n"
        "4. Yuborilgan/yuborilmagan soni ko\'rsatiladi\n\n"
        "⚠️ <b>Eslatma:</b>\n"
        "• To\'xtatish: <code>/cancel</code> yozing\n"
        "• Ko\'p user bo\'lsa — biroz vaqt oladi\n"
        "• Botni blok qilgan userlarga yetmaydi")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_d:xabar")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_x:vip")
async def aqoll_x_vip(call: types.CallbackQuery):
    text = ("💎 <b>VIP FOYDALANUVCHILARGA</b>\n\n"
        "<b>Bu nima?</b>\n"
        "Faqat VIP statusli userlarga xabar yuborish.\n"
        "Oddiy userlar bu xabarni ko\'rmaydi.\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. \"✉️ Xabar yuborish\" → \"💎 VIP larga\" ni bosing\n"
        "2. Xabar yozing (matn, rasm yoki video)\n"
        "3. Faqat VIP userlarga yuboriladi\n\n"
        "💡 <i>VIP userlarga maxsus aksiya yoki yangilik\n"
        "yuborish uchun ishlatiladi</i>")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_d:xabar")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_x:oddiy")
async def aqoll_x_oddiy(call: types.CallbackQuery):
    text = ("⭐️ <b>ODDIY FOYDALANUVCHILARGA</b>\n\n"
        "<b>Bu nima?</b>\n"
        "Faqat VIP bo\'lmagan (oddiy) userlarga xabar\n"
        "yuborish. VIP userlar bu xabarni ko\'rmaydi.\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. \"✉️ Xabar yuborish\" → \"⭐️ Oddiy userlarga\" ni bosing\n"
        "2. Xabar yozing (matn, rasm yoki video)\n"
        "3. Faqat oddiy userlarga yuboriladi\n\n"
        "💡 <i>VIP olishga undash yoki reklama uchun\n"
        "ishlatiladi</i>")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_d:xabar")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()


# ===== 📤 POST QILISH =====
@router.callback_query(F.data == "aqoll_d:post")
async def aqoll_post(call: types.CallbackQuery):
    text = (
        "━━━━━━━━━━━━━━━━━━━━\n"
        "📤 <b>POST QILISH</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "1. \"📤 Post qilish\" tugmasini bosing\n"
        "2. Anime kodini kiriting (masalan: 50)\n"
        "3. Barcha asosiy kanallarga post yuboriladi\n"
        "4. Post: anime rasmi, nomi, kod, \"Tomosha qilish\" tugmasi")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll:batafsil")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()


# ===== 📋 KODLAR PANELI =====
@router.callback_query(F.data == "aqoll_d:kodlar")
async def aqoll_kodlar(call: types.CallbackQuery):
    text = (
        "━━━━━━━━━━━━━━━━━━━━\n"
        "📋 <b>KODLAR PANELI</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "Ichidagi buyruqni tanlang:"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="❌ Kodni o\'chirish", callback_data="aqoll_kp:del")
    builder.button(text="🔄 Kodni tahrirlash", callback_data="aqoll_kp:edit")
    builder.button(text="📈 Kod statistikasi", callback_data="aqoll_kp:stat")
    builder.button(text="✏️ Postni tahrirlash", callback_data="aqoll_kp:pedit")
    builder.button(text="🎬 Anime turi", callback_data="aqoll_kp:type")
    builder.button(text="➕ Qism qo\'shish", callback_data="aqoll_kp:addpart")
    builder.button(text="🔙 Orqaga", callback_data="aqoll:batafsil")
    builder.adjust(2, 2, 1, 1)
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_kp:del")
async def aqoll_kp_del(call: types.CallbackQuery):
    text = ("❌ <b>KODNI O\'CHIRISH</b>\n\n"
        "<b>Bu nima?</b>\n"
        "Animeni butunlay bazadan o\'chirish.\n"
        "Anime va uning barcha qismlari o\'chadi.\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. \"📋 Kodlar paneli\" → \"❌ Kodni o\'chirish\" ni bosing\n"
        "2. O\'chirmoqchi bo\'lgan anime kodini yozing (masalan: 50)\n"
        "3. Bot anime ma\'lumotini ko\'rsatadi va tasdiqlash so\'raydi\n"
        "4. ✅ Tasdiqlasangiz — anime barcha qismlari bilan o\'chadi\n"
        "5. ❌ Rad etsangiz — hech narsa o\'chmaydi\n\n"
        "⚠️ <b>Diqqat:</b> O\'chirilgan anime qayta tiklanmaydi!\n"
        "Avval bazani zaxiralang!")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_d:kodlar")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_kp:edit")
async def aqoll_kp_edit(call: types.CallbackQuery):
    text = ("🔄 <b>KODNI TAHRIRLASH</b>\n\n"
        "<b>Bu nima?</b>\n"
        "Anime nomini o\'zgartirish. Kod raqami\n"
        "o\'zgarmaydi, faqat nom yangilanadi.\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. \"📋 Kodlar paneli\" → \"🔄 Kodni tahrirlash\" ni bosing\n"
        "2. Anime kodini yozing (masalan: 50)\n"
        "3. Bot hozirgi nomni ko\'rsatadi\n"
        "4. Yangi nomni kiriting\n"
        "5. Anime nomi yangilanadi\n\n"
        "💡 <i>Nom xato yozilgan bo\'lsa yoki\n"
        "o\'zbekchaga o\'girmoqchi bo\'lsangiz</i>")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_d:kodlar")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_kp:stat")
async def aqoll_kp_stat(call: types.CallbackQuery):
    text = ("📈 <b>KOD STATISTIKASI</b>\n\n"
        "<b>Bu nima?</b>\n"
        "Bitta anime haqida batafsil statistika ko\'rish.\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. \"📋 Kodlar paneli\" → \"📈 Kod statistikasi\" ni bosing\n"
        "2. Anime kodini yozing (masalan: 50)\n"
        "3. Bot ko\'rsatadi:\n"
        "   • Anime nomi\n"
        "   • Necha marta izlangani\n"
        "   • Qismlar soni\n"
        "   • Anime turi (Ongoing/Tugallangan)\n\n"
        "💡 <i>Qaysi anime mashhur ekanini bilish uchun</i>")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_d:kodlar")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_kp:pedit")
async def aqoll_kp_pedit(call: types.CallbackQuery):
    text = ("✏️ <b>POSTNI TAHRIRLASH</b>\n\n"
        "<b>Bu nima?</b>\n"
        "Kanalga yuborilgan anime postini yangilash.\n"
        "Nom, rasm yoki qismlar soni o\'zgarganda ishlatiladi.\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. \"📋 Kodlar paneli\" → \"✏️ Postni tahrirlash\" ni bosing\n"
        "2. Anime kodini yozing (masalan: 50)\n"
        "3. Kanaldagi post avtomatik yangilanadi\n\n"
        "💡 <i>Yangi qism qo\'shgandan keyin postni\n"
        "yangilash uchun ishlatiladi</i>")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_d:kodlar")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_kp:type")
async def aqoll_kp_type(call: types.CallbackQuery):
    text = ("🎬 <b>ANIME TURINI O\'ZGARTIRISH</b>\n\n"
        "<b>Bu nima?</b>\n"
        "Animening holatini (turini) o\'zgartirish.\n"
        "Ongoing → Tugallangan yoki aksincha.\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. \"📋 Kodlar paneli\" → \"🎬 Anime turi\" ni bosing\n"
        "2. Anime kodini yozing (masalan: 50)\n"
        "3. Hozirgi tur ko\'rsatiladi\n"
        "4. Yangi turni tanlang:\n"
        "   • <b>Ongoing</b> — hali chiqayotgan anime\n"
        "   • <b>Tugallangan</b> — barcha qismlari chiqqan\n\n"
        "💡 <i>Anime tugaganda Tugallangan ga o\'zgartiring</i>")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_d:kodlar")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_kp:addpart")
async def aqoll_kp_addpart(call: types.CallbackQuery):
    text = ("➕ <b>QISM QO\'SHISH</b>\n\n"
        "<b>Bu nima?</b>\n"
        "Mavjud animega yangi qism (video) qo\'shish.\n"
        "Masalan: 10-qism chiqqan, 11-qismni qo\'shish.\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. \"📋 Kodlar paneli\" → \"➕ Qism qo\'shish\" ni bosing\n"
        "2. Anime kodini yozing (masalan: 50)\n"
        "3. Yangi videolarni ketma-ket yuboring\n"
        "   Bot har birini sanaydi: \"11-qism qo\'shildi\"\n"
        "4. Barcha videolarni yuborgach <code>/done</code> yozing\n"
        "5. Yangi qismlar bazaga saqlanadi\n\n"
        "💡 <i>Qo\'shgandan keyin postni tahrirlashni\n"
        "unutmang!</i>")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_d:kodlar")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()


# ===== 🤖 BOT PANELI =====
@router.callback_query(F.data == "aqoll_d:botpanel")
async def aqoll_botpanel(call: types.CallbackQuery):
    text = (
        "━━━━━━━━━━━━━━━━━━━━\n"
        "🤖 <b>BOT PANELI</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "Ichidagi bo\'limni tanlang:"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="🤖 Bot holati", callback_data="aqoll_bp:holat")
    builder.button(text="🗄 Bazalar", callback_data="aqoll_bp:baza")
    builder.button(text="💎 VIP boshqaruvi", callback_data="aqoll_bp:vip")
    builder.button(text="🎬 Anime statusi", callback_data="aqoll_bp:astatus")
    builder.button(text="⚙️ Sozlamalar", callback_data="aqoll_bp:sozlama")
#     builder.button(text="🖼 Video va Rasm", callback_data="aqoll_bp:videorasm")
    builder.button(text="🔙 Orqaga", callback_data="aqoll:batafsil")
    builder.adjust(2, 2, 1, 1)
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

# --- BOT HOLATI ---
@router.callback_query(F.data == "aqoll_bp:holat")
async def aqoll_bp_holat(call: types.CallbackQuery):
    text = ("━━━━━━━━━━━━━━━━━━━━\n🤖 <b>BOT HOLATI</b>\n━━━━━━━━━━━━━━━━━━━━\n\nIchidagi buyruqni tanlang:")
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Botni yoqish", callback_data="aqoll_bh:on")
    builder.button(text="⛔️ Botni o\'chirish", callback_data="aqoll_bh:off")
    builder.button(text="🚫 User ban", callback_data="aqoll_bh:ban")
    builder.button(text="✅ Unban", callback_data="aqoll_bh:unban")
    builder.button(text="📋 Ban ro\'yxati", callback_data="aqoll_bh:banlist")
    builder.button(text="🔙 Orqaga", callback_data="aqoll_d:botpanel")
    builder.adjust(2, 2, 1, 1)
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_bh:on")
async def aqoll_bh_on(call: types.CallbackQuery):
    text = ("✅ <b>BOTNI YOQISH</b>\n\n"
        "<b>Bu nima?</b>\n"
        "Botni barcha foydalanuvchilar uchun qayta yoqish.\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. \"🤖 Bot holati\" → \"✅ Botni yoqish\" ni bosing\n"
        "2. Bot barcha userlar uchun ishlaydi\n\n"
        "💡 <i>Texnik ishlar tugagandan keyin yoqing</i>")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_bp:holat")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_bh:off")
async def aqoll_bh_off(call: types.CallbackQuery):
    text = ("⛔️ <b>BOTNI O\'CHIRISH</b>\n\n"
        "<b>Bu nima?</b>\n"
        "Botni vaqtincha to\'xtatish. Userlar foydalana\n"
        "olmaydi, faqat adminlar ishlata oladi.\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. \"🤖 Bot holati\" → \"⛔️ Botni o\'chirish\" ni bosing\n"
        "2. Bot faqat adminlar uchun ishlaydi\n"
        "3. Userlar \"Bot to\'xtatilgan\" xabarini ko\'radi\n\n"
        "💡 <i>Texnik ishlar yoki yangilanish paytida\n"
        "ishlatiladi. Ishni tugatgach yoqishni unutmang!</i>")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_bp:holat")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_bh:ban")
async def aqoll_bh_ban(call: types.CallbackQuery):
    text = ("🚫 <b>USER BAN QILISH</b>\n\n"
        "<b>Bu nima?</b>\n"
        "Bitta foydalanuvchini botdan bloklash.\n"
        "Ban qilingan odam botni ishlata olmaydi.\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. \"🤖 Bot holati\" → \"🚫 User ban\" ni bosing\n"
        "2. Ban qilmoqchi bo\'lgan User ID sini yozing\n"
        "3. Shu user botni ishlata olmay qoladi\n\n"
        "💡 <i>Spam yoki noto\'g\'ri harakatlar uchun\n"
        "ishlatiladi</i>")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_bp:holat")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_bh:unban")
async def aqoll_bh_unban(call: types.CallbackQuery):
    text = ("✅ <b>USER BANDAN CHIQARISH</b>\n\n"
        "<b>Bu nima?</b>\n"
        "Banlangan foydalanuvchini qayta ruxsat berish.\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. \"🤖 Bot holati\" → \"✅ Unban\" ni bosing\n"
        "2. Bandan chiqarmoqchi bo\'lgan User ID sini yozing\n"
        "3. Ban olib tashlanadi — user yana botni ishlata oladi\n\n"
        "💡 <i>Xato ban qilgan bo\'lsangiz — shu bilan\n"
        "tuzatasiz</i>")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_bp:holat")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_bh:banlist")
async def aqoll_bh_banlist(call: types.CallbackQuery):
    text = ("📋 <b>BANLANGAN USERLAR</b>\n\n"
        "<b>Bu nima?</b>\n"
        "Botdan banlangan barcha foydalanuvchilar ro\'yxati.\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. \"🤖 Bot holati\" → \"📋 Ban ro\'yxati\" ni bosing\n"
        "2. Barcha banlangan userlar ko\'rinadi:\n"
        "   • User ID raqami\n"
        "   • User ismi\n\n"
        "💡 <i>Kimlarni ban qilganingizni tekshirish uchun</i>")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_bp:holat")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

# --- BAZALAR ---
@router.callback_query(F.data == "aqoll_bp:baza")
async def aqoll_bp_baza(call: types.CallbackQuery):
    text = ("━━━━━━━━━━━━━━━━━━━━\n🗄 <b>BAZALAR</b>\n━━━━━━━━━━━━━━━━━━━━\n\nIchidagi buyruqni tanlang:")
    builder = InlineKeyboardBuilder()
    builder.button(text="📥 Baza olish", callback_data="aqoll_bz:get")
    builder.button(text="📤 Baza yuklash", callback_data="aqoll_bz:load")
    builder.button(text="👥 User qo\'shish", callback_data="aqoll_bz:adduser")
    builder.button(text="🔙 Orqaga", callback_data="aqoll_d:botpanel")
    builder.adjust(2, 1, 1)
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_bz:get")
async def aqoll_bz_get(call: types.CallbackQuery):
    text = (
        "📥 <b>Baza olish</b>\n\n"
        "\"🗄 Bazalar\" → \"📥 Baza olish\" ichida:\n\n"
        "📦 <b>Full baza olish</b> — barcha ma'lumotlar (userlar, animelar, kanallar, adminlar)\n"
        "👥 <b>Userlar baza olish</b> — faqat foydalanuvchilar\n"
        "🎬 <b>Animelar baza olish</b> — faqat animelar\n\n"
        "💡 Zaxira nusxa sifatida saqlang"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_bp:baza")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_bz:load")
async def aqoll_bz_load(call: types.CallbackQuery):
    text = ("📤 <b>BAZA YUKLASH</b>\n\n"
        "<b>Bu nima?</b>\n"
        "Zaxira nusxadan bazani qayta tiklash.\n"
        "Oldin olingan JSON faylni yuborasiz.\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. \"🗄 Bazalar\" → \"📤 Baza yuklash\" ni bosing\n"
        "2. Oldin olingan JSON faylni yuboring\n"
        "3. Baza qayta tiklanadi\n\n"
        "⚠️ <b>Diqqat:</b>\n"
        "• Hozirgi baza o\'chadi va yangi bilan almashadi!\n"
        "• Avval hozirgi bazani zaxiralang!\n"
        "• Faqat bot yaratgan JSON faylni yuboring")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_bp:baza")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_bz:adduser")
async def aqoll_bz_adduser(call: types.CallbackQuery):
    text = ("👥 <b>User qo\'shish</b>\n\n1. \"🗄 Bazalar\" → \"👥 User qo\'shish\"\n2. User ID larni yozing (har biri yangi qatorda)\n3. Barchasi bazaga qo\'shiladi")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_bp:baza")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

# --- VIP BOSHQARUVI ---
@router.callback_query(F.data == "aqoll_bp:vip")
async def aqoll_bp_vip(call: types.CallbackQuery):
    text = ("━━━━━━━━━━━━━━━━━━━━\n💎 <b>VIP BOSHQARUVI</b>\n━━━━━━━━━━━━━━━━━━━━\n\nIchidagi buyruqni tanlang:")
    builder = InlineKeyboardBuilder()
    builder.button(text="➕ VIP berish", callback_data="aqoll_vp:give")
    builder.button(text="❌ VIP olish", callback_data="aqoll_vp:remove")
    builder.button(text="💳 Karta", callback_data="aqoll_vp:card")
    builder.button(text="💵 Pul qo\'shish", callback_data="aqoll_vp:addm")
    builder.button(text="💸 Pul olish", callback_data="aqoll_vp:delm")
    builder.button(text="💰 VIP narxi", callback_data="aqoll_vp:price")
    builder.button(text="📋 VIP ro\'yxat", callback_data="aqoll_vp:list")
    builder.button(text="💳 To\'lov so\'rovlari", callback_data="aqoll_vp:pay")
    builder.button(text="👤 Profil ko\'rish", callback_data="aqoll_vp:profile")
    builder.button(text="🔙 Orqaga", callback_data="aqoll_d:botpanel")
    builder.adjust(2, 2, 2, 2, 1, 1)
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_vp:give")
async def aqoll_vp_give(call: types.CallbackQuery):
    text = ("➕ <b>VIP berish</b>\n\n1. \"💎 VIP boshqaruvi\" → \"➕ VIP berish\"\n2. User ID yozing\n3. Muddat tanlang (1/3/6 oy)\n4. Userga VIP beriladi")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_bp:vip")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_vp:remove")
async def aqoll_vp_remove(call: types.CallbackQuery):
    text = ("❌ <b>VIP olish</b>\n\n1. \"💎 VIP boshqaruvi\" → \"❌ VIP olish\"\n2. User ID yozing\n3. VIP olib tashlanadi")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_bp:vip")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_vp:card")
async def aqoll_vp_card(call: types.CallbackQuery):
    text = ("💳 <b>Karta boshqaruvi</b>\n\n1. \"💎 VIP boshqaruvi\" → \"💳 Karta\"\n2. Yangi karta raqamini yozing\n3. Userlar \"💳 Pul kiritish\" da shu kartani ko\'radi")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_bp:vip")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_vp:addm")
async def aqoll_vp_addm(call: types.CallbackQuery):
    text = ("💵 <b>Pul qo\'shish</b>\n\n1. \"💎 VIP boshqaruvi\" → \"💵 Pul qo\'shish\"\n2. User ID yozing\n3. Summa kiriting (masalan: 50000)\n4. Balansga qo\'shiladi")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_bp:vip")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_vp:delm")
async def aqoll_vp_delm(call: types.CallbackQuery):
    text = ("💸 <b>Pul olish</b>\n\n1. \"💎 VIP boshqaruvi\" → \"💸 Pul olish\"\n2. User ID yozing\n3. Summa kiriting\n4. Balansdan olinadi")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_bp:vip")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_vp:price")
async def aqoll_vp_price(call: types.CallbackQuery):
    text = ("💰 <b>VIP narxini belgilash</b>\n\n1. \"💎 VIP boshqaruvi\" → \"💰 VIP narxi\"\n2. Tarifni tanlang (1/3/6 oy)\n3. Yangi narxni kiriting")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_bp:vip")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_vp:list")
async def aqoll_vp_list(call: types.CallbackQuery):
    text = ("📋 <b>VIP userlar ro\'yxati</b>\n\n1. \"💎 VIP boshqaruvi\" → \"📋 VIP ro\'yxat\"\n2. Barcha VIP foydalanuvchilar va muddati ko\'rinadi")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_bp:vip")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_vp:pay")
async def aqoll_vp_pay(call: types.CallbackQuery):
    text = ("💳 <b>To\'lov so\'rovlari</b>\n\n1. \"💎 VIP boshqaruvi\" → \"💳 To\'lov so\'rovlari\"\n2. Userlar yuborgan cheklar ko\'rinadi\n3. ✅ Tasdiqlash — pul qo\'shiladi\n4. ❌ Rad etish — so\'rov o\'chadi")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_bp:vip")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_vp:profile")
async def aqoll_vp_profile(call: types.CallbackQuery):
    text = ("👤 <b>Profil ko\'rish</b>\n\n1. \"💎 VIP boshqaruvi\" → \"👤 Profillarni ko\'rish\"\n2. Ko\'rmoqchi bo\'lgan odam ID sini kiriting\n3. Profil ma\'lumotlari chiqadi")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_bp:vip")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

# --- ANIME STATUSI ---
@router.callback_query(F.data == "aqoll_bp:astatus")
async def aqoll_bp_astatus(call: types.CallbackQuery):
    text = ("━━━━━━━━━━━━━━━━━━━━\n🎬 <b>ANIME STATUSI</b>\n━━━━━━━━━━━━━━━━━━━━\n\n1. \"🤖 Bot paneli\" → \"🎬 Anime statusi\"\n2. Anime kodini kiriting\n3. Hozirgi status ko\'rinadi\n4. Ongoing/Tugallangan o\'zgartiring")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_d:botpanel")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

# --- SOZLAMALAR ---
@router.callback_query(F.data == "aqoll_bp:sozlama")
async def aqoll_bp_sozlama(call: types.CallbackQuery):
    text = ("━━━━━━━━━━━━━━━━━━━━\n⚙️ <b>SOZLAMALAR</b>\n━━━━━━━━━━━━━━━━━━━━\n\nIchidagi buyruqni tanlang:")
    builder = InlineKeyboardBuilder()
    builder.button(text="📋 Kodlar bo\'yicha", callback_data="aqoll_sz:kodlar")
    builder.button(text="🔢 Auto kod", callback_data="aqoll_sz:autokod")
    builder.button(text="🔒 Global Forward", callback_data="aqoll_sz:forward")
    builder.button(text="🔙 Orqaga", callback_data="aqoll_d:botpanel")
    builder.adjust(2, 1, 1)
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_sz:kodlar")
async def aqoll_sz_kodlar(call: types.CallbackQuery):
    text = ("📋 <b>Kodlar bo\'yicha</b>\n\n1. \"⚙️ Sozlamalar\" → \"📋 Kodlar bo\'yicha\"\n2. 📄 <b>Kodlar rejimi</b> — kodlar ko\'rinishini o\'zgartirish\n3. 📋 <b>Animeler rejimi</b> — animalar ro\'yxat ko\'rinishi")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_bp:sozlama")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_sz:autokod")
async def aqoll_sz_autokod(call: types.CallbackQuery):
    text = ("🔢 <b>Auto kod</b>\n\n1. \"⚙️ Sozlamalar\" → \"🔢 Auto kod\"\n2. Yoqilsa — yangi anime kodi avtomatik (1,2,3...)\n3. O\'chirilsa — admin o\'zi kod kiritadi")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_bp:sozlama")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_sz:forward")
async def aqoll_sz_forward(call: types.CallbackQuery):
    text = ("🔒 <b>Global Forward</b>\n\n1. \"⚙️ Sozlamalar\" → \"🔒 Global Forward\"\n2. Yoqilsa — userlar video forward qila olmaydi\n3. O\'chirilsa — forward mumkin\n\n💡 Kontentni himoya qilish uchun")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_bp:sozlama")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()


# --- VIDEO VA RASM ---
@router.callback_query(F.data == "aqoll_bp:videorasm")
async def aqoll_bp_videorasm(call: types.CallbackQuery):
    text = ("━━━━━━━━━━━━━━━━━━━━\n🖼 <b>VIDEO VA RASM</b>\n━━━━━━━━━━━━━━━━━━━━\n\nIchidagi buyruqni tanlang:")
    builder = InlineKeyboardBuilder()
    builder.button(text="🎥 Videoga rasm", callback_data="aqoll_vr:video")
    builder.button(text="🎬 Animega rasm", callback_data="aqoll_vr:anime")
    builder.button(text="🔙 Orqaga", callback_data="aqoll_d:botpanel")
    builder.adjust(2, 1)
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_vr:video")
async def aqoll_vr_video(call: types.CallbackQuery):
    text = ("🎥 <b>Videoga rasm qo\'yish</b>\n\n1. \"🖼 Video va Rasm\" → \"🎥 Videoga rasm\"\n2. Anime kodini kiriting\n3. Qaysi qism videosini tanlang\n4. Rasm (thumbnail) yuboring\n5. Video ustidagi ko\'rinish o\'zgaradi")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_bp:videorasm")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

@router.callback_query(F.data == "aqoll_vr:anime")
async def aqoll_vr_anime(call: types.CallbackQuery):
    text = ("🎬 <b>Animega rasm qo\'yish</b>\n\n1. \"🖼 Video va Rasm\" → \"🎬 Animega rasm\"\n2. Anime kodini kiriting\n3. Yangi poster rasm yuboring\n4. Anime asosiy rasmi o\'zgaradi")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll_bp:videorasm")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()


# ===== 🎬 QISM POST QILISH =====
@router.callback_query(F.data == "aqoll_d:qismpost")
async def aqoll_qismpost(call: types.CallbackQuery):
    text = ("━━━━━━━━━━━━━━━━━━━━\n🎬 <b>QISM POST QILISH</b>\n━━━━━━━━━━━━━━━━━━━━\n\n"
        "1. \"🎬 Qism post qilish\" tugmasini bosing\n"
        "2. Anime kodini kiriting (masalan: 50)\n"
        "3. Qaysi qismlarni post qilishni tanlang\n"
        "4. Bot kanallarga yuboradi\n\n"
        "💡 Yangi qism qo\'shgandan keyin ishlatiladi")
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="aqoll:batafsil")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()




# ============================================================
# 📖 USER QO'LLANMA CALLBACK'LARI
# ============================================================

# --- QISQA TUSHUNTIRISH ---
@router.callback_query(F.data == "qoll:qisqa")
async def qollanma_qisqa(call: types.CallbackQuery):
    text = (
        "━━━━━━━━━━━━━━━━━━━━\n"
        "⚡ <b>QISQA QO'LLANMA</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"

        "🔍 <b>Anime izlash</b>\n"
        "Animeni nomi, kodi, janri bo'yicha qidirasiz.\n"
        "Tasodifiy yoki TOP 10 ham bor.\n"
        "Anime haqida to'liq ma'lumot olish mumkin.\n\n"

        "🎞 <b>Barcha animelar</b>\n"
        "Hozir chiqayotgan (Ongoing) yoki tugallangan\n"
        "animalarni ko'rasiz. VIP animelar faqat VIP uchun.\n\n"

        "👤 <b>Profil</b>\n"
        "ID, ism, status (Oddiy/VIP/Admin) ko'rinadi.\n"
        "Balans va VIP xaridlar soni ham bor.\n"
        "Ichida \"Pul kiritish\" tugmasi bor.\n\n"

        "💎 <b>VIP olish</b>\n"
        "Tarifni tanlang → balansdan to'lang.\n"
        "VIP: barcha animelar.\n\n"

        "💵 <b>Reklama va Homiylik</b>\n"
        "Reklama berish va homiylik haqida ma'lumot.\n\n"

        "✉️ <b>Admin bilan bog'lanish</b>\n"
        "Xabar yozing → admin javob beradi.\n\n"
        "━━━━━━━━━━━━━━━━━━━━"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="qoll:back")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()


# --- BATAFSIL TUSHUNTIRISH ---
@router.callback_query(F.data == "qoll:batafsil")
async def qollanma_batafsil(call: types.CallbackQuery):
    text = (
        "━━━━━━━━━━━━━━━━━━━━\n"
        "📘 <b>BATAFSIL QO'LLANMA</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "Bo'limni tanlang:"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="🔍 Anime izlash", callback_data="qoll_d:izlash")
    builder.button(text="🎞 Barcha animelar", callback_data="qoll_d:barcha")
    builder.button(text="👤 Profil va balans", callback_data="qoll_d:profil")
    builder.button(text="💎 VIP imkoniyatlar", callback_data="qoll_d:vip")
    builder.button(text="💵 Reklama", callback_data="qoll_d:reklama")
    builder.button(text="✉️ Admin bilan bog'lanish", callback_data="qoll_d:admin")
    builder.button(text="🔙 Orqaga", callback_data="qoll:back")
    builder.adjust(2, 2, 2, 1)
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()


@router.callback_query(F.data == "qoll:back")
async def qollanma_back(call: types.CallbackQuery):
    text = (
        "━━━━━━━━━━━━━━━━━━━━\n"
        "📖 <b>BOT QO'LLANMASI</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "Qanday tushuntirish kerak?"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="⚡ Qisqa tushuntirish", callback_data="qoll:qisqa")
    builder.button(text="📘 Batafsil tushuntirish", callback_data="qoll:batafsil")
    builder.adjust(1)
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()


# --- BATAFSIL BO'LIMLAR ---
@router.callback_query(F.data == "qoll_d:izlash")
async def qollanma_izlash(call: types.CallbackQuery):
    text = (
        "━━━━━━━━━━━━━━━━━━━━\n"
        "🔍 <b>ANIME IZLASH</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "Anime izlash menyusida quyidagi usullar bor:\n\n"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="📝 Nomi bilan izlash", callback_data="qoll_i:nom")
    builder.button(text="🔢 Kodi bilan izlash", callback_data="qoll_i:kod")
    builder.button(text="🎭 Janr orqali izlash", callback_data="qoll_i:janr")
    builder.button(text="🎲 Tasodifiy animelar", callback_data="qoll_i:tasodif")
    builder.button(text="🏆 TOP animelar", callback_data="qoll_i:top")
    builder.button(text="📚 Anime ma'lumotlar", callback_data="qoll_i:malumot")
    builder.button(text="🔙 Orqaga", callback_data="qoll:batafsil")
    builder.adjust(2, 2, 1, 1)
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()


@router.callback_query(F.data == "qoll_i:nom")
async def qoll_nom(call: types.CallbackQuery):
    text = (
        "📝 <b>NOMI BILAN IZLASH</b>\n\n"
        "<b>Bu nima?</b>\n"
        "Anime nomini yozib qidirasiz. Nomi to'liq bo'lmasa\n"
        "ham bo'ladi — bot o'xshash natijalarni topadi.\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. Pastdagi \"🔍 Anime izlash\" tugmasini bosing\n"
        "2. Chiqgan menyudan \"📝 Nomi bilan izlash\" ni bosing\n"
        "3. Anime nomini yozing (masalan: Naruto)\n"
        "4. Bot topilgan animalarni ro'yxat qilib chiqaradi\n"
        "5. Kerakli animeni bosing — qismlarini ko'rasiz\n\n"
        "<b>Misol:</b>\n"
        "• \"Naruto\" → Naruto animesi chiqadi\n"
        "• \"One\" → One Piece, One Punch Man chiqadi\n"
        "• Har qanday tilda yozishingiz mumkin\n\n"
        "💡 <i>To'liq nomni bilmasangiz ham, bir necha\n"
        "harf yozing — bot o'zi topadi!</i>"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="qoll_d:izlash")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()


@router.callback_query(F.data == "qoll_i:kod")
async def qoll_kod(call: types.CallbackQuery):
    text = (
        "🔢 <b>KODI BILAN IZLASH</b>\n\n"
        "<b>Bu nima?</b>\n"
        "Har bir animening o'ziga xos raqami (kodi) bor.\n"
        "Shu raqamni yozsangiz — anime darhol topiladi.\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. Pastdagi \"🔍 Anime izlash\" tugmasini bosing\n"
        "2. Chiqgan menyudan \"🔢 Kodi bilan izlash\" ni bosing\n"
        "3. Anime kodini (raqamini) yozing\n"
        "4. Bot shu animeni darhol ko'rsatadi\n"
        "5. Kerakli qismni bosing — ko'rishingiz mumkin\n\n"
        "<b>Misol:</b>\n"
        "• \"147\" → 147-kod anime chiqadi\n"
        "• \"50\" → 50-kod anime chiqadi\n\n"
        "💡 <i>Kodni qayerdan bilasiz? Anime postida yoki\n"
        "do'stingizdan so'rang. Har bir anime ostida\n"
        "kod yozilgan bo'ladi.</i>"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="qoll_d:izlash")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()


@router.callback_query(F.data == "qoll_i:janr")
async def qoll_janr(call: types.CallbackQuery):
    text = (
        "🎭 <b>JANR ORQALI IZLASH</b>\n\n"
        "<b>Bu nima?</b>\n"
        "Animeni janr (turi) bo'yicha qidirasiz.\n"
        "Masalan: jangari, romantik, komediya va h.k.\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. Pastdagi \"🔍 Anime izlash\" tugmasini bosing\n"
        "2. Chiqgan menyudan \"🎭 Janr orqali izlash\" ni bosing\n"
        "3. Janrlar ro'yxati chiqadi — keraklisini tanlang\n"
        "4. Shu janrdagi barcha animelar ro'yxati chiqadi\n"
        "5. Kerakli animeni bosing — qismlarini ko'rasiz\n\n"
        "<b>Misol:</b>\n"
        "• \"Action\" → jangari animelar chiqadi\n"
        "• \"Romance\" → romantik animelar chiqadi\n"
        "• \"Comedy\" → kulgili animelar chiqadi\n\n"
        "💡 <i>Nima ko'rishni bilmasangiz — janr tanlang,\n"
        "yoqqan animeni topasiz!</i>"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="qoll_d:izlash")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()


@router.callback_query(F.data == "qoll_i:tasodif")
async def qoll_tasodif(call: types.CallbackQuery):
    text = (
        "🎲 <b>TASODIFIY ANIMELAR</b>\n\n"
        "<b>Bu nima?</b>\n"
        "Bot sizga tasodifiy (random) animelarni ko'rsatadi.\n"
        "Har safar yangi ro'yxat chiqadi.\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. Pastdagi \"🔍 Anime izlash\" tugmasini bosing\n"
        "2. Chiqgan menyudan \"🎲 Tasodifiy animelar\" ni bosing\n"
        "3. Bot bir nechta tasodifiy anime ko'rsatadi\n"
        "4. Kerakli animeni bosing — qismlarini ko'rasiz\n"
        "5. Yana bossangiz — boshqa animelar chiqadi\n\n"
        "💡 <i>Nima ko'rishni bilmasangiz — shu tugmani\n"
        "bosing! Har safar boshqa-boshqa anime chiqadi.</i>"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="qoll_d:izlash")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()


@router.callback_query(F.data == "qoll_i:top")
async def qoll_top(call: types.CallbackQuery):
    text = (
        "🏆 <b>10 TOP ANIMELAR</b>\n\n"
        "<b>Bu nima?</b>\n"
        "Botda eng ko'p izlangan 10 ta anime ro'yxati.\n"
        "Qaysi animelar mashhur ekanini ko'rasiz.\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. Pastdagi \"🔍 Anime izlash\" tugmasini bosing\n"
        "2. Chiqgan menyudan \"🏆 10 TOP animelar\" ni bosing\n"
        "3. Eng mashhur 10 ta anime ro'yxati chiqadi\n"
        "4. Kerakli animeni bosing — qismlarini ko'rasiz\n\n"
        "💡 <i>Hamma ko'rayotgan animeni bilmoqchimisiz?\n"
        "TOP 10 ga qarang!</i>"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="qoll_d:izlash")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()


@router.callback_query(F.data == "qoll_i:malumot")
async def qoll_malumot(call: types.CallbackQuery):
    text = (
        "📚 <b>Anime ma'lumotlar</b>\n\n"
        "1. \"🔍 Anime izlash\" tugmasini bosing\n"
        "2. \"📚 Anime ma'lumotlar\" ni tanlang\n"
        "3. Anime nomini yozing\n"
        "4. Bazada bo'lsa — to'liq ma'lumot chiqadi\n"
        "   (janr, yil, qismlar, reyting, tavsif)\n"
        "5. Topilmasa — adminlarga so'rov yuboriladi\n\n"
        "💡 <i>Anime haqida hamma narsani bilib oling!</i>"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="qoll_d:izlash")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()




@router.callback_query(F.data == "qoll_d:profil")
async def qollanma_profil(call: types.CallbackQuery):
    text = (
        "━━━━━━━━━━━━━━━━━━━━\n"
        "👤 <b>PROFIL VA BALANS</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "📌 <b>Profil:</b>\n"
        "  • ID, ism, status ko'rinadi\n"
        "  • Balans va VIP holati\n\n"
        "💳 <b>Pul kiritish:</b>\n"
        "1. \"👤 Profil\" tugmasini bosing\n"
        "2. \"💳 Pul kiritish\" ni tanlang\n"
        "3. Karta raqami chiqadi\n"
        "4. To'lovni amalga oshiring\n"
        "5. Chek rasmini yuboring\n\n"
        "💡 <i>Balans orqali VIP sotib olasiz!</i>"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="qoll:batafsil")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()


@router.callback_query(F.data == "qoll_d:vip")
async def qollanma_vip(call: types.CallbackQuery):
    text = (
        "━━━━━━━━━━━━━━━━━━━━\n"
        "💎 <b>VIP IMKONIYATLAR</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "VIP olsangiz:\n"
        "  ✅ Barcha animelarga kirish\n"
        "  ✅ Tezroq javob olish\n"
        "  ✅ Reklama kam ko'rinadi\n\n"
        "📌 <b>Qanday olish:</b>\n"
        "1. \"💎 VIP olish\" tugmasini bosing\n"
        "2. Tarifni tanlang (1/3/6 oylik)\n"
        "3. To'lovni amalga oshiring\n\n"
        "💡 <i>VIP — eng yaxshi tajriba!</i>"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="qoll:batafsil")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()


@router.callback_query(F.data == "qoll_d:barcha")
async def qollanma_barcha(call: types.CallbackQuery):
    text = (
        "━━━━━━━━━━━━━━━━━━━━\n"
        "🎞 <b>BARCHA ANIMELAR</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "<b>Bu nima?</b>\n"
        "Botdagi barcha animelarni ko'rish. Ikki guruh bor:\n"
        "• <b>Ongoing</b> — hali chiqayotgan animelar\n"
        "• <b>Tugallangan</b> — barcha qismlari chiqib bo'lgan\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. Pastdagi \"🎞 Barcha animelar\" tugmasini bosing\n"
        "2. \"🔄 Ongoing\" yoki \"✅ Tugallangan\" ni tanlang\n"
        "3. Animelar ro'yxati chiqadi (sahifalar bo'yicha)\n"
        "4. Kerakli animeni bosing — qismlari chiqadi\n"
        "5. Kerakli qismni bosing — video ko'rasiz\n\n"
        "⚠️ <b>Eslatma:</b>\n"
        "• Bazida animelar 💎 (VIP) bo'lishi mumkin\n"
        "• VIP animeni ko'rish uchun VIP bo'lishingiz kerak\n\n"
        "💡 <i>Yangi anime qidiryapsizmi? Ongoing bo'limga\n"
        "qarang — eng so'nggi animelar shu yerda!</i>"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="qoll:batafsil")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()


@router.callback_query(F.data == "qoll_d:admin")
async def qollanma_admin(call: types.CallbackQuery):
    text = (
        "━━━━━━━━━━━━━━━━━━━━\n"
        "✉️ <b>ADMIN BILAN BOG'LANISH</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "<b>Bu nima?</b>\n"
        "Admin bilan to'g'ridan-to'g'ri bog'lanish.\n"
        "Savol, taklif, shikoyat yoki muammo bo'lsa —\n"
        "shu tugma orqali yozasiz.\n\n"
        "<b>Qanday ishlatiladi:</b>\n"
        "1. Pastdagi \"✉️ Admin bilan bog'lanish\" tugmasini bosing\n"
        "2. Xabaringizni yozing (matn, rasm yoki video)\n"
        "3. Bot xabaringizni adminga yuboradi\n"
        "4. Admin javob yozganda — sizga keladi\n\n"
        "<b>Qachon ishlatish kerak:</b>\n"
        "• Anime topilmasa — so'rov yuboring\n"
        "• Bot xato ishlasa — xabar bering\n"
        "• Taklif yoki fikr bo'lsa — yozing\n"
        "• To'lov muammosi bo'lsa — yozing\n\n"
        "💡 <i>Admin imkon qadar tez javob beradi!</i>"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="qoll:batafsil")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()


@router.callback_query(F.data == "qoll_d:reklama")
async def qollanma_reklama(call: types.CallbackQuery):
    text = (
        "━━━━━━━━━━━━━━━━━━━━\n"
        "💵 <b>REKLAMA VA HOMIYLIK</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "<b>Bu nima?</b>\n"
        "Bot orqali reklama berish yoki homiy bo'lish\n"
        "imkoniyati. Kanalda yoki botda reklama chiqadi.\n\n"
        "<b>Reklama berish:</b>\n"
        "1. Admin bilan bog'laning (✉️ tugma orqali)\n"
        "2. \"Reklama bermoqchiman\" deb yozing\n"
        "3. Admin narx va shartlarni aytadi\n"
        "4. Kelishganingizdan keyin reklama joylashtiriladi\n\n"
        "<b>Homiylik:</b>\n"
        "Bot yoki kanalni qo'llab-quvvatlash uchun\n"
        "admin bilan bog'laning.\n\n"
        "💡 <i>Reklama va homiylik bo'yicha admin\n"
        "bilan to'g'ridan-to'g'ri bog'laning!</i>"
    )
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="qoll:batafsil")
    await call.message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    await call.answer()

