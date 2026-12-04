import json
from pathlib import Path

from src.data.standings import (
    filter_fixtures_by_status,
    parse_standings_groups,
    validate_standings_groups,
)

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "api_football_epl_real.json"


def test_filter_real_payload_by_status() -> None:
    payload = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    finished = filter_fixtures_by_status(payload, {"FT"})
    not_started = filter_fixtures_by_status(payload, {"NS"})
    assert len(finished) == 2
    assert len(not_started) == 0


def test_multi_group_standings_validator() -> None:
    multi_group_payload = {
        "response": [
            {
                "league": {
                    "id": 2,
                    "standings": [
                        [{"rank": 1, "team": {"id": 1, "name": "Team A"}, "points": 9}],
                        [{"rank": 1, "team": {"id": 2, "name": "Team B"}, "points": 7}],
                    ],
                }
            }
        ]
    }
    groups = parse_standings_groups(multi_group_payload)
    assert len(groups) == 2
    assert validate_standings_groups(groups) is True
