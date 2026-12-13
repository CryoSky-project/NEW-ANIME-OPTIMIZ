import os
import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from dotenv import load_dotenv

load_dotenv(override=True)

BOT_TOKEN = os.getenv("BOT_TOKEN")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Fayllar saqlanadigan papka
DOWNLOAD_DIR = os.path.dirname(os.path.abspath(__file__))


@dp.message(CommandStart())
async def start_handler(message: types.Message):
    await message.answer(
        "Salom! Menga fayl yuboring, men uni serverga ko'chiraman."
    )


@dp.message(F.document)
async def document_handler(message: types.Message):
    document = message.document
    file_name = document.file_name

    save_path = os.path.join(DOWNLOAD_DIR, file_name)

    await message.answer(f"⏳ Fayl yuklanmoqda: {file_name}")

    await bot.download(document, destination=save_path)

    size_mb = os.path.getsize(save_path) / (1024 * 1024)
    await message.answer(
        f"✅ Fayl serverga saqlandi!\n"
        f"📄 Nomi: {file_name}\n"
        f"📦 Hajmi: {size_mb:.2f} MB\n"
        f"📁 Yo'li: {save_path}"
    )


@dp.message(F.photo)
async def photo_handler(message: types.Message):
    photo = message.photo[-1]
    file_name = f"photo_{message.message_id}.jpg"
    save_path = os.path.join(DOWNLOAD_DIR, file_name)

    await message.answer("⏳ Rasm yuklanmoqda...")

    await bot.download(photo, destination=save_path)

    await message.answer(
        f"✅ Rasm serverga saqlandi!\n"
        f"📄 Nomi: {file_name}\n"
        f"📁 Yo'li: {save_path}"
    )


@dp.message(F.video)
async def video_handler(message: types.Message):
    video = message.video
    file_name = video.file_name or f"video_{message.message_id}.mp4"
    save_path = os.path.join(DOWNLOAD_DIR, file_name)

    await message.answer(f"⏳ Video yuklanmoqda: {file_name}")

    await bot.download(video, destination=save_path)

    size_mb = os.path.getsize(save_path) / (1024 * 1024)
    await message.answer(
        f"✅ Video serverga saqlandi!\n"
        f"📄 Nomi: {file_name}\n"
        f"📦 Hajmi: {size_mb:.2f} MB\n"
        f"📁 Yo'li: {save_path}"
    )


@dp.message(F.audio)
async def audio_handler(message: types.Message):
    audio = message.audio
    file_name = audio.file_name or f"audio_{message.message_id}.mp3"
    save_path = os.path.join(DOWNLOAD_DIR, file_name)

    await message.answer(f"⏳ Audio yuklanmoqda: {file_name}")

    await bot.download(audio, destination=save_path)

    size_mb = os.path.getsize(save_path) / (1024 * 1024)
    await message.answer(
        f"✅ Audio serverga saqlandi!\n"
        f"📄 Nomi: {file_name}\n"
        f"📦 Hajmi: {size_mb:.2f} MB\n"
        f"📁 Yo'li: {save_path}"
    )


@dp.message()
async def other_handler(message: types.Message):
    await message.answer("Menga fayl, rasm, video yoki audio yuboring!")


async def main():
    print("🤖 Bot ishga tushdi!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

