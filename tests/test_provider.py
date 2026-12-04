import json
from pathlib import Path

from src.data.provider import FootballDataProvider

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "epl_matches_sample.json"


def test_provider_check_coverage_offline() -> None:
    payload = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    provider = FootballDataProvider(raw_payload=payload)
    coverage = provider.check_coverage("EPL", "2025-2026")
    assert coverage["supported"] is True
    assert coverage["match_count"] == 2
    assert coverage["has_xg"] is True


def test_provider_fetch_matches_offline() -> None:
    payload = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    provider = FootballDataProvider(raw_payload=payload)
    matches = provider.fetch_matches("EPL", "2025-2026")
    assert len(matches) == 2
    assert matches[0].match_id == "497410"
    assert matches[0].home_goals == 2
    assert matches[1].status == "SCHEDULED"
    assert matches[1].home_goals is None
