"""Normalized domain models shared by football data providers."""
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class Fixture:
    fixture_id: str
    league_id: str
    season: int
    kickoff_utc: str
    home_team_id: str
    home_team_name: str
    away_team_id: str
    away_team_name: str
    status: str = "scheduled"


@dataclass(frozen=True)
class Standing:
    league_id: str
    season: int
    team_id: str
    team_name: str
    rank: int
    played: int
    points: int
    goals_for: int
    goals_against: int


@dataclass(frozen=True)
class MatchRecord:
    match_id: str
    league_id: str
    season: int
    team_id: str
    opponent_id: str
    played_at_utc: str
    venue: str
    result: str
    goals_for: int
    goals_against: int
    possession_pct: float | None = None


@dataclass
class LeagueDataBundle:
    league_id: str
    season: int
    fixtures: list[Fixture] = field(default_factory=list)
    standings: list[Standing] = field(default_factory=list)
    recent_matches: list[MatchRecord] = field(default_factory=list)
    fetched_at_utc: str = field(default_factory=lambda: datetime.utcnow().isoformat(timespec="seconds") + "Z")
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
