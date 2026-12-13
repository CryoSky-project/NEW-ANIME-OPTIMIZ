# -*- coding: utf-8 -*-
"""
main.py
Aiogram 3 - Uzb Anime Bot
Modulli, toza va optimallashtirilgan asosiy kirish nuqtasi (Entry Point)
"""

import os
import signal
import asyncio
import logging
from config import API_TOKEN, ADMINS, load_channels
from loader import bot, dp
from database import init_db, _load_banned_cache, get_all_admins
from handlers import setup_routers
from utils.middleware import ActivityMiddleware, activity_flush_loop
from utils.keep_alive import setup_keep_alive
from utils.local_bot_api import setup_local_bot_api
from utils.logger_manager import setup_log_capture, auto_log_cleaner_loop

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
# Keraksiz info loglarni o'chirish
logging.getLogger("aiogram.event").setLevel(logging.WARNING)
logging.getLogger("aiogram.dispatcher").setLevel(logging.WARNING)
logging.getLogger("aiohttp.access").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

# PID Lock: Bir vaqtda bir nechta nusxa ishga tushib ketishidan himoya
PID_FILE = "bot_id.pid"
if os.path.isfile(PID_FILE):
    try:
        with open(PID_FILE, "r") as f:
            old_pid = int(f.read().strip())
        if old_pid != os.getpid():
            os.kill(old_pid, signal.SIGTERM)
            logger.info(f"🛑 Eski bot jarayoni (PID: {old_pid}) to'xtatildi")
    except Exception:
        pass
with open(PID_FILE, "w") as f:
    f.write(str(os.getpid()))


async def on_startup():
    """Botni ishga tushirishdan oldingi ma'lumotlarni tayyorlash"""
    await init_db()
    await _load_banned_cache()
    await load_channels()
    admins = await get_all_admins()
    ADMINS.update(admins.keys())
    asyncio.create_task(activity_flush_loop())
    await setup_keep_alive()
    await setup_local_bot_api()

    # Avtomatik baza saqlash (Auto Backup) sikli
    from handlers.admin_handlers.bot_manage import auto_backup_scheduler_loop
    asyncio.create_task(auto_backup_scheduler_loop())

    # Har 2-3 kunda loglarni to'liq avtomatik tozalash sikli
    asyncio.create_task(auto_log_cleaner_loop())


async def main():
    setup_log_capture()
    dp.update.middleware(ActivityMiddleware())
    setup_routers(dp)
    await on_startup()

    webhook_status = os.getenv("webhook", "off").lower()
    if webhook_status == "on":
        WEBHOOK_HOST = os.getenv("WEBHOOK_HOST", "https://hikaku.uz").strip()
        WEBHOOK_PORT = int(os.getenv("WEBHOOK_PORT", "8404"))
        WEBHOOK_PATH = f"/webhook/{API_TOKEN}"
        webhook_url = f"{WEBHOOK_HOST}{WEBHOOK_PATH}"

        from aiohttp import web
        from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

        app = web.Application()
        handler = SimpleRequestHandler(dispatcher=dp, bot=bot)
        handler.register(app, path=WEBHOOK_PATH)
        setup_application(app, dp, bot=bot)

        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, host="0.0.0.0", port=WEBHOOK_PORT)
        await site.start()
        logger.info(f"📡 Webhook server 0.0.0.0:{WEBHOOK_PORT} portida tayyor!")

        await bot.delete_webhook(drop_pending_updates=True)
        webhook_set = False
        for attempt in range(5):
            try:
                await bot.set_webhook(
                    url=webhook_url,
                    allowed_updates=dp.resolve_used_update_types(),
                    drop_pending_updates=True,
                    max_connections=100,
                )
                webhook_set = True
                break
            except Exception as e:
                logger.warning(f"⚠️ Webhook xatolik (urinish {attempt+1}/5): {e}")
                await asyncio.sleep(5)

        if webhook_set:
            logger.info("🚀 Bot webhook rejimida ishga tushdi!")
            try:
                await asyncio.Event().wait()
            finally:
                await runner.cleanup()
        else:
            logger.info("🚀 Polling rejimiga o'tamiz...")
            await runner.cleanup()
            await bot.delete_webhook(drop_pending_updates=True)
            await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    else:
        await bot.delete_webhook(drop_pending_updates=True)
        logger.info("🚀 Bot polling rejimida ishga tushdi!")
        while True:
            try:
                await dp.start_polling(
                    bot,
                    allowed_updates=dp.resolve_used_update_types(),
                    handle_signals=False,
                    polling_timeout=20
                )
            except (KeyboardInterrupt, SystemExit):
                break
            except Exception as e:
                logger.error(f"⚠️ Polling xatosi: {e}. 3 soniyadan keyin qayta ulanadi...")
                await asyncio.sleep(3)


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass
