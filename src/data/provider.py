from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class MatchRecord:
    match_id: str
    league_code: str
    season: str
    kickoff_utc: str
    home_team_id: str
    away_team_id: str
    home_goals: int | None
    away_goals: int | None
    status: str


class DataProvider(ABC):
    """Abstract interface for football match data providers."""

    @abstractmethod
    def fetch_matches(self, league_code: str, season: str) -> list[MatchRecord]:
        """Fetch matches for a given league and season."""

    @abstractmethod
    def check_coverage(self, league_code: str, season: str) -> dict[str, Any]:
        """Verify data coverage for a league and season."""


class FootballDataProvider(DataProvider):
    """First concrete provider supporting offline fixture payloads or API responses."""

    SUPPORTED_LEAGUES = {"EPL", "LALIGA", "BUNDESLIGA", "SERIEA", "LIGUE1"}

    def __init__(self, raw_payload: dict[str, Any] | None = None) -> None:
        self._raw_payload = raw_payload or {"matches": []}

    def check_coverage(self, league_code: str, season: str) -> dict[str, Any]:
        supported = league_code in self.SUPPORTED_LEAGUES
        matches = self._raw_payload.get("matches", [])
        return {
            "league_code": league_code,
            "season": season,
            "supported": supported,
            "match_count": len(matches),
            "has_xg": any("xg" in m for m in matches),
        }

    def fetch_matches(self, league_code: str, season: str) -> list[MatchRecord]:
        if league_code not in self.SUPPORTED_LEAGUES:
            raise ValueError(f"Unsupported league_code: {league_code}")

        records: list[MatchRecord] = []
        for item in self._raw_payload.get("matches", []):
            score = item.get("score", {}).get("fullTime", {})
            records.append(
                MatchRecord(
                    match_id=str(item["id"]),
                    league_code=league_code,
                    season=season,
                    kickoff_utc=item["utcDate"],
                    home_team_id=str(item["homeTeam"]["id"]),
                    away_team_id=str(item["awayTeam"]["id"]),
                    home_goals=score.get("home"),
                    away_goals=score.get("away"),
                    status=item["status"],
                )
            )
        return records
