"""Provider contract. Concrete API integrations must implement this interface."""
from abc import ABC, abstractmethod
from datetime import datetime
from .models import Fixture, MatchRecord, Standing


class FootballDataProvider(ABC):
    @abstractmethod
    def get_fixtures(self, league_id: str, season: int, start: datetime, end: datetime) -> list[Fixture]:
        """Return fixtures in the requested UTC interval."""

    @abstractmethod
    def get_standings(self, league_id: str, season: int) -> list[Standing]:
        """Return the latest available league table."""

    @abstractmethod
    def get_recent_matches(self, league_id: str, season: int, team_id: str, limit: int = 6) -> list[MatchRecord]:
        """Return most recent league matches, newest first."""


class DataCollectionError(RuntimeError):
    """Raised when a provider cannot return a trustworthy response."""


class FootballDataService:
    """Provider-facing service that enforces request parameters and basic invariants."""

    def __init__(self, provider: FootballDataProvider):
        self.provider = provider

    def collect_league(self, league_id: str, season: int, start: datetime, end: datetime,
                       team_ids: list[str]) -> dict:
        if not league_id.strip():
            raise ValueError("league_id must not be empty")
        if season < 1:
            raise ValueError("season must be a positive year")
        if start.tzinfo is None or end.tzinfo is None:
            raise ValueError("start and end must be timezone-aware")
        if start >= end:
            raise ValueError("start must be earlier than end")

        fixtures = self.provider.get_fixtures(league_id, season, start, end)
        standings = self.provider.get_standings(league_id, season)
        recent = []
        for team_id in dict.fromkeys(team_ids):
            if team_id.strip():
                recent.extend(self.provider.get_recent_matches(league_id, season, team_id, limit=6))
        return {"league_id": league_id, "season": season, "fixtures": fixtures,
                "standings": standings, "recent_matches": recent}
