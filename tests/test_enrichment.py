from src.data.cache import SQLiteCache
from src.data.enrichment import enrich_possession_with_budget


def test_possession_enrichment_respects_budget_and_priority() -> None:
    cache = SQLiteCache()
    cache.save_finished_match_stats("m_cached", 39, 2024, 50.0, 50.0, {})

    matches = [
        {
            "match_id": "m_other",
            "league_id": 39,
            "season": 2024,
            "home_team_id": "99",
            "away_team_id": "98",
        },
        {
            "match_id": "m_cached",
            "league_id": 39,
            "season": 2024,
            "home_team_id": "1",
            "away_team_id": "2",
        },
        {
            "match_id": "m_priority",
            "league_id": 39,
            "season": 2024,
            "home_team_id": "1",
            "away_team_id": "3",
        },
    ]

    result = enrich_possession_with_budget(
        matches=matches,
        this_week_team_ids={"1"},
        cache=cache,
        fetcher=lambda mid: {"home_possession": 58.0, "away_possession": 42.0},
        max_requests=1,
    )

    assert result["requests_used"] == 1
    assert result["requests_used"] <= result["max_requests"]
    assert result["enriched_ids"] == ["m_priority"]
    cache.close()
