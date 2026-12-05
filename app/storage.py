from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from threading import Lock


class AppStorage:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = Lock()
        self._init_db()

    def _connect(self):
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    def _init_db(self):
        with self.lock, self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE INDEX IF NOT EXISTS idx_messages_conversation
                    ON messages(conversation_id, id);
                CREATE TABLE IF NOT EXISTS feedback (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    request_id TEXT NOT NULL,
                    rating INTEGER NOT NULL CHECK(rating IN (-1, 1)),
                    comment TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
            """)

    def add_message(self, conversation_id: str, role: str, content: str) -> None:
        with self.lock, self._connect() as db:
            db.execute("INSERT INTO messages(conversation_id, role, content) VALUES (?, ?, ?)",
                       (conversation_id, role, content))

    def get_messages(self, conversation_id: str, limit: int = 10) -> list[dict[str, str]]:
        with self._connect() as db:
            rows = db.execute("SELECT role, content FROM messages WHERE conversation_id=? ORDER BY id DESC LIMIT ?",
                              (conversation_id, limit)).fetchall()
        return [dict(row) for row in reversed(rows)]

    def add_feedback(self, request_id: str, rating: int, comment: str | None) -> None:
        with self.lock, self._connect() as db:
            db.execute("INSERT INTO feedback(request_id, rating, comment) VALUES (?, ?, ?)",
                       (request_id, rating, comment))

    def conversation_count(self) -> int:
        with self._connect() as db:
            return int(db.execute("SELECT COUNT(DISTINCT conversation_id) FROM messages").fetchone()[0])
