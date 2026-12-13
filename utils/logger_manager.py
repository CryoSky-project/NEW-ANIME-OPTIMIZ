# -*- coding: utf-8 -*-
"""
utils/logger_manager.py
Loglarni real vaqt rejimida yig'ish, saqlash, boshqarish va har 2-3 kunda to'liq avtomatik tozalash tizimi
"""

import os
import sys
import time
import logging
from collections import deque
from datetime import datetime, timedelta
from aiogram.types import BufferedInputFile

# Xotirani tejash uchun bufer limiti: 1500 ta qator (~150 KB RAM)
LOG_BUFFER_MAXLEN = 1500
LOG_BUFFER: deque = deque(maxlen=LOG_BUFFER_MAXLEN)

# Log fayllari yo'llari
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOT_LOG_FILE = os.path.join(BASE_DIR, "bot.log")
NOHUP_LOG_FILE = os.path.join(BASE_DIR, "nohup.out")

# Avtomatik tozalash davri (2-3 kun, default: 2.5 kun = 60 soat)
AUTO_CLEAN_INTERVAL_HOURS = 60


class BufferLogHandler(logging.Handler):
    """Barcha logger hodisalarini LOG_BUFFER ga avtomatik qo'shuvchi handler"""
    def emit(self, record):
        try:
            # aiogram.event yoki boshqa keraksiz info loglarni o'tkazib yuborish
            if record.name.startswith("aiogram.event") and record.levelno < logging.WARNING:
                return
            if record.name.startswith("aiohttp.access") and record.levelno < logging.WARNING:
                return
            msg = self.format(record)
            LOG_BUFFER.append(msg)
            # Log fayliga ham append qilish
            with open(BOT_LOG_FILE, "a", encoding="utf-8") as f:
                f.write(msg + "\n")
        except Exception:
            pass


_capture_initialized = False


def setup_log_capture():
    """Barcha loggerlarni (root, sky-bot, aiogram) ushlab, buferga yo'naltirish"""
    global _capture_initialized
    if _capture_initialized:
        return

    # Keraksiz aiogram event loglarini (Update id=... handled) o'chirish
    logging.getLogger("aiogram.event").setLevel(logging.WARNING)
    logging.getLogger("aiogram.dispatcher").setLevel(logging.WARNING)
    logging.getLogger("aiohttp.access").setLevel(logging.WARNING)

    formatter = logging.Formatter(
        '%(asctime)s [%(levelname)s] %(message)s',
        datefmt='%H:%M:%S'
    )
    handler = BufferLogHandler()
    handler.setFormatter(formatter)
    handler.setLevel(logging.INFO)

    # Root loggerga ulash (barcha child loggerlar rootga uzatiladi)
    root_logger = logging.getLogger()
    if handler not in root_logger.handlers:
        root_logger.addHandler(handler)

    _capture_initialized = True
    logging.getLogger("sky-bot").info("🚀 [LOG MANAGER] Loglarni yig'ish va kuzatish tizimi ishga tushdi.")


def get_log_lines(count: int = 50) -> list[str]:
    """Oxirgi 'count' ta log qatorini qaytarish"""
    return list(LOG_BUFFER)[-count:]


def get_error_lines(count: int = 100) -> list[str]:
    """Faqat xato va ogohlantirish loglarini filtrlab qaytarish"""
    keywords = ("ERROR", "WARNING", "CRITICAL", "Traceback", "Exception", "❌", "⚠️", "Xatolik")
    err_lines = [ln for ln in LOG_BUFFER if any(k in ln for k in keywords)]
    return err_lines[-count:]


def get_full_log_bytes() -> tuple[bytes, int]:
    """Barcha loglarni .txt fayl sifatida yuborish uchun bytes formatida qaytarish"""
    lines = list(LOG_BUFFER)
    text = "\n".join(lines)
    return text.encode("utf-8"), len(lines)


async def clear_all_logs() -> int:
    """
    Loglarni to'liq tozalash (RAM bufer + bot.log + nohup.out)
    Qaytaradi: tozalangan qatorlar soni
    """
    from database import set_bot_setting

    cleared_count = len(LOG_BUFFER)
    LOG_BUFFER.clear()

    # Log fayllarini bo'shatish (truncate)
    for fpath in (BOT_LOG_FILE, NOHUP_LOG_FILE):
        if os.path.exists(fpath):
            try:
                with open(fpath, "w", encoding="utf-8") as f:
                    f.truncate(0)
            except Exception:
                pass

    now_iso = datetime.now().isoformat()
    try:
        await set_bot_setting("auto_log_clean_last_run", now_iso)
    except Exception:
        pass

    logging.getLogger("sky-bot").info(f"🧹 [LOG CLEAN] Loglar to'liq tozalandi ({cleared_count} qator). Yangi davr boshlandi.")
    return cleared_count


async def get_logs_status_info() -> dict:
    """Loglar holati va avtomatik tozalash vaqti bo'yicha ma'lumot"""
    from database import get_bot_setting

    total_lines = len(LOG_BUFFER)
    last_run_str = await get_bot_setting("auto_log_clean_last_run")
    last_cleaned_dt = None
    next_clean_str = "Noma'lum"

    if last_run_str:
        try:
            last_cleaned_dt = datetime.fromisoformat(last_run_str)
            next_clean_dt = last_cleaned_dt + timedelta(hours=AUTO_CLEAN_INTERVAL_HOURS)
            next_clean_str = next_clean_dt.strftime("%d.%m.%Y %H:%M")
        except Exception:
            pass

    last_cleaned_display = last_cleaned_dt.strftime("%d.%m.%Y %H:%M") if last_cleaned_dt else "Hozirgacha tozalangan"

    return {
        "total_lines": total_lines,
        "max_lines": LOG_BUFFER_MAXLEN,
        "last_cleaned": last_cleaned_display,
        "next_clean": next_clean_str,
        "interval_days": "2-3 kun (60 soat)"
    }


async def auto_log_cleaner_loop():
    """
    Fon jarayoni: Har 30 daqiqada tekshiradi.
    Agar oxirgi tozalashdan beri 2-3 kun (60 soat) o'tgan bo'lsa,
    loglarni avtomatik ravishda to'liq o'chiradi.
    """
    import asyncio
    from database import get_bot_setting, set_bot_setting

    # Dastlabki tekshiruvda oxirgi vaqt yo'q bo'lsa, hozirgi vaqtni belgilash
    await asyncio.sleep(10)
    init_last = await get_bot_setting("auto_log_clean_last_run")
    if not init_last:
        await set_bot_setting("auto_log_clean_last_run", datetime.now().isoformat())

    while True:
        try:
            await asyncio.sleep(1800)  # Har 30 daqiqa
            last_run_str = await get_bot_setting("auto_log_clean_last_run")
            if not last_run_str:
                await set_bot_setting("auto_log_clean_last_run", datetime.now().isoformat())
                continue

            last_run = datetime.fromisoformat(last_run_str)
            elapsed = datetime.now() - last_run

            if elapsed >= timedelta(hours=AUTO_CLEAN_INTERVAL_HOURS):
                cleared = await clear_all_logs()
                logging.getLogger("sky-bot").info(
                    f"⏰ [AUTO CLEANER] 2-3 kun o'tdi. {cleared} ta log avtomatik o'chirildi!"
                )
        except Exception as e:
            logging.getLogger("sky-bot").error(f"[AUTO LOG CLEANER LOOP ERROR] {e}")
