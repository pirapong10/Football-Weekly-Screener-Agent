import json
from pathlib import Path

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "api_football_epl_real.json"


def test_real_api_football_epl_fixture_structure() -> None:
    payload = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    assert payload["errors"] == []
    assert payload["parameters"]["league"] == "39"
    assert payload["parameters"]["season"] == "2024"
    assert len(payload["response"]) == 2

    first = payload["response"][0]
    assert "fixture" in first
    assert "league" in first
    assert "teams" in first
    assert "goals" in first
    assert first["league"]["id"] == 39
