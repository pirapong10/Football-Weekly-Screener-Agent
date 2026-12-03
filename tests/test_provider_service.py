from datetime import datetime, timezone

import pytest

from src.data.models import Fixture, MatchRecord, Standing
from src.data.provider import FootballDataProvider, FootballDataService


class StubProvider(FootballDataProvider):
    def __init__(self):
        self.calls = []

    def get_fixtures(self, league_id, season, start, end):
        self.calls.append(("fixtures", league_id, season, start, end))
        return [Fixture("fx1", league_id, season, "2026-12-05T12:00:00Z",
                        "home", "Home", "away", "Away")]

    def get_standings(self, league_id, season):
        self.calls.append(("standings", league_id, season))
        return [Standing(league_id, season, "home", "Home", 1, 10, 25, 20, 8)]

    def get_recent_matches(self, league_id, season, team_id, limit=6):
        self.calls.append(("recent", league_id, season, team_id, limit))
        return [MatchRecord(f"{team_id}-m1", league_id, season, team_id, "opponent",
                            "2026-12-01T12:00:00Z", "home", "W", 2, 0)]


def test_collection_service_collects_all_required_resources():
    provider = StubProvider()
    service = FootballDataService(provider)
    start = datetime(2026, 12, 3, tzinfo=timezone.utc)
    end = datetime(2026, 12, 10, tzinfo=timezone.utc)

    result = service.collect_league("league-1", 2026, start, end, ["home", "away", "home"])

    assert len(result["fixtures"]) == 1
    assert len(result["standings"]) == 1
    assert len(result["recent_matches"]) == 2
    recent_calls = [call for call in provider.calls if call[0] == "recent"]
    assert [call[3] for call in recent_calls] == ["home", "away"]
    assert all(call[4] == 6 for call in recent_calls)


@pytest.mark.parametrize(
    "league_id,season,start,end,team_ids",
    [
        ("", 2026, datetime(2026, 1, 1, tzinfo=timezone.utc),
         datetime(2026, 1, 2, tzinfo=timezone.utc), ["team"]),
        ("league", 0, datetime(2026, 1, 1, tzinfo=timezone.utc),
         datetime(2026, 1, 2, tzinfo=timezone.utc), ["team"]),
        ("league", 2026, datetime(2026, 1, 1),
         datetime(2026, 1, 2, tzinfo=timezone.utc), ["team"]),
        ("league", 2026, datetime(2026, 1, 2, tzinfo=timezone.utc),
         datetime(2026, 1, 1, tzinfo=timezone.utc), ["team"]),
    ],
)
def test_collection_service_rejects_invalid_request(league_id, season, start, end, team_ids):
    service = FootballDataService(StubProvider())
    with pytest.raises(ValueError):
        service.collect_league(league_id, season, start, end, team_ids)
