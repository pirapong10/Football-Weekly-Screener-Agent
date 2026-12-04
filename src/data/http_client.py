from __future__ import annotations

import sqlite3
import time
from datetime import datetime, timezone
from typing import Any, Callable


class DailyRequestBudget:
    """Persistent daily API request budget stored in SQLite."""

    def __init__(self, daily_limit: int = 100, db_path: str = ":memory:") -> None:
        self.daily_limit = daily_limit
        self._conn = sqlite3.connect(db_path)
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS daily_budget (
                day_utc TEXT PRIMARY KEY,
                used_count INTEGER NOT NULL
            )
            """
        )
        self._conn.commit()

    def _today(self) -> str:
        return datetime.now(timezone.utc).strftime("%Y-%m-%d")

    def used_today(self) -> int:
        row = self._conn.execute(
            "SELECT used_count FROM daily_budget WHERE day_utc = ?",
            (self._today(),),
        ).fetchone()
        return int(row[0]) if row else 0

    def consume(self, count: int = 1) -> None:
        used = self.used_today()
        if used + count > self.daily_limit:
            raise RuntimeError(
                f"Daily API budget exceeded: {used + count} > {self.daily_limit}"
            )
        self._conn.execute(
            """
            INSERT INTO daily_budget (day_utc, used_count) VALUES (?, ?)
            ON CONFLICT(day_utc) DO UPDATE SET used_count = used_count + excluded.used_count
            """,
            (self._today(), count),
        )
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()


def fetch_with_retry(
    fetcher: Callable[[], dict[str, Any]],
    max_retries: int = 3,
    backoff_seconds: float = 1.0,
    budget: DailyRequestBudget | None = None,
) -> dict[str, Any]:
    """Retry API calls with exponential backoff, counting every attempt in budget."""
    last_errors: Any = None
    for attempt in range(max_retries):
        if budget is not None:
            budget.consume(1)
        payload = fetcher()
        errors = payload.get("errors")
        if not errors:
            return payload
        last_errors = errors
        if attempt < max_retries - 1 and backoff_seconds > 0:
            time.sleep(backoff_seconds * (2**attempt))

    raise RuntimeError(f"API request failed after {max_retries} attempts: {last_errors}")
