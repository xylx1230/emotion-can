import aiosqlite
from .config import DB_PATH

_SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    day TEXT NOT NULL,
    role TEXT NOT NULL,
    type TEXT NOT NULL,
    content TEXT NOT NULL,
    vision_desc TEXT,
    emotion INTEGER,
    is_archived INTEGER DEFAULT 0,
    created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_messages_day ON messages(day);
CREATE INDEX IF NOT EXISTS idx_messages_archived ON messages(is_archived);

CREATE TABLE IF NOT EXISTS night_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    day TEXT NOT NULL,
    content TEXT NOT NULL,
    is_archived INTEGER DEFAULT 0,
    created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS habit_tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    day TEXT NOT NULL,
    tag TEXT NOT NULL,
    confidence REAL NOT NULL,
    created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS habits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL DEFAULT 'default',
    tag TEXT NOT NULL,
    update_time REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_habits_user ON habits(user_id);
"""

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        # 1. 优先尝试为老用户打补丁（前置防御）
        # 如果是新用户，表不存在会抛异常，直接 pass 忽略即可
        try:
            await db.execute("ALTER TABLE messages ADD COLUMN is_archived INTEGER DEFAULT 0")
        except Exception:
            pass

        try:
            await db.execute("ALTER TABLE night_logs ADD COLUMN is_archived INTEGER DEFAULT 0")
        except Exception:
            pass

        # 2. 补丁打完后，再安全地执行完整建表脚本
        await db.executescript(_SCHEMA)

        await db.commit()

async def exec_write(sql: str, params: tuple = ()):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(sql, params)
        await db.commit()
        return cur.lastrowid

async def fetch_all(sql: str, params: tuple = ()):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(sql, params) as cur:
            return [dict(r) for r in await cur.fetchall()]
