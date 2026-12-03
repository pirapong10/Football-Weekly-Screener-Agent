"""API-Football v3 adapter. Credentials are read from environment, never logged."""
import os
from datetime import datetime
from typing import Any

from .http import RetryingHttpClient
from .models import Fixture, MatchRecord, Standing
from .provider import DataCollectionError, FootballDataProvider
from .request_budget import DailyRequestBudget


class ApiFootballProvider(FootballDataProvider):
    BASE_URL = "https://v3.football.api-sports.io"

    def __init__(self, api_key: str | None = None, daily_cap: int | None = None,
                 base_url: str | None = None, http_client: RetryingHttpClient | None = None,
                 budget: DailyRequestBudget | None = None):
        self.api_key = (api_key or os.getenv("API_FOOTBALL_KEY", "")).strip()
        if not self.api_key:
            raise ValueError("API_FOOTBALL_KEY is required")
        cap = daily_cap if daily_cap is not None else int(os.getenv("API_FOOTBALL_DAILY_CAP", "100"))
        self.budget = budget or DailyRequestBudget(daily_cap=cap)
        self.http = http_client or RetryingHttpClient(
            max_retries=2, backoff_seconds=0.5, min_interval_seconds=0.25,
            before_request=self.budget.consume,
        )
        self.base_url = (base_url or os.getenv("API_FOOTBALL_BASE_URL", self.BASE_URL)).rstrip("/")

    def _get(self, endpoint: str, params: dict[str, Any]) -> list[dict[str, Any]]:
        payload = self.http.get_json(
            f"{self.base_url}/{endpoint.lstrip('/')}", params=params,
            headers={"x-apisports-key": self.api_key},
        )
        if not isinstance(payload, dict):
            raise DataCollectionError(f"API-Football returned invalid payload for {endpoint}")
        errors = payload.get("errors")
        if errors:
            # Never include request headers or credentials in raised errors.
            raise DataCollectionError(f"API-Football rejected {endpoint}: {errors}")
        results = payload.get("response")
        if not isinstance(results, list):
            raise DataCollectionError(f"API-Football response list missing for {endpoint}")
        return results

    @staticmethod
    def _fixture(item: dict[str, Any], league_id: str, season: int) -> Fixture:
        fixture = item["fixture"]
        teams = item["teams"]
        return Fixture(
            fixture_id=str(fixture["id"]), league_id=league_id, season=season,
            kickoff_utc=str(fixture["date"]),
            home_team_id=str(teams["home"]["id"]), home_team_name=teams["home"]["name"],
            away_team_id=str(teams["away"]["id"]), away_team_name=teams["away"]["name"],
            status=str(fixture.get("status", {}).get("short", "unknown")),
        )

    def get_fixtures(self, league_id: str, season: int,
                     start: datetime, end: datetime) -> list[Fixture]:
        rows = self._get("fixtures", {
            "league": league_id, "season": season,
            "from": start.date().isoformat(), "to": end.date().isoformat(),
        })
        return [self._fixture(row, league_id, season) for row in rows]

    def get_standings(self, league_id: str, season: int) -> list[Standing]:
        rows = self._get("standings", {"league": league_id, "season": season})
        output: list[Standing] = []
        for entry in rows:
            for group in entry.get("league", {}).get("standings", []):
                for row in group:
                    all_stats = row.get("all") or {}
                    goals = all_stats.get("goals") or {}
                    team = row.get("team") or {}
                    output.append(Standing(
                        league_id=league_id, season=season, team_id=str(team["id"]),
                        team_name=team["name"], rank=int(row["rank"]),
                        played=int(all_stats.get("played") or 0),
                        points=int(row.get("points") or 0),
                        goals_for=int(goals.get("for") or 0),
                        goals_against=int(goals.get("against") or 0),
                    ))
        return output

    def get_recent_matches(self, league_id: str, season: int,
                           team_id: str, limit: int = 6) -> list[MatchRecord]:
        if not 1 <= limit <= 20:
            raise ValueError("limit must be between 1 and 20")
        rows = self._get("fixtures", {
            "team": team_id, "league": league_id, "season": season, "last": limit,
        })
        output: list[MatchRecord] = []
        for row in rows:
            fixture = row.get("fixture") or {}
            teams = row.get("teams") or {}
            goals = row.get("goals") or {}
            home, away = teams.get("home") or {}, teams.get("away") or {}
            home_goals, away_goals = goals.get("home"), goals.get("away")
            if home_goals is None or away_goals is None:
                continue
            is_home = str(home.get("id")) == str(team_id)
            team, opponent = (home, away) if is_home else (away, home)
            gf, ga = (int(home_goals), int(away_goals)) if is_home else (int(away_goals), int(home_goals))
            result = "W" if gf > ga else "L" if gf < ga else "D"
            output.append(MatchRecord(
                match_id=str(fixture["id"]), league_id=league_id, season=season,
                team_id=str(team_id), opponent_id=str(opponent.get("id")),
                played_at_utc=str(fixture["date"]), venue="home" if is_home else "away",
                result=result, goals_for=gf, goals_against=ga, possession_pct=None,
            ))
        return output
