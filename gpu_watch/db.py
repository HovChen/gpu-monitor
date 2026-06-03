from __future__ import annotations

import sqlite3
import threading
import time
from pathlib import Path
from typing import Any


SCHEMA = """
CREATE TABLE IF NOT EXISTS subscriptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    gpu_index TEXT NOT NULL,
    channel TEXT NOT NULL,
    target TEXT NOT NULL DEFAULT '',
    label TEXT NOT NULL DEFAULT '',
    cooldown_seconds INTEGER NOT NULL,
    active INTEGER NOT NULL DEFAULT 1,
    created_at INTEGER NOT NULL,
    last_notified_at INTEGER,
    last_error TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS notification_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subscription_id INTEGER,
    gpu_index TEXT NOT NULL,
    channel TEXT NOT NULL,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    ok INTEGER NOT NULL,
    error TEXT NOT NULL DEFAULT '',
    created_at INTEGER NOT NULL
);
"""


class Database:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._initialize()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    def _initialize(self) -> None:
        with self._lock, self.connect() as conn:
            conn.executescript(SCHEMA)
            conn.commit()

    def list_subscriptions(self) -> list[dict[str, Any]]:
        with self._lock, self.connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM subscriptions
                ORDER BY active DESC, created_at DESC, id DESC
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def create_subscription(
        self,
        gpu_index: str,
        channel: str,
        target: str,
        label: str,
        cooldown_seconds: int,
    ) -> dict[str, Any]:
        now = int(time.time())
        with self._lock, self.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO subscriptions
                    (gpu_index, channel, target, label, cooldown_seconds, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (gpu_index, channel, target, label, cooldown_seconds, now),
            )
            conn.commit()
            subscription_id = cursor.lastrowid
        return self.get_subscription(int(subscription_id))

    def get_subscription(self, subscription_id: int) -> dict[str, Any]:
        with self._lock, self.connect() as conn:
            row = conn.execute("SELECT * FROM subscriptions WHERE id = ?", (subscription_id,)).fetchone()
        if row is None:
            raise KeyError(f"Subscription {subscription_id} not found")
        return dict(row)

    def delete_subscription(self, subscription_id: int) -> bool:
        with self._lock, self.connect() as conn:
            cursor = conn.execute("DELETE FROM subscriptions WHERE id = ?", (subscription_id,))
            conn.commit()
        return cursor.rowcount > 0

    def mark_notification(self, subscription_id: int, timestamp: int) -> None:
        with self._lock, self.connect() as conn:
            conn.execute(
                """
                UPDATE subscriptions
                SET last_notified_at = ?, last_error = ''
                WHERE id = ?
                """,
                (timestamp, subscription_id),
            )
            conn.commit()

    def mark_error(self, subscription_id: int, error: str) -> None:
        with self._lock, self.connect() as conn:
            conn.execute(
                """
                UPDATE subscriptions
                SET last_error = ?
                WHERE id = ?
                """,
                (error[:500], subscription_id),
            )
            conn.commit()

    def add_event(
        self,
        subscription_id: int | None,
        gpu_index: str,
        channel: str,
        title: str,
        body: str,
        ok: bool,
        error: str = "",
    ) -> None:
        with self._lock, self.connect() as conn:
            conn.execute(
                """
                INSERT INTO notification_events
                    (subscription_id, gpu_index, channel, title, body, ok, error, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    subscription_id,
                    gpu_index,
                    channel,
                    title,
                    body,
                    1 if ok else 0,
                    error[:500],
                    int(time.time()),
                ),
            )
            conn.commit()

    def recent_events(self, limit: int = 30) -> list[dict[str, Any]]:
        limit = max(1, min(limit, 100))
        with self._lock, self.connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM notification_events
                ORDER BY created_at DESC, id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]
