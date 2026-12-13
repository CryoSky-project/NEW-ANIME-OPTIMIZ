# -*- coding: utf-8 -*-
"""
handlers/admin_handlers/__init__.py
"""

from .broadcast import router as broadcast_router, handle_broadcast_actions
from .codes_manage import router as codes_manage_router, handle_codes_actions
from .vip_manage import router as vip_manage_router, handle_vip_actions
from .channels_manage import router as channels_manage_router, handle_channels_actions
from .admins_manage import router as admins_manage_router, handle_admins_actions
from .bot_manage import router as bot_manage_router, handle_bot_manage_actions

admin_routers = [
    broadcast_router,
    codes_manage_router,
    vip_manage_router,
    channels_manage_router,
    admins_manage_router,
    bot_manage_router
]


async def handle_admin_action(message, action: str, data: dict) -> bool:
    """
    Barcha ma'muriy amallarni tegishli modulga yo'naltiruvchi yagona dispetcher
    """
    if await handle_broadcast_actions(message, action, data):
        return True
    if await handle_codes_actions(message, action, data):
        return True
    if await handle_vip_actions(message, action, data):
        return True
    if await handle_channels_actions(message, action, data):
        return True
    if await handle_admins_actions(message, action, data):
        return True
    if await handle_bot_manage_actions(message, action, data):
        return True
    return False
