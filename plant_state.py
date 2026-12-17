"""状态规则 + 写库（本项目的"账房先生"）。

职责：把 chat_with_plant 返回的结果真正落到三张表。
不联网、不依赖 Streamlit —— 可以像 validator 一样单独喂假数据测。

规则：
- 每次互动都往 interactions 记一行（兜底率统计靠它）——流水账永远记。
- 兜底（is_fallback=1）：只记流水账，宠物状态一动不动（暂停）。
- 成功：mood = clamp(mood + mood_delta, 0, 100)
        growth_exp += exp_delta
        age_years += 1（到 20 封顶）
        stage = stage_for_age(age_years)   ← 阶段阈值只写在这一处
- memory_summary 非空才写 memories。
"""
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "plant.db"
MAX_AGE = 20


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def clamp(value: int, low: int, high: int) -> int:
    """把 value 夹在 [low, high] 里。"""
    return max(low, min(high, value))


def stage_for_age(age: int) -> str:
    """年龄 → 阶段（唯一权威）。0-5 young / 6-13 grown / 14-19 elder / 20 tree"""
    if age >= MAX_AGE:
        return "tree"
    if age >= 14:
        return "elder"
    if age >= 6:
        return "grown"
    return "young"


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)  # 云端首次启动时 data/ 目录还不存在
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def load_pet() -> dict | None:
    """读唯一那只宠物；没有表或没有记录都返回 None（提示语/自举由页面决定）。"""
    with _connect() as conn:
        has_table = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='pets'"
        ).fetchone()
        if not has_table:
            return None
        row = conn.execute("SELECT * FROM pets ORDER BY id LIMIT 1").fetchone()
    return dict(row) if row else None


def apply_result(user_msg: str, result: dict) -> dict:
    """把一次互动写进数据库，返回"变化摘要"（给页面显示用）。"""
    with _connect() as conn:
        pet = conn.execute("SELECT * FROM pets ORDER BY id LIMIT 1").fetchone()
        if pet is None:
            raise RuntimeError("pets 表里没有宠物，先运行 init_db.py")

        ts = now()

        # ① 流水账：无论成功还是兜底，都如实记一笔
        conn.execute(
            "INSERT INTO interactions "
            "(pet_id, user_msg, ai_reply, mood_delta, exp_delta, event_tag, is_fallback, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (pet["id"], user_msg, result["reply"], result["mood_delta"], result["exp_delta"],
             result["event_tag"], result["is_fallback"], ts),
        )

        # ② 兜底 = 暂停：只记账，不动状态
        if result["is_fallback"]:
            return {
                "advanced": False,
                "old_mood": pet["mood"], "new_mood": pet["mood"],
                "old_exp": pet["growth_exp"], "new_exp": pet["growth_exp"],
                "old_age": pet["age_years"], "new_age": pet["age_years"],
                "old_stage": pet["stage"], "new_stage": pet["stage"],
                "memory_added": False,
                "became_tree": False,
            }

        # ③ 成功：真正改状态
        new_mood = clamp(pet["mood"] + result["mood_delta"], 0, 100)
        new_exp = pet["growth_exp"] + result["exp_delta"]
        new_age = min(pet["age_years"] + 1, MAX_AGE)
        new_stage = stage_for_age(new_age)

        conn.execute(
            "UPDATE pets SET mood = ?, growth_exp = ?, age_years = ?, stage = ?, "
            "last_interaction_at = ? WHERE id = ?",
            (new_mood, new_exp, new_age, new_stage, ts, pet["id"]),
        )

        # ④ 记忆便签：有内容才记（importance 先统一给 3，Day 5 再按事件调）
        summary = (result.get("memory_summary") or "").strip()
        memory_added = False
        if summary and result["event_tag"] != "recall":
            conn.execute(
                "INSERT INTO memories (pet_id, summary, importance, created_at) VALUES (?, ?, ?, ?)",
                (pet["id"], summary, 3, ts),
            )
            memory_added = True

        return {
            "advanced": True,
            "old_mood": pet["mood"], "new_mood": new_mood,
            "old_exp": pet["growth_exp"], "new_exp": new_exp,
            "old_age": pet["age_years"], "new_age": new_age,
            "old_stage": pet["stage"], "new_stage": new_stage,
            "memory_added": memory_added,
            "became_tree": new_stage == "tree" and pet["stage"] != "tree",
        }

        # ------------------------- 第 5 步新增 -------------------------


def recent_interactions(limit: int = 5) -> list[dict]:
    """最近 N 条互动（新的在前）。"""
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM interactions ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in rows]


def list_memories() -> list[dict]:
    """全部记忆便签：重要程度高的在前，同分新的在前。"""
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM memories ORDER BY importance DESC, id DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def update_memory(memory_id: int, summary: str, importance: int) -> None:
    """人工纠偏：改一条记忆的摘要和重要程度。"""
    with _connect() as conn:
        conn.execute(
            "UPDATE memories SET summary = ?, importance = ? WHERE id = ?",
            (summary.strip(), clamp(importance, 1, 5), memory_id),
        )


def set_mood(value: int) -> None:
    """人工纠偏：手动设定心情（夹在 0-100）。"""
    with _connect() as conn:
        conn.execute(
            "UPDATE pets SET mood = ? WHERE id = (SELECT id FROM pets ORDER BY id LIMIT 1)",
            (clamp(value, 0, 100),),
        )


def get_stats() -> dict:
    """页面统计：总互动 / 成功率 / 兜底次数 / 今日互动。"""
    today = datetime.now(timezone.utc).date().isoformat()
    with _connect() as conn:
        total = conn.execute("SELECT COUNT(*) AS n FROM interactions").fetchone()["n"]
        fallback = conn.execute(
            "SELECT COUNT(*) AS n FROM interactions WHERE is_fallback = 1"
        ).fetchone()["n"]
        today_n = conn.execute(
            "SELECT COUNT(*) AS n FROM interactions WHERE substr(created_at, 1, 10) = ?",
            (today,),
        ).fetchone()["n"]
    success_rate = ((total - fallback) / total * 100) if total else 0.0
    return {
        "total": total,
        "fallback": fallback,
        "success_rate": success_rate,
        "today": today_n,
    }


def reset_demo() -> None:
    """清空三张表并重新塞入初始演示数据（开一局新游戏）。"""
    with _connect() as conn:
        conn.execute("DELETE FROM interactions")
        conn.execute("DELETE FROM memories")
        conn.execute("DELETE FROM pets")
    from init_db import init_db, seed_demo
    init_db()
    seed_demo()

# ------------------------- Day 5 新增 -------------------------


def draw_fragment() -> dict | None:
    """随机抽一条记忆便签当“飘出的碎片”；没有任何记忆时返回 None。"""
    import random

    with _connect() as conn:
        rows = conn.execute("SELECT * FROM memories").fetchall()
    if not rows:
        return None
    return dict(random.choice(rows))

# ------------------------- Day 5 第 2 步：代言 -------------------------


def pick_memory_for_recall() -> dict | None:
    """挑一条“最久没被想起”的记忆：从没被想起过的优先，其次是最久以前被想起的。"""
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM memories "
            "ORDER BY last_recalled_at IS NOT NULL, "
            "COALESCE(last_recalled_at, created_at) ASC, id ASC "
            "LIMIT 1"
        ).fetchone()
    return dict(row) if row else None


def mark_recalled(memory_id: int) -> None:
    """给一条记忆盖上“被想起”的时间戳。"""
    with _connect() as conn:
        conn.execute(
            "UPDATE memories SET last_recalled_at = ? WHERE id = ?",
            (now(), memory_id),
        )    
        


# ------------------------- Day 5 第 3 步：终局 -------------------------


def record_finale(text: str, is_fallback: int = 0) -> None:
    """把终局那句话记进流水账（event_tag=finale）和记忆便签（重要度 5）。"""
    with _connect() as conn:
        pet = conn.execute("SELECT * FROM pets ORDER BY id LIMIT 1").fetchone()
        if pet is None:
            raise RuntimeError("pets 表里没有宠物")
        ts = now()
        conn.execute(
            "INSERT INTO interactions "
            "(pet_id, user_msg, ai_reply, mood_delta, exp_delta, event_tag, is_fallback, created_at) "
            "VALUES (?, ?, ?, 0, 0, 'finale', ?, ?)",
            (pet["id"], "（终于听懂了）", text, is_fallback, ts),
        )
        conn.execute(
            "INSERT INTO memories (pet_id, summary, importance, created_at) VALUES (?, ?, 5, ?)",
            (pet["id"], text, ts),
        )
        conn.execute(
            "UPDATE pets SET last_interaction_at = ? WHERE id = ?", (ts, pet["id"])
        )        