from __future__ import annotations

from typing import Any

import requests

from src.data.cache import SQLiteCache
from src.data.http_client import DailyRequestBudget, fetch_with_retry
from src.data.provider import MatchRecord


class ApiFootballClient:
    """Real API-Football v3 client with cache, retry, and daily request budget."""

    BASE_URL = "https://v3.football.api-sports.io"

    def __init__(
        self,
        api_key: str,
        cache: SQLiteCache,
        budget: DailyRequestBudget,
    ) -> None:
        self._api_key = api_key
        self._cache = cache
        self._budget = budget

    def _get(self, endpoint: str, params: dict[str, Any]) -> dict[str, Any]:
        def _do_request() -> dict[str, Any]:
            resp = requests.get(
                f"{self.BASE_URL}/{endpoint}",
                headers={"x-apisports-key": self._api_key},
                params=params,
                timeout=20,
            )
            resp.raise_for_status()
            return resp.json()

        return fetch_with_retry(_do_request, max_retries=3, budget=self._budget)

    def fetch_fixtures(
        self,
        league_id: int,
        season: int,
        ttl_seconds: float = 3600.0,
    ) -> dict[str, Any]:
        cache_key = f"fixtures:{league_id}:{season}"
        return self._cache.get_or_fetch(
            cache_key,
            lambda: self._get("fixtures", {"league": league_id, "season": season}),
            ttl_seconds=ttl_seconds,
        )

    def find_current_season(
        self,
        league_id: int,
        ttl_seconds: float = 86400.0,
    ) -> int:
        cache_key = f"seasons:{league_id}"
        payload = self._cache.get_or_fetch(
            cache_key,
            lambda: self._get("leagues", {"id": league_id, "current": "true"}),
            ttl_seconds=ttl_seconds,
        )
        seasons = payload.get("response", [{}])[0].get("seasons", [])
        if not seasons:
            raise ValueError(f"No current season found for league_id={league_id}")
        return int(seasons[-1]["year"])

    @staticmethod
    def parse_fixture_records(
        payload: dict[str, Any],
        league_code: str,
        season: str,
    ) -> list[MatchRecord]:
        records: list[MatchRecord] = []
        for item in payload.get("response", []):
            fixture = item["fixture"]
            teams = item["teams"]
            goals = item["goals"]
            records.append(
                MatchRecord(
                    match_id=str(fixture["id"]),
                    league_code=league_code,
                    season=season,
                    kickoff_utc=fixture["date"],
                    home_team_id=str(teams["home"]["id"]),
                    away_team_id=str(teams["away"]["id"]),
                    home_goals=goals.get("home"),
                    away_goals=goals.get("away"),
                    status=fixture["status"]["short"],
                )
            )
        return records
