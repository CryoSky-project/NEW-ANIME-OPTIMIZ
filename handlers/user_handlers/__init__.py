# -*- coding: utf-8 -*-
"""
handlers/user_handlers/__init__.py
"""

from .anime_search import router as anime_search_router
from .profile import router as profile_router
from .all_animes import router as all_animes_router
from .vip_purchase import router as vip_purchase_router

user_routers = [
    anime_search_router,
    profile_router,
    all_animes_router,
    vip_purchase_router
]
