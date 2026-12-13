# -*- coding: utf-8 -*-
from __future__ import annotations
"""
utils/local_bot_api.py
Render uchun Local Telegram Bot API avtomatik boshqaruvchisi va resurs himoyachisi:
1. VPS Serverda bo'lsa: Umuman ishga tushmaydi (0% CPU, 0 MB RAM).
2. Render-da bo'lsa: Avtomatik Local Bot API-ni ishga tushiradi.
3. Resurs himoyasi (RAM/CPU Guard): Agar RAM > 88% bo'lsa, bot o'lib qolmasligi uchun
   Local API-ni darhol to'xtatadi. Resurs tiklanganda qayta yoqadi.
4. Auto-Recovery: 2-3 kun ishlab kutilmaganda to'xtab qolsa, avtomatik qayta tiriltiradi.
"""

import os
import shutil
import asyncio
import logging
import subprocess

logger = logging.getLogger(__name__)

_local_api_proc: asyncio.subprocess.Process | None = None
_paused_due_to_ram = False
RAM_DANGER_THRESHOLD = 88.0  # 88% dan oshsa to'xtatish
RAM_RECOVER_THRESHOLD = 70.0 # 70% dan tushsa qayta yoqish


def get_system_ram_usage_percent() -> float:
    """Linux tizimi bo'yicha RAM foizini 0.001 soniyada xolis o'lchash"""
    try:
        mem = {}
        with open("/proc/meminfo") as f:
            for line in f:
                parts = line.split(":")
                if len(parts) == 2:
                    mem[parts[0].strip()] = int(parts[1].strip().split()[0])
        total = mem.get("MemTotal", 1)
        avail = mem.get("MemAvailable", mem.get("MemFree", 0))
        return ((total - avail) / total) * 100.0
    except Exception:
        return 0.0


async def _start_process() -> bool:
    """telegram-bot-api jarayonini xavfsiz ishga tushirish"""
    global _local_api_proc
    api_id = os.getenv("TELEGRAM_API_ID")
    api_hash = os.getenv("TELEGRAM_API_HASH")

    bin_path = shutil.which("telegram-bot-api") or "./telegram-bot-api"
    if not (api_id and api_hash and (shutil.which("telegram-bot-api") or os.path.exists("./telegram-bot-api"))):
        logger.warning("⚠️ [LOCAL-API] TELEGRAM_API_ID/HASH yoki telegram-bot-api binari topilmadi.")
        return False

    try:
        cmd = [
            bin_path,
            f"--api-id={api_id}",
            f"--api-hash={api_hash}",
            "--local",
            "--http-port=8082",
            "--dir=/tmp/telegram-bot-api"
        ]
        _local_api_proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        logger.info(f"⚡ [LOCAL-API] Render-da Local Bot API ishga tushdi (PID: {_local_api_proc.pid})")
        return True
    except Exception as e:
        logger.error(f"❌ [LOCAL-API] Ishga tushirishda xatolik: {e}")
        return False


async def _stop_process():
    """telegram-bot-api jarayonini to'xtatish"""
    global _local_api_proc
    if _local_api_proc and _local_api_proc.returncode is None:
        try:
            _local_api_proc.terminate()
            await asyncio.wait_for(_local_api_proc.wait(), timeout=3.0)
        except Exception:
            try:
                _local_api_proc.kill()
            except Exception:
                pass
        logger.info("🛑 [LOCAL-API] Jarayon xavfsiz to'xtatildi")
    _local_api_proc = None


async def _guardian_loop():
    """
    Doimiy nazoratchi (Guardian):
    - RAM haddan tashqari ko'paysa botni saqlab qolish uchun Local API-ni o'chiradi
    - Resurs tiklanganda qayta qo'shadi
    - Kutilmaganda o'chib qolsa (2-3 kundan keyin) avtomatik qayta yoqadi
    """
    global _paused_due_to_ram
    while True:
        try:
            await asyncio.sleep(20)
            ram_pct = get_system_ram_usage_percent()

            # 1. RAM kritik darajaga yetsa (Xavf - Crash bo'lmasligi uchun)
            if ram_pct >= RAM_DANGER_THRESHOLD:
                if _local_api_proc and _local_api_proc.returncode is None:
                    logger.warning(f"🚨 [RESOURCE GUARD] RAM {ram_pct:.1f}% ga yetdi! Botni saqlash uchun Local API o'chirilmoqda...")
                    await _stop_process()
                    _paused_due_to_ram = True
                continue

            # 2. Resurslar qalpiga kelsa (Qayta tiklash)
            if _paused_due_to_ram and ram_pct <= RAM_RECOVER_THRESHOLD:
                logger.info(f"✅ [RESOURCE GUARD] RAM me'yoriga tushdi ({ram_pct:.1f}%). Local API qayta yoqilmoqda...")
                _paused_due_to_ram = False
                await _start_process()
                continue

            # 3. Kutilmagan to'xtashlarni qayta yoqish (Auto-Recovery)
            if not _paused_due_to_ram:
                if _local_api_proc is None or _local_api_proc.returncode is not None:
                    logger.info("🔄 [AUTO-RECOVERY] Local API to'xtab qolgan, qayta ishga tushirilmoqda...")
                    await _start_process()

        except Exception as e:
            logger.error(f"[LOCAL-API GUARDIAN] {e}")


async def setup_local_bot_api():
    """
    Asosiy funksiya:
    - Server (VPS) bo'lsa: Hech narsa qilmaydi (0% resurs).
    - Render bo'lsa: Jarayonni va nazoratchi siklni ishga tushiradi.
    """
    is_render = bool(os.getenv("RENDER") or os.getenv("RENDER_EXTERNAL_URL"))
    if not is_render:
        # VPS Server muhiti: hech qanday ortiqcha jarayon boshlanmaydi
        return

    logger.info("🚀 [RENDER DETECTED] Render muhiti aniqlandi. Local Bot API tizimi tayyorlanmoqda...")
    started = await _start_process()
    asyncio.create_task(_guardian_loop())
    return started
