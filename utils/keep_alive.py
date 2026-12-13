# -*- coding: utf-8 -*-
"""
utils/keep_alive.py
Render 24/7 Keep-Alive tizimi:
- Faqat Render bulutida ishga tushadi (RENDER yoki RENDER_EXTERNAL_URL bo'lsa)
- VPS yoki boshqa serverda bo'lsa 0% resurs sarflaydi (umuman yoqilmaydi)
- Qisqa, yengil va xatosiz aiohttp veb-server
"""

import os
import asyncio
import logging
import aiohttp
from aiohttp import web

logger = logging.getLogger(__name__)


async def _ping_loop(url: str):
    """Render uxlab qolmasligi uchun har 10 daqiqada self-ping yuborish"""
    await asyncio.sleep(60)
    async with aiohttp.ClientSession() as session:
        while True:
            try:
                async with session.get(url, timeout=15) as resp:
                    logger.info(f"⚡ [KEEP-ALIVE] Ping yuborildi ({resp.status})")
            except Exception as e:
                logger.warning(f"⚠️ [KEEP-ALIVE] Ping xatosi: {e}")
            await asyncio.sleep(600)  # 10 daqiqa


async def setup_keep_alive():
    """
    Render muhitini avtomatik aniqlash:
    - Render bo'lsa: Port ochadi va har 10 daqiqada ping yuboradi.
    - VPS bo'lsa: Darhol to'xtaydi (0 MB RAM, 0% CPU).
    """
    render_url = os.getenv("RENDER_EXTERNAL_URL") or os.getenv("PING_URL")
    is_render = bool(os.getenv("RENDER") or render_url)

    if not is_render:
        return

    port = int(os.getenv("PORT", 8080))
    app = web.Application()
    app.router.add_get("/", lambda r: web.json_response({"status": "ok", "bot": "online"}))
    app.router.add_get("/health", lambda r: web.Response(text="OK"))

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logger.info(f"🌐 [RENDER] Keep-Alive veb-server 0.0.0.0:{port} portida ishga tushdi")

    if render_url:
        asyncio.create_task(_ping_loop(render_url))
