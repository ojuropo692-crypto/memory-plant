"""Day 1：建三张表 + 塞一只初始小猫和旧盆栽的两条记忆。
运行：.venv\\Scripts\\python.exe init_db.py
"""
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

# 数据库文件永远放在本脚本旁边的 data 文件夹里（与你在哪个目录敲命令无关）
DB_PATH = Path(__file__).parent / "data" / "plant.db"

# 建表说明书：三张表
SCHEMA = """
CREATE TABLE IF NOT EXISTS pets (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  species TEXT NOT NULL DEFAULT 'cat',    -- cat / dog
  stage TEXT NOT NULL DEFAULT 'young',    -- young / grown / elder / tree
  age_years INTEGER NOT NULL DEFAULT 0,   -- 游戏世界年龄：每次互动 +1 年
  mood INTEGER NOT NULL DEFAULT 60,       -- 0-100
  energy INTEGER NOT NULL DEFAULT 60,     -- 0-100
  growth_exp INTEGER NOT NULL DEFAULT 0,
  last_interaction_at TEXT,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS interactions (
  id INTEGER PRIMARY KEY,
  pet_id INTEGER NOT NULL,
  user_msg TEXT,
  ai_reply TEXT,
  mood_delta INTEGER,
  exp_delta INTEGER,
  event_tag TEXT,                         -- care / play / comfort / recall / neglect / finale
  is_fallback INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS memories (
  id INTEGER PRIMARY KEY,
  pet_id INTEGER NOT NULL,
  summary TEXT,
  importance INTEGER,
  last_recalled_at TEXT,                  -- 最近一次被想起/被讲出的时间
  created_at TEXT NOT NULL
);
"""


def now() -> str:
    """统一用 UTC 时间 + ISO 格式字符串，后面按天统计好比较。"""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def init_db() -> None:
    """按 SCHEMA 建库建表；data 文件夹不存在会自动创建。"""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.executescript(SCHEMA)
    print(f"✅ 数据库就绪：{DB_PATH}")


def seed_demo() -> None:
    """塞初始数据；已有记录就跳过（幂等）。"""
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        count = conn.execute("SELECT COUNT(*) AS n FROM pets").fetchone()["n"]
        if count > 0:
            print("↩️ 已有记录，跳过 seed")
            return

        ts = now()
        conn.execute(
            "INSERT INTO pets (name, species, stage, age_years, mood, energy, growth_exp, last_interaction_at, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ("团子", "cat", "young", 0, 60, 60, 0, ts, ts),
        )
        pet_id = conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]

        # 开局的一条演示互动：它在盆栽边转
        conn.execute(
            "INSERT INTO interactions (pet_id, user_msg, ai_reply, mood_delta, exp_delta, event_tag, is_fallback, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (pet_id, "（演示）蹲下来摸了摸它的头",
             "（假回复）它绕着你转了一圈，又跑去旧盆栽边嗅了嗅。",
             5, 3, "comfort", 0, ts),
        )

        # 旧盆栽本来就带着的两条记忆碎片
        conn.executemany(
            "INSERT INTO memories (pet_id, summary, importance, created_at) VALUES (?, ?, ?, ?)",
            [
                (pet_id, "（旧盆栽）有人曾在这里等过一整个冬天。", 3, ts),
                (pet_id, "（旧盆栽）有个孩子把秘密说给叶子听。", 2, ts),
            ],
        )
        print(f"✅ 已写入初始数据，pet_id={pet_id}")


def show_all() -> None:
    """把三张表的现有内容打印出来，肉眼确认。"""
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        for table in ("pets", "interactions", "memories"):
            rows = conn.execute(f"SELECT * FROM {table}").fetchall()
            print(f"\n--- {table}（{len(rows)} 行）---")
            for r in rows:
                print(dict(r))


if __name__ == "__main__":
    init_db()
    seed_demo()
    show_all()