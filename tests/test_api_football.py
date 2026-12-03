from datetime import datetime, timezone

import pytest

from src.data.api_football import ApiFootballProvider
from src.data.request_budget import DailyRequestBudget


class FakeHttp:
    def __init__(self, payloads):
        self.payloads = list(payloads)
        self.calls = []

    def get_json(self, url, params=None, headers=None):
        self.calls.append((url, params, headers))
        return self.payloads.pop(0)


def provider(tmp_path, payloads):
    fake = FakeHttp(payloads)
    budget = DailyRequestBudget(str(tmp_path / "budget.sqlite3"), daily_cap=10)
    return ApiFootballProvider(api_key="test-secret", http_client=fake, budget=budget), fake


def test_fixtures_are_normalized(tmp_path):
    payload = {"response": [{
        "fixture": {"id": 10, "date": "2026-12-04T15:00:00+00:00", "status": {"short": "NS"}},
        "teams": {"home": {"id": 1, "name": "Home"}, "away": {"id": 2, "name": "Away"}},
    }], "errors": []}
    api, fake = provider(tmp_path, [payload])
    rows = api.get_fixtures("39", 2026, datetime(2026, 12, 4, tzinfo=timezone.utc),
                            datetime(2026, 12, 5, tzinfo=timezone.utc))
    assert rows[0].fixture_id == "10"
    assert rows[0].home_team_name == "Home"
    assert fake.calls[0][2] == {"x-apisports-key": "test-secret"}


def test_standings_flatten_group_tables(tmp_path):
    payload = {"response": [{"league": {"standings": [[{
        "rank": 1, "points": 9, "team": {"id": 1, "name": "Team"},
        "all": {"played": 3, "goals": {"for": 7, "against": 2}},
    }]]}}], "errors": []}
    api, _ = provider(tmp_path, [payload])
    rows = api.get_standings("39", 2026)
    assert rows[0].team_id == "1"
    assert rows[0].goals_for == 7


def test_recent_matches_calculates_team_perspective(tmp_path):
    payload = {"response": [{
        "fixture": {"id": 10, "date": "2026-11-28T15:00:00+00:00"},
        "teams": {"home": {"id": 1, "name": "A"}, "away": {"id": 2, "name": "B"}},
        "goals": {"home": 1, "away": 2},
    }], "errors": []}
    api, _ = provider(tmp_path, [payload])
    rows = api.get_recent_matches("39", 2026, "2")
    assert rows[0].venue == "away"
    assert (rows[0].goals_for, rows[0].goals_against, rows[0].result) == (2, 1, "W")
    assert rows[0].possession_pct is None


def test_provider_rejects_api_error_payload(tmp_path):
    api, _ = provider(tmp_path, [{"response": [], "errors": {"token": "invalid"}}])
    with pytest.raises(Exception, match="rejected"):
        api.get_standings("39", 2026)


def test_recent_matches_limit_is_bounded(tmp_path):
    api, _ = provider(tmp_path, [])
    with pytest.raises(ValueError):
        api.get_recent_matches("39", 2026, "2", limit=100)
