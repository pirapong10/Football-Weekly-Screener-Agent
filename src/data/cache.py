"""Small SQLite JSON cache; cache misses never masquerade as valid data."""
import json
import sqlite3
import time
from pathlib import Path
from typing import Any


class SQLiteCache:
    def __init__(self, database_path: str = "data/football_cache.sqlite3", ttl_seconds: int = 3600):
        if ttl_seconds < 0:
            raise ValueError("ttl_seconds must be >= 0")
        self.database_path = database_path
        self.ttl_seconds = ttl_seconds
        Path(database_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS cache (
                    cache_key TEXT PRIMARY KEY,
                    payload TEXT NOT NULL,
                    created_at REAL NOT NULL
                )
            """)

    def _connect(self):
        return sqlite3.connect(self.database_path)

    def set(self, key: str, value: Any) -> None:
        if not key:
            raise ValueError("cache key must not be empty")
        payload = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO cache(cache_key, payload, created_at) VALUES(?, ?, ?) "
                "ON CONFLICT(cache_key) DO UPDATE SET payload=excluded.payload, created_at=excluded.created_at",
                (key, payload, time.time()),
            )

    def get(self, key: str) -> Any | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT payload, created_at FROM cache WHERE cache_key = ?", (key,)
            ).fetchone()
        if row is None:
            return None
        payload, created_at = row
        if self.ttl_seconds == 0 or time.time() - created_at > self.ttl_seconds:
            self.delete(key)
            return None
        return json.loads(payload)

    def delete(self, key: str) -> None:
        with self._connect() as connection:
            connection.execute("DELETE FROM cache WHERE cache_key = ?", (key,))
