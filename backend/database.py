"""SQLite persistence for the single-user calendar."""

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


SCHEMA = """
CREATE TABLE IF NOT EXISTS profile (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    name TEXT NOT NULL DEFAULT '',
    birth_date TEXT,
    interests TEXT NOT NULL DEFAULT '[]'
);
CREATE TABLE IF NOT EXISTS habits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS completions (
    habit_id INTEGER NOT NULL REFERENCES habits(id) ON DELETE CASCADE,
    day TEXT NOT NULL,
    PRIMARY KEY (habit_id, day)
);
CREATE TABLE IF NOT EXISTS news_feedback (
    article_url TEXT PRIMARY KEY,
    topic TEXT NOT NULL,
    rating INTEGER NOT NULL CHECK (rating IN (-1, 1))
);
CREATE TABLE IF NOT EXISTS daily_entertainment (
    day TEXT NOT NULL,
    kind TEXT NOT NULL,
    result TEXT NOT NULL,
    PRIMARY KEY (day, kind)
);
"""


class CalendarDatabase:
    """Owns database connections and schema initialization."""

    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        self.initialize()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.executescript(SCHEMA)
            connection.execute("INSERT OR IGNORE INTO profile (id) VALUES (1)")

    def read_profile(self) -> dict:
        with self.connect() as connection:
            row = connection.execute(
                "SELECT name, birth_date, interests FROM profile WHERE id = 1"
            ).fetchone()
        return {
            "name": row["name"],
            "birth_date": row["birth_date"],
            "interests": json.loads(row["interests"]),
        }

    def save_profile(self, name: str, birth_date: str | None,
                     interests: list[str]) -> None:
        with self.connect() as connection:
            connection.execute(
                "UPDATE profile SET name = ?, birth_date = ?, interests = ? "
                "WHERE id = 1",
                (name, birth_date, json.dumps(interests, ensure_ascii=False)),
            )

    def list_habits(self) -> list[dict]:
        with self.connect() as connection:
            habits = connection.execute(
                "SELECT id, name FROM habits ORDER BY id"
            ).fetchall()
            completions = connection.execute(
                "SELECT habit_id, day FROM completions ORDER BY day"
            ).fetchall()
        days_by_habit: dict[int, list[str]] = {}
        for row in completions:
            days_by_habit.setdefault(row["habit_id"], []).append(row["day"])
        return [
            {"id": row["id"], "name": row["name"],
             "completed_days": days_by_habit.get(row["id"], [])}
            for row in habits
        ]

    def add_habit(self, name: str) -> int:
        with self.connect() as connection:
            cursor = connection.execute(
                "INSERT INTO habits (name) VALUES (?)", (name,)
            )
            return cursor.lastrowid

    def delete_habit(self, habit_id: int) -> bool:
        with self.connect() as connection:
            cursor = connection.execute(
                "DELETE FROM habits WHERE id = ?", (habit_id,)
            )
            return cursor.rowcount > 0

    def set_completion(self, habit_id: int, day: str,
                       completed: bool) -> bool:
        with self.connect() as connection:
            exists = connection.execute(
                "SELECT 1 FROM habits WHERE id = ?", (habit_id,)
            ).fetchone()
            if not exists:
                return False
            if completed:
                connection.execute(
                    "INSERT OR IGNORE INTO completions (habit_id, day) "
                    "VALUES (?, ?)", (habit_id, day)
                )
            else:
                connection.execute(
                    "DELETE FROM completions WHERE habit_id = ? AND day = ?",
                    (habit_id, day),
                )
        return True

    def feedback_by_url(self) -> dict[str, dict]:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT article_url, topic, rating FROM news_feedback"
            ).fetchall()
        return {
            row["article_url"]: {"topic": row["topic"],
                                 "rating": row["rating"]}
            for row in rows
        }

    def save_feedback(self, article_url: str, topic: str,
                      rating: int) -> None:
        with self.connect() as connection:
            connection.execute(
                "INSERT INTO news_feedback (article_url, topic, rating) "
                "VALUES (?, ?, ?) ON CONFLICT(article_url) DO UPDATE SET "
                "topic = excluded.topic, rating = excluded.rating",
                (article_url, topic, rating),
            )

    def reset_feedback(self) -> None:
        with self.connect() as connection:
            connection.execute("DELETE FROM news_feedback")

    def get_entertainment(self, day: str, kind: str) -> str | None:
        with self.connect() as connection:
            row = connection.execute(
                "SELECT result FROM daily_entertainment "
                "WHERE day = ? AND kind = ?", (day, kind)
            ).fetchone()
        return row["result"] if row else None

    def save_entertainment(self, day: str, kind: str,
                           result: str) -> None:
        with self.connect() as connection:
            connection.execute(
                "INSERT OR IGNORE INTO daily_entertainment "
                "(day, kind, result) VALUES (?, ?, ?)",
                (day, kind, result),
            )
