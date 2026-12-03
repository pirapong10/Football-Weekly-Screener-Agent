"""Persistent UTC-day request budget shared across provider calls and retries."""
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


class RequestBudgetExceeded(RuntimeError):
    pass


class DailyRequestBudget:
    def __init__(self, database_path: str = "data/request_budget.sqlite3", daily_cap: int = 100):
        if daily_cap < 1:
            raise ValueError("daily_cap must be at least 1")
        self.database_path = database_path
        self.daily_cap = daily_cap
        Path(database_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS request_usage (
                    utc_date TEXT PRIMARY KEY,
                    request_count INTEGER NOT NULL CHECK(request_count >= 0)
                )
            """)

    def _connect(self):
        return sqlite3.connect(self.database_path, timeout=10)

    @staticmethod
    def _today() -> str:
        return datetime.now(timezone.utc).date().isoformat()

    def consume(self) -> int:
        """Atomically reserve one outbound HTTP attempt and return remaining budget."""
        today = self._today()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT request_count FROM request_usage WHERE utc_date = ?", (today,)
            ).fetchone()
            used = row[0] if row else 0
            if used >= self.daily_cap:
                raise RequestBudgetExceeded(
                    f"daily request cap reached ({self.daily_cap}); no request was sent"
                )
            used += 1
            db.execute(
                "INSERT INTO request_usage(utc_date, request_count) VALUES(?, ?) "
                "ON CONFLICT(utc_date) DO UPDATE SET request_count=excluded.request_count",
                (today, used),
            )
        return self.daily_cap - used

    def remaining(self) -> int:
        with self._connect() as db:
            row = db.execute(
                "SELECT request_count FROM request_usage WHERE utc_date = ?", (self._today(),)
            ).fetchone()
        return max(0, self.daily_cap - (row[0] if row else 0))
