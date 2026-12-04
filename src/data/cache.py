from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from typing import Any, Callable


class SQLiteCache:
    """SQLite cache for API responses and permanent finished-match statistics."""

    def __init__(self, db_path: str = ":memory:") -> None:
        self._conn = sqlite3.connect(db_path)
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS api_cache (
                cache_key TEXT PRIMARY KEY,
                payload_json TEXT NOT NULL,
                cached_at TEXT NOT NULL
            )
            """
        )
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS finished_match_stats (
                match_id TEXT PRIMARY KEY,
                league_id INTEGER NOT NULL,
                season INTEGER NOT NULL,
                home_possession REAL,
                away_possession REAL,
                stats_json TEXT NOT NULL,
                saved_at TEXT NOT NULL
            )
            """
        )
        self._conn.commit()

    def get_or_fetch(
        self,
        cache_key: str,
        fetcher: Callable[[], dict[str, Any]],
        ttl_seconds: float | None = None,
    ) -> dict[str, Any]:
        row = self._conn.execute(
            "SELECT payload_json, cached_at FROM api_cache WHERE cache_key = ?",
            (cache_key,),
        ).fetchone()
        if row is not None:
            payload_json, cached_at_str = row
            if ttl_seconds is None:
                return json.loads(payload_json)
            cached_at = datetime.fromisoformat(cached_at_str)
            age = (datetime.now(timezone.utc) - cached_at).total_seconds()
            if age < ttl_seconds:
                return json.loads(payload_json)

        payload = fetcher()
        self._conn.execute(
            """
            INSERT OR REPLACE INTO api_cache (cache_key, payload_json, cached_at)
            VALUES (?, ?, ?)
            """,
            (cache_key, json.dumps(payload), datetime.now(timezone.utc).isoformat()),
        )
        self._conn.commit()
        return payload

    def save_finished_match_stats(
        self,
        match_id: str,
        league_id: int,
        season: int,
        home_possession: float | None,
        away_possession: float | None,
        stats: dict[str, Any],
    ) -> None:
        self._conn.execute(
            """
            INSERT OR REPLACE INTO finished_match_stats (
                match_id, league_id, season, home_possession,
                away_possession, stats_json, saved_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                match_id,
                league_id,
                season,
                home_possession,
                away_possession,
                json.dumps(stats),
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        self._conn.commit()

    def has_finished_match_stats(self, match_id: str) -> bool:
        row = self._conn.execute(
            "SELECT 1 FROM finished_match_stats WHERE match_id = ?",
            (match_id,),
        ).fetchone()
        return row is not None

    def close(self) -> None:
        self._conn.close()
