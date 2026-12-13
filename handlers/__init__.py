# -*- coding: utf-8 -*-
"""
handlers/__init__.py
Barcha modullarning routerlarini Dispatcher-ga birdek ro'yxatdan o'tkazadi
"""

from aiogram import Dispatcher
from .admin_handlers import admin_routers
from .user_handlers import user_routers
from .guide import router as guide_router
from .common import router as common_router


def setup_routers(dp: Dispatcher):
    """
    Barcha routerlarni belgilangan tartibda dp-ga ulash:
    1. Administrator routerlari (Admin handlers)
    2. Foydalanuvchi routerlari (User handlers)
    3. Qo'llanma routeri (Guide handlers)
    4. Umumiy va fallback router (Common handlers)
    """
    for r in admin_routers:
        dp.include_router(r)

    for r in user_routers:
        dp.include_router(r)

    dp.include_router(guide_router)
    dp.include_router(common_router)
