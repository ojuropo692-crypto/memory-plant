"""把 queries.sql 里的每条查询跑一遍并打印结果。
运行：.venv\Scripts\python.exe run_queries.py
"""
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "data" / "plant.db"
SQL_PATH = BASE_DIR / "queries.sql"


def split_statements(sql: str) -> list[str]:
    """按“行尾分号”切语句；语句前的注释行跟着该语句一起保留。"""
    statements: list[str] = []
    buf: list[str] = []
    for line in sql.splitlines():
        buf.append(line)
        if line.rstrip().endswith(";"):
            statements.append("\n".join(buf).strip())
            buf = []
    if "\n".join(buf).strip():
        statements.append("\n".join(buf).strip())
    return [
        s for s in statements
        if any(l.strip() and not l.strip().startswith("--") for l in s.splitlines())
    ]


def title_of(stmt: str) -> str:
    """取语句前最后一行注释当标题。"""
    comments = [
        l.strip()[2:].strip()
        for l in stmt.splitlines()
        if l.strip().startswith("--")
    ]
    return comments[-1] if comments else "(无标题)"


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    statements = split_statements(SQL_PATH.read_text(encoding="utf-8"))
    print(f"共 {len(statements)} 条查询\n")
    for i, stmt in enumerate(statements, 1):
        print("=" * 70)
        print(f"查询 {i}：{title_of(stmt)}")
        print("=" * 70)
        try:
            rows = conn.execute(stmt).fetchall()
        except sqlite3.Error as e:
            print(f"❌ 执行失败：{e}\n")
            continue
        if not rows:
            print("(无结果)\n")
            continue
        print(" | ".join(rows[0].keys()))
        for r in rows:
            print(" | ".join("" if v is None else str(v) for v in tuple(r)))
        print()
    conn.close()


if __name__ == "__main__":
    main()