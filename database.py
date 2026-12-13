# database.py (YARATUCHI @cryosky) papka Raplit 7.4
from __future__ import annotations

import asyncpg
import os
try:
    import ujson as json
except ImportError:
    import json
import asyncio
from dotenv import load_dotenv
from datetime import date, datetime, timedelta

load_dotenv(override=True)

db_pool: asyncpg.pool.Pool | None = None


async def init_db(retries: int = 5, delay: int = 2):
    global db_pool
    for i in range(retries):
        try:
            db_pool = await asyncpg.create_pool(
                dsn=os.getenv("DATABASE_URL"),
                statement_cache_size=50,
                min_size=2,
                max_size=10,
                timeout=10.0,
                command_timeout=15.0
            )
            async with db_pool.acquire() as conn:
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS users (
                        user_id BIGINT PRIMARY KEY,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        balance INTEGER DEFAULT 0,
                        is_vip BOOLEAN DEFAULT FALSE,
                        vip_until DATE,
                        vip_count INTEGER DEFAULT 0,
                        last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                
                
                try:
                    await conn.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS balance INTEGER DEFAULT 0")
                    await conn.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS is_vip BOOLEAN DEFAULT FALSE")
                    await conn.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS vip_until DATE")
                    await conn.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS vip_count INTEGER DEFAULT 0")
                    await conn.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
                    
                    # --- SHU IKKI QATORNI QO'SHING ---
                    await conn.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS full_name TEXT")
                    await conn.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS username TEXT")
                    await conn.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS is_blocked BOOLEAN DEFAULT FALSE")
                    # ------------------------------

                except Exception as e:
                    pass
                
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS kino_codes (
                        code TEXT PRIMARY KEY,
                        title TEXT,
                        channel TEXT,
                        message_id INTEGER,
                        post_count INTEGER,
                        poster_file_id TEXT,
                        caption TEXT,
                        parts_file_ids TEXT,
                        media_type TEXT DEFAULT 'photo',
                        button_text TEXT,
                        button_url TEXT,
                        genre TEXT DEFAULT 'Anime',
                        forward_enabled BOOLEAN DEFAULT TRUE,
                        channel_username TEXT,
                        ovoz_berdi TEXT
                    );
                """)
                
                try:
                    await conn.execute("ALTER TABLE kino_codes ADD COLUMN IF NOT EXISTS searched INTEGER DEFAULT 0")
                    await conn.execute("ALTER TABLE kino_codes ADD COLUMN IF NOT EXISTS viewed INTEGER DEFAULT 0")
                except Exception:
                    pass
                    
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS anime_unique_stats (
                        user_id BIGINT,
                        code TEXT,
                        action_type TEXT, 
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        PRIMARY KEY (user_id, code, action_type)
                    );
                """)
        
                try:
                    await conn.execute("ALTER TABLE kino_codes ADD COLUMN IF NOT EXISTS media_type TEXT DEFAULT 'photo'")
                    await conn.execute("ALTER TABLE kino_codes ADD COLUMN IF NOT EXISTS button_text TEXT")
                    await conn.execute("ALTER TABLE kino_codes ADD COLUMN IF NOT EXISTS button_url TEXT")
                    await conn.execute("ALTER TABLE kino_codes ADD COLUMN IF NOT EXISTS genre TEXT DEFAULT 'Anime'")
                    await conn.execute("ALTER TABLE kino_codes ADD COLUMN IF NOT EXISTS forward_enabled BOOLEAN DEFAULT TRUE")
                    await conn.execute("ALTER TABLE kino_codes ADD COLUMN IF NOT EXISTS channel_username TEXT")
                    await conn.execute("ALTER TABLE kino_codes ADD COLUMN IF NOT EXISTS ovoz_berdi TEXT")
                    await conn.execute("ALTER TABLE kino_codes ADD COLUMN IF NOT EXISTS anime_type TEXT DEFAULT 'oddiy'")
                except:
                    pass
                
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS stats (
                        code TEXT PRIMARY KEY,
                        searched INTEGER DEFAULT 0,
                        viewed INTEGER DEFAULT 0
                    );
                """)
                
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS admins (
                        user_id BIGINT PRIMARY KEY,
                        admin_type TEXT DEFAULT 'qoshimcha'
                    );
                """)
                
                # admin_type kolonnasini qo'shamiz (eski DB uchun)
                try:
                    await conn.execute("ALTER TABLE admins ADD COLUMN IF NOT EXISTS admin_type TEXT DEFAULT 'qoshimcha'")
                except:
                    pass

                # ososi -> asosi migratsiya
                try:
                    await conn.execute("UPDATE admins SET admin_type = 'asosi' WHERE admin_type = 'ososi'")
                except:
                    pass

                admin_env = os.getenv("ADMIN_IDS", "")
                default_admins = []
                
                if admin_env:
                    try:
                        default_admins = [int(x.strip()) for x in admin_env.split(",") if x.strip().isdigit()]
                    except:
                        pass

                for admin_id in default_admins:
                    await conn.execute(
                        "INSERT INTO admins (user_id, admin_type) VALUES ($1, 'asosi') ON CONFLICT (user_id) DO UPDATE SET admin_type = 'asosi'",
                        admin_id
                    )
                
                # AI uchun dinamik buyruqlar jadvali
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS ai_commands (
                        id SERIAL PRIMARY KEY,
                        command_name TEXT UNIQUE NOT NULL,
                        command_action TEXT NOT NULL,
                        created_by BIGINT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        usage_count INTEGER DEFAULT 0
                    );
                """)

                # AI API kalitlar jadvali
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS ai_api_keys (
                        id SERIAL PRIMARY KEY,
                        slot_tag TEXT,
                        provider TEXT NOT NULL,
                        api_key TEXT NOT NULL,
                        model_id TEXT,
                        display_name TEXT,
                        max_per_min INTEGER DEFAULT 10,
                        added_by BIGINT,
                        is_active BOOLEAN DEFAULT TRUE,
                        model_active BOOLEAN DEFAULT TRUE,
                        added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)

                # AI custom buyruqlar jadvali
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS ai_custom_commands (
                        id SERIAL PRIMARY KEY,
                        cmd_name TEXT UNIQUE NOT NULL,
                        description TEXT,
                        python_code TEXT,
                        created_by BIGINT,
                        approved_by BIGINT,
                        status TEXT DEFAULT 'pending',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)

                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS channels (
                        id SERIAL PRIMARY KEY,
                        channel_id BIGINT NOT NULL,
                        channel_link TEXT NOT NULL,
                        channel_type TEXT NOT NULL,
                        channel_username TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                
                try:
                    await conn.execute("ALTER TABLE channels ADD COLUMN IF NOT EXISTS channel_name TEXT")
                    await conn.execute("ALTER TABLE channels ADD COLUMN IF NOT EXISTS type TEXT NOT NULL DEFAULT 'sub'")
                    await conn.execute("ALTER TABLE channels ADD COLUMN IF NOT EXISTS link TEXT")
                    await conn.execute("ALTER TABLE channels ADD COLUMN IF NOT EXISTS title TEXT")
                except:
                    pass

                try:
                    await conn.execute("ALTER TABLE channels ADD COLUMN IF NOT EXISTS channel_type TEXT NOT NULL DEFAULT ''")
                except:
                    pass

                # channel_id + channel_type va channel_id + type bo'yicha UNIQUE constraint (ikki marta qo'shilmasligi uchun)
                try:
                    await conn.execute("""
                        CREATE UNIQUE INDEX IF NOT EXISTS idx_channels_id_type
                        ON channels (channel_id, channel_type)
                    """)
                    await conn.execute("""
                        CREATE UNIQUE INDEX IF NOT EXISTS idx_channels_channel_id_type
                        ON channels (channel_id, type)
                    """)
                except:
                    pass
                    
               
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS extra_links (
                        id SERIAL PRIMARY KEY,
                        name TEXT UNIQUE NOT NULL,  -- Bu yerda ID emas, Name (TEXT) bo'ladi
                        link TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                
                try:
                    await conn.execute("ALTER TABLE channels ADD COLUMN IF NOT EXISTS channel_username TEXT")
                except:
                    pass

                try:
                    await conn.execute("ALTER TABLE channels ADD COLUMN IF NOT EXISTS channel_link TEXT NOT NULL DEFAULT ''")
                except:
                    pass

                try:
                    await conn.execute("""
                        UPDATE channels
                        SET 
                            channel_type = CASE WHEN COALESCE(channel_type, '') = '' THEN type ELSE channel_type END,
                            type = CASE WHEN COALESCE(type, '') = '' THEN channel_type ELSE type END,
                            channel_link = CASE WHEN COALESCE(channel_link, '') = '' THEN COALESCE(link, '') ELSE channel_link END,
                            link = CASE WHEN COALESCE(link, '') = '' THEN COALESCE(channel_link, '') ELSE link END,
                            channel_name = CASE WHEN COALESCE(channel_name, '') = '' THEN COALESCE(title, '') ELSE channel_name END,
                            title = CASE WHEN COALESCE(title, '') = '' THEN COALESCE(channel_name, '') ELSE title END
                    """)
                except Exception:
                    pass
                
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS bot_settings (
                        key TEXT PRIMARY KEY,
                        value TEXT NOT NULL
                    );
                """)

                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS scheduled_posts (
                        id SERIAL PRIMARY KEY,
                        code TEXT NOT NULL,
                        channel_username TEXT,
                        scheduled_at TIMESTAMP NOT NULL,
                        admin_chat_id BIGINT NOT NULL,
                        status TEXT NOT NULL DEFAULT 'pending',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                
                await conn.execute("""
                    INSERT INTO bot_settings (key, value) VALUES ('bot_active', 'true')
                    ON CONFLICT (key) DO NOTHING
                """)
                
                await conn.execute("""
                    INSERT INTO bot_settings (key, value) VALUES ('card_number', '8600 0000 0000 0000')
                    ON CONFLICT (key) DO NOTHING
                """)
                
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS banned_users (
                        user_id BIGINT PRIMARY KEY,
                        banned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        reason TEXT
                    );
                """)
                
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS vip_prices (
                        tariff TEXT PRIMARY KEY,
                        price INTEGER NOT NULL,
                        days INTEGER NOT NULL
                    );
                """)
                
                await conn.execute("""
                    INSERT INTO vip_prices (tariff, price, days) VALUES ('1month', 15000, 30)
                    ON CONFLICT (tariff) DO NOTHING
                """)
                await conn.execute("""
                    INSERT INTO vip_prices (tariff, price, days) VALUES ('3month', 40000, 90)
                    ON CONFLICT (tariff) DO NOTHING
                """)
                await conn.execute("""
                    INSERT INTO vip_prices (tariff, price, days) VALUES ('6month', 70000, 180)
                    ON CONFLICT (tariff) DO NOTHING
                """)
                
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS payment_requests (
                        id SERIAL PRIMARY KEY,
                        user_id BIGINT NOT NULL,
                        photo_file_id TEXT,
                        amount INTEGER,
                        status TEXT DEFAULT 'pending',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS pending_join_requests (
                        user_id BIGINT NOT NULL,
                        channel_id BIGINT NOT NULL,
                        requested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        PRIMARY KEY (user_id, channel_id)
                    );
                """)
                
                # --- AI LOG TIZIMI ---
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS ai_logs (
                        id SERIAL PRIMARY KEY,
                        action_type TEXT,
                        details TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)

                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS anime_thumbnails (
                        code TEXT,
                        part_num INTEGER,
                        file_id TEXT,
                        UNIQUE(code, part_num)
                    );
                """)

                # --- ANIME MA'LUMOTLAR BAZASI ---
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS anime_info (
                        id SERIAL PRIMARY KEY,
                        name_uz TEXT,
                        name_ru TEXT,
                        name_en TEXT,
                        description TEXT,
                        genre TEXT,
                        episodes TEXT,
                        status TEXT DEFAULT 'davom etmoqda',
                        rating TEXT,
                        year TEXT,
                        added_by BIGINT,
                        approved BOOLEAN DEFAULT FALSE,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)

                # --- ANIME MA'LUMOT SO'ROVLARI ---
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS anime_info_requests (
                        id SERIAL PRIMARY KEY,
                        user_id BIGINT NOT NULL,
                        anime_name TEXT NOT NULL,
                        status TEXT DEFAULT 'pending',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)

                # --- AI SUHBAT TARIXI (24 soatlik) ---
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS ai_conversations (
                        id SERIAL PRIMARY KEY,
                        user_id BIGINT NOT NULL,
                        role VARCHAR(10) NOT NULL,
                        message TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                try:
                    await conn.execute("CREATE INDEX IF NOT EXISTS idx_ai_conv_user ON ai_conversations(user_id, created_at)")
                except:
                    pass

                # --- AI SHAXSIY XOTIRASI (permanent) ---
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS ai_memory (
                        id SERIAL PRIMARY KEY,
                        user_id BIGINT DEFAULT 0,
                        key TEXT NOT NULL,
                        value TEXT NOT NULL,
                        added_by BIGINT NOT NULL DEFAULT 0,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)

                # --- BARCHA JETISPEGEN COLUMN-LARDY QOSU ---
                alter_queries = [
                    # channels jadvali
                    "ALTER TABLE channels ADD COLUMN IF NOT EXISTS channel_link TEXT NOT NULL DEFAULT ''",
                    "ALTER TABLE channels ADD COLUMN IF NOT EXISTS channel_type TEXT NOT NULL DEFAULT ''",
                    "ALTER TABLE channels ADD COLUMN IF NOT EXISTS channel_username TEXT",
                    "ALTER TABLE channels ADD COLUMN IF NOT EXISTS channel_name TEXT",
                    # payment_requests jadvali
                    "ALTER TABLE payment_requests ADD COLUMN IF NOT EXISTS photo_file_id TEXT",
                    "ALTER TABLE payment_requests ADD COLUMN IF NOT EXISTS amount INTEGER",
                    "ALTER TABLE payment_requests ADD COLUMN IF NOT EXISTS status TEXT DEFAULT 'pending'",
                    "ALTER TABLE payment_requests ADD COLUMN IF NOT EXISTS tariff TEXT DEFAULT ''",
                    # users jadvali
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS balance INTEGER DEFAULT 0",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS is_vip BOOLEAN DEFAULT FALSE",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS vip_until TIMESTAMP",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS vip_count INTEGER DEFAULT 0",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS last_active TIMESTAMP",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS full_name TEXT",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS username TEXT",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS is_blocked BOOLEAN DEFAULT FALSE",
                    # kino_codes jadvali
                    "ALTER TABLE kino_codes ADD COLUMN IF NOT EXISTS channel TEXT",
                    "ALTER TABLE kino_codes ADD COLUMN IF NOT EXISTS message_id INTEGER",
                    "ALTER TABLE kino_codes ADD COLUMN IF NOT EXISTS post_count INTEGER DEFAULT 0",
                    "ALTER TABLE kino_codes ADD COLUMN IF NOT EXISTS poster_file_id TEXT",
                    "ALTER TABLE kino_codes ADD COLUMN IF NOT EXISTS caption TEXT DEFAULT ''",
                    "ALTER TABLE kino_codes ADD COLUMN IF NOT EXISTS parts_file_ids TEXT DEFAULT '[]'",
                    "ALTER TABLE kino_codes ADD COLUMN IF NOT EXISTS media_type TEXT DEFAULT 'photo'",
                    "ALTER TABLE kino_codes ADD COLUMN IF NOT EXISTS button_text TEXT",
                    "ALTER TABLE kino_codes ADD COLUMN IF NOT EXISTS button_url TEXT",
                    "ALTER TABLE kino_codes ADD COLUMN IF NOT EXISTS genre TEXT DEFAULT 'Anime'",
                    "ALTER TABLE kino_codes ADD COLUMN IF NOT EXISTS forward_enabled BOOLEAN DEFAULT TRUE",
                    "ALTER TABLE kino_codes ADD COLUMN IF NOT EXISTS channel_username TEXT DEFAULT ''",
                    "ALTER TABLE kino_codes ADD COLUMN IF NOT EXISTS ovoz_berdi TEXT DEFAULT ''",
                    "ALTER TABLE kino_codes ADD COLUMN IF NOT EXISTS searched INTEGER DEFAULT 0",
                    "ALTER TABLE kino_codes ADD COLUMN IF NOT EXISTS viewed INTEGER DEFAULT 0",
                    "ALTER TABLE kino_codes ADD COLUMN IF NOT EXISTS anime_type TEXT DEFAULT 'oddiy'",
                    # scheduled_posts jadvali
                    "ALTER TABLE scheduled_posts ADD COLUMN IF NOT EXISTS status TEXT NOT NULL DEFAULT 'pending'",
                    "ALTER TABLE scheduled_posts ADD COLUMN IF NOT EXISTS channel_username TEXT",
                    "ALTER TABLE scheduled_posts ADD COLUMN IF NOT EXISTS admin_chat_id BIGINT",
                    # anime_info jadvali
                    "ALTER TABLE anime_info ADD COLUMN IF NOT EXISTS end_year TEXT DEFAULT ''",
                    "ALTER TABLE anime_info ADD COLUMN IF NOT EXISTS country TEXT DEFAULT 'Yaponiya'",
                    "ALTER TABLE anime_info ADD COLUMN IF NOT EXISTS air_schedule TEXT DEFAULT ''",
                    # ai_api_keys jadvali
                    "ALTER TABLE ai_api_keys ADD COLUMN IF NOT EXISTS model_active BOOLEAN DEFAULT TRUE",
                    "ALTER TABLE ai_api_keys ADD COLUMN IF NOT EXISTS is_active BOOLEAN DEFAULT TRUE",
                    "ALTER TABLE ai_api_keys ADD COLUMN IF NOT EXISTS display_name TEXT",
                    "ALTER TABLE ai_api_keys ADD COLUMN IF NOT EXISTS max_per_min INTEGER DEFAULT 10",
                    "ALTER TABLE ai_api_keys ADD COLUMN IF NOT EXISTS added_by BIGINT",
                    "ALTER TABLE ai_api_keys ADD COLUMN IF NOT EXISTS model_id TEXT",
                ]
                for q in alter_queries:
                    try:
                        await conn.execute(q)
                    except Exception:
                        pass

                # pg_trgm kengaytimi + GIN indeksi — izdeuni tezlashtiradi
                try:
                    await conn.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
                    await conn.execute("""
                        CREATE INDEX IF NOT EXISTS idx_kino_codes_title_trgm
                        ON kino_codes USING gin (LOWER(title) gin_trgm_ops)
                    """)
                except Exception:
                    pass

            print("[DB] Ulanish muvaffaqiyatli")
            break
        except Exception as e:
            print(f"[DB] Ulanish xatosi ({i+1}/{retries}): {e}")
            if i + 1 == retries:
                raise
            await asyncio.sleep(delay)


async def get_conn() -> asyncpg.pool.Pool:
    global db_pool
    if db_pool is None or getattr(db_pool, '_closed', False):
        await init_db()
    return db_pool


# Endi 3 ta narsani qabul qiladi: user_id, full_name, username
# add_user keshi — har safar UPDATE bermeydi, 10 minutda 1 marta yangilaydi
_user_last_update: dict[int, float] = {}
_USER_UPDATE_TTL = 600  # 10 minut

async def add_user(user_id, full_name, username):
    import time as _time
    now = _time.time()
    last = _user_last_update.get(user_id, 0)

    if now - last < _USER_UPDATE_TTL:
        return  # 10 minut o'tmagan — bazaga bormaydi

    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO users (user_id, full_name, username, last_active)
            VALUES ($1, $2, $3, NOW())
            ON CONFLICT (user_id) DO UPDATE SET last_active=NOW(), full_name=$2, username=$3
        """, user_id, full_name, username)
    _user_last_update[user_id] = now
    # Jad tejash: 10000 dan oshsa, eng eskilarini tozalash
    if len(_user_last_update) > 10000:
        oldest = sorted(_user_last_update, key=lambda k: _user_last_update[k])[:3000]
        for k in oldest:
            _user_last_update.pop(k, None)


async def update_user_activity(user_id):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            UPDATE users SET last_active = CURRENT_TIMESTAMP WHERE user_id = $1
        """, user_id)


async def update_users_activity_batch(user_ids):
    # Batch update: bir SQL-da kop user uchun last_active=NOW() qoyish
    # ANY($1::bigint[]) — bitta indexed scan, juda tez
    if not user_ids:
        return 0
    pool = await get_conn()
    async with pool.acquire() as conn:
        result = await conn.execute("""
            UPDATE users SET last_active = CURRENT_TIMESTAMP
            WHERE user_id = ANY($1::bigint[])
        """, list(user_ids))
        # result format: "UPDATE N"
        try:
            return int(result.split()[-1])
        except Exception:
            return 0


async def get_user_count():
    pool = await get_conn()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("SELECT COUNT(*) FROM users")
        return row[0]


async def get_today_users():
    pool = await get_conn()
    async with pool.acquire() as conn:
        today = date.today()
        row = await conn.fetchrow("""
            SELECT COUNT(*) FROM users WHERE DATE(created_at) = $1
        """, today)
        return row[0] if row else 0


async def get_active_today_users():
    pool = await get_conn()
    async with pool.acquire() as conn:
        today = date.today()
        row = await conn.fetchrow("""
            SELECT COUNT(*) FROM users WHERE DATE(last_active) = $1
        """, today)
        return row[0] if row else 0


async def get_weekly_new_users():
    pool = await get_conn()
    async with pool.acquire() as conn:
        week_ago = date.today() - timedelta(days=7)
        row = await conn.fetchrow("""
            SELECT COUNT(*) FROM users WHERE DATE(created_at) >= $1
        """, week_ago)
        return row[0] if row else 0


async def get_user_profile(user_id: int):
    pool = await get_conn()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT balance, is_vip, vip_until, vip_count
            FROM users WHERE user_id = $1
        """, user_id)
        if row:
            return dict(row)
        return {'balance': 0, 'is_vip': False, 'vip_until': None, 'vip_count': 0}


async def update_user_balance(user_id: int, amount: int):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO users (user_id, balance) VALUES ($1, $2)
            ON CONFLICT (user_id) DO UPDATE SET balance = users.balance + $2
        """, user_id, amount)


async def set_user_balance(user_id: int, amount: int):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO users (user_id, balance) VALUES ($1, $2)
            ON CONFLICT (user_id) DO UPDATE SET balance = $2
        """, user_id, amount)


# VIP keshi — har safar bazaga bormaydi, jadda saqlaydi
_vip_cache: dict[int, tuple[float, bool]] = {}  # {user_id: (vaqt, natija)}
_VIP_CACHE_TTL = 120  # 2 minut

def _set_vip_cache(user_id: int, now: float, val: bool):
    _vip_cache[user_id] = (now, val)
    if len(_vip_cache) > 5000:
        oldest = sorted(_vip_cache, key=lambda k: _vip_cache[k][0])[:2000]
        for k in oldest:
            _vip_cache.pop(k, None)

def invalidate_vip_cache(user_id: int):
    """VIP keshini tozalash."""
    _vip_cache.pop(user_id, None)

async def give_vip(user_id: int, days: int):
    pool = await get_conn()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("SELECT vip_until, vip_count FROM users WHERE user_id = $1", user_id)

        if row and row['vip_until']:
            if row['vip_until'] > date.today():
                new_vip_until = row['vip_until'] + timedelta(days=days)
            else:
                new_vip_until = date.today() + timedelta(days=days)
        else:
            new_vip_until = date.today() + timedelta(days=days)

        vip_count = (row['vip_count'] if row else 0) + 1

        await conn.execute("""
            INSERT INTO users (user_id, is_vip, vip_until, vip_count)
            VALUES ($1, TRUE, $2, $3)
            ON CONFLICT (user_id) DO UPDATE SET
                is_vip = TRUE,
                vip_until = $2,
                vip_count = $3
        """, user_id, new_vip_until, vip_count)
    invalidate_vip_cache(user_id)


async def remove_vip(user_id: int):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            UPDATE users SET is_vip = FALSE, vip_until = NULL
            WHERE user_id = $1
        """, user_id)
    invalidate_vip_cache(user_id)

async def is_user_vip(user_id: int):
    import time as _time
    now = _time.time()

    # Keshdan tekshirish
    if user_id in _vip_cache:
        cached_time, cached_result = _vip_cache[user_id]
        if now - cached_time < _VIP_CACHE_TTL:
            return cached_result

    pool = await get_conn()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT is_vip, vip_until FROM users WHERE user_id = $1
        """, user_id)

        if not row:
            _set_vip_cache(user_id, now, False)
            return False

        if row['is_vip'] and row['vip_until']:
            vip_until = row['vip_until']

            if isinstance(vip_until, datetime):
                vip_until = vip_until.date()

            if vip_until < date.today():
                await remove_vip(user_id)
                _set_vip_cache(user_id, now, False)
                return False
            _set_vip_cache(user_id, now, True)
            return True

        _set_vip_cache(user_id, now, False)
        return False

async def get_all_vip_users():
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT user_id, vip_until FROM users
            WHERE is_vip = TRUE AND vip_until >= $1
            ORDER BY vip_until DESC
        """, date.today())
        return [dict(row) for row in rows]


async def get_all_vip_user_ids():
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT user_id FROM users
            WHERE is_vip = TRUE AND vip_until >= $1 AND is_blocked = FALSE
        """, date.today())
        return [row["user_id"] for row in rows]


async def get_all_regular_user_ids():
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT user_id FROM users
            WHERE (is_vip = FALSE OR vip_until < $1) AND is_blocked = FALSE
        """, date.today())
        return [row["user_id"] for row in rows]


async def get_vip_prices():
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT tariff, price, days FROM vip_prices ORDER BY days")
        return {row['tariff']: {'price': row['price'], 'days': row['days']} for row in rows}


async def update_vip_price(tariff: str, price: int):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            UPDATE vip_prices SET price = $1 WHERE tariff = $2
        """, price, tariff)


async def get_card_number():
    pool = await get_conn()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT value FROM bot_settings WHERE key = 'card_number'
        """)
        if row:
            return row['value']
        return '8600 0000 0000 0000'


async def set_card_number(card: str):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO bot_settings (key, value) VALUES ('card_number', $1)
            ON CONFLICT (key) DO UPDATE SET value = $1
        """, card)


async def add_payment_request(user_id: int, photo_file_id: str, amount: int = None, tariff: str = ""):
    pool = await get_conn()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO payment_requests (user_id, photo_file_id, amount, tariff)
            VALUES ($1, $2, $3, $4) RETURNING id
        """, user_id, photo_file_id, amount, tariff)
        return row['id'] if row else None


async def get_pending_payment_requests():
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT id, user_id, photo_file_id, amount, created_at
            FROM payment_requests
            WHERE status = 'pending'
            ORDER BY created_at DESC
        """)
        return [dict(row) for row in rows]


async def approve_payment_request(request_id: int, amount: int):
    pool = await get_conn()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT user_id FROM payment_requests WHERE id = $1
        """, request_id)
        
        if row:
            user_id = row['user_id']
            await conn.execute("""
                UPDATE payment_requests SET status = 'approved', amount = $1
                WHERE id = $2
            """, amount, request_id)
            await update_user_balance(user_id, amount)
            return user_id
        return None


async def reject_payment_request(request_id: int):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            UPDATE payment_requests SET status = 'rejected'
            WHERE id = $1
        """, request_id)


async def add_anime(code, title, poster_file_id, parts_file_ids, caption="", media_type="photo", genre="Anime", forward_enabled=True, channel_username="", ovoz_berdi="", anime_type="oddiy"):
    pool = await get_conn()
    async with pool.acquire() as conn:
        parts_json = json.dumps(parts_file_ids)
        post_count = len(parts_file_ids)

        await conn.execute("""
            INSERT INTO kino_codes (
                code, title, poster_file_id, caption, parts_file_ids,
                post_count, media_type, genre, forward_enabled, channel_username,
                ovoz_berdi, anime_type
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
            ON CONFLICT (code) DO UPDATE SET
                title = EXCLUDED.title,
                poster_file_id = EXCLUDED.poster_file_id,
                caption = EXCLUDED.caption,
                parts_file_ids = EXCLUDED.parts_file_ids,
                post_count = EXCLUDED.post_count,
                media_type = EXCLUDED.media_type,
                genre = EXCLUDED.genre,
                forward_enabled = EXCLUDED.forward_enabled,
                channel_username = EXCLUDED.channel_username,
                ovoz_berdi = EXCLUDED.ovoz_berdi,
                anime_type = EXCLUDED.anime_type;
        """,
        code, title, poster_file_id, caption, parts_json, post_count, media_type,
        genre, forward_enabled, channel_username, ovoz_berdi, anime_type)

        await conn.execute("""
            INSERT INTO stats (code) VALUES ($1)
            ON CONFLICT DO NOTHING
        """, code)
    invalidate_anime_cache(code)


# Anime keshi — har safar bazaga bormaydi, 5 minut saqlaydi
_anime_cache: dict[str, tuple[float, dict | None]] = {}  # {code: (vaqt, natija)}
_ANIME_CACHE_TTL = 300  # 5 minut

def invalidate_anime_cache(code: str = None):
    """Anime keshini tozalash. code=None bolsa hammasini tozalaydi."""
    if code is None:
        _anime_cache.clear()
    else:
        _anime_cache.pop(code, None)

def clear_all_caches():
    """Barcha kesh va xotiralarni tozalaydi"""
    _vip_cache.clear()
    _anime_cache.clear()
    _banned_users_cache.clear()
    global _banned_cache_loaded
    _banned_cache_loaded = False

async def get_kino_by_code(code):
    # Keshdan tekshirish
    import time as _time
    now = _time.time()
    if code in _anime_cache:
        cached_time, cached_data = _anime_cache[code]
        if now - cached_time < _ANIME_CACHE_TTL:
            return cached_data

    pool = await get_conn()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT code, title, poster_file_id, caption, parts_file_ids,
                   post_count, channel, message_id, media_type, button_text, button_url,
                   genre, forward_enabled, channel_username, ovoz_berdi, anime_type,
                   searched, viewed
            FROM kino_codes
            WHERE code = $1
        """, code)
        if row:
            data = dict(row)
            data["parts_file_ids"] = json.loads(data["parts_file_ids"]) if data.get("parts_file_ids") else []
            _anime_cache[code] = (now, data)
            return data
        _anime_cache[code] = (now, None)
        return None


async def get_all_codes():
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT code, title, poster_file_id, caption, parts_file_ids,
                   post_count, channel, message_id, media_type, button_text, button_url,
                   genre, forward_enabled, channel_username, ovoz_berdi, anime_type
            FROM kino_codes
        """)
        result = []
        for row in rows:
            item = dict(row)
            item["parts_file_ids"] = json.loads(item["parts_file_ids"]) if item.get("parts_file_ids") else []
            result.append(item)
        return result


async def update_anime_type(code, anime_type):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute(
            "UPDATE kino_codes SET anime_type = $1 WHERE code = $2",
            anime_type, code
        )
    invalidate_anime_cache(code)


async def get_codes_by_type(anime_type):
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT code, title, poster_file_id, caption, parts_file_ids,
                   post_count, channel, message_id, media_type, button_text, button_url,
                   genre, forward_enabled, channel_username, ovoz_berdi, anime_type
            FROM kino_codes
            WHERE anime_type = $1
        """, anime_type)
        result = []
        for row in rows:
            item = dict(row)
            item["parts_file_ids"] = json.loads(item["parts_file_ids"]) if item.get("parts_file_ids") else []
            result.append(item)
        return result


async def delete_kino_code(code):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("DELETE FROM stats WHERE code = $1", code)
        result = await conn.execute("DELETE FROM kino_codes WHERE code = $1", code)
    invalidate_anime_cache(code)
    return result.endswith("1")


# database.py - increment_stat (YANGILANGAN)

async def increment_stat(code: str, action_type: str, user_id: int = None):
    """
    Statistikani yig'ish: Umumiy sonni ko'paytiramiz + Unikal odamni saqlaymiz.
    """
    pool = await get_conn()
    async with pool.acquire() as conn:
        # 1. Umumiy sonni (counter) ko'paytiramiz (Eski usul)
        if action_type == "searched":
            await conn.execute("UPDATE kino_codes SET searched = searched + 1 WHERE code = $1", code)
        elif action_type == "viewed":
            await conn.execute("UPDATE kino_codes SET viewed = viewed + 1 WHERE code = $1", code)

        # 2. Agar user_id kelsa, UNIKAL jadvalga yozamiz
        if user_id:
            # "ON CONFLICT DO NOTHING" - agar bu odam oldin izlagan bo'lsa, ikkinchi marta qo'shmaymiz
            await conn.execute("""
                INSERT INTO anime_unique_stats (user_id, code, action_type)
                VALUES ($1, $2, $3)
                ON CONFLICT (user_id, code, action_type) DO NOTHING
            """, user_id, code, action_type)

# database.py ichiga (eski get_code_stat o'rniga qo'ying)

# database.py - get_code_stat (YANGILANGAN)

async def get_code_stat(code: str):
    pool = await get_conn()
    async with pool.acquire() as conn:
        # 1. Umumiy sonlarni olamiz
        row = await conn.fetchrow("SELECT searched, viewed FROM kino_codes WHERE code = $1", code)
        if not row:
            return None
            
        total_searched = row['searched']
        total_viewed = row['viewed']
        
        # 2. Unikal foydalanuvchilar sonini hisoblaymiz
        unique_searched = await conn.fetchval("""
            SELECT COUNT(*) FROM anime_unique_stats 
            WHERE code = $1 AND action_type = 'searched'
        """, code)
        
        unique_viewed = await conn.fetchval("""
            SELECT COUNT(*) FROM anime_unique_stats 
            WHERE code = $1 AND action_type = 'viewed'
        """, code)

        # 3. Reytingni hisoblaymiz (Umumiy izlash bo'yicha)
        rank_row = await conn.fetchval("SELECT COUNT(*) FROM kino_codes WHERE searched > $1", total_searched)
        rank = rank_row + 1
        
        return {
            "total_searched": total_searched,
            "unique_searched": unique_searched,
            "total_viewed": total_viewed,
            "unique_viewed": unique_viewed,
            "rank": rank
        }

async def get_next_code() -> str:
    """Eng katta raqamli kodni topib, +1 qilib qaytaradi."""
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT code FROM kino_codes")
        max_num = 0
        for row in rows:
            try:
                num = int(row['code'])
                if num > max_num:
                    max_num = num
            except (ValueError, TypeError):
                pass
        return str(max_num + 1)

async def update_anime_code(old_code, new_code, new_title):
    pool = await get_conn()
    async with pool.acquire() as conn:
        if old_code != new_code:
            exists = await conn.fetchrow("SELECT 1 FROM kino_codes WHERE code = $1", new_code)
            if exists:
                return "exists"
        await conn.execute("""
            UPDATE kino_codes SET code = $1, title = $2 WHERE code = $3
        """, new_code, new_title, old_code)
    invalidate_anime_cache(old_code)
    invalidate_anime_cache(new_code)
    return "ok"


async def get_all_admins():
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT user_id, admin_type FROM admins")
        return {row["user_id"]: row["admin_type"] for row in rows}


async def add_admin(user_id: int, admin_type: str = "qoshimcha"):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute(
            "INSERT INTO admins (user_id, admin_type) VALUES ($1, $2) ON CONFLICT (user_id) DO UPDATE SET admin_type = $2",
            user_id, admin_type
        )


async def remove_admin(user_id: int):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("DELETE FROM admins WHERE user_id = $1", user_id)


async def get_admin_type(user_id: int):
    pool = await get_conn()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("SELECT admin_type FROM admins WHERE user_id = $1", user_id)
        return row["admin_type"] if row else None


async def set_admin_type(user_id: int, admin_type: str):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute(
            "UPDATE admins SET admin_type = $1 WHERE user_id = $2",
            admin_type, user_id
        )


async def get_all_user_ids():
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT user_id FROM users WHERE is_blocked = FALSE")
        return [row["user_id"] for row in rows]


async def set_user_blocked(user_id: int, blocked: bool):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute(
            "UPDATE users SET is_blocked = $1 WHERE user_id = $2",
            blocked, user_id
        )


async def get_blocked_count():
    pool = await get_conn()
    async with pool.acquire() as conn:
        return await conn.fetchval("SELECT COUNT(*) FROM users WHERE is_blocked = TRUE")


# database.py

# database.py - add_part_to_anime (FOR UPDATE - YANGI TALQIN)

async def add_part_to_anime(code: str, file_id: str):
    """
    Yangi qismni xavfsiz (navbat bilan) qo'shish.
    FOR UPDATE yordamida bir vaqtning o'zida kelgan videolarni 
    bir-birini ustiga yozib yuborishidan saqlaydi.
    """
    pool = await get_conn()
    async with pool.acquire() as conn:
        async with conn.transaction(): # Tranzaksiya ochamiz
            # 1. FOR UPDATE - bu satrni bloklaymiz (boshqa videolar navbatda turadi)
            row = await conn.fetchrow("SELECT parts_file_ids FROM kino_codes WHERE code = $1 FOR UPDATE", code)
            
            parts_list = []
            if row and row['parts_file_ids']:
                try:
                    parts_list = json.loads(row['parts_file_ids'])
                except:
                    parts_list = []
            
            # 2. Ro'yxatga qo'shamiz
            parts_list.append(file_id)
            new_count = len(parts_list)
            
            # 3. Yangilaymiz
            await conn.execute("""
                UPDATE kino_codes 
                SET parts_file_ids = $1, post_count = $2 
                WHERE code = $3
            """, json.dumps(parts_list), new_count, code)
            
            # 4. Yangi sonni qaytaramiz (main.py-da to'g'ri javob berish uchun)
            invalidate_anime_cache(code)
            return new_count

async def delete_part_from_anime(code: str, part_number: int):
    pool = await get_conn()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("SELECT parts_file_ids FROM kino_codes WHERE code=$1", code)
        if not row or not row["parts_file_ids"]:
            return False
        parts = json.loads(row["parts_file_ids"])
        if part_number < 1 or part_number > len(parts):
            return False
        parts.pop(part_number - 1)
        await conn.execute(
            "UPDATE kino_codes SET parts_file_ids=$1, post_count=$2 WHERE code=$3",
            json.dumps(parts),
            len(parts),
            code
        )
    invalidate_anime_cache(code)
    return True


async def search_anime_by_name(query: str, limit: int = 10):
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT code, title, post_count
            FROM kino_codes
            WHERE LOWER(title) LIKE LOWER($1)
            LIMIT $2
        """, f"%{query}%", limit)
        return [dict(row) for row in rows]


async def search_anime_full(query: str, limit: int = 20):
    """Inline qidirish uchun — poster, genre, qismlar soni bilan.
    So'zlarni alohida qidiradi: 'test anime' → title da 'test' VA 'anime' bor animalar."""
    pool = await get_conn()
    async with pool.acquire() as conn:
        # 1. Avval aniq kod bo'yicha qidirish
        code_row = await conn.fetch("""
            SELECT code, title, poster_file_id, media_type, post_count, genre, ovoz_berdi, searched
            FROM kino_codes WHERE code = $1
        """, query.strip())

        # 2. Aniq nom bo'yicha qidirish
        name_rows = await conn.fetch("""
            SELECT code, title, poster_file_id, media_type, post_count, genre, ovoz_berdi, searched
            FROM kino_codes
            WHERE LOWER(title) LIKE LOWER($1)
            LIMIT $2
        """, f"%{query}%", limit)

        # 3. So'zlarni alohida qidirish (masalan: "test" → "Test anime", "Testing 123")
        words = [w for w in query.split() if len(w) >= 2]
        word_rows = []
        if words:
            # Har bir so'z uchun LIKE shart
            conditions = " AND ".join([f"LOWER(title) LIKE LOWER('%' || ${i+1} || '%')" for i in range(len(words))])
            sql = f"""
                SELECT code, title, poster_file_id, media_type, post_count, genre, ovoz_berdi, searched
                FROM kino_codes WHERE {conditions} LIMIT {limit}
            """
            word_rows = await conn.fetch(sql, *words)

        # Natijalarni birlashtirish (dublikat yo'q)
        seen_codes = set()
        result = []
        for row_list in [code_row, name_rows, word_rows]:
            for row in row_list:
                d = dict(row)
                if d['code'] not in seen_codes:
                    seen_codes.add(d['code'])
                    result.append(d)
        return result[:limit]


async def update_anime_poster(code, poster_file_id, caption, media_type, button_text=None, button_url=None):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            UPDATE kino_codes
            SET poster_file_id = $1, caption = $2, media_type = $3, button_text = $4, button_url = $5
            WHERE code = $6
        """, poster_file_id, caption, media_type, button_text, button_url, code)
    invalidate_anime_cache(code)


async def get_channels_by_type(channel_type: str):
    pool = await get_conn()
    async with pool.acquire() as conn:
        ctype = str(channel_type).strip().lower()
        rows = await conn.fetch("""
            SELECT channel_id, 
                   COALESCE(NULLIF(channel_link, ''), link, '') as ch_link,
                   COALESCE(channel_username, '') as ch_user, 
                   COALESCE(NULLIF(channel_name, ''), title, '') as ch_name
            FROM channels 
            WHERE channel_type = $1 OR type = $1
        """, ctype)
        return [(row['channel_id'], row['ch_link'], row['ch_user'], row['ch_name']) for row in rows]

# 1. Kanal bormi, yo'qmi tekshiruvchi funksiya
async def check_channel_exists(channel_id: int, channel_type: str):
    pool = await get_conn()
    async with pool.acquire() as conn:
        cid = int(channel_id)
        ctype = str(channel_type).strip().lower()
        result = await conn.fetchrow("""
            SELECT 1 FROM channels 
            WHERE channel_id = $1 AND (channel_type = $2 OR type = $2)
        """, cid, ctype)
        return True if result else False
        
# 2. Kanal qo'shish funksiyasi
async def add_channel_to_db(channel_id: int, channel_link: str, channel_type: str, channel_username: str = "", channel_name: str = ""):
    cid = int(channel_id)
    ctype = str(channel_type).strip().lower()
    if ctype not in ('sub', 'main'):
        ctype = 'sub'

    clink = str(channel_link).strip()
    cuser = str(channel_username).strip().replace('@', '') if channel_username else ""
    cname = str(channel_name).strip() if channel_name else ""

    pool = await get_conn()
    async with pool.acquire() as conn:
        existing = await conn.fetchrow("""
            SELECT channel_id FROM channels 
            WHERE channel_id = $1 AND (channel_type = $2 OR type = $2)
        """, cid, ctype)

        await conn.execute("""
            INSERT INTO channels (
                channel_id, type, channel_type, 
                link, channel_link, 
                channel_username, 
                title, channel_name
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            ON CONFLICT (channel_id, type) DO UPDATE SET
                channel_type = EXCLUDED.channel_type,
                link = EXCLUDED.link,
                channel_link = EXCLUDED.channel_link,
                channel_username = CASE WHEN EXCLUDED.channel_username <> '' THEN EXCLUDED.channel_username ELSE channels.channel_username END,
                title = CASE WHEN EXCLUDED.title <> '' THEN EXCLUDED.title ELSE channels.title END,
                channel_name = CASE WHEN EXCLUDED.channel_name <> '' THEN EXCLUDED.channel_name ELSE channels.channel_name END
        """, cid, ctype, ctype, clink, clink, cuser, cname, cname)

        if existing:
            return "exists"
        return "added"

async def delete_channel_from_db(channel_id, channel_type=None):
    """
    Kanalni bazadan o'chirib tashlaydi.
    channel_type berilsa — faqat shu turdagi kanalni o'chiradi.
    """
    pool = await get_conn()
    async with pool.acquire() as conn:
        cid = int(channel_id)
        if channel_type:
            ctype = str(channel_type).strip().lower()
            await conn.execute("""
                DELETE FROM channels 
                WHERE channel_id = $1 AND (channel_type = $2 OR type = $2)
            """, cid, ctype)
        else:
            await conn.execute("DELETE FROM channels WHERE channel_id = $1", cid)
        
        try:
            await conn.execute("DELETE FROM pending_join_requests WHERE channel_id = $1", cid)
        except Exception:
            pass

async def set_bot_active(is_active: bool):
    pool = await get_conn()
    async with pool.acquire() as conn:
        value = 'true' if is_active else 'false'
        await conn.execute("""
            INSERT INTO bot_settings (key, value) VALUES ('bot_active', $1)
            ON CONFLICT (key) DO UPDATE SET value = $1
        """, value)


async def get_bot_active():
    pool = await get_conn()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT value FROM bot_settings WHERE key = 'bot_active'
        """)
        if row:
            return row['value'] == 'true'
        return True


async def delete_user(user_id: int):
    """Foydalanuvchini bazadan to'liq o'chirish"""
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("DELETE FROM users WHERE user_id = $1", user_id)
        await conn.execute("DELETE FROM banned_users WHERE user_id = $1", user_id)
        return True


async def delete_all_users():
    """Barcha foydalanuvchilarni bazadan o'chirish"""
    pool = await get_conn()
    async with pool.acquire() as conn:
        result = await conn.execute("DELETE FROM users")
        await conn.execute("DELETE FROM banned_users")
        # Raqamni olish
        count = int(result.split()[-1]) if result else 0
        return count


async def delete_all_animes():
    """Barcha animelarni bazadan o'chirish"""
    pool = await get_conn()
    async with pool.acquire() as conn:
        result = await conn.execute("DELETE FROM kino_codes")
        await conn.execute("DELETE FROM stats")
        count = int(result.split()[-1]) if result else 0
        return count


# Ban keshi — har safar bazaga bormaydi, jadda saqlaydi
_banned_users_cache: set[int] = set()
_banned_cache_loaded = False

async def _load_banned_cache():
    """Botni ishga tushirganda barcha banlangan userlarni jadga yuklash."""
    global _banned_cache_loaded
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT user_id FROM banned_users")
        _banned_users_cache.clear()
        for row in rows:
            _banned_users_cache.add(row['user_id'])
    _banned_cache_loaded = True

async def ban_user(user_id: int, reason: str = ""):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO banned_users (user_id, reason) VALUES ($1, $2)
            ON CONFLICT (user_id) DO UPDATE SET reason = $2
        """, user_id, reason)
    _banned_users_cache.add(user_id)


async def unban_user(user_id: int):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            DELETE FROM banned_users WHERE user_id = $1
        """, user_id)
    _banned_users_cache.discard(user_id)


async def is_user_banned(user_id: int) -> bool:
    if not _banned_cache_loaded:
        await _load_banned_cache()
    return user_id in _banned_users_cache


async def get_all_banned_users():
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT user_id, reason, banned_at FROM banned_users
        """)
        return [dict(row) for row in rows]


async def add_multiple_users(user_ids: list):
    pool = await get_conn()
    async with pool.acquire() as conn:
        for user_id in user_ids:
            await conn.execute("""
                INSERT INTO users (user_id) VALUES ($1) ON CONFLICT DO NOTHING
            """, user_id)


async def set_anime_forward_status(code: str, enabled: bool):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            UPDATE kino_codes SET forward_enabled = $1 WHERE code = $2
        """, enabled, code)
    invalidate_anime_cache(code)


async def get_anime_forward_status(code: str):
    pool = await get_conn()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT forward_enabled FROM kino_codes WHERE code = $1
        """, code)
        return row['forward_enabled'] if row else True


async def update_anime_genre(code: str, genre: str):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            UPDATE kino_codes SET genre = $1 WHERE code = $2
        """, genre, code)
    invalidate_anime_cache(code)


async def update_anime_title(code: str, title: str):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            UPDATE kino_codes SET title = $1 WHERE code = $2
        """, title, code)
    invalidate_anime_cache(code)


async def update_anime_ovoz(code: str, ovoz_berdi: str):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            UPDATE kino_codes SET ovoz_berdi = $1 WHERE code = $2
        """, ovoz_berdi, code)
    invalidate_anime_cache(code)


async def update_anime_button_link(code: str, button_url: str, button_text: str = None):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            UPDATE kino_codes SET button_url = $1, button_text = $2 WHERE code = $3
        """, button_url, button_text, code)
    invalidate_anime_cache(code)


async def get_anime_by_genre(genre: str, limit: int = 20):
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT code, title, genre, post_count
            FROM kino_codes
            WHERE LOWER(genre) LIKE LOWER($1)
            LIMIT $2
        """, f"%{genre}%", limit)
        return [dict(row) for row in rows]


async def get_all_genres():
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT DISTINCT genre FROM kino_codes 
            WHERE genre IS NOT NULL AND genre != ''
        """)
        
        all_genres = set()
        for row in rows:
            raw_genre = row['genre']
            import re
            parts = re.split(r'[,\.\/\s]+', raw_genre) 
            
            for part in parts:
                clean = part.strip().capitalize()
                if len(clean) > 2 and clean.lower() not in ["va", "bilan", "janr"]: 
                    all_genres.add(clean)
        
        return sorted(list(all_genres))


async def get_top_anime(limit: int = 10):
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT code, title, genre, post_count, searched
            FROM kino_codes
            ORDER BY searched DESC
            LIMIT $1
        """, limit)
        return [dict(row) for row in rows]


async def get_random_anime(limit: int = 1):
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT code, title, genre, post_count
            FROM kino_codes
            ORDER BY RANDOM()
            LIMIT $1
        """, limit)
        return [dict(row) for row in rows]


async def add_pending_request(user_id: int, channel_id: int):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO pending_join_requests (user_id, channel_id)
            VALUES ($1, $2)
            ON CONFLICT (user_id, channel_id) DO UPDATE SET requested_at = CURRENT_TIMESTAMP
        """, user_id, channel_id)


async def is_request_pending(user_id: int, channel_id: int) -> bool:
    pool = await get_conn()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT 1 FROM pending_join_requests 
            WHERE user_id = $1 AND channel_id = $2
        """, user_id, channel_id)
        return row is not None


async def remove_pending_request(user_id: int, channel_id: int):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            DELETE FROM pending_join_requests WHERE user_id = $1 AND channel_id = $2
        """, user_id, channel_id)

async def remove_all_pending_requests(user_id: int):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            DELETE FROM pending_join_requests WHERE user_id = $1
        """, user_id)


async def get_pending_request_count(channel_id: int) -> int:
    """Kanaldagi kutilayotgan zajavkalar sonini qaytaradi"""
    pool = await get_conn()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT COUNT(*) as cnt FROM pending_join_requests WHERE channel_id = $1", channel_id
        )
        return row['cnt'] if row else 0


async def get_all_pending_request_users(channel_id: int) -> list:
    """Kanaldagi barcha kutilayotgan zajavka user_id larini qaytaradi"""
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT user_id FROM pending_join_requests WHERE channel_id = $1", channel_id
        )
        return [r['user_id'] for r in rows]


async def approve_all_pending_requests(channel_id: int) -> int:
    """Kanaldagi barcha zajavkalarni o'chiradi (qabul qilingandan keyin)"""
    pool = await get_conn()
    async with pool.acquire() as conn:
        result = await conn.execute(
            "DELETE FROM pending_join_requests WHERE channel_id = $1", channel_id
        )
        # "DELETE X" dan sonini olish
        count = int(result.split()[-1]) if result else 0
        return count


# --- AI VA LOGLAR UCHUN KERAKLI FUNKSIYALAR (QAYTA TIKLANDI) ---

async def log_ai_action(action_type: str, details: str):
    """AI qilgan ishini bazaga yozib qo'yadi"""
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("INSERT INTO ai_logs (action_type, details) VALUES ($1, $2)", action_type, details)

# --- QO'SHIMCHA HAVOLALAR (INSTAGRAM, TIKTOK) UCHUN ---

async def add_extra_link(name: str, link: str):
    """Yangi havolani bazaga qo'shadi (Name - matn bo'ladi)"""
    pool = await get_conn()
    async with pool.acquire() as conn:
        # channel_id (int) emas, name (text) ishlatamiz!
        await conn.execute("""
            INSERT INTO extra_links (name, link) VALUES ($1, $2)
            ON CONFLICT (name) DO UPDATE SET link = $2
        """, name, link)

async def get_all_extra_links():
    """Barcha qo'shimcha havolalarni qaytaradi"""
    pool = await get_conn()
    async with pool.acquire() as conn:
        try:
            rows = await conn.fetch("SELECT name, link FROM extra_links ORDER BY created_at ASC")
            return [(row['name'], row['link']) for row in rows]
        except Exception:
            # Agar jadval topilmasa, bo'sh qaytaramiz
            return []

async def delete_extra_link(identifier: str):
    """Havolani nomi yoki ID si bo'yicha o'chiradi"""
    pool = await get_conn()
    async with pool.acquire() as conn:
        if str(identifier).isdigit():
            await conn.execute("DELETE FROM extra_links WHERE id = $1", int(identifier))
        else:
            await conn.execute("DELETE FROM extra_links WHERE name = $1", identifier)
        
async def get_all_extra_links_with_ids():
    """Barcha qo'shimcha havolalarni ID lari bilan birga qaytaradi"""
    pool = await get_conn()
    async with pool.acquire() as conn:
        try:
            rows = await conn.fetch("SELECT id, name, link FROM extra_links ORDER BY created_at ASC")
            return [(row['id'], row['name'], row['link']) for row in rows]
        except Exception:
            return []

async def clear_all_extra_links():
    """hamma qoshimcha link lar ochirildi"""
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("DELETE FROM extra_links")


async def set_global_forward_lock(is_locked: bool):
    """
    True = Barcha animelar bloklanadi (Global Private)
    False = Har bir anime o'z sozlamasi bilan ishlaydi
    """
    pool = await get_conn()
    async with pool.acquire() as conn:
        value = 'true' if is_locked else 'false'
        await conn.execute("""
            INSERT INTO bot_settings (key, value) VALUES ('global_forward_lock', $1)
            ON CONFLICT (key) DO UPDATE SET value = $1
        """, value)

async def get_global_forward_lock():
    pool = await get_conn()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT value FROM bot_settings WHERE key = 'global_forward_lock'
        """)
        # Agar bazada hech narsa bo'lmasa, default FALSE (blok yo'q)
        if row:
            return row['value'] == 'true'
        return False

async def set_kodlar_royxati_mode(all_at_once: bool):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO bot_settings (key, value) VALUES ('kodlar_royxati_mode', $1)
            ON CONFLICT (key) DO UPDATE SET value = $1
        """, 'all' if all_at_once else 'bolim')

async def get_kodlar_royxati_mode():
    pool = await get_conn()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT value FROM bot_settings WHERE key = 'kodlar_royxati_mode'
        """)
        if row:
            return row['value']
        return 'bolim'


async def set_animeler_royxati_mode(all_at_once: bool):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO bot_settings (key, value) VALUES ('animeler_royxati_mode', $1)
            ON CONFLICT (key) DO UPDATE SET value = $1
        """, 'all' if all_at_once else 'bolim')

async def get_animeler_royxati_mode():
    pool = await get_conn()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT value FROM bot_settings WHERE key = 'animeler_royxati_mode'
        """)
        if row:
            return row['value']
        return 'bolim'


async def set_auto_kod_mode(enabled: bool):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO bot_settings (key, value) VALUES ('auto_kod', $1)
            ON CONFLICT (key) DO UPDATE SET value = $1
        """, 'true' if enabled else 'false')

async def get_auto_kod_mode():
    pool = await get_conn()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT value FROM bot_settings WHERE key = 'auto_kod'
        """)
        if row:
            return row['value'] == 'true'
        return True  # default: auto kod yoqilgan


async def get_full_stat_data():
    """
    Barcha statistik ma'lumotlarni bitta samarali so'rovda oladi.
    Bu serverga yuklamani kamaytiradi va tezlikni oshiradi.
    """
    pool = await get_conn()
    async with pool.acquire() as conn:
        now = datetime.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_ago = now - timedelta(days=7)
        month_ago = now - timedelta(days=30)
        today_date = date.today()

        user_stats = await conn.fetchrow("""
            SELECT
                COUNT(*) AS total_users,
                COUNT(*) FILTER (WHERE created_at >= $1) AS new_today,
                COUNT(*) FILTER (WHERE created_at >= $2) AS new_week,
                COUNT(*) FILTER (WHERE created_at >= $3) AS new_month,
                COUNT(*) FILTER (WHERE last_active >= $1) AS active_today,
                COUNT(*) FILTER (WHERE last_active >= $2) AS active_week,
                COUNT(*) FILTER (WHERE last_active >= $3) AS active_month,
                COUNT(*) FILTER (WHERE is_blocked = TRUE) AS blocked_users,
                COUNT(*) FILTER (WHERE is_vip = TRUE AND vip_until >= $4) AS vip_users
            FROM users
        """, today_start, week_ago, month_ago, today_date)

        total_anime = await conn.fetchval("SELECT COUNT(*) FROM kino_codes")

        bot_active_row = await conn.fetchrow("SELECT value FROM bot_settings WHERE key = 'bot_active'")
        bot_active = bot_active_row['value'] == 'true' if bot_active_row else True

        return {
            "total_users": user_stats['total_users'] if user_stats else 0,
            "new_today": user_stats['new_today'] if user_stats else 0,
            "active_today": user_stats['active_today'] if user_stats else 0,
            "new_week": user_stats['new_week'] if user_stats else 0,
            "active_week": user_stats['active_week'] if user_stats else 0,
            "new_month": user_stats['new_month'] if user_stats else 0,
            "active_month": user_stats['active_month'] if user_stats else 0,
            "total_anime": total_anime or 0,
            "bot_active": bot_active,
            "blocked_users": user_stats['blocked_users'] if user_stats else 0,
            "vip_users": user_stats['vip_users'] if user_stats else 0
        }

async def get_total_searches() -> int:
    """Barcha kino_codes.searched ustunlari yig'indisini qaytaradi"""
    pool = await get_conn()
    async with pool.acquire() as conn:
        result = await conn.fetchval("SELECT COALESCE(SUM(searched), 0) FROM kino_codes")
        return int(result)

# clean_old_logs removed

# get_recent_logs removed

async def get_all_anime_list_for_ai():
    """
    AI ga bazadagi barcha animelarni ko'rsatish uchun ro'yxatni oladi.
    """
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT code, title, genre FROM kino_codes 
            ORDER BY code ASC
        """)
        
        anime_list = []
        for row in rows:
            line = f"Kod: {row['code']} | Nomi: {row['title']} | Janr: {row['genre']}"
            anime_list.append(line)
            
        return "\n".join(anime_list)


def date_converter(obj):
    """JSON serialization uchun date/datetime konvertori"""
    from datetime import date, datetime
    if isinstance(obj, (date, datetime)):
        return obj.isoformat()
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


async def get_full_database_dump():
    """Barcha bazani JSON formatida qaytaradi (backup uchun)"""
    pool = await get_conn()
    async with pool.acquire() as conn:
        users = await conn.fetch("SELECT * FROM users")
        kino_codes = await conn.fetch("SELECT * FROM kino_codes")
        channels = await conn.fetch("SELECT * FROM channels")
        admins = await conn.fetch("SELECT * FROM admins")
        banned_users = await conn.fetch("SELECT * FROM banned_users")

        return {
            "users": [dict(r) for r in users],
            "kino_codes": [dict(r) for r in kino_codes],
            "channels": [dict(r) for r in channels],
            "admins": [dict(r) for r in admins],
            "banned_users": [dict(r) for r in banned_users],
        }


async def restore_database_from_dump(data: dict):
    """JSON dump'dan bazani tiklaydi"""
    pool = await get_conn()
    async with pool.acquire() as conn:
        # Faqat users jadvalini tiklash (xavfsiz variant)
        users = data.get("users", [])
        if users:
            for user in users:
                if isinstance(user, int):
                    # Ro'yxat formati: [123456, 789012, ...]
                    user_id = user
                elif isinstance(user, dict):
                    # Dict formati: [{"user_id": 123456, ...}, ...]
                    user_id = user.get("user_id")
                else:
                    continue
                if not user_id:
                    continue
                await conn.execute("""
                    INSERT INTO users (user_id) VALUES ($1)
                    ON CONFLICT (user_id) DO NOTHING
                """, int(user_id))

        # kino_codes tiklash
        for row in data.get("kino_codes", []):
            await conn.execute("""
                INSERT INTO kino_codes (code, title, channel, message_id, post_count, poster_file_id, caption,
                    parts_file_ids, media_type, button_text, button_url, genre, forward_enabled, channel_username, ovoz_berdi)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15)
                ON CONFLICT (code) DO UPDATE SET
                    title = EXCLUDED.title,
                    channel = EXCLUDED.channel,
                    message_id = EXCLUDED.message_id,
                    post_count = EXCLUDED.post_count,
                    poster_file_id = EXCLUDED.poster_file_id,
                    caption = EXCLUDED.caption,
                    parts_file_ids = EXCLUDED.parts_file_ids,
                    media_type = EXCLUDED.media_type,
                    button_text = EXCLUDED.button_text,
                    button_url = EXCLUDED.button_url,
                    genre = EXCLUDED.genre,
                    forward_enabled = EXCLUDED.forward_enabled,
                    channel_username = EXCLUDED.channel_username,
                    ovoz_berdi = EXCLUDED.ovoz_berdi
            """, row.get("code"), row.get("title"), row.get("channel"),
                row.get("message_id"), row.get("post_count"),
                row.get("poster_file_id"), row.get("caption"),
                row.get("parts_file_ids"), row.get("media_type", "photo"),
                row.get("button_text"), row.get("button_url"),
                row.get("genre", "Anime"), row.get("forward_enabled", True),
                row.get("channel_username"), row.get("ovoz_berdi"))

        # banned_users tiklash
        for row in data.get("banned_users", []):
            await conn.execute("""
                INSERT INTO banned_users (user_id) VALUES ($1)
                ON CONFLICT (user_id) DO NOTHING
            """, int(row.get("user_id", 0)))


async def smart_restore_database(users: list, kinos: list, channels: list = None) -> tuple:
    """
    Moslashtirilgan (normalizatsiya qilingan) ma'lumotlarni bazaga xavfsiz va tezkor saqlash.
    Faqat kerakli ustunlarni oladi, ortiqcha narsalarni tashlab yuboradi.
    """
    pool = await get_conn()
    users_saved = 0
    kinos_saved = 0
    channels_saved = 0

    async with pool.acquire() as conn:
        async with conn.transaction():
            # 1. Users batch insert
            if users:
                user_records = [
                    (
                        int(u['user_id']),
                        u.get('full_name'),
                        u.get('username'),
                        int(u.get('balance', 0)) if str(u.get('balance', 0)).isdigit() else 0
                    )
                    for u in users if u.get('user_id') and str(u.get('user_id')).isdigit()
                ]
                if user_records:
                    await conn.executemany("""
                        INSERT INTO users (user_id, full_name, username, balance)
                        VALUES ($1, $2, $3, $4)
                        ON CONFLICT (user_id) DO UPDATE SET
                            full_name = COALESCE(EXCLUDED.full_name, users.full_name),
                            username = COALESCE(EXCLUDED.username, users.username),
                            balance = GREATEST(EXCLUDED.balance, users.balance)
                    """, user_records)
                    users_saved = len(user_records)

            # 2. Kino codes batch insert
            if kinos:
                kino_records = [
                    (
                        str(k['code']).strip(),
                        k.get('title', 'Nomsiz'),
                        str(k.get('channel', '')),
                        int(k.get('message_id', 0)) if str(k.get('message_id', 0)).isdigit() else None,
                        int(k.get('post_count', 0)) if str(k.get('post_count', 0)).isdigit() else 0,
                        k.get('poster_file_id'),
                        k.get('caption', ''),
                        k.get('parts_file_ids', '[]'),
                        k.get('media_type', 'photo'),
                        k.get('button_text'),
                        k.get('button_url'),
                        k.get('genre', 'Anime'),
                        bool(k.get('forward_enabled', True)),
                        k.get('anime_type', 'oddiy')
                    )
                    for k in kinos if k.get('code')
                ]
                if kino_records:
                    await conn.executemany("""
                        INSERT INTO kino_codes (
                            code, title, channel, message_id, post_count, poster_file_id,
                            caption, parts_file_ids, media_type, button_text, button_url,
                            genre, forward_enabled, anime_type
                        )
                        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14)
                        ON CONFLICT (code) DO UPDATE SET
                            title = EXCLUDED.title,
                            poster_file_id = COALESCE(EXCLUDED.poster_file_id, kino_codes.poster_file_id),
                            parts_file_ids = CASE WHEN EXCLUDED.parts_file_ids != '[]' THEN EXCLUDED.parts_file_ids ELSE kino_codes.parts_file_ids END,
                            caption = COALESCE(EXCLUDED.caption, kino_codes.caption),
                            button_text = COALESCE(EXCLUDED.button_text, kino_codes.button_text),
                            button_url = COALESCE(EXCLUDED.button_url, kino_codes.button_url),
                            genre = COALESCE(EXCLUDED.genre, kino_codes.genre),
                            anime_type = COALESCE(EXCLUDED.anime_type, kino_codes.anime_type)
                    """, kino_records)
                    kinos_saved = len(kino_records)

            # 3. Channels batch insert
            if channels:
                channel_records = [
                    (
                        int(c['channel_id']),
                        c.get('channel_type', 'sub') if c.get('channel_type') in ('sub', 'main') else 'sub',
                        c.get('channel_link', '') or c.get('link', ''),
                        c.get('channel_name', '') or c.get('title', ''),
                        c.get('channel_username', '')
                    )
                    for c in channels if c.get('channel_id') and str(c.get('channel_id')).lstrip('-').isdigit()
                ]
                if channel_records:
                    await conn.executemany("""
                        INSERT INTO channels (
                            channel_id, type, channel_type, 
                            link, channel_link, 
                            title, channel_name, 
                            channel_username
                        )
                        VALUES ($1, $2, $2, $3, $3, $4, $4, $5)
                        ON CONFLICT (channel_id, type) DO UPDATE SET
                            channel_type = EXCLUDED.channel_type,
                            link = EXCLUDED.link,
                            channel_link = EXCLUDED.channel_link,
                            channel_name = COALESCE(EXCLUDED.channel_name, channels.channel_name),
                            title = COALESCE(EXCLUDED.title, channels.title),
                            channel_username = COALESCE(EXCLUDED.channel_username, channels.channel_username)
                    """, channel_records)
                    channels_saved = len(channel_records)

    return users_saved, kinos_saved, channels_saved


# save_anime_thumbnail removed


# get_anime_thumbnail removed


# ============================================================
# ANIME MA'LUMOTLAR BAZASI
# ============================================================

async def add_anime_info(name_uz, name_ru="", name_en="", description="", genre="", episodes="", status="davom etmoqda", rating="", year="", added_by=0, end_year="", country="Yaponiya", air_schedule=""):
    pool = await get_conn()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            INSERT INTO anime_info (name_uz, name_ru, name_en, description, genre, episodes, status, rating, year, added_by, approved, end_year, country, air_schedule)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, FALSE, $11, $12, $13)
            RETURNING id
        """, name_uz, name_ru, name_en, description, genre, episodes, status, rating, year, added_by, end_year, country, air_schedule)
        return row['id'] if row else None

async def approve_anime_info(info_id):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("UPDATE anime_info SET approved = TRUE WHERE id = $1", info_id)

async def delete_anime_info(info_id):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("DELETE FROM anime_info WHERE id = $1", info_id)

async def get_anime_info_by_id(info_id):
    pool = await get_conn()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("SELECT * FROM anime_info WHERE id = $1", info_id)
        return dict(row) if row else None

async def search_anime_info(query, limit=10):
    """Anime ma'lumotlarini qidirish — uz, ru, en nomlari bo'yicha. O'xshash nomlar ham topiladi."""
    pool = await get_conn()
    async with pool.acquire() as conn:
        q = f"%{query.lower()}%"
        rows = await conn.fetch("""
            SELECT * FROM anime_info
            WHERE approved = TRUE
            AND (LOWER(name_uz) LIKE $1 OR LOWER(name_ru) LIKE $1 OR LOWER(name_en) LIKE $1
                 OR LOWER(description) LIKE $1)
            ORDER BY created_at DESC
            LIMIT $2
        """, q, limit)
        return [dict(r) for r in rows]

async def get_all_anime_info(limit=50):
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT * FROM anime_info WHERE approved = TRUE ORDER BY created_at DESC LIMIT $1
        """, limit)
        return [dict(r) for r in rows]

async def get_pending_anime_info():
    """Tasdiqlanmagan anime ma'lumotlar."""
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT * FROM anime_info WHERE approved = FALSE ORDER BY created_at DESC
        """)
        return [dict(r) for r in rows]

async def add_anime_info_request(user_id, anime_name):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO anime_info_requests (user_id, anime_name, status)
            VALUES ($1, $2, 'pending')
        """, user_id, anime_name)

async def get_pending_anime_info_requests():
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT * FROM anime_info_requests WHERE status = 'pending' ORDER BY created_at DESC
        """)
        return [dict(r) for r in rows]

async def update_anime_info_request_status(request_id, status):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("UPDATE anime_info_requests SET status = $1 WHERE id = $2", status, request_id)

async def get_anime_info_count():
    pool = await get_conn()
    async with pool.acquire() as conn:
        return await conn.fetchval("SELECT COUNT(*) FROM anime_info WHERE approved = TRUE")


# ==========================================
# 🧠 AI SUHBAT TARIXI (24 soatlik)
# ==========================================

# save_ai_message removed

# get_ai_history removed

# clear_ai_history removed

# cleanup_old_ai_history removed


# ==========================================
# 🧠 AI SHAXSIY XOTIRASI (permanent)
# ==========================================

async def save_ai_memory(key: str, value: str, user_id: int = 0, added_by: int = 0):
    """AI xotirasiga yangi ma'lumot saqlash."""
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute(
            "INSERT INTO ai_memory (user_id, key, value, added_by) VALUES ($1, $2, $3, $4)",
            user_id, key, value, added_by
        )

async def get_ai_memories(user_id: int = 0, limit: int = 50):
    """AI xotirasini olish (global + user)."""
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT id, user_id, key, value, created_at FROM ai_memory
            WHERE user_id = 0 OR user_id = $1
            ORDER BY created_at DESC LIMIT $2
        """, user_id, limit)
        return [dict(r) for r in rows]

async def delete_ai_memory(memory_id: int):
    """AI xotirasidan o'chirish."""
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("DELETE FROM ai_memory WHERE id = $1", memory_id)

async def search_ai_memory(query: str, user_id: int = 0):
    """AI xotirasidan qidirish."""
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT id, user_id, key, value, created_at FROM ai_memory
            WHERE (user_id = 0 OR user_id = $1) AND (key ILIKE $2 OR value ILIKE $2)
            ORDER BY created_at DESC LIMIT 20
        """, user_id, f"%{query}%")
        return [dict(r) for r in rows]


# ===================== DATABASE DUMP (USERS / ANIMES) =====================

async def get_users_database_dump():
    """Faqat foydalanuvchilar bazasini qaytaradi"""
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch('SELECT * FROM users')
        return [dict(r) for r in rows]


async def get_animes_database_dump():
    """Faqat animelar bazasini qaytaradi"""
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch('SELECT * FROM kino_codes')
        return [dict(r) for r in rows]


# ===================== AUTO POST / AUTO SEARCH =====================

async def set_auto_post_mode(enabled: bool):
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO bot_settings (key, value) VALUES ('auto_post', $1)
            ON CONFLICT (key) DO UPDATE SET value = $1
        """, 'true' if enabled else 'false')

async def get_auto_post_mode():
    pool = await get_conn()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT value FROM bot_settings WHERE key = 'auto_post'
        """)
        if row:
            return row['value'] == 'true'
        return True  # default: auto post yoqilgan


async def set_auto_search_mode(panel: str, enabled: bool):
    """panel: 'user' yoki 'admin'"""
    key = f'auto_search_{panel}'
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO bot_settings (key, value) VALUES ($1, $2)
            ON CONFLICT (key) DO UPDATE SET value = $2
        """, key, 'true' if enabled else 'false')

async def get_auto_search_mode(panel: str) -> bool:
    """panel: 'user' yoki 'admin'"""
    key = f'auto_search_{panel}'
    pool = await get_conn()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT value FROM bot_settings WHERE key = $1
        """, key)
        if row:
            return row['value'] == 'true'
        return True  # default: yoqilgan


async def get_bot_setting(key: str, default: str = None) -> str | None:
    """bot_settings jadvalidan istalgan kalit qiymatini olish"""
    pool = await get_conn()
    async with pool.acquire() as conn:
        row = await conn.fetchrow("SELECT value FROM bot_settings WHERE key = $1", key)
        return row['value'] if row else default


async def set_bot_setting(key: str, value: str):
    """bot_settings jadvaliga qiymat yozish yoki yangilash"""
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO bot_settings (key, value) VALUES ($1, $2)
            ON CONFLICT (key) DO UPDATE SET value = $2
        """, key, str(value))


# ===================== CODES WITHOUT INFO =====================

async def get_codes_without_info():
    """kino_codes dagi animelarni anime_info da ma'lumoti yo'qlarini topish."""
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT code, title FROM kino_codes
            WHERE code NOT IN (SELECT DISTINCT name_uz FROM anime_info WHERE name_uz IS NOT NULL)
            ORDER BY code
        """)
        return [dict(r) for r in rows]


# ===================== SCHEDULED POSTS =====================

# add_scheduled_post removed

# get_pending_scheduled_posts removed

# get_all_scheduled_posts removed

# mark_scheduled_post_done removed

# cancel_scheduled_post removed


# ===================== AI API KEYS =====================

async def save_ai_api_key(provider: str, api_key: str, model_id: str = None, display_name: str = None, max_per_min: int = 10, added_by: int = None):
    """Yangi AI API key ni bazaga saqlash. Yangi qator qo'shadi."""
    pool = await get_conn()
    async with pool.acquire() as conn:
        last = await conn.fetchval(
            "SELECT COUNT(*) FROM ai_api_keys WHERE provider = $1", provider
        )
        slot_tag = f"{provider[:6]}{last + 1}"
        row = await conn.fetchrow("""
            INSERT INTO ai_api_keys (slot_tag, provider, api_key, model_id, display_name, max_per_min, added_by, is_active, model_active)
            VALUES ($1, $2, $3, $4, $5, $6, $7, TRUE, TRUE)
            RETURNING id
        """, slot_tag, provider, api_key, model_id, display_name, max_per_min, added_by)
        return row['id'] if row else None


async def get_all_ai_api_keys():
    """Barcha faol AI API key larni qaytaradi."""
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT id, provider, api_key, model_id, display_name, max_per_min, added_by, added_at, model_active FROM ai_api_keys WHERE is_active = TRUE ORDER BY id"
        )
        return [dict(r) for r in rows]


async def delete_ai_api_key(key_id: int):
    """AI API key ni o'chirish (ID bo'yicha)."""
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute(
            "UPDATE ai_api_keys SET is_active = FALSE WHERE id = $1", key_id
        )


async def set_ai_model_active(key_id: int, active: bool):
    """AI model active/inactive holatini bazaga saqlash (ID bo'yicha)."""
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute(
            "UPDATE ai_api_keys SET model_active = $1 WHERE id = $2", active, key_id
        )


async def get_ai_model_active(key_id: int) -> bool:
    """AI model active holatini bazadan olish (ID bo'yicha)."""
    pool = await get_conn()
    async with pool.acquire() as conn:
        try:
            row = await conn.fetchrow(
                "SELECT model_active FROM ai_api_keys WHERE id = $1", key_id
            )
            if row and row['model_active'] is not None:
                return row['model_active']
        except:
            pass
        return True


async def update_ai_model_id(key_id: int, model_id: str):
    """AI model ni o'zgartirish (masalan gemini-2.5-flash -> gemini-2.0-flash)."""
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute(
            "UPDATE ai_api_keys SET model_id = $1 WHERE id = $2", model_id, key_id
        )


# ===================== AI CUSTOM COMMANDS =====================

async def save_custom_command(cmd_name: str, description: str, python_code: str, created_by: int):
    """AI yaratgan yangi buyruqni pending holatda saqlash."""
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            INSERT INTO ai_custom_commands (cmd_name, description, python_code, created_by, status)
            VALUES ($1, $2, $3, $4, 'pending')
            ON CONFLICT (cmd_name) DO UPDATE SET
                description = $2, python_code = $3, created_by = $4, status = 'pending',
                created_at = CURRENT_TIMESTAMP
        """, cmd_name, description, python_code, created_by)


async def approve_custom_command(cmd_name: str, approved_by: int):
    """Secret admin buyruqni tasdiqlash."""
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute("""
            UPDATE ai_custom_commands SET status = 'approved', approved_by = $2
            WHERE cmd_name = $1
        """, cmd_name, approved_by)


async def reject_custom_command(cmd_name: str):
    """Buyruqni rad etish."""
    pool = await get_conn()
    async with pool.acquire() as conn:
        await conn.execute(
            "UPDATE ai_custom_commands SET status = 'rejected' WHERE cmd_name = $1", cmd_name
        )


async def get_custom_command(cmd_name: str):
    """Tasdiqlangan buyruqni olish."""
    pool = await get_conn()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT * FROM ai_custom_commands WHERE cmd_name = $1 AND status = 'approved'", cmd_name
        )
        return dict(row) if row else None


async def get_pending_command(cmd_name: str):
    """Pending buyruqni olish (tasdiqlash uchun)."""
    pool = await get_conn()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT * FROM ai_custom_commands WHERE cmd_name = $1 AND status = 'pending'", cmd_name
        )
        return dict(row) if row else None


async def list_pending_commands():
    """Tasdiqlashni kutayotgan barcha buyruqlar."""
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT * FROM ai_custom_commands WHERE status = 'pending' ORDER BY created_at DESC"
        )
        return [dict(r) for r in rows]


async def list_approved_commands():
    """Barcha tasdiqlangan buyruqlar."""
    pool = await get_conn()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT cmd_name, description FROM ai_custom_commands WHERE status = 'approved' ORDER BY cmd_name"
        )
        return [dict(r) for r in rows]


