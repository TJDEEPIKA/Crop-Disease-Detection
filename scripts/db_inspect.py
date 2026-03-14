import sqlite3
from pathlib import Path

db = Path("reports.db")
print("db", db.resolve())
con = sqlite3.connect(str(db))
tables = con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
print("tables", tables)
has_users = any(t[0] == "users" for t in tables)
print("has_users", has_users)
if has_users:
    rows = con.execute(
        "SELECT id, created_at, identifier, display_name, role FROM users ORDER BY id DESC LIMIT 20"
    ).fetchall()
    print("users_last20", rows)
con.close()

