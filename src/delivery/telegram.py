from __future__ import annotations

import html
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

    def close(self) -> None:
        self._conn.close()


def escape_html(text: str) -> str:
    """Escape HTML special characters for Telegram HTML parse_mode."""
    return html.escape(text, quote=False)


def split_telegram_message(text: str, limit: int = 4096) -> list[str]:
    """Split a long message on line boundaries so HTML tags are not broken."""
    if len(text) <= limit:
        return [text]

    chunks: list[str] = []
    current_lines: list[str] = []
    current_len = 0

    for line in text.splitlines(keepends=True):
        if len(line) > limit:
            if current_lines:
                chunks.append("".join(current_lines))
                current_lines = []
                current_len = 0
            for i in range(0, len(line), limit):
                chunks.append(line[i : i + limit])
            continue

        if current_len + len(line) > limit:
            chunks.append("".join(current_lines))
            current_lines = [line]
            current_len = len(line)
        else:
            current_lines.append(line)
            current_len += len(line)

    if current_lines:
        chunks.append("".join(current_lines))
    return chunks


def send_telegram_html(bot_token: str, chat_id: str, text: str) -> None:
    """Send HTML-formatted message(s) to Telegram without leaking bot_token in errors."""
    import requests

    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    for chunk in split_telegram_message(text, limit=4096):
        try:
            resp = requests.post(
                url,
                json={"chat_id": chat_id, "text": chunk, "parse_mode": "HTML"},
                timeout=15,
            )
            if resp.status_code >= 400:
                raise RuntimeError(
                    f"Telegram API error: status={resp.status_code}"
                )
        except requests.RequestException as exc:
            raise RuntimeError(
                f"Telegram request failed: {type(exc).__name__}"
            ) from None
