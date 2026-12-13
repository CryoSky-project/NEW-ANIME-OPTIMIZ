# -*- coding: utf-8 -*-
from __future__ import annotations
"""
config.py
Bot konfiguratsiyasi, muhit o'zgaruvchilari va holatlar (FSM States)
"""

import os
import logging
from dotenv import load_dotenv
from aiogram.fsm.state import State, StatesGroup
from database import get_channels_by_type, get_all_extra_links

load_dotenv(override=True)

logger = logging.getLogger("sky-bot")
logger.setLevel(logging.INFO)
logger.propagate = False
if not logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter('%(asctime)s [%(levelname)s] %(message)s', datefmt='%H:%M:%S'))
    logger.addHandler(_handler)

# --- ASOSIY PARAMETRLAR ---
API_TOKEN = os.getenv("API_TOKEN") or os.getenv("BOT_TOKEN")
BOT_USERNAME = os.getenv("BOT_USERNAME")
LOCAL_BOT_API = os.getenv("LOCAL_BOT_API")

# --- ADMINISTRATORLAR ---
def _parse_ids(env_key: str) -> list[int]:
    val = os.getenv(env_key, "").strip()
    if not val:
        return []
    res = []
    for part in val.replace(",", " ").split():
        part = part.strip()
        if part.lstrip("-").isdigit():
            res.append(int(part))
    return res

START_ADMINS = _parse_ids("START_ADMIN") or _parse_ids("STARTS_ADMIN")
ASOSI_ADMINS = _parse_ids("ADMIN_IDS")
SECRET_ADMINS = _parse_ids("SECRET_ADMINS")
ADMINS = set(START_ADMINS + ASOSI_ADMINS + SECRET_ADMINS)

async def is_asosi_admin(user_id: int) -> bool:
    """Foydalanuvchi asosi admin ekanligini tekshiradi (.env yoki DB)"""
    if user_id in ASOSI_ADMINS or user_id in SECRET_ADMINS:
        return True
    try:
        from database import get_admin_type
        db_type = await get_admin_type(user_id)
        if db_type in ("asosi", "secret"):
            return True
    except Exception:
        pass
    if not ASOSI_ADMINS:
        return user_id in ADMINS
    return False

async def is_admin(user_id: int) -> bool:
    """Foydalanuvchi admin ekanligini tekshiradi (xotira, .env yoki DB)"""
    if user_id in ADMINS:
        return True
    try:
        from database import get_admin_type
        db_type = await get_admin_type(user_id)
        if db_type:
            ADMINS.add(user_id)
            return True
    except Exception:
        pass
    return False

# --- KANALLAR RO'YXATI (XOTIRADA SAQLANADI) ---
CHANNELS = []
LINKS = []
CHANNEL_USERNAMES = []
CHANNEL_NAMES = []

MAIN_CHANNELS = []
MAIN_LINKS = []
MAIN_USERNAMES = []
MAIN_CHANNEL_NAMES = []
EXTRA_LINKS = []

async def load_channels():
    """Bazadan barcha kanallar ro'yxatini tezkor xotiraga yuklash"""
    global CHANNELS, LINKS, CHANNEL_USERNAMES, CHANNEL_NAMES
    global MAIN_CHANNELS, MAIN_LINKS, MAIN_USERNAMES, MAIN_CHANNEL_NAMES, EXTRA_LINKS

    try:
        sub_channels = await get_channels_by_type('sub')
        CHANNELS.clear()
        CHANNELS.extend([ch[0] for ch in sub_channels])
        LINKS.clear()
        LINKS.extend([ch[1] for ch in sub_channels])
        CHANNEL_USERNAMES.clear()
        CHANNEL_USERNAMES.extend([ch[2] if len(ch) > 2 else "" for ch in sub_channels])
        CHANNEL_NAMES.clear()
        CHANNEL_NAMES.extend([ch[3] if len(ch) > 3 and ch[3] else "" for ch in sub_channels])

        main_channels = await get_channels_by_type('main')
        MAIN_CHANNELS.clear()
        MAIN_CHANNELS.extend([ch[0] for ch in main_channels])
        MAIN_LINKS.clear()
        MAIN_LINKS.extend([ch[1] for ch in main_channels])
        MAIN_USERNAMES.clear()
        MAIN_USERNAMES.extend([ch[2] if len(ch) > 2 else "" for ch in main_channels])
        MAIN_CHANNEL_NAMES.clear()
        MAIN_CHANNEL_NAMES.extend([ch[3] if len(ch) > 3 and ch[3] else "" for ch in main_channels])

        extra = await get_all_extra_links()
        EXTRA_LINKS.clear()
        EXTRA_LINKS.extend(extra)
    except Exception as e:
        logger.error(f"[LOAD CHANNELS] Qatolik: {e}")

# --- FOYDALANUVCHI MA'LUMOTLARI (SESSIYA KESHI) ---
user_data = {}

# --- BROADCAST SESSIYASI ---
BROADCAST_RUNNING = False
broadcast_session = {
    'running': False,
    'success': 0,
    'fail': 0,
    'total': 0,
    'start_time': 0,
    'flood_wait': 0,
    'admin_id': None,
    'status_msg_id': None
}

# --- HOLATLAR (FSM STATES) ---
class AddAnimeStates(StatesGroup):
    waiting_for_code = State()
    waiting_for_title = State()
    waiting_for_title_confirm = State()
    waiting_for_anime_type = State()
    waiting_for_genre = State()
    waiting_for_ovoz = State()
    waiting_for_poster = State()
    waiting_for_parts = State()

class AdminStates(StatesGroup):
    wait_for_part_code = State()
    wait_for_part_files = State()

class ExtraLinkState(StatesGroup):
    waiting_for_name = State()
    waiting_for_url = State()

class ThumbnailStates(StatesGroup):
    waiting_video = State()
    waiting_video_photo = State()
    waiting_anime_code = State()
    waiting_part_select = State()
    waiting_anime_photo = State()

class LinkChangeStates(StatesGroup):
    waiting_for_anime_code = State()
    waiting_for_link = State()
