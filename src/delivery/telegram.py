from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import Callable


class DeliveryDeduplicator:
    """Tracks sent notifications by (run_id, match_id, channel) to prevent duplicates."""

    def __init__(self, db_path: str = ":memory:") -> None:
        self._conn = sqlite3.connect(db_path)
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS delivery_log (
                delivery_id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                match_id TEXT NOT NULL,
                channel TEXT NOT NULL,
                status TEXT NOT NULL,
                sent_at TEXT NOT NULL,
                UNIQUE(run_id, match_id, channel)
            )
            """
        )
        self._conn.commit()

    def already_sent(self, run_id: str, match_id: str, channel: str = "telegram") -> bool:
        row = self._conn.execute(
            "SELECT 1 FROM delivery_log WHERE run_id = ? AND match_id = ? AND channel = ?",
            (run_id, match_id, channel),
        ).fetchone()
        return row is not None

    def send_once(
        self,
        run_id: str,
        match_id: str,
        message: str,
        sender: Callable[[str], None],
        channel: str = "telegram",
    ) -> bool:
        if self.already_sent(run_id, match_id, channel):
            return False

        sender(message)
        self._conn.execute(
            """
            INSERT INTO delivery_log (run_id, match_id, channel, status, sent_at)
            VALUES (?, ?, ?, 'SENT', ?)
            """,
            (run_id, match_id, channel, datetime.now(timezone.utc).isoformat()),
        )
        self._conn.commit()
        return True


def split_telegram_message(text: str, limit: int = 4096) -> list[str]:
    """Split a long message into chunks of at most `limit` characters."""
    if len(text) <= limit:
        return [text]
    chunks: list[str] = []
    while text:
        chunks.append(text[:limit])
        text = text[limit:]
    return chunks


def send_telegram_html(bot_token: str, chat_id: str, text: str) -> None:
    """Send HTML-formatted message(s) to Telegram, splitting if > 4096 chars."""
    import requests

    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    for chunk in split_telegram_message(text, limit=4096):
        resp = requests.post(
            url,
            json={"chat_id": chat_id, "text": chunk, "parse_mode": "HTML"},
            timeout=15,
        )
        resp.raise_for_status()
