import json
from pathlib import Path

from src.data.api_football import ApiFootballClient
from src.data.cache import SQLiteCache
from src.data.http_client import DailyRequestBudget

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "api_football_epl_real.json"


def test_api_football_client_parses_real_fixture_and_counts_budget(monkeypatch) -> None:
    payload = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    cache = SQLiteCache()
    budget = DailyRequestBudget(daily_limit=10)
    client = ApiFootballClient(api_key="test-key", cache=cache, budget=budget)

    class FakeResp:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return payload

    monkeypatch.setattr("requests.get", lambda *a, **kw: FakeResp())

    fetched = client.fetch_fixtures(league_id=39, season=2024)
    assert budget.used_today() == 1
    # Second call hits cache -> budget stays 1
    client.fetch_fixtures(league_id=39, season=2024)
    assert budget.used_today() == 1

    records = client.parse_fixture_records(fetched, league_code="EPL", season="2024")
    assert len(records) == 2
    assert records[0].match_id == "1208021"
    assert records[0].status == "FT"

    cache.close()
    budget.close()
