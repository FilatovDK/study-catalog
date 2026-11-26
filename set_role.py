"""Assign a role to an existing, MFA-activated Study Catalog user."""

import argparse
import os
import sqlite3
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Назначить роль пользователю Study Catalog")
    parser.add_argument("username", help="Логин существующего пользователя")
    parser.add_argument("role", choices=("admin", "user"))
    parser.add_argument("--db", default=os.environ.get("STUDY_CATALOG_DB", "instance/users.db"))
    args = parser.parse_args()

    db_path = Path(args.db)
    if not db_path.is_file():
        parser.error(f"База не найдена: {db_path}")
    with sqlite3.connect(db_path) as db:
        columns = {row[1] for row in db.execute("PRAGMA table_info(users)")}
        if "role" not in columns:
            db.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'user'")
        user = db.execute(
            "SELECT id, is_active FROM users WHERE username = ? COLLATE NOCASE", (args.username,)
        ).fetchone()
        if user is None:
            parser.error("Пользователь не найден")
        if not user[1]:
            parser.error("Сначала пользователь должен завершить настройку MFA")
        db.execute("UPDATE users SET role = ? WHERE id = ?", (args.role, user[0]))
    print(f"Роль пользователя {args.username}: {args.role}")


if __name__ == "__main__":
    main()
